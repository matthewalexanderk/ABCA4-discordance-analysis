"""Make v20 of the presentation by editing a copy of v19.

    python slides/edit_v20.py SOURCE.pptx OUTPUT.pptx

One change: slide 13's SHAP figure is redrawn so the charge feature reads "higher ΔpI (charge
change)", the name slides 14 and 16 use, instead of "larger rise in pI (Envision)". The label
lives in abca4_core.SHAP_DISPLAY, so the figure is recomputed from the core exactly as v17 drew
it (edit_v17.slide_shap_png); only the label differs. The new picture fills the same box.

As before: the source's SHA-256 is pinned, it is never written to, the output must not exist
yet, and every other slide and every note is checked to be unchanged.
"""
import sys
import tempfile
from pathlib import Path

from lxml import etree
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))     # the repo root, for abca4_core
import abca4_core as core  # noqa: E402
from edit_v17 import notes_text, one, sha256, slide_shap_png  # noqa: E402

SOURCE_SHA256 = "352fa048e4d008232760f3a318ee0d0fb31375f58982cacfa264850a4ce1e595"
SHAP_SLIDE = 13


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python slides/edit_v20.py SOURCE.pptx OUTPUT.pptx")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f"{out} already exists; decks are versioned, never overwritten")
    got = sha256(src)
    if got != SOURCE_SHA256:
        sys.exit(f"{src} has changed since v20 was designed (sha256 {got[:12]}…). "
                 "Check the edits by hand before updating SOURCE_SHA256.")

    label = core.SHAP_DISPLAY["Envision_deltaPI"][0]
    assert "ΔpI" in label, f"abca4_core still labels the charge feature {label!r}"

    prs = Presentation(str(src))
    S = list(prs.slides)
    untouched = {n: etree.tostring(S[n - 1]._element) for n in range(1, len(S) + 1) if n != SHAP_SLIDE}
    old_notes = [notes_text(s) for s in S]

    s = S[SHAP_SLIDE - 1]
    old = one(s, "shap")
    box = old.left, old.top, old.width, old.height
    old._element.getparent().remove(old._element)
    png = slide_shap_png(tempfile.mkdtemp())
    # Same box and aspect ratio as the old figure: fit inside it, anchored at its top-left.
    from PIL import Image
    w_px, h_px = Image.open(png).size
    scale = min(box[2] / w_px, box[3] / h_px)
    pic = s.shapes.add_picture(str(png), box[0], box[1], int(w_px * scale), int(h_px * scale))
    pic.name = "shap"

    for n, xml in untouched.items():
        assert etree.tostring(S[n - 1]._element) == xml, f"slide {n} changed but should not have"
    assert [notes_text(x) for x in S] == old_notes, "a note changed but should not have"
    prs.save(str(out))
    assert sha256(src) == SOURCE_SHA256, "the source deck changed during the run"
    print(f"{out.name}: {len(prs.slides)} slides; slide {SHAP_SLIDE} SHAP figure redrawn with {label!r}")


if __name__ == "__main__":
    main()
