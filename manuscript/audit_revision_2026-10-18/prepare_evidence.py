"""Index existing evidence and fixed feature flags without executing notebook code."""
from pathlib import Path
import ast
import csv
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    notebook = ROOT / 'ABCA4_discordance_analysis_extended.ipynb'
    nb = json.loads(notebook.read_text())
    tree = ast.parse(''.join(nb['cells'][5]['source']))
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'DISCRETE' for t in n.targets))
    discrete = set(ast.literal_eval(assignment.value.args[0]))
    source = ROOT / 'revision/results/report_robustness_2026_10_16/feature_provenance.csv'
    with source.open(newline='') as stream:
        reader = csv.DictReader(stream); fields = reader.fieldnames
        rows = list(reader)
    assert len(rows) == 148 and len({r['feature'] for r in rows}) == 148
    with (HERE / 'feature_dictionary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields + ['MI_discrete', 'units_status'])
        writer.writeheader()
        writer.writerows(dict(r, MI_discrete=str(r['feature'] in discrete).lower(),
                              units_status='Not independently established here; see generator record') for r in rows)
    paths = [str(source.relative_to(ROOT)), str(notebook.relative_to(ROOT)),
             'results_extended/RUN_MANIFEST.json', 'results_extended/CACHE_MANIFEST.json',
             'report_extended/outer_choices.csv', 'report_extended/selection_frequencies.csv',
             'report_extended/outer_coefficients.csv', 'report_extended/family_ablation.csv',
             'report_extended/out_of_fold_predictions.csv', 'report_extended/conditional_performance_ranges.csv',
             'revision/results/report_robustness_2026_10_16/contrasts.csv',
             'publication/input_source_audit.csv', 'publication/provenance_handoff.md']
    index = {'status': 'local author-review evidence index; redistribution clearance unresolved',
             'feature_rows': 148, 'discrete_flag_source': 'frozen notebook, zero-based cell 5, DISCRETE assignment; AST literal parsing only',
             'paths': {p: {'sha256': hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),
                           'access': 'existing private repository; no new public availability asserted'} for p in paths},
             'limits': ['Feature units and older generators remain unresolved',
                        'No clinical accession or date reconstruction from file timestamps',
                        'No full primary refit or independent validation',
                        'This index is not permission to redistribute inputs or outputs']}
    (HERE / 'evidence_index.json').write_text(json.dumps(index, indent=2)+'\n')


if __name__ == '__main__':
    main()
