import http.client
import json
import socket
import urllib.request

import pytest

from cli.console import PRODUCT_NAME
from cli.console.events import EventLog
from cli.console.server import ConsoleServer

_REAL_CONNECT = socket.socket.connect
_REAL_GETADDRINFO = socket.getaddrinfo


@pytest.fixture(autouse=True)
def _allow_loopback(_no_network, monkeypatch):
    """The suite blocks sockets; these tests talk only to the server on 127.0.0.1."""
    def connect(self, address):
        if not (isinstance(address, tuple) and address[0] == "127.0.0.1"):
            raise OSError(f"test tried to reach the network: {address}")
        return _REAL_CONNECT(self, address)

    def getaddrinfo(host, *args, **kwargs):
        if host != "127.0.0.1":
            raise OSError(f"test tried to reach the network: {host}")
        return _REAL_GETADDRINFO(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


@pytest.fixture
def served(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<html>console</html>", encoding="utf-8")
    (static / "app.js").write_text("var x = 1;", encoding="utf-8")
    log = EventLog()
    server = ConsoleServer(log, static)
    url = server.start()
    yield server, log, url, tmp_path
    server.stop()


def _conn(url):
    host, port = url.removeprefix("http://").rstrip("/").split(":")
    return http.client.HTTPConnection(host, int(port), timeout=5)


def _get(url, path, headers=None):
    c = _conn(url)
    c.request("GET", path, headers=headers or {})
    r = c.getresponse()
    body = r.read()
    c.close()
    return r, body


def test_index_and_static_served(served):
    _, _, url, _ = served
    r, body = _get(url, "/")
    assert r.status == 200 and b"console" in body
    assert r.getheader("Content-Type").startswith("text/html")
    assert r.getheader("Cache-Control") == "no-store"
    r, body = _get(url, "/static/app.js")
    assert r.status == 200 and body == b"var x = 1;"
    assert "javascript" in r.getheader("Content-Type")
    assert _get(url, "/static/missing.js")[0].status == 404
    assert _get(url, "/static/%2e%2e/index.html")[0].status in (404,)
    assert url.startswith("http://127.0.0.1:")


def test_api_state(served):
    _, log, url, _ = served
    log.append("a", {})
    r, body = _get(url, "/api/state")
    assert json.loads(body) == {"product": PRODUCT_NAME, "events_after": 1}


def _read_events(url, path, headers, n):
    c = _conn(url)
    c.request("GET", path, headers=headers)
    r = c.getresponse()
    assert r.getheader("Content-Type").startswith("text/event-stream")
    ids = []
    while len(ids) < n:
        line = r.fp.readline().decode()
        if line.startswith("id:"):
            ids.append(int(line[3:]))
        elif line.startswith("data:"):
            json.loads(line[5:])
    c.close()
    return ids


def test_events_stream_delivers_appended_events_in_order(served):
    _, log, url, _ = served
    log.append("a", {"n": 1})
    log.append("b", {"n": 2})
    c = _conn(url)
    c.request("GET", "/events")
    r = c.getresponse()
    seen = []
    while len(seen) < 3:
        if len(seen) == 2:
            log.append("c", {"n": 3})
        line = r.fp.readline().decode()
        if line.startswith("id:"):
            seen.append(int(line[3:]))
    c.close()
    assert seen == [1, 2, 3]


def test_events_replay_from_last_event_id(served):
    _, log, url, _ = served
    for i in range(4):
        log.append("k", {"i": i})
    assert _read_events(url, "/events", {"Last-Event-ID": "2"}, 2) == [3, 4]
    assert _read_events(url, "/events?after=3", {}, 1) == [4]


def test_closed_log_ends_stream(served):
    _, log, url, _ = served
    log.append("a", {})
    log.close()
    c = _conn(url)
    c.request("GET", "/events")
    r = c.getresponse()
    body = r.read()  # returns only if the server ends the response
    assert b"id: 1" in body


def test_report_404_until_report_dir_set(served):
    server, _, url, tmp_path = served
    assert _get(url, "/report/a.md")[0].status == 404
    rd = tmp_path / "report"
    rd.mkdir()
    (rd / "a.md").write_text("# hi", encoding="utf-8")
    server.set_report_dir(rd)
    r, body = _get(url, "/report/a.md")
    assert r.status == 200 and body == b"# hi"
    assert r.getheader("Content-Type").startswith("text/markdown")
    assert _get(url, "/report/nope.md")[0].status == 404


def test_report_path_outside_folder_is_404(served):
    server, _, url, tmp_path = served
    rd = tmp_path / "report"
    rd.mkdir()
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    server.set_report_dir(rd)
    for path in ("/report/../secret.txt", "/report/%2e%2e/secret.txt",
                 "/report/%2E%2E%2Fsecret.txt", "/report/..%2fsecret.txt"):
        r, body = _get(url, path)
        assert r.status == 404 and b"secret" not in body, path


def test_report_symlink_escape_is_404(served):
    server, _, url, tmp_path = served
    rd = tmp_path / "report"
    rd.mkdir()
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    (rd / "link.txt").symlink_to(tmp_path / "secret.txt")
    server.set_report_dir(rd)
    assert _get(url, "/report/link.txt")[0].status == 404


def test_wrong_host_is_403(served):
    _, _, url, _ = served
    for bad in ("evil.example.com", "127.0.0.1:1", "localhost", "evil.com:80"):
        r, _ = _get(url, "/api/state", {"Host": bad})
        assert r.status == 403, bad
    port = url.rstrip("/").rsplit(":", 1)[1]
    r, _ = _get(url, "/api/state", {"Host": f"localhost:{port}"})
    assert r.status == 200
    r, _ = _get(url, "/events", {"Host": "evil.com"})
    assert r.status == 403


def test_urllib_roundtrip(served):
    _, _, url, _ = served
    with urllib.request.urlopen(url + "api/state", timeout=5) as r:
        assert r.status == 200


def test_every_response_says_nosniff(served):
    _, _, url, _ = served
    for path, headers, status in (("/", None, 200), ("/static/app.js", None, 200),
                                  ("/missing", None, 404), ("/", {"Host": "evil.example"}, 403)):
        r, _ = _get(url, path, headers)
        assert r.status == status
        assert r.getheader("X-Content-Type-Options") == "nosniff"
    c = _conn(url)
    c.request("POST", "/")
    r = c.getresponse()
    r.read()
    c.close()
    assert r.status == 501 and r.getheader("X-Content-Type-Options") == "nosniff"


def test_stream_survives_an_event_value_json_cannot_encode(served):
    import datetime

    _, log, url, _ = served
    log.append("tool", {"args": {"when": datetime.date(2026, 11, 13)}})
    log.append("stats", {"llm_calls": 1})
    log.close()
    c = _conn(url)
    c.request("GET", "/events")
    r = c.getresponse()
    assert r.getheader("X-Content-Type-Options") == "nosniff"
    body = r.read().decode()
    c.close()
    datas = [json.loads(line[len("data: "):]) for line in body.splitlines() if line.startswith("data: ")]
    assert [d["kind"] for d in datas] == ["tool", "stats"]
    assert datas[0]["data"]["args"]["when"] == "2026-11-13"
