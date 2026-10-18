"""Summarise trusted hash-checked cached records; never fit a model."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    sys.path.insert(0, str(ROOT/'revision'))
    from run_robustness import scientific_namespace
    m = scientific_namespace(ROOT)
    nb = json.loads((ROOT/'ABCA4_discordance_analysis_extended.ipynb').read_text())
    for i, expected in [(37, 'def validate_cache_manifest'), (39, 'def load_results')]:
        source = ''.join(nb['cells'][i]['source'])
        assert expected in source
        exec(compile(source, f'frozen-extended-cell-{i}', 'exec'), m.__dict__)
    m.HERE, m.INPUTS, m.RESULTS = ROOT, ROOT/'inputs', ROOT/'results_extended'
    for name in ['ModelConfig', 'Settings', 'TrainingState', 'Design', 'FittedCandidate', 'FitFailure']:
        setattr(sys.modules['__main__'], name, getattr(m, name))
    _, m.X, m.y, m.positions, _, _ = m.bundle()
    loaded = m.load_results()  # Validates hashes before loading trusted project caches.
    groups = {'primary': loaded[6], **{'without_'+name: runs for name, runs in loaded[8].items()}}
    details = []
    for procedure, runs in groups.items():
        for fold, run in enumerate(runs, 1):
            bad = [r for r in run['search']['rows'] if not r['valid']]
            errors = Counter(str(error) for row in bad for error in row.get('errors', []) if error)
            details.append({'procedure': procedure, 'outer_fold': fold,
                            'invalid_subset_setting_rows': len(bad),
                            'recorded_inner_error_messages': dict(errors),
                            'ranked_outer_refit_failures': sum(len(v['refit_failures']) for v in run['models'].values()),
                            'inner_folds': run['search']['coverage']['folds']})
    result = {'model_refits': 0, 'outer_records': len(details),
              'invalid_subset_setting_rows': sum(r['invalid_subset_setting_rows'] for r in details),
              'ranked_outer_refit_failures': sum(r['ranked_outer_refit_failures'] for r in details),
              'units': 'Invalid rows are subset-setting evaluations. Error-message events may repeat across evaluations and are not distinct optimiser calls.',
              'scope': 'Stored primary and family-ablation outer searches only; separate full-cohort fit excluded.',
              'folds': details}
    assert result['outer_records'] == 45 and result['invalid_subset_setting_rows'] == 3710
    assert result['ranked_outer_refit_failures'] == 0
    (HERE/'fit_exclusions.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'folds'}, indent=2))


if __name__ == '__main__':
    main()
