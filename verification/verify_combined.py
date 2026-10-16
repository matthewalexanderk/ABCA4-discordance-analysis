"""Execute the combined notebook from saved fits and verify regenerated tables.

This does not refit models. Run from the repository root after installing the
pinned requirements and registering the abca4-repro kernel.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import traceback
from pathlib import Path

import nbformat
import pandas as pd
from nbclient import NotebookClient


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root = Path.cwd()
    output = root / 'verification_output'
    output.mkdir(exist_ok=True)
    notebook_path = root / 'ABCA4_discordance_analysis_combined.ipynb'
    if (root / 'report_combined').exists():
        raise RuntimeError('Use a fresh checkout: report_combined/ already exists')
    tracked = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
    before = {p: digest(root / p) for p in tracked if p and (root / p).is_file()}
    summary = {
        'scope': 'Saved-fit report reproduction; no model refitting',
        'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode().strip(),
        'python': platform.python_version(),
        'packages': {name: importlib.metadata.version(name) for name in
                     ['numpy', 'pandas', 'scikit-learn', 'scipy', 'joblib',
                      'matplotlib', 'shap', 'nbformat', 'nbclient']},
        'status': 'started', 'table_comparisons': [],
    }
    nb = nbformat.read(notebook_path, as_version=4)
    nbformat.validate(nb)
    controls = [c.source for c in nb.cells if c.cell_type == 'code' and
                'RECOMPUTE_MODELS = False' in c.source]
    assert len(controls) == 1 and 'REPORT = HERE / "report_combined"' in controls[0]
    try:
        NotebookClient(nb, timeout=1800, kernel_name='abca4-repro',
                       resources={'metadata': {'path': str(root)}},
                       allow_errors=False).execute()
        for source_dir, regenerated_dir in [
            (root / 'report_extended', root / 'report_combined'),
            (root / 'report_ecd1_followup', root / 'report_combined' / 'ecd1_followup'),
        ]:
            paths = sorted(source_dir.glob('*.csv'))
            assert paths, source_dir
            for original in paths:
                regenerated = regenerated_dir / original.name
                if not regenerated.exists():
                    raise AssertionError(f'Missing regenerated table: {regenerated}')
                exact = original.read_bytes() == regenerated.read_bytes()
                pd.testing.assert_frame_equal(pd.read_csv(original), pd.read_csv(regenerated),
                                              check_exact=False, rtol=1e-10, atol=1e-12)
                summary['table_comparisons'].append({
                    'source': str(original.relative_to(root)),
                    'regenerated': str(regenerated.relative_to(root)),
                    'byte_identical': exact, 'values_match': True,
                    'source_sha256': digest(original),
                    'regenerated_sha256': digest(regenerated),
                })
        performance = pd.read_csv(root / 'report_combined' / 'performance.csv', index_col=0)
        summary['primary_metrics'] = performance.loc['joint'].to_dict()
        summary['executed_code_cells'] = sum(c.cell_type == 'code' and
                                             c.execution_count is not None for c in nb.cells)
        summary['status'] = 'passed'
    except Exception:
        summary['status'] = 'failed'
        summary['error'] = traceback.format_exc()
        raise
    finally:
        nbformat.write(nb, output / 'ABCA4_discordance_analysis_combined.executed.ipynb')
        changed = [p for p, value in before.items()
                   if not (root / p).is_file() or digest(root / p) != value]
        summary['tracked_source_files_changed'] = changed
        if changed:
            summary['status'] = 'failed'
        (output / 'verification_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        print(json.dumps(summary, indent=2))
        if changed:
            raise AssertionError('Tracked source files changed: ' + ', '.join(changed))


if __name__ == '__main__':
    main()
