# %% [markdown]
# # 3. Pattern search on binary grids
#
# Session 4, *From MEI to analysis*: notebook 3 of 3.
#
# This notebook is self-contained (you do not need to run notebooks 1 or 2 first). It follows CAMAT's
# guides `binary_pattern_search.ipynb` and `chord_progression_search.ipynb` and lets you search **any**
# MEI score — your own local file, a GitHub link, or one of our seminar and talk examples — for a short
# musical figure.
#
# Remember the binary grid from session 1 (`01_binary_grid.ipynb`): each row is a pitch, each column is a
# fixed time step (for example a sixteenth or thirty-second note), and a dark cell means that pitch is
# sounding. CAMAT slides a *query* grid across the *host* piece and scores every placement by the share
# of the query's dark cells that are filled there too (`1.0` = all dark cells filled).
#
# - **Part A (sections 1–5):** pick a short passage from your own MEI (or Grieg's *Vöglein* by default),
#   search at the printed pitch (`MIDI fixed`), at every pitch (`MIDI moving`), and across octaves
#   (`Chroma`), then inspect each hit both on the binary grid and highlighted in the Verovio score.
# - **Part B (sections 6–8):** run the two other pattern-search examples from our talks — Bach's
#   `D -> A -> D` chord progression (Music Theory talk) and Buxtehude's Op. I/4 `16-16-4` motif
#   (Buxtehude talk) — plus an optional interactive grid editor and `<annot>` export back to MEI.
#
# **How to use this notebook:** run the cells from top to bottom with Shift+Enter. Change `MEI_SOURCE`
# and the query settings in sections 1–2 to search your own edition.

# %% [markdown]
# ## Setup

# %% install
%pip install -q "camat[validation,notebooks]==0.2.8" verovio==6.3.0

# %% helpers: mei_analysis

# %%
import matplotlib.pyplot as plt
import pandas as pd
from IPython.display import display
from camat import parse_files
from camat.binary_query import plot_binary_query_match, plot_query_heatmaps, search_binary_query
from camat.binary_roundtrip import binary_match_sources, prepare_binary_timeline
from camat.music_utils import create_binary_matrix_bundle

# %% [markdown]
# ## 1. Choose your MEI source and parse
#
# Default is Grieg's *Vöglein* (bars 1–2 hold the ten-note bird call across both hands, used in session 3
# and the Music Theory talk). Replace `MEI_SOURCE` with your own local `.mei` path, a GitHub link to your
# edition, or another built-in example (`"bach"`, `"buxtehude_op1_04"`, `"buxtehude_op2_03"`).

# %%
list_examples()
find_local_editions();

# %%
MEI_SOURCE = "grieg"      # Example key, local .mei path, or GitHub .mei URL.
RUN_FETCH = True          # Downloads remote URLs once into CAMAT's cache; local paths need no network.

mei_path = load_mei_source(MEI_SOURCE, fetch=RUN_FETCH)

results = df_pitch = None
if mei_path is None:
    print("Skipped. Resolve a valid MEI source above first.")
else:
    results, _dfs_by_name, _last_df = parse_files(
        [str(mei_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    if results and not results[0]["df_pitch"].empty:
        df_pitch = results[0]["df_pitch"]
        voices = sorted(df_pitch["Voice"].dropna().unique().tolist())
        valid_bars = df_pitch["Measure"].dropna() if "Measure" in df_pitch.columns else pd.Series(dtype=float)
        bar_span = f"{int(valid_bars.min())}..{int(valid_bars.max())}" if not valid_bars.empty else "?"
        print(f"Parsed {len(df_pitch)} notes across MEI bars {bar_span}. Voices: {voices}")
    else:
        print("Skipped. CAMAT found no notes in this file.")

# %% [markdown]
# ## 2. Pick a query passage and build binary grids
#
# Choose a short passage from your score as the query:
#
# - `QUERY_MEASURES`: inclusive MEI bar range (for Grieg, bars 1–2 contain the pickup and its landing note).
# - `QUERY_VOICES`: `None` keeps all staves/voices together, or give a list like `["P1 - Voice 1"]`.
# - `QUERY_MAX_DURATION_QL`: trim the query to its first `N` quarter-note lengths (`1.0` on Grieg keeps
#   the 10-note bird call across both hands; set `None` to keep the whole bar selection).
# - `GRID_RESOLUTION`: quarter-note length per column (`0.125` = thirty-second note, `0.25` = sixteenth note).
#
# `prepare_binary_timeline` shifts pickup bars so the grid starts at time 0 while remembering the original
# score timeline (`source_time_origin`). We build both a **MIDI** grid (exact pitches) and a **Chroma**
# grid (12 pitch classes folded across octaves).

# %%
QUERY_MEASURES = (1, 2)      # Inclusive MEI bar range for the query passage.
QUERY_VOICES = None          # None = all voices, or e.g. ["P1 - Voice 1"] / ["Violino. - Voice 1"].
QUERY_MAX_DURATION_QL = 1.0  # Keep notes starting within this span (in quarter notes), or None for all.
GRID_RESOLUTION = 0.125      # 0.125 = 32nd note (Grieg); try 0.25 (16th note) for Bach or Buxtehude.

host_midi = query_midi = host_chroma = query_chroma = query_notes = None
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file in section 1 first.")
else:
    notes, measure_offsets, source_origin = prepare_binary_timeline(df_pitch, results[0]["measure_offsets"])
    grid_opts = dict(
        resolution_method="manual",
        manual_resolution=GRID_RESOLUTION,
        row_order="high_to_low",
        include_provenance=True,
    )
    host_midi = create_binary_matrix_bundle(notes, measure_offsets=measure_offsets, y_mode="minmax", **grid_opts)
    host_midi.meta["source_time_origin"] = source_origin
    host_chroma = create_binary_matrix_bundle(notes, measure_offsets=measure_offsets, y_mode="chroma", **grid_opts)
    host_chroma.meta["source_time_origin"] = source_origin

    query_notes, _ = extract_query_notes(
        notes,
        measure_range=QUERY_MEASURES,
        voice_query=QUERY_VOICES,
        max_duration_ql=QUERY_MAX_DURATION_QL,
        source_key=MEI_SOURCE,
    )
    if not query_notes.empty:
        query_midi = create_binary_matrix_bundle(query_notes, y_mode="minmax", **grid_opts)
        query_chroma = create_binary_matrix_bundle(query_notes, y_mode="chroma", **grid_opts)

        print(
            f"Query: {len(query_notes)} note(s) -> MIDI grid {query_midi.matrix.shape} "
            f"({int(query_midi.matrix.sum())} dark cells), host MIDI grid {host_midi.matrix.shape}."
        )
        plot_query_grid(query_midi, title=f"Query grid ({len(query_notes)} notes, {int(query_midi.matrix.sum())} dark cells)")
        if not is_restricted_score_svg(MEI_SOURCE, mei_path):
            render_highlighted_score(mei_path, query_notes, color="#cf268c", max_pages=1)

# %% [markdown]
# ## 3. Search at the printed pitch (`MIDI fixed`)
#
# First the query keeps its exact printed pitch (`transpositions=[0]`). `MIN_SCORE = 0.75` keeps every
# placement where at least three quarters of the query's dark cells are filled.
#
# In the heatmap below, time runs left to right; each thin column is one start position, coloured from
# dark (`0.0`) to bright yellow (`1.0`). Numbered circles mark the hits in the table.

# %%
MIN_SCORE = 0.75  # Share of the query's dark cells that must be filled (0.0 to 1.0).

fixed_result = fixed_table = None
if host_midi is None or query_midi is None:
    print("Skipped. Build the query and host grids in section 2 first.")
else:
    fixed_result = search_binary_query(
        host_midi, query_midi, transpositions=[0], min_score=MIN_SCORE, top_n=None,
    )
    fixed_table = summarize_hits(host_midi, fixed_result, df_pitch)
    print(f"MIDI fixed (printed pitch): {len(fixed_table)} hit(s) with score >= {MIN_SCORE}.")
    display(fixed_table)
    if not fixed_result["maps"].empty:
        plot_query_heatmaps({"MIDI fixed (printed pitch)": fixed_result}, GRID_RESOLUTION, rank=None)
        plt.show()

# %% [markdown]
# ## 4. Search at every pitch (`MIDI moving`) and across octaves (`Chroma`)
#
# Allowing the query to slide vertically (`transpositions="all"`) finds exact transpositions and
# sequence steps — as well as passages that fill the same grid cells for a different musical reason.
# Now the heatmap has one row per semitone shift (`+0 st` is the printed pitch).
#
# Underneath, `host_chroma` folds all octaves into 12 pitch classes (`C` through `B`) and searches across
# all 12 pitch-class rotations.

# %%
every_result = every_table = chroma_result = chroma_table = None
if host_midi is None or query_midi is None:
    print("Skipped. Build the query and host grids in section 2 first.")
else:
    every_result = search_binary_query(
        host_midi, query_midi, transpositions="all", min_score=MIN_SCORE, top_n=None,
    )
    every_table = summarize_hits(host_midi, every_result, df_pitch)
    print(f"MIDI moving (every pitch): {len(every_table)} hit(s) with score >= {MIN_SCORE}.")
    display(every_table)
    if not every_result["maps"].empty:
        plot_query_heatmaps({"MIDI moving (every pitch)": every_result}, GRID_RESOLUTION, rank=None)
        plt.show()

    chroma_result = search_binary_query(
        host_chroma, query_chroma, transpositions="all", min_score=MIN_SCORE, top_n=None,
    )
    chroma_table = summarize_hits(host_chroma, chroma_result, df_pitch)
    print(f"Chroma (octaves folded, all 12 pitch-class shifts): {len(chroma_table)} hit(s) with score >= {MIN_SCORE}.")
    display(chroma_table.head(15))

# %% [markdown]
# ## 5. Inspect hits on the grid and in the Verovio score
#
# Put any hit numbers from the `MIDI moving` table above into `INSPECT_HITS`. For each hit:
#
# 1. `plot_binary_query_match` places the shifted query next to the score window: pink outlines mark
#    matched cells, red crosses mark missing cells, and dark cells without an outline are extra notes
#    (they do not lower the score).
# 2. `binary_match_sources` recovers the actual MEI `xml_id`s behind the dark cells and highlights them
#    in the Verovio score.
#
# **What to ask when you look at the score:** is this hit an exact repeat (or transposition), a step of a
# diatonic sequence (same rhythm and shape, slightly changed intervals), or a false hit (for example a
# held chord that fills the same grid cells as repeated short notes)?

# %%
INSPECT_HITS = [1, 4, 10]  # Change to any hit numbers from the MIDI moving table above.

if every_result is None or every_table is None or every_table.empty:
    print("Skipped. Run the every-pitch search in section 4 first.")
else:
    n_hits = len(every_result["matches"])
    for hit_num in INSPECT_HITS:
        if hit_num not in range(1, n_hits + 1):
            print(f"! Hit {hit_num} is out of range (valid hits: 1..{n_hits}).")
            continue
        row = every_result["matches"].iloc[hit_num - 1]
        bars = every_table.loc[hit_num, "bars"]
        print(
            f"=== Hit {hit_num}: score={row['score']:.3f}, shift={int(row['transpose_semitones']):+d} st, "
            f"MEI bar(s) {bars} ({int(row['shared_cells'])}/{int(row['required_cells'])} cells) ==="
        )
        fig = plot_binary_query_match(host_midi, every_result, rank=hit_num - 1)
        fig.suptitle(f"Hit {hit_num} (bars {bars}, {int(row['transpose_semitones']):+d} st)")
        plt.show()
        plt.close(fig)

        kernel = every_result["variants"][(row["time_scale"], row["transpose_semitones"])]["kernel"]
        matched_notes = binary_match_sources(host_midi, kernel, int(row["row"]), int(row["col"]))["matched_notes"]
        if not is_restricted_score_svg(MEI_SOURCE, mei_path):
            render_highlighted_score(mei_path, matched_notes, color="#cf268c", max_pages=1)

# %% [markdown]
# ## 6. Music Theory talk & CAMAT guide: define a chord progression yourself (`D -> A -> D`)
#
# You do not have to copy a query from a score. As in CAMAT's `chord_progression_search.ipynb` and the
# Music Theory talk, you can write a harmonic hypothesis directly as MIDI pitches — here **D major ->
# A major -> D major** (1 quarter note each) — and compare all three search modes side-by-side on Bach's
# *Ein feste Burg*:
#
# - **MIDI fixed:** exact voicing (`D4-F#4-A4 -> A3-C#4-E4 -> D4-F#4-A4`);
# - **MIDI moving:** the same voicing shifted to any pitch height;
# - **Chroma:** `D-F#-A -> A-C#-E -> D-F#-A` in any register or voicing across the four voices.
#
# Notice in the Chroma hits why inspecting the score still matters: containment overlap lets related
# progressions (such as `G-A-D`) score high whenever most of the query's cells are covered.

# %%
bach_path = load_mei_source("bach", fetch=RUN_FETCH)
if bach_path is None:
    print("Skipped Bach D->A->D showcase (set RUN_FETCH = True to download once).")
else:
    bach_res, _, _ = parse_files(
        [str(bach_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    bach_df = bach_res[0]["df_pitch"]
    bach_notes, bach_offsets, bach_origin = prepare_binary_timeline(bach_df, bach_res[0]["measure_offsets"])

    chord_rows = [
        {"MIDI": pitch, "Global Onset": float(step), "Duration": 1.0, "Voice": chord_name}
        for step, (chord_name, pitches) in enumerate([
            ("D", [62, 66, 69]),  # D4, F#4, A4
            ("A", [57, 61, 64]),  # A3, C#4, E4
            ("D", [62, 66, 69]),  # D4, F#4, A4
        ])
        for pitch in pitches
    ]
    chord_query_df = pd.DataFrame(chord_rows)

    bach_opts = dict(resolution_method="manual", manual_resolution=0.25, row_order="high_to_low", include_provenance=True)
    bach_host_midi = create_binary_matrix_bundle(bach_notes, measure_offsets=bach_offsets, y_mode="minmax", **bach_opts)
    bach_host_midi.meta["source_time_origin"] = bach_origin
    bach_q_midi = create_binary_matrix_bundle(chord_query_df, y_mode="minmax", **bach_opts)

    bach_host_chroma = create_binary_matrix_bundle(bach_notes, measure_offsets=bach_offsets, y_mode="chroma", **bach_opts)
    bach_host_chroma.meta["source_time_origin"] = bach_origin
    bach_q_chroma = create_binary_matrix_bundle(chord_query_df, y_mode="chroma", **bach_opts)

    dad_results = {
        "MIDI fixed": search_binary_query(bach_host_midi, bach_q_midi, transpositions=[0], top_n=5),
        "MIDI moving": search_binary_query(bach_host_midi, bach_q_midi, transpositions="all", top_n=5),
        "Chroma": search_binary_query(bach_host_chroma, bach_q_chroma, transpositions=[0], top_n=5),
    }
    dad_hosts = {"MIDI fixed": bach_host_midi, "MIDI moving": bach_host_midi, "Chroma": bach_host_chroma}
    for case_name, res_case in dad_results.items():
        print(f"--- {case_name} (top 5) ---")
        display(summarize_hits(dad_hosts[case_name], res_case, bach_df))

    plot_query_heatmaps(dad_results, 0.25, rank=None, aggregate_transpositions=True)
    plt.show()

    # Highlight the top Chroma candidate directly in the Bach chorale score.
    top_chroma = dad_results["Chroma"]["matches"].iloc[0]
    top_kernel = dad_results["Chroma"]["variants"][(top_chroma["time_scale"], top_chroma["transpose_semitones"])]["kernel"]
    top_notes = binary_match_sources(bach_host_chroma, top_kernel, int(top_chroma["row"]), int(top_chroma["col"]))["matched_notes"]
    print(f"Top Chroma hit: score={top_chroma['score']:.3f} in MEI bar(s) {format_bars(top_notes['Measure'].tolist())}")
    render_highlighted_score(bach_path, top_notes, color="#cf268c", max_pages=1)

# %% [markdown]
# ## 7. Buxtehude talk: tracing the `16-16-4` motif on Page 1 of Op. I/4 (BuxWV 255)
#
# In the Buxtehude talk, we searched Page 1 (MEI bars 1–15) of Buxtehude's *Sonata in B-flat major*,
# Op. I No. 4 (`egorpol/DdT_1_vol_11`), for the Violino's opening three-note `16-16-4` figure in bar 1
# (`F5-F5-F5`, `1 x 6` grid at `0.25` QL resolution).
#
# Searching at every pitch (`transpositions="all"`, `min_score=0.75`) surfaces **9 candidates**:
# the **6 musical motif returns** (bars 1, 2–3, 8 at `+0 st` on F5; bars 10, 13, 14 at `-3 st` on D5),
# **1 shifted sustain overlap** inside bar 14, and **2 partial hits** (`0.83`) starting in bar 6
# (bars 6 and 6–7) that you filter out by inspecting the score.

# %%
bux14_path = load_mei_source("buxtehude_op1_04", fetch=RUN_FETCH)
if bux14_path is None:
    print("Skipped Buxtehude Op. I/4 showcase (set RUN_FETCH = True to download once).")
else:
    bux14_res, _, _ = parse_files(
        [str(bux14_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    bux14_df = bux14_res[0]["df_pitch"]
    bux14_notes, bux14_offsets, bux14_origin = prepare_binary_timeline(bux14_df, bux14_res[0]["measure_offsets"])

    # Restrict host to Page 1 (MEI bars 1-15) Violino; query = bar 1 Violino (3 notes: 16-16-4).
    p1_vln = bux14_notes.loc[
        bux14_notes["Measure"].between(1, 15) & bux14_notes["Voice"].str.startswith("Violino")
    ].copy()
    q_bux, _ = extract_query_notes(p1_vln, measure_range=(1, 1), voice_query=["Violino. - Voice 1"])

    bux_grid_opts = dict(y_mode="minmax", resolution_method="manual", manual_resolution=0.25, row_order="high_to_low", include_provenance=True)
    bux_host = create_binary_matrix_bundle(p1_vln, measure_offsets=bux14_offsets, **bux_grid_opts)
    bux_host.meta["source_time_origin"] = bux14_origin
    bux_query = create_binary_matrix_bundle(q_bux, **bux_grid_opts)

    bux_every = search_binary_query(bux_host, bux_query, transpositions="all", min_score=0.75, top_n=None, max_time_iou=0.5)
    bux_table = summarize_hits(bux_host, bux_every, bux14_df)
    print(f"Buxtehude Op. I/4 Page 1 Violino: {len(bux_table)} candidates (query shape {bux_query.matrix.shape}, {int(bux_query.matrix.sum())} dark cells).")
    display(bux_table)

    plot_query_heatmaps({"Buxtehude Op. I/4 Page 1 (16-16-4 motif)": bux_every}, 0.25, rank=None)
    plt.show()

    # Highlight all score=1.0 matched notes on Page 1 of the Verovio score.
    exact_rows = bux_every["matches"].loc[bux_every["matches"]["score"] >= 0.999]
    exact_frames = []
    for hit in exact_rows.itertuples():
        kern = bux_every["variants"][(hit.time_scale, hit.transpose_semitones)]["kernel"]
        exact_frames.append(binary_match_sources(bux_host, kern, int(hit.row), int(hit.col))["matched_notes"])
    if exact_frames:
        all_exact_notes = pd.concat(exact_frames, ignore_index=True).drop_duplicates(subset=["xml_id"])
        render_highlighted_score(bux14_path, all_exact_notes, color="#cf268c", max_pages=1)

# %% [markdown]
# ## 8. Optional: sketch a pattern interactively, or save a finding back to MEI
#
# ### 8a. Interactive pattern designer (Music Theory talk)
#
# Want to sketch or tweak a motif by clicking cells instead of writing code?
#
# 1. Set `SHOW_DESIGNER = True` and run the first cell to open CAMAT's interactive
#    `binary_matrix_designer()` widget preloaded with your query grid and its row-order metadata.
# 2. Click or draw cells, then press **Export Matrix** (this saves `binary_matrix_ui_data` and
#    `binary_matrix_ui_meta` in the notebook).
# 3. Set `USE_DESIGNED_QUERY = True` in the second cell and run it to search `host_midi` at every
#    pitch, plot the heatmap, and highlight a hit in the Verovio score.

# %%
SHOW_DESIGNER = False  # Set True in Jupyter / VS Code to open the interactive click-to-draw grid widget.

if SHOW_DESIGNER:
    from camat.binary_matrix_designer import binary_matrix_designer

    if query_midi is not None:
        proto = query_midi.matrix.copy()
        proto_row_order = query_midi.meta.get("row_order", "high_to_low")
        proto_meta = {
            "row_order": proto_row_order,
            "origin": query_midi.meta.get("origin", "upper" if proto_row_order == "high_to_low" else "lower"),
            "resolution": float(query_midi.meta.get("resolution", GRID_RESOLUTION)),
            "y_mode": query_midi.meta.get("y_mode", "minmax"),
            "y_min": int(query_midi.meta.get("y_min", 0)),
            "y_max": int(query_midi.meta.get("y_max", proto.shape[0] - 1)),
        }
        designer = binary_matrix_designer(
            rows=proto.shape[0],
            cols=proto.shape[1],
            max_size=max(64, *proto.shape),
            prototype=proto,
            prototype_meta=proto_meta,
            flip_vertical=(proto_row_order == "low_to_high"),
            display_ui=False,
        )
    else:
        y_low = int(host_midi.meta.get("y_min", 60)) if host_midi is not None else 60
        proto_meta = {
            "row_order": "high_to_low",
            "origin": "upper",
            "resolution": float(GRID_RESOLUTION),
            "y_mode": "minmax",
            "y_min": y_low,
            "y_max": y_low + 7,
        }
        designer = binary_matrix_designer(
            rows=8,
            cols=8,
            prototype_meta=proto_meta,
            flip_vertical=False,
            display_ui=False,
        )
    display(designer)
else:
    print("Interactive designer is off (set SHOW_DESIGNER = True to open it in Jupyter / VS Code).")

# %%
USE_DESIGNED_QUERY = False  # After clicking 'Export Matrix' above, set True and run this cell.
DESIGNED_MIN_SCORE = 0.75   # Share of the designed grid's dark cells that must be filled (0.0 to 1.0).
DESIGNED_INSPECT_HIT = 1    # Hit number from the table below to highlight in Verovio.

designed_query = designed_result = designed_table = None
if not USE_DESIGNED_QUERY:
    print("Designed-query search is off (export a matrix above, then set USE_DESIGNED_QUERY = True).")
elif host_midi is None:
    print("Skipped. Parse a score and build host_midi in sections 1-2 first.")
elif "binary_matrix_ui_data" not in globals() or "binary_matrix_ui_meta" not in globals():
    print("! No exported grid found. Set SHOW_DESIGNER = True above, edit cells, and click 'Export Matrix' first.")
else:
    designed_query = build_designed_query_bundle(
        globals()["binary_matrix_ui_data"],
        globals()["binary_matrix_ui_meta"],
        host_midi,
    )
    if designed_query is not None:
        designed_result = search_binary_query(
            host_midi, designed_query, transpositions="all", min_score=DESIGNED_MIN_SCORE, top_n=None,
        )
        designed_table = summarize_hits(host_midi, designed_result, df_pitch)
        print(
            f"Designed query {designed_query.matrix.shape} ({int(designed_query.matrix.sum())} dark cells): "
            f"{len(designed_table)} hit(s) with score >= {DESIGNED_MIN_SCORE}."
        )
        display(designed_table.head(15))
        if not designed_result["maps"].empty:
            plot_query_heatmaps(
                {"Designed query (every pitch)": designed_result},
                float(host_midi.meta["resolution"]),
                rank=None,
            )
            plt.show()
        if not designed_result["matches"].empty:
            n_designed = len(designed_result["matches"])
            if DESIGNED_INSPECT_HIT not in range(1, n_designed + 1):
                print(f"! DESIGNED_INSPECT_HIT={DESIGNED_INSPECT_HIT} is out of range (valid hits: 1..{n_designed}).")
            else:
                d_row = designed_result["matches"].iloc[DESIGNED_INSPECT_HIT - 1]
                d_bars = designed_table.loc[DESIGNED_INSPECT_HIT, "bars"]
                print(
                    f"=== Designed hit {DESIGNED_INSPECT_HIT}: score={d_row['score']:.3f}, "
                    f"shift={int(d_row['transpose_semitones']):+d} st, MEI bar(s) {d_bars} "
                    f"({int(d_row['shared_cells'])}/{int(d_row['required_cells'])} cells) ==="
                )
                fig = plot_binary_query_match(host_midi, designed_result, rank=DESIGNED_INSPECT_HIT - 1)
                fig.suptitle(f"Designed hit {DESIGNED_INSPECT_HIT} (bars {d_bars}, {int(d_row['transpose_semitones']):+d} st)")
                plt.show()
                plt.close(fig)

                d_kernel = designed_result["variants"][(d_row["time_scale"], d_row["transpose_semitones"])]["kernel"]
                d_notes = binary_match_sources(
                    host_midi, d_kernel, int(d_row["row"]), int(d_row["col"])
                )["matched_notes"]
                if not is_restricted_score_svg(MEI_SOURCE, mei_path):
                    render_highlighted_score(mei_path, d_notes, color="#cf268c", max_pages=1)

# %% [markdown]
# ### 8b. Close the loop: write a finding `<annot>` into a copy of your MEI
#
# As in both talks (and CAMAT's `mei_annotate_selection.ipynb`), once you inspect a search hit in the
# score and decide what it means musically, you can save your note directly as an MEI `<annot>` element
# pointing to the matched notes via `@plist`.
#
# Nothing is written until you set `RUN_SAVE_ANNOT = True`. By default it writes a new file
# `<name>_annotated.mei` in this folder, leaving your original MEI untouched.

# %%
RUN_SAVE_ANNOT = False  # Set True to save <annot> into <stem>_annotated.mei in this folder.
FINDING_HIT = 1         # Hit number from the Part A MIDI moving table (section 4).
FINDING_LABEL = "repeat"  # e.g. "repeat", "sequence-step", "false-hit", or your own label.
FINDING_TEXT = "Write one sentence here about what you see in the score for this hit."

if not RUN_SAVE_ANNOT:
    print("Saving is off (RUN_SAVE_ANNOT = False). Pick a hit, write FINDING_TEXT, and set RUN_SAVE_ANNOT = True.")
elif every_result is None or every_result["matches"].empty:
    print("Skipped. Run the Part A search in section 4 first.")
elif FINDING_HIT not in range(1, len(every_result["matches"]) + 1):
    print(f"! Hit {FINDING_HIT} is out of range (1..{len(every_result['matches'])}).")
else:
    hit_row = every_result["matches"].iloc[FINDING_HIT - 1]
    hit_kernel = every_result["variants"][(hit_row["time_scale"], hit_row["transpose_semitones"])]["kernel"]
    hit_notes = binary_match_sources(host_midi, hit_kernel, int(hit_row["row"]), int(hit_row["col"]))["matched_notes"]
    save_finding_annot(
        mei_path,
        hit_notes,
        text=FINDING_TEXT,
        label=FINDING_LABEL,
        annot_id="seminar-finding",
        source=MEI_SOURCE,
    )
