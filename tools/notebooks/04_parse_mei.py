# %% [markdown]
# # 1. Parse MEI to tables (`df_pitch` and `df_events`)
#
# Session 4, *From MEI to analysis*: notebook 1 of 3.
#
# Before you can count notes or search for patterns, CAMAT reads your MEI score into two plain tables
# (pandas DataFrames):
#
# | Table | What one row holds | Typical columns |
# |---|---|---|
# | `df_pitch` | one note (tied notes counted once where the tie starts) | `Measure`, `Local Onset`, `Global Onset`, `Duration`, `Logical Duration`, `Pitch`, `Pitch Enharmonic`, `MIDI`, `Voice`, `xml_id` |
# | `df_events` | everything else in the score | rests, barlines, clefs, dynamics, slurs, ties, articulations, lyrics, editorial `<annot>` |
#
# Both tables carry `xml_id`, the identifier of the original `<note>` or mark in your MEI file.
# That identifier lets you go back from a table row or a plot straight to the score.
#
# This notebook follows CAMAT's guide `mei_parse_tables.ipynb` and runs on **any** common-notation MEI file:
#
# - your own local `.mei` file on your laptop (for example an edition you started after session 3, or your Grieg edition),
# - a GitHub link to your `.mei` file (either the normal GitHub page or a raw link), or
# - one of the built-in examples from the CAMAT repository and our recent talks (Bach, Grieg, Buxtehude, Webern).
#
# **How to use this notebook:** run the cells from top to bottom with Shift+Enter. Change `MEI_SOURCE`
# in section 1 to try your own edition or another piece, then run the cells below it again.

# %% [markdown]
# ## Setup
#
# The first cell makes sure CAMAT and Verovio are installed. The second defines small helper functions
# (collapsed because you do not need to read them). The third imports CAMAT's parsing and piano-roll functions.

# %% install
%pip install -q "camat[validation,notebooks]==0.2.8" verovio==6.3.0

# %% helpers: mei_analysis

# %%
from pathlib import Path

import matplotlib.pyplot as plt
from IPython.display import display
from camat import display_filtered_piano_roll, parse_files
from camat.music_utils import draw_piano_roll

# %% [markdown]
# ## 1. Choose your MEI source
#
# First list the built-in examples from the CAMAT repository and our talks, and check whether any
# local `.mei` files are already sitting in this folder or in your session-3 folder.

# %%
list_examples()
find_local_editions();

# %% [markdown]
# Set `MEI_SOURCE` to **one** of:
#
# - a built-in example name: `"bach"`, `"grieg"`, `"buxtehude_op2_03"`, `"buxtehude_op1_04"`, `"webern_op27_ii"`;
# - a local path to your own `.mei` file, for example `"my_piece.mei"` or `"../03-linking-and-editing/grieg_edition_work/edition/mei/work.mei"`;
# - a GitHub link to your `.mei` file, for example `"https://github.com/YOUR-NAME/YOUR-REPO/blob/main/mei/work.mei"`.
#
# Remote files are downloaded once into CAMAT's cache (`~/.cache/camat/downloads`); later runs reuse the
# cached copy. Local files never need the network.

# %%
MEI_SOURCE = "bach"  # Change to your own local path, a GitHub .mei URL, or any example key above.
RUN_FETCH = True     # Set False to stay strictly offline (local files and already-cached URLs still work).
PLOTTING_BACKEND = "plt"  # "plt" for static figures, or "bokeh" for interactive hover and zoom.

mei_path = load_mei_source(MEI_SOURCE, fetch=RUN_FETCH)

# %% [markdown]
# ## 2. Parse to `df_pitch` and `df_events`
#
# `parse_files` reads the MEI file through Verovio and returns one result record per score.
# Always take `results[0]["df_pitch"]` and `results[0]["df_events"]` rather than `last_df`, which is
# only a shortcut for the final pitch table when parsing several files.
#
# - `include_xml_ids=True` keeps every note's MEI `xml:id`.
# - `parse_enharmonic=True` adds `Pitch Enharmonic`, which keeps written spelling (such as F♯ vs. G♭).

# %%
results = dfs_by_name = df_pitch = df_events = None
if mei_path is None:
    print("Skipped. Resolve a valid MEI source in section 1 first.")
else:
    results, dfs_by_name, _last_df = parse_files(
        [str(mei_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    if results:
        df_pitch = results[0]["df_pitch"]
        df_events = results[0]["df_events"]
        voices = sorted(df_pitch["Voice"].dropna().unique().tolist()) if "Voice" in df_pitch.columns else []
        valid_bars = df_pitch["Measure"].dropna() if "Measure" in df_pitch.columns else pd.Series(dtype=float)
        m_min = int(valid_bars.min()) if not valid_bars.empty else "?"
        m_max = int(valid_bars.max()) if not valid_bars.empty else "?"
        print(f"df_pitch:  {len(df_pitch)} notes (MEI bars {m_min}..{m_max})")
        print(f"df_events: {len(df_events)} events")
        print(f"Voices ({len(voices)}): {voices}")
        print(f"df_pitch columns: {list(df_pitch.columns)}")
        display(df_pitch.head(10))
    else:
        print("Skipped. CAMAT did not return tables for this file.")

# %% [markdown]
# ## 3. Inspect `df_events` and follow `xml_id` links back to notes
#
# `df_events` holds everything that is not a note: rests, barlines, clefs, dynamics, slurs, ties,
# articulations, lyrics, figured-bass harmonies (`harm`), and editorial `<annot>` notes.
#
# Events that attach to notes store `start_xml_id` (and `end_xml_id` for spans such as slurs or ties),
# while editorial or analytical `<annot>` entries list their target notes in `plist`.
# The cell below counts every event type, peeks at the first non-structural events, and follows one
# note-linked event back to its rows in `df_pitch`.
#
# <details><summary>Good to know when reading <code>df_events</code></summary>
#
# - If your MEI header contains an `<incip>` (a short incipit excerpt, as in Grieg's *Vöglein*),
#   CAMAT 0.2.8 also lists its header bars and marks in `df_events` (so a 39-bar piece shows 41 `measure` rows).
# - Missing marks in an edition appear as zero counts here: `df_events` can only show what was encoded.
#
# </details>

# %%
if df_events is None or df_events.empty:
    print("Skipped. Parse an MEI file first.")
else:
    display(df_events["type"].value_counts().rename("count").to_frame())

    cols = [
        c for c in ("type", "subtype", "Measure", "Local Onset", "Voice", "text", "start_xml_id", "end_xml_id", "plist")
        if c in df_events.columns
    ]
    non_structural = df_events.loc[~df_events["type"].isin(_STRUCTURAL_EVENTS)]
    print("First musical/editorial events in df_events:")
    display((non_structural if not non_structural.empty else df_events)[cols].head(10))

    has_start = (
        df_events["start_xml_id"].fillna("").astype(str).str.replace(r"[#\s]+", "", regex=True).ne("")
        if "start_xml_id" in df_events.columns
        else pd.Series(False, index=df_events.index)
    )
    has_plist = (
        df_events["plist"].fillna("").astype(str).str.replace(r"[#\s]+", "", regex=True).ne("")
        if "plist" in df_events.columns
        else pd.Series(False, index=df_events.index)
    )
    linked = df_events.loc[
        df_events["type"].isin(("slur", "tie", "hairpin", "artic", "fermata", "annot"))
        & (has_start | has_plist)
    ]
    if not linked.empty:
        sample_event = linked.iloc[0]
        target_ids = []
        for field in ("start_xml_id", "end_xml_id"):
            val = sample_event.get(field)
            if pd.notna(val):
                clean_tok = str(val).strip().lstrip("#")
                if clean_tok and clean_tok not in target_ids:
                    target_ids.append(clean_tok)
        plist_val = sample_event.get("plist")
        if pd.notna(plist_val) and str(plist_val).strip():
            for tok in str(plist_val).split():
                clean_tok = tok.strip().lstrip("#")
                if clean_tok and clean_tok not in target_ids:
                    target_ids.append(clean_tok)
        bar_label = format_bar_label(sample_event.get("Measure"))
        print(
            f"Following a '{sample_event['type']}' event in MEI bar {bar_label} "
            f"to df_pitch via xml_id {target_ids}:"
        )
        if df_pitch is not None and "xml_id" in df_pitch.columns:
            matched_rows = df_pitch.loc[
                df_pitch["xml_id"].isin(target_ids),
                [c for c in ("xml_id", "Measure", "Local Onset", "Voice", "Pitch", "Pitch Enharmonic", "Duration") if c in df_pitch.columns],
            ]
        else:
            matched_rows = pd.DataFrame()
        if matched_rows.empty:
            print("  (This event points to a chord or non-note element rather than a single note xml_id.)")
        else:
            display(matched_rows)
    else:
        print("This score has no note-anchored slur, tie, hairpin, articulation, fermata, or annot events.")

# %% [markdown]
# ## 4. Full piano roll and notes per bar
#
# A piano roll draws each note as a strip at its pitch, as long as the note lasts.
# With `PLOTTING_BACKEND = "bokeh"`, hover any note to see its pitch, written spelling, onset and voice.
# Underneath, a plain pandas bar chart counts notes per MEI bar and names the highest and lowest pitch.

# %%
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
else:
    measure_offsets = results[0].get("measure_offsets") if results else None
    draw_piano_roll(
        df_pitch,
        measure_offsets=measure_offsets,
        backend=PLOTTING_BACKEND,
        show_measure_lines=True,
        colorize_voices=True,
        show_hover=True,
    )
    print(f"Full piano roll: {len(df_pitch)} notes ({PLOTTING_BACKEND})")

    bar_nums = pd.to_numeric(df_pitch["Measure"], errors="coerce").dropna().astype(int)
    notes_per_bar = bar_nums.value_counts().sort_index()
    if not notes_per_bar.empty:
        fig, ax = plt.subplots(figsize=(min(14.0, max(8.0, len(notes_per_bar) * 0.22 + 2.5)), 3.2))
        notes_per_bar.plot.bar(ax=ax, color="#1d6f72", width=0.8)
        ax.set_xlabel("MEI bar")
        ax.set_ylabel("Notes")
        ax.set_title("Notes per MEI bar")
        if len(notes_per_bar) > 40:
            step = max(1, len(notes_per_bar) // 20)
            for i, label in enumerate(ax.get_xticklabels()):
                if i % step != 0:
                    label.set_visible(False)
        plt.xticks(rotation=0)
        plt.tight_layout()
        plt.show()
        plt.close(fig)

    high = df_pitch.loc[df_pitch["MIDI"].idxmax()]
    low = df_pitch.loc[df_pitch["MIDI"].idxmin()]
    high_bar = format_bar_label(high["Measure"])
    low_bar = format_bar_label(low["Measure"])
    print(
        f"Highest note: {high['Pitch']} (MIDI {int(high['MIDI'])}) in MEI bar {high_bar}.  "
        f"Lowest note: {low['Pitch']} (MIDI {int(low['MIDI'])}) in MEI bar {low_bar}."
    )

# %% [markdown]
# ## 5. Filter a selection and highlight it in the score
#
# `display_filtered_piano_roll` narrows `df_pitch` to a bar range and voice (or voices).
# Leave `VOICE_QUERY = "auto"` to pick the top melodic voice automatically (for example Soprano in Bach
# or Violino in Buxtehude), set `VOICE_QUERY = None` for all voices, or paste exact voice names printed
# in section 2.
#
# Because every selected row still carries its `xml_id`, the second cell highlights the exact same
# notes back on the rendered Verovio score — closing the `MEI -> df_pitch -> score` loop from our talks.

# %%
MEASURE_RANGE = (1, 4)  # Inclusive MEI bar range, or None for all bars.
VOICE_QUERY = "auto"    # "auto", None (all voices), or a list like ["P1 - Voice 1"].

selection = None
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
else:
    checked, resolved_voices = filter_notes(
        df_pitch, measure_range=MEASURE_RANGE, voice_query=VOICE_QUERY, source_key=MEI_SOURCE,
    )
    if not checked.empty:
        norm_range = normalize_measure_range(MEASURE_RANGE)
        selection = display_filtered_piano_roll(
            df_pitch,
            measure_range=norm_range,
            voice_query=resolved_voices,
            results=results,
            plotting_backend=PLOTTING_BACKEND,
            show_measure_lines=True,
            colorize_voices=True,
            display_selection=True,
            display_mode="head",
            display_max_rows=15,
        )
        print(f"Selection: {len(selection)} notes")
        if "xml_id" in selection.columns:
            print("First xml_id values:", selection["xml_id"].head(5).tolist())

# %%
if selection is None or selection.empty:
    print("Skipped. Build a non-empty selection above first.")
elif is_restricted_score_svg(MEI_SOURCE, mei_path):
    print("Skipping score SVG preview for Webern Op. 27 (analytical tables and piano rolls only).")
else:
    render_highlighted_score(mei_path, selection, color="#cf268c", max_pages=2)

# %% [markdown]
# ## 6. Try the other plotting backend, or a scholarly multi-staff edition
#
# Run the first cell to see the full piano roll in the alternate backend (`bokeh` <-> `plt`).
#
# **Try this next:** scroll back to section 1 and change `MEI_SOURCE` to:
#
# - `"buxtehude_op2_03"` — a 5-staff Baroque sonata from *DdT* I/11 (7,959 notes, 1,681 events, figured bass `<harm>`, and editorial `<annot>` notes from the Buxtehude talk);
# - `"grieg"` — or your own session-3 Grieg edition (`../03-linking-and-editing/grieg_edition_work/edition/mei/work.mei`) to see the marks you restored show up in `df_events`;
# - **your own `.mei` file** (local path or GitHub link) to inspect its staves, bar numbering, notes and markings.

# %%
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
else:
    other_backend = "plt" if str(PLOTTING_BACKEND).lower() == "bokeh" else "bokeh"
    measure_offsets = results[0].get("measure_offsets") if results else None
    draw_piano_roll(
        df_pitch,
        measure_offsets=measure_offsets,
        backend=other_backend,
        show_measure_lines=True,
        colorize_voices=True,
        show_hover=True,
    )
    print(f"Same score drawn with backend={other_backend!r}.")

# %% [markdown]
# ## 7. Optional: export `df_pitch` and `df_events` as CSV
#
# Nothing is written to disk unless you set `RUN_EXPORT = True`. Exporting lets you open your tables
# in another tool or keep a snapshot beside your edition.

# %%
RUN_EXPORT = False  # Set True to write <stem>_pitch.csv and <stem>_events.csv in the current folder.

if not RUN_EXPORT:
    print("Export is off (RUN_EXPORT = False). Set RUN_EXPORT = True to save CSV copies.")
elif df_pitch is None or mei_path is None:
    print("Skipped. Parse an MEI file first.")
else:
    stem = source_stem(MEI_SOURCE, mei_path)
    pitch_csv = Path.cwd() / f"{stem}_pitch.csv"
    events_csv = Path.cwd() / f"{stem}_events.csv"
    df_pitch.to_csv(pitch_csv, index=False)
    df_events.to_csv(events_csv, index=False)
    print(f"Wrote {pitch_csv} ({len(df_pitch)} rows)")
    print(f"Wrote {events_csv} ({len(df_events)} rows)")
