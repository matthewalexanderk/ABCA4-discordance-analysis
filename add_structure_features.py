#!/usr/bin/env python3
"""Add per-residue features from ABCA4's experimental structures to the copy.

Every run queries the live RCSB PDB and UniProt services: the eight cryo-EM
entries of human ABCA4 are downloaded afresh, with their revision dates and
SHA-256 recorded, and the current UniProt entry supplies the annotated
binding, glycosylation and disulfide sites. Nothing here reads the tool
scores, the calls or the reference labels; every feature is a property of a
residue position, joined to the variants by position.

Main structures (Xie et al. 2021, one laboratory, all three states):
    7E7I unbound, 7E7O bound to N-retinylidene-PE (N-ret-PE), 7E7Q ATP-bound.
Replication pair (Scortecci et al. 2021): 7M1P unbound, 7M1Q N-ret-PE.
Liu et al.'s pair (7LKP unbound, 7LKZ ATP-bound) replicates the movement
measure; 7LKP residues that do not match UniProt are left out of it. 8F5B
is downloaded and recorded for reference only.

Columns appended (NaN where the residue is not modelled in that structure):
    NRPE_dist_7E7O      minimum heavy-atom distance to N-ret-PE, angstrom
    NRPE_site_7E7O      1 within 5 A of N-ret-PE, else 0
    ATP_dist_7E7Q       minimum heavy-atom distance to ATP, angstrom
    ATP_site_7E7Q       1 within 5 A of ATP, else 0
    RSA_unbound_7E7I    relative solvent accessibility, unbound
    RSA_change_ATP      RSA in 7E7Q minus RSA in 7E7I
    CA_shift_ATP        C-alpha displacement 7E7I to 7E7Q, angstrom, after
                        superposing the residue's own region with outlier
                        trimming (below); NaN outside the six regions
    CA_shift_ATP_7LKZ   as CA_shift_ATP for Liu et al.'s pair, 7LKP to 7LKZ
    local_change_ATP    mean absolute change, angstrom, in the C-alpha
                        distances from the residue to every residue within
                        15 A of it in 7E7I, between 7E7I and 7E7Q; needs no
                        superposition
    ECD_interface_7E7I  1 if an ECD1 residue is within 5 A of ECD2, or an
                        ECD2 residue within 5 A of ECD1, else 0
    NRPE_dist_7M1Q      as NRPE_dist_7E7O, in the replication structure
    RSA_unbound_7M1P    as RSA_unbound_7E7I, in the replication structure
    UniProt_substrate_site, UniProt_ATP_site, UniProt_glycosylation,
    UniProt_disulfide, UniProt_ECD1_ECD2_disulfide   annotated sites (0/1)
    SS_DSSP_AF          DSSP secondary structure on the AlphaFold model, from
                        the stored MissenseDB records (H, G, I, P helices;
                        E, B strand and bridge; T turn; S bend; C coil)

Movement within a region. The two halves of the transporter move relative to
each other when ATP binds, so no single superposition gives a fixed frame.
Each region (ECD1, ECD2, TMD1, TMD2, NBD1, NBD2, as in the region columns) is
therefore superposed on itself: the C-alpha atoms present in both structures
are fitted by least squares (Kabsch), pairs more than 2 A apart after the fit
are set aside and the fit is repeated until the set no longer changes, so the
final fit rests on the part of the region that keeps its shape. Every residue
of the region is then measured after that fit. The C-alpha RMSD of each
region over all its residues, and over the retained core, is recorded in the
provenance file.

Solvent accessibility is computed with the Shrake-Rupley algorithm on the
protein chain alone (ligands, lipids and glycans removed, so every state is
measured the same way) and divided by the theoretical maximum surface area of
each residue type (Tien et al. 2013).

Runs in an environment with Biopython; the analysis environment does not
need it, because the notebooks read only the CSV this script writes.

    python add_structure_features.py
"""

import gzip
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from Bio.Data.PDBData import protein_letters_3to1, residue_sasa_scales
from Bio.PDB import MMCIFParser, NeighborSearch, Superimposer
from Bio.PDB.SASA import ShrakeRupley

from add_domain_mtr3d_features import region_ranges

INPUTS = Path('inputs')
SOURCE = INPUTS / 'ABCA4_mutations_annotated_with_features_domains_mtr3d.csv'
OUT = INPUTS / 'ABCA4_mutations_annotated_with_features_domains_mtr3d_structure.csv'  # noqa: E501
BY_POSITION = INPUTS / 'structure_features_by_position.csv'
STRUCTURES = INPUTS / 'structures'
UNIPROT_URL = 'https://rest.uniprot.org/uniprotkb/P78363.json'
RCSB_ENTRY = 'https://data.rcsb.org/rest/v1/core/entry/{}'
RCSB_FILE = 'https://files.rcsb.org/download/{}.cif.gz'
ENTRIES = ['7E7I', '7E7O', '7E7Q', '7M1P', '7M1Q', '7LKP', '7LKZ', '8F5B']
LENGTH = 2273
MISMATCHES = {}  # residue checks per entry, written to the provenance
SITE_CUTOFF = 5.0  # angstrom, for binding-site and interface flags
NRPE, ATP = 'HZL', 'ATP'  # chemical component identifiers in the PDB
MAX_ASA = residue_sasa_scales['Wilke']  # Tien et al. 2013, theoretical
ECD1, ECD2 = (43, 646), (1398, 1727)
TRIM = 2.0  # angstrom, C-alpha pairs beyond this are left out of the refit
LOCAL_RADIUS = 15.0  # angstrom, neighbourhood for the local distance change
MISSENSEDB = INPUTS / 'missensedb/missensedb_P78363_positions.json'


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def fetch(url, attempts=4):
    """GET a URL, retrying after a network error with a growing pause."""
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=180) as response:
                return response.read(), response.headers
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(10 * (attempt + 1))


def download_structures():
    """Download every entry live and record what was downloaded."""
    STRUCTURES.mkdir(exist_ok=True)
    record = {}
    for pdb_id in ENTRIES:
        body, _ = fetch(RCSB_FILE.format(pdb_id))
        path = STRUCTURES / f'{pdb_id}.cif.gz'
        path.write_bytes(body)
        meta = json.loads(fetch(RCSB_ENTRY.format(pdb_id))[0])
        record[path.name] = {
            'url': RCSB_FILE.format(pdb_id),
            'title': meta['struct']['title'],
            'resolution': meta['rcsb_entry_info']['resolution_combined'],
            'revision_date': meta['rcsb_accession_info']['revision_date'],
            'doi': meta.get('rcsb_primary_citation', {}).get(
                'pdbx_database_id_DOI'),
            'accessed_utc': now(),
            'bytes': len(body),
            'sha256': hashlib.sha256(body).hexdigest(),
        }
    (STRUCTURES / 'provenance.json').write_text(
        json.dumps(record, indent=2, sort_keys=True) + '\n')
    return record


def fetch_uniprot():
    """Current UniProt entry, saved as a dated snapshot like the regions."""
    body, headers = fetch(UNIPROT_URL)
    entry = json.loads(body)
    release = headers.get('X-UniProt-Release', 'unknown')
    folder = INPUTS / 'uniprot_live'
    folder.mkdir(exist_ok=True)
    path = folder / f'uniprot_P78363_{release}.json'
    path.write_bytes(body)
    log = folder / 'provenance.json'
    history = json.loads(log.read_text()) if log.exists() else {}
    history[path.name] = {
        'url': UNIPROT_URL, 'uniprot_release': release,
        'uniprot_release_date': headers.get('X-UniProt-Release-Date'),
        'entry_version': entry['entryAudit']['entryVersion'],
        'accessed_utc': now(), 'bytes': len(body),
        'sha256': hashlib.sha256(body).hexdigest()}
    log.write_text(json.dumps(history, indent=2, sort_keys=True) + '\n')
    return entry, path


FEATURE_ENTRIES = {'7E7I', '7E7O', '7E7Q', '7M1P', '7M1Q'}


def engineered_mutations(pdb_id):
    """Substitutions the depositors made on purpose, from the live record.

    The ATP-bound entries carry E1087Q and E2096Q, which slow ATP hydrolysis
    so that the nucleotide stays bound.
    """
    entity = json.loads(fetch(
        f'https://data.rcsb.org/rest/v1/core/polymer_entity/{pdb_id}/1')[0])
    listed = (entity.get('rcsb_polymer_entity', {}).get('pdbx_mutation')
              or entity['entity_poly'].get('pdbx_mutation') or '')
    return {int(m[1:-1]): m[-1] for m in listed.replace(' ', '').split(',')
            if m}


def load(pdb_id, sequence):
    """Chain A of an entry, with its numbering checked against UniProt.

    The author residue numbers of these entries follow the canonical
    sequence. For the entries that feed the features, the run stops if any
    modelled residue differs from UniProt at its number, other than the
    depositors' engineered substitutions. For the reference entries the
    differences are only counted and recorded.
    """
    allowed = engineered_mutations(pdb_id)
    mismatches = []
    with gzip.open(STRUCTURES / f'{pdb_id}.cif.gz', 'rt') as handle:
        structure = MMCIFParser(QUIET=True).get_structure(pdb_id, handle)
    chain = structure[0]['A']
    protein = {}
    for residue in chain:
        hetero, number, _ = residue.id
        if hetero == ' ':
            letter = protein_letters_3to1.get(residue.get_resname())
            if sequence[number - 1] != letter and \
                    allowed.get(number) != letter:
                mismatches.append(number)
            protein[number] = residue
    assert pdb_id not in FEATURE_ENTRIES or not mismatches, (
        pdb_id, mismatches)
    MISMATCHES[pdb_id] = {'engineered': sorted(allowed),
                          'unexplained_differences': mismatches}
    ligands = [r for model_chain in structure[0] for r in model_chain
               if r.id[0].startswith('H_')]
    return protein, ligands


def heavy(atoms):
    return [a for a in atoms if a.element != 'H']


def ligand_distance(protein, ligands, code):
    """Minimum heavy-atom distance from each residue to one ligand type."""
    points = np.array([a.coord for r in ligands if r.get_resname() == code
                       for a in heavy(r)])
    assert len(points), code
    return {n: float(np.min(np.linalg.norm(
        np.array([a.coord for a in heavy(r)])[:, None] - points[None],
        axis=2)))
        for n, r in protein.items()}


def relative_sasa(protein):
    """Shrake-Rupley residue SASA over the theoretical maximum."""
    from Bio.PDB.Chain import Chain
    chain = Chain('A')
    for number in sorted(protein):
        chain.add(protein[number].copy())
    ShrakeRupley().compute(chain, level='R')
    return {r.id[1]: r.sasa / MAX_ASA[r.get_resname()] for r in chain}


def shared_ca(first, second, residues, skip=()):
    """Residue numbers with a C-alpha atom in both structures."""
    return [n for n in residues if n in first and n in second
            and 'CA' in first[n] and 'CA' in second[n] and n not in skip]


def trimmed_fit(first, second, residues):
    """Least-squares fit refitted without pairs more than TRIM apart."""
    core, seen = list(residues), []
    while True:
        fit = Superimposer()
        fit.set_atoms([first[n]['CA'] for n in core],
                      [second[n]['CA'] for n in core])
        rotation, translation = fit.rotran
        gap = {n: float(np.linalg.norm(
            first[n]['CA'].coord
            - (second[n]['CA'].coord @ rotation + translation)))
            for n in residues}
        kept = [n for n in residues if gap[n] <= TRIM]
        # Stop when the core is stable, when it returns to a set already
        # tried (the refit can alternate between two sets), or before it
        # falls below ten atoms; at most 50 refits.
        if kept == core or kept in seen or len(kept) < 10 or len(seen) > 50:
            return gap, core, fit.rms
        seen.append(core)
        core = kept


def regional_shift(first, second, ranges, skip=()):
    """C-alpha displacement of each residue within its own region."""
    shift, summary = {}, {}
    for name, spans in ranges.items():
        residues = shared_ca(first, second, [
            n for start, end in spans for n in range(start, end + 1)], skip)
        gap, core, core_rms = trimmed_fit(first, second, residues)
        shift.update(gap)
        summary[name] = {
            'residues': len(residues),
            'core_residues': len(core),
            'rmsd_all': round(float(np.sqrt(np.mean(
                np.square(list(gap.values()))))), 3),
            'rmsd_core': round(float(core_rms), 3),
        }
    return shift, summary


def local_change(first, second):
    """Mean change in C-alpha distances to each residue's neighbours."""
    numbers = shared_ca(first, second, sorted(first))
    a = np.array([first[n]['CA'].coord for n in numbers])
    b = np.array([second[n]['CA'].coord for n in numbers])
    da = np.linalg.norm(a[:, None] - a[None], axis=2)
    db = np.linalg.norm(b[:, None] - b[None], axis=2)
    near = (da <= LOCAL_RADIUS) & ~np.eye(len(numbers), dtype=bool)
    change = np.where(near, np.abs(da - db), np.nan)
    return {n: float(np.nanmean(change[i]))
            for i, n in enumerate(numbers) if near[i].any()}


def secondary_structure():
    """DSSP secondary structure per position from the MissenseDB records."""
    records = json.loads(MISSENSEDB.read_text())
    return {int(k): (v[0]['dssp_ss'] or 'C') for k, v in records.items()}


def ecd_interface(protein):
    """Residues of either exocytoplasmic domain within 5 A of the other."""
    def inside(n, span):
        return span[0] <= n <= span[1]
    atoms = [a for r in protein.values() for a in heavy(r)]
    search = NeighborSearch(atoms)
    flagged = set()
    for a, b in search.search_all(SITE_CUTOFF, level='A'):
        i, j = a.get_parent().id[1], b.get_parent().id[1]
        if (inside(i, ECD1) and inside(j, ECD2)) or \
                (inside(i, ECD2) and inside(j, ECD1)):
            flagged.update([i, j])
    return {n: int(n in flagged) for n in protein}


def uniprot_sites(entry):
    """0/1 position flags for the annotated sites in the UniProt entry."""
    flags = {k: set() for k in ['substrate', 'ATP', 'glycosylation',
                                'disulfide', 'ECD1_ECD2_disulfide']}
    for f in entry['features']:
        start = f['location']['start']['value']
        end = f['location']['end']['value']
        ligand = (f.get('ligand') or {}).get('name', '')
        if f['type'] == 'Binding site' and 'retinylidene' in ligand:
            flags['substrate'].update(range(start, end + 1))
        elif f['type'] == 'Binding site' and ligand == 'ATP':
            flags['ATP'].update(range(start, end + 1))
        elif f['type'] == 'Glycosylation':
            flags['glycosylation'].add(start)
        elif f['type'] == 'Disulfide bond':
            flags['disulfide'].update([start, end])
            if ECD1[0] <= start <= ECD1[1] and ECD2[0] <= end <= ECD2[1]:
                flags['ECD1_ECD2_disulfide'].update([start, end])
    return flags


def main():
    record = download_structures()
    entry, uniprot_path = fetch_uniprot()
    sequence = entry['sequence']['value']
    assert len(sequence) == LENGTH
    ranges = region_ranges(entry)

    parsed = {p: load(p, sequence) for p in ENTRIES}
    apo, _ = parsed['7E7I']
    nrpe, nrpe_ligands = parsed['7E7O']
    atp, atp_ligands = parsed['7E7Q']
    apo_rep, _ = parsed['7M1P']
    nrpe_rep, nrpe_rep_ligands = parsed['7M1Q']

    rsa_apo = relative_sasa(apo)
    rsa_atp = relative_sasa(atp)
    shift, regions = regional_shift(apo, atp, ranges)
    liu_apo, _ = parsed['7LKP']
    liu_atp, _ = parsed['7LKZ']
    liu_skip = set(MISMATCHES['7LKP']['unexplained_differences']) | set(
        MISMATCHES['7LKZ']['unexplained_differences'])
    shift_liu, regions_liu = regional_shift(liu_apo, liu_atp, ranges,
                                            liu_skip)
    columns = {
        'NRPE_dist_7E7O': ligand_distance(nrpe, nrpe_ligands, NRPE),
        'ATP_dist_7E7Q': ligand_distance(atp, atp_ligands, ATP),
        'RSA_unbound_7E7I': rsa_apo,
        'RSA_change_ATP': {n: rsa_atp[n] - rsa_apo[n]
                           for n in rsa_apo if n in rsa_atp},
        'CA_shift_ATP': shift,
        'CA_shift_ATP_7LKZ': shift_liu,
        'local_change_ATP': local_change(apo, atp),
        'ECD_interface_7E7I': ecd_interface(apo),
        'NRPE_dist_7M1Q': ligand_distance(nrpe_rep, nrpe_rep_ligands, NRPE),
        'RSA_unbound_7M1P': relative_sasa(apo_rep),
        'SS_DSSP_AF': secondary_structure(),
    }
    table = pd.DataFrame({'Position': range(1, LENGTH + 1)})
    for name, values in columns.items():
        table[name] = table.Position.map(values)
    for name, dist in [('NRPE_site_7E7O', 'NRPE_dist_7E7O'),
                       ('ATP_site_7E7Q', 'ATP_dist_7E7Q')]:
        table[name] = (table[dist] <= SITE_CUTOFF).astype(float)
        table.loc[table[dist].isna(), name] = np.nan
    for name, positions in uniprot_sites(entry).items():
        table[f'UniProt_{name}_site' if name in ('substrate', 'ATP')
              else f'UniProt_{name}'] = table.Position.isin(
                  positions).astype(int)
    order = ['Position', 'NRPE_dist_7E7O', 'NRPE_site_7E7O', 'ATP_dist_7E7Q',
             'ATP_site_7E7Q', 'RSA_unbound_7E7I', 'RSA_change_ATP',
             'CA_shift_ATP', 'CA_shift_ATP_7LKZ', 'local_change_ATP',
             'ECD_interface_7E7I', 'NRPE_dist_7M1Q',
             'RSA_unbound_7M1P', 'UniProt_substrate_site',
             'UniProt_ATP_site', 'UniProt_glycosylation',
             'UniProt_disulfide', 'UniProt_ECD1_ECD2_disulfide',
             'SS_DSSP_AF']
    table = table[order]
    table.to_csv(BY_POSITION, index=False)

    # Append to the domain and MTR3D copy as text, as that script does, so
    # every earlier column stays byte-identical.
    lookup = table.set_index('Position')
    raw = SOURCE.read_bytes().decode('utf-8')
    lines = raw.split('\r\n')
    assert lines[-1] == ''
    positions = pd.read_csv(SOURCE, usecols=['Position']).Position
    assert len(lines) - 2 == len(positions) == 3915

    def text(v):
        if isinstance(v, str):
            return v
        return '' if pd.isna(v) else repr(float(v))
    out = [lines[0] + ',' + ','.join(order[1:])]
    for line, pos in zip(lines[1:-1], positions):
        out.append(line + ',' + ','.join(
            text(v) for v in lookup.loc[int(pos)].tolist()))
    OUT.write_bytes(('\r\n'.join(out) + '\r\n').encode('utf-8'))
    new, old = pd.read_csv(OUT), pd.read_csv(SOURCE)
    pd.testing.assert_frame_equal(new[old.columns], old)

    Path(str(OUT).replace('.csv', '.provenance.json')).write_text(
        json.dumps({
            'output': OUT.name,
            'output_sha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
            'by_position': BY_POSITION.name,
            'by_position_sha256': hashlib.sha256(
                BY_POSITION.read_bytes()).hexdigest(),
            'script': Path(__file__).name,
            'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'uniprot_snapshot': str(uniprot_path.relative_to(INPUTS)),
            'structures': record,
            'sequence_checks': MISMATCHES,
            'regional_superposition_7E7I_7E7Q': regions,
            'regional_superposition_7LKP_7LKZ': regions_liu,
            'secondary_structure_source': {
                'file': str(MISSENSEDB.relative_to(INPUTS)),
                'sha256': hashlib.sha256(
                    MISSENSEDB.read_bytes()).hexdigest()},
            'note': ('Main features from Xie et al. 2021 (7E7I, 7E7O, '
                     '7E7Q); replication from Scortecci et al. 2021 (7M1P, '
                     '7M1Q). Relative solvent accessibility: Shrake-Rupley '
                     'on chain A without ligands, over Tien et al. 2013 '
                     'maximum surface areas.'),
        }, indent=2) + '\n')

    print(f'Wrote {OUT} ({len(new)} rows, {len(new.columns)} columns)')
    for label, summary in [('7E7I-7E7Q', regions), ('7LKP-7LKZ', regions_liu)]:
        print(label, {k: (v['core_residues'], v['residues'], v['rmsd_core'],
                          v['rmsd_all']) for k, v in summary.items()})
    print(table.SS_DSSP_AF.value_counts().to_dict())
    print(table.describe().T[['count', 'mean', 'min', 'max']].round(2))


if __name__ == '__main__':
    main()
