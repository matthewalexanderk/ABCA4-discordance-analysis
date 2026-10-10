# Building and changing the presentation

The presentation `ABCA4_AMvsESM_Matthew_revised_hbfs.pptx` is built by code from the presenter's own deck. Make
every change in the builder, never by hand in the built file: the next build replaces the changed slides, so a
hand edit to one of them is lost.

## The files

| File | What it does | In git |
|---|---|---|
| `../deck_yours_2026-10-07_saved_in_powerpoint.pptx` | The presenter's deck, the starting point of every build. Its hash is in `BUILD_MANIFEST.json`. | No (kept on this machine, with a backup copy elsewhere) |
| `build_hbfs_deck.py` | Rewrites the 14 changed slides (4 to 7, 11 to 13, 17 to 23) and their notes; leaves the other 10 untouched. Writes `ABCA4_AMvsESM_Matthew_hbfs.pptx` and `BUILD_MANIFEST.json`. | Yes |
| `../deck_helpers.py` | The house style: palette, font, cards, arrows, takeaway bars, pictures, tables, notes. | Yes |
| `figures_hbfs.py` | Draws the figures in `figures/` from the report tables, in the same palette. | Yes |
| `deck_facts.py` | Reads every number the slides may state from one report-table cell or one line of the notebook's saved output. | Yes |
| `check_hbfs_deck.py` | Checks the built deck (see below). | Yes |
| `../delivery/build_delivery.py` | Copies the installed deck into `deliverables/`, regenerates `SPEAKER_NOTES.md` and rebuilds the delivery zip. | Yes |

## The style

The helpers carry the style, so use them rather than setting fonts or colours by hand.

- Font: Arial throughout.
- Palette (`deck_helpers.py`): teal `0097A7` for AlphaMissense and the main message, amber `FFAB40` for
  ESM1b, grey `78909C`, blue `4285F4`. Text is dark `212121` or mid `595959`. Card fills use the light tints
  (`TEAL_T`, `AMBER_T`, `BLUE_T`), and headings on them use the dark tones (`TEAL_D`, `AMBER_D`).
- Slide pattern: a title, one takeaway sentence in the bar under it (`takeaway`), then cards, a table or a
  figure. Each slide carries one message; detail goes in the notes. A caveat is said once, on the slide where
  it matters.
- Tables: the deck's native PowerPoint tables keep their own style. Change cell text with `set_cell`; never
  rebuild a table.
- Text fit: after a change, render the slide (below) and look at it. Shorten the wording before shrinking
  the font.
- Notes: the whole deck's notes stay at or under 1,950 words, about 15 minutes at 130 words a minute. The
  builder stops if they run over.
- Words: "reference labels", never "ground truth"; "not called pathogenic" is not "benign"; ECD1 is post hoc
  and is never called confirmatory; no Brier scores; no dates, history or "the supervisor decided" on slides
  or in notes.

## Changing a slide

1. Edit the slide's section in `build_hbfs_deck.py` (each starts with a `slide N` banner comment), or its entry
   in the `notes` dictionary near the end.
2. If the change adds or alters a number, add or change its claim in `check_hbfs_deck.py` (the `CLAIMS` for that
   slide), and if the number is new, its source in `deck_facts.py`. A number with no source fails the check.
3. Build, then check:

   ```
   ~/.venvs/abca4/bin/python revision_notes/hbfs_deck/build_hbfs_deck.py
   ```

   `check_hbfs_deck.py` checks the copy in `deliverables/`. To check the new build before installing it, install
   it first (step 5) or run the checker against `ABCA4_AMvsESM_Matthew_hbfs.pptx`.
4. Render and look at the changed slides:

   ```
   soffice --headless --convert-to pdf --outdir /tmp/deck ABCA4_AMvsESM_Matthew_hbfs.pptx
   pdftoppm -r 80 -png -f 12 -l 12 /tmp/deck/ABCA4_AMvsESM_Matthew_hbfs.pdf /tmp/deck/s
   ```

5. Install. First make sure PowerPoint does not have the deck open. A `~$` file beside the deck can be stale,
   so check the process itself (`lsof | grep revised_hbfs` should print nothing). Then copy the build to the
   project root as `ABCA4_AMvsESM_Matthew_revised_hbfs.pptx`.
6. If the notes length changed, update the sentence in `deliverables/START_HERE.md` that gives it; the delivery
   build says the exact sentence it expects.
7. Rebuild the delivery and run the checks:

   ```
   ~/.venvs/abca4/bin/python revision_notes/delivery/build_delivery.py
   ~/.venvs/abca4/bin/python revision_notes/hbfs_deck/check_hbfs_deck.py
   ```

   The last line of the check says whether the unchanged slides were compared with the presenter's deck. Without
   that deck in the checkout, the check is partial and says so.

## Things to know

- The file hash changes on every build, even with no change in content, because the zip records save
  times. To see whether two builds differ, compare the parts inside the files, not their hashes.
- The presenter's own decks are protected. The two `ABCA4_AMvsESM_Matthew_final…` decks and
  `ABCA4_AMvsESM_Matthew_revised.pptx` in the project root are never written, opened and saved, or moved. The
  builder only reads its copy of the base deck.
- A change the presenter makes in PowerPoint belongs in the base deck (if it is to an unchanged slide) or in
  the builder (if it is to a changed slide), or the next build will undo it. The builder checks the base deck's
  hash and stops if it differs, so a new base deck also means updating that check near the top of
  `build_hbfs_deck.py`; the manifest and the checker's comparison then follow the new file.
