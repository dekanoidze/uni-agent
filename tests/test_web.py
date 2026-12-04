import json
import threading
import urllib.request
from http.server import HTTPServer

from uniagent import agent, web


def _serve():
    server = HTTPServer((web.HOST, 0), web.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://{web.HOST}:{server.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url + "/api/run", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode("utf-8"))


def test_page_contains_menu_and_georgian_examples():
    server, url = _serve()
    try:
        with urllib.request.urlopen(url + "/") as r:
            html = r.read().decode("utf-8")
        assert r.headers["Content-Type"].startswith("text/html")
        assert "__MENU__" not in html and "__VERDICT__" not in html
        assert "პრეზიდენტობის" in html
    finally:
        server.shutdown()


def test_run_returns_agent_state_and_reports_errors(monkeypatch):
    calls = []

    def fake_run(text, mode=None):
        calls.append((text, mode))
        if text == "boom":
            raise RuntimeError("api down")
        return {"mode": "claim", "verified": True, "trace": [{"node": "guard"}], "text": text,
                "payload": {"refused": False, "verdict": "supported", "answer": "კი", "citations": []}}

    monkeypatch.setattr(agent, "run", fake_run)
    server, url = _serve()
    try:
        ok = _post(url, {"text": "პარლამენტი", "mode": "claim"})
        assert ok["payload"]["answer"] == "კი" and ok["verified"] is True
        assert set(ok) == {"mode", "verified", "payload", "trace"}
        assert _post(url, {"text": "boom", "mode": None}) == {"error": "RuntimeError: api down"}
        assert calls == [("პარლამენტი", "claim"), ("boom", None)]
    finally:
        server.shutdown()
