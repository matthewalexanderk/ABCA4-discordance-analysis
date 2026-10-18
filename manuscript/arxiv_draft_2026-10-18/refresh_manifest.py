"""Record checks of the existing arXiv review PDF; never fit models or rebuild it."""
import importlib.metadata
import json
import platform
from pathlib import Path
from verify_arxiv import HERE, sha, verify, verify_registry, verify_pdf


def main():
    checks = verify()
    checks['registry'] = verify_registry()
    checks['pdf'] = verify_pdf()
    files = [p for p in HERE.rglob('*') if p.is_file()
             and '__pycache__' not in p.parts and p.name != 'document_manifest.json']
    record = dict(
        prepared_date_local='2026-10-18', timezone='Australia/Brisbane',
        status='draft_for_author_review', submission_ready=False,
        author_details_deferred_by_user=True, new_model_fits=False,
        original_publication_checkpoint_preserved=True,
        checks=checks,
        visual_review=dict(pages_reviewed=checks['pdf']['pages'], actor='assistant',
                           table_2b_caption_and_rows_together=True,
                           note='All pages reviewed in rendered contact sheets; performance-table pages rechecked after matching panel orientation and column widths.'),
        python=platform.python_version(),
        document_packages={p: importlib.metadata.version(p) for p in
                           ['reportlab', 'pdfplumber', 'pypdf', 'Pillow']},
        file_hashes={str(p.relative_to(HERE)): sha(p) for p in sorted(files)},
        verification_limits=['No full primary-search refit', 'No independent validation',
                             'Claim inventory is not full claim verification',
                             'Human verification and final approval remain pending'],
    )
    target = HERE / 'document_manifest.json'
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(target)


if __name__ == '__main__':
    main()
