"""Unit and end-to-end tests for Session 4's mei_analysis helper and notebooks."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import sys
import threading
import xml.etree.ElementTree as ET

import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "tools" / "notebooks" / "helpers" / "mei_analysis.py"
S4_NOTEBOOKS = ROOT / "sessions" / "04-publishing-and-analysis" / "notebooks"
GRIEG_MEI = ROOT / "sessions" / "03-linking-and-editing" / "examples" / "grieg" / "Grieg_Little_bird_Op43_No4.mei"
ENTCHEN_MEI = ROOT / "sessions" / "01-why-encode-music" / "examples" / "alle_meine_entchen.mei"
BUX_EXCERPT_MEI = ROOT / "sessions" / "01-why-encode-music" / "examples" / "facsimile" / "buxtehude_op1_01_page1.mei"

SIBLING_TALK_FILES = {
    "bach": ROOT.parent / "camat_v2/test_corpus/parser_robustness/Bach-JS_Ein_feste_Burg.mei",
    "grieg": GRIEG_MEI,
    "buxtehude_op2_03": ROOT.parent / "camat_corpus_editions/DdT_1_vol_11/11_buxtehude_sonatas_final/buxtehude_op2_03_sonata_g_minor_corr.mei",
    "buxtehude_op1_04": ROOT.parent / "camat_corpus_editions/DdT_1_vol_11/11_buxtehude_sonatas_final/buxtehude_op1_04_sonata_b_flat_major_corr.mei",
    "webern_op27_ii": ROOT.parent / "camat_corpus_editions/webern_op27/mei/webern-op27-II.mei",
}


@pytest.fixture(scope="module")
def H():
    """Load helpers/mei_analysis.py standalone, just as build_notebooks pastes it."""
    namespace = {"__name__": "mei_analysis_test"}
    exec(compile(HELPER.read_text(encoding="utf-8"), str(HELPER), "exec"), namespace)
    return namespace


@pytest.fixture(scope="module")
def grieg_parsed():
    from camat import parse_files

    res, dfs, _ = parse_files(
        [str(GRIEG_MEI)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        parse_enharmonic=True,
        quiet_native_warnings=True,
    )
    return res, dfs


def _serve_directory(directory):
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

    handler = partial(QuietHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def _run_notebook(nb, workdir, *, env_overrides=None):
    prev = {}
    if env_overrides:
        for k, v in env_overrides.items():
            prev[k] = os.environ.get(k)
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = str(v)
    try:
        client = NotebookClient(
            nb,
            timeout=300,
            kernel_name="python3",
            skip_cells_with_tag="install",
            resources={"metadata": {"path": str(workdir)}},
        )
        client.execute()
    finally:
        for k, old in prev.items():
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old
    return nb


def _nb_summary(nb):
    outputs = [o for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", [])]
    errors = [o for o in outputs if o.get("output_type") == "error"]
    images = sum("image/png" in o.get("data", {}) for o in outputs)
    svgs = sum(
        ("image/svg+xml" in o.get("data", {}))
        or ("<svg" in str(o.get("data", {}).get("text/html", "")))
        for o in outputs
    )
    stderr = [o.get("text", "") for o in outputs if o.get("name") == "stderr"]
    stdout = "".join(o.get("text", "") for o in outputs if o.get("name") == "stdout")
    return {"errors": errors, "images": images, "svgs": svgs, "stderr": stderr, "stdout": stdout}


# ---------------------------------------------------------------------------
# Unit tests: examples catalog & local discovery
# ---------------------------------------------------------------------------


def test_examples_catalog_and_no_forbidden_domains(H):
    df = H["list_examples"]()
    expected = {"bach", "grieg", "buxtehude_op2_03", "buxtehude_op1_04", "webern_op27_ii"}
    assert set(df["key"]) == expected
    assert H["EXAMPLES"]["bach"]["default_tonic"] == "D"
    assert H["EXAMPLES"]["grieg"]["default_tonic"] == "D"
    assert H["EXAMPLES"]["buxtehude_op2_03"]["default_tonic"] == "G"
    assert H["EXAMPLES"]["buxtehude_op1_04"]["default_tonic"] == "Bb"
    forbidden = ("wiki.ccarh.org", "kern.humdrum.org", "esac-data.org", "loc.gov/item/")
    for key, info in H["EXAMPLES"].items():
        assert info["url"].startswith("https://")
        assert info["url"].endswith(".mei")
        for bad in forbidden:
            assert bad not in info["url"], f"{key} links forbidden domain {bad}"


def test_find_local_editions(tmp_path, H, capsys):
    # Empty directory
    assert H["find_local_editions"](tmp_path) == []
    assert "No local .mei files found" in capsys.readouterr().out

    # Working folder + sibling session-3 editions + ignored dirs
    s4 = tmp_path / "04-publishing-and-analysis"
    s4.mkdir()
    (s4 / "own.mei").write_text("<mei xmlns='http://www.music-encoding.org/ns/mei'/>", encoding="utf-8")
    (s4 / "._own.mei").write_text("appledouble", encoding="utf-8")
    (s4 / ".backup.mei").write_text("<mei/>", encoding="utf-8")
    hidden = s4 / ".hidden"
    hidden.mkdir()
    (hidden / "skip.mei").write_text("<mei/>", encoding="utf-8")
    s3 = tmp_path / "03-linking-and-editing"
    s3_mei = s3 / "grieg_edition_work" / "edition" / "mei"
    s3_mei.mkdir(parents=True)
    (s3_mei / "work.mei").write_text("<mei/>", encoding="utf-8")
    # Custom student edition folders in sibling Session 3
    custom_dir = s3 / "my_chopin" / "edition" / "mei"
    custom_dir.mkdir(parents=True)
    (custom_dir / "nocturne.mei").write_text("<mei/>", encoding="utf-8")
    (s3 / "standalone.mei").write_text("<mei/>", encoding="utf-8")
    # Excluded dirs in sibling Session 3: inputs, examples, checkpoints, venv, hidden
    for excluded_rel in (
        "grieg_edition_work/inputs/source.mei",
        "grieg_edition_work/edition/checkpoints/before-editing.mei",
        "inputs/raw.mei",
        "examples/demo.mei",
        "venv/lib.mei",
        ".venv/lib2.mei",
        ".hidden/secret.mei",
    ):
        excl_path = s3 / excluded_rel
        excl_path.parent.mkdir(parents=True, exist_ok=True)
        excl_path.write_text("<mei/>", encoding="utf-8")

    found = H["find_local_editions"](s4)
    out = capsys.readouterr().out
    names = [p.name for p in found]
    assert "own.mei" in names
    assert "work.mei" in names
    assert "nocturne.mei" in names
    assert "standalone.mei" in names
    assert "../03-linking-and-editing/my_chopin/edition/mei/nocturne.mei" in out
    for excluded_name in ("._own.mei", ".backup.mei", "skip.mei", "source.mei", "before-editing.mei", "raw.mei", "demo.mei", "lib.mei", "lib2.mei", "secret.mei"):
        assert excluded_name not in names

    # Repo-checkout layout: sessions/04-publishing-and-analysis/notebooks -> ../../03-linking-and-editing/notebooks
    repo_s4_nb = tmp_path / "repo" / "sessions" / "04-publishing-and-analysis" / "notebooks"
    repo_s3_nb = tmp_path / "repo" / "sessions" / "03-linking-and-editing" / "notebooks" / "custom_work"
    repo_s4_nb.mkdir(parents=True)
    repo_s3_nb.mkdir(parents=True)
    (repo_s3_nb / "my_piece.mei").write_text("<mei/>", encoding="utf-8")
    found_repo = H["find_local_editions"](repo_s4_nb)
    out_repo = capsys.readouterr().out
    assert [p.name for p in found_repo] == ["my_piece.mei"]
    assert "../../03-linking-and-editing/notebooks/custom_work/my_piece.mei" in out_repo

    # Running directly inside 03-linking-and-editing does not duplicate entries
    found_s3 = H["find_local_editions"](s3)
    capsys.readouterr()
    assert len(found_s3) == len(set(found_s3))


# ---------------------------------------------------------------------------
# Unit tests: load_mei_source (local, remote, errors, cache hygiene)
# ---------------------------------------------------------------------------


def test_load_mei_source_local_and_error_paths(tmp_path, H, capsys):
    # Empty / None
    assert H["load_mei_source"]("", base_dir=tmp_path) is None
    assert "MEI_SOURCE is empty" in capsys.readouterr().out
    assert H["load_mei_source"](None, base_dir=tmp_path) is None
    capsys.readouterr()

    # Missing file
    assert H["load_mei_source"]("does_not_exist.mei", base_dir=tmp_path) is None
    assert "No MEI file found" in capsys.readouterr().out

    # Directory path
    sub = tmp_path / "pieces"
    sub.mkdir()
    shutil.copyfile(ENTCHEN_MEI, sub / "song.mei")
    assert H["load_mei_source"]("pieces", base_dir=tmp_path) is None
    out = capsys.readouterr().out
    assert "is a folder" in out and "song.mei" in out

    # Relative valid local MEI + matching outer quotes (e.g. Windows "Copy as path")
    loaded = H["load_mei_source"]("pieces/song.mei", base_dir=tmp_path)
    assert loaded == (sub / "song.mei").resolve()
    assert H["load_mei_source"]('"pieces/song.mei"', base_dir=tmp_path) == loaded
    assert H["load_mei_source"](f"'{sub / 'song.mei'}'", base_dir=tmp_path) == loaded
    spaced_dir = tmp_path / "my pieces"
    spaced_dir.mkdir()
    shutil.copyfile(ENTCHEN_MEI, spaced_dir / "bach's_chorale.mei")
    assert H["load_mei_source"]('  "my pieces/bach\'s_chorale.mei"  ', base_dir=tmp_path) == (
        spaced_dir / "bach's_chorale.mei"
    ).resolve()
    capsys.readouterr()

    # Empty quoted strings rejected cleanly; mismatched quotes not silently stripped
    for empty_q in ('""', "''", '  "  "  '):
        assert H["load_mei_source"](empty_q, base_dir=tmp_path) is None
        assert "MEI_SOURCE is empty" in capsys.readouterr().out
    assert H["load_mei_source"]('"pieces/song.mei', base_dir=tmp_path) is None
    assert "No MEI file found" in capsys.readouterr().out
    # Windows Copy-as-path string is treated as a local path (never misclassified as a GitHub repo)
    assert H["load_mei_source"](r'"C:\Users\alice\My Music\work.mei"', base_dir=tmp_path) is None
    win_msg = capsys.readouterr().out
    assert "No MEI file found" in win_msg and "GitHub" not in win_msg
    # file:// URI resolves to the local file
    assert H["load_mei_source"]((sub / "song.mei").resolve().as_uri(), fetch=False, base_dir=tmp_path) == loaded
    capsys.readouterr()

    # Invalid XML and HTML local files
    bad_xml = tmp_path / "broken.mei"
    bad_xml.write_text("<mei><unclosed>", encoding="utf-8")
    assert H["load_mei_source"](bad_xml, base_dir=tmp_path) is None
    assert "not valid XML" in capsys.readouterr().out

    html_file = tmp_path / "login.mei"
    html_file.write_text("<html><body>Sign in</body></html>", encoding="utf-8")
    assert H["load_mei_source"](html_file, base_dir=tmp_path) is None
    assert "not <mei>" in capsys.readouterr().out

    # Two-segment local directory relative to base_dir is recognized as a folder, NOT a GitHub repo
    nested = sub / "nested"
    nested.mkdir()
    shutil.copyfile(ENTCHEN_MEI, nested / "inner.mei")
    assert H["load_mei_source"]("pieces/nested", base_dir=tmp_path) is None
    out_nested = capsys.readouterr().out
    assert "is a folder" in out_nested and "inner.mei" in out_nested

    # Bare GitHub repo URL, /tree/ folder URL, GitHub Pages site, and OWNER/REPO rejected with helpful hints
    for repo in ("https://github.com/alice/my-edition", "https://github.com/alice/my-edition/", "alice/my-edition"):
        assert H["load_mei_source"](repo, base_dir=tmp_path) is None
        msg = capsys.readouterr().out
        assert "GitHub repository page" in msg
        assert "https://github.com/alice/my-edition/blob/main/mei/work.mei" in msg

    assert H["load_mei_source"]("https://github.com/alice/my-edition/tree/main/mei", base_dir=tmp_path) is None
    tree_msg = capsys.readouterr().out
    assert "GitHub folder page" in tree_msg
    assert "https://github.com/alice/my-edition/blob/main/mei/work.mei" in tree_msg

    assert H["load_mei_source"]("https://alice.github.io/my-edition/", base_dir=tmp_path) is None
    pages_msg = capsys.readouterr().out
    assert "GitHub Pages website" in pages_msg
    assert "https://alice.github.io/my-edition/mei/work.mei" in pages_msg

    # URL normalization, source_stem, and Webern SVG guard
    assert (
        H["_normalize_remote_url"]("https://github.com/alice/repo/blob/main/mei/work.mei?plain=1#L12")
        == "https://github.com/alice/repo/blob/main/mei/work.mei"
    )
    fake_cache = Path("/tmp/c574d718e3a77115.mei")
    assert H["source_stem"]("grieg", fake_cache) == "grieg"
    assert H["source_stem"]('"grieg"', fake_cache) == "grieg"
    assert H["source_stem"]("https://github.com/alice/repo/blob/main/mei/work.mei?plain=1#L5", fake_cache) == "work"
    assert H["source_stem"]('"https://github.com/alice/repo/blob/main/mei/work.mei"', fake_cache) == "work"
    assert H["source_stem"]("pieces/song.mei", sub / "song.mei") == "song"
    assert H["source_stem"](r'"C:\Users\alice\My Music\work.mei"') == "work"
    assert H["is_restricted_score_svg"]("webern_op27_ii")
    assert H["is_restricted_score_svg"]("https://raw.githubusercontent.com/egorpol/webern_op27/v0.10.0/mei/webern-op27-II.mei")
    assert not H["is_restricted_score_svg"]("bach")


def test_load_mei_source_remote_http_and_bad_cache_cleanup(tmp_path, monkeypatch, H, capsys):
    serve_dir = tmp_path / "www"
    serve_dir.mkdir()
    shutil.copyfile(ENTCHEN_MEI, serve_dir / "piece.mei")
    (serve_dir / "private_login.mei").write_text("<html><body>GitHub Login</body></html>", encoding="utf-8")

    cache_dir = tmp_path / "cache"
    monkeypatch.setenv("CAMAT_DOWNLOAD_CACHE_DIR", str(cache_dir))
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")

    server, base_url = _serve_directory(serve_dir)
    try:
        good_url = f"{base_url}/piece.mei"
        # Uncached with fetch=False -> None
        assert H["load_mei_source"](good_url, fetch=False, base_dir=tmp_path) is None
        assert "not in the local cache" in capsys.readouterr().out

        # Fetch=True downloads & validates
        cached = H["load_mei_source"](good_url, fetch=True, base_dir=tmp_path)
        assert cached is not None and cached.is_file()
        assert cached.resolve().is_relative_to(cache_dir.resolve())

        # Second call with fetch=False hits cache (also when wrapped in outer quotes)
        cached2 = H["load_mei_source"](good_url, fetch=False, base_dir=tmp_path)
        assert cached2 == cached
        cached3 = H["load_mei_source"](f'"{good_url}"', fetch=False, base_dir=tmp_path)
        assert cached3 == cached

        # 404 handled cleanly
        assert H["load_mei_source"](f"{base_url}/missing.mei", fetch=True, base_dir=tmp_path) is None
        assert "Could not load" in capsys.readouterr().out

        # HTML 200 rejected AND bad file unlinked from cache
        html_url = f"{base_url}/private_login.mei"
        assert H["load_mei_source"](html_url, fetch=True, base_dir=tmp_path) is None
        assert "not valid MEI XML" in capsys.readouterr().out
        assert len(list(cache_dir.glob("*.mei"))) == 1  # only piece.mei remains cached
    finally:
        server.shutdown()
        server.server_close()


# ---------------------------------------------------------------------------
# Unit tests: voice resolution, filtering, query extraction, hits, plots, annot
# ---------------------------------------------------------------------------


def test_voice_resolution_and_filtering(grieg_parsed, H, capsys):
    res, _ = grieg_parsed
    dfp = res[0]["df_pitch"]

    sel, voices = H["filter_notes"](dfp, measure_range=(1, 4), voice_query="auto", source_key="grieg")
    assert voices == ["P1 - Voice 1"]
    assert len(sel) == 24

    # Reversed range, single int measure, and invalid range
    assert H["normalize_measure_range"](None) is None
    assert H["normalize_measure_range"](1) == (1, 1)
    assert H["normalize_measure_range"]((4, 1)) == (1, 4)
    with pytest.raises(ValueError):
        H["normalize_measure_range"]("1-4")
    with pytest.raises(ValueError):
        H["normalize_measure_range"](True)
    sel_rev, _ = H["filter_notes"](dfp, measure_range=(4, 1), voice_query="P1 - Voice 1")
    assert len(sel_rev) == 24
    sel_one, _ = H["filter_notes"](dfp, measure_range=1, voice_query=None)
    assert len(sel_one) == 8
    bad_range, _ = H["filter_notes"](dfp, measure_range="1-4", voice_query=None)
    assert bad_range.empty
    assert "Invalid measure_range" in capsys.readouterr().out

    # Unknown voice reports available voices and returns empty
    empty, bad_v = H["filter_notes"](dfp, measure_range=(1, 4), voice_query=["Nonexistent"])
    assert empty.empty and bad_v == []
    assert "Available voices" in capsys.readouterr().out

    # Out-of-range bars
    empty2, _ = H["filter_notes"](dfp, measure_range=(99, 105), voice_query=None)
    assert empty2.empty
    assert "MEI bars 1..39" in capsys.readouterr().out

    # Auto voice on arbitrary multi-staff piece picks highest-mean Voice 1
    custom = pd.DataFrame({
        "Measure": [1, 1, 1],
        "Voice": ["Bass - Voice 1", "Violin - Voice 1", "Violin - Voice 2"],
        "MIDI": [48, 76, 79],
    })
    assert H["resolve_voice_query"]("auto", custom) == ["Violin - Voice 1"]


def test_query_extraction_and_summarize_hits(grieg_parsed, H):
    from camat.binary_query import search_binary_query
    from camat.binary_roundtrip import prepare_binary_timeline
    from camat.music_utils import create_binary_matrix_bundle

    res, _ = grieg_parsed
    dfp = res[0]["df_pitch"]
    notes, offsets, origin = prepare_binary_timeline(dfp, res[0]["measure_offsets"])

    # Invalid duration handled cleanly
    bad_q, _ = H["extract_query_notes"](notes, measure_range=(1, 2), max_duration_ql=0)
    assert bad_q.empty

    # Grieg bird call via general measure + duration window
    q_notes, _ = H["extract_query_notes"](notes, measure_range=(1, 2), voice_query=None, max_duration_ql=1.0)
    assert len(q_notes) == 10
    assert float(q_notes["Global Onset"].min()) == pytest.approx(0.0)

    opts = dict(y_mode="minmax", resolution_method="manual", manual_resolution=0.125, row_order="high_to_low", include_provenance=True)
    host = create_binary_matrix_bundle(notes, measure_offsets=offsets, **opts)
    host.meta["source_time_origin"] = origin
    query = create_binary_matrix_bundle(q_notes, **opts)
    assert query.matrix.shape == (9, 8)
    assert int(query.matrix.sum()) == 16

    r_fix = search_binary_query(host, query, transpositions=[0], min_score=0.75, top_n=None)
    t_fix = H["summarize_hits"](host, r_fix, dfp)
    assert len(t_fix) == 6
    assert list(t_fix.index) == [1, 2, 3, 4, 5, 6]
    assert t_fix.loc[1, "bars"] == "1-2"

    r_all = search_binary_query(host, query, transpositions="all", min_score=0.75, top_n=None)
    t_all = H["summarize_hits"](host, r_all, dfp)
    assert len(t_all) == 23
    # Score=1.0 hits include the +7 transposition in bars 6-7
    assert any((t_all["score"] == 1.0) & (t_all["shift_st"] == 7) & (t_all["bars"] == "6-7"))

    # Empty matches handled cleanly
    empty_res = {"matches": pd.DataFrame(), "variants": {}}
    assert H["summarize_hits"](host, empty_res, dfp).empty


def test_build_designed_query_bundle_row_order_and_validation(grieg_parsed, H, capsys):
    from camat.binary_query import search_binary_query
    from camat.binary_roundtrip import prepare_binary_timeline
    from camat.music_utils import create_binary_matrix_bundle

    res, _ = grieg_parsed
    dfp = res[0]["df_pitch"]
    notes, offsets, origin = prepare_binary_timeline(dfp, res[0]["measure_offsets"])
    q_notes, _ = H["extract_query_notes"](notes, measure_range=(1, 2), voice_query=None, max_duration_ql=1.0)
    opts = dict(y_mode="minmax", resolution_method="manual", manual_resolution=0.125, row_order="high_to_low", include_provenance=True)
    host = create_binary_matrix_bundle(notes, measure_offsets=offsets, **opts)
    host.meta["source_time_origin"] = origin
    query = create_binary_matrix_bundle(q_notes, **opts)
    chroma_host = create_binary_matrix_bundle(notes, measure_offsets=offsets, y_mode="chroma", resolution_method="manual", manual_resolution=0.125, row_order="high_to_low")

    # 1. high_to_low export matches original query (23 hits, bar 1-2 at shift_st == 0)
    b_h2l = H["build_designed_query_bundle"](
        query.matrix,
        {"row_order": "high_to_low", "y_min": int(query.meta["y_min"]), "y_max": int(query.meta["y_max"])},
        host,
    )
    assert b_h2l is not None
    r_h2l = search_binary_query(host, b_h2l, transpositions="all", min_score=0.75, top_n=None)
    t_h2l = H["summarize_hits"](host, r_h2l, dfp)
    assert len(t_h2l) == 23
    assert t_h2l.loc[t_h2l["bars"] == "1-2", "shift_st"].iloc[0] == 0

    # 2. low_to_high export (vertically flipped) is oriented back to match the same 23 hits and shift_st == 0
    flipped_data = query.matrix[::-1].copy()
    b_l2h = H["build_designed_query_bundle"](
        flipped_data,
        {"row_order": "low_to_high", "y_min": int(query.meta["y_min"]), "y_max": int(query.meta["y_max"])},
        host,
    )
    assert b_l2h is not None
    assert np.array_equal(b_l2h.matrix, query.matrix)
    r_l2h = search_binary_query(host, b_l2h, transpositions="all", min_score=0.75, top_n=None)
    t_l2h = H["summarize_hits"](host, r_l2h, dfp)
    assert len(t_l2h) == 23
    assert t_l2h.loc[t_l2h["bars"] == "1-2", "shift_st"].iloc[0] == 0

    # Negative control: mislabeled flipped matrix does NOT equal the original contour
    b_wrong = H["build_designed_query_bundle"](flipped_data, {"row_order": "high_to_low"}, host)
    assert b_wrong is not None and not np.array_equal(b_wrong.matrix, query.matrix)

    # 3. Resized grids preserve row-0 pitch anchor (y_max for high_to_low, y_min for low_to_high) so shift_st stays 0
    padded_h2l = np.vstack([query.matrix, np.zeros((4, query.matrix.shape[1]), dtype=int)])
    b_resized = H["build_designed_query_bundle"](
        padded_h2l,
        {"row_order": "high_to_low", "y_min": int(query.meta["y_min"]), "y_max": int(query.meta["y_max"])},
        host,
    )
    assert b_resized is not None
    assert len(b_resized.meta["row_axis_values"]) == padded_h2l.shape[0]
    assert b_resized.meta["row_axis_values"][0] == int(query.meta["y_max"])
    r_resized = search_binary_query(host, b_resized, transpositions="all", min_score=0.75, top_n=None)
    t_resized = H["summarize_hits"](host, r_resized, dfp)
    assert len(t_resized) == 23
    assert t_resized.loc[t_resized["bars"] == "1-2", "shift_st"].iloc[0] == 0

    shrunk_h2l = query.matrix[:5, :].copy()
    b_shrunk = H["build_designed_query_bundle"](
        shrunk_h2l,
        {"row_order": "high_to_low", "y_min": int(query.meta["y_min"]), "y_max": int(query.meta["y_max"])},
        host,
    )
    assert b_shrunk is not None
    assert b_shrunk.meta["row_axis_values"][0] == int(query.meta["y_max"])
    r_shrunk = search_binary_query(host, b_shrunk, transpositions="all", min_score=1.0, top_n=None)
    t_shrunk = H["summarize_hits"](host, r_shrunk, dfp)
    assert any((t_shrunk["bars"] == "1-2") & (t_shrunk["shift_st"] == 0))

    padded_l2h = np.vstack([flipped_data, np.zeros((4, flipped_data.shape[1]), dtype=int)])
    b_resized_l2h = H["build_designed_query_bundle"](
        padded_l2h,
        {"row_order": "low_to_high", "y_min": int(query.meta["y_min"]), "y_max": int(query.meta["y_max"])},
        host,
    )
    assert b_resized_l2h is not None
    assert b_resized_l2h.meta["row_axis_values"][-1] == int(query.meta["y_min"])
    r_resized_l2h = search_binary_query(host, b_resized_l2h, transpositions="all", min_score=0.75, top_n=None)
    t_resized_l2h = H["summarize_hits"](host, r_resized_l2h, dfp)
    assert len(t_resized_l2h) == 23
    assert t_resized_l2h.loc[t_resized_l2h["bars"] == "1-2", "shift_st"].iloc[0] == 0

    # 4. Missing/None metadata falls back to host_midi defaults
    b_nometa = H["build_designed_query_bundle"](query.matrix, None, host)
    assert b_nometa is not None and b_nometa.meta["row_order"] == "high_to_low"

    # 5. Invalid inputs rejected cleanly without tracebacks or warnings
    assert H["build_designed_query_bundle"](np.zeros((3, 4), dtype=int), {}, host) is None
    assert "at least one dark cell" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](np.array([1, 0, 1]), {}, host) is None
    assert "2D matrix" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](np.array([[0, 2], [1, 0]]), {}, host) is None
    assert "only 0 and 1" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](np.array([[0.0, np.nan], [1.0, 0.0]]), {}, host) is None
    assert "only 0 and 1" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](np.array([["0", "1"]]), {}, host) is None
    assert "only 0 and 1" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](np.array([[0 + 0j, 1 + 0j]]), {}, host) is None
    assert "only 0 and 1" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](query.matrix, {"row_order": "sideways"}, host) is None
    assert "Unsupported row_order" in capsys.readouterr().out
    tall = np.zeros((host.matrix.shape[0] + 2, 3), dtype=int)
    tall[0, 0] = 1
    tall[-1, 1] = 1
    assert H["build_designed_query_bundle"](tall, {}, host) is None
    assert "taller than host_midi" in capsys.readouterr().out
    wide = np.zeros((2, host.matrix.shape[1] + 2), dtype=int)
    wide[0, 0] = 1
    assert H["build_designed_query_bundle"](wide, {}, host) is None
    assert "longer than host_midi" in capsys.readouterr().out
    assert H["build_designed_query_bundle"](query.matrix, {}, None) is None
    assert H["build_designed_query_bundle"](query.matrix, {}, chroma_host) is None
    capsys.readouterr()


def test_format_bars_plots_and_verovio_highlight(grieg_parsed, H):
    from camat.music_utils import create_binary_matrix_bundle

    assert H["format_bar_label"](None) == "?"
    assert H["format_bar_label"](float("nan")) == "?"
    assert H["format_bar_label"](2.0) == "2"
    assert H["format_bar_label"]("1a") == "1a"
    assert H["format_bars"]([]) == ""
    assert H["format_bars"]([5]) == "5"
    assert H["format_bars"]([14, 1, 2, 3, 8, 10, 13, 8, float("nan")]) == "1-3, 8, 10, 13-14"

    res, _ = grieg_parsed
    dfp = res[0]["df_pitch"]
    dfe = res[0]["df_events"]

    # Scale degrees (valid D minor tonic for Grieg + invalid tonic + empty)
    sd = H["plot_declared_tonic_scale_degrees"](dfp, tonic="D")
    assert sd is not None and abs(float(sd.sum()) - 100.0) < 1e-6
    assert H["plot_declared_tonic_scale_degrees"](dfp, tonic="Z") is None
    assert H["plot_declared_tonic_scale_degrees"](pd.DataFrame(), tonic="C") is None

    # Event counts (valid + empty + structural-only)
    piv = H["plot_event_counts_by_measure"](dfe)
    assert piv is not None and not piv.empty
    assert H["plot_event_counts_by_measure"](pd.DataFrame()) is None
    assert H["plot_event_counts_by_measure"](pd.DataFrame({"type": ["measure", "rest"], "Measure": [1, 1]})) is None

    # Query grid plot
    q_df = dfp.loc[dfp["Measure"] == 1].copy()
    q_df["Global Onset"] = q_df["Global Onset"] - q_df["Global Onset"].min()
    q_bundle = create_binary_matrix_bundle(q_df, y_mode="minmax", resolution_method="manual", manual_resolution=0.125)
    H["plot_query_grid"](q_bundle)

    # Verovio highlight (valid, UTF-8 BOM, empty, missing file)
    svgs = H["render_highlighted_score"](GRIEG_MEI, q_df, max_pages=1)
    assert len(svgs) == 1 and "<svg" in svgs[0]
    assert H["render_highlighted_score"](GRIEG_MEI, pd.DataFrame()) == []
    assert H["render_highlighted_score"](None, q_df) == []


def test_render_highlighted_score_handles_utf8_bom(tmp_path, grieg_parsed, H):
    res, _ = grieg_parsed
    bar1 = res[0]["df_pitch"].loc[res[0]["df_pitch"]["Measure"] == 1]
    bom_mei = tmp_path / "bom_grieg.mei"
    bom_mei.write_bytes(b"\xef\xbb\xbf" + GRIEG_MEI.read_bytes())
    svgs = H["render_highlighted_score"](bom_mei, bar1, max_pages=1)
    assert len(svgs) == 1 and "<svg" in svgs[0]


def test_save_finding_annot_idempotent_and_reparsable(tmp_path, grieg_parsed, H):
    from camat import parse_files

    res, _ = grieg_parsed
    dfp = res[0]["df_pitch"]
    bar1 = dfp.loc[dfp["Measure"] == 1]

    # Empty text rejected
    out = tmp_path / "annotated.mei"
    assert H["save_finding_annot"](GRIEG_MEI, bar1, text="   ", out_path=out) is None
    assert not out.exists()

    # First write
    written = H["save_finding_annot"](
        GRIEG_MEI, bar1, text="Opening bird call.", label="repeat", annot_id="seminar-finding", out_path=out,
    )
    assert written == out and out.is_file()

    # Second write replaces cleanly (no duplicate annot)
    written2 = H["save_finding_annot"](
        out, bar1, text="Updated observation.", label="sequence-step", annot_id="seminar-finding", out_path=out,
    )
    assert written2 == out
    root = ET.parse(out).getroot()
    annots = [el for el in root.iter() if el.tag.endswith("}annot") and el.get(H["XML_ID"]) == "seminar-finding"]
    assert len(annots) == 1
    assert annots[0].get("label") == "sequence-step"
    assert annots[0].get("type") == "finding"
    assert len(annots[0].get("plist", "").split()) == len(bar1)
    assert annots[0].find(f"{{{H['MEI_NS']}}}p").text == "Updated observation."

    # Default out_path uses readable source_stem rather than an opaque cache hash
    fake_cached = tmp_path / "c574d718e3a77115.mei"
    shutil.copyfile(GRIEG_MEI, fake_cached)
    prev_cwd = Path.cwd()
    os.chdir(tmp_path)
    try:
        written_default = H["save_finding_annot"](
            fake_cached, bar1, text="Readable stem test.", label="repeat", source="grieg",
        )
    finally:
        os.chdir(prev_cwd)
    assert written_default == tmp_path / "grieg_annotated.mei"
    assert written_default.is_file()

    # Re-parse with CAMAT confirms df_events sees the new annot
    reparsed, _, _ = parse_files(
        [str(out)],
        backend="none",
        display_preview_df_pitch=False,
        display_preview_df_events=False,
        include_xml_ids=True,
        quiet_native_warnings=True,
    )
    dfe_new = reparsed[0]["df_events"]
    assert (dfe_new["type"] == "annot").any()


# ---------------------------------------------------------------------------
# Notebook build parity & hygiene tests
# ---------------------------------------------------------------------------


def test_s4_notebooks_built_cleanly_and_no_class_edition_leftovers():
    sys.path.insert(0, str(ROOT / "tools"))
    import build_notebooks as b

    assert not (S4_NOTEBOOKS / "04_class_edition.ipynb").exists()
    assert not (ROOT / "tools/notebooks/04_class_edition.py").exists()

    stems = ("04_parse_mei", "04_statistics", "04_pattern_search")
    built_files = sorted(p.name for p in S4_NOTEBOOKS.glob("*.ipynb"))
    assert built_files == sorted(f"{s}.ipynb" for s in stems)

    for stem in stems:
        src = ROOT / "tools/notebooks" / f"{stem}.py"
        out = S4_NOTEBOOKS / f"{stem}.ipynb"
        expected_text = nbformat.writes(b.build(src)) + "\n"
        assert out.read_text(encoding="utf-8") == expected_text, f"{out} is out of date"
        raw = out.read_text(encoding="utf-8")
        assert "CLASS_LIST" not in raw
        assert "class-edition.mei" not in raw


# ---------------------------------------------------------------------------
# End-to-end nbclient execution tests (offline own-MEI + bokeh + full talks)
# ---------------------------------------------------------------------------


def _patch_source(nb, replacements):
    nb = nbformat.from_dict(nb)
    for cell in nb.cells:
        if cell.cell_type == "code":
            for old, new in replacements.items():
                if old in cell.source:
                    cell.source = cell.source.replace(old, new)
    return nb


def test_all_three_notebooks_run_on_arbitrary_local_mei_offline(tmp_path):
    """Prove all 3 notebooks work cleanly on a completely different student MEI file offline."""
    local_mei = tmp_path / "my_melody.mei"
    shutil.copyfile(ENTCHEN_MEI, local_mei)
    empty_cache = tmp_path / "empty_cache"
    empty_cache.mkdir()
    env = {"CAMAT_DOWNLOAD_CACHE_DIR": str(empty_cache), "MPLCONFIGDIR": str(tmp_path / "mpl")}

    # 1. 04_parse_mei on my_melody.mei (offline)
    nb1 = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_parse_mei.ipynb", as_version=4),
        {'MEI_SOURCE = "bach"': 'MEI_SOURCE = "my_melody.mei"', "RUN_FETCH = True": "RUN_FETCH = False"},
    )
    s1 = _nb_summary(_run_notebook(nb1, tmp_path, env_overrides=env))
    assert not s1["errors"], s1["errors"]
    assert "Loaded local MEI:" in s1["stdout"]
    assert "df_pitch:  11 notes" in s1["stdout"]
    assert s1["svgs"] >= 1

    # 2. 04_statistics on my_melody.mei (offline; reversed MEASURE_RANGE normalized cleanly; talk showcases skip)
    nb2 = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_statistics.ipynb", as_version=4),
        {
            'MEI_SOURCE = "bach"': 'MEI_SOURCE = "my_melody.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "MEASURE_RANGE = (1, 4)": "MEASURE_RANGE = (2, 1)",
        },
    )
    s2 = _nb_summary(_run_notebook(nb2, tmp_path, env_overrides=env))
    assert not s2["errors"], s2["errors"]
    assert "Comparing selection (" in s2["stdout"]
    assert "Full piece: monophonic per voice" in s2["stdout"]
    assert "Skipped Buxtehude showcase" in s2["stdout"]
    assert "Skipped Webern showcase" in s2["stdout"]

    # 3. 04_pattern_search on my_melody.mei (offline; designer widget enabled + annot saved)
    nb3 = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "my_melody.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "QUERY_MEASURES = (1, 2)": "QUERY_MEASURES = (1, 1)",
            "QUERY_MAX_DURATION_QL = 1.0": "QUERY_MAX_DURATION_QL = None",
            "GRID_RESOLUTION = 0.125": "GRID_RESOLUTION = 0.25",
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "RUN_SAVE_ANNOT = False": "RUN_SAVE_ANNOT = True",
            'FINDING_TEXT = "Write one sentence here about what you see in the score for this hit."':
                'FINDING_TEXT = "Bar 1 opening scalar figure."',
        },
    )
    s3 = _nb_summary(_run_notebook(nb3, tmp_path, env_overrides=env))
    assert not s3["errors"], s3["errors"]
    assert "MIDI fixed (printed pitch): 1 hit(s)" in s3["stdout"]
    annotated_mei = tmp_path / "my_melody_annotated.mei"
    assert annotated_mei.is_file()

    # 4. Round-trip: reopen my_melody_annotated.mei in 04_parse_mei -> section 3 traces <annot plist> to df_pitch
    nb1_roundtrip = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_parse_mei.ipynb", as_version=4),
        {
            'MEI_SOURCE = "bach"': 'MEI_SOURCE = "my_melody_annotated.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "MEASURE_RANGE = (1, 4)": "MEASURE_RANGE = 1",
        },
    )
    s1_rt = _nb_summary(_run_notebook(nb1_roundtrip, tmp_path, env_overrides=env))
    assert not s1_rt["errors"], s1_rt["errors"]
    assert "Following a 'annot' event" in s1_rt["stdout"]
    assert "Selection: 4 notes" in s1_rt["stdout"]


def test_parse_notebook_runs_from_http_url_on_buxtehude_excerpt(tmp_path):
    """Prove a remote HTTP MEI URL works end-to-end and exports readable CSV filenames."""
    serve_dir = tmp_path / "www"
    serve_dir.mkdir()
    shutil.copyfile(BUX_EXCERPT_MEI, serve_dir / "bux_page1.mei")
    cache_dir = tmp_path / "http_cache"
    cache_dir.mkdir()
    server, base_url = _serve_directory(serve_dir)
    try:
        env = {
            "CAMAT_DOWNLOAD_CACHE_DIR": str(cache_dir),
            "MPLCONFIGDIR": str(tmp_path / "mpl"),
            "NO_PROXY": "127.0.0.1,localhost",
            "no_proxy": "127.0.0.1,localhost",
        }
        nb = _patch_source(
            nbformat.read(S4_NOTEBOOKS / "04_parse_mei.ipynb", as_version=4),
            {
                'MEI_SOURCE = "bach"': f'MEI_SOURCE = "{base_url}/bux_page1.mei"',
                "RUN_EXPORT = False": "RUN_EXPORT = True",
            },
        )
        summary = _nb_summary(_run_notebook(nb, tmp_path, env_overrides=env))
        assert not summary["errors"], summary["errors"]
        assert f"Loaded MEI: {base_url}/bux_page1.mei" in summary["stdout"]
        assert "df_pitch:" in summary["stdout"]
        assert summary["svgs"] >= 1
        assert (tmp_path / "bux_page1_pitch.csv").is_file()
        assert (tmp_path / "bux_page1_events.csv").is_file()
    finally:
        server.shutdown()
        server.server_close()


def test_all_three_notebooks_bokeh_backend_on_local_grieg(tmp_path):
    """Prove 04_parse_mei & 04_statistics run with bokeh (and 04_pattern_search runs cleanly) on local Grieg."""
    local_grieg = tmp_path / "grieg.mei"
    shutil.copyfile(GRIEG_MEI, local_grieg)
    empty_cache = tmp_path / "empty_cache"
    empty_cache.mkdir()
    env = {"CAMAT_DOWNLOAD_CACHE_DIR": str(empty_cache), "MPLCONFIGDIR": str(tmp_path / "mpl")}

    # 04_pattern_search uses matplotlib binary grids/heatmaps only and must not expose a dead PLOTTING_BACKEND knob.
    assert "PLOTTING_BACKEND" not in (S4_NOTEBOOKS / "04_pattern_search.ipynb").read_text(encoding="utf-8")

    for stem, orig_src in (
        ("04_parse_mei", 'MEI_SOURCE = "bach"'),
        ("04_statistics", 'MEI_SOURCE = "bach"'),
        ("04_pattern_search", 'MEI_SOURCE = "grieg"'),
    ):
        repls = {orig_src: 'MEI_SOURCE = "grieg.mei"', "RUN_FETCH = True": "RUN_FETCH = False"}
        if stem != "04_pattern_search":
            repls['PLOTTING_BACKEND = "plt"'] = 'PLOTTING_BACKEND = "bokeh"'
        nb = _patch_source(nbformat.read(S4_NOTEBOOKS / f"{stem}.ipynb", as_version=4), repls)
        summary = _nb_summary(_run_notebook(nb, tmp_path, env_overrides=env))
        assert not summary["errors"], f"{stem} failed: {summary['errors']}"
        if stem == "04_parse_mei":
            assert "MEI bar 2 to df_pitch" in summary["stdout"]
            assert "MEI bar 2.0" not in summary["stdout"]
        if stem == "04_statistics":
            assert "Full piece: polyphonic" in summary["stdout"]
            assert "Selection: monophonic per voice" in summary["stdout"]
        if stem == "04_pattern_search":
            assert "MIDI fixed (printed pitch): 6 hit(s)" in summary["stdout"]
            assert "MIDI moving (every pitch): 23 hit(s)" in summary["stdout"]


def test_pattern_search_designed_query_cell_end_to_end(tmp_path):
    """Prove 04_pattern_search Section 8a handles Export, Rows resize, Load (low_to_high), blank grid, skipped §3-5, 0-hit & OOR."""
    local_grieg = tmp_path / "grieg.mei"
    shutil.copyfile(GRIEG_MEI, local_grieg)
    empty_cache = tmp_path / "empty_cache"
    empty_cache.mkdir()
    env = {
        "CAMAT_DOWNLOAD_CACHE_DIR": str(empty_cache),
        "MPLCONFIGDIR": str(tmp_path / "mpl"),
        "MPLBACKEND": None,
    }

    find_helper = (
        "    display(designer)\n"
        "    def _find_w(w, pred):\n"
        "        if pred(w):\n"
        "            return w\n"
        "        for c in getattr(w, 'children', ()):\n"
        "            got = _find_w(c, pred)\n"
        "            if got is not None:\n"
        "                return got\n"
        "        return None\n"
    )

    # 1. Export via real button + Resize Rows 9->13 preserves shift=+0 st + skips §§3-5 without NameError
    resize_and_export = (
        find_helper
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Rows').value = 13\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Export Matrix').click()"
    )
    nb_export = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "    display(designer)": resize_and_export,
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
        },
    )
    # Remove Sections 3-5 cells to prove Section 8a works directly after Sections 1-2 without MIN_SCORE NameError
    nb_export.cells = [
        c for c in nb_export.cells
        if not (
            c.cell_type == "code"
            and (
                c.source.startswith("MIN_SCORE = 0.75")
                or "every_result = every_table" in c.source
                or "INSPECT_HITS = [" in c.source
            )
        )
    ]
    # Also remove Section 8b (depends on every_result from Section 4)
    nb_export.cells = [c for c in nb_export.cells if not (c.cell_type == "code" and "RUN_SAVE_ANNOT = False" in c.source)]
    s_exp = _nb_summary(_run_notebook(nb_export, tmp_path, env_overrides=env))
    assert not s_exp["errors"], s_exp["errors"]
    assert "Designed query (13, 8) (16 dark cells): 23 hit(s)" in s_exp["stdout"]
    assert "=== Designed hit 1: score=1.000, shift=+0 st, MEI bar(s) 1-2" in s_exp["stdout"]
    assert s_exp["images"] >= 3
    assert s_exp["svgs"] >= 2

    # 2. Load button (flips to low_to_high via CAMAT orient_binary_matrix) + Export + OOR hit guard
    load_and_export = (
        find_helper
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Export Matrix').click()\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Prototype').value = 'binary_matrix_ui_data'\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Load').click()\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Export Matrix').click()\n"
        + "    assert binary_matrix_ui_meta['row_order'] == 'low_to_high'"
    )
    nb_load = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "    display(designer)": load_and_export,
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
            "DESIGNED_INSPECT_HIT = 1": "DESIGNED_INSPECT_HIT = 99",
        },
    )
    s_load = _nb_summary(_run_notebook(nb_load, tmp_path, env_overrides=env))
    assert not s_load["errors"], s_load["errors"]
    assert "Designed query (9, 8) (16 dark cells): 23 hit(s)" in s_load["stdout"]
    assert "DESIGNED_INSPECT_HIT=99 is out of range (valid hits: 1..23)" in s_load["stdout"]

    # 3. query_midi is None branch (blank 8x8 designer) -> toggle a cell -> Export -> Search runs on host_midi
    blank_draw = (
        find_helper
        + "    import ipywidgets as _w\n"
        + "    _find_w(designer, lambda w: isinstance(w, _w.ToggleButton)).value = True\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Export Matrix').click()"
    )
    nb_blank = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "QUERY_MEASURES = (1, 2)": "QUERY_MEASURES = (999, 1000)",
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "    display(designer)": blank_draw,
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
        },
    )
    s_blank = _nb_summary(_run_notebook(nb_blank, tmp_path, env_overrides=env))
    assert not s_blank["errors"], s_blank["errors"]
    assert "Designed query (8, 8) (1 dark cells):" in s_blank["stdout"]
    assert "=== Designed hit 1: score=1.000" in s_blank["stdout"]

    # 4. 0-hit threshold + missing-export guard
    zero_draw = (
        find_helper
        + "    import ipywidgets as _w\n"
        + "    def _toggles(w):\n"
        + "        out = [w] if isinstance(w, _w.ToggleButton) else []\n"
        + "        for c in getattr(w, 'children', ()): out.extend(_toggles(c))\n"
        + "        return out\n"
        + "    for tb in _toggles(designer)[:8]: tb.value = True\n"
        + "    _find_w(designer, lambda w: getattr(w, 'description', None) == 'Export Matrix').click()"
    )
    nb_zero = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "    display(designer)": zero_draw,
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
            "DESIGNED_MIN_SCORE = 0.75": "DESIGNED_MIN_SCORE = 1.0",
        },
    )
    s_zero = _nb_summary(_run_notebook(nb_zero, tmp_path, env_overrides=env))
    assert not s_zero["errors"], s_zero["errors"]
    assert "0 hit(s) with score >= 1.0." in s_zero["stdout"]

    nb_missing = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
        },
    )
    s_miss = _nb_summary(_run_notebook(nb_missing, tmp_path, env_overrides=env))
    assert not s_miss["errors"], s_miss["errors"]
    assert "No exported grid found" in s_miss["stdout"]


def test_parse_mei_section3_ignores_whitespace_links_and_formats_float_bar(tmp_path):
    """Prove Section 3 skips whitespace-only start_xml_id/plist rows and formats float Measure as int."""
    local_grieg = tmp_path / "grieg.mei"
    shutil.copyfile(GRIEG_MEI, local_grieg)
    empty_cache = tmp_path / "empty_cache"
    empty_cache.mkdir()
    env = {"CAMAT_DOWNLOAD_CACHE_DIR": str(empty_cache), "MPLCONFIGDIR": str(tmp_path / "mpl")}

    # Prepend a whitespace-only annot row (Measure=NaN) and a hash-only slur row before real events
    inject_bad_rows = (
        "    has_start = (\n"
    )
    patched_prefix = (
        "    df_events = pd.concat([\n"
        "        pd.DataFrame([\n"
        "            {'type': 'annot', 'Measure': float('nan'), 'start_xml_id': '   ', 'plist': '  #  '},\n"
        "            {'type': 'slur', 'Measure': 1.0, 'start_xml_id': '  ', 'plist': None},\n"
        "        ]),\n"
        "        df_events,\n"
        "    ], ignore_index=True)\n"
        "    has_start = (\n"
    )
    nb = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_parse_mei.ipynb", as_version=4),
        {
            'MEI_SOURCE = "bach"': 'MEI_SOURCE = "grieg.mei"',
            "RUN_FETCH = True": "RUN_FETCH = False",
            inject_bad_rows: patched_prefix,
        },
    )
    summary = _nb_summary(_run_notebook(nb, tmp_path, env_overrides=env))
    assert not summary["errors"], summary["errors"]
    assert "Following a 'artic' event in MEI bar 2 to df_pitch" in summary["stdout"]
    assert "MEI bar 2.0" not in summary["stdout"]
    assert "xml_id []" not in summary["stdout"]


@pytest.mark.skipif(
    not all(p.is_file() for p in SIBLING_TALK_FILES.values()),
    reason="Full 5-example talk cache test runs only when sibling camat_v2 & edition repos are present.",
)
def test_all_three_notebooks_unmodified_with_all_five_talk_examples(tmp_path, H):
    """Execute all 3 built notebooks completely unmodified with all 5 talk MEI files cached."""
    from camat.music_utils import _cached_download_filename, to_direct_download_url

    cache_dir = tmp_path / "talk_cache"
    cache_dir.mkdir()
    for key, src_path in SIBLING_TALK_FILES.items():
        url = H["EXAMPLES"][key]["url"]
        fname = _cached_download_filename(to_direct_download_url(url))
        shutil.copyfile(src_path, cache_dir / fname)

    # Do NOT set MPLBACKEND=Agg so Jupyter inline backend emits real PNG images!
    env = {
        "CAMAT_DOWNLOAD_CACHE_DIR": str(cache_dir),
        "MPLCONFIGDIR": str(tmp_path / "mpl"),
        "MPLBACKEND": None,
    }

    s1 = _nb_summary(_run_notebook(nbformat.read(S4_NOTEBOOKS / "04_parse_mei.ipynb", as_version=4), tmp_path, env_overrides=env))
    assert not s1["errors"] and not s1["stderr"]
    assert s1["images"] >= 3 and s1["svgs"] >= 1
    assert "df_pitch:  235 notes" in s1["stdout"]

    s2 = _nb_summary(_run_notebook(nbformat.read(S4_NOTEBOOKS / "04_statistics.ipynb", as_version=4), tmp_path, env_overrides=env))
    assert not s2["errors"] and not s2["stderr"]
    assert s2["images"] >= 10
    assert "Buxtehude, Sonata in G minor" in s2["stdout"]
    assert "overall mean MIDI = 69.00" in s2["stdout"]

    s3 = _nb_summary(_run_notebook(nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4), tmp_path, env_overrides=env))
    assert not s3["errors"] and not s3["stderr"]
    assert s3["images"] >= 7 and s3["svgs"] >= 6
    assert "MIDI fixed (printed pitch): 6 hit(s)" in s3["stdout"]
    assert "MIDI moving (every pitch): 23 hit(s)" in s3["stdout"]
    assert "Buxtehude Op. I/4 Page 1 Violino: 9 candidates" in s3["stdout"]

    # Webern Op. 27 in 04_pattern_search with USE_DESIGNED_QUERY=True suppresses Webern SVGs (only Bach + Buxtehude Part B render SVGs)
    webern_export = (
        "    display(designer)\n"
        "    def _click_exp(w):\n"
        "        if getattr(w, 'description', None) == 'Export Matrix':\n"
        "            w.click(); return True\n"
        "        return any(_click_exp(c) for c in getattr(w, 'children', ()))\n"
        "    assert _click_exp(designer)"
    )
    nb_web = _patch_source(
        nbformat.read(S4_NOTEBOOKS / "04_pattern_search.ipynb", as_version=4),
        {
            'MEI_SOURCE = "grieg"': 'MEI_SOURCE = "webern_op27_ii"',
            "SHOW_DESIGNER = False": "SHOW_DESIGNER = True",
            "    display(designer)": webern_export,
            "USE_DESIGNED_QUERY = False": "USE_DESIGNED_QUERY = True",
        },
    )
    s_web = _nb_summary(_run_notebook(nb_web, tmp_path, env_overrides=env))
    assert not s_web["errors"] and not s_web["stderr"]
    assert "Designed query (27, 8) (8 dark cells): 4 hit(s)" in s_web["stdout"]
    assert s_web["svgs"] == 2  # Bach (Section 6) + Buxtehude (Section 7) only; 0 Webern SVGs
