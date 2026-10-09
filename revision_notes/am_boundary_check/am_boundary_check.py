"""Read-only check of the AlphaMissense pathogenic boundary.

The project calls AM pathogenic at am >= 0.564 on the stored (4-decimal) score. The official README says
likely_pathogenic is am > 0.564 on the unrounded score, and the released file carries that call as am_class.
This compares the project's call with the released class for every variant, follows each difference through
the same cohort steps as load_data() in the notebook, and reports which steps would change.
It reads the inputs only, writes nothing into the repository, and fits no model.
Run from anywhere:  ~/.venvs/abca4/bin/python revision_notes/am_boundary_check/am_boundary_check.py
The output of the run on 2026-10-09 is in am_boundary_check_output.txt beside this file.
"""
from pathlib import Path

import pandas as pd

# the repository root is two levels above this file
INP = Path(__file__).resolve().parents[2] / "revision_planning_2026-10-05/implementation_2026-10-07/inputs"
features = pd.read_csv(INP / "ABCA4_mutations_annotated_with_features.csv",
                       usecols=["Variant", "Significance", "Source", "Position"])
esm = pd.read_csv(INP / "ESM1b-P78363.csv").rename(columns={"variant": "Variant", "score": "esm1b"})[["Variant", "esm1b"]]
am = pd.read_csv(INP / "AlphaMissense_aa_substitutions_P78363.tsv", sep="\t", comment="#").rename(
    columns={"protein_variant": "Variant", "am_pathogenicity": "am"})[["Variant", "am", "am_class"]]
# the same 1:1 joins as the notebook
data = features.merge(esm, on="Variant", how="left", validate="1:1").merge(am, on="Variant", how="left", validate="1:1")
assert len(data) == 3915 and data[["am", "esm1b", "am_class"]].notna().all().all()

data["am_call_current"] = data.am >= 0.564                      # the project's rule
classes = set(am.am_class)
assert classes == {"benign", "ambiguous", "pathogenic"}, classes  # this file's spelling of the README's classes
data["am_call_released"] = data.am_class == "pathogenic"         # AlphaMissense's own call, on unrounded scores
data["esm_call"] = data.esm1b <= -7.5


def cohort_steps(d, call):
    """The notebook's steps for one AM call column; returns per-variant membership and outcome."""
    curated = (d.Source != "COSMIC") & (d.Significance != "VUS")
    discordant = curated & (d[call] != d.esm_call)
    primary = discordant & (d.Source != "gnomAD")
    outcome = d[call].astype(int).where(discordant)
    return curated, discordant, primary, outcome


cur = cohort_steps(data, "am_call_current")
rel = cohort_steps(data, "am_call_released")
for name, i in [("curated", 0), ("discordant", 1), ("primary", 2)]:
    data[f"{name}_current"], data[f"{name}_released"] = cur[i], rel[i]
data["outcome_current"], data["outcome_released"] = cur[3], rel[3]

print("AM classes in the file:", sorted(classes))
print("Variants where the project's call differs from the released class:",
      int((data.am_call_current != data.am_call_released).sum()), "of", len(data))
print("Annotated variants stored at exactly 0.564:", int((data.am == 0.564).sum()))

# the table the user asked for: every annotated variant at the boundary or with a differing call
show = data.loc[(data.am == 0.564) | (data.am_call_current != data.am_call_released)]
cols = ["Variant", "Position", "Source", "Significance", "am", "am_class", "esm1b",
        "am_call_current", "am_call_released", "esm_call", "curated_current",
        "discordant_current", "discordant_released", "primary_current", "primary_released",
        "outcome_current", "outcome_released"]
pd.set_option("display.width", 250, "display.max_columns", 30)
print(show[cols].to_string(index=False))

# all 7 boundary substitutions in the AM file, annotated or not
allam = am.loc[am.am == 0.564]
allam = allam.assign(in_annotated=allam.Variant.isin(features.Variant))
print("\nAll substitutions in the AM file stored at 0.564:\n", allam.to_string(index=False))


def counts(curated, discordant, primary, outcome, d):
    p = d.loc[primary]
    return {"curated": int(curated.sum()), "discordant": int(discordant.sum()), "primary": int(primary.sum()),
            "primary positions": p.Position.nunique(), "AM-direction": int(outcome[primary].sum()),
            "AM-direction positions": p.loc[outcome[primary] == 1, "Position"].nunique()}


print("\nCohort counts:")
print(pd.DataFrame({"current rule (>= 0.564)": counts(*cur, data), "released am_class": counts(*rel, data)}))
