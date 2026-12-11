"""Descriptive tables behind the call-rate statements of the results.

Call rates by domain, the share of ESM1b-only variants outside ECD1 and
in AlphaMissense's ambiguous band, and the call rates over the 2,648
labelled variants before the gnomAD exclusion. Reads only the supplied
table and the derived score and domain tables; nothing is fitted. Every
figure is a count or a share of labelled variants (COSMIC,
uncertain-significance and gnomAD-labelled variants excluded unless
stated) and is descriptive: variants at one position are not
independent, and the counts do not show which tool is correct. Writes
results/domain_call_rates.csv and results/call_rate_summary.csv.
Usage:
python3 -I scripts/make_call_rate_tables.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# pandas holds the variant table and the result tables.
import pandas as pd

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Cohort construction (imported after the path edit, hence the noqa
# marker).
from abca4_discordance import cohort as C  # noqa: E402

# Lower edge of AlphaMissense's ambiguous band; the upper edge is the
# 0.564 cutoff.
AMBIGUOUS_LOW = 0.34
# Domains with a table row each.
DOMAINS = ("ECD1", "ECD2", "TMD", "NBD1", "NBD2")
# Result tables are written here.
OUT = ROOT / "results"


def main() -> None:
    """Write the domain call-rate table and the call-rate summary."""
    # Supplied table with both tools' scores.
    table, am, esm, flags, descriptors = C.read_inputs(ROOT)
    # Remove COSMIC and uncertain-significance variants.
    t = table[table["Source"] != "COSMIC"].copy()
    t = t[~t["Significance"].isin(C.EXCLUDED_SIGNIFICANCE)]
    # Attach each tool's score and its pathogenic call.
    t["am_score"] = t["Variant"].map(am)
    t["esm_score"] = t["Variant"].map(esm)
    assert not t[["am_score", "esm_score"]].isna().any().any()
    t["am_call"] = t["am_score"] >= C.AM_CUTOFF
    t["esm_call"] = t["esm_score"] <= C.ESM_CUTOFF
    # All 2,648 variants before the gnomAD exclusion.
    all_2648 = t.copy()
    assert len(all_2648) == 2648, len(all_2648)
    # Labelled cohort: drop gnomAD-labelled variants, attach domain
    # flags.
    lab = t[t["Source"] != "gnomAD"].merge(
        flags[["Position", *C.FLAG_COLUMNS]], on="Position", how="left")
    assert len(lab) == 905
    assert not lab[list(C.FLAG_COLUMNS)].isna().any().any()
    # Labels are pathogenic or benign after the exclusions.
    lab["pathogenic"] = lab["Significance"].str.contains("athogenic")
    assert set(lab["Significance"]) <= {"Pathogenic", "Benign"}, set(
        lab["Significance"])

    # Result rows, one per group.
    rows = []
    # One row per domain and one for everything outside ECD1.
    groups = [(d, lab[d] == 1) for d in DOMAINS]
    groups.append(("outside ECD1", lab["ECD1"] == 0))
    for name, mask in groups:
        # Variants of the group and its pathogenic-labelled subset.
        sub = lab[mask]
        patho = sub[sub["pathogenic"]]
        rows.append({
            "group": name,
            "variants": len(sub),
            "pathogenic_labelled": len(patho),
            "share_labelled_pathogenic": len(patho) / len(sub),
            "am_called": sub["am_call"].mean(),
            "esm_called": sub["esm_call"].mean(),
            "am_called_among_pathogenic_labelled": patho["am_call"].mean(),
            "esm_called_among_pathogenic_labelled": patho["esm_call"].mean(),
        })
    pd.DataFrame(rows).to_csv(OUT / "domain_call_rates.csv", index=False)

    # One-tool calls in each direction.
    esm_only = lab[lab["esm_call"] & ~lab["am_call"]]
    am_only = lab[lab["am_call"] & ~lab["esm_call"]]
    # ESM1b-only variants whose AlphaMissense score is in the ambiguous
    # band.
    band = esm_only["am_score"].between(
        AMBIGUOUS_LOW, C.AM_CUTOFF, inclusive="left")
    summary = {
        "labelled_variants": len(lab),
        "labelled_with_gnomad": len(all_2648),
        "am_called_share_all_2648": all_2648["am_call"].mean(),
        "esm_called_share_all_2648": all_2648["esm_call"].mean(),
        "esm_only": len(esm_only),
        "esm_only_outside_ecd1": int((esm_only["ECD1"] == 0).sum()),
        "esm_only_in_am_ambiguous_band": int(band.sum()),
        "am_only": len(am_only),
        "am_only_in_ecd1": int((am_only["ECD1"] == 1).sum()),
        "am_only_labelled_pathogenic": int(am_only["pathogenic"].sum()),
    }
    pd.Series(summary).to_csv(OUT / "call_rate_summary.csv", header=["value"])
    # Show both tables.
    print(pd.DataFrame(rows).round(3).to_string())
    print(pd.Series(summary).round(3).to_string())


# Run only when executed as a script.
if __name__ == "__main__":
    # Write the tables.
    main()
