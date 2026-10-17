"""Check Table S5 against frozen records without executing or fitting an analysis."""
import csv
import json
from pathlib import Path


def verify_dome_summary(root):
    root = Path(root)
    sources = []
    checks = {}

    def read(path):
        sources.append(path)
        return (root / path).read_text()

    def rows(path):
        return list(csv.DictReader(read(path).splitlines()))

    def record(name, actual, expected):
        assert actual == expected, (name, actual, expected)
        checks[name] = actual

    source = read('manuscript/dome_summary_table.md').split('\n## Text to add elsewhere')[0]
    supplement = (root / 'manuscript/supervisor_draft_2026-10-17/ABCA4_supervisor_supplement.md').read_text()
    inserted = supplement.split('## Supplementary Table S5.')[1].split('\n## References')[0]
    inserted = '# Supplementary Table S5.' + inserted
    for section in ['Data', 'Optimisation', 'Model', 'Evaluation']:
        inserted = inserted.replace('\n### ' + section + '\n', '\n## ' + section + '\n')
    record('table_content_preserved', inserted.strip(), source.strip())
    # Keep the manifest compact: the equality above binds every number and placeholder.
    checks['table_content_preserved'] = True
    record('visible_placeholders', source.count('[to complete:'), 6)

    data = rows('inputs/ABCA4_mutations_annotated_with_features.csv')
    record('supplied_variants', len(data), 3915)
    oof = rows('report_extended/out_of_fold_predictions.csv')
    record('primary_variants', len(oof), 237)
    record('primary_positions', len({r['Position'] for r in oof}), 190)
    record('positive_variants', sum(int(r['outcome']) for r in oof), 40)
    record('negative_variants', sum(1-int(r['outcome']) for r in oof), 197)
    record('positive_positions', len({r['Position'] for r in oof if r['outcome']=='1'}), 28)
    folds = [r for r in rows('revision/results/report_robustness_2026_10_16/block_folds.csv') if r['run']=='exact_position']
    record('outer_folds', len(folds), 5)
    for column, expected in [('train_n',[189,190]),('test_n',[47,48]),('test_am',[8]),('test_groups',[37,38,39])]:
        record(column, sorted({int(r[column]) for r in folds}), expected)
    runs = rows('revision/results/report_robustness_2026_10_16/block_runs.csv')
    blocks = [r for r in runs if r['run'].startswith('block_')]
    record('block_offsets', len(blocks), 31)
    record('block_auc_min', f"{min(float(r['mean_fold_auc']) for r in blocks):.3f}", '0.838')
    record('block_auc_max', f"{max(float(r['mean_fold_auc']) for r in blocks):.3f}", '0.857')
    record('position_auc', f"{float(runs[0]['mean_fold_auc']):.3f}", '0.851')

    manifest = json.loads(read('results_extended/RUN_MANIFEST.json'))
    record('penalties', sorted({r['name'] for r in manifest['configs']}), ['L1','L2','elastic_net','unpenalised'])
    record('penalty_strengths', sorted({r['C'] for r in manifest['configs'] if r['C']!='inf'}), [0.1,1.0,10.0])
    record('maximum_subset', max(manifest['settings']['sizes']), 8)
    record('correlation_cutoff', manifest['settings']['correlation'], 0.90)
    record('vif_ceiling', manifest['settings']['vif_ceiling'], 10.0)
    features = rows('revision/results/report_robustness_2026_10_16/feature_provenance.csv')
    record('candidates', len(features), 148)
    record('feature_families', len({r['family'] for r in features}), 8)
    summary = json.loads(read('report_extended/presentation_data.json'))
    record('mean_jaccard', f"{summary['mean_jaccard']:.2f}", '0.20')
    shap = rows('report_extended/SHAP_interpretation.csv')
    record('ecd1_shap', f"{float(shap[0]['mean abs SHAP all variants']):.2f}", '1.43')
    record('next_feature_shap', f"{float(shap[1]['mean abs SHAP all variants']):.2f}", '0.25')
    record('ecd1_positive_folds', int(shap[0]['positive coefficient folds']), 5)
    primary = rows('report_extended/performance.csv')[0]
    for key, expected in [('TP',35),('FP',32),('TN',165),('FN',5)]:
        record(key, int(float(primary[key])), expected)
    record('primary_auc', f"{float(primary['ROC-AUC mean']):.3f}", '0.867')
    record('primary_ap', f"{float(primary['AP']):.3f}", '0.535')
    penalised = rows('report_penalised/penalised_performance.csv')
    for row, auc, ap in zip(penalised, ['0.886','0.852'], ['0.672','0.598']):
        record('penalised_'+row['candidates']+'_auc', f"{float(row['ROC-AUC mean']):.3f}", auc)
        record('penalised_'+row['candidates']+'_ap', f"{float(row['AP']):.3f}", ap)
    regions = rows('report_ecd1_followup/score_shift_by_region.csv')
    positive_ecd1 = next(int(r['n']) for r in regions if r['variants']=='AM-only' and r['region']=='ECD1')
    negative_ecd1 = next(int(r['n']) for r in regions if r['variants']=='ESM1b-only' and r['region']=='ECD1')
    # Average precision for the existing binary ECD1 score, from saved counts.
    ap = (positive_ecd1/40)*(positive_ecd1/(positive_ecd1+negative_ecd1)) + (1-positive_ecd1/40)*(40/237)
    record('binary_ecd1_ap', f'{ap:.3f}', '0.465')
    notebook = json.loads(read('ABCA4_discordance_analysis_extended.ipynb'))
    code = '\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code')
    record('inner_folds_five_or_three', 'for n in (5, 3)' in code, True)
    record('python_version_recorded', '3.12.11' in json.dumps(notebook), True)
    params = json.loads(read('revision/robustness_parameters_2026-10-16.json'))
    record('block_width_recorded', next(v['block_size'] for v in params.values() if isinstance(v, dict) and 'block_size' in v)==31, True)
    return checks, sorted(set(sources))


if __name__ == '__main__':
    checks, _ = verify_dome_summary(Path.cwd())
    print(json.dumps(checks, indent=2))
