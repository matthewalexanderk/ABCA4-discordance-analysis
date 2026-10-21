"""Regional pathogenic-call rates of AlphaMissense and ESM1b over all
possible ABCA4 missense substitutions.

Label-free descriptive check. It reads only the two predictors' released
score files and never the clinical table, so no reference label or
variant source enters the calculation. It asks whether the regional
difference in discordance direction reported among selected discordant
variants could reflect each predictor's overall calling rate in a region.

Calls use the study's fixed cutoffs (AlphaMissense >= 0.564; ESM1b <= -7.5).
Regions are the study's post hoc definitions: ECD1 (residues 43-646), its
halves (43-344 and 345-646) and the rest of the protein. Counts describe
substitutions, not observed variants or patients, and carry no interval:
they are a complete enumeration of the scored substitutions.

Run from the repository root:
    python revision/regional_call_rates.py
It refuses to overwrite an existing output folder.
"""
from pathlib import Path
import hashlib
import json
import platform
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AM_FILE = ROOT / 'inputs/AlphaMissense_aa_substitutions_P78363.tsv'
ESM_FILE = ROOT / 'inputs/ESM1b-P78363.csv'
OUT = ROOT / 'revision/results/regional_call_rates'

AM_CUTOFF = 0.564   # released likely-pathogenic threshold (inclusive here)
ESM_CUTOFF = -7.5   # developers' reported threshold (lower = more damaging)
REGIONS = [  # (name, first residue, last residue), both ends inclusive
    ('ECD1, residues 43-646', 43, 646),
    ('ECD1 N-terminal half, 43-344', 43, 344),
    ('ECD1 C-terminal half, 345-646', 345, 646),
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_scores():
    am = pd.read_csv(AM_FILE, sep='\t', comment='#')
    am = am[['protein_variant', 'am_pathogenicity']].rename(
        columns={'protein_variant': 'variant', 'am_pathogenicity': 'am'})
    esm = pd.read_csv(ESM_FILE).rename(columns={'score': 'esm1b'})
    # The ESM1b file also scores substitutions to the same residue
    # (for example M1M); the inner join on the variant string keeps
    # only missense substitutions that AlphaMissense also scores.
    for frame, name in [(am, 'AlphaMissense'), (esm, 'ESM1b')]:
        if frame.variant.duplicated().any():
            sys.exit(f'Duplicate variant keys in the {name} file')
    scores = am.merge(esm[['variant', 'esm1b', 'pos']], on='variant',
                      how='inner', validate='1:1')
    # The residue number written in the key must agree with the ESM1b
    # position column; a mismatch would mean misaligned files.
    key_pos = scores.variant.str.extract(r'^[A-Z](\d+)[A-Z]$')[0].astype(int)
    if not (key_pos == scores.pos).all():
        sys.exit('Variant keys and ESM1b positions disagree')
    if not scores[['am', 'esm1b']].notna().all().all():
        sys.exit('Missing scores after joining')
    return scores, len(am), len(esm)


def summarise(frame):
    am_call = frame.am >= AM_CUTOFF
    esm_call = frame.esm1b <= ESM_CUTOFF
    am_only = int((am_call & ~esm_call).sum())
    esm_only = int((esm_call & ~am_call).sum())
    discordant = am_only + esm_only
    return {
        'substitutions': len(frame),
        'positions': frame.pos.nunique(),
        'am_pathogenic': int(am_call.sum()),
        'esm1b_pathogenic': int(esm_call.sum()),
        'both_pathogenic': int((am_call & esm_call).sum()),
        'neither_pathogenic': int((~am_call & ~esm_call).sum()),
        'am_only': am_only,
        'esm1b_only': esm_only,
        'am_call_rate': am_call.mean(),
        'esm1b_call_rate': esm_call.mean(),
        'discordance_rate': discordant / len(frame),
        'am_only_share_of_discordant': (am_only / discordant
                                        if discordant else float('nan')),
    }


def main():
    if OUT.exists():
        sys.exit(f'{OUT} exists; refusing to overwrite it')
    scores, n_am, n_esm = load_scores()
    ecd1 = scores.pos.between(43, 646)
    rows = [{'region': 'All residues', **summarise(scores)}]
    rows += [{'region': name, **summarise(scores[scores.pos.between(a, b)])}
             for name, a, b in REGIONS]
    rows.append({'region': 'Outside ECD1', **summarise(scores[~ecd1])})
    table = pd.DataFrame(rows)
    OUT.mkdir(parents=True)
    table.to_csv(OUT / 'regional_call_rates.csv', index=False)
    manifest = {
        'scope': 'Label-free enumeration of scored ABCA4 missense '
                 'substitutions; no clinical table, labels or sources read',
        'inputs': {str(p.relative_to(ROOT)): sha256(p)
                   for p in (AM_FILE, ESM_FILE)},
        'script_sha256': sha256(Path(__file__)),
        'rows_read': {'alphamissense': n_am, 'esm1b': n_esm},
        'substitutions_joined': len(scores),
        'cutoffs': {'alphamissense_min': AM_CUTOFF,
                    'esm1b_max': ESM_CUTOFF},
        'python': platform.python_version(),
        'pandas': pd.__version__,
    }
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(table.to_string(index=False))


if __name__ == '__main__':
    main()
