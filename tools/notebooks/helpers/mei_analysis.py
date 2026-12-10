import os
from pathlib import Path, PureWindowsPath
import re
from urllib.parse import unquote, urlparse, urlunparse
import xml.etree.ElementTree as ET

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import SVG, display

MEI_NS = "http://www.music-encoding.org/ns/mei"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

EXAMPLES = {
    "bach": {
        "title": "Bach, Ein feste Burg ist unser Gott (4-voice chorale)",
        "url": (
            "https://raw.githubusercontent.com/music-encoding/sample-encodings/"
            "main/MEI_5.0/Music/Complete_examples/Bach-JS_Ein_feste_Burg.mei"
        ),
        "origin": "CAMAT guides & Music Theory talk",
        "default_voice": "P1 - Voice 1",
        "default_tonic": "D",
        "notes": "4 monophonic voices, pickup bar; every CAMAT statistic and D-A-D search works here.",
    },
    "grieg": {
        "title": "Grieg, Vöglein (Little bird), Op. 43 No. 4",
        "url": (
            "https://raw.githubusercontent.com/music-encoding/sample-encodings/"
            "e4a3c4dece588ae0bdb13e5cf956340dcd99b447/MEI_5.1/Music/Complete_examples/"
            "Grieg_Little_bird_Op43_No4.mei"
        ),
        "origin": "Session 3 & Music Theory talk",
        "default_voice": "P1 - Voice 1",
        "default_tonic": "D",
        "notes": "Polyphonic piano score with pickup bar; bird-call pattern search in bars 1-2.",
    },
    "buxtehude_op2_03": {
        "title": "Buxtehude, Sonata in G minor, Op. II No. 3 (BuxWV 261)",
        "url": (
            "https://raw.githubusercontent.com/egorpol/DdT_1_vol_11/"
            "a4f42a128bd5f2a07a1d389c1bf215d514c263bf/"
            "11_buxtehude_sonatas_final/buxtehude_op2_03_sonata_g_minor_corr.mei"
        ),
        "origin": "Buxtehude talk (DdT I/11)",
        "default_voice": "Violino. - Voice 1",
        "default_tonic": "G",
        "notes": "5-staff edition (3 Buxtehude staves + DdT realization), editorial <annot> and 13 written pitch classes.",
    },
    "buxtehude_op1_04": {
        "title": "Buxtehude, Sonata in B-flat major, Op. I No. 4 (BuxWV 255)",
        "url": (
            "https://raw.githubusercontent.com/egorpol/DdT_1_vol_11/"
            "a4f42a128bd5f2a07a1d389c1bf215d514c263bf/"
            "11_buxtehude_sonatas_final/buxtehude_op1_04_sonata_b_flat_major_corr.mei"
        ),
        "origin": "Buxtehude talk (DdT I/11)",
        "default_voice": "Violino. - Voice 1",
        "default_tonic": "Bb",
        "notes": "Page 1 Violino 16-16-4 motif search across mm. 1-15 (+0 and -3 semitones).",
    },
    "webern_op27_ii": {
        "title": "Webern, Variations for Piano, Op. 27, Movement II",
        "url": (
            "https://raw.githubusercontent.com/egorpol/webern_op27/"
            "v0.10.0/mei/webern-op27-II.mei"
        ),
        "origin": "Music Theory talk (webern_op27)",
        "default_voice": "ue1937-II-staffdef-L11F1 - Voice 1",
        "default_tonic": "A",
        "notes": "Exact A4 (MIDI 69) mirror symmetry and rich df_events articulations and dynamics.",
    },
}

_NOTE_SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_NOTE_FLATS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
_TONIC_TO_PC = {
    "C": 0, "B#": 0,
    "C#": 1, "DB": 1, "C♯": 1, "D♭": 1,
    "D": 2,
    "D#": 3, "EB": 3, "D♯": 3, "E♭": 3,
    "E": 4, "FB": 4,
    "F": 5, "E#": 5,
    "F#": 6, "GB": 6, "F♯": 6, "G♭": 6,
    "G": 7,
    "G#": 8, "AB": 8, "G♯": 8, "A♭": 8,
    "A": 9,
    "A#": 10, "BB": 10, "A♯": 10, "B♭": 10,
    "B": 11, "CB": 11,
}
_STRUCTURAL_EVENTS = (
    "measure", "rest", "mrest", "space", "clef", "key_sig", "meter_sig", "barline", "beam_span",
)


def list_examples():
    """Display the built-in MEI examples from the CAMAT guides and talks."""
    rows = [
        {
            "key": key,
            "piece": info["title"],
            "from": info["origin"],
            "what to look for": info["notes"],
        }
        for key, info in EXAMPLES.items()
    ]
    df = pd.DataFrame(rows)
    display(df)
    return df


def find_local_editions(start=None):
    """List local .mei files next to the notebook or in a sibling Session 3 folder."""
    base = Path(start or Path.cwd()).resolve()
    skip_dirs = {".git", ".venv", "venv", "__pycache__", ".ipynb_checkpoints", "site", "node_modules"}
    s3_skip_dirs = skip_dirs | {"inputs", "examples", "checkpoints"}
    found = []
    seen = set()

    def _walk(root, max_depth, excluded):
        if not root.is_dir():
            return

        def _visit(directory, depth):
            try:
                entries = sorted(directory.iterdir(), key=lambda p: p.name)
            except OSError:
                return
            for entry in entries:
                if entry.name.startswith("."):
                    continue
                if entry.is_dir():
                    if (
                        depth < max_depth
                        and not entry.is_symlink()
                        and entry.name not in excluded
                    ):
                        _visit(entry, depth + 1)
                elif entry.is_file() and entry.suffix.lower() == ".mei":
                    resolved = entry.resolve()
                    if resolved not in seen:
                        seen.add(resolved)
                        found.append(entry)

        _visit(root, 0)

    _walk(base, max_depth=3, excluded=skip_dirs)
    s3_candidates = [base.parent / "03-linking-and-editing"]
    if base.name == "notebooks":
        s3_candidates.append(base.parent.parent / "03-linking-and-editing" / "notebooks")
    for s3_root in s3_candidates:
        if s3_root.is_dir() and s3_root.resolve() != base:
            _walk(s3_root.resolve(), max_depth=4, excluded=s3_skip_dirs)

    if found:
        print("Local .mei files found (paste any path below into MEI_SOURCE):")
        for path in found:
            try:
                shown = Path(os.path.relpath(path, base)).as_posix()
            except ValueError:
                shown = str(path)
            print(f"  {shown}")
    else:
        print("No local .mei files found here yet.")
        print("Put your .mei file in this folder, or paste a local path or GitHub link into MEI_SOURCE.")
    return found


def _strip_outer_quotes(text):
    """Strip surrounding whitespace and accidental matching outer quotes (e.g. Windows Copy as path)."""
    cleaned = str(text or "").strip()
    while len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {'"', "'"}:
        cleaned = cleaned[1:-1].strip()
    return cleaned


def _local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _github_non_file_hint(text, base_dir=None):
    """Return a helpful error message if text is a GitHub repo/folder/Pages URL, not a single MEI file."""
    parsed = urlparse(text)
    if parsed.scheme.lower() in {"http", "https"}:
        host = parsed.netloc.lower()
        parts = [p for p in parsed.path.split("/") if p]
        if host in {"github.com", "www.github.com"}:
            if len(parts) == 2:
                slug = f"{parts[0]}/{parts[1].removesuffix('.git')}"
                return (
                    f"! '{text}' looks like a GitHub repository page, not a single MEI file.\n"
                    f"  Open your .mei file on GitHub and copy its link, for example:\n"
                    f"  https://github.com/{slug}/blob/main/mei/work.mei"
                )
            if len(parts) >= 3 and parts[2] == "tree":
                slug = f"{parts[0]}/{parts[1].removesuffix('.git')}"
                branch = parts[3] if len(parts) >= 4 else "main"
                folder = "/".join(parts[4:]) if len(parts) > 4 else "mei"
                return (
                    f"! '{text}' looks like a GitHub folder page (/tree/), not a single MEI file.\n"
                    f"  Click your .mei file inside that folder on GitHub and copy its link, for example:\n"
                    f"  https://github.com/{slug}/blob/{branch}/{folder}/work.mei"
                )
        if host.endswith(".github.io") and not parsed.path.lower().endswith((".mei", ".xml")):
            base_url = text.rstrip("/")
            return (
                f"! '{text}' looks like a GitHub Pages website, not a single MEI file.\n"
                f"  Point directly at the .mei file, for example:\n"
                f"  {base_url}/mei/work.mei"
            )
        return None
    if (
        "/" in text
        and not text.startswith((".", "/", "~"))
        and not text.lower().endswith((".mei", ".xml"))
        and len([p for p in text.split("/") if p]) == 2
        and "\\" not in text
        and ":" not in text
    ):
        base = Path(base_dir or Path.cwd()).resolve()
        if not (base / text).exists():
            parts = [p for p in text.split("/") if p]
            slug = f"{parts[0]}/{parts[1].removesuffix('.git')}"
            return (
                f"! '{text}' looks like a GitHub repository page, not a single MEI file.\n"
                f"  Open your .mei file on GitHub and copy its link, for example:\n"
                f"  https://github.com/{slug}/blob/main/mei/work.mei"
            )
    return None


def _normalize_remote_url(url):
    """Strip viewer fragments (#L10) and GitHub ?plain=1 from HTTP(S) MEI URLs."""
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        return url
    query = parsed.query
    if parsed.netloc.lower() in {"github.com", "www.github.com"} and "/blob/" in parsed.path:
        if query in {"plain=1", "raw=1", "raw=true"}:
            query = ""
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, query, ""))


def source_stem(source, mei_path=None):
    """Return a clean, readable filename stem for exports (avoiding opaque cache hashes)."""
    text = _strip_outer_quotes(source)
    key = text.lower()
    if key in EXAMPLES:
        return key
    parsed = urlparse(text)
    if parsed.scheme.lower() in {"http", "https", "file"}:
        name = Path(unquote(parsed.path)).stem
        cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
        if cleaned:
            return cleaned
    if mei_path is not None:
        return Path(mei_path).stem
    if text:
        raw_stem = PureWindowsPath(text).stem if "\\" in text else Path(text).stem
        cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", raw_stem).strip("._-")
        if cleaned:
            return cleaned
    return "score"


def is_restricted_score_svg(source, mei_path=None):
    """True for presets/editions whose score notation must stay out of rendered SVG previews."""
    haystack = " ".join(
        str(x or "").lower() for x in (source, Path(mei_path).name if mei_path is not None else "")
    )
    return "webern_op27" in haystack or "webern-op27" in haystack


def _validate_mei_xml(path):
    """Return (ok, message) after checking that path parses as an MEI XML document."""
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return False, "the file is empty."
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return False, f"it is not valid XML ({exc})."
    tag = _local_tag(root.tag)
    if tag not in {"mei", "meiCorpus"}:
        return False, f"its XML root is <{tag}>, not <mei>."
    return True, ""


def _unlink_if_cached(path):
    """Remove a bad downloaded file only if it sits inside CAMAT's download cache."""
    try:
        from camat.music_utils import get_download_cache_dir

        cache_dir = Path(get_download_cache_dir()).resolve()
        resolved = path.resolve()
        if resolved.is_relative_to(cache_dir) and resolved.is_file():
            resolved.unlink()
    except Exception:
        pass


def load_mei_source(source, *, fetch=True, refresh=False, base_dir=None):
    """Resolve a built-in example key, local .mei path, or GitHub/HTTP MEI URL.

    Returns a Path to a validated local MEI file, or None after printing a plain message.
    """
    from camat import resolve_mei_source

    if source is None:
        print("! MEI_SOURCE is empty. Set it to an example key (e.g. 'bach'), a local .mei path, or a GitHub URL.")
        return None

    text = _strip_outer_quotes(source)
    if not text:
        print("! MEI_SOURCE is empty. Set it to an example key (e.g. 'bach'), a local .mei path, or a GitHub URL.")
        return None
    key = text.lower()
    preset = EXAMPLES.get(key)
    label = preset["title"] if preset else text
    target = preset["url"] if preset else text

    base = Path(base_dir or Path.cwd()).resolve()
    hint = None if preset else _github_non_file_hint(target, base_dir=base)
    if hint:
        print(hint)
        return None

    target = _normalize_remote_url(target)
    parsed = urlparse(target)
    is_remote = parsed.scheme.lower() in {"http", "https"}

    if not is_remote and parsed.scheme.lower() != "file":
        candidate = Path(target).expanduser()
        if not candidate.is_absolute():
            candidate = (base / candidate).resolve()
        if candidate.is_dir():
            meis = sorted(candidate.glob("*.mei"))
            print(f"! '{text}' is a folder, not a file.")
            if meis:
                print("  Pick one of its .mei files:")
                for m in meis[:10]:
                    print(f"    {m}")
            return None
        if not candidate.is_file():
            print(f"! No MEI file found at {candidate}.")
            print("  Check the path, or choose one of the built-in examples:", ", ".join(EXAMPLES))
            return None
        ok, err = _validate_mei_xml(candidate)
        if not ok:
            print(f"! Could not read {candidate} as MEI: {err}")
            return None
        print(f"Loaded local MEI: {candidate}")
        return candidate

    try:
        resolved = resolve_mei_source(
            target,
            fetch=fetch,
            refresh_remote=refresh,
            shared_cache=True,
            repo_root=base,
        )
    except Exception as exc:
        print(f"! Could not load {label}: {exc}")
        if is_remote:
            print("  Check your connection, and if the file is on GitHub make sure the repository is public.")
        return None

    if resolved is None:
        print(f"! Remote MEI '{label}' is not in the local cache yet.")
        print("  Set RUN_FETCH = True once to download it, or point MEI_SOURCE at a local .mei file.")
        return None

    ok, err = _validate_mei_xml(resolved)
    if not ok:
        if is_remote:
            _unlink_if_cached(resolved)
        print(f"! Downloaded file for '{label}' is not valid MEI XML: {err}")
        if is_remote:
            print("  If this is a GitHub link, check that the repository is public and the URL points to the .mei file.")
        return None

    if preset:
        print(f"Loaded example '{key}': {preset['title']}")
        print(f"  Cached at: {resolved}")
    else:
        print(f"Loaded MEI: {target}")
        print(f"  Local path: {resolved}")
    return resolved


def resolve_voice_query(voice_query, df_pitch, *, measure_range=None, source_key=None):
    """Resolve 'auto', None, a string, or a list of exact voice names against df_pitch."""
    if df_pitch is None or df_pitch.empty or "Voice" not in df_pitch.columns:
        return []
    available = sorted(df_pitch["Voice"].dropna().astype(str).unique().tolist())
    if not available:
        return []
    if voice_query is None:
        return None

    if isinstance(voice_query, str) and voice_query.strip().lower() == "auto":
        key = _strip_outer_quotes(source_key).lower()
        if key in EXAMPLES and EXAMPLES[key]["default_voice"] in available:
            chosen = [EXAMPLES[key]["default_voice"]]
            print(f"Auto-selected voice: {chosen} (all voices: {available})")
            return chosen
        subset = df_pitch
        if measure_range is not None:
            lo, hi = _normalize_measure_range(measure_range)
            in_bars = df_pitch.loc[df_pitch["Measure"].between(lo, hi)]
            if not in_bars.empty:
                subset = in_bars
        cand = sorted(subset["Voice"].dropna().astype(str).unique().tolist())
        v1 = [v for v in cand if v.endswith("Voice 1")]
        pool = v1 or cand
        means = subset.groupby("Voice")["MIDI"].mean().to_dict()
        best = max(pool, key=lambda v: (float(means.get(v, -1.0)), -available.index(v)))
        print(f"Auto-selected voice: {[best]} (all voices: {available})")
        return [best]

    requested = [voice_query] if isinstance(voice_query, str) else list(voice_query)
    matched = [v for v in requested if v in available]
    missing = [v for v in requested if v not in available]
    if missing:
        print(f"! Voice(s) not found in this score: {missing}")
        print(f"  Available voices: {available}")
    return matched


def normalize_measure_range(measure_range):
    """Return None or an ordered (lo, hi) int tuple for MEI measure filtering."""
    if measure_range is None:
        return None
    if isinstance(measure_range, bool):
        raise ValueError("measure_range must be None, an int, or a (start, end) pair of ints.")
    if isinstance(measure_range, (int, np.integer)):
        m = int(measure_range)
        return (m, m)
    if isinstance(measure_range, (tuple, list)) and len(measure_range) == 2:
        lo, hi = int(measure_range[0]), int(measure_range[1])
        return (lo, hi) if lo <= hi else (hi, lo)
    raise ValueError(f"measure_range must be None, an int, or a (start, end) pair; got {measure_range!r}.")


_normalize_measure_range = normalize_measure_range


def filter_notes(df_pitch, *, measure_range=None, voice_query=None, source_key=None):
    """Filter df_pitch safely by measure range and voice query, returning (filtered_df, voices)."""
    if df_pitch is None or df_pitch.empty:
        print("! No notes to filter. Parse an MEI file first.")
        return pd.DataFrame(), []

    try:
        norm_range = normalize_measure_range(measure_range)
    except (TypeError, ValueError) as exc:
        print(f"! Invalid measure_range: {exc}")
        return pd.DataFrame(), []

    resolved_voices = resolve_voice_query(
        voice_query, df_pitch, measure_range=norm_range, source_key=source_key,
    )
    if voice_query is not None and not resolved_voices:
        return pd.DataFrame(), []

    subset = df_pitch
    if norm_range is not None:
        lo, hi = norm_range
        subset = subset.loc[subset["Measure"].between(lo, hi)]
    if resolved_voices is not None:
        subset = subset.loc[subset["Voice"].isin(resolved_voices)]

    if subset.empty:
        valid_bars = df_pitch["Measure"].dropna()
        bar_span = f"{int(valid_bars.min())}..{int(valid_bars.max())}" if not valid_bars.empty else "none"
        print(f"! No notes match measure_range={measure_range} and voice_query={resolved_voices}.")
        print(f"  This score has MEI bars {bar_span} and voices {sorted(df_pitch['Voice'].dropna().unique().tolist())}.")
    return subset.copy(), resolved_voices


def extract_query_notes(notes, *, measure_range=None, voice_query=None, max_duration_ql=None, source_key=None):
    """Extract a query DataFrame from timeline notes and shift its Global Onset to 0."""
    subset, resolved_voices = filter_notes(
        notes, measure_range=measure_range, voice_query=voice_query, source_key=source_key,
    )
    if subset.empty:
        return pd.DataFrame(), resolved_voices

    start_onset = float(subset["Global Onset"].min())
    if max_duration_ql is not None:
        if max_duration_ql <= 0:
            print("! QUERY_MAX_DURATION_QL must be positive or None.")
            return pd.DataFrame(), resolved_voices
        subset = subset.loc[subset["Global Onset"] < start_onset + float(max_duration_ql) - 1e-9].copy()
        if subset.empty:
            print("! No notes remain after applying QUERY_MAX_DURATION_QL.")
            return pd.DataFrame(), resolved_voices

    subset = subset.copy()
    subset["Global Onset"] = subset["Global Onset"] - start_onset
    return subset, resolved_voices


def build_designed_query_bundle(data, meta, host_midi):
    """Convert exported binary_matrix_designer data/meta into a MIDI query bundle for host_midi."""
    from camat.music_utils import BinaryMatrixBundle

    if host_midi is None or getattr(host_midi, "matrix", None) is None:
        print("! Build host_midi in section 2 before searching with a designed grid.")
        return None
    if host_midi.meta.get("y_mode") == "chroma":
        print("! Designed-query search expects a MIDI host grid (host_midi), not chroma.")
        return None
    host_order = host_midi.meta.get("row_order")
    if host_order not in {"high_to_low", "low_to_high"}:
        print("! host_midi is missing valid row_order metadata.")
        return None

    try:
        raw = np.asarray(data)
    except Exception as exc:
        print(f"! Could not read the exported matrix: {exc}")
        return None
    if raw.ndim != 2 or raw.size == 0:
        print("! Exported grid must be a non-empty 2D matrix.")
        return None
    if (
        raw.dtype == object
        or np.iscomplexobj(raw)
        or (not np.issubdtype(raw.dtype, np.number) and raw.dtype != np.bool_)
    ):
        print("! Exported grid must contain only 0 and 1 values.")
        return None
    if not np.isin(raw, [0, 1]).all():
        print("! Exported grid must contain only 0 and 1 values.")
        return None
    candidate = raw.astype(int).copy()
    if not candidate.any():
        print("! Draw at least one dark cell in the designer before exporting.")
        return None

    meta_dict = meta if isinstance(meta, dict) else {}
    exported_order = meta_dict.get("row_order", host_order)
    if exported_order not in {"high_to_low", "low_to_high"}:
        print(f"! Unsupported row_order {exported_order!r} in binary_matrix_ui_meta.")
        return None
    if exported_order != host_order:
        candidate = candidate[::-1].copy()

    active_rows = np.flatnonzero(candidate.any(axis=1))
    active_span = int(active_rows[-1] - active_rows[0] + 1)
    if active_span > host_midi.matrix.shape[0]:
        print(
            f"! Designed pattern spans {active_span} semitones, which is taller than "
            f"host_midi ({host_midi.matrix.shape[0]} rows)."
        )
        return None
    if candidate.shape[1] > host_midi.matrix.shape[1]:
        print(
            f"! Designed pattern has {candidate.shape[1]} time columns, which is longer than "
            f"host_midi ({host_midi.matrix.shape[1]} columns)."
        )
        return None

    def _as_int(val):
        if val is None or isinstance(val, bool):
            return None
        try:
            return int(val)
        except (TypeError, ValueError):
            return None

    n_rows = candidate.shape[0]
    meta_ymin = _as_int(meta_dict.get("y_min"))
    meta_ymax = _as_int(meta_dict.get("y_max"))
    # binary_matrix_designer preserves row index 0 across resizes: y_max for high_to_low, y_min for low_to_high.
    if exported_order == "high_to_low" and meta_ymax is not None:
        y_high = meta_ymax
        y_low = y_high - n_rows + 1
    elif meta_ymin is not None:
        y_low = meta_ymin
        y_high = y_low + n_rows - 1
    elif meta_ymax is not None:
        y_high = meta_ymax
        y_low = y_high - n_rows + 1
    else:
        y_low = int(host_midi.meta.get("y_min", 60))
        y_high = y_low + n_rows - 1
    row_axis = (
        list(range(y_high, y_low - 1, -1))
        if host_order == "high_to_low"
        else list(range(y_low, y_high + 1))
    )
    return BinaryMatrixBundle(
        source_name="designed_query",
        source_df=pd.DataFrame(),
        matrix=candidate,
        meta={
            "resolution": float(host_midi.meta["resolution"]),
            "y_mode": "minmax",
            "y_min": y_low,
            "y_max": y_high,
            "row_order": host_order,
            "origin": host_midi.meta.get("origin", "upper" if host_order == "high_to_low" else "lower"),
            "row_axis_values": row_axis,
        },
    )


def format_bar_label(value):
    """Format a single MEI bar value cleanly (whole floats as ints, NaN/None as '?')."""
    if pd.isna(value):
        return "?"
    num = pd.to_numeric(value, errors="coerce")
    if pd.notna(num) and float(num).is_integer():
        return str(int(num))
    return str(value)


def format_bars(measures):
    """Format a sequence of MEI measure numbers into compact ranges such as '1-2' or '6-7'."""
    vals = sorted({int(m) for m in measures if pd.notna(m)})
    if not vals:
        return ""
    runs = []
    start = end = vals[0]
    for m in vals[1:]:
        if m == end + 1:
            end = m
        else:
            runs.append(f"{start}" if start == end else f"{start}-{end}")
            start = end = m
    runs.append(f"{start}" if start == end else f"{start}-{end}")
    return ", ".join(runs)


def summarize_hits(host, result, df_pitch=None):
    """Sort search_binary_query hits consistently and add MEI bar numbers and note counts.

    Updates ``result['matches']`` in place so hit numbers 1..N agree across this table,
    ``plot_query_heatmaps``, and ``plot_binary_query_match``.
    """
    from camat.binary_roundtrip import binary_match_sources

    cols = [
        "score", "shift_st", "bars", "matched_notes",
        "shared_cells", "required_cells", "source_onset_QL", "grid_onset_QL",
    ]
    matches = result.get("matches")
    if matches is None or matches.empty:
        return pd.DataFrame(columns=cols)

    sort_cols = [c for c in ("score", "source_onset_QL", "grid_onset_QL", "transpose_semitones") if c in matches.columns]
    asc = [False if c == "score" else True for c in sort_cols]
    ordered = matches.sort_values(sort_cols, ascending=asc, kind="stable").reset_index(drop=True)
    result["matches"] = ordered

    rows = []
    for hit in ordered.itertuples():
        variant = result["variants"][(hit.time_scale, hit.transpose_semitones)]
        kernel = variant["kernel"]
        provenance = binary_match_sources(host, kernel, int(hit.row), int(hit.col))
        matched = provenance["matched_notes"]
        bars = format_bars(matched["Measure"].tolist()) if not matched.empty and "Measure" in matched.columns else ""
        rows.append({
            "score": round(float(hit.score), 3),
            "shift_st": int(hit.transpose_semitones),
            "bars": bars,
            "matched_notes": int(len(matched)),
            "shared_cells": int(hit.shared_cells),
            "required_cells": int(hit.required_cells),
            "source_onset_QL": round(float(hit.source_onset_QL), 3),
            "grid_onset_QL": round(float(hit.grid_onset_QL), 3),
        })
    summary = pd.DataFrame(rows)
    summary.index = pd.RangeIndex(1, len(summary) + 1, name="hit")
    return summary


def plot_query_grid(query_bundle, *, title=None):
    """Draw a binary query grid with pitch labels on the y-axis and time steps on x."""
    matrix = query_bundle.matrix
    h, w = matrix.shape
    pitches = list(query_bundle.meta.get("row_axis_values", range(h)))
    res = float(query_bundle.meta.get("resolution", 0.25))

    def _pitch_label(val):
        if isinstance(val, (int, np.integer)):
            v = int(val)
            if 0 <= v < 12 and query_bundle.meta.get("y_mode") == "chroma":
                return _NOTE_SHARPS[v]
            return f"{_NOTE_FLATS[v % 12]}{v // 12 - 1}"
        return str(val)

    fig, ax = plt.subplots(figsize=(max(4.2, min(9.0, w * 0.45 + 1.6)), max(2.2, min(5.5, h * 0.35 + 1.2))))
    ax.imshow(matrix, cmap="Greys", vmin=0, vmax=1.2, interpolation="nearest", aspect="auto")
    for r in range(h):
        for c in range(w):
            if matrix[r, c] > 0:
                ax.add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor="#cf268c", edgecolor="white", lw=0.8))
    step_y = 2 if h > 14 else 1
    yt = list(range(0, h, step_y))
    ax.set_yticks(yt, [_pitch_label(pitches[i]) for i in yt])
    ax.set_xticks(range(w), [str(i + 1) for i in range(w)])
    ax.set_xticks([i - 0.5 for i in range(w + 1)], minor=True)
    ax.set_yticks([i - 0.5 for i in range(h + 1)], minor=True)
    ax.grid(which="minor", color="#cbd5e1", lw=0.5)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel(f"Time column ({res:g} quarter-note length per cell)")
    ax.set_ylabel("Pitch")
    ax.set_title(title or f"Query grid: {h} rows x {w} columns, {int(matrix.sum())} dark cells")
    plt.tight_layout()
    plt.show()
    plt.close(fig)


def plot_event_counts_by_measure(df_events, *, exclude_types=_STRUCTURAL_EVENTS):
    """Plot musical markings per MEI bar from df_events (excluding structural events)."""
    if df_events is None or df_events.empty:
        print("No events in df_events to plot.")
        return None
    marks = df_events.loc[~df_events["type"].isin(exclude_types)].copy()
    if marks.empty:
        print("No musical markings found outside structural events:", ", ".join(exclude_types))
        return None
    marks["Measure"] = pd.to_numeric(marks["Measure"], errors="coerce")
    marks = marks.dropna(subset=["Measure"])
    if marks.empty:
        print("None of the musical markings carry a numeric MEI bar number.")
        return None
    marks["Measure"] = marks["Measure"].astype(int)
    pivot = marks.groupby(["Measure", "type"]).size().unstack(fill_value=0).sort_index()
    fig, ax = plt.subplots(figsize=(max(8.5, min(14.0, len(pivot) * 0.25 + 3.0)), 3.8))
    pivot.plot.bar(stacked=True, ax=ax, width=0.8)
    ax.set_xlabel("MEI bar")
    ax.set_ylabel("Markings in df_events")
    ax.set_title("Musical markings per bar (from df_events)")
    if len(pivot) > 40:
        step = max(1, len(pivot) // 20)
        for i, label in enumerate(ax.get_xticklabels()):
            if i % step != 0:
                label.set_visible(False)
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.show()
    plt.close(fig)
    return pivot


def plot_declared_tonic_scale_degrees(df_pitch, tonic="D", *, title=None):
    """Plot chromatic scale-degree shares rotated relative to a declared tonic (no key-finder)."""
    if df_pitch is None or df_pitch.empty:
        print("Skipped. Parse an MEI file first.")
        return None
    key = str(tonic).strip().upper()
    if key not in _TONIC_TO_PC:
        print(f"! Unknown tonic '{tonic}'. Use a pitch name such as C, D, Eb, F#, G, A, Bb.")
        return None
    tonic_pc = _TONIC_TO_PC[key]
    deg_labels = ["1", "b2", "2", "b3", "3", "4", "b5", "5", "b6", "6", "b7", "7"]
    pcs = df_pitch["MIDI"].dropna().astype(int) % 12
    counts = np.bincount(pcs.to_numpy(), minlength=12).astype(float)
    shares = np.roll(counts / counts.sum() * 100.0, -tonic_pc) if counts.sum() else np.zeros(12)

    fig, ax = plt.subplots(figsize=(8.0, 3.3))
    bars = ax.bar(np.arange(12), shares, color="#1d6f72", width=0.68)
    for bar, val in zip(bars, shares):
        if val >= 2.0:
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.4, f"{val:.1f}%", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(np.arange(12), deg_labels)
    ax.set_ylim(0, max(shares.max() * 1.18, 5.0))
    ax.set_xlabel(f"Chromatic scale degree relative to declared tonic {tonic}")
    ax.set_ylabel("Share of notes (%)")
    ax.set_title(title or f"Scale-degree profile (declared tonic: {tonic}, n = {int(counts.sum())})")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.show()
    plt.close(fig)
    return pd.Series(shares, index=deg_labels, name="share_pct")


def render_highlighted_score(mei_path, notes_df, *, color="#cf268c", max_pages=2):
    """Highlight notes_df on the rendered Verovio score pages containing those notes."""
    from camat.verovio_render import (
        vrv_load_from_file,
        vrv_quiet,
        vrv_render_source_context,
        vrv_set_options,
    )

    if mei_path is None or not Path(mei_path).is_file():
        print("! No MEI file loaded.")
        return []
    if notes_df is None or notes_df.empty or "xml_id" not in notes_df.columns:
        print("Skipped. No notes with xml_id values to highlight.")
        return []
    ids = notes_df["xml_id"].dropna().astype(str).unique().tolist()
    if not ids:
        print("Skipped. Selected rows do not carry xml_id values.")
        return []

    mei_xml = Path(mei_path).read_text(encoding="utf-8-sig")
    try:
        with vrv_quiet():
            # CAMAT 0.2.8 vrv_render_source_context reads the current toolkit state first.
            vrv_load_from_file(str(mei_path))
            vrv_set_options(scale=40, adjustPageHeight=True)
            svgs = vrv_render_source_context(
                notes_df,
                mei_xml=mei_xml,
                highlight_color=color,
                selected_pages_only=True,
                display=False,
            )
    except Exception as exc:
        print(f"! Could not render highlighted score: {exc}")
        return []

    bars = format_bars(notes_df["Measure"].tolist()) if "Measure" in notes_df.columns else ""
    if bars:
        print(f"Highlighting {len(ids)} note(s) in MEI bar(s) {bars}.")
    shown = svgs[:max_pages]
    for svg in shown:
        display(SVG(svg))
    if len(svgs) > max_pages:
        print(f"Showing first {max_pages} of {len(svgs)} pages with highlighted notes (raise max_pages to see all).")
    return svgs


def save_finding_annot(
    mei_path,
    notes_df,
    *,
    text,
    label="finding",
    annot_id="seminar-finding",
    out_path=None,
    source=None,
):
    """Write or replace an MEI <annot> pointing to matched notes' xml:id values in a copy.

    Never modifies the original cached or source MEI unless ``out_path`` points to it.
    """
    if mei_path is None or not Path(mei_path).is_file():
        print("! No MEI file loaded.")
        return None
    if notes_df is None or notes_df.empty or "xml_id" not in notes_df.columns:
        print("! No matched notes with xml_id values to annotate.")
        return None
    clean_text = str(text or "").strip()
    if not clean_text:
        print("! Write a short finding sentence in FINDING_TEXT before saving.")
        return None
    ids = list(dict.fromkeys(notes_df["xml_id"].dropna().astype(str).tolist()))
    if not ids:
        print("! No valid xml_id values in the matched notes.")
        return None

    ET.register_namespace("", MEI_NS)
    tree = ET.parse(mei_path)
    root = tree.getroot()

    # Remove any previous copy of this finding id so reruns replace instead of duplicating.
    for parent in root.iter():
        for child in list(parent):
            if _local_tag(child.tag) == "annot" and child.get(XML_ID) == annot_id:
                parent.remove(child)

    id_set = set(ids)
    music = root.find(f"{{{MEI_NS}}}music")
    search_root = music if music is not None else root
    target_measure = None
    for measure in search_root.iter(f"{{{MEI_NS}}}measure"):
        if any(el.get(XML_ID) in id_set for el in measure.iter()):
            target_measure = measure
            break
    if target_measure is None:
        print("! Could not locate any of the matched note xml_id values inside a <measure>.")
        return None

    annot = ET.SubElement(
        target_measure,
        f"{{{MEI_NS}}}annot",
        {
            XML_ID: annot_id,
            "type": "finding",
            "label": str(label or "finding").strip() or "finding",
            "plist": " ".join(f"#{nid}" for nid in ids),
        },
    )
    para = ET.SubElement(annot, f"{{{MEI_NS}}}p")
    para.text = clean_text
    annot.tail = "\n"

    src = Path(mei_path)
    dest = Path(out_path) if out_path is not None else (Path.cwd() / f"{source_stem(source, src)}_annotated.mei")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tree.write(dest, encoding="utf-8", xml_declaration=True)
    bars = format_bars(notes_df["Measure"].tolist()) if "Measure" in notes_df.columns else target_measure.get("n", "?")
    print(f"Saved <annot xml:id='{annot_id}' label='{annot.get('label')}'> linking {len(ids)} note(s) in bar(s) {bars}.")
    print(f"Wrote: {dest}")
    return dest
