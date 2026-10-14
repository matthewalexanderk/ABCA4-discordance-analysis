#!/usr/bin/env python3
"""Add ABCA4 region labels and 3D missense tolerance to a copy of the features.

The supplied feature table is left untouched, because the ESM1b and VESM
analyses check its SHA-256. This script writes a copy with nine columns
appended to every row, all looked up from the residue position:

    Region            ECD1, ECD2, TMD1, TMD2, NBD1, NBD2 or other
    ECD1_membership   1 inside the first exocytoplasmic domain, else 0
    ECD2_membership   1 inside the second exocytoplasmic domain, else 0
    TMD1_membership   1 on transmembrane helices 1 to 6, else 0
    TMD2_membership   1 on transmembrane helices 7 to 12, else 0
    NBD1_membership   1 inside the first nucleotide-binding domain, else 0
    NBD2_membership   1 inside the second nucleotide-binding domain, else 0
    MTR3D_14A         MTR3D-AF2 missense tolerance ratio, 14 A sphere
    MTR3D_8A          MTR3D-AF2 missense tolerance ratio, 8 A sphere

Region boundaries are read from the live UniProt entry, fetched on every
run, not typed in. Each fetch is saved under inputs/uniprot_live/ with the
UniProt release, access time and SHA-256, so the copy can be traced to the
annotation it used; the older cached entry in inputs/external/ is left alone
because the frozen analyses check it. The transmembrane domains are the
annotated helices only; the loops between helices, the linkers and the
termini are "other". MTR3D-AF2 scores come from
inputs/mtr3daf2/. Nothing here reads the tool scores, the calls or the
reference labels.

    python add_domain_mtr3d_features.py
"""

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

INPUTS = Path('inputs')
SOURCE = INPUTS / 'ABCA4_mutations_annotated_with_features.csv'
UNIPROT_URL = 'https://rest.uniprot.org/uniprotkb/P78363.json'
UNIPROT_DIR = INPUTS / 'uniprot_live'
MTR3D = INPUTS / 'mtr3daf2/ENST00000370225_P78363_mtr_scores.txt'
OUT = INPUTS / 'ABCA4_mutations_annotated_with_features_domains_mtr3d.csv'
PROVENANCE = OUT.with_suffix('.provenance.json')
LENGTH = 2273  # residues in canonical P78363
REGIONS = ['ECD1', 'ECD2', 'TMD1', 'TMD2', 'NBD1', 'NBD2']


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch_uniprot():
    """Fetch the current UniProt entry and save it as a dated snapshot."""
    with urllib.request.urlopen(UNIPROT_URL, timeout=120) as response:
        body = response.read()
        release = response.headers.get('X-UniProt-Release', 'unknown')
        release_date = response.headers.get('X-UniProt-Release-Date')
    entry = json.loads(body)
    assert entry['primaryAccession'] == 'P78363'
    UNIPROT_DIR.mkdir(exist_ok=True)
    path = UNIPROT_DIR / f'uniprot_P78363_{release}.json'
    path.write_bytes(body)
    record = {
        'url': UNIPROT_URL,
        'uniprot_release': release,
        'uniprot_release_date': release_date,
        'entry_version': entry['entryAudit']['entryVersion'],
        'last_annotation_update': entry['entryAudit'][
            'lastAnnotationUpdateDate'],
        'accessed_utc': datetime.now(timezone.utc).strftime(
            '%Y-%m-%dT%H:%M:%SZ'),
        'bytes': len(body),
        'sha256': hashlib.sha256(body).hexdigest(),
    }
    log = UNIPROT_DIR / 'provenance.json'
    history = json.loads(log.read_text()) if log.exists() else {}
    history[path.name] = record
    log.write_text(json.dumps(history, indent=2, sort_keys=True) + '\n')
    return entry, path, record


def region_ranges(entry):
    """Residue ranges of each region, from the UniProt feature table."""
    features = entry['features']

    def span(f):
        return (f['location']['start']['value'],
                f['location']['end']['value'])

    # The two long extracellular (luminal) domains are ECD1 and ECD2; the
    # other extracellular stretches are short loops between helices.
    luminal = [span(f) for f in features
               if f['type'] == 'Topological domain'
               and f.get('description') == 'Extracellular'
               and span(f)[1] - span(f)[0] > 100]
    assert luminal == [(43, 646), (1398, 1727)], luminal
    # Twelve helices in sequence order: the first six form TMD1.
    helices = [span(f) for f in features if f['type'] == 'Transmembrane']
    assert len(helices) == 12, helices
    nbds = {f.get('description'): span(f) for f in features
            if f['type'] == 'Domain'}
    return {
        'ECD1': [luminal[0]],
        'ECD2': [luminal[1]],
        'TMD1': helices[:6],
        'TMD2': helices[6:],
        'NBD1': [nbds['ABC transporter 1']],
        'NBD2': [nbds['ABC transporter 2']],
    }


def position_table(entry):
    """One row per residue with its region labels and MTR3D scores."""
    ranges = region_ranges(entry)
    table = pd.DataFrame({'Position': range(1, LENGTH + 1)})
    for name in REGIONS:
        inside = pd.Series(False, index=table.index)
        for start, end in ranges[name]:  # both ends included, as in UniProt
            inside |= table.Position.between(start, end)
        table[f'{name}_membership'] = inside.astype(int)
    member = table[[f'{n}_membership' for n in REGIONS]]
    assert member.sum(axis=1).max() == 1, 'Regions overlap'
    table['Region'] = member.idxmax(axis=1).str.replace('_membership', '')
    table.loc[member.sum(axis=1) == 0, 'Region'] = 'other'

    mtr = pd.read_csv(MTR3D)
    assert (mtr.uniprot == 'P78363').all() and mtr.xid.is_unique
    assert sorted(mtr.xid) == list(range(1, LENGTH + 1))
    mtr = mtr.rename(columns={'xid': 'Position', 'mtr3d_14a': 'MTR3D_14A',
                              'mtr3d_8a': 'MTR3D_8A'})
    table = table.merge(mtr[['Position', 'MTR3D_14A', 'MTR3D_8A']],
                        on='Position', how='left', validate='1:1')
    assert table[['MTR3D_14A', 'MTR3D_8A']].notna().all().all()
    return table, ranges


def main():
    entry, uniprot_path, uniprot_record = fetch_uniprot()
    table, ranges = position_table(entry)
    columns = ['Region', *[f'{n}_membership' for n in REGIONS],
               'MTR3D_14A', 'MTR3D_8A']
    lookup = table.set_index('Position')[columns]

    # The new columns are appended to each line as text, so the original
    # 137 columns stay byte-identical, quoting and CRLF endings included.
    raw = SOURCE.read_bytes().decode('utf-8')
    lines = raw.split('\r\n')
    assert lines[-1] == '' and '\n' not in raw.replace('\r\n', '')
    header, rows = lines[0], lines[1:-1]
    positions = pd.read_csv(SOURCE, usecols=['Position']).Position
    assert len(rows) == len(positions) == 3915

    out = [header + ',' + ','.join(columns)]
    for line, pos in zip(rows, positions):
        values = lookup.loc[int(pos)]
        out.append(line + ',' + ','.join(
            v if isinstance(v, str) else repr(float(v))
            if isinstance(v, float) else str(int(v))
            for v in values.tolist()))
    OUT.write_bytes(('\r\n'.join(out) + '\r\n').encode('utf-8'))

    # Check the copy: same rows, original columns unchanged, values joined.
    new = pd.read_csv(OUT)
    old = pd.read_csv(SOURCE)
    pd.testing.assert_frame_equal(new[old.columns], old)
    check = new[['Position', *columns]].merge(
        table, on='Position', suffixes=('', '_ref'))
    for c in columns:
        assert (check[c] == check[c + '_ref']).all(), c

    PROVENANCE.write_text(json.dumps({
        'output': OUT.name,
        'output_sha256': sha256(OUT),
        'script': Path(__file__).name,
        'inputs': {str(p.relative_to(INPUTS)): sha256(p)
                   for p in (SOURCE, uniprot_path, MTR3D)},
        'uniprot': uniprot_record,
        'regions_from_uniprot': {k: [list(r) for r in v]
                                 for k, v in ranges.items()},
        'note': ('TMD1 and TMD2 are the annotated transmembrane helices '
                 'only (1-6 and 7-12); residues in no region are "other". '
                 'MTR3D-AF2: Kovacs et al. 2024, Protein Sci 33:e5112.'),
    }, indent=2) + '\n')

    print(f"UniProt release {uniprot_record['uniprot_release']}, entry "
          f"version {uniprot_record['entry_version']}")
    print(f'Wrote {OUT} ({len(new)} rows, {len(new.columns)} columns)')
    print('Region boundaries:', {k: v for k, v in ranges.items()})
    print(new.Region.value_counts().rename('variants').to_string())
    print(table.Region.value_counts().rename('residues').to_string())


if __name__ == '__main__':
    main()
