"""Unit tests for the data pipeline helpers.

They use small synthetic inputs only, so they run without any
downloaded data and write nothing outside a temporary folder. Written
with ``unittest`` so they run without extra packages and also under
pytest:

    python3 -I -m unittest discover -s tests
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# Standard-library tools for the fixtures and the local server.
import csv
import functools
import gzip
import hashlib
import http.server
import importlib.util
import os
import socketserver
import sys
import tempfile
import threading
import unittest
from pathlib import Path

# The pipeline scripts live in data_pipeline/.
PIPELINE = Path(__file__).resolve().parent.parent / "data_pipeline"
sys.path.insert(0, str(PIPELINE))


def load(name: str):
    """Import a pipeline script by file name; do not run main."""
    # Build and execute a module from the script path.
    spec = importlib.util.spec_from_file_location(
        name, PIPELINE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The pipeline scripts under test.
manifest_utils = load("manifest_utils")
flags = load("build_domain_flags")
seqcheck = load("crosscheck_sequence")
amcheck = load("crosscheck_alphamissense")
fetch_am = load("fetch_alphamissense")
fetch_up = load("fetch_uniprot")
esmcheck = load("crosscheck_esm1b")
esmlist = load("list_esm1b_calls")


def synthetic_features() -> list[dict]:
    """Return UniProt-like feature rows shaped as the script expects."""
    # Three extracellular segments (two large, one short loop) and the
    # two ABC transporter domains.
    rows = [
        {"type": "Topological domain", "description": "Extracellular",
         "start": 43, "end": 646},
        {"type": "Topological domain", "description": "Extracellular",
         "start": 721, "end": 730},
        {"type": "Topological domain", "description": "Extracellular",
         "start": 1398, "end": 1727},
        {"type": "Domain", "description": "ABC transporter 1",
         "start": 929, "end": 1160},
        {"type": "Domain", "description": "ABC transporter 2",
         "start": 1938, "end": 2170},
    ]
    # Twelve transmembrane helices.
    rows += [{"type": "Transmembrane", "description": "Helical",
              "start": 100 * i, "end": 100 * i + 20} for i in range(1, 13)]
    return rows


class ManifestTests(unittest.TestCase):
    """Tests of the manifest writer."""

    def test_rerun_does_not_duplicate_rows(self):
        """Writing the same row twice adds it once."""
        # A manifest in a temporary folder and one row.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.csv"
            row = {"file": "a.txt", "sha256": "abc", "bytes": 1}
            # First write adds, repeat adds nothing.
            self.assertEqual(manifest_utils.append_rows([row], path), 1)
            self.assertEqual(manifest_utils.append_rows([row], path), 0)
            # A changed hash is a new row.
            changed = dict(row, sha256="def")
            self.assertEqual(manifest_utils.append_rows([changed], path), 1)
            with path.open(newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)

    def test_header_has_all_fields(self):
        """The header lists every manifest field."""
        # A new manifest in a temporary folder gets a header.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.csv"
            manifest_utils.append_rows([{"file": "a", "sha256": "x"}], path)
            self.assertEqual(path.read_text().splitlines()[0],
                             ",".join(manifest_utils.FIELDS))


class DomainFlagTests(unittest.TestCase):
    """Tests of the domain interval builder."""

    def test_intervals_pick_the_two_large_extracellular_domains(self):
        """Only the two large extracellular segments become ECDs."""
        # Build the intervals from the synthetic features.
        intervals = flags.build_intervals(synthetic_features())
        self.assertEqual(intervals["ECD1"], [(43, 646)])
        self.assertEqual(intervals["ECD2"], [(1398, 1727)])
        self.assertEqual(len(intervals["TMD"]), 12)
        self.assertEqual(intervals["NBD1"], [(929, 1160)])
        self.assertEqual(intervals["RD1"], [(1155, 1279)])
        self.assertEqual(intervals["RD2"], [(2166, 2252)])

    def test_a_third_large_extracellular_domain_is_rejected(self):
        """Three large extracellular segments stop the script."""
        # Add a third large segment.
        rows = synthetic_features() + [{
            "type": "Topological domain", "description": "Extracellular",
            "start": 2000, "end": 2200}]
        with self.assertRaises(AssertionError):
            flags.build_intervals(rows)

    def test_wrong_helix_count_is_rejected(self):
        """Eleven helices instead of twelve stop the script."""
        # Remove one helix.
        rows = [r for r in synthetic_features()
                if not (r["type"] == "Transmembrane" and r["start"] == 100)]
        with self.assertRaises(AssertionError):
            flags.build_intervals(rows)

    def test_interval_ends_are_inclusive(self):
        """The first and last residue are inside; neighbours are not."""
        # Check the residues at and just outside the two ends.
        self.assertEqual(flags.inside(1155, [(1155, 1279)]), 1)
        self.assertEqual(flags.inside(1279, [(1155, 1279)]), 1)
        self.assertEqual(flags.inside(1154, [(1155, 1279)]), 0)
        self.assertEqual(flags.inside(1280, [(1155, 1279)]), 0)


class SequenceCheckTests(unittest.TestCase):
    """Tests of the sequence cross-check."""

    # A short toy sequence.
    SEQUENCE = "MKTAYIAK"

    def run_check(self, names, numbers=None, allow_identity=False):
        """Run the check on the toy sequence."""
        # Delegate to the script's function.
        return seqcheck.check_names("t", names, self.SEQUENCE, numbers,
                                    allow_identity)

    def test_clean_entries_pass(self):
        """Correct entries give a zero count for every problem."""
        # Two correct entries give no problems of any kind.
        res = self.run_check(["M1K", "T3A"], [1, 3])
        self.assertEqual({k: v for k, v in res.items() if k != "entries"},
                         {k: 0 for k in res if k != "entries"})

    def test_reference_mismatch_is_counted(self):
        """A wrong reference residue is counted."""
        # K at position 1 does not match the M of the sequence.
        self.assertEqual(self.run_check(["K1M"])["ref_mismatch"], 1)

    def test_out_of_range_and_unparsed(self):
        """A position beyond the end and a bad name are counted."""
        # Position 99 is beyond the sequence and 'oops' is not a name.
        res = self.run_check(["M99K", "oops"])
        self.assertEqual((res["out_of_range"], res["unparsed"]), (1, 1))

    def test_identity_rows_only_allowed_when_requested(self):
        """Reference equal to alternative is flagged unless allowed."""
        # M1M leaves the residue unchanged.
        self.assertEqual(self.run_check(["M1M"])["ref_equals_alt"], 1)
        self.assertEqual(
            self.run_check(["M1M"], allow_identity=True)["ref_equals_alt"], 0)

    def test_non_standard_residue_is_counted(self):
        """A residue outside the twenty amino acids is counted."""
        # X is not one of the twenty amino acids.
        self.assertEqual(self.run_check(["M1X"])["non_standard_residue"], 1)

    def test_position_column_mismatch(self):
        """A Position column that differs from the name is counted."""
        # The name says position 1 but the column says 2.
        self.assertEqual(
            self.run_check(["M1K"], [2])["position_column_mismatch"], 1)

    def test_coverage_detects_a_missing_substitution(self):
        """Coverage fails when one substitution is missing."""
        # A two-residue protein with all 19 alternatives at each site.
        sequence = "MK"
        full = [f"M1{a}" for a in "ACDEFGHIKLMNPQRSTVW"] + [
            f"K2{a}" for a in "ACDEFGHILMNPQRSTVWY"]
        self.assertTrue(seqcheck.coverage("t", full, sequence, False))
        self.assertFalse(seqcheck.coverage("t", full[:-1], sequence, False))


class AlphaMissenseCheckTests(unittest.TestCase):
    """Tests of the AlphaMissense cross-check."""

    def test_duplicates_counts_rows_beyond_the_first(self):
        """Repeated variants are counted beyond their first row."""
        # Two extra copies of A1B, then no repeats.
        self.assertEqual(amcheck.duplicates(["A1B", "A1C", "A1B", "A1B"]), 2)
        self.assertEqual(amcheck.duplicates(["A1B", "A1C"]), 0)


class EsmCallListTests(unittest.TestCase):
    """Tests of the per-variant ESM1b call table."""

    def test_rows_report_calls_agreement_and_distance(self):
        """Rows give calls, agreement and distance from the cutoff."""
        # Three variants: clearly pathogenic, borderline, clearly not.
        recomputed = {"A1B": -8.0, "A1C": -7.49966, "A1D": -3.0}
        export = {"A1B": -8.0, "A1C": -7.5, "A1D": -3.0}
        rows = {r["variant"]: r for r in
                esmlist.build_rows(["A1B", "A1C", "A1D"], recomputed, export)}
        self.assertEqual(rows["A1B"]["call_recomputed"], 1)
        self.assertEqual(rows["A1D"]["call_recomputed"], 0)
        # The borderline variant differs between the tables.
        self.assertEqual(rows["A1C"]["calls_agree"], 0)
        self.assertEqual(rows["A1C"]["hardware_sensitive"], 1)
        self.assertAlmostEqual(float(rows["A1D"]["distance_from_cutoff"]), 4.5)

    def test_a_variant_missing_a_score_raises(self):
        """A variant without a recomputed score is an error."""
        # A1B has an export score but no recomputed score.
        with self.assertRaises(KeyError):
            esmlist.build_rows(["A1B"], {}, {"A1B": 0.0})

    def test_only_the_variant_column_is_returned(self):
        """Reading the names does not return other columns."""
        # A table with a value in a column that must stay unread.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "table.csv"
            path.write_text("Variant,Significance,Source\nM1K,secret,x\n")
            self.assertEqual(esmlist.read_variants(path), ["M1K"])


class ManifestValidationTests(unittest.TestCase):
    """Tests of the manifest writer's input checks."""

    def manifest(self):
        """Return a manifest path inside a temporary folder."""
        # The folder is removed when the test ends.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Path(folder.name) / "manifest.csv"

    def test_unknown_field_is_rejected_before_writing(self):
        """An unknown column raises and writes nothing."""
        # A row with a misspelled column name.
        path = self.manifest()
        with self.assertRaises(ValueError):
            manifest_utils.append_rows(
                [{"file": "a", "sha256": "x", "license": "CC"}], path)
        self.assertFalse(path.exists())

    def test_row_without_file_or_hash_is_rejected(self):
        """A row lacking the file or the hash raises."""
        # Rows lacking the hash, then the file name.
        path = self.manifest()
        for bad in ({"sha256": "x"}, {"file": "a"}):
            with self.assertRaises(ValueError):
                manifest_utils.append_rows([bad], path)

    def test_rows_repeated_within_one_call_are_written_once(self):
        """Two identical rows in one call are written once."""
        # The same row passed twice in one call.
        path = self.manifest()
        row = {"file": "a", "sha256": "x"}
        self.assertEqual(manifest_utils.append_rows([row, dict(row)], path), 1)

    def test_empty_existing_manifest_gets_a_header(self):
        """An empty manifest file receives a header."""
        # An existing but empty manifest file.
        path = self.manifest()
        path.write_text("")
        manifest_utils.append_rows([{"file": "a", "sha256": "x"}], path)
        self.assertEqual(path.read_text().splitlines()[0],
                         ",".join(manifest_utils.FIELDS))

    def test_file_digests_match_digest(self):
        """File digests equal the digests of the same bytes."""
        # A small binary file and its digests.
        path = self.manifest().with_name("blob.bin")
        path.write_bytes(b"abc" * 1000)
        size, md5, sha = manifest_utils.file_digests(path)
        self.assertEqual((md5, sha), manifest_utils.digest(b"abc" * 1000))
        self.assertEqual(size, 3000)


class ExtractTests(unittest.TestCase):
    """Tests of the AlphaMissense extract function."""

    # Header line of the release file.
    HEADER = "uniprot_id\tprotein_variant\tam_pathogenicity\tam_class\n"

    def setUp(self):
        """Create a temporary folder for each test."""
        # Removed again when the test ends.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_gz(self, text: str) -> Path:
        """Write ``text`` as a gzipped file and return its path."""
        # Compress the text into a file in the temporary folder.
        path = self.folder / "in.tsv.gz"
        path.write_bytes(gzip.compress(text.encode()))
        return path

    def test_keeps_header_and_only_the_requested_accession(self):
        """The extract has the header and only the wanted protein."""
        # A release file with a comment, the header and two proteins.
        raw = self.write_gz(
            "# comment\n" + self.HEADER + "P78363\tM1A\t0.5\tambiguous\n"
            "Q00000\tM1A\t0.1\tbenign\nP78363\tM1C\t0.6\tpathogenic\n")
        out = self.folder / "out.tsv"
        rows, header = fetch_am.extract(raw, out, "P78363")
        self.assertEqual(rows, 2)
        self.assertEqual(header[0], "uniprot_id")
        lines = out.read_text().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(line.startswith(("uniprot_id", "P78363"))
                            for line in lines))

    def test_no_rows_raises_and_keeps_the_existing_derived_file(self):
        """No matching rows raises and leaves the old file intact."""
        # A release file without the wanted protein and an older output.
        raw = self.write_gz(self.HEADER + "Q00000\tM1A\t0.1\tbenign\n")
        out = self.folder / "out.tsv"
        out.write_text("previous good content\n")
        with self.assertRaises(RuntimeError):
            fetch_am.extract(raw, out, "P78363")
        self.assertEqual(out.read_text(), "previous good content\n")
        self.assertFalse(Path(str(out) + ".tmp").exists())

    def test_missing_header_raises(self):
        """A file without a header line raises."""
        # A release file with a row but no header line.
        raw = self.write_gz("P78363\tM1A\t0.5\tambiguous\n")
        with self.assertRaises(RuntimeError):
            fetch_am.extract(raw, self.folder / "out.tsv", "P78363")


class FeatureRowsTests(unittest.TestCase):
    """Tests of the UniProt feature flattening."""

    def test_features_without_positions_are_skipped(self):
        """Features lacking a start or end are left out."""
        # Three features: complete, open-ended and without a location.
        entry = {"features": [
            {"type": "Domain", "description": "d",
             "location": {"start": {"value": 1}, "end": {"value": 5}}},
            {"type": "Site", "location": {"start": {"value": 3},
                                          "end": {"value": None}}},
            {"type": "Region", "location": {}},
        ]}
        rows = fetch_up.feature_rows(entry)
        self.assertEqual(rows, [{"type": "Domain", "start": 1, "end": 5,
                                 "description": "d"}])


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static file handler that does not log each request."""

    def log_message(self, *args):
        """Ignore log messages."""
        # Nothing is printed.
        pass


class FetchAlphaMissenseTests(unittest.TestCase):
    """Run main() against a local server in a temporary folder."""

    def setUp(self):
        """Start a local file server and move to a temporary folder."""
        # A folder to serve from and a folder to work in.
        self.base = tempfile.TemporaryDirectory()
        self.addCleanup(self.base.cleanup)
        serve = Path(self.base.name) / "serve"
        work = Path(self.base.name) / "work"
        serve.mkdir()
        work.mkdir()
        # A tiny release file for the server to serve.
        rows = ["uniprot_id\tprotein_variant\tam_pathogenicity\tam_class",
                "P78363\tM1A\t0.5\tambiguous", "Q00000\tM1A\t0.1\tbenign"]
        self.gz = gzip.compress(("\n".join(rows) + "\n").encode())
        (serve / fetch_am.FILE_NAME).write_bytes(self.gz)
        # Serve it on a free local port.
        handler = functools.partial(QuietHandler, directory=str(serve))
        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.shutdown)
        self.addCleanup(self.httpd.server_close)
        # Point the script at the local server, restoring afterwards.
        self.saved = (fetch_am.DOWNLOAD_URL, fetch_am.EXPECTED_MD5)
        self.addCleanup(self.restore)
        fetch_am.DOWNLOAD_URL = (
            f"http://127.0.0.1:{self.httpd.server_address[1]}/"
            f"{fetch_am.FILE_NAME}")
        # Work in the temporary folder, returning afterwards.
        self.cwd = os.getcwd()
        self.addCleanup(os.chdir, self.cwd)
        os.chdir(work)

    def restore(self):
        """Restore the script's address and expected MD5."""
        # Put back the values saved in setUp.
        fetch_am.DOWNLOAD_URL, fetch_am.EXPECTED_MD5 = self.saved

    def run_main(self):
        """Run the script's main with its output discarded."""
        # Send standard output to the null device meanwhile.
        with open(os.devnull, "w") as quiet:
            old = sys.stdout
            sys.stdout = quiet
            try:
                return fetch_am.main()
            finally:
                sys.stdout = old

    def test_mismatch_discards_the_download_and_writes_no_manifest(self):
        """A wrong MD5 discards the download and records nothing."""
        # The server's file does not match the expected MD5.
        fetch_am.EXPECTED_MD5 = "0" * 32
        self.assertEqual(self.run_main(), 2)
        raw = fetch_am.RAW_DIR / fetch_am.FILE_NAME
        self.assertFalse(raw.exists())
        self.assertFalse(Path(str(raw) + ".part").exists())
        self.assertFalse(Path("data/manifest.csv").exists())

    def test_match_extracts_and_a_second_run_reuses_the_raw_file(self):
        """A matching MD5 extracts; a rerun reuses the raw file."""
        # Expect the served file's own MD5, then run twice.
        fetch_am.EXPECTED_MD5 = hashlib.md5(self.gz).hexdigest()
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(len(fetch_am.DERIVED.read_text().splitlines()), 2)
        # The second run succeeds and adds nothing to the manifest.
        self.assertEqual(self.run_main(), 0)
        with Path("data/manifest.csv").open(newline="") as handle:
            self.assertEqual(len(list(csv.DictReader(handle))), 2)

    def test_existing_raw_file_with_the_wrong_md5_is_refused(self):
        """A corrupted raw file is refused, not overwritten."""
        # A first successful run, then a corrupted raw file.
        fetch_am.EXPECTED_MD5 = hashlib.md5(self.gz).hexdigest()
        self.assertEqual(self.run_main(), 0)
        # Corrupt the raw file, then run again.
        (fetch_am.RAW_DIR / fetch_am.FILE_NAME).write_bytes(b"corrupt")
        self.assertEqual(self.run_main(), 2)


class ESM1bCompareTests(unittest.TestCase):
    """Tests of the ESM1b export versus recomputed comparison."""

    def test_identical_tables_pass(self):
        """Identical tables pass with zero difference."""
        # Two identical score tables.
        table = {"M1K": -7.836, "M1M": 0.0}
        result = esmcheck.compare(table, dict(table))
        self.assertTrue(result["passed"])
        self.assertEqual(result["max_diff"], 0.0)

    def test_rounding_sized_differences_pass(self):
        """Differences of rounding size pass."""
        # Scores that differ only by rounding to three decimals.
        export = {"M1K": -7.836, "M1R": -3.2}
        recomputed = {"M1K": -7.8364, "M1R": -3.1996}
        self.assertTrue(esmcheck.compare(export, recomputed)["passed"])

    def test_difference_above_tolerance_fails(self):
        """A difference above the tolerance fails."""
        # A difference of 0.02, above the tolerance of 0.005.
        result = esmcheck.compare({"M1K": -7.0}, {"M1K": -7.02})
        self.assertFalse(result["passed"])
        self.assertEqual(result["over_tolerance"], ["M1K"])

    def test_call_flip_at_the_cutoff_is_reported(self):
        """A call that changes at the cutoff is reported and fails."""
        # Scores on opposite sides of the -7.5 cutoff.
        result = esmcheck.compare({"M1K": -7.4996}, {"M1K": -7.5004})
        self.assertEqual(result["call_flips"], ["M1K"])
        self.assertFalse(result["passed"])

    def test_variants_missing_from_either_table_fail(self):
        """A variant present in only one table fails."""
        # M1R is in the export but not in the recomputed table.
        result = esmcheck.compare({"M1K": 0.0, "M1R": 0.0}, {"M1K": 0.0})
        self.assertEqual(result["only_export"], ["M1R"])
        self.assertFalse(result["passed"])

    def test_non_finite_scores_raise(self):
        """NaN and infinite scores raise an error."""
        # Each of NaN, infinity and negative infinity.
        for bad in ("nan", "inf", "-inf"):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "scores.csv"
                path.write_text(f"variant,score,pos\nM1K,{bad},1\n")
                with self.assertRaises(ValueError):
                    esmcheck.read_scores(path)

    def test_strict_cutoff_moves_the_flip(self):
        """A strict cutoff changes which variants would flip."""
        # Two variants straddling the cutoff in different ways.
        export = {"W1408G": -7.5, "Q1472Y": -7.5}
        recomputed = {"W1408G": -7.49966, "Q1472Y": -7.50043}
        result = esmcheck.compare(export, recomputed)
        self.assertEqual(result["call_flips"], ["W1408G"])
        self.assertEqual(result["strict_flips"], ["Q1472Y"])

    def test_hardware_sensitive_band_flags_without_failing(self):
        """Scores near the cutoff are flagged but do not fail."""
        # One score just below the cutoff, two far from it.
        table = {"A1B": -7.5004, "A1C": -7.6, "A1D": -7.4}
        result = esmcheck.compare(table, dict(table))
        self.assertEqual(result["hardware_sensitive"], ["A1B"])
        self.assertTrue(result["passed"])

    def test_repeated_variant_in_a_file_raises(self):
        """A variant repeated in one file raises an error."""
        # A file in which M1K appears twice.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.csv"
            path.write_text("variant,score,pos\nM1K,-1.0,1\nM1K,-2.0,1\n")
            with self.assertRaises(ValueError):
                esmcheck.read_scores(path)


# Run the tests when executed as a script.
if __name__ == "__main__":
    # Hand over to unittest.
    unittest.main()
