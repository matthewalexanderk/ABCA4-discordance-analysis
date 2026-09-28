#!/usr/bin/env python3
"""Reproduce the exploratory ECD1 findings recorded in analysis_plan.md.

EXPLORATORY. Run after the confirmatory analysis was complete and locked. Nothing here enters
the confirmatory model, the fingerprint, or any confirmatory claim — the filename says so
deliberately. Section 6 adds ECD1 to the model as a feature, on the supervisor's request of
2026-09-28; ECD1 was found by looking at these outcomes, so that model is exploratory too and
gets no verdict and no p-value (analysis_plan.md, "Supervisor revisions").

It exists because those findings are currently prose in analysis_plan.md, and prose carrying
hardcoded numbers is exactly what drifted three times in this project. Running this regenerates
every number quoted there, so the claims can be checked rather than trusted.

Needs the cached external data: python fetch_external.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, spearmanr
from sklearn.metrics import roc_auc_score

import abca4_core as core

EXTERNAL = Path("external")
ECD1_LABEL = "ECD1 ({}-{})".format(*core.ECD1_RANGE)


def load_regions() -> dict:
    """Domain boundaries from the cached UniProt entry, not from memory."""
    u = json.loads((EXTERNAL / "uniprot_P78363.json").read_text())
    topo, tm, dom = [], [], []
    for f in u["features"]:
        s, e = f["location"]["start"]["value"], f["location"]["end"]["value"]
        if f["type"] == "Topological domain":
            topo.append((s, e, f.get("description", "")))
        elif f["type"] == "Transmembrane":
            tm.append((s, e))
        elif f["type"] == "Domain":
            dom.append((s, e, f.get("description", "")))
    return {"topo": topo, "tm": tm, "dom": dom, "length": u["sequence"]["length"]}


def classify(p: int, R: dict) -> str:
    for s, e, d in R["dom"]:
        if s <= p <= e:
            return d.replace("ABC transporter ", "NBD")
    for s, e in R["tm"]:
        if s <= p <= e:
            return "transmembrane"
    for s, e, d in R["topo"]:
        if s <= p <= e:
            if d == "Extracellular":
                return (ECD1_LABEL if (s, e) == tuple(core.ECD1_RANGE) else
                        "ECD2 (1398-1727)" if e == 1727 else "small extracellular loop")
            return "cytoplasmic"
    return "unassigned"


def plddt_map() -> dict:
    """Per-residue pLDDT: the B-factor column of the CA atoms."""
    pdb = next(EXTERNAL.glob("AF-P78363-F1-model_v*.pdb"))
    return {int(l[22:26]): float(l[60:66]) for l in pdb.read_text().splitlines()
            if l.startswith("ATOM") and l[12:16].strip() == "CA"}


def available() -> bool:
    """True when the cached external data is present."""
    return (EXTERNAL / "uniprot_P78363.json").exists() and any(
        EXTERNAL.glob("AF-P78363-F1-model_v*.pdb"))


def report() -> int:
    """Print the full exploratory ECD1 report. Callable from a notebook."""
    if not available():
        print("external/ is not populated. This section needs the cached UniProt and\n"
              "AlphaFold data. Run:  python fetch_external.py\n"
              "Everything else in this notebook runs without it.")
        return 1

    R, pl = load_regions(), plddt_map()
    print(f"UniProt P78363, {R['length']} aa · AlphaFold pLDDT for {len(pl)} residues\n")

    cohorts = core.build_cohorts(core.load_inputs())
    sel = cohorts["selection"].copy()
    sel["region"] = sel["position"].map(lambda p: classify(p, R))
    sel["ecd1"] = sel["position"].between(*core.ECD1_RANGE)
    sel["y"] = (sel["direction"] == "AM_direction").astype(int)
    sel["plddt"] = sel["position"].map(pl)

    pos = sel.groupby("position").agg(region=("region", "first"), ecd1=("ecd1", "first"),
                                      am=("direction", lambda s: (s == "AM_direction").any()))
    ct = pos.groupby("region")["am"].agg(AM="sum", total="count")
    ct["pct_AM"] = (ct.AM / ct.total * 100).round(1)
    print("1. Positions by region, primary cohort\n")
    print(ct.sort_values("total", ascending=False).to_string(), "\n")

    a = int((pos.ecd1 & pos.am).sum());  b = int((pos.ecd1 & ~pos.am).sum())
    c = int((~pos.ecd1 & pos.am).sum()); d = int((~pos.ecd1 & ~pos.am).sum())
    orr, p = fisher_exact([[a, b], [c, d]])
    print(f"2. ECD1 vs rest      {a}/{a+b} = {a/(a+b)*100:.1f}%  vs  "
          f"{c}/{c+d} = {c/(c+d)*100:.1f}%   OR {orr:.1f}, Fisher p = {p:.3g}")

    e1, e2 = ct.loc[ECD1_LABEL], ct.loc["ECD2 (1398-1727)"]
    orr2, p2 = fisher_exact([[int(e1.AM), int(e1.total - e1.AM)],
                             [int(e2.AM), int(e2.total - e2.AM)]])
    print(f"3. ECD1 vs ECD2      {int(e1.AM)}/{int(e1.total)} = {e1.pct_AM}%  vs  "
          f"{int(e2.AM)}/{int(e2.total)} = {e2.pct_AM}%   OR {orr2:.1f}, Fisher p = {p2:.3g}")

    merged = cohorts["merged"]
    m = merged[merged[["Consurf_score", "esm1b", "am"]].notna().all(axis=1)]
    r1, _ = spearmanr(m["Consurf_score"], m["esm1b"])
    r2, _ = spearmanr(m["Consurf_score"], m["am"])
    lab = m[m["Significance"].isin(["Pathogenic", "Benign", "Likely benign", "Likely pathogenic"])]
    g = lab.groupby(lab["Significance"].str.contains("athogenic"))["Consurf_score"].mean()
    # The labels come from every source in the analysis cohort (ClinVar, LOVD, Cornelis, gnomAD),
    # so they are called labelled pathogenic / benign rather than ClinVar.
    print(f"\n4. ConSurf convention   rho vs ESM1b {r1:+.3f}, vs AlphaMissense {r2:+.3f}, "
          f"labelled pathogenic {g.get(True, float('nan')):+.3f} / benign {g.get(False, float('nan')):+.3f}")
    print(f"   -> higher Consurf_score = {'LESS' if r1 > 0 else 'MORE'} conserved")

    print("\n5. pLDDT by region")
    for name, (s, e) in [("ECD1", core.ECD1_RANGE), ("ECD2", (1398, 1727)),
                         ("NBD1", (929, 1160)), ("NBD2", (1938, 2170))]:
        v = pd.Series({k: x for k, x in pl.items() if s <= k <= e})
        print(f"   {name:<6} mean {v.mean():>5.1f}  median {v.median():>5.1f}  "
              f"below 70: {(v < 70).mean()*100:>4.1f}%")

    # Select from the untouched cohort: sel now carries helper columns (y among them) that
    # must never be offered to feature selection.
    F = core.select_features(cohorts["selection"])["primary"]
    assert sel["plddt"].notna().all(), "AlphaFold model does not cover every cohort position"
    sel["ecd1"] = sel["ecd1"].astype(float)
    ecd1_model(sel, F)
    return 0


def within_fold_region_cv(sel: pd.DataFrame, features: list[str]) -> dict:
    """Nested CV where each outer fold picks its own region from its training positions.

    Adding the ECD1 indicator and rerunning nested CV is optimistic: ECD1 was chosen after
    seeing every fold's labels, test folds included. Here the choice is made again inside each
    outer fold, from training positions only: the region with the highest share of positions
    holding an AlphaMissense-only variant. Its indicator is then added to the five features.
    The gain over the five-feature model is the fairer estimate of what a region feature adds.
    """
    X, y, groups = core.build_xy(sel, features)
    aucs, picked = [], []
    for tr, te in core.outer_splits(X, y, groups):
        train = sel.iloc[tr]
        rate = (train.groupby("position")
                .agg(region=("region", "first"),
                     am=("direction", lambda d: (d == "AM_direction").any()))
                .groupby("region")["am"].mean())
        best = rate.idxmax()
        Xr = X.assign(region_flag=(sel["region"] == best).astype(float))
        search = core.inner_search(Xr.iloc[tr], y.iloc[tr], groups.iloc[tr])
        aucs.append(roc_auc_score(y.iloc[te], search.predict_proba(Xr.iloc[te])[:, 1]))
        picked.append(best)
    return {"aucs": aucs, "picked": picked}


def ecd1_model(sel: pd.DataFrame, features: list[str]) -> None:
    """Section 6: ECD1 as a sixth feature, retrained (analysis_plan.md, "Supervisor revisions").

    Replaces a log-likelihood comparison of penalised, class-weighted fits on the training data,
    which was not a likelihood-ratio test and said nothing about held-out performance.
    """
    with_ecd1 = features + ["ecd1"]
    base = core.nested_cv(sel, features)
    upper = core.nested_cv(sel, with_ecd1)
    fair = within_fold_region_cv(sel, features)

    def line(name: str, aucs: list[float]) -> str:
        diff = np.array(aucs) - np.array(base["aucs"])
        extra = "" if aucs is base["aucs"] else \
            f"   change {diff.mean():+.3f} ± {diff.std(ddof=1):.3f} (same five folds)"
        return f"   {name:<34} ROC-AUC {np.mean(aucs):.3f} ± {np.std(aucs, ddof=1):.3f}{extra}"

    print("\n6. ECD1 as a feature (EXPLORATORY: ECD1 was found by looking at these outcomes)\n")
    print("   Held-out ROC-AUC, nested CV, mean ± SD over the five outer folds")
    print(line("five features", base["aucs"]))
    print(line("+ ECD1 (upper bound)", upper["aucs"]))
    print(line("+ region chosen inside each fold", fair["aucs"]))
    print(f"   regions chosen by the five folds: {', '.join(fair['picked'])}")
    print("   The upper bound is optimistic: every test fold's labels helped choose ECD1.")

    # Base model's held-out performance inside and outside ECD1, pooled out-of-fold predictions.
    inside = sel["ecd1"] == 1
    y = (sel["direction"] == "AM_direction").astype(int)
    for name, m in (("inside ECD1", inside), ("outside ECD1", ~inside)):
        if y[m].nunique() == 2:
            auc = roc_auc_score(y[m], base["oof"][m])
            print(f"   five-feature model {name:<13} ROC-AUC {auc:.3f}  "
                  f"({int(y[m].sum())} of {int(m.sum())} variants AlphaMissense-only)")

    # The coefficient. 23 of the 28 AlphaMissense-only positions lie in ECD1, so the L2 fit's
    # penalty does much of the work; Firth's fit stays finite under near-separation.
    print("\n   ECD1 coefficient, standardised, 1,000 position resamples (95% interval)")
    for estimator in ("firth", "l2"):
        b = core.bootstrap_coefficients(sel, with_ecd1, estimator=estimator).loc["ecd1"]
        print(f"   {estimator:<6} mean {b['mean']:+.2f}  [{b['CI_2.5%']:+.2f}, {b['CI_97.5%']:+.2f}]")

    # Does ECD1 only stand in for AlphaFold's confidence there? Refit Firth with pLDDT added.
    fit = lambda cols: (core.make_firth_pipeline()                       # noqa: E731
                        .fit(sel[cols], y).named_steps["clf"].coef_[0][cols.index("ecd1")])
    b0, b1 = fit(with_ecd1), fit(with_ecd1 + ["plddt"])
    print(f"   Firth, whole cohort: ECD1 {b0:+.2f} without pLDDT, {b1:+.2f} with it "
          f"(change {b1 - b0:+.2f})")


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
