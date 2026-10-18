"""Check publication documents against the frozen editorial checkpoint; no fitting."""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import csv

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CHECKPOINT = ROOT / 'manuscript/supervisor_draft_2026-10-17'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def table_source(text, supplement=False):
    if supplement:
        text = '# Supplementary Table S5.' + text.split('## Supplementary Table S5.', 1)[1]
        for name in ['Data', 'Optimisation', 'Model', 'Evaluation']:
            text = text.replace('\n### ' + name + '\n', '\n## ' + name + '\n')
    return text.split('\n## References', 1)[0].strip()


def reference_entries(text):
    return [s.strip() for s in text.split('\n## References\n', 1)[1].strip().split('\n\n')]


def numeric_literals(text):
    return re.findall(r'(?<![\w])[-−]?\d[\d,]*(?:\.\d+)?', text)


def verify_documents(run_frozen=True):
    main = (OUT / 'ABCA4_manuscript.md').read_text()
    supp = (OUT / 'ABCA4_supplement.md').read_text()
    dome = (OUT / 'dome_summary_table.md').read_text()
    prior_main = (CHECKPOINT / 'ABCA4_supervisor_draft.md').read_text()
    prior_supp = (CHECKPOINT / 'ABCA4_supervisor_supplement.md').read_text()
    checks = {}
    frozen_sources = []
    if run_frozen:
        # Execute the existing, unmodified verifier against its historical source pair.
        # Its saved-record checks are not reimplemented in this publication renderer.
        spec = importlib.util.spec_from_file_location('frozen_dome_verifier', CHECKPOINT / 'verify_dome_summary.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        frozen_checks, frozen_sources = module.verify_dome_summary(ROOT)
        assert len(frozen_checks) == 42
        checks['frozen_record_checks'] = frozen_checks
    abstract = main.split('## Abstract\n\n', 1)[1].split('\n\n**Keywords:**', 1)[0]
    assert len(abstract.split()) <= 250
    checks['abstract_words'] = len(abstract.split())
    assert not re.search(r'\*\*(Background|Methods|Results|Conclusions):', abstract)
    assert main.splitlines()[0] == '# Regional variation in AlphaMissense–ESM1b discordance direction in ABCA4'
    assert table_source(dome) == table_source(supp, True)
    checks['publication_table_s5_identical'] = True
    assert dome.count('[to complete:') == supp.count('[to complete:') == 6
    checks['visible_dome_placeholders'] = 6
    rows = [s for s in table_source(dome).splitlines() if s.startswith('| ') and not s.startswith(('| Item |', '| ---'))]
    assert len(rows) == 21
    checks['dome_rows'] = len(rows)
    for section in ['Data', 'Optimisation', 'Model', 'Evaluation']:
        assert '\n## ' + section + '\n' in dome
    # Preserve the three original table bodies; verify the added Table 2B
    # against saved aggregate metrics without recalculating predictions.
    extract = lambda t: re.findall(r'(?m)^\| .*?(?:\n\| .*?)*$', t)
    main_tables = extract(main)
    assert len(main_tables) == 4
    assert [main_tables[i] for i in [0, 1, 3]] == extract(prior_main)
    checks['main_tables_unchanged'] = 3
    def saved_row(path, key, value):
        with (ROOT / path).open(newline='') as stream:
            return next(row for row in csv.DictReader(stream) if row[key] == value)
    metric_rows = [saved_row('report/performance.csv', '', 'joint'),
                   saved_row('report_extended/performance.csv', '', 'joint'),
                   saved_row('report_penalised/penalised_performance.csv', 'candidates', '133'),
                   saved_row('report_penalised/penalised_performance.csv', 'candidates', '148')]
    expected = [
        '| Metric | Subset search, 133 | Subset search, 148 (primary) | Penalised regression, 133 | Penalised regression, 148 |',
        '| --- | --- | --- | --- | --- |',
    ]
    for label, field in [('MCC', 'MCC'), ('F1 score', 'F1'),
                         ('Sensitivity (recall)', 'sensitivity'), ('Specificity', 'specificity'),
                         ('Precision', 'precision'), ('Balanced accuracy', 'balanced accuracy')]:
        expected.append('| ' + label + ' | ' + ' | '.join(f'{float(row[field]):.3f}' for row in metric_rows) + ' |')
    assert main_tables[2] == '\n'.join(expected)
    checks['table_2b_saved_metric_cells'] = 24
    assert extract(supp)[:4] == extract(prior_supp)[:4]
    checks['supporting_tables_unchanged'] = 4
    old_dome = (ROOT / 'manuscript/dome_summary_table.md').read_text().split('\n## Text to add elsewhere', 1)[0]
    # The only numeric removal is the unconfirmed licence identifier, not a result.
    old_dome = old_dome.replace('AlphaMissense CC BY-NC-SA 4.0', '')
    assert numeric_literals(table_source(dome)) == numeric_literals(old_dome)
    checks['dome_result_literals_unchanged'] = True
    assert reference_entries(main) == reference_entries(prior_main)
    assert reference_entries(supp) == reference_entries(prior_supp)
    checks['main_references'] = len(reference_entries(main))
    checks['supplement_references'] = len(reference_entries(supp))
    assert len(reference_entries(dome)) == 3
    assert set(reference_entries(dome)).issubset(set(reference_entries(supp)))
    # All results and numeric phrases in the current main draft are retained in
    # the publication main text; only section/figure labels and provenance IDs move.
    numeric_anchors = [
        '0.477 (conditional position-cluster interval 0.311-0.627)',
        '0.400 (0.268-0.547)', '0.771 (0.570-0.922)', '0.746 (0.561-0.903)',
        '10/12, 14/16, 8/9, 1/8, 0/10 and 2/14',
        '0.867 (SD 0.083)', 'prevalence 0.169', 'Jaccard overlap 0.20',
        'ROC-AUC 0.851 and pooled AP 0.465', 'ROC-AUC to 0.726',
        '0.153-0.638', '0.137-0.536', '0.335-0.826', '0.375-0.799',
        '0.439-0.493', '0.750-0.832', 'median 0.848 and range 0.838-0.857',
        '-4.68 (IQR -5.63 to -4.06)', '0.74 (0.68-0.82)', '2.82 units',
        '20 of the 69', '18 AM-only', '0.383', '0.714',
        '228 had pathogenic reference labels', '164 ClinVar, 63 LOVD and 10 Cornelis',
    ]
    for required in numeric_anchors:
        assert required in main, required
    checks['main_numeric_anchor_checks'] = len(numeric_anchors)
    for required in ['-8.389 replaced it as the main VESM cutoff after that run',
                     'All 31 offsets', '0.432', '0.465', 'max_iter=10000',
                     'tol=1e-6', 'tie_tol=1e-12', 'code cell 65', 'markdown cell 66']:
        assert required in supp, required
    for required in ['not prospectively registered', 'post hoc',
                     'neighbouring-residue', 'not calibrated probabilities',
                     'do not establish biological mechanisms',
                     'does not establish that ESM1b under-calls',
                     'clinical freeze and reassessment dates',
                     'did not constitute a complete from-scratch primary refit']:
        assert required in main, required
    for text in [main, supp, dome]:
        assert not re.search(r'supervisor|this draft|this revision|Figure S1', text, re.I)
    assert 'where disagreement occurs' not in main
    assert 'regional disagreement rates' in abstract
    for label in [1, 2, 3]:
        assert '**Table ' + str(label) + '.' in main
    for label in [1, 2]:
        assert '**Figure ' + str(label) + '.' in main
    for label in [1, 2, 3, 4]:
        assert '**Table S' + str(label) + '.' in supp
    assert 'Supplementary Table S5.' in supp
    assert supp.count('![') == 0
    assert main.count('![') == 2
    for name, original in [
        ('ecd1_direction.png', CHECKPOINT / 'figure1_ecd1.png'),
        ('model_comparison.png', ROOT / 'manuscript/figures/figure1.png'),
    ]:
        assert sha(OUT / 'figures' / name) == sha(original)
    checks['frozen_figures_copied_unchanged'] = 2
    checks['old_verifier_sha256'] = sha(CHECKPOINT / 'verify_dome_summary.py')
    checks['scientific_results_changed'] = False
    return checks, frozen_sources


if __name__ == '__main__':
    print(json.dumps(verify_documents()[0], indent=2))
