"""Builds the deck for the joint subset and model search by editing a COPY of the user's own 24-slide deck.

Only the slides that the new analysis touches are changed (4, 5, 6, 7, 11, 12, 13, 17 to 23). Every other slide, with its notes, is left
exactly as the user saved it. The new text, tables and figures follow the deck's own look (deck_helpers.py, the helpers that
built it). Every number comes from the saved report tables of the analysis. Nothing here reads the outcome or the labels.

Run from anywhere:  ~/.venvs/abca4/bin/python revision_notes/hbfs_deck/build_hbfs_deck.py
"""
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]  # the repository, wherever it is checked out
HERE = ROOT / "revision_notes/hbfs_deck"
sys.path.insert(0, str(ROOT / "revision_notes"))
sys.path.insert(0, str(HERE))
from deck_helpers import (AMBER_D, AMBER_T, DARK, MID, TEAL, TEAL_D, TEAL_T, MSO_ANCHOR, P, PH, T, card, fill, move,  # noqa: E402
                          one, picture, placeholder, qn, remove, remove_named, set_notes, set_title, table, takeaway,
                          textbox)
from pptx import Presentation  # noqa: E402

import figures_hbfs as FIG  # noqa: E402

BASE = ROOT / "revision_notes/deck_yours_2026-10-07_saved_in_powerpoint.pptx"
OUT = HERE / "ABCA4_AMvsESM_Matthew_hbfs.pptx"
FIGS = HERE / "figures"
FIGS.mkdir(exist_ok=True)
IMP = ROOT / "revision_planning_2026-10-05/implementation_2026-10-07"
REP = IMP / "report"
MAIN_CSV = ROOT / "ABCA4_mutations_annotated_with_features.csv"

base_sha = hashlib.sha256(BASE.read_bytes()).hexdigest()
assert base_sha.startswith("05f0aeeaafbdb166"), "the base deck is not the one the user saved on 2026-10-07"

# ------------------------------------------------------------------------------------------------ the saved results
perf = pd.read_csv(REP / "performance.csv", index_col=0)
oc = pd.read_csv(REP / "outer_choices.csv")
jc = oc[oc.procedure == "joint"].sort_values("fold")
coef = pd.read_csv(REP / "outer_coefficients.csv")
fam = pd.read_csv(REP / "family_ablation.csv")
shap_i = pd.read_csv(REP / "SHAP_interpretation.csv").set_index("feature")
raw = pd.read_csv(REP / "raw_tool_metrics.csv", index_col=0)
pair = pd.read_csv(REP / "conditional_paired_ranges.csv").set_index(["comparison", "metric"])
pdata = json.load(open(REP / "presentation_data.json"))

j = perf.loc["joint"]
auc, auc_sd, ap, prev = j["ROC-AUC mean"], j["ROC-AUC SD"], j["AP"], j["prevalence"]
fold_auc = [float(v) for v in jc["outer ROC-AUC"]]
assert min(fold_auc) > 0.5, "the takeaway says the ROC-AUC is above 0.5 in every fold"
n_am = int(j["TP"] + j["FN"])
assert (n_am, int(j["TN"] + j["FP"])) == (40, 197)

ret = {int(f): {x.strip() for x in s.split(";")} for f, s in zip(jc["fold"], jc["retained features"])}
col = "coefficient per training SD"
act = {f: set(coef[(coef["fold"] == f) & (coef[col] != 0)]["feature"]) for f in ret}
assert [len(act[f]) for f in sorted(ret)] == [int(v) for v in jc["active count"]]
assert [len(ret[f]) for f in sorted(ret)] == [int(v) for v in jc["retained count"]]
kept_n = Counter(f for s in ret.values() for f in s)
n_distinct = len(kept_n)
assert n_distinct == pdata["distinct_retained_features"] == 20
mean_jac = pdata["mean_jaccard"]
shown_inputs = sorted([f for f in kept_n if kept_n[f] >= 2], key=lambda f: (-kept_n[f], f.casefold()))
n_rest = sum(1 for f in kept_n if kept_n[f] < 2)
family_of = dict(zip(coef["feature"], coef["family"]))
SHORT = {"Structural environment and stability": "Structure / stability",
         "Amino-acid physicochemical properties": "Amino-acid properties"}
final_ret = set(pdata["final"]["retained"])
final_nonzero = [k for k, v in pdata["final"]["coefficients"].items() if v != 0]
assert len(final_ret) == 5 and len(final_nonzero) == 4
cfg = {int(r["fold"]): (r["penalty"], r["C"]) for _, r in jc.iterrows()}
pen_word = {"elastic_net": "elastic net", "L1": "L1", "L2": "L2"}

dom = fam[fam.family == "Domain membership"].iloc[0]
others = fam[fam.family != "Domain membership"]
assert dom["mean delta"] < 0 and (others["mean delta"] > 0).all()
dom_better = [k for k in range(1, 6) if dom[f"fold {k} delta"] > 0]
assert dom_better == [1, 3]
dom_pair = pair.loc[("without Domain membership minus joint", "ROC-AUC")]
assert dom_pair["2.5%"] < 0 < dom_pair["97.5%"]
ecd, nxt = shap_i.iloc[0], shap_i.iloc[1]
assert shap_i.index[0] == "ECD1_membership"
shap_ratio = ecd["mean abs SHAP all variants"] / nxt["mean abs SHAP all variants"]
am_t, es_t = raw.loc["AlphaMissense"], raw.loc["ESM1b"]
n_lab, n_path = int(am_t["variants"]), int(am_t["pathogenic labels"])
prev_t = float(am_t["positive prevalence"])
assert (n_lab, n_path) == (2648, 845)
pen_range = (perf.loc[["L1", "L2", "elastic_net", "unpenalised"], "ROC-AUC mean"].min(),
             perf.loc[["L1", "L2", "elastic_net", "unpenalised"], "ROC-AUC mean"].max())

minus = lambda x, d=3: f"{x:+.{d}f}".replace("-", "−")  # noqa: E731
spoken = lambda x: ("minus " if x < 0 else "plus ") + f"{abs(x):.2f}"  # noqa: E731


# ------------------------------------------------------------------------------------------------ small local helpers
def refill(sh, paras):
    """New text in an existing shape, with the same anchor and inset it already has."""
    bp = sh.text_frame._txBody.find(qn("a:bodyPr"))
    inset = int(bp.get("lIns", 91440)) / 914400
    fill(sh.text_frame, paras, sh.text_frame.vertical_anchor, inset)


def set_cell(cell, text):
    runs = cell.text_frame.paragraphs[0].runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def drop_picture(sl, name):
    sh = one(sl, name)
    rid = sh._element.blipFill.blip.rEmbed
    remove(sh)
    sl.part.drop_rel(rid)


def standard_title(sl, text):
    """The title as on the other slides: same place, same size (90% autofit), no leftover editing notes."""
    set_title(sl, text)
    ph = placeholder(sl, PH.TITLE, PH.CENTER_TITLE)
    move(ph, 0.34, 0.49, 9.32, 0.63)
    na = ph.text_frame._txBody.find(qn("a:bodyPr")).find(qn("a:normAutofit"))
    if na is not None:
        na.set("fontScale", "90000")
        na.attrib.pop("lnSpcReduction", None)


prs = Presentation(str(BASE))
S = {n: prs.slides[n - 1] for n in range(1, 25)}

# ================================================================================================ slide 5: the totals row
tb = one(S[5], "sources_table").table
cells = lambda r: [c.text_frame.text for c in tb.rows[r].cells]  # noqa: E731
body = [cells(r) for r in range(1, 5)]
num = lambda s: int(s.split(" ")[0].replace(",", ""))  # noqa: E731
assert sum(num(r[1]) for r in body) == 1803 and sum(num(r[2]) for r in body) == 845 and sum(num(r[4]) for r in body) == 3460
assert cells(5)[0] == "All sources"
set_cell(tb.rows[5].cells[0], "Non-COSMIC total")
set_cell(tb.rows[5].cells[2], "845 (100%)")
set_cell(tb.rows[5].cells[4], "3,460")
refill(one(S[5], "table_note"), [P(T("Percentages use each label's total as the denominator. COSMIC is excluded from this table.",
                                     10, False, MID), after=0)])

# ================================================================================================ slide 12: feature selection
s = S[12]
takeaway(s, "Features come from all 133 candidates, chosen on training rows only.", y=1.18, h=0.50)
boxes = [("1  Propose", "My HBFS-style search, after Kennedy, suggests sets of 1, 2, 3, 5 or 8 features from the scores of sets "
                       "already tried."),
         ("2  Clean", "Fill gaps with the training median. Drop constant columns."),
         ("3  Rank and filter", "Within a set, rank by mutual information (seed 42). Keep a feature only if |r| < 0.90 with every "
                                "feature kept."),
         ("4  Filter by VIF", "While the highest VIF is above 10, drop that feature and recalculate."),
         ("5  Fit", "Scale on the training rows. Fit one of ten logistic regressions (next slide), with balanced class weights."),
         ("6  Score", "Mean ROC-AUC in an inner cross-validation. The best set and model are kept.")]
for k, (head, text) in enumerate(boxes):
    refill(one(s, f"pipe_box{k}"), [P(T(head, 12, True, DARK), after=3), P(T(text, 10.5, False, DARK), after=0)])
refill(one(s, "pipe_notes"), [P(T("The same steps run again in every outer fold and every inner fold. Within a proposed set, mutual "
                                  "information only decides which of two correlated features is kept, and ECD1 is an eligible "
                                  "candidate, never forced in.", 11, True, DARK), bullet=True, after=3)])

# ================================================================================================ slide 13: training
s = S[13]
standard_title(s, "Methods 3: training")
takeaway(s, "Nested cross-validation tests the chosen model on positions it never saw.", y=1.18, h=0.50)
refill(one(s, "val_inner"), [P(T("Inner loop, on the training part only", 12, True, DARK), after=2),
                             P(T("5 folds (3 if few positives). Choose the feature set and the logistic regression by ROC-AUC.",
                                 10.5, False, DARK), after=0)])
refill(one(s, "val_notes"), [
    P(T("Four logistic regressions are compared: L1, L2, elastic net (half L1, half L2) and no penalty. C is 0.1, 1 or 10: a "
        "smaller C shrinks the coefficients more. Class weights are balanced.", 11, False, DARK), bullet=True, after=3),
    P(T("The inner loop picks the feature set and the model together. The outer scores never choose the winner.", 11, False, DARK),
      bullet=True, after=3),
    P(T("A final model is fitted on all 237 variants and reported separately from the five fold models.", 11, False,
        DARK), bullet=True, after=3),
    P(T("Seeds and settings are fixed (seed 42). Positions, not variants, are the units that are split.", 11, False, DARK),
      bullet=True, after=0)])

# ================================================================================================ slide 17: raw tool scores
s = S[17]
standard_title(s, "How well do the raw scores rank the labels?")
takeaway(s, "Both raw scores rank the reference labels well above chance; AlphaMissense is a little higher.", y=1.18, h=0.62)
remove_named(s, "tool_brier_table")
drop_picture(s, "tool_reliability")
rows = [[(h, True, DARK) for h in ["Tool", "ROC-AUC", "AP"]],
        [("AlphaMissense", True, TEAL_D), (f"{am_t['ROC-AUC']:.3f}", False, DARK), (f"{am_t['AP']:.3f}", False, DARK)],
        [("ESM1b, negated", True, AMBER_D), (f"{es_t['ROC-AUC']:.3f}", False, DARK), (f"{es_t['AP']:.3f}", False, DARK)],
        [("Chance", True, MID), ("0.500", False, MID), (f"{prev_t:.3f}", False, MID)]]
table(s, 0.34, 1.95, [1.7, 0.8, 0.8], 0.34, rows, name="tool_curve_table", font=10)
note = one(s, "tool_brier_note")
note.name = "tool_note"
move(note, y=3.42, h=1.1)
refill(note, [P(T("Raw AlphaMissense score and negated raw ESM1b score, with no fitted mapping. Chance is 0.5 for ROC-AUC and "
                  "the share labelled pathogenic for AP.", 10, False, MID), after=3),
              P(T(f"{n_lab:,} labelled variants, {n_path:,} pathogenic ({n_path / n_lab:.0%}).", 10, False, MID), after=0)])
png = FIG.tool_curves_figure(pdata["curves"]["tools"], prev_t, FIGS / "tool_curves.png", size=(5.8, 2.75))
picture(s, png, 3.75, 1.9, 5.91, 2.8, "tool_curves")
refill(one(s, "tool_caveat"), [P(T("97% of the benign labels come from gnomAD, and AlphaMissense was trained on population data, so "
                                   "potential population-data bias limits the comparison. The curves rank the labels. They are not "
                                   "probabilities, and they do not show which tool is right.", 10, False, DARK), after=0)])

# ================================================================================================ slide 18: performance
s = S[18]
takeaway(s, f"Chosen inside each training set, the model gives a held-out ROC-AUC of {auc:.2f}, above 0.5 in every fold but "
            f"spread from {min(fold_auc):.2f} to {max(fold_auc):.2f}.", y=1.18, h=0.62)
refill(one(s, "auc"), [
    P(T(f"{auc:.3f}", 24, True, TEAL_D), T("  ROC-AUC", 12, True, TEAL_D), after=2),
    P(T(f"± {auc_sd:.3f} over 5 position-grouped folds", 11, False, DARK), after=2),
    P(T(f"Average precision {ap:.0%} (prevalence {prev:.0%})", 10.5, False, DARK), after=0)])
refill(one(s, "metrics"), [
    P(T("At 0.5", 12, True, DARK), after=3),
    P(T(f"MCC {j['MCC']:.2f} · Balanced accuracy {j['balanced accuracy']:.1%}", 11, False, DARK), after=2),
    P(T(f"F1 {j['F1']:.2f} · Precision {j['precision']:.1%}", 11, False, DARK), after=2),
    P(T(f"Sensitivity {j['sensitivity']:.1%} · Specificity {j['specificity']:.1%}", 11, False, DARK), after=0)])
refill(one(s, "limits"), [
    P(T("Limited data", 12, True, AMBER_D), after=3),
    P(T(f"{n_am} AlphaMissense-only variants at 28 positions.", 11, False, DARK), after=2),
    P(T("The spread across folds is not a confidence interval.", 11, False, DARK), after=0)])
drop_picture(s, "fold_auc")
png = FIG.fold_auc_figure(fold_auc, FIGS / "fold_auc.png", size=(5.8, 1.85))
picture(s, png, 3.62, 1.88, 5.8, 1.9, "fold_auc")
names = [("joint", "Joint selection (primary)"), ("L1", "L1 only"), ("L2", "L2 only"), ("elastic_net", "Elastic net only"),
         ("unpenalised", "Unpenalised only")]
rows = [[(h, True, DARK) for h in ["Procedure", "ROC-AUC, mean ± SD", "AP"]]]
for k, label in names:
    b = k == "joint"
    rows.append([(label, b, DARK), (f"{perf.loc[k, 'ROC-AUC mean']:.3f} ± {perf.loc[k, 'ROC-AUC SD']:.3f}", b, DARK),
                 (f"{perf.loc[k, 'AP']:.3f}", b, DARK)])
table(s, 3.62, 3.86, [2.3, 2.3, 1.2], 0.22, rows, name="penalty_table", font=9.5)
textbox(s, 3.62, 5.2, 5.8, 0.3, [P(T("Penalty rows share the search histories and are descriptive; outer scores do not pick a winner.",
                                     9.5, False, MID), after=0)], name="penalty_caption")

# ================================================================================================ slide 19: which features
s = S[19]
takeaway(s, f"Which features are chosen depends on the training set: {n_distinct} different features in five folds, but ECD1 is "
            "in all five.", y=1.18, h=0.62)
remove_named(s, "selection_table")
header = [(h, True, DARK) for h in ["Feature", "Family", "1", "2", "3", "4", "5", "Kept / active", "Final"]]
rows = [header]
for f in shown_inputs:
    row = [(f, False, DARK), (SHORT.get(family_of[f], family_of[f]), False, MID)]
    for k in range(1, 6):
        if f in act[k]:
            row.append(("✓", True, "FFFFFF", TEAL))
        elif f in ret[k]:
            row.append(("○", True, TEAL_D, TEAL_T))
        else:
            row.append(("", True, "FFFFFF", "FFFFFF"))
    row.append((f"{kept_n[f]} / {sum(f in act[k] for k in range(1, 6))}", True, DARK))
    row.append(("✓" if f in final_ret else "", True, TEAL_D))
    rows.append(row)
rows.append([(f"{n_rest} more features, one fold each", False, MID), ("", False, MID)] + [("", False, MID)] * 7)
table(s, 0.34, 1.92, [2.5, 2.3, 0.42, 0.42, 0.42, 0.42, 0.42, 1.0, 0.6], 0.3, rows, name="selection_table", font=10.5)
setup = "; ".join(f"{k} {pen_word[cfg[k][0]]} C = {cfg[k][1]:g}" for k in range(1, 6))
refill(one(s, "selection_notes"), [
    P(T(f"✓ = non-zero coefficient; ○ = kept by the filters with a zero coefficient. Folds 1 to 5 chose: {setup}.", 10.5, False,
        DARK), bullet=True, after=2),
    P(T(f"Mean Jaccard similarity between two folds' sets: {mean_jac:.2f}. The separate full-cohort fit keeps five inputs, "
        f"{['zero', 'one', 'two', 'three', 'four', 'five'][len(final_nonzero)]} with non-zero coefficients.", 10.5, False, DARK),
      bullet=True, after=2),
    P(T("DDmut_score was chosen in one fold, with a negative coefficient.", 10.5, True, DARK), bullet=True, after=0)])

# ================================================================================================ slide 20: SHAP
s = S[20]
standard_title(s, "What the models use")
takeaway(s, "ECD1 membership dominates the fitted models; every other input contributes about a tenth as much or less.",
         y=1.18, h=0.62)
drop_picture(s, "shap")
remove_named(s, "bootstrap_note")
png, shown_shap = FIG.shap_figure(REP, MAIN_CSV, FIGS / "shap.png", size=(5.9, 3.3), max_shown=8)
picture(s, png, 0.34, 1.85, 5.9, 3.3, "shap")
textbox(s, 0.34, 5.18, 5.9, 0.3, [P(T("Top 8 inputs by mean absolute SHAP value; in brackets, the folds whose model used the input. "
                                      "Units: log-odds of the AlphaMissense-only call.", 9.5, False, MID), after=0)],
        name="shap_caption")
textbox(s, 6.4, 1.9, 3.26, 1.65, [
    P(T("How to read it", 12, True, DARK), after=3),
    P(T("Each dot is a held-out variant. Red: higher input value. Blue: lower.", 10.5, False, DARK), bullet=True, after=3),
    P(T("Right of zero: towards AlphaMissense-only. Left: towards ESM1b-only.", 10.5, False, DARK), bullet=True, after=3),
    P(T("Zero: input unused, coefficient zero, or at its background value.", 10.5, False, DARK), bullet=True, after=0)], name="shap_howto")
textbox(s, 6.4, 3.62, 3.26, 1.6, [
    P(T("What it shows", 12, True, DARK), after=3),
    P(T("ECD1 membership pushes towards AlphaMissense-only in all five folds, with about ten times the effect of any other "
        "input.", 10.5, False, DARK), bullet=True, after=3),
    P(T("Higher HP:7.00 and Aro push the same way in the two folds that used them.", 10.5, False, DARK), bullet=True, after=3),
    P(T("DDmut_score pushes towards ESM1b-only in the one fold that used it.", 10.5, False, DARK), bullet=True, after=0)],
    name="shap_shows")

# ================================================================================================ slide 21: family ablation
s = S[21]
standard_title(s, "What each feature family adds: ablation")
takeaway(s, f"Only removing ECD1 lowers the mean ROC-AUC (by {-dom['mean delta']:.2f}); removing any other family raises it.",
         y=1.18, h=0.62)
drop_picture(s, "ablation")
png = FIG.family_ablation_figure(fam, FIGS / "family_ablation.png", size=(5.9, 3.3))
picture(s, png, 0.34, 1.85, 5.95, 3.3, "ablation")
refill(one(s, "ablation_text"), [
    P(T("Each family is removed in turn, and the whole search is repeated on the same folds.", 11, False, DARK), bullet=True, after=4),
    P(T(f"Only removing ECD1 lowers the mean ROC-AUC: {minus(dom['mean delta'])} ({dom['reduced ROC-AUC mean']:.3f} against "
        f"{auc:.3f}). Two of the five folds score higher without it.", 11, True, DARK), bullet=True, after=4),
    P(T(f"Removing any other family raises the mean, by {others['mean delta'].min():.3f} to {others['mean delta'].max():.3f}.",
        11, False, DARK), bullet=True, after=4),
    P(T("That does not mean those features are harmful: the search re-selects, the families differ in size and inputs can "
        "stand in for each other.", 11, False, DARK), bullet=True, after=4)])
refill(one(s, "ablation_caption"), [P(T("Bars: mean change; dots: the five folds. Number of features in brackets. Descriptive only.",
                                        10, False, MID), after=0)])

# ================================================================================================ slide 22: ECD1
s = S[22]
refill(one(s, "text"), [
    P(T("23 of ECD1's 52 positions have an AlphaMissense-only variant, against 5 of the 138 positions elsewhere.", 12, False, DARK),
      bullet=True, after=5),
    P(T("35 of the 40 AlphaMissense-only variants are in ECD1.", 12, False, DARK), bullet=True, after=5),
    P(T("Found by looking at this dataset, so exploratory. ECD1 membership is an eligible input to the models, and the held-out "
        "scores evaluate the procedure but cannot independently confirm it.", 12, True, DARK), bullet=True, after=0)])

# ================================================================================================ slide 23: conclusion
s = S[23]
refill(one(s, "col_findings"), [
    P(T("Findings", 15, True, TEAL_D), after=5),
    P(T("Back to the aim: partly. ", 12, True, DARK),
      T(f"Chosen inside each training set from 133 candidates, the inputs separate the two directions on held-out positions "
        f"with a ROC-AUC of {auc:.2f} ± {auc_sd:.2f} and an average precision of {ap:.2f} (prevalence {prev:.2f}).", 12, False,
        DARK), bullet=True, after=3),
    P(T(f"ECD1 membership dominates the fitted models and is in all five folds, but removing it lowers the mean ROC-AUC only "
        f"to {dom['reduced ROC-AUC mean']:.2f}. Removing any other family does not lower it, so I do not attribute the result "
        "to one family.", 12, False, DARK), bullet=True, after=3),
    P(T(f"The other inputs change from fold to fold: {n_distinct} different inputs in five folds. DDmut_score was chosen in one "
        "fold.", 12, False, DARK), bullet=True, after=3),
    P(T("SHAP and ablation describe the fitted models, not mechanisms.", 12, False, DARK), bullet=True, after=3),
    P(T("Exploratory (post hoc)", 12, True, AMBER_D), after=2),
    P(T("ECD1 came from looking at this dataset (23 of the 28 AlphaMissense-only positions are in ECD1), so independent variants "
        "are needed.", 12, False, DARK), bullet=True, after=0)])

# ================================================================================ slides 6 and 11: the AlphaMissense call rule
# AlphaMissense's README defines likely pathogenic as a score above 0.564; the analysis calls pathogenic at 0.564 or more.
# A read-only check (revision_notes/am_boundary_check/) found no annotated variant stored at exactly 0.564 and no difference
# from the released am_class for any of the 3,915, so only the wording changes. Text is swapped run by run, keeping the
# user's formatting; the rest of both slides and their notes stay as saved.
def swap_text(paragraph, old, new):
    runs = paragraph.runs
    assert "".join(r.text for r in runs) == old, "".join(r.text for r in runs)
    runs[0].text = new
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


am_out = one(S[6], "am_out").text_frame.paragraphs
swap_text(am_out[1], "pathogenic at ≥ 0.564", "likely pathogenic above 0.564")
swap_text(am_out[2], "0.34 to just below 0.564 = ambiguous, counted as not pathogenic",
          "0.34 to 0.564 = ambiguous, counted as not called pathogenic")
n6 = S[6].notes_slide.notes_text_frame.paragraphs
assert n6[4].text.startswith("For both tools, I used their published cutoffs.") and n6[6].text.startswith("For AlphaMissense, which")
swap_text(n6[4], n6[4].text,
          "ESM1b is called pathogenic at a score of −7.5 or lower. AlphaMissense’s published likely-pathogenic threshold is above "
          "0.564; the analysis implemented 0.564 or higher. No annotated variant scores exactly 0.564, and the implemented calls "
          "match the released AlphaMissense classes for all 3,915 variants. Ambiguous variants are counted as not called "
          "pathogenic, which does not mean benign.")
for p in (n6[6], n6[5]):  # the second paragraph on the cutoffs, and the blank line before it
    p._p.getparent().remove(p._p)
box3 = one(S[11], "cohort_box3").text_frame.paragraphs[1]
swap_text(box3, "AlphaMissense ≥ 0.564, ESM1b ≤ −7.5", "AlphaMissense")
# Line breaks keep "likely-pathogenic" whole: the box is narrow, and Arial has no non-breaking hyphen to stop the wrap.
first = box3.runs[0]._r
for piece in ("likely-pathogenic call,", "ESM1b ≤ −7.5"):
    br = etree.SubElement(first.getparent(), qn("a:br"))
    br.append(copy.deepcopy(first.find(qn("a:rPr"))))
    run = copy.deepcopy(first)
    run.find(qn("a:t")).text = piece
    first.getparent().append(run)
assert box3.text == "AlphaMissense\vlikely-pathogenic call,\vESM1b ≤ −7.5", repr(box3.text)

# ===================================================================== slides 4 and 7: Lindquist et al. by its 2026 issue
# The notebook cites Lindquist et al. by the 2026 issue year (Ophthalmol Sci 2026;6:100997, online November 2025), and the
# paper calls the one ABCA4 hypomorph AlphaMissense got right "likely pathogenic". Only those words change.
foot = one(S[4], "footnote").text_frame.paragraphs[0]
swap_text(foot, "Richards et al. 2015; Cornelis et al. 2023; Pejaver et al. 2022; Lindquist et al. 2025.",
          "Richards et al. 2015; Cornelis et al. 2023; Pejaver et al. 2022; Lindquist et al. 2026.")
card = one(S[7], "why_card1").text_frame.paragraphs[2]
old7 = card.text
assert old7.endswith("It scored one of nine ABCA4 hypomorphic variants as pathogenic (Lindquist 2025).")
# "likely" adds a word; "called ... hypomorphs" for "scored ... hypomorphic variants as" keeps the card within its edge
new7 = (old7.replace("It scored one of nine ABCA4 hypomorphic variants as pathogenic (Lindquist 2025).",
                     "It called one of nine ABCA4 hypomorphs likely pathogenic (Lindquist 2026)."))
assert new7 != old7
swap_text(card, old7, new7)  # keeps the card at the eight lines of the user's version
note7 = S[7].notes_slide.notes_text_frame.paragraphs[4]
run = next(r for r in note7.runs if r.text.startswith(" variants pathogenic."))
run.text = run.text.replace(" variants pathogenic.", " variants likely pathogenic.", 1)

# ================================================================================================ speaker notes (affected slides)
dd_coef = float(coef[(coef.feature == "DDmut_score")][col].iloc[0])
assert dd_coef < 0 and len(coef[coef.feature == "DDmut_score"]) == 1
notes = {
    12: """Every step happens inside each training set. I start with 133 candidate features: the 132 numeric columns plus ECD1 membership, which says whether a variant lies in the first extracellular domain.

An HBFS-style subset search, my own implementation of Kennedy's history-based feature selection, proposes sets of 1, 2, 3, 5 or 8 features and scores each with an inner cross-validation. It learns from the sets already scored to suggest the next, up to 213 in all. It only suggests sets; it is not the model.

Within each set, mutual information only orders correlated alternatives for the correlation filter, which drops near copies. Then high-VIF features go and a logistic regression is fitted. The held-out variants never help choose the features.""",
    13: """The outer loop is five-fold cross-validation grouped by residue position. Inside each training part, an inner cross-validation chooses the feature set and the logistic regression together by ROC-AUC.

I compare L1, L2, elastic net and no penalty, with C of 0.1, 1 or 10. L1 can set coefficients to zero, L2 shrinks them, elastic net mixes the two, and a smaller C shrinks more.

The whole pipeline is then refitted on the training part and tested on the held-out fold. ROC-AUC is the main measure. A final model fitted on all 237 variants is reported separately.""",
    17: f"""I compare the tools with the reference labels. These curves need only rankings, so I use the raw AlphaMissense score and the negated ESM1b score, with no fitted mapping.

AlphaMissense has a ROC-AUC of {am_t['ROC-AUC']:.3f} and an average precision of {am_t['AP']:.3f}. ESM1b has {es_t['ROC-AUC']:.3f} and {es_t['AP']:.3f}. A random score would give 0.5 and {prev_t:.3f}, the share labelled pathogenic.

Most benign labels come from gnomAD, and AlphaMissense was trained on population data and calibrated on ClinVar, one of our label sources. So the comparison may favour it, and it does not show which tool is right.""",
    18: f"""AlphaMissense-only is the positive class and ESM1b-only the negative class, so this is about which tool calls a variant pathogenic, not whether it really is.

The held-out ROC-AUC is {auc:.3f}. The folds run from {min(fold_auc):.2f} to {max(fold_auc):.2f}, so every fold is above 0.5, but with only {n_am} AlphaMissense-only variants the spread is wide and is not a confidence interval.

The four penalties give {pen_range[0]:.2f} to {pen_range[1]:.2f} from the same search histories. I did not use the outer scores to pick one, and the differences are small against the spread.""",
    19: f"""A tick means that fold's model gave the input a non-zero coefficient. A circle means the filters kept it but its coefficient was zero. ECD1 was kept in all five folds. Apart from ECD1 the choices barely overlap: {n_distinct} different inputs in five folds, with a mean Jaccard similarity of {mean_jac:.2f}. So which inputs are chosen depends on which variants are in the training set, and the list should not be read as fixed.

DDmut_score, the destabilisation feature, was chosen in one fold, with a negative coefficient. That is an association within that model, not proof that it matters on its own.""",
    20: """Each dot is a held-out variant, explained by its own fold's model. Moving right pushes the call towards AlphaMissense-only, moving left towards ESM1b-only. Red is a higher input value and blue a lower one. A zero means the input was unused, had a zero coefficient, or sat at its background value.

ECD1 membership has by far the largest effect, and it pushes towards AlphaMissense-only in all five folds. HP:7.00 and Aro push the same way in the two folds that used them.

SHAP restates the fitted coefficients. It is not independent evidence and not causal.""",
    21: f"""Ablation asks what each family adds. I remove all the features in one family, repeat the whole search on the same folds, and compare held-out ROC-AUC with the complete set's {auc:.3f}.

Only removing ECD1 lowers the mean, to {dom['reduced ROC-AUC mean']:.3f}. Two of the five folds score higher without it, and with the predictions held fixed the range for the pooled difference, {spoken(dom_pair['2.5%'])} to {spoken(dom_pair['97.5%'])}, includes zero. Removing any other family raises the mean. That does not mean those features are harmful: the search re-selects, the families differ in size, and inputs can stand in for each other.""",
    22: f"""This observation comes from exploring this dataset. ECD1 holds 23 of the 28 positions with an AlphaMissense-only variant: 23 of its 52 positions in our cohort, against 5 of the 138 elsewhere.

That is why ECD1 is an eligible input, and why the held-out scores evaluate the procedure but cannot independently confirm ECD1. Without ECD1, using only the supplied columns, the search reaches {dom['reduced ROC-AUC mean']:.3f}. The final model is fixed, so later ClinVar variants can test it.""",
    23: f"""Can a variant's biophysical features predict which tool calls it pathogenic? Partly. In this cohort they distinguish the direction of disagreement on held-out positions, with a ROC-AUC of {auc:.2f} and an average precision of {ap:.2f}, but the choices vary across folds and need independent validation.

But ECD1 dominates the fitted models, yet removing it costs only {auc - dom['reduced ROC-AUC mean']:.2f}, so I do not attribute the result to one family. A simple ECD1 rule produces very similar overall classification counts. The multifeature procedure has higher observed pooled average precision, but its additional value needs a matched-fold comparison.

With {n_am} AlphaMissense-only variants and an ECD1 choice drawn from the same data, this is exploratory.

This matters because a laboratory uses one tool. The analysis shows what kinds of variant fall on each side, not which tool is right.""",
}
for n, text in notes.items():
    set_notes(S[n], text)
words = {n: len(t.split()) for n, t in notes.items()}
total_notes = sum(len(S[n].notes_slide.notes_text_frame.text.split()) for n in S)
print("notes words, changed slides:", words)
print("notes words, whole deck:", total_notes, f"= {total_notes / 130:.1f} minutes at 130 words a minute")
assert total_notes <= 1950, "the notes would run past 15 minutes"

if OUT.exists():
    OUT.unlink()
prs.save(str(OUT))
out_sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
(HERE / "BUILD_MANIFEST.json").write_text(json.dumps({"base": str(BASE.relative_to(ROOT)), "base_sha256": base_sha, "output": str(OUT.relative_to(ROOT)),
                                                      "output_sha256": out_sha, "changed_slides": [4, 5, 6, 7, 11, 12, 13, 17, 18, 19, 20, 21, 22, 23],
                                                      "notes_words": total_notes}, indent=2))
print("saved", OUT, out_sha[:16])
