"""The run console's static front end: ids, event kinds, stage table, theme tokens, packaging."""

import fnmatch
import importlib
import importlib.util
import json
import re
import shutil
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
FILES = ("index.html", "console.css", "console.js", "figures.js", "stages.js", "report-theme.css", "print.css", "print.js")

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


# Report token -> console token, per theme (report-theme.css restyles complete_report.html).
REPORT_TOKENS = {"paper": "bg", "ink": "ink", "muted": "muted", "rule": "line", "wash": "panel2",
                 "accent": "accent", "edge": "line"}
TEAR_SHEET_FIGURES = ("price-history", "quarterly-results", "price-references", "capital-structure",
                      "ev-by-debt", "valuation-history")


def _css_rules(css):
    """(selector list, body) for every rule, comments removed. No nested at-rules expected."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(sel.strip(), body) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


def test_report_theme_overrides_report_tokens_only():
    css = _read("report-theme.css")
    rules = _css_rules(css)
    assert rules, "report-theme.css has no rules"
    assert "@" not in re.sub(r"/\*.*?\*/", "", css, flags=re.S), "no at-rules: everything stays scoped"
    for selectors, _body in rules:
        for selector in selectors.split(","):
            assert selector.strip().startswith("body.run-console"), f"unscoped selector {selector.strip()!r}"
    for theme, values in THEMES.items():
        approved = dict(zip(TOKENS, values.split(), strict=True))
        body = next((b for s, b in rules if s == f'body.run-console[data-theme="{theme}"]'), None)
        assert body, f"no token block for the {theme} theme"
        declared = dict(re.findall(r"--([\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", body))
        for report_token, console_token in REPORT_TOKENS.items():
            assert declared.get(report_token, "").upper() == approved[console_token], (theme, report_token)


def _renderer_keys(script, table):
    match = re.search(rf"const {table} = \{{(.*?)\}};", script, re.S)
    assert match, f"console.js has no {table} table"
    return set(re.findall(r"^\s*(\w+)\s*:", match.group(1), re.M))


def test_every_data_block_has_a_renderer(tmp_path):
    from cli.console.report_data import build_console_data

    state = json.loads((ROOT / "tests" / "fixtures" / "console_final_state.json").read_text())
    state.pop("document_followups", None)
    data = build_console_data(state, tmp_path, None)
    script = _read("console.js")
    for section, table in (("tear_sheet", "SHEET_PANELS"), ("research_note", "NOTE_PANELS"),
                           ("audit_record", "RECORD_PANELS")):
        blocks = set(data[section]) - {"status"}
        assert blocks, section
        assert blocks == _renderer_keys(script, table), section
    # Every block can be unavailable; the panel says so in place, with the reason.
    assert "Unavailable for this run" in script
    assert "openReportAt" in script and re.search(r"window\.RunConsole\s*=\s*\{[^}]*openReportAt", script, re.S)
    # Report text is written as text, never parsed as markup.
    for name in ("console.js", "figures.js"):
        assert "innerHTML" not in _read(name) and "insertAdjacentHTML" not in _read(name), name
    figures = _read("figures.js")
    for name in TEAR_SHEET_FIGURES:
        assert f"'{name}'" in figures, f"figures.js has no {name} figure"
        assert re.search(rf"F\['{name}'\]|figure\('{name}'", script), f"the tear sheet does not draw {name} through FIGURES"


# ---- Task 9: Download PDF -------------------------------------------------------

ALL_FIGURES = ("process-map", "stage-timeline") + TEAR_SHEET_FIGURES


def _all_rules(css):
    """(selector, body) for every innermost rule, including rules inside @media blocks."""
    out = []
    for selectors, body in _css_rules(css):
        for selector in selectors.split(","):
            out.append((" ".join(selector.split()), body))
    return out


def _has(css, selector, prop, value):
    """True when some rule names `selector` and declares `prop: value`."""
    pattern = re.compile(rf"(^|;|\s){re.escape(prop)}\s*:\s*{re.escape(value)}\s*(;|$|!)", re.M)
    return any(sel == selector and pattern.search(body) for sel, body in _all_rules(css))


def test_every_figure_prints_as_one_image():
    figures = _read("figures.js")
    script = _read("print.js")
    console = _read("console.js")
    for name in ALL_FIGURES:
        assert f"'{name}'" in figures, name
        # Every figure the console draws for print is marked, so print.js can find it.
        assert re.search(rf"figure\('{name}'|F\['{name}'\]", console), name
    assert "'data-figure'" in console
    assert "querySelectorAll('[data-figure]')" in script
    assert "XMLSerializer" in script and "image/svg+xml" in script
    assert "createElement('img')" in script and "createElement('figure')" in script
    # CSS variables resolve to literal colors, so the image needs nothing from the page.
    assert "getComputedStyle" in script and "var(" in script


def test_print_css_keeps_modules_whole():
    css = _read("print.css")
    for selector in (".rc-p", ".rc-kpis", ".rc-band", ".rc-print-fig", ".rc-kv", ".rc-row2", ".rc-row6",
                     ".rc-committee", ".rc-t tr", ".rc-print-cover", ".rc-review", "tr"):
        assert _has(css, selector, "break-inside", "avoid"), selector
    assert _has(css, ".rc-print-tab", "break-before", "page")
    assert _has(css, ".rc-print-tab > h1", "break-after", "avoid")
    assert _has(css, "thead", "display", "table-header-group")
    assert _has(css, ".rc-print-full", "break-before", "page")
    assert _has(css, ".rc-report main h2", "break-before", "page")
    assert _has(css, ".rc-report h2", "break-after", "avoid")
    assert _has(css, ".rc-report p", "orphans", "3") and _has(css, ".rc-report p", "widows", "3")
    # US Letter, 12 mm margins, a named landscape page for the wide tabs.
    assert _has(css, "@page", "size", "letter") and _has(css, "@page", "margin", "12mm")
    assert _has(css, "@page wide", "size", "letter landscape")
    assert _has(css, ".rc-print-run", "page", "wide") and _has(css, ".rc-print-sheet", "page", "wide")
    assert _has(css, ".rc-print-fig img", "max-width", "100%")
    assert _has(css, ".rc-print-fig img", "max-height", "230mm")
    assert _has(css, ".rc-print-wide .rc-print-fig img", "max-height", "180mm")
    # Chrome hidden in print: header, footer, buttons that only work on screen.
    assert "rc-header" in css and "rc-footer" in css and "animation: none" in css


def test_print_order_and_light_theme():
    script = _read("print.js")
    match = re.search(r"PRINT_TABS\s*=\s*\[([^\]]*)\]", script)
    assert match, "print.js has no PRINT_TABS"
    assert re.findall(r"'(\w+)'", match.group(1)) == ["run", "sheet", "note", "record", "full"]
    assert "renderTab(tab, 'light')" in script
    assert "data-theme', 'light'" in script
    assert re.search(r"window\.RunConsole\s*=\s*\{[^}]*renderTab", _read("console.js"), re.S)
    # Full report: fetched, parsed off-page, scripts and handlers removed, imported as nodes.
    assert "/report/complete_report.html" in script and "DOMParser" in script and "importNode" in script
    assert "script" in script and "unsafeAttribute" in script and "u0000- " in script
    assert "window.print()" in script and "afterprint" in script and "document.title" in script
    assert "buildPrintDocument" in script
    assert "get('print')" in script
    for name in ("print.js", "console.js", "figures.js"):
        assert "innerHTML" not in _read(name) and "insertAdjacentHTML" not in _read(name), name


def test_download_button_disabled_until_report_ready():
    class Buttons(HTMLParser):
        def __init__(self):
            super().__init__()
            self.found = None

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "button" and attrs.get("id") == "download-pdf":
                self.found = attrs

    page = Buttons()
    page.feed(_read("index.html"))
    assert page.found is not None, "no Download PDF button"
    assert "disabled" in page.found, "the button must start disabled"
    assert "Download PDF" in _read("index.html")
    assert "/static/print.js" in _read("index.html") and "/static/print.css" in _read("index.html")
    assert re.search(r"\$\('download-pdf'\)\.disabled\s*=", _read("console.js"))
    # The embedded report's own buttons are hidden inside the console.
    theme = _read("report-theme.css")
    assert re.search(r"body\.run-console \.copy-all,\s*body\.run-console \.download-pdf\s*\{\s*display:\s*none", theme)


_SANITIZER_PROBE = r"""
const fs = require('fs');
global.window = {};
global.location = { search: '' };
global.document = { readyState: 'complete', getElementById: () => null };
eval(fs.readFileSync(process.argv[1], 'utf8'));
const P = window.RunConsolePrint;

// A minimal element tree standing in for the DOMParser result (attribute
// values already entity-decoded, as the parser would give them).
function el(tag, attrs, children, cls) {
  const node = { tagName: tag, cls: cls || [], children: [], parent: null,
    attributes: Object.entries(attrs || {}).map(([name, value]) => ({ name, value })) };
  node.removeAttribute = (n) => { node.attributes = node.attributes.filter((a) => a.name !== n); };
  node.remove = () => { if (node.parent) node.parent.children = node.parent.children.filter((c) => c !== node); };
  node.getAttribute = (n) => { const a = node.attributes.find((x) => x.name === n); return a ? a.value : null; };
  const all = () => node.children.flatMap((c) => [c, ...c.all()]);
  node.all = all;
  node.querySelectorAll = (sel) => {
    if (sel === '*') return all();
    const parts = sel.split(',').map((s) => s.trim());
    return all().filter((n) => parts.some((p) => p.startsWith('.') ? n.cls.includes(p.slice(1)) : n.tagName === p));
  };
  for (const c of children || []) { c.parent = node; node.children.push(c); }
  return node;
}
const page = el('div', {}, [
  el('script', {}, []),
  el('div', {}, [el('button', { class: 'download-pdf' })], ['actions']),
  el('p', { onclick: 'steal()', OnMouseOver: 'x()', id: 'keep' }),
  el('a', { href: 'java\tscript:alert(1)' }),
  el('a', { href: '\u0001javascript:alert(1)' }),
  el('a', { href: ' JaVa\nScRiPt:alert(1)' }),
  el('a', { href: 'data:text/html,<script>alert(1)</script>' }),
  el('a', { 'xlink:href': 'vbs\rcript:x' }),
  el('a', { href: '#s2' }),
  el('a', { href: 'https://example.com/filing' }),
  el('img', { src: 'ht\ttps://evil.example/beacon' }),
  el('img', { src: '/\t/evil.example/beacon' }),
  el('form', { action: '/x' }),
  el('div', { style: 'background: u\trl(https://evil.example)' }),
  el('iframe', { srcdoc: '<script>x</script>' })
]);
P.clean(page);
const left = page.all();
const out = {
  tags: left.map((n) => n.tagName),
  attrs: left.map((n) => n.attributes.map((a) => a.name + '=' + a.value))
};
console.log(JSON.stringify(out));
"""


def test_report_sanitizer_neutralizes_hostile_markup():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed; the sanitizer is not executed")
    result = subprocess.run([node, "-e", _SANITIZER_PROBE, str(STATIC / "print.js")],
                            capture_output=True, text=True, check=True, timeout=30)
    out = json.loads(result.stdout.strip().splitlines()[-1])
    assert "script" not in out["tags"] and "iframe" not in out["tags"] and "form" not in out["tags"]
    assert "button" not in out["tags"]                     # the report's own Download PDF / Copy All
    flat = [a for attrs in out["attrs"] for a in attrs]
    assert not any(a.lower().startswith("on") for a in flat), flat
    assert not any("script:" in a.lower().replace("\t", "").replace("\n", "").replace("\r", "")
                   or "data:" in a or "evil" in a for a in flat), flat
    assert "id=keep" in flat and "href=#s2" in flat and "href=https://example.com/filing" in flat


def test_selected_stage_text_and_failure_banner_are_wired():
    page, script = _read("index.html"), _read("console.js")
    assert 'id="sel-text"' in page and 'aria-live="off"' in page   # long text is not read out on each turn
    assert 'id="fail-banner"' in page and 'role="alert"' in page
    assert "state.stageText[spec.id]" in script and "model text, unvalidated" in script
    assert "(truncated; full text in the Full report)" in script
    assert "state.run.status === 'failed'" in script and "The terminal that started it has the details" in script


def test_print_waits_for_the_event_replay_and_tall_record_tables_may_split():
    js = _read("console.js")
    # Without a run event the PDF waits until the saved event stream has closed.
    assert "state.run ? TERMINAL.includes(state.run.status) : state.connection === 'closed'" in js
    # Converted check, finding and filing tables let their panel run across pages.
    printer = _read("print.js")
    assert "head.closest('.rc-p')" in printer and "classList.add('rc-print-split')" in printer
