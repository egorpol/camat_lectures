# %% [markdown]
# # 2. Statistics from `df_pitch` and `df_events`
#
# Session 4, *From MEI to analysis*: notebook 2 of 3.
#
# This notebook is self-contained (you do not need to run notebook 1 first). It follows CAMAT's guide
# `df_statistics.ipynb`: starting from **one MEI file** (your own local file, a GitHub link, or a built-in
# example), it builds `df_pitch` and `df_events` and compares a short selection against the full piece:
#
# 1. **Pitch distribution** (written spelling or MIDI height);
# 2. **Duration distribution** (`Duration` vs. tied `Logical Duration`);
# 3. **Pitch-class distributions** (MIDI pitch classes vs. written enharmonic spelling);
# 4. **Monophony check** before sequential statistics;
# 5. **Successive pitch transitions** and **signed melodic intervals**;
# 6. **Metrical onset positions** within the bar (pickup-aligned from MEI);
# 7. **Markings per bar** from `df_events`;
# 8. **Talk examples** showing how to go beyond built-in plots with a few lines of pandas:
#    declared-tonic scale degrees (Music Theory talk), Buxtehude Op. II/3 comparing original staves
#    against DdT's realization (Buxtehude talk), and joining `df_pitch` with `df_events` on Webern
#    Op. 27, Movement II (Music Theory talk).
#
# **How to use this notebook:** run the cells from top to bottom with Shift+Enter. Switch `MEI_SOURCE`
# to your own edition or another example, or change `PLOTTING_BACKEND` between `"plt"` and `"bokeh"`.

# %% [markdown]
# ## Setup

# %% install
%pip install -q "camat[validation,notebooks]==0.2.8" verovio==6.3.0

# %% helpers: mei_analysis

# %%
import xml.etree.ElementTree as ET

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from camat import (
    check_monophonic_input,
    display_duration_distribution,
    display_filtered_piano_roll,
    display_melodic_interval_distribution,
    display_onset_position_histogram,
    display_pitch_class_distributions,
    display_pitch_distribution,
    display_successive_pitch_transition_heatmaps,
    parse_files,
)

# %% [markdown]
# ## 1. Choose your MEI source and parse
#
# Default is Bach's *Ein feste Burg* (used across CAMAT's guides and the Music Theory talk), where every
# voice is monophonic so all six distribution plots run on both the selection and the full chorale.
#
# Replace `MEI_SOURCE` with your own local `.mei` path, a GitHub `.mei` link, or another preset
# (`"grieg"`, `"buxtehude_op2_03"`, `"buxtehude_op1_04"`, `"webern_op27_ii"`).

# %%
list_examples()
find_local_editions();

# %%
MEI_SOURCE = "bach"       # Example key, local .mei path, or GitHub .mei URL.
RUN_FETCH = True          # Downloads remote URLs once into CAMAT's cache; local paths need no network.
PLOTTING_BACKEND = "plt"  # "plt" (static matplotlib) or "bokeh" (interactive hover & zoom).

mei_path = load_mei_source(MEI_SOURCE, fetch=RUN_FETCH)

results = dfs_by_name = df_pitch = df_events = None
if mei_path is None:
    print("Skipped. Resolve a valid MEI source above first.")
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
        print(f"df_pitch:  {len(df_pitch)} notes")
        print(f"df_events: {len(df_events)} events")
        print(f"Voices:    {voices}")
        display(df_pitch.head(8))
    else:
        print("Skipped. CAMAT did not return tables for this file.")

# %% [markdown]
# ## 2. Optional selection (compare one excerpt against the full score)
#
# As in the Music Theory talk (opening Soprano bars vs. full 4-voice chorale), comparing a short
# selection with the whole piece immediately shows how register, rhythm and pitch distribution differ
# between a melody and its accompaniment. Set `COMPARE_SELECTION = False` to inspect only the full piece.

# %%
COMPARE_SELECTION = True
MEASURE_RANGE = (1, 4)  # Inclusive MEI bar range, or None for all bars.
VOICE_QUERY = "auto"    # "auto" picks the top voice, None keeps all voices, or pass e.g. ["P1 - Voice 1"].

selection = analysis_sources = analysis_labels = None
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
elif not COMPARE_SELECTION:
    analysis_sources = df_pitch
    analysis_labels = ["full piece"]
    print(f"Using the full piece ({len(df_pitch)} notes).")
else:
    checked, resolved_voices = filter_notes(
        df_pitch, measure_range=MEASURE_RANGE, voice_query=VOICE_QUERY, source_key=MEI_SOURCE,
    )
    if checked.empty:
        analysis_sources = df_pitch
        analysis_labels = ["full piece"]
        print("Falling back to the full piece.")
    else:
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
            display_max_rows=10,
        )
        if selection is None or selection.empty:
            selection = None
            analysis_sources = df_pitch
            analysis_labels = ["full piece"]
            print("Selection was empty; falling back to the full piece.")
        else:
            analysis_sources = (selection, df_pitch)
            analysis_labels = ["selection", "full piece"]
            print(f"Comparing selection ({len(selection)} notes) against full piece ({len(df_pitch)} notes).")

# %% [markdown]
# ## 3. Pitch distribution
#
# Which pitches occur most often? With `parse_enharmonic=True`, `"pitch enharmonic"` keeps written
# spellings such as F♯ and G♭ separate. Normalizing turns raw counts into shares so excerpts of
# different lengths can be compared directly.

# %%
PITCH_X_AXIS = "pitch enharmonic"  # "midi" | "pitch real" | "pitch enharmonic"
ORDER_X_AXIS_BY = "midi"           # Low to high.
PITCH_NORMALIZE = True

if analysis_sources is None:
    print("Skipped. Parse an MEI file first.")
    pitch_counts = None
else:
    pitch_counts = display_pitch_distribution(
        analysis_sources,
        source_labels=analysis_labels,
        pitch_axis=PITCH_X_AXIS,
        order_axis_by=ORDER_X_AXIS_BY,
        backend=PLOTTING_BACKEND,
        plot_width=1000,
        plot_height=350,
        show_hover=True,
        show_table=True,
        normalize=PITCH_NORMALIZE,
        float_format=".3f",
    )

# %% [markdown]
# ## 4. Duration distribution
#
# Which note lengths appear most often?
#
# - `"Duration"` measures each written note segment (a tied note's first part).
# - `"Logical Duration"` joins tied notes into their total sounding length. Try switching below!

# %%
DURATION_COLUMN = "Duration"  # "Duration" | "Logical Duration"
DURATION_NORMALIZE = True

if analysis_sources is None:
    print("Skipped. Parse an MEI file first.")
    duration_counts = None
else:
    duration_counts = display_duration_distribution(
        analysis_sources,
        source_labels=analysis_labels,
        duration_column=DURATION_COLUMN,
        drop_zero=True,
        round_decimals=4,
        backend=PLOTTING_BACKEND,
        plot_width=1000,
        plot_height=350,
        show_hover=True,
        show_table=True,
        normalize=DURATION_NORMALIZE,
        float_format=".3f",
    )

# %% [markdown]
# ## 5. Pitch-class distributions
#
# Pitch classes group notes across octaves (all Cs together, all Ds together, and so on).
# CAMAT shows both the MIDI pitch-class histogram (C♯ and D♭ combined) and the written enharmonic
# pitch-class histogram (C♯ and D♭ kept apart).

# %%
PC_NORMALIZE = True

if analysis_sources is None:
    print("Skipped. Parse an MEI file first.")
    pc_results = None
else:
    pc_results = display_pitch_class_distributions(
        analysis_sources,
        source_labels=analysis_labels,
        pitch_axis=PITCH_X_AXIS,
        order_axis_by=ORDER_X_AXIS_BY,
        backend=PLOTTING_BACKEND,
        plot_width=1000,
        plot_height=350,
        show_hover=True,
        show_table=True,
        normalize=PC_NORMALIZE,
        float_format=".3f",
    )

# %% [markdown]
# ## 6. Monophony check (before sequential statistics)
#
# Successive transitions and signed melodic intervals ask "which note comes next?" — a question that
# is well-defined only when each voice plays one note at a time. `check_monophonic_input(..., by_voice=True)`
# checks every voice separately:
#
# - Bach's 4-voice chorale passes on **both** the selection and the full piece.
# - A piano piece such as Grieg's *Vöglein* has chords on the full score, so only a monophonic selection passes.

# %%
mono_full = mono_selection = None
if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
else:
    mono_full = check_monophonic_input(df_pitch, label="full piece", by_voice=True)
    if mono_full["is_monophonic"]:
        print("Full piece: monophonic per voice (transitions and melodic intervals can run on the whole piece).")
    else:
        print(f"Full piece: polyphonic (up to {mono_full['max_polyphony']} notes at once in one voice).")

    if selection is not None and not selection.empty:
        mono_selection = check_monophonic_input(selection, label="selection", by_voice=True)
        if mono_selection["is_monophonic"]:
            print("Selection: monophonic per voice.")
        else:
            print(f"Selection: polyphonic (up to {mono_selection['max_polyphony']} notes at once).")

# %% [markdown]
# ## 7. Successive pitch transitions
#
# Rows are the previous pitch (or pitch class); columns are the next pitch. Darker squares show pairs
# that follow each other often within the same voice. The cell runs on the full piece when every voice
# is monophonic, or falls back to a monophonic selection.

# %%
TRANSITION_NORMALIZE = "count"  # "count" | "row" | "column" | "all"

transition_df = transition_label = None
if mono_full and mono_full["is_monophonic"]:
    transition_df, transition_label = df_pitch, "full piece"
elif mono_selection and mono_selection["is_monophonic"]:
    transition_df, transition_label = selection, "selection"

if transition_df is None:
    print("Skipped. Neither the full piece nor the selection is monophonic per voice.")
    print("Tip: narrow VOICE_QUERY and MEASURE_RANGE in section 2 to a single melodic line.")
    transition_result = None
else:
    print(f"Computing transitions on: {transition_label} ({len(transition_df)} notes)")
    transition_result = display_successive_pitch_transition_heatmaps(
        transition_df,
        source_labels=[transition_label],
        backend=PLOTTING_BACKEND,
        normalize=TRANSITION_NORMALIZE,
        by_voice=True,
        require_monophonic=True,
        plot_width=1000,
        plot_height_pitch=550,
        plot_height_pc=380,
        show_hover=True,
        show_table=True,
        float_format=".3f",
    )

# %% [markdown]
# ## 8. Signed melodic intervals
#
# Signed diatonic/chromatic interval labels from one note to the next in each voice: `+` moves up,
# `-` moves down (`+M2` is an ascending major second, `-m2` a descending minor second, `P1` a repeated pitch).

# %%
INTERVAL_NORMALIZE = True

interval_sources = interval_labels = None
if mono_full and mono_full["is_monophonic"] and mono_selection and mono_selection["is_monophonic"]:
    interval_sources = (selection, df_pitch)
    interval_labels = ["selection", "full piece"]
elif mono_full and mono_full["is_monophonic"]:
    interval_sources = df_pitch
    interval_labels = ["full piece"]
elif mono_selection and mono_selection["is_monophonic"]:
    interval_sources = selection
    interval_labels = ["selection"]

if interval_sources is None:
    print("Skipped. Select a monophonic voice/passage in section 2 to compute melodic intervals.")
    interval_counts = None
else:
    interval_counts = display_melodic_interval_distribution(
        interval_sources,
        source_labels=interval_labels,
        by_voice=True,
        require_monophonic=True,
        normalize=INTERVAL_NORMALIZE,
        backend=PLOTTING_BACKEND,
        plot_width=1000,
        plot_height=350,
        show_hover=True,
        show_table=True,
        float_format=".3f",
    )

# %% [markdown]
# ## 9. Metrical onset positions within the bar
#
# Where in the bar do notes start? With `use_measure_metadata=True` and `edge_measure_mode="merge_to_regular"`,
# CAMAT aligns pickup and incomplete final bars using the MEI measure metadata. Pieces that change meter
# (such as Buxtehude's sonatas) are split into separate histograms per time signature.

# %%
ONSET_BIN_SIZE = 0.25  # Quarter-note lengths (0.25 = sixteenth, 0.125 = thirty-second).
ONSET_NORMALIZE = True

if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
    onset_position_counts = None
else:
    onset_source = df_pitch if selection is None else (selection, df_pitch)
    onset_labels = ["full piece"] if selection is None else ["selection", "full piece"]
    onset_position_counts = display_onset_position_histogram(
        onset_source,
        source_labels=onset_labels,
        dfs_by_name=dfs_by_name,
        results=results,
        selection=selection,
        full_df=df_pitch,
        bin_size=ONSET_BIN_SIZE,
        normalize=ONSET_NORMALIZE,
        edge_measure_mode="merge_to_regular",
        use_measure_metadata=True,
        backend=PLOTTING_BACKEND,
        plot_width=1000,
        plot_height=350,
        show_hover=True,
        show_table=True,
        show_measure_debug=False,
        float_format=".3f",
    )

# %% [markdown]
# ## 10. Markings per bar from `df_events`
#
# Beyond pitches, `df_events` lets you count dynamics, slurs, articulations, hairpins, fermatas,
# lyrics, figured-bass harmonies and editorial `<annot>` notes per bar. Always read these numbers
# alongside what your edition actually encodes: an unencoded slur counts as zero.

# %%
if df_events is None or df_events.empty:
    print("Skipped. Parse an MEI file first.")
else:
    display(df_events["type"].value_counts().rename("count").to_frame())
    plot_event_counts_by_measure(df_events);

# %% [markdown]
# ## 11. Examples from our talks: custom questions on `df_pitch` and `df_events`
#
# Built-in plots are a starting point. Because `df_pitch` and `df_events` are ordinary pandas DataFrames,
# a few extra lines answer questions tailored to a specific piece or edition.
#
# ### 11a. Declared-tonic scale degrees (Music Theory talk)
#
# Instead of running an automatic key-finding heuristic, state the tonic of your piece explicitly and
# rotate the 12 pitch classes so degree `1` is your tonic. Change `DECLARED_TONIC` for your own MEI!

# %%
DECLARED_TONIC = "auto"  # "auto" uses the preset tonic (D for Bach & Grieg, G for Buxtehude Op. II/3, Bb for Op. I/4), or type e.g. "C", "Eb", "F#".

if df_pitch is None or df_pitch.empty:
    print("Skipped. Parse an MEI file first.")
else:
    key = _strip_outer_quotes(MEI_SOURCE).lower()
    declared = _strip_outer_quotes(DECLARED_TONIC)
    tonic = EXAMPLES[key]["default_tonic"] if declared.lower() == "auto" and key in EXAMPLES else (
        "C" if declared.lower() == "auto" else declared
    )
    plot_declared_tonic_scale_degrees(df_pitch, tonic=tonic);

# %% [markdown]
# ### 11b. Buxtehude talk: Buxtehude's 3 staves vs. DdT's keyboard realization (Op. II/3, BuxWV 261)
#
# In the *Denkmäler deutscher Tonkunst* (1903) edition of Buxtehude's trio sonatas (`egorpol/DdT_1_vol_11`),
# staves 1–3 carry Buxtehude's Violino, Viola da gamba and basso continuo, while staves 4–5 add a modern
# keyboard realization. Splitting `df_pitch` by staff name compares the two layers across all **13 written
# enharmonic pitch classes** — notice that both **C♯** and **D♭** appear in this G-minor sonata.

# %%
bux_path = load_mei_source("buxtehude_op2_03", fetch=RUN_FETCH)
if bux_path is None:
    print("Skipped Buxtehude showcase (set RUN_FETCH = True to download from GitHub once).")
else:
    bux_res, _, _ = parse_files(
        [str(bux_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    dp = bux_res[0]["df_pitch"].copy()
    dp["pc_written"] = dp["Pitch Enharmonic"].astype(str).str.replace(r"-?\d+$", "", regex=True)
    dp["pc_midi"] = dp["MIDI"].astype(int) % 12

    bux_mask = dp["Voice"].astype(str).str.startswith(("Violino.", "Viola da gamba.", "Cembalo."))
    dp_bux = dp.loc[bux_mask]
    dp_real = dp.loc[~bux_mask]

    bux_pct = dp_bux["pc_written"].value_counts(normalize=True) * 100
    real_pct = dp_real["pc_written"].value_counts(normalize=True) * 100
    pcs = sorted(
        set(bux_pct.index) | set(real_pct.index),
        key=lambda pc: (int(dp.loc[dp["pc_written"] == pc, "pc_midi"].iloc[0]), pc),
    )

    x = np.arange(len(pcs))
    w = 0.38
    fig, ax = plt.subplots(figsize=(9.5, 4.0))
    ax.bar(x - w / 2, [bux_pct.get(pc, 0.0) for pc in pcs], w, color="#1d6f72",
           label=f"Buxtehude 3 staves: Vln + Gamba + Continuo (n = {len(dp_bux):,})")
    ax.bar(x + w / 2, [real_pct.get(pc, 0.0) for pc in pcs], w, color="#b86214", alpha=0.9,
           label=f"DdT 1903 keyboard realization: staves 4-5 (n = {len(dp_real):,})")
    ax.set_xticks(x, pcs)
    ax.set_ylabel("Share of note events (%)")
    ax.set_xlabel(f"All {len(pcs)} written enharmonic pitch classes (C# and Db kept separate)")
    ax.set_title("Buxtehude Op. II/3 (BuxWV 261): Buxtehude's staves vs. DdT's realization")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False)
    plt.tight_layout()
    plt.show()
    plt.close(fig)

# %% [markdown]
# ### 11c. Music Theory talk: joining `df_pitch` and `df_events` on Webern Op. 27, Movement II
#
# Movement II of Webern's *Variations for Piano*, Op. 27 (`egorpol/webern_op27`, `v0.10.0`), is a strict
# mirror canon around **A4 (MIDI 69)**. Joining `df_pitch` with `df_events` via `xml_id` colours every note
# by its encoded articulation (`stacc`, `acc`, `ten`) and places the dynamics from `df_events` along the
# bottom rail — revealing that **every articulation group individually averages MIDI 69.0**.

# %%
web_path = load_mei_source("webern_op27_ii", fetch=RUN_FETCH)
if web_path is None:
    print("Skipped Webern showcase (set RUN_FETCH = True to download from GitHub once).")
else:
    web_res, _, _ = parse_files(
        [str(web_path)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
        use_remote_cache=True,
    )
    dfp2 = web_res[0]["df_pitch"].copy()
    dfe2 = web_res[0]["df_events"]

    # Map chord xml:ids to their member note xml:ids so chord articulations join onto every note.
    root = ET.fromstring(web_path.read_bytes())
    chord_to_notes = {
        ch.get(XML_ID): [n.get(XML_ID) for n in ch.findall(f"{{{MEI_NS}}}note") if n.get(XML_ID)]
        for ch in root.iter(f"{{{MEI_NS}}}chord")
        if ch.get(XML_ID)
    }
    note_artic = {}
    for row in dfe2.loc[dfe2["type"] == "artic"].itertuples():
        sid = getattr(row, "start_xml_id", None)
        sub = getattr(row, "subtype", None)
        if pd.notna(sid) and pd.notna(sub) and str(sid).strip() and str(sub).strip():
            for nid in chord_to_notes.get(str(sid), [str(sid)]):
                note_artic[nid] = str(sub)
    dfp2["artic"] = dfp2["xml_id"].map(note_artic).fillna("none")

    summary = dfp2.groupby("artic")["MIDI"].agg(["count", "mean"]).round(2)
    print(f"Webern Op. 27 Mvt II: {len(dfp2)} notes, overall mean MIDI = {dfp2['MIDI'].mean():.2f} (A4 = 69).")
    display(summary)

    art_colors = {"stacc": "#1d6f72", "acc": "#b32057", "ten": "#b86214", "none": "#94a3b8"}
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    ax.axhline(69.0, color="#b32057", linestyle="--", lw=1.2, alpha=0.85)
    ax.text(0.5, 70.5, "Mirror axis: A4 (MIDI 69)", color="#b32057", fontsize=8.5, fontweight="bold")
    for onset, dur, midi, a_type in zip(dfp2["Global Onset"], dfp2["Duration"], dfp2["MIDI"], dfp2["artic"]):
        ax.add_patch(
            plt.Rectangle(
                (float(onset), float(midi) - 0.6), max(0.35, float(dur)), 1.2,
                facecolor=art_colors.get(str(a_type), "#94a3b8"), edgecolor="#0f172a", lw=0.6, alpha=0.9,
            )
        )
    dyns = dfe2.loc[dfe2["type"] == "dynamic"].sort_values("Global Onset")
    last_x = -99.0
    for dx, dtxt in zip(dyns["Global Onset"], dyns["text"]):
        dx = float(dx)
        if dx - last_x >= 1.2:
            ax.text(dx, 42.5, str(dtxt), ha="center", va="center", fontsize=8, fontstyle="italic", fontweight="bold")
            last_x = dx
    ax.axhline(44.5, color="#cbd5e1", lw=0.7)
    ax.set_xlim(-2.0, float((dfp2["Global Onset"] + dfp2["Duration"]).max()) + 1.5)
    ax.set_ylim(40.5, 94.0)
    ax.set_yticks([47, 57, 69, 81, 91], ["B2 (47)", "A3 (57)", "A4 (69)", "A5 (81)", "G6 (91)"])
    ax.set_xlabel("Global Onset (quarter lengths)")
    ax.set_ylabel("MIDI pitch")
    ax.set_title("Webern Op. 27, Movement II: df_pitch joined with df_events (articulations + dynamics)")
    handles = [mpatches.Patch(facecolor=col, label=f"{k} (n={int(summary.loc[k, 'count'])})")
               for k, col in art_colors.items() if k in summary.index]
    ax.legend(handles=handles, frameon=False, ncol=4, loc="upper right")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.show()
    plt.close(fig)
