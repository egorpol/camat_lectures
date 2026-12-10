# 4. From MEI to analysis: tables, statistics and pattern search

Session 4 (double session, 2 × 90 minutes).

In session 3 you built an MEI edition linked to a printed scan, published it on GitHub, and started experimenting with your own editions. Today you turn an MEI file into data and run your first computational analyses with [CAMAT](https://github.com/egorpol/camat_v2). Three self-contained notebooks walk through the whole analysis pipeline:

1. **Parse MEI to tables** (`04_parse_mei.ipynb`): read any MEI file into CAMAT's note table (`df_pitch`) and event table (`df_events`), draw piano rolls, and highlight a filtered selection back on the Verovio score.
2. **Statistics** (`04_statistics.ipynb`): count pitches, note lengths, pitch classes, transitions, melodic intervals, metrical onset positions and markings per bar — and go beyond built-in plots with examples from our recent talks.
3. **Pattern search** (`04_pattern_search.ipynb`): turn a score into a binary grid, search for a short figure at the printed pitch, at every pitch and across octaves, check each hit against the score, and optionally save a finding as an `<annot>` in MEI.

Every notebook works on **your own MEI file** — either a local `.mei` file on your laptop or a GitHub link to your repository — as well as five ready-to-run examples from CAMAT's guides and our recent talks.

!!! tip "Before the session"
    Have your `seminar` environment ready (`CAMAT: 0.2.8`, as in sessions 2–3), and keep your own `.mei` file or its GitHub link at hand (either your session-3 Grieg edition or an edition of your own piece). Get today's notebooks: in your folder `seminar-work`, run `python get_notebooks.py` again (on the cloud route, run your `get_notebooks.ipynb`). It adds the three notebooks in `04-publishing-and-analysis` and keeps everything you already have. If you ran `get_notebooks.py` earlier and already have an older `04_pattern_search.ipynb` (or `04_class_edition.ipynb`) in `04-publishing-and-analysis/`, delete or rename those old files first so the script fetches the updated `04_pattern_search.ipynb`.

    To warm up, you can open [`01_binary_grid.ipynb`](../01-why-encode-music/notebooks/01_binary_grid.ipynb) from session 1 again: notebook 3 searches on the same kind of grid.

**By the end of the session you can**

1. load your own local or GitHub MEI file (or an open corpus edition) into CAMAT and inspect `df_pitch` and `df_events`;
2. follow an `xml_id` from a table row or an event back to its notes in the rendered score;
3. read piano rolls and basic distributions (pitch, duration, pitch class, intervals, transitions, onset positions, markings per bar) and say what each one can and cannot show;
4. explain why sequential statistics require a monophony check first, and why counts from `df_events` depend on what the edition encodes;
5. search a score on a binary grid — at the printed pitch, at every pitch, and across octaves — and check hits against the score to separate repeats, transpositions, sequence steps and false hits;
6. save a verified analytical finding back into an MEI file as an `<annot>` linked to the matched notes.

**Today in short**

| Part | When | Notebook |
|---|---|---|
| [1. Pointing CAMAT at your MEI](#1-pointing-camat-at-your-mei) | block 1, start | all three notebooks, section 1 |
| [2. Parsing MEI into two tables](#2-parsing-mei-into-two-tables) | block 1, first half | [`04_parse_mei.ipynb`](notebooks/04_parse_mei.ipynb) |
| [3. Statistics from `df_pitch` and `df_events`](#3-statistics-from-df_pitch-and-df_events) | block 1, second half | [`04_statistics.ipynb`](notebooks/04_statistics.ipynb) |
| [4. Searching a score on a binary grid](#4-searching-a-score-on-a-binary-grid) | block 2, first half | [`04_pattern_search.ipynb`](notebooks/04_pattern_search.ipynb), parts 1–5 |
| [5. Talk examples and closing the loop](#5-talk-examples-and-closing-the-loop) | block 2, second half | [`04_pattern_search.ipynb`](notebooks/04_pattern_search.ipynb), parts 6–8 |

## 1. Pointing CAMAT at your MEI

Each of the three notebooks starts with the same cell, `MEI_SOURCE`. You can put any of three things there:

- **a local path** to an `.mei` file on your laptop, for example `"my_piece.mei"` or `"../03-linking-and-editing/grieg_edition_work/edition/mei/work.mei"`;
- **a GitHub link** to an `.mei` file in a public repository — either the normal GitHub page (`https://github.com/OWNER/REPO/blob/main/mei/work.mei`) or a `raw.githubusercontent.com` link. CAMAT converts a GitHub page link automatically and caches the download so later runs are fast;
- **one of five built-in example names** used in CAMAT's guides and our recent talks:

| Key | Piece | Used in |
|---|---|---|
| `"bach"` | Bach, *Ein feste Burg ist unser Gott* (4-voice chorale) | CAMAT guides & Music Theory talk |
| `"grieg"` | Grieg, *Vöglein*, Op. 43 No. 4 | Session 3 & Music Theory talk |
| `"buxtehude_op2_03"` | Buxtehude, *Sonata in G minor*, Op. II No. 3 (BuxWV 261) | Buxtehude talk (*DdT* I/11) |
| `"buxtehude_op1_04"` | Buxtehude, *Sonata in B-flat major*, Op. I No. 4 (BuxWV 255) | Buxtehude talk (*DdT* I/11) |
| `"webern_op27_ii"` | Webern, *Variations for Piano*, Op. 27, Movement II | Music Theory talk (`webern_op27`) |

The notebooks also list any `.mei` files sitting in your working folder or in a session-3 folder next door so you can copy a path straight into `MEI_SOURCE`.

## 2. Parsing MEI into two tables

Open [`04_parse_mei.ipynb`](notebooks/04_parse_mei.ipynb) and run it from top to bottom with Shift+Enter. Start with the default (`"bach"`), then switch `MEI_SOURCE` to your own edition.

- **Two tables.** `parse_files` reads the MEI file through Verovio and returns `df_pitch` (one row per note, with tied notes counted once where the tie starts) and `df_events` (rests, barlines, clefs, dynamics, slurs, ties, articulations, lyrics, figured bass and editorial `<annot>` notes). Passing `parse_enharmonic=True` keeps written spelling such as F♯ vs. G♭ in `Pitch Enharmonic`.
- **The `xml_id` bridge.** Every note row keeps the `xml:id` of its `<note>` in the MEI file. Events in `df_events` point to notes via `start_xml_id` and `end_xml_id` (and `plist` for `<annot>`). The notebook follows one note-linked event back to its notes in `df_pitch`.
- **Piano roll and selection.** Draw the full piano roll (`PLOTTING_BACKEND = "plt"` for static plots or `"bokeh"` for interactive hover and zoom), count notes per bar, then narrow to a bar range and voice with `display_filtered_piano_roll`. The next cell highlights the exact same notes back on the rendered Verovio score.

**Checkpoint:** your own MEI file (or a chosen example) parses into `df_pitch` and `df_events`, and you can highlight a filtered selection back on the score.

## 3. Statistics from `df_pitch` and `df_events`

Open [`04_statistics.ipynb`](notebooks/04_statistics.ipynb). Like CAMAT's `df_statistics.ipynb`, it compares one short selection against the full piece across six built-in distributions, then adds markings per bar and three custom examples from our talks:

- **Pitch, duration and pitch class.** Compare the selection with the full piece using normalized shares. Compare `"Duration"` (one note segment) with `"Logical Duration"` (tied notes joined together), and compare MIDI pitch classes (C♯ and D♭ combined) with written enharmonic pitch classes (C♯ and D♭ kept apart).
- **Monophony check before sequential counts.** Successive pitch transitions and signed melodic intervals (`+M2`, `-m2`, `P1`) only make sense when each voice plays one note at a time. `check_monophonic_input(..., by_voice=True)` tests each voice first: Bach's four-voice chorale passes on the full score, while a piano score such as Grieg's *Vöglein* passes only on a monophonic selection.
- **Metrical onset positions.** `display_onset_position_histogram` aligns pickup and incomplete final bars from MEI metadata, and splits pieces with meter changes (such as Buxtehude's sonatas) into separate plots per meter.
- **Markings per bar from `df_events`.** Count dynamics, slurs, articulations, hairpins and editorial notes per bar. Remember that `df_events` can only count what was encoded: missing marks look like zero marks.
- **Examples from our talks (custom pandas questions):**
    - **Declared-tonic scale degrees** (Music Theory talk): state the tonic explicitly (`DECLARED_TONIC`) and rotate the 12 pitch classes relative to it — no opaque key-finding heuristic.
    - **Buxtehude Op. II/3** (Buxtehude talk): split `df_pitch` into Buxtehude's three original staves (Violino, Viola da gamba, Continuo) vs. *DdT*'s 1903 keyboard realization (staves 4–5) across all 13 written enharmonic pitch classes (both C♯ and D♭ appear).
    - **Webern Op. 27, Movement II** (Music Theory talk): join `df_pitch` and `df_events` via `xml_id` to see the exact mirror symmetry around A4 (MIDI 69) across every articulation group, with encoded dynamics along the timeline.

**Checkpoint:** run the statistics notebook on your own edition (or an example), check whether it is monophonic per voice, and name one thing a plot shows and one thing it leaves out.

## 4. Searching a score on a binary grid

Open [`04_pattern_search.ipynb`](notebooks/04_pattern_search.ipynb). Parts 1–5 search **your own MEI file** (or Grieg's *Vöglein* by default) for a passage you pick:

1. **Pick a query from the score.** Set `QUERY_MEASURES`, `QUERY_VOICES`, `QUERY_MAX_DURATION_QL` and `GRID_RESOLUTION` (`0.125` for thirty-second notes in Grieg; `0.25` for sixteenth notes in Bach or Buxtehude). On Grieg, bars 1–2 within `1.0` quarter-note length pick out the 10-note bird call across both hands (16 dark cells).
2. **Search in three modes.** Compare **MIDI fixed** (`transpositions=[0]`, exact pitch), **MIDI moving** (`transpositions="all"`, every semitone shift), and **Chroma** (12 pitch classes folded across octaves). CAMAT draws a heatmap of the score at every placement and numbers the hits above `MIN_SCORE`.
3. **Inspect hits on the grid and in the score.** Put any hit numbers into `INSPECT_HITS`: `plot_binary_query_match` overlays the shifted query on the host window (matched cells in pink, missing cells crossed in red, extra notes unpenalized), and `binary_match_sources` highlights the actual MEI notes in Verovio.

A score counts filled cells, not music. A held chord fills the same occupancy cells as repeated short notes, and extra notes do not lower the score. Looking at the score decides whether a hit is a **repeat**, a **transposition**, a **sequence step** or a **false hit**.

**Checkpoint:** pick a motif in your own edition (or Grieg), run both fixed-pitch and every-pitch search, and inspect at least two hits in the Verovio score.

## 5. Talk examples and closing the loop

Parts 6–8 of [`04_pattern_search.ipynb`](notebooks/04_pattern_search.ipynb) bring in the other search workflows from CAMAT and our talks:

- **Define a chord progression yourself (`D -> A -> D` on Bach, Music Theory talk & CAMAT's `chord_progression_search.ipynb`).** Write a three-chord query directly as MIDI pitches and compare **MIDI fixed**, **MIDI moving** and **Chroma** side-by-side, then inspect the top Chroma hit in the Verovio score.
- **Buxtehude Op. I/4, Page 1 (`16-16-4` motif, Buxtehude talk).** Search bars 1–15 of the Violino part at every pitch (`min_score=0.75`): CAMAT finds the 6 motif returns (`+0 st` on F5 in bars 1, 2–3, 8; `-3 st` on D5 in bars 10, 13, 14) alongside 1 sustain shift and 2 partial hits (`0.83`) starting in bar 6 that you filter out by looking at the score.
- **Optional: sketch a grid or write a finding back to MEI.** Open CAMAT's interactive `binary_matrix_designer()` to click/draw a pattern without typing code and search the score with your exported grid (`USE_DESIGNED_QUERY = True`), or set `RUN_SAVE_ANNOT = True` to write a verified hit into `<name>_annotated.mei` as an MEI `<annot type="finding" plist="#...">` linked to the matched notes.

## 6. Wrap-up

- Two or three students show a table, plot or search hit from their own edition (or one of the talk examples).
- Everything stays traceable through `xml_id`: from MEI to `df_pitch` / `df_events` to binary grids and back to the score and `<annot>`.
- A number or a search score is an invitation to look at the score and the source, not a verdict on its own.

**Homework**

1. Run all three notebooks on your own edition (local `.mei` or GitHub link).
2. Write down two short observations: one from `04_statistics.ipynb` (what a distribution shows and what your encoding might be missing) and one from `04_pattern_search.ipynb` (a query you picked and one hit you verified in the score).

## Notebooks

=== "Laptop"

    `python get_notebooks.py` in your folder `seminar-work` copies them into `seminar-work/camat_lectures/04-publishing-and-analysis/`.

=== "Cloud"

    Your `get_notebooks.ipynb` copies them into `work/camat_lectures/04-publishing-and-analysis/`.

All three notebooks are self-contained and run from any local `.mei` file, public GitHub `.mei` link, or built-in example:

- [`04_parse_mei.ipynb`](notebooks/04_parse_mei.ipynb){: download="04_parse_mei.ipynb" }: parse MEI to `df_pitch` and `df_events`, inspect events, draw piano rolls, highlight selections in Verovio.
- [`04_statistics.ipynb`](notebooks/04_statistics.ipynb){: download="04_statistics.ipynb" }: pitch, duration, pitch class, monophony check, transitions, melodic intervals, onset positions, markings per bar, plus the Bach, Buxtehude Op. II/3 and Webern Op. 27 talk examples.
- [`04_pattern_search.ipynb`](notebooks/04_pattern_search.ipynb){: download="04_pattern_search.ipynb" }: binary-grid search on your own MEI (MIDI fixed, MIDI moving, Chroma), hit inspection in Verovio, plus the Bach `D -> A -> D` and Buxtehude Op. I/4 talk examples, interactive designer and optional `<annot>` export.
- For the warm-up, from session 1: [`01_binary_grid.ipynb`](../01-why-encode-music/notebooks/01_binary_grid.ipynb){: download="01_binary_grid.ipynb" }.

## Sources

- CAMAT's reference notebooks: [`mei_parse_tables.ipynb`](https://github.com/egorpol/camat_v2/blob/v0.2.8/notebooks/mei_parse_tables.ipynb), [`df_statistics.ipynb`](https://github.com/egorpol/camat_v2/blob/v0.2.8/notebooks/df_statistics.ipynb), [`binary_pattern_search.ipynb`](https://github.com/egorpol/camat_v2/blob/v0.2.8/notebooks/binary_pattern_search.ipynb), [`chord_progression_search.ipynb`](https://github.com/egorpol/camat_v2/blob/v0.2.8/notebooks/chord_progression_search.ipynb) and [`mei_annotate_selection.ipynb`](https://github.com/egorpol/camat_v2/blob/v0.2.8/notebooks/mei_annotate_selection.ipynb).
- Bach, *Ein feste Burg ist unser Gott*, and Grieg, *Vöglein*, Op. 43 No. 4: [MEI Sample Collection](https://github.com/music-encoding/sample-encodings) (fetched at runtime).
- Buxtehude, *Sonata in G minor*, Op. II No. 3 (BuxWV 261), and *Sonata in B-flat major*, Op. I No. 4 (BuxWV 255): CAMAT corpus edition [DdT 1, vol. 11](https://github.com/egorpol/DdT_1_vol_11) (fetched at runtime).
- Webern, *Variations for Piano*, Op. 27, Movement II: CAMAT corpus edition [webern_op27](https://github.com/egorpol/webern_op27) (`v0.10.0`, CC BY 4.0 MEI encoding; fetched at runtime for analytical plots only).
