"""Local browser interface for the Constitution agent (same agent as the console).

Run: python -m uniagent.web      (or double-click run.bat)
Serves one page on http://127.0.0.1:8765 and opens it. Only this computer can reach it.
"""

from __future__ import annotations

import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from uniagent.cli import MENU, VERDICT_TEXT

HOST = "127.0.0.1"
PORT = int(os.getenv("UNIAGENT_PORT", "8765"))

PAGE = """<!doctype html>
<html lang="ka"><head><meta charset="utf-8">
<title>Georgian Constitution Assistant</title>
<style>
  body { font-family: "Segoe UI", "Noto Sans Georgian", "Sylfaen", sans-serif; max-width: 880px;
         margin: 2rem auto; padding: 0 1rem; color: #1d2433; background: #f6f7fb; line-height: 1.6; }
  h1 { font-size: 1.5rem; margin-bottom: .2rem; }
  .note { color: #667; font-size: .9rem; margin-top: 0; }
  .modes label { display: block; margin: .25rem 0; cursor: pointer; }
  .example { color: #667; font-size: .9rem; min-height: 1.4em; }
  textarea { width: 100%; box-sizing: border-box; font: inherit; font-size: 1.05rem; padding: .6rem;
             border: 1px solid #c8cdd8; border-radius: 6px; resize: vertical; }
  button { font: inherit; padding: .5rem 1.4rem; border: 0; border-radius: 6px; background: #2b59c3;
           color: #fff; cursor: pointer; }
  button:disabled { background: #9aa8c9; cursor: wait; }
  .row { display: flex; gap: 1rem; align-items: center; margin: .6rem 0 1.2rem; }
  .card { background: #fff; border: 1px solid #dde1ea; border-radius: 8px; padding: 1rem 1.2rem; }
  .meta { color: #556; font-size: .9rem; }
  .verdict { font-weight: 600; font-size: 1.1rem; margin: .6rem 0; }
  .refused { color: #a33; }
  .error { color: #a33; white-space: pre-wrap; }
  blockquote { margin: .3rem 0 .9rem; padding: .3rem .9rem; border-left: 3px solid #2b59c3; background: #f1f4fb; }
  pre { font-size: .8rem; white-space: pre-wrap; background: #f1f2f6; padding: .6rem; border-radius: 6px; }
</style></head>
<body>
<h1>Georgian Constitution Assistant</h1>
<p class="note">Study project, not legal advice. Text is sent to Google's Gemini API.</p>
<div class="modes" id="modes"></div>
<p class="example" id="example"></p>
<textarea id="text" rows="4" placeholder="Type here (Ctrl+Enter to send)"></textarea>
<div class="row">
  <button id="send">Send</button>
  <label><input type="checkbox" id="trace"> Show step trace</label>
  <span class="meta" id="status"></span>
</div>
<div id="out"></div>
<script>
const MENU = __MENU__, VERDICT = __VERDICT__;
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };

MENU.forEach((m, i) => {
  const label = el("label"), input = el("input");
  input.type = "radio"; input.name = "mode"; input.value = m.mode ?? ""; input.checked = i === 0;
  input.onchange = () => { $("example").textContent = m.example; };
  label.append(input, " " + m.title); $("modes").append(label);
});
$("example").textContent = MENU[0].example;

function render(s) {
  const p = s.payload, card = el("div", undefined, "card");
  card.append(el("div", `Mode: ${s.mode}    Checked by code: ${s.verified ? "yes" : "NO"}`, "meta"));
  if (p.refused) {
    card.append(el("h3", "No answer given", "refused"), el("p", p.refusal_reason || ""));
  } else {
    if (p.verdict) card.append(el("div", VERDICT[p.verdict] || p.verdict, "verdict"));
    card.append(el("h3", "Answer"));
    (p.answer || "").split("\\n").filter(t => t.trim()).forEach(t => card.append(el("p", t)));
    if (p.citations && p.citations.length) {
      card.append(el("h3", "Quotes from the Constitution (each verified word-for-word)"));
      p.citations.forEach(c => {
        card.append(el("div", `Article ${c.article_number}` + (c.paragraph ? `, paragraph ${c.paragraph}` : ""), "meta"),
                    el("blockquote", `«${c.quote}»`));
      });
    }
  }
  if ($("trace").checked) {
    card.append(el("h3", "Steps"),
      el("pre", s.trace.map(t => { const {node, ...rest} = t; return `${node.padEnd(9)} ${JSON.stringify(rest)}`; }).join("\\n")));
  }
  return card;
}

async function send() {
  const text = $("text").value.trim();
  if (!text) return;
  const mode = document.querySelector("input[name=mode]:checked").value || null;
  $("send").disabled = true; $("status").textContent = "Working... (can take up to a minute)";
  $("out").replaceChildren();
  try {
    const r = await fetch("/api/run", { method: "POST", headers: {"Content-Type": "application/json"},
                                        body: JSON.stringify({text, mode}) });
    const data = await r.json();
    $("out").append(data.error ? el("div", "Error: " + data.error, "card error") : render(data));
  } catch (e) {
    $("out").append(el("div", "Error: " + e, "card error"));
  } finally {
    $("send").disabled = false; $("status").textContent = "";
  }
}
$("send").onclick = send;
$("text").addEventListener("keydown", e => { if (e.key === "Enter" && e.ctrlKey) send(); });
</script>
</body></html>
"""


def _page() -> bytes:
    menu = [{"mode": mode, "title": title, "example": example} for mode, title, example in MENU.values()]
    html = (PAGE.replace("__MENU__", json.dumps(menu, ensure_ascii=False))
                .replace("__VERDICT__", json.dumps(VERDICT_TEXT, ensure_ascii=False)))
    return html.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path in ("/", "/index.html"):
            self._send(200, _page(), "text/html; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        if self.path != "/api/run":
            self._send(404, b"not found", "text/plain")
            return
        from uniagent import agent
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            state = agent.run(req["text"], req.get("mode"))
            result = {k: state[k] for k in ("mode", "verified", "payload", "trace")}
        except Exception as e:  # noqa: BLE001 - report to the page, keep the server alive
            result = {"error": f"{type(e).__name__}: {e}"}
        self._send(200, json.dumps(result, ensure_ascii=False, default=str).encode("utf-8"),
                   "application/json; charset=utf-8")

    def log_message(self, format: str, *args) -> None:  # noqa: A002 - keep the console quiet
        pass


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("Loading (first start takes ~20 seconds)...")
    from uniagent import agent  # noqa: F401 - load the index before the first request

    server = HTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Open {url} in your browser. Close this window to stop.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye.")


if __name__ == "__main__":
    main()
