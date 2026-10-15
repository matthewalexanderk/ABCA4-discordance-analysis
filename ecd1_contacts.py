#!/usr/bin/env python3
"""Per-residue contacts of ECD1 with other parts of ABCA4, and ECD1-NBD1 gaps.

Supports the descriptive follow-up on ECD1. For every residue it records
whether any heavy atom lies within 5 A of:
    ECD2               (residues 1398-1727) in the unbound structure 7E7I
    the TM helices     (both transmembrane domains) in 7E7I
    a bound lipid      (PE, chemical component 3PE) or N-ret-PE (HZL) in the
                       substrate-bound structure 7E7O
and it records the minimum heavy-atom distance between ECD1 and NBD1 in the
unbound (7E7I) and ATP-bound (7E7Q) structures. Nothing here reads the tool
scores, the calls or the reference labels.

The structures and the UniProt snapshot are the files downloaded, with
checksums, by add_structure_features.py; they are verified against that
record rather than downloaded again, so this table describes the same
structures as the feature table. Runs in an environment with Biopython.

    python ecd1_contacts.py
"""

import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from Bio.PDB import MMCIFParser, NeighborSearch

from add_domain_mtr3d_features import region_ranges

INPUTS = Path('inputs')
STRUCTURES = INPUTS / 'structures'
UNIPROT = INPUTS / 'uniprot_live/uniprot_P78363_2026_03.json'
OUT = INPUTS / 'ecd1_contacts_by_position.csv'
CUTOFF = 5.0  # angstrom, as for the site and interface flags
LIPIDS = {'3PE', 'HZL'}  # phosphatidylethanolamine and N-ret-PE
LENGTH = 2273


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(pdb_id):
    """Chain A residues by number, and every hetero group, of one entry."""
    record = json.loads((STRUCTURES / 'provenance.json').read_text())
    name = f'{pdb_id}.cif.gz'
    assert sha256(STRUCTURES / name) == record[name]['sha256'], name
    with gzip.open(STRUCTURES / name, 'rt') as handle:
        structure = MMCIFParser(QUIET=True).get_structure(pdb_id, handle)
    protein = {r.id[1]: r for r in structure[0]['A'] if r.id[0] == ' '}
    hetero = [r for chain in structure[0] for r in chain
              if r.id[0].startswith('H_')]
    return protein, hetero


def heavy(residues):
    return [a for r in residues for a in r if a.element != 'H']


def near(protein, partners):
    """Residues with a heavy atom within CUTOFF of any partner atom."""
    search = NeighborSearch(heavy(partners))
    return {n for n, r in protein.items()
            if any(search.search(a.coord, CUTOFF) for a in heavy([r]))}


def span(ranges, name):
    return {n for start, end in ranges[name] for n in range(start, end + 1)}


def min_distance(protein, first, second):
    """Minimum heavy-atom distance between two sets of residues."""
    a = np.array([x.coord for x in heavy(
        [protein[n] for n in first if n in protein])])
    b = np.array([x.coord for x in heavy(
        [protein[n] for n in second if n in protein])])
    return float(min(np.linalg.norm(a[i:i + 500, None] - b[None], axis=2)
                     .min() for i in range(0, len(a), 500)))


def main():
    ranges = region_ranges(json.loads(UNIPROT.read_text()))
    ecd1, ecd2 = span(ranges, 'ECD1'), span(ranges, 'ECD2')
    nbd1 = span(ranges, 'NBD1')
    helices = span(ranges, 'TMD1') | span(ranges, 'TMD2')

    apo, _ = load('7E7I')
    bound, hetero = load('7E7O')
    atp, _ = load('7E7Q')
    to_ecd2 = near(apo, [apo[n] for n in ecd2 if n in apo])
    to_helices = near(apo, [apo[n] for n in helices if n in apo])
    to_lipid = near(bound, [r for r in hetero if r.get_resname() in LIPIDS])

    table = pd.DataFrame({'Position': range(1, LENGTH + 1)})
    for name, flagged, modelled in [
            ('contact_ECD2_7E7I', to_ecd2 - ecd2, apo),
            ('contact_TM_helices_7E7I', to_helices - helices, apo),
            ('contact_lipid_or_NRPE_7E7O', to_lipid, bound)]:
        # 1 or 0 where the residue is modelled; empty where it is not.
        table[name] = [float(n in flagged) if n in modelled else np.nan
                       for n in table.Position]
    table.to_csv(OUT, index=False)

    gaps = {pdb_id: round(min_distance(protein, ecd1, nbd1), 2)
            for pdb_id, protein in [('7E7I', apo), ('7E7Q', atp)]}
    OUT.with_suffix('.provenance.json').write_text(json.dumps({
        'output': OUT.name, 'output_sha256': sha256(OUT),
        'script': Path(__file__).name,
        'inputs': {str(p.relative_to(INPUTS)): sha256(p) for p in [
            UNIPROT, STRUCTURES / '7E7I.cif.gz', STRUCTURES / '7E7O.cif.gz',
            STRUCTURES / '7E7Q.cif.gz']},
        'ecd1_nbd1_min_distance_angstrom': gaps,
        'note': ('Contacts within 5 A, heavy atoms. ECD2 and helix '
                 'contacts exclude residues of the partner region itself.'),
    }, indent=2) + '\n')
    inside = table[table.Position.isin(ecd1)]
    print(f'Wrote {OUT}')
    print('ECD1 residues flagged:',
          {c: int(inside[c].sum()) for c in table.columns[1:]},
          'of', len(inside))
    print('ECD1-NBD1 minimum distance (A):', gaps)


if __name__ == '__main__':
    main()
