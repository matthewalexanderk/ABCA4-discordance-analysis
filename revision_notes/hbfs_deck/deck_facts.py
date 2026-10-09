"""The numbers the changed slides may state, each read from one named place.

Two sources, both produced by the committed notebook and neither recomputed here:
- the report tables in report/ (one row and one column per fact), and
- the notebook's saved text outputs, for the counts it prints but does not save as a table (the label sources in
  B2, the cohort steps and the two tools' calls in B3, the frozen search settings in B1, the ECD1 table in H).
Nothing here reads the data files or the labels; the outputs are parsed as text.
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # the repository, wherever it is checked out
IMPL = ROOT / "revision_planning_2026-10-05/implementation_2026-10-07"
REP = IMPL / "report"
NOTEBOOK = IMPL / "ABCA4_discordance_analysis_reviewable.ipynb"


def _outputs():
    # every saved text output of the notebook, in cell order, as one string
    nb = json.loads(NOTEBOOK.read_text())
    parts = []
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            parts.append("".join(o.get("text", "")) + "".join(o.get("data", {}).get("text/plain", "")))
    return "\n".join(parts)


def _one(pattern, text):
    # exactly one match, so a changed output stops the check rather than matching something else
    found = re.findall(pattern, text, re.M)
    assert len(found) == 1, (pattern, found)
    return found[0]


def facts():
    out = _outputs()
    perf = pd.read_csv(REP / "performance.csv", index_col=0)
    tools = pd.read_csv(REP / "raw_tool_metrics.csv", index_col=0)
    abl = pd.read_csv(REP / "family_ablation.csv", index_col="family")
    paired = pd.read_csv(REP / "conditional_paired_ranges.csv").set_index(["comparison", "metric"])
    choices = pd.read_csv(REP / "outer_choices.csv")
    shap = pd.read_csv(REP / "SHAP_interpretation.csv", index_col="feature")
    pres = json.loads((REP / "presentation_data.json").read_text())
    joint = choices[choices["procedure"] == "joint"].set_index("fold")
    f = {}

    # B2: label sources, from the table with totals and the table of percentages within each label
    for src in ("ClinVar", "Cornelis et al., 2022", "LOVD", "gnomAD"):
        b, p, v, t = map(int, _one(rf"^{re.escape(src)}\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)$", out))
        f[f"{src} benign"], f[f"{src} pathogenic"], f[f"{src} VUS"], f[f"{src} total"] = b, p, v, t
        label_pct = out.split("Percent of each label", 1)[1]
        bp, pp, vp = map(float, re.search(rf"^{re.escape(src)}\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", label_pct, re.M).groups())
        f[f"{src} % of benign"], f[f"{src} % of pathogenic"], f[f"{src} % of VUS"] = bp, pp, vp
    srcs = ("ClinVar", "Cornelis et al., 2022", "LOVD", "gnomAD")
    f["benign labels"] = sum(f[f"{s} benign"] for s in srcs)
    f["pathogenic labels, non-COSMIC"] = sum(f[f"{s} pathogenic"] for s in srcs)

    # B3: cohort steps, the two tools' calls and the discordant cohort
    for key, label in [("annotated", "Annotated"), ("after COSMIC", "After removing COSMIC"),
                       ("labelled", "After removing VUS"), ("one call", "Exactly one pathogenic call"),
                       ("cohort", "Primary: excluding gnomAD discordance")]:
        f[key] = int(_one(rf"^\d+\s+{re.escape(label)}\s+(\d+)$", out))
    f["COSMIC removed"] = f["annotated"] - f["after COSMIC"]
    f["VUS removed"] = f["after COSMIC"] - f["labelled"]
    f["gnomAD removed"] = f["one call"] - f["cohort"]
    am_true, esm_true = (int(x) for x in _one(r"^True\s+\d+\s+\d+\s+(\d+)\n^All\s+\d+\s+(\d+)\s+\d+$", out))
    f["AM share pathogenic"] = am_true / f["labelled"]
    f["ESM1b share pathogenic"] = esm_true / f["labelled"]
    for key, label in [("positions", "positions"), ("AM-only", "AM-only"), ("ESM1b-only", "ESM1b-only"),
                       ("AM-only positions", "positions with AM-only")]:
        f[key] = int(_one(rf"^{re.escape(label)}\s+(\d+)$", out))
    vus, disc = map(int, _one(r"VUS description only: (\d+) variants; discordant calls: (\d+)", out))
    f["VUS"], f["VUS discordant"], f["VUS discordant share"] = vus, disc, disc / vus

    # B1 and C: frozen search settings and the candidate count
    sizes = _one(r"^sizes\s+\(([\d, ]+)\)$", out)
    f["sizes"] = [int(s) for s in sizes.split(",")]
    for key in ("seed", "initial_multi", "iterations", "trials", "proposals"):
        f[key] = int(_one(rf"^{key}\s+(\d+)$", out))
    f["correlation"] = float(_one(r"^correlation\s+([\d.]+)$", out))
    f["vif_ceiling"] = float(_one(r"^vif_ceiling\s+([\d.]+)$", out))
    f["candidates"] = sum(int(x) for x in re.findall(r"^(?:[A-Z][\w -]+?)\s{2,}(\d+)$",
                                                    out.split("Eligible columns", 1)[1].split("family  \\", 1)[0], re.M))
    f["max masks"] = f["candidates"] + f["initial_multi"] + f["iterations"] * f["trials"]
    f["C values"] = sorted({float(c) for c in re.findall(r"^\d\s+\w+\s+([\d.]+)\s+[\d.]+\s+\w+$", out, re.M)})

    # H: the ECD1 table and its boundaries
    for region, key in (("ECD1", "ECD1"), ("Other regions", "other")):
        v, a, p, pa = _ecd1_row(out, region)
        f[f"{key} variants"], f[f"{key} AM-only"], f[f"{key} positions"], f[f"{key} AM-only positions"] = v, a, p, pa
    lo, hi = map(int, _one(r"residues (\d+)–(\d+)", out))
    f["ECD1 start"], f["ECD1 end"] = lo, hi

    # G1: held-out performance (report/performance.csv)
    for proc in perf.index:
        for col in perf.columns:
            f[f"{proc} {col}"] = perf.loc[proc, col]
    f["fold ROC-AUC min"] = joint["outer ROC-AUC"].min()
    f["fold ROC-AUC max"] = joint["outer ROC-AUC"].max()
    pens = perf.loc[["L1", "L2", "elastic_net", "unpenalised"], "ROC-AUC mean"]
    f["penalty ROC-AUC min"], f["penalty ROC-AUC max"] = pens.min(), pens.max()

    # G2: selection stability
    f["distinct features"] = pres["distinct_retained_features"]
    f["mean Jaccard"] = pres["mean_jaccard"]
    f["fold choices"] = [(joint.loc[k, "penalty"], joint.loc[k, "C"]) for k in sorted(joint.index)]
    for feat in ("ECD1_membership", "d_Amide-Ring", "Aro", "d_Covalent", "HP:7.00"):
        f[f"{feat} kept"] = int(shap.loc[feat, "retained folds"])
        f[f"{feat} active"] = int(shap.loc[feat, "nonzero folds"])

    # G4: family ablation and its paired range
    dm = "Domain membership"
    f["ECD1 removed delta"] = abl.loc[dm, "mean delta"]
    f["ECD1 removed ROC-AUC"] = abl.loc[dm, "reduced ROC-AUC mean"]
    f["ECD1 removed folds higher"] = int((abl.loc[dm, [f"fold {k} delta" for k in range(1, 6)]] > 0).sum())
    others = abl.drop(index=dm)["mean delta"]
    f["other removals delta min"], f["other removals delta max"] = others.min(), others.max()
    row = paired.loc[(f"without {dm} minus joint", "ROC-AUC")]
    f["ECD1 removed range low"], f["ECD1 removed range high"] = row["2.5%"], row["97.5%"]

    # G7: the two tools against the reference labels
    for tool in tools.index:
        f[f"{tool} ROC-AUC"], f[f"{tool} AP"] = tools.loc[tool, "ROC-AUC"], tools.loc[tool, "AP"]
    f["labelled pathogenic share"] = tools.loc["AlphaMissense", "positive prevalence"]
    f["labelled pathogenic"] = int(tools.loc["AlphaMissense", "pathogenic labels"])
    f["labelled variants"] = int(tools.loc["AlphaMissense", "variants"])
    return f


def _ecd1_row(out, region):
    # H prints the table wrapped in two halves: region, variants, AM-only variants, positions | positions with AM-only
    first = re.findall(rf"^\d\s+{re.escape(region)}\s+(\d+)\s+(\d+)\s+(\d+)\s*\\?$", out, re.M)
    assert len(first) == 1, (region, first)
    idx = 0 if region == "ECD1" else 1
    second = re.findall(r"positions with AM-only\s*\n((?:\d\s+\d+\s*\n?)+)", out)
    assert len(second) == 1, second
    pa = [int(line.split()[1]) for line in second[0].strip().splitlines()][idx]
    return (*map(int, first[0]), pa)


if __name__ == "__main__":
    for k, v in facts().items():
        print(f"{k:40} {v}")
