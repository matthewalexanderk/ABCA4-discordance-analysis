"""Regression checks for preservation and invalidation of human sign-off."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class LedgerTests(unittest.TestCase):
    def test_review_survives_rebuild_but_not_changed_claim(self):
        spec = importlib.util.spec_from_file_location('inventory', HERE/'build_claim_registry.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder); module.HERE = work
            module.DOCUMENTS = ('test.md',)
            (work/'sources.json').write_text('{"sources": []}')
            (work/'test.md').write_text('# Test\n\nA synthetic statement.\n')
            key = 'test.md:' + module.digest('A synthetic statement.')
            ledger = {'reviews': {key: {'status': 'verified', 'reviewer': 'Synthetic test fixture',
                      'date': '2000-01-01', 'rationale': 'Fixture only, not real author approval',
                      'evidence': ['Synthetic evidence locator']}}}
            ledger_text = json.dumps(ledger)
            (work/'human_reviews.json').write_text(ledger_text)
            module.build(); module.build()
            with (work/'claims.csv').open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['human_verification_status'], 'verified')
            self.assertEqual((work/'human_reviews.json').read_text(), ledger_text)
            (work/'test.md').write_text('# Test\n\nA changed synthetic statement.\n')
            module.build()
            with (work/'claims.csv').open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['human_verification_status'], 'pending')

    def test_incomplete_approval_rejected(self):
        spec = importlib.util.spec_from_file_location('inventory', HERE/'build_claim_registry.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder); module.HERE = work; module.DOCUMENTS = ('test.md',)
            (work/'sources.json').write_text('{"sources": []}')
            (work/'test.md').write_text('A synthetic statement.')
            (work/'human_reviews.json').write_text(json.dumps({'reviews': {
                'test.md:'+module.digest('A synthetic statement.'): {'status': 'verified'}}}))
            with self.assertRaises(ValueError):
                module.build()


if __name__ == '__main__':
    unittest.main()
