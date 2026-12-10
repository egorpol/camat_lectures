# Changelog

Notable changes to the course materials, newest first. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); entries are dated
instead of versioned, and the date is the day the change went live on the
[site](https://egorpol.github.io/camat_lectures/).

## Unreleased

## 2026-12-10

### Changed

- Session 4, *From MEI to analysis: tables, statistics and pattern search*: replaced the
  class-edition merge workflow (`04_class_edition` + Grieg-only `04_pattern_search`) with
  three self-contained notebooks that run from any student's own local or GitHub MEI file
  as well as built-in examples from CAMAT's guides and recent talks:
  - `04_parse_mei`: parse MEI to `df_pitch` and `df_events`, inspect events and `xml_id`
    links, draw piano rolls, filter a selection and highlight it back in Verovio.
  - `04_statistics`: pitch, duration, pitch class, monophony check, successive transitions,
    signed melodic intervals, pickup-aligned onset positions, markings per bar, plus custom
    talk examples (declared-tonic scale degrees, Buxtehude Op. II/3 original staves vs.
    DdT keyboard realization, Webern Op. 27 Movement II `df_pitch` joined with `df_events`).
  - `04_pattern_search`: binary-grid search on any MEI (MIDI fixed, MIDI moving, Chroma),
    hit inspection on grid overlays and Verovio scores, plus the Bach `D -> A -> D` chord
    progression search, Buxtehude Op. I/4 Page 1 `16-16-4` motif search, optional
    interactive `binary_matrix_designer()`, and optional `<annot>` finding export.
- Replaced `helpers/grieg_analysis.py` and `helpers/grieg_search.py` (and their tests) with
  `tools/notebooks/helpers/mei_analysis.py` and `tools/notebooks/test_mei_analysis.py`.
- Updated the session 4 page, session 3 wrap-up, home page, navigation and README.

## 2026-12-09

### Fixed

- Session 4, `04_class_edition`: the `Covered:` and `Uncovered:` summaries now list each
  consecutive run of bars (such as *bars 1–4 and 24–26*) instead of collapsing non-contiguous
  systems into one first–last range.

## 2026-11-26

### Added

- Session 4, `04_pattern_search`: CAMAT's own heatmaps of the search score, at the printed
  pitch (part 2) and at every pitch, one row per pitch shift (part 3), with the hits as numbered
  circles; and CAMAT's view of each hit's grid next to the call's, with missing cells crossed
  (part 4), as in CAMAT's `chord_progression_search` notebook. The session page says so.

### Fixed

- Session 4, `04_pattern_search`: an edition with no address on GitHub no longer gets two
  "run the repository check first" messages in the last cell, right after that check ran.

## 2026-11-25

### Added

- Session 4, *The class edition, first analysis*: the page and two notebooks
  (`04_class_edition`, `04_pattern_search`). In block 1 the class joins the
  pairs' systems of Grieg's *Vöglein* into one class edition, with a table of
  who restored what. CAMAT gives two tables, piano rolls and note, mark,
  pitch, length and pitch-class counts. In block 2 each pair searches
  its own edition for the bird call of bar 1 with CAMAT's grid search, sorts its
  hits by looking at the score and the print, and adds a finding to its live
  page.
- The sources of the session 4 notebooks, their helpers and the helpers' tests
  (`tools/notebooks/04_*.py`, `helpers/grieg_analysis.py`,
  `helpers/grieg_search.py`, `test_grieg_analysis.py`, `test_grieg_search.py`).
- Tests for the session 3 linking helper's page drawing
  (`tools/notebooks/test_grieg_linking.py`).

### Changed

- Session 3 page: the wrap-up points to the session 4 page.
- Home page: session 4 in the sessions table. README: sessions 3 and 4 in the
  table, the Grieg encoding under third-party material.

### Fixed

- Session 3, `03_grieg_repository` and `03_grieg_live_page`: the list of files
  not yet committed shows whole file names; before, the first one could lose
  its first letter.
- Session 3, `03_grieg_linking`: `draw_pages` runs again after poppler is
  updated. CAMAT refused to reuse the page images when only the poppler version
  had changed. The helper now reuses them when the PDF, the resolution and every
  image are unchanged.

## 2026-11-14

### Added

- Session 3, *Building an edition: linking, editing, publishing*: the page and
  four notebooks (`03_grieg_linking`, `03_grieg_repository`,
  `03_grieg_editing`, `03_grieg_live_page`) with `grieg-edition-inputs.zip`.
  In pairs, students build an edition of Grieg's *Vöglein*, Op. 43 No. 4:
  page images from the IMSLP scan, a box around each bar, links from the bars
  to the pages, the MEI header, the marks of one system, peer review, and a
  live page on GitHub Pages.
- The sources of the session 3 notebooks and the tool that packs their inputs
  (`tools/notebooks/03_*.py`, the Grieg helpers, `tools/pack_grieg_inputs.py`).

### Changed

- Session 2 page: `02_live_editing` is now a warm-up at home before session 3,
  and the wrap-up points to the session 3 page.
- Home page: session 3 in the sessions table.

## 2026-11-11

### Changed

- Session 2: the page now follows the class as it was held: setup, source and
  scan, the page and its bars, OMR, the score as SVG, linking the bars to the
  scan, and editing the MEI file live. The parts *A wrong note*, *Typing the
  notes* and *The note in the MEI file* are gone, with their demos; the wrong
  note in the bass comes back in session 3. The notebook `02_note_entry` is
  still there, as an optional extra.
- Home page, setup page and the session 2 notebooks: descriptions and part
  numbers match the new session 2 page.

## 2026-11-10

### Added

- Session 2: the notebook `02_live_editing`, the editing shown at the end of
  session 2; session 3 starts with it. It makes a working copy of our starting
  file, shows the first two systems of the print, draws the score again each
  time the file is saved, and lists the changes in words, marking those the
  task did not ask for. A check against the MEI rules shows only the problems
  that are new since the file was copied.

## 2026-10-27

### Changed

- Session 2: *What is SVG?* is now a page of the site, opened from session 2's
  *What is SVG?* box, in the site's light and dark modes. Its pickup note is
  drawn live from our starting file; highlighting it adds `fill` and `color`
  to the note's SVG text, while the MEI stays the same.

### Removed

- Sessions 3 and 4: the overview pages are off the site until they are
  revised after session 2.
- Instructor material (outlines, answer keys, preparation notes and the tools
  that need them) and the drafts for sessions 3 and 4 are out of the
  repository for now; the site no longer serves the unlinked session 3/4
  example files.

### Added

- *Setup on your laptop*: a step-by-step page, done together in class, for
  VS Code, Miniforge with the `seminar` environment (Python 3.12, Poppler,
  CAMAT 0.2.8), Git, GitHub and Copilot, with a check after each step.
- *Setup on Jupyter4NFDI*: a cloud route from session 2 on, for students
  without a laptop: a Jupyter4NFDI workshop with the seminar's packages
  (`binder/environment.yml`, same pins as the laptop), the notebooks in the
  kept folder `work`, a first look at mei-friend, and a do-it-yourself
  environment as fallback. Session 2 shows *Laptop* and *Cloud* tabs where the
  steps differ.
- Session 2, *Building an edition: the source and the notes*: laptop setup;
  source, scan, encoding and edition; a wrong note in the reused Schumann MEI
  (A3 for F3), found by OMR; recorded OMR results next to the scan; five notes
  in ABC; the page and its bars, with one table from musicians' bar numbers to
  MEI numbers, systems and IDs. Notebooks `02_pdf_preparation`,
  `02_schumann_omr` and `02_note_entry`, with their data ZIPs.
- Session 2 page demos: the pickup and bar 1, and bar 5, from the MEI Sample
  Collection file next to our starting file, with the wrong note in blue; an
  ABC box for the pickup and bar 1 that renders as you type and lists the
  notes Verovio read, bar by bar.
- Session 2, part 4: what HOMR and OeMeR are and how they work, Audiveris as
  an OMR program with a correction window, and HOMR's demo website. Part 5:
  *Two more ways in*, MuseScore and a language model, and an *Any format* box
  that reads ABC, MEI, MusicXML, kern or Plaine & Easie, pasted or opened from
  a file, and shows the result as MEI.
- Session 2, part 7: click a note or rest in the pickup and bar 1 of our
  starting file to see its pitch and length, its tag in the MEI file and the
  SVG group Verovio drew for it, with the same `xml:id`; a short *What is SVG?*
  box links the SVG introduction. The instructor outline has an optional
  demo in which Copilot compares HOMR's MusicXML with our MEI.
- Sessions 3 and 4: overview pages for linking and editing, and for
  publishing and first analysis.
- The notebook downloaders also copy the data ZIPs that notebooks need.
- Session-file publishing leaves out notebook runtime folders, so locally
  downloaded scans never reach the course site.

### Changed

- Session 2 page: the box "What is MEI?" is gone (session 1 covers it).
- Session 2 notebooks rewritten in session 1's plain voice, with one core path
  and marked extensions; no minute ranges or hashes in student text.
  `02_schumann_omr` shows the scan of the first two systems (downloaded once,
  shared with `02_pdf_preparation`) above HOMR's result, and lists a bar in
  words by musicians' bar numbers; "What we found" is collapsed. Its old claim
  of an extra F4 in HOMR's two-system result was wrong (that F4 is in the
  full-page run). Corrected after checking against the recorded data: the A3 is
  in the MEI Sample Collection file, not in our starting file; HOMR gets every
  note of the two systems right and leaves out beams; most misplaced slurs come
  from Verovio's import of HOMR's file, not from HOMR; OeMeR reads most of the
  right hand in the bass clef. The rendered OMR scores no longer show Verovio's
  bar numbers, which count the pickup as bar 1. `02_note_entry` gives only
  header and pickup in ABC, checks the typed notes against the print, and
  collapses the solution; its *Verovio reads* lists rests too, as on the page,
  and the check says when bar 1 lacks its closing `|]`. The other formats are
  extensions without route letters. `02_pdf_preparation` prints the bar table
  (bar, MEI `n`, system, `xml:id`); its download and check errors say in plain
  words what to do.

## 2026-10-15

### Added

- Session 1, Demo C and `01_binary_grid.ipynb`: a *Rules* choice between the
  demo's rules (a cell holds what sounds at its start; the grid is read back
  column by column) and CAMAT's (`create_binary_matrix` rounds onsets down and
  ends up; `binary_slice_to_df` reads each row on its own), with messages for
  notes that move to cell edges and for held notes cut by the column reading.

### Changed

- Session 1, part 9: the grid is presented as data computed from a note table,
  as CAMAT uses it for pattern search, and no longer as a model of the piano
  roll. New bullets on what CAMAT does with the grid, with links to its
  `binary_roundtrip` and `binary_pattern_search` notebooks. The SUPRA
  hole-chain numbers moved to Demo A.
- Session 1, Demo C and `01_binary_grid.ipynb`: under CAMAT's rules the
  *keep an onset grid* box is greyed out, because CAMAT has no onset layer
  yet; CAMAT's read-back always joins a run of 1s into one note, as its
  `binary_slice_to_df` does.

## 2026-10-14

### Added

- Live site at <https://egorpol.github.io/camat_lectures/> (MkDocs Material
  on GitHub Pages) with a home page and a setup page for Jupyter4NFDI.
- Session 1, *Why encode music? From notation to machine-readable scores*:
  the page with five demos that run in the browser. Demo A plays Debussy's
  *Children's Corner* roll from SUPRA as raw and expressive MIDI and draws it
  as a piano roll. Demo B renders one melody in six text encodings with
  Verovio. Demo C turns the melody into a 0/1 grid and back. Demo D checks
  melodies an LLM wrote in ABC and kern against the task's rules. Demo E links the zones of a Buxtehude page scan
  to its MEI.
- Three notebooks for session 1 that repeat the demos with inputs to change:
  `01_formats_verovio.ipynb` (Demos B and D), `01_player_piano.ipynb`
  (Demo A) and `01_binary_grid.ipynb` (Demo C). They run in clean Python
  3.10, 3.11 and 3.13 environments.
- `get_notebooks.py` copies the notebooks of all sessions from GitHub into
  `camat_lectures/`, without git, and never overwrites a notebook that is
  already there. The setup page shows the one notebook cell that runs it;
  downloading and uploading from the session page remains the fallback.
- README with the link to the live site, and this changelog.
- `get_notebooks.sh`, a bash version of `get_notebooks.py` for the JupyterLab
  terminal (curl or wget, never overwrites a notebook). The setup page shows
  the two commands that run it.
- Session 1, part 4: the table of notations for human readers links each
  system to a source to look at (the St. Gallen Cantatorium on e-codices, the
  Buxheim Organ Book and Schedel's songbook at the Bayerische Staatsbibliothek,
  pictures on Wikimedia Commons, a jeongganbo encoding paper), and the
  notations made for user groups have a table of their own with an example for
  each.
- Session 1: a "What is Verovio?" box at the top of the page.
- Demo A: a speed slider (0.25× to 2×) that also works while the window plays,
  and a legend entry for loudness.
- Part 9 and Demo C: the sounding and onset grids explained as one grid with
  three values (0 = silence, 1 = a note continues, 2 = a note starts); with the
  onset grid ticked, cells show 2 where a note starts.
- Notebooks: piano rolls can be drawn with matplotlib or Bokeh
  (`BACKEND = "plt"` or `"bokeh"`, or `backend=` per call, as in CAMAT); the
  player-piano notebook gets `speed` for its sound and sliders. When the
  browser cannot draw the sliders, the cell now says what to do instead of
  printing `interactive(children=(...`.
- Session 1, parts 5 and 7: the tables of notation for machines and for
  computers link each row to a source to look at or listen to (Engramelle's
  *La tonotechnie* and Lovelace's Note A on the Internet Archive, photographs
  on Wikimedia Commons, the Banū Mūsā reconstruction at ZKM, the CSIRAC and
  Ferranti recordings, the *Illiac Suite* score, a RISM incipit, and kern,
  Essen and MuseData scores in the Verovio Humdrum Viewer).
- Session 1, part 1: a last tab, *Common notation*, with the melody as Verovio
  renders it from the MEI file.
- Session 1, Demo E: a *Show the bar's MEI* checkbox that shows the selected
  bar's `<measure>` as it is written in the file, with its line numbers.
- Session 1, part 8: a table of the formats with who made them, what for, a
  documentation link and where to find real files.
- Session 1: an addendum on MIDI, as messages on a cable and as a Standard
  MIDI File, with the bytes Verovio writes for the melody.
- Session 1, MIDI addendum: the whole melody as messages on a cable (with
  arrival times) and the whole file, the one-byte clock messages, and why MIDI
  does not simply turn back into MEI.

### Changed

- Demo A and its notebook: the shade of a note now spans the roll's own
  loudness range (velocity 33 to 85), so soft and loud notes look different;
  before, most notes had nearly the same shade.
- Session 1, part 9 and Demo C: say why `1111` comes back as one whole note
  without the onset grid (a run of 1s is read as one held note, as on a roll)
  and why reading every 1 as a new note is no better.

### Fixed

- Session 1, part 5: the Banū Mūsā flute player is described in their
  treatise *The Instrument That Plays by Itself*, not in the *Book of
  Ingenious Devices*.
- Demo A: dragging the speed or start slider no longer makes the slider jump
  under the pointer (the labels next to them changed width as the values
  changed).
