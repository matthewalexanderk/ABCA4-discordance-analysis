#!/usr/bin/env python3
"""Reproduce the exploratory ECD1 findings recorded in analysis_plan.md.

EXPLORATORY. Run after the confirmatory analysis was complete and locked. Nothing here enters
the model, the fingerprint, or any confirmatory claim — the filename says so deliberately.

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
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

import abca4_core as core

EXTERNAL = Path("external")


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
                return ("ECD1 (43-646)" if e == 646 else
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
        print("external/ is not populated — this section needs the cached UniProt and\n"
              "AlphaFold data. Run:  python fetch_external.py\n"
              "Everything else in this notebook runs without it.")
        return 1

    R, pl = load_regions(), plddt_map()
    print(f"UniProt P78363, {R['length']} aa · AlphaFold pLDDT for {len(pl)} residues\n")

    sel = core.build_cohorts(core.load_inputs())["selection"].copy()
    sel["region"] = sel["position"].map(lambda p: classify(p, R))
    sel["ecd1"] = sel["position"].between(43, 646)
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

    e1, e2 = ct.loc["ECD1 (43-646)"], ct.loc["ECD2 (1398-1727)"]
    orr2, p2 = fisher_exact([[int(e1.AM), int(e1.total - e1.AM)],
                             [int(e2.AM), int(e2.total - e2.AM)]])
    print(f"3. ECD1 vs ECD2      {int(e1.AM)}/{int(e1.total)} = {e1.pct_AM}%  vs  "
          f"{int(e2.AM)}/{int(e2.total)} = {e2.pct_AM}%   OR {orr2:.1f}, Fisher p = {p2:.3g}")

    merged = core.build_cohorts(core.load_inputs())["merged"]
    m = merged[merged[["Consurf_score", "esm1b", "am"]].notna().all(axis=1)]
    r1, _ = spearmanr(m["Consurf_score"], m["esm1b"])
    r2, _ = spearmanr(m["Consurf_score"], m["am"])
    lab = m[m["Significance"].isin(["Pathogenic", "Benign", "Likely benign", "Likely pathogenic"])]
    g = lab.groupby(lab["Significance"].str.contains("athogenic"))["Consurf_score"].mean()
    print(f"\n4. ConSurf convention   rho vs ESM1b {r1:+.3f}, vs AlphaMissense {r2:+.3f}, "
          f"ClinVar pathogenic {g.get(True, float('nan')):+.3f} / benign {g.get(False, float('nan')):+.3f}")
    print(f"   -> higher Consurf_score = {'LESS' if r1 > 0 else 'MORE'} conserved")

    print("\n5. pLDDT by region")
    for name, (s, e) in [("ECD1", (43, 646)), ("ECD2", (1398, 1727)),
                         ("NBD1", (929, 1160)), ("NBD2", (1938, 2170))]:
        v = pd.Series({k: x for k, x in pl.items() if s <= k <= e})
        print(f"   {name:<6} mean {v.mean():>5.1f}  median {v.median():>5.1f}  "
              f"below 70: {(v < 70).mean()*100:>4.1f}%")

    F = core.select_features(core.build_cohorts(core.load_inputs())["selection"])["primary"]
    X = sel[F].apply(pd.to_numeric, errors="coerce")
    keep = X.notna().all(axis=1) & sel["plddt"].notna()
    X, s2 = X[keep], sel[keep]
    base = StandardScaler().fit_transform(X)
    pz = StandardScaler().fit_transform(s2[["plddt"]])
    ec = s2[["ecd1"]].astype(float).values
    fit = lambda M: LogisticRegression(l1_ratio=0, solver="lbfgs", class_weight="balanced",
                                       max_iter=5000, C=core.PERM_C).fit(M, s2.y)
    ll = lambda mo, M: float(np.sum(s2.y * np.log(mo.predict_proba(M)[:, 1] + 1e-12)
                                    + (1 - s2.y) * np.log(mo.predict_proba(M)[:, 0] + 1e-12)))
    print("\n6. Nested models (log-likelihood)")
    prev = None
    for name, M in [("5 features", base), ("+ pLDDT", np.c_[base, pz]),
                    ("+ ECD1", np.c_[base, ec]), ("+ pLDDT + ECD1", np.c_[base, pz, ec])]:
        v = ll(fit(M), M)
        print(f"   {name:<18} {v:>8.1f}" + ("" if prev is None else f"   ({v - prev:+.1f} vs 5 features)"))
        prev = v if name == "5 features" else prev
    both, wo = np.c_[base, pz, ec], np.c_[base, pz]
    print(f"   ECD1 on top of pLDDT: {ll(fit(wo), wo):.1f} -> {ll(fit(both), both):.1f} "
          f"({ll(fit(both), both) - ll(fit(wo), wo):+.1f})")
    return 0


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
