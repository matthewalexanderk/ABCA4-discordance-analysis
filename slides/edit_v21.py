"""Make v21 of the presentation by editing a copy of v20.

    python slides/edit_v21.py SOURCE.pptx OUTPUT.pptx

v20 (slides/edit_v20.py) is the source. Its SHA-256 is pinned, it is never written to, and the
output must not exist yet. Helpers come from edit_v17.py.

WHAT CHANGES. Three independent reviews of v20 (wording accuracy, legibility, consistency) judged
six outside recommendations; the user accepted the combined verdict on 2026-09-30.
- 5   notes: no score is exactly 0.564, so >= and > give the same calls (the code uses >=).
- 9   notes: the real reason for leaving out gnomAD (membership alone lowers AlphaMissense's
      score, a route to the outcome with no biophysics in it), and the feature budget stated as
      a decision at 5.6 positions per feature, not as something the data forced.
- 12  caption and notes compare with "the reference labels", and qualify FN/FP accordingly.
- 13  SHAP figure redrawn at the size it is shown, so its labels are about 11-12 pt instead of
      about 8 pt; F1's comparator named "always-positive baseline"; the cohort comparison says
      exactly what is the same in both.
- 16  legibility: table 12 pt (header 11 pt), caption 11 pt and shorter, the R² numbers moved to
      the notes; no bold in the difference column (it contradicted "neither" for MTR and ΔpI);
      no shading (it marked packing, whose gap fails without gnomAD, as a winner).
- 17  "Under the strict cutoff" could be heard as ">"; the band is now given as a score range.
- 19  "robustness" in the backup title, a word the voice rules avoid.
The slide 4 title is left as the user wrote it. Every other slide is checked to be unchanged.

Numbers are transcribed; each was checked on 2026-09-30 against reference_fingerprint.json,
reference_fingerprint_band_excluded.json or the executed publication notebook.
"""
import json
import sys
import tempfile
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import abca4_core as core  # noqa: E402
from edit_v17 import (MID, P, T, edit_notes, fill, notes_text, one, rgb,  # noqa: E402
                      set_title, sha256)
from edit_v19 import set_runs  # noqa: E402

SOURCE_SHA256 = "7b256a03bd491b01004a0c95c240b8f6fc32d4f51568f5084bfea5c0ba88836b"


def shap_png_at_display_size(folder, width_in, height_in):
    """The held-out SHAP beeswarm drawn at the size the slide shows it.

    v17 drew it at 7.6 in wide and the slide shrank it to about 5.65 in, so 11 pt labels came out
    near 8 pt. Drawing at the display size keeps the stated font sizes. Same computation as
    edit_v17.slide_shap_png and the notebooks (abca4_core); verdicts from the locked reference.
    """
    import matplotlib
    matplotlib.use("Agg")
    co = core.build_cohorts(core.load_inputs(ROOT))
    F = core.select_features(co["selection"])["primary"]
    cv = core.nested_cv(co["selection"], F)
    ref = json.loads((ROOT / "reference_fingerprint.json").read_text())
    verdict = {}
    for f in F:
        want = core.PREDICTED_SIGN.get(f)
        if want is None:
            verdict[f] = "no prediction"
        elif not ref["bootstrap_excludes_0"][f]:
            verdict[f] = "not confirmed"
        else:
            verdict[f] = "CONFIRMED" if (ref["bootstrap_mean"][f] > 0) == (want > 0) else "CONTRADICTED"
    fig, _ = core.shap_beeswarm(core.shap_heldout(co["selection"], F, cv), verdict,
                                "Held-out SHAP values, five fold models")
    fig.set_size_inches(width_in, height_in)
    ax = fig.axes[0]
    ax.tick_params(axis="y", labelsize=11); ax.tick_params(axis="x", labelsize=10.5)
    ax.title.set_size(12)
    # At this width the one-line axis labels no longer fit, so they are split or shortened.
    ax.set_xlabel("SHAP value, log-odds\npositive = towards AlphaMissense-only", fontsize=10.5)
    fig.axes[1].tick_params(labelsize=10); fig.axes[1].set_ylabel("feature value", fontsize=10)
    fig.tight_layout()
    path = Path(folder) / "shap_heldout_slide.png"
    # bbox_inches is left at the figure size so the image is exactly the size it is shown.
    fig.savefig(path, dpi=250)
    return path


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python slides/edit_v21.py SOURCE.pptx OUTPUT.pptx")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f"{out} already exists; decks are versioned, never overwritten")
    got = sha256(src)
    if got != SOURCE_SHA256:
        sys.exit(f"{src} has changed since v21 was designed (sha256 {got[:12]}…). "
                 "Check the edits by hand before updating SOURCE_SHA256.")

    prs = Presentation(str(src))
    S = list(prs.slides)
    edited = {5, 9, 12, 13, 16, 17, 19}
    untouched = {n: etree.tostring(S[n - 1]._element) for n in range(1, len(S) + 1) if n not in edited}
    old_notes = {i + 1: notes_text(s) for i, s in enumerate(S)}

    # ---- 5. Notes: the operator makes no difference in this dataset -------------------------
    edit_notes(S[4], ("at a score of 0.564 or higher.",
                      "at a score of 0.564 or higher. No variant here scores exactly 0.564, so ≥ or > gives the same calls."))

    # ---- 9. Notes: why gnomAD is left out, and what sets the feature budget -----------------
    edit_notes(S[8], (
        "I left out the 503 from gnomAD, because gnomAD supplies nearly all the benign labels and AlphaMissense "
        "was trained on population variants. The 237 sit at 190 positions. Only 28 of those positions carry an "
        "AlphaMissense-only variant, which is what limits the number of features.",
        "I left out the 503 from gnomAD. AlphaMissense learned from population frequency, so being in gnomAD by "
        "itself pulls its score down, and that would give a route to the outcome that has nothing to do with "
        "biophysics. The 237 sit at 190 positions. Only 28 of those positions carry an AlphaMissense-only variant, "
        "so the model has little information about that class. Five features gives 5.6 positions per feature, "
        "below the usual guide of 10. I kept five so no mechanism was dropped after seeing results, and slide 19 "
        "checks this with a stronger penalty and a Firth fit."))

    # ---- 12. "Reference labels" throughout ---------------------------------------------------
    s12 = S[11]
    fill(one(s12, "caption").text_frame, [P(T(
        "2,648 labelled variants, published cutoffs. 1,743 of the 1,803 benign labels come from gnomAD, so these "
        "tables describe agreement with the reference labels, not which tool is right.", 10, False, MID), after=0)])
    edit_notes(s12,
               ("split by each tool's call.", "split by each tool's call and compared with the reference labels."),
               ("So ESM1b has about half", "So, against the reference labels, ESM1b has about half"),
               ("describe agreement with this dataset rather than which tool is right.",
                "describe agreement with the reference labels rather than which tool is right."))

    # ---- 13. Readable SHAP figure, named baseline, exact cohort comparison ------------------
    s13 = S[12]
    # The whole box v17 allowed for the figure (x 3.6-9.66 in, y 1.8-5.15 in), not the part the
    # shrunken v17 image happened to fill.
    old = one(s13, "shap")
    old._element.getparent().remove(old._element)
    left, top, width, height = Inches(3.6), Inches(1.8), Inches(6.06), Inches(3.35)
    png = shap_png_at_display_size(tempfile.mkdtemp(), 6.06, 3.35)
    pic = s13.shapes.add_picture(str(png), left, top, width, height)
    pic.name = "shap"
    set_runs(one(s13, "metrics").text_frame.paragraphs[4], "F1 0.45 (always-positive baseline 0.29)")
    edit_notes(s13,
               ("Calling every variant AlphaMissense-only would give 0.29,",
                "Calling every variant AlphaMissense-only, the always-positive baseline, would give 0.29, the best "
                "a rule that ignores the features can do here,"),
               ("The verdicts are the same in both.",
                "Keeping the band added 106 variants, all ESM1b-only; the 40 AlphaMissense-only variants are the same "
                "in both. Each feature's bootstrap verdict is the same in both cohorts: destabilisation is confirmed "
                "in both, and no feature goes against its prediction in either."))

    # ---- 16. Legibility, and no marks that say more than the table does ---------------------
    s16 = S[15]
    tbl_shape = one(s16, "table")
    t = tbl_shape.table
    for col, w in zip(t.columns, (2.05, 1.6, 1.25, 2.3, 2.12)):
        col.width = Inches(w)
    header = {1: "AlphaMissense ρ", 2: "ESM1b ρ"}
    divider = 6
    for i, row in enumerate(t.rows):
        row.height = Inches(0.22 if i == divider else 0.28)
        for j, cell in enumerate(row.cells):
            if i > 0 and i != divider:
                cell.fill.solid(); cell.fill.fore_color.rgb = rgb("FFFFFF")      # no shading
            for para in cell.text_frame.paragraphs:
                for r in para.runs:
                    if i == 0:
                        r.font.size = Pt(11)
                        if j in header:
                            r.text = header[j]
                    elif i == divider:
                        r.font.size = Pt(10)
                    else:
                        r.font.size = Pt(12)
                        if j == 3:
                            r.font.bold = False
    tbl_shape.height = sum(r.height for r in t.rows)
    cap = one(s16, "caption")
    cap.top = tbl_shape.top + tbl_shape.height + Inches(0.08)
    cap.height = Inches(0.78)
    fill(cap.text_frame, [P(T(
        "Spearman ρ, 2,648 labelled variants. ESM1b's score is flipped so higher means more pathogenic for both. "
        "DDmut and ConSurf are negative because low values mean destabilising and conserved. Without gnomAD (905 "
        "variants), the stability and conservation gaps stay clear of zero; the packing gap does not. Conservation "
        "shows no gap in a separate regression.", 11, False, MID), after=0)])
    edit_notes(s16,
               ("which are not in the model.",
                "which are not in the model. Stability and packing, the two my supervisor asked about, are at the top."),
               ("with or without gnomAD, and in a separate regression.",
                "with or without gnomAD, and in a separate regression. In that regression, stability and packing "
                "together explain 9.9 percentage points more of AlphaMissense's score than of ESM1b's, with an "
                "interval of 6.8 to 13.2."))

    # ---- 17. The band as a score range, not "strict" ----------------------------------------
    set_runs(one(S[16], "col_questions").text_frame.paragraphs[1],
             "Is the 658 vs 82 split about the variants, or about where the cutoffs sit? 263 of the 658 score "
             "0.34 to just below 0.564 on AlphaMissense, its ambiguous band.")

    # ---- 19. Backup title --------------------------------------------------------------------
    set_title(S[18], "Backup: destabilisation across the sensitivity checks")

    # ---- Checks, then save --------------------------------------------------------------------
    for n, xml in untouched.items():
        assert etree.tostring(S[n - 1]._element) == xml, f"slide {n} changed but should not have"
        assert notes_text(S[n - 1]) == old_notes[n], f"slide {n} notes changed but should not have"
    prs.save(str(out))
    assert sha256(src) == SOURCE_SHA256, "the source deck changed during the run"

    import difflib
    diff_path = out.with_suffix(".notes_diff.txt")
    lines = []
    for n in sorted(old_notes):
        new_text = notes_text(S[n - 1])
        if new_text != old_notes[n]:
            lines.append(f"=== slide {n} ===\n")
            lines += difflib.unified_diff(old_notes[n].splitlines(True), new_text.splitlines(True),
                                          "before", "after", n=0)
            lines.append("\n")
    diff_path.write_text("".join(lines))
    print(f"{out.name}: {len(prs.slides)} slides; notes diff: {diff_path}")


if __name__ == "__main__":
    main()
