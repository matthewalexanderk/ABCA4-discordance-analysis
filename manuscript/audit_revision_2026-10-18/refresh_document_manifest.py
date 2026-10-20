"""Validate an editorial build before refreshing its manifest, or check it read-only.

Run with the bundled document Python. The immutable reference is the manifest at
75f7750; only the explicitly listed editorial files may differ. Scientific tables
are compared as document text by verify_revision, never recalculated here.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

from verify_revision import HERE, ROOT, sha, verify

BASE_COMMIT = '75f7750a909bf704ec767c4646582adeef9a70f0'
EDITABLE = {
    'ABCA4_arxiv_review.pdf', 'ABCA4_manuscript.md', 'ABCA4_supplement.md',
    'README.md', 'action_status.json', 'arxiv_metadata.json',
    'build_claim_registry.py', 'citation_followup.json', 'claims.csv',
    'dome_summary_table.md', 'evidence_index.json', 'sources.json',
    'verify_revision.py',
}
ADDED = {
    'build_word.py', 'ABCA4_manuscript_and_supplement.docx',
    'word_manifest.json', 'refresh_document_manifest.py',
}


def refresh(visual_record):
    baseline = json.loads(subprocess.check_output(
        ['git', 'show', f'{BASE_COMMIT}:{HERE.relative_to(ROOT)}/document_manifest.json'],
        cwd=ROOT, text=True))
    immutable = {p: value for p, value in baseline['file_hashes'].items() if p not in EDITABLE}
    for path, value in immutable.items():
        assert sha(HERE/path) == value, ('Unapproved package change', path)
    checks = verify(pdf=True)
    word = json.loads((HERE/'word_manifest.json').read_text())
    assert sha(HERE/word['output']) == word['output_sha256']
    assert sha(HERE/'build_word.py') == word['builder_sha256']
    for path, value in word['sources'].items():
        assert sha(HERE/path) == value, ('Word source binding changed', path)
    # A dated record is supplied only after reviewing actual final renders.
    visual = json.loads(Path(visual_record).read_text())
    assert visual['date_local'] and visual['reviewer'] and visual['scope']
    for kind, path in [('pdf', 'ABCA4_arxiv_review.pdf'),
                       ('word', word['output'])]:
        item = visual[kind]
        assert item['artifact_sha256'] == sha(HERE/path)
        assert item['all_pages_reviewed'] is True
        assert item['pages_reviewed'] == list(range(1, item['page_count']+1))
    assert visual['pdf']['page_count'] == checks['pdf']['pages']
    tests = subprocess.run([sys.executable, str(HERE/'test_review_ledger.py'), '-v'],
                           cwd=ROOT, capture_output=True, text=True, check=True)
    count = re.search(r'Ran (\d+) tests?', tests.stderr)
    assert count, 'Ledger test count missing'
    names = set(baseline['file_hashes']) | ADDED
    record = {
        'date_local': visual['date_local'], 'timezone': 'Australia/Brisbane',
        'status': 'draft_for_author_review', 'submission_ready': False,
        'baseline_commit': BASE_COMMIT, 'model_refits': 0,
        'checks': checks, 'immutable_package_hashes_checked': len(immutable),
        'ledger_tests': {'passed': int(count.group(1)),
                         'scope': 'Synthetic fixtures: review persistence, changed-text invalidation and incomplete-approval rejection; rerun during this refresh'},
        'visual_review': visual, 'python': platform.python_version(),
        'document_packages': {p: importlib.metadata.version(p) for p in
                              ['reportlab', 'pdfplumber', 'pypdf', 'Pillow', 'python-docx']},
        'file_hashes': {p: sha(HERE/p) for p in sorted(names)},
        'limits': [
            'No complete primary-search refit or independent validation',
            'Human claim verification remains pending; no sign-off inferred',
            'Original clinical/feature provenance and rights remain unresolved',
            'PDF untagged; accessible descriptions/data supplied separately',
            'No submission, public release, commit or push',
        ],
    }
    (HERE/'document_manifest.json').write_text(json.dumps(record, indent=2)+'\n')
    return verify(pdf=True, manifest=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--visual-record', type=Path)
    args = parser.parse_args()
    if args.refresh:
        if not args.visual_record:
            parser.error('--refresh requires --visual-record after final page inspection')
        result = refresh(args.visual_record)
    else:
        result = verify(pdf=True, manifest=True)
    print(json.dumps(result, indent=2))
