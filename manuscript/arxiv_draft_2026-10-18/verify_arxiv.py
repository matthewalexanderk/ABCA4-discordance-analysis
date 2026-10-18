"""Read-only edition checks. These do not certify human approval or refit models."""
from pathlib import Path
import csv
import hashlib
import importlib.util
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'manuscript/publication_draft_2026-10-18'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tables(text):
    return re.findall(r'(?m)^\| .*?(?:\n\| .*?)*$', text)


def verify():
    checks = {}
    protected = json.loads((HERE / 'checkpoint_hashes.json').read_text())
    for path, expected in protected.items():
        assert sha(ROOT / path) == expected, ('checkpoint changed', path)
    checks['checkpoint_files_preserved'] = len(protected)
    manifest = json.loads((BASE / 'document_manifest.json').read_text())
    for path, expected in manifest['source_report_hashes'].items():
        assert sha(ROOT / path) == expected, ('scientific evidence changed', path)
    checks['frozen_source_report_hashes'] = len(manifest['source_report_hashes'])
    # Keep the historical verifier intact and execute its existing checks.
    spec = importlib.util.spec_from_file_location('publication_checkpoint_verifier', BASE / 'verify_documents.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prior_checks, _ = module.verify_documents()
    checks['checkpoint_verifier_passed'] = bool(prior_checks)
    main, supp, dome = [(HERE / p).read_text() for p in
                        ['ABCA4_manuscript.md', 'ABCA4_supplement.md', 'dome_summary_table.md']]
    main_tables = tables(main)
    prior_tables = tables((BASE / 'ABCA4_manuscript.md').read_text())
    assert len(main_tables) == len(prior_tables) == 4
    assert [main_tables[i] for i in [0, 1, 3]] == [prior_tables[i] for i in [0, 1, 3]]
    assert tables(supp)[:4] == tables((BASE / 'ABCA4_supplement.md').read_text())[:4]
    checks['unchanged_result_tables'] = 7
    checks['result_tables_reoriented_without_value_changes'] = 1
    assert module.table_source(dome) == module.table_source(supp, True)
    rows = [s for s in module.table_source(dome).splitlines()
            if s.startswith('| ') and not s.startswith(('| Item |', '| ---'))]
    assert len(rows) == 21
    checks['paired_dome_rows'] = len(rows)
    for text in [main, supp, dome]:
        assert '[to complete' not in text
        assert '20 of the 69' not in text
        assert '18 AM-only' not in text
        assert 'All 11 lay within' not in text
        assert 'Kennedy WB' not in text
        assert 'probability threshold' not in text
    assert 'including ECD1' in main
    assert 'private' in main.split('## Data and code availability', 1)[1]
    for text in [main, supp]:
        assert ('score scale between folds' in text or 'fold-specific' in text)
        assert 'neighbouring' in text
    for required in ['not prospectively registered', 'post hoc',
                     'not calibrated probabilities', 'do not establish biological mechanisms',
                     'did not constitute a complete from-scratch primary refit']:
        assert required in main, required
    # Verify every Table 2B cell against the frozen reports directly.
    def saved(path, key, value):
        with (ROOT / path).open(newline='') as stream:
            return next(r for r in csv.DictReader(stream) if r[key] == value)
    metric_rows = [saved('report/performance.csv', '', 'joint'),
                   saved('report_extended/performance.csv', '', 'joint'),
                   saved('report_penalised/penalised_performance.csv', 'candidates', '133'),
                   saved('report_penalised/penalised_performance.csv', 'candidates', '148')]
    fields = ['MCC', 'F1', 'sensitivity', 'specificity', 'precision', 'balanced accuracy']
    expected = ['| Procedure | Candidates | MCC | F1 score | Sensitivity (recall) | Specificity | Precision | Balanced accuracy |',
                '| --- | --- | --- | --- | --- | --- | --- | --- |']
    procedures = [('Subset search, baseline', '133'), ('Subset search, designated primary', '148'),
                  ('Penalised regression', '133'), ('Penalised regression', '148')]
    for (procedure, candidates), saved_metrics in zip(procedures, metric_rows):
        expected.append('| ' + procedure + ' | ' + candidates + ' | ' +
                        ' | '.join(f'{float(saved_metrics[field]):.3f}' for field in fields) + ' |')
    assert main_tables[2] == '\n'.join(expected)
    # Both performance panels must use the same procedure rows and candidate counts.
    panel_keys = lambda table: [line.split('|')[1:3] for line in table.splitlines()[2:]]
    assert panel_keys(main_tables[1]) == panel_keys(main_tables[2])
    checks['table_2_panels_have_matching_procedure_rows'] = True
    checks['table_2b_saved_metric_cells'] = 24
    for name, expected in manifest['figure_hashes'].items():
        assert sha(HERE / 'figures' / name) == expected
    checks['unchanged_figures'] = len(manifest['figure_hashes'])
    return checks


def verify_registry():
    count = 0
    with (HERE / 'claims.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            raw = (HERE / row['document']).read_text()
            line = raw.splitlines()[int(row['line']) - 1]
            assert hashlib.sha256(raw.encode()).hexdigest() == row['document_sha256']
            assert hashlib.sha256(line.encode()).hexdigest() == row['line_sha256']
            assert row['text'] in line
            assert hashlib.sha256(row['text'].encode()).hexdigest() == row['text_sha256']
            assert row['human_verification_status'] == 'pending'
            for path in json.loads(row['evidence_paths']):
                assert (ROOT / path).is_file(), path
            count += 1
    return {'bound_inventory_entries': count, 'human_verified_entries': 0}


def verify_pdf():
    from pypdf import PdfReader
    import pdfplumber
    metadata = json.loads((HERE / 'arxiv_metadata.json').read_text())
    assert not metadata['submission_ready']
    assert metadata['authors_in_order'] is None
    assert metadata['source_sha256'] == sha(HERE / 'ABCA4_manuscript.md')
    metadata['title'].encode('ascii')
    metadata['abstract'].encode('ascii')
    path = HERE / metadata['upload_candidate']
    reader = PdfReader(path)
    assert not reader.is_encrypted
    root = reader.trailer['/Root']
    assert '/OpenAction' not in root and '/AA' not in root
    assert '/JavaScript' not in root.get('/Names', {})
    assert reader.metadata.title == metadata['title']
    fonts = {}
    for page in reader.pages:
        assert '/AA' not in page
        for ref in page['/Resources'].get('/Font', {}).values():
            font = ref.get_object()
            assert font['/Subtype'] != '/Type3'
            descriptor = font.get('/FontDescriptor')
            assert descriptor is not None, font
            descriptor = descriptor.get_object()
            assert any(k in descriptor for k in ['/FontFile', '/FontFile2', '/FontFile3']), font
            fonts[str(font['/BaseFont'])] = str(font['/Subtype'])
    texts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ''
            assert 'Draft for author review' in text
            assert '\ufffd' not in text and '\x00' not in text
            assert not [c for c in page.chars if c['x0'] < 40 or c['x1'] > page.width - 40
                        or c['top'] < 35 or c['bottom'] > page.height - 20]
            texts.append(text)
    table_page = next(i for i, text in enumerate(texts) if 'Table 2B.' in text)
    assert all(word in texts[table_page] for word in ['MCC', 'Balanced', 'accuracy', 'Candidates', 'Specificity', 'Precision'])
    for value in ['0.586', '0.648', '0.875', '0.832', '0.515', '0.854',
                  '0.593', '0.654', '0.838', '0.522', '0.856',
                  '0.600', '0.660', '0.843', '0.530', '0.859',
                  '0.573', '0.636', '0.822', '0.500', '0.849']:
        assert value in texts[table_page], value
    assert 'Supplementary Table S5.' in '\n'.join(texts)
    assert metadata['abstract'] == ' '.join((HERE / 'ABCA4_manuscript.md').read_text().split('## Abstract\n\n', 1)[1].split('\n\n**Keywords:**', 1)[0].split())
    return dict(pages=len(texts), pdf_sha256=sha(path), embedded_fonts=fonts,
                encrypted=False, javascript_actions_found=False,
                table_2b_caption_and_all_rows_page=table_page + 1,
                page_text_and_bounds_passed=True, submission_ready=False)


if __name__ == '__main__':
    import sys
    checks = verify()
    checks['registry'] = verify_registry()
    if '--pdf' in sys.argv:
        checks['pdf'] = verify_pdf()
    print(json.dumps(checks, indent=2))
