"""Verify trusted frozen primary/ablation caches without fitting or writing reports."""
from pathlib import Path
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'revision'))
from run_robustness import scientific_namespace


def verify():
    m = scientific_namespace(ROOT)
    nb = json.loads((ROOT / 'ABCA4_discordance_analysis_extended.ipynb').read_text())
    for i, expected in [(37, 'def validate_cache_manifest'), (39, 'def load_results')]:
        source = ''.join(nb['cells'][i]['source'])
        assert expected in source, 'Frozen source location changed'
        exec(compile(source, f'frozen-extended-cell-{i}', 'exec'), m.__dict__)
    m.HERE, m.INPUTS, m.RESULTS = ROOT, ROOT / 'inputs', ROOT / 'results_extended'
    # Notebook-era trusted pickles also identify classes as __main__.
    for name in ['ModelConfig', 'Settings', 'TrainingState', 'Design', 'FittedCandidate', 'FitFailure']:
        setattr(sys.modules['__main__'], name, getattr(m, name))
    _, m.X, m.y, m.positions, _, _ = m.bundle()
    loaded = m.load_results()  # Hashes, folds, universes, predictions and AUC.
    primary, family_results = loaded[6], loaded[8]
    runs = primary + [r for group in family_results.values() for r in group]
    probabilities = np.full(len(m.y), np.nan)
    fold_auc = []
    for run in primary:
        probabilities[run['test']] = run['models']['joint']['proba']
        fold_auc.append(run['models']['joint']['auc'])
    return dict(
        model_refits=0, variants=len(m.y), positions=len(set(m.positions)),
        positives=int(m.y.sum()), positive_positions=len(set(m.positions[m.y == 1])),
        verified_outer_fits=len(runs),
        invalid_inner_candidate_configuration_rows=sum(not row['valid'] for r in runs for row in r['search']['rows']),
        ranked_outer_refit_failures=sum(len(fit['refit_failures']) for r in runs for fit in r['models'].values()),
        primary_inner_folds=[r['search']['coverage']['folds'] for r in primary],
        primary_metrics=m.metrics(m.y, probabilities, fold_auc),
    )


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
