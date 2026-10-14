#!/usr/bin/env python3
"""Fetch and pin the external reference data the exploratory findings rest on.

The three source data files are tracked and checksummed, and every notebook prints their
SHA-256 at the top. Two other sources were not held to that standard: UniProt domain
boundaries and AlphaFold per-residue confidence, both used to produce the ECD1 findings in
analysis_plan.md. Without a record, those findings cannot be reproduced from this repository,
and the version question is not hypothetical — AlphaFold DB has already moved from v4 (now a
404) to v6.

This caches both under inputs/external/, records URL, access date, size and SHA-256 for each, and
verifies the cache on demand.

MissenseDB (v2.0, Xu, Kovacs, Portelli, Malik and Ascher; doi:10.5281/zenodo.20926851; CC BY 4.0)
supplies the VESM scores for the AlphaMissense vs VESM version of the analysis. Its raw position
records and the VESM table derived from them go under inputs/missensedb/, with their own
provenance file, because inputs/external/provenance.json is one of the inputs the ESM1b run is
pinned to and must not change.

    python fetch_external.py            # fetch what is missing, write provenance
    python fetch_external.py --force    # re-fetch even if cached
    python fetch_external.py --missensedb  # fetch MissenseDB, derive inputs/missensedb/VESM-P78363.csv
    python fetch_external.py --verify   # checksum the cache against the record, exit 1 on drift
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("inputs/external")  # the notebook reads its inputs from inputs/
PROVENANCE = OUT / "provenance.json"
ACCESSION = "P78363"

UNIPROT = ("uniprot_P78363.json",
           f"https://rest.uniprot.org/uniprotkb/{ACCESSION}.json"
           "?fields=ft_topo_dom,ft_transmem,ft_domain,ft_region,length",
           "UniProt entry: topological domains, transmembrane helices, ABC transporter "
           "domains, regions and sequence length. Source of the ECD1/ECD2/NBD boundaries.")
AF_API = f"https://alphafold.ebi.ac.uk/api/prediction/{ACCESSION}"

MDB_OUT = Path("inputs/missensedb")
MDB_PROVENANCE = MDB_OUT / "provenance.json"
MDB_API = "https://biosig.lab.uq.edu.au/missense_db/api/db"
MDB_RAW = "missensedb_P78363_positions.json"
VESM_TABLE = "VESM-P78363.csv"
ABCA4_LENGTH = 2273  # residues in the canonical P78363 sequence


def sha256(path: Path) -> str:
    """SHA-256 of a file's bytes, read in 1 MB blocks. Defined here so the script does not
    depend on abca4_core.py, which is no longer on master."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def get(url: str, dest: Path) -> None:
    with urllib.request.urlopen(url, timeout=120) as r:
        dest.write_bytes(r.read())


def record(path: Path, url: str, note: str, extra: dict | None = None) -> dict:
    return {"url": url, "note": note,
            "accessed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bytes": path.stat().st_size, "sha256": sha256(path), **(extra or {})}


def fetch(force: bool) -> int:
    OUT.mkdir(exist_ok=True)
    prov = json.loads(PROVENANCE.read_text()) if PROVENANCE.exists() else {}

    name, url, note = UNIPROT
    dest = OUT / name
    if force or not dest.exists():
        print(f"  fetching {name}")
        get(url, dest)
    prov[name] = record(dest, url, note)
    print(f"  {name:<34} {dest.stat().st_size:>9,} B  {prov[name]['sha256'][:16]}…")

    # AlphaFold's file name carries a version, so ask the API which one is current rather than
    # guessing. Guessing is how the first attempt at this hit a 404 on v4.
    print(f"  querying {AF_API}")
    with urllib.request.urlopen(AF_API, timeout=120) as r:
        meta = json.loads(r.read())
    entry = meta[0] if isinstance(meta, list) else meta
    pdb_url, version = entry["pdbUrl"], entry.get("latestVersion")
    af_name = Path(pdb_url).name
    dest = OUT / af_name
    if force or not dest.exists():
        print(f"  fetching {af_name}")
        get(pdb_url, dest)
    prov[af_name] = record(
        dest, pdb_url,
        "AlphaFold predicted structure. Per-residue pLDDT is the B-factor column of the CA "
        "atoms; used to test whether the ECD1 finding is an artefact of model confidence.",
        {"model_version": version,
         "model_created": entry.get("modelCreatedDate"),
         "uniprot_range": f"{entry.get('uniprotStart')}-{entry.get('uniprotEnd')}"})
    print(f"  {af_name:<34} {dest.stat().st_size:>9,} B  {prov[af_name]['sha256'][:16]}…")

    PROVENANCE.write_text(json.dumps(prov, indent=2, sort_keys=True) + "\n")
    print(f"\n  provenance written to {PROVENANCE} ({len(prov)} source(s))")
    return 0


def fetch_missensedb(force: bool) -> int:
    """Cache MissenseDB's per-substitution scores for ABCA4 and derive the VESM table.

    The protein-level endpoint returns only position summaries, so each of the 2,273 positions is
    requested on its own (one request at a time, with a short pause, to keep the load on the
    server small). The VESM table keeps the layout of ESM1b-P78363.csv (variant, score, pos) so
    the two comparators are read the same way.
    """
    MDB_OUT.mkdir(exist_ok=True)
    prov = json.loads(MDB_PROVENANCE.read_text()) if MDB_PROVENANCE.exists() else {}
    with urllib.request.urlopen(f"{MDB_API}/info", timeout=120) as r:
        version = json.loads(r.read()).get("version")

    raw_path = MDB_OUT / MDB_RAW
    if force or not raw_path.exists():
        print(f"  fetching {ABCA4_LENGTH} positions from MissenseDB {version}")
        positions = {}
        for pos in range(1, ABCA4_LENGTH + 1):
            url = f"{MDB_API}/position/{ACCESSION}/{pos}"
            for attempt in range(5):
                try:
                    with urllib.request.urlopen(url, timeout=60) as r:
                        positions[str(pos)] = json.loads(r.read())
                    break
                except OSError:
                    time.sleep(2 * (attempt + 1))  # back off, then retry
            else:
                raise RuntimeError(f"MissenseDB position {pos} failed five times")
            time.sleep(0.05)
        raw_path.write_text(json.dumps(positions))
    prov[MDB_RAW] = record(
        raw_path, f"{MDB_API}/position/{ACCESSION}/<1..{ABCA4_LENGTH}>",
        "MissenseDB position records for ABCA4: AlphaMissense, VESM (3B) and VESPA scores for "
        "all 19 substitutions, DSSP, pLDDT, ligand proximity and mapped PDB structures. "
        "CC BY 4.0; doi:10.5281/zenodo.20926851.",
        {"database_version": version})

    # One row per substitution, in position order then alphabetical order of the new residue.
    positions = json.loads(raw_path.read_text())
    rows = []
    for pos in range(1, ABCA4_LENGTH + 1):
        entry = positions[str(pos)][0]
        for alt, score in sorted(entry["vesm_scores"].items()):
            rows.append(f"{entry['ref_aa']}{pos}{alt},{score},{pos}")
    table = MDB_OUT / VESM_TABLE
    table.write_text("variant,score,pos\n" + "\n".join(rows) + "\n")
    prov[VESM_TABLE] = record(
        table, f"derived from {MDB_RAW}",
        "VESM (3B) raw scores for every ABCA4 substitution, lower meaning more damaging, as "
        "with ESM1b. Derived by fetch_external.py from the MissenseDB records.",
        {"database_version": version})
    for name in (MDB_RAW, VESM_TABLE):
        print(f"  {name:<34} {prov[name]['bytes']:>9,} B  {prov[name]['sha256'][:16]}…")
    MDB_PROVENANCE.write_text(json.dumps(prov, indent=2, sort_keys=True) + "\n")
    print(f"\n  provenance written to {MDB_PROVENANCE} ({len(prov)} source(s))")
    return 0


def verify() -> int:
    if not PROVENANCE.exists():
        print(f"FAIL: {PROVENANCE} not found. Run without --verify first.")
        return 1
    # Both caches are checked: the ESM1b-era external files and the MissenseDB files.
    prov = {OUT / k: v for k, v in json.loads(PROVENANCE.read_text()).items()}
    if MDB_PROVENANCE.exists():
        prov |= {MDB_OUT / k: v for k, v in json.loads(MDB_PROVENANCE.read_text()).items()}
    problems = []
    for path, rec in prov.items():
        name = str(path)
        if not path.exists():
            problems.append(f"MISSING   {name}")
            continue
        got = sha256(path)
        if got != rec["sha256"]:
            problems.append(f"CHANGED   {name}: recorded {rec['sha256'][:16]}…, "
                            f"on disk {got[:16]}…")
        else:
            print(f"  OK        {name:<34} {rec['sha256'][:16]}…  "
                  f"accessed {rec['accessed_utc'][:10]}")
    if problems:
        print("\n" + "\n".join("  " + p for p in problems))
        print("\nThe cached external data no longer matches what the findings were computed\n"
              "from. Either restore the cache or re-derive the findings and update both.")
        return 1
    print(f"\nPASS — {len(prov)} external source(s) match their recorded checksums.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="re-fetch even if already cached")
    ap.add_argument("--verify", action="store_true", help="checksum the cache, do not fetch")
    ap.add_argument("--missensedb", action="store_true",
                    help="fetch the MissenseDB records and derive the VESM table")
    args = ap.parse_args()
    if args.verify:
        return verify()
    return fetch_missensedb(args.force) if args.missensedb else fetch(args.force)


if __name__ == "__main__":
    sys.exit(main())
