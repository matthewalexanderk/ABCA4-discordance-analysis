"""Read-only checks for this edition; hashes do not certify scientific support."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = HERE.parent / 'arxiv_draft_2026-10-18'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tables(text):
    return re.findall(r'(?m)^\| .*?(?:\n\| .*?)*$', text)


def verify(pdf=False):
    protected = json.loads((HERE/'checkpoint_hashes.json').read_text())
    for path, value in protected.items():
        assert sha(ROOT/path) == value, ('Protected evidence changed', path)
    main = (HERE/'ABCA4_manuscript.md').read_text()
    supp = (HERE/'ABCA4_supplement.md').read_text()
    assert tables(main) == tables((BASE/'ABCA4_manuscript.md').read_text())
    assert tables(supp)[:4] == tables((BASE/'ABCA4_supplement.md').read_text())[:4]
    dome = (HERE/'dome_summary_table.md').read_text()
    dome_rows = [r for r in dome.splitlines() if r.startswith('|')]
    assert len([r for r in dome_rows if not r.startswith(('| Item |', '| ---'))]) == 21
    assert tables(dome) == tables(supp)[4:]
    old_rows = [r for r in (BASE/'dome_summary_table.md').read_text().splitlines() if r.startswith('|')]
    assert [r for r in dome_rows if not r.startswith('| Confidence |')] == [r for r in old_rows if not r.startswith('| Confidence |')]
    assert '2.5th and 97.5th percentiles of 2,000' in main
    assert 'pooled held-out ROC-AUC and AP, not uncertainty about the primary mean' in supp
    manifest = json.loads((HERE/'figure_manifest.json').read_text())
    for path, value in manifest['source_sha256'].items():
        assert sha(ROOT/path) == value
    for name, value in manifest['exports'].items():
        assert sha(HERE/'figures'/name) == value
    reviews = json.loads((HERE/'human_reviews.json').read_text())['reviews']
    counts = {}
    with (HERE/'claims.csv').open() as stream:
        for row in csv.DictReader(stream):
            raw = (HERE/row['document']).read_text()
            line = raw.splitlines()[int(row['line'])-1]
            assert hashlib.sha256(raw.encode()).hexdigest() == row['document_sha256']
            assert hashlib.sha256(line.encode()).hexdigest() == row['line_sha256']
            assert row['text'] in line
            digest = hashlib.sha256(row['text'].encode()).hexdigest()
            assert digest == row['text_sha256']
            status = row['human_verification_status']
            review = reviews.get(row['document']+':'+digest, {})
            assert status == review.get('status', 'pending')
            assert status in ('pending', 'verified', 'needs_revision', 'not_applicable')
            if status != 'pending':
                assert all(review.get(k) for k in ('reviewer', 'date', 'rationale'))
            if status == 'verified':
                assert review.get('evidence')
            for path in json.loads(row['evidence_paths']):
                assert (ROOT/path).is_file()
            counts[status] = counts.get(status, 0)+1
    with (HERE/'feature_dictionary.csv').open() as stream:
        features = list(csv.DictReader(stream))
    assert len(features) == 148
    assert all(r['MI_discrete'] in ('true', 'false') for r in features)
    record = {'protected_hashes_checked': len(protected), 'result_tables_unchanged': 8,
              'dome_rows': 21, 'feature_rows': 148, 'human_review_statuses': counts,
              'model_refits': 0, 'submission_ready': False}
    if pdf:
        spec = importlib.util.spec_from_file_location('prior_pdf_checks', BASE/'verify_arxiv.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        module.HERE = HERE
        record['pdf'] = module.verify_pdf()
        # Searchable descriptions supplement raster images; do not claim tagged PDF.
        from pypdf import PdfReader
        reader = PdfReader(HERE/'ABCA4_arxiv_review.pdf')
        text = '\n'.join(p.extract_text() for p in reader.pages)
        assert text.count('Figure description:') == 2
        record['pdf']['searchable_figure_descriptions'] = 2
        record['pdf']['tagged_accessibility_certified'] = False
    return record


if __name__ == '__main__':
    print(json.dumps(verify('--pdf' in sys.argv), indent=2))
