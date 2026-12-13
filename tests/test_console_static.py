"""The run console's static front end: ids, event kinds, stage table, theme tokens, packaging."""

import fnmatch
import importlib
import importlib.util
import json
import re
import subprocess
import sys
import tomllib
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import pytest

from cli.console import tracker
from cli.console.tracker import FEEDS, OTHER_FEED, STAGES
from cli.display import MessageBuffer

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "cli" / "console" / "static"
FILES = ("index.html", "console.css", "console.js", "figures.js", "stages.js")

# The approved theme tokens (brief, Task 7), in this order.
TOKENS = ("bg", "panel", "panel2", "ink", "muted", "line", "accent", "on-accent", "ok", "run", "wire", "idle")
THEMES = {
    "dark": "#0A0F1A #0F1726 #172133 #E6EBF2 #9AA8BC #2A3950 #E0AC4A #0A0F1A #5CC29A #E0AC4A #6F819B #39495F",
    "light": "#EEF0F3 #FFFFFF #F3F5F8 #10203A #55647A #CFD6E0 #0B3C7D #FFFFFF #14734F #A65F08 #55647A #C3CBD7",
}
TEAMS = {"dark": ("#3E9BE6", "#D07B1E", "#169A7E", "#9B78F0"),
         "light": ("#2F6BFF", "#E8553D", "#0B9A9A", "#8A3FD1")}


def _read(name):
    return (STATIC / name).read_text(encoding="utf-8")


class _Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.tags, self.scripts = set(), [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])


def _event_kinds():
    """Every kind the tracker and session append to the event log."""
    kinds = set()
    for module in (tracker, importlib.import_module("cli.console.session")):
        kinds |= set(re.findall(r'log\.append\(\s*"(\w+)"', Path(module.__file__).read_text(encoding="utf-8")))
    return kinds



def _json_after(text, name):
    match = re.search(rf"{re.escape(name)}\s*=\s*(\[.*?\]|\{{.*?\}});\s*$", text, re.S | re.M)
    assert match, f"{name} not found in stages.js"
    return json.loads(match.group(1))


def test_static_files_reference_existing_ids_and_are_packaged():
    for name in FILES:
        assert (STATIC / name).is_file(), name
    page = _Ids()
    page.feed(_read("index.html"))
    for element_id in ("product", "ticker", "company", "as-of", "tabs", "view-run",
                       "view-sheet", "view-note", "view-full", "view-record", "run-footer"):
        assert element_id in page.ids, element_id
    assert "footer" in page.tags and "header" in page.tags
    for name in ("stages.js", "figures.js", "console.js"):
        assert f"/static/{name}" in page.scripts, name

    script = _read("console.js")
    kinds = _event_kinds()
    assert {"stage", "segment", "round", "message", "tool", "tool_error", "report", "stats", "run",
            "market", "band"} <= kinds
    for kind in kinds:
        assert f"'{kind}'" in script, f"console.js does not handle event kind {kind!r}"
    assert "window.RunConsole" in script and "applyEvent" in script and "render" in script
    # Every id console.js looks up exists in the page.
    for element_id in re.findall(r"\$\('([\w-]+)'\)", script):
        assert element_id in page.ids, f"console.js uses missing id {element_id!r}"

    # Packaged: the setuptools package data covers every static file.
    patterns = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["cli"]
    for name in FILES:
        assert any(fnmatch.fnmatch(f"console/static/{name}", p) for p in patterns), name


def test_wheel_contains_the_static_files(tmp_path):
    if importlib.util.find_spec("build") is None:
        pytest.skip("the build package is not installed; wheel contents not checked")
    subprocess.run([sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(tmp_path)],
                   cwd=ROOT, check=True, capture_output=True)
    names = set(zipfile.ZipFile(next(tmp_path.glob("*.whl"))).namelist())
    for name in FILES:
        assert f"cli/console/static/{name}" in names, name


def test_stage_and_feed_tables_mirror_the_tracker():
    text = _read("stages.js")
    stages = _json_after(text, "window.CONSOLE_STAGES")
    sections = tracker._SECTIONS
    expected = [{"id": s.id, "label": s.label, "short": s.short, "tier": s.tier, "group": s.group,
                 "section": (sections[s.id][1] or sections[s.id][0]) if s.id in sections else None}
                for s in STAGES]
    assert stages == expected
    feeds = _json_after(text, "window.CONSOLE_FEEDS")
    assert feeds == list(dict.fromkeys(FEEDS.values())) + [OTHER_FEED]
    reports = _json_after(text, "window.CONSOLE_REPORTS")
    assert reports == list(MessageBuffer.REPORT_SECTIONS)
    assert set(reports) <= {s["section"] for s in stages}   # each report belongs to a stage


def test_theme_tokens_match_the_approved_values_in_css_and_figures():
    css = _read("console.css")
    figures = _read("figures.js")
    for theme, values in THEMES.items():
        block = re.search(rf'\[data-theme="{theme}"\]\s*\{{(.*?)\}}', css, re.S)
        assert block, theme
        declared = dict(re.findall(r"--([\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", block.group(1)))
        for token, value in zip(TOKENS, values.split(), strict=True):
            assert declared.get(token, "").upper() == value, (theme, token)
        for token, value in zip(("t-an", "t-re", "t-tr", "t-ri"), TEAMS[theme], strict=True):
            assert declared.get(token, "").upper() == value, (theme, token)
        palette = re.search(rf"{theme}\s*:\s*\{{(.*?)\}}", figures, re.S)
        assert palette, f"figures.js has no {theme} palette"
        hexes = dict(re.findall(r"'?([\w-]+)'?\s*:\s*'(#[0-9A-Fa-f]{6})'", palette.group(1)))
        for token, value in zip(TOKENS, values.split(), strict=True):
            assert hexes.get(token, "").upper() == value, ("figures", theme, token)
        for token, value in zip(("an", "re", "tr", "ri"), TEAMS[theme], strict=True):
            assert hexes.get(token, "").upper() == value, ("figures", theme, token)


def test_figures_define_the_run_monitor_drawings_and_no_external_assets():
    figures = _read("figures.js")
    assert "window.FIGURES" in figures
    for name in ("'process-map'", "'stage-timeline'"):
        assert name in figures
    for name in FILES:
        text = _read(name)
        assert "http://" not in text.replace("http://www.w3.org", "") and "https://" not in text, name
    assert "prefers-reduced-motion" in _read("console.css") and "prefers-reduced-motion" in figures
