"""A citizen form and a call-centre desk on one small local server.

    python -m civicbridge_agentbench.cli route serve                 # http://127.0.0.1:8795
    python -m civicbridge_agentbench.cli route serve --lan           # also from phones on the same Wi-Fi

Citizen form: write the problem in English, Roman Urdu or Urdu, add a photo (a pothole, rubbish, a leak) and the
location if you like; the page shows the reference number, the department and the expected date. Phone numbers,
emails and CNIC numbers are masked before anything is stored.

Desk (/desk?key=...): today's requests for call-centre staff, urgent first, by department, with search, photos and
possible duplicates. The desk link carries a private key printed in the terminal.
"""

from __future__ import annotations

import email.parser
import email.policy
import html
import json
import secrets
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional

from . import routing as R

IMAGE = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
STYLE = """body{font-family:system-ui,sans-serif;margin:0;font-size:18px;color:#111}main{max-width:760px;margin:auto;
padding:16px}h1{color:#1F5AA6}textarea,input{width:100%;font-size:18px;padding:10px;box-sizing:border-box}
button{font-size:19px;padding:14px 20px;border:0;border-radius:10px;background:#1F5AA6;color:#fff;margin-top:10px}
.ok{background:#eaf6ea;border-left:8px solid #5BAE5B;padding:14px}.c{background:#f7f8fb;border-left:8px solid #F2B705;
border-radius:10px;padding:10px;margin:10px 0}.c.u{border-color:#D62828}.s{color:#666;font-size:15px}img{max-width:100%}"""


def _page(title: str, body: str) -> bytes:
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            f"initial-scale=1'><title>{html.escape(title)}</title><style>{STYLE}</style></head><body><main>{body}"
            "</main></body></html>").encode()


FORM = """<h1>Report a problem</h1><p>Paani, kachra, sarak, bijli, ghar... Write it in any language you use.</p>
<form method="post" action="/submit" enctype="multipart/form-data">
<textarea name="text" rows="5" required placeholder="What is the problem, and where?"></textarea>
<p>Photo (optional)</p><input type="file" name="photo" accept="image/*" capture="environment">
<input type="hidden" name="lat" id="lat"><input type="hidden" name="lon" id="lon">
<p><label><input type="checkbox" id="g" style="width:auto"> Add my location</label></p>
<button>Send</button></form><p class="s">Your phone number, email and CNIC are hidden before the request is stored.</p>
<script>document.getElementById('g').onchange=function(){if(this.checked&&navigator.geolocation){
navigator.geolocation.getCurrentPosition(p=>{lat.value=p.coords.latitude;lon.value=p.coords.longitude})}}</script>"""


def parse_form(body: bytes, ctype: str) -> Dict[str, object]:
    """Multipart form fields: text values as str, files as (content type, bytes)."""
    msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
        f"Content-Type: {ctype}\r\n\r\n".encode() + body)
    out: Dict[str, object] = {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        if part.get_filename():
            data = part.get_payload(decode=True) or b""
            if data:
                out[name] = (part.get_content_type(), data)
        else:
            out[name] = (part.get_payload(decode=True) or b"").decode("utf-8", "replace").strip()
    return out


class Store:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        (self.folder / "photos").mkdir(parents=True, exist_ok=True)
        self.log = self.folder / "requests.jsonl"

    def add(self, recs: List[dict], photo: Optional[tuple]) -> None:
        name = ""
        if photo and photo[0] in IMAGE and len(photo[1]) <= 8_000_000:
            name = f"{recs[0]['ref']}{IMAGE[photo[0]]}"
            (self.folder / "photos" / name).write_bytes(photo[1])
        with self.log.open("a", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps({**r, "photo": name}, ensure_ascii=False) + "\n")

    def all(self) -> List[dict]:
        if not self.log.exists():
            return []
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines() if x.strip()]


def desk(recs: List[dict], key: str, day: str = "") -> bytes:
    day = day or datetime.now().date().isoformat()
    today = [r for r in recs if r["received"].startswith(day)]
    today.sort(key=lambda r: (not r["urgent"], r["department"], r["received"]))
    dup = {ref for group in R.duplicates(today) for ref in group}
    cards = []
    for r in today:
        photo = (f"<a href='/photo/{urllib.parse.quote(r['photo'])}?key={key}' target='_blank'>photo</a> · "
                 if r.get("photo") else "")
        cards.append(f"<div class='c{' u' if r['urgent'] else ''}'><b>{html.escape(r['department'])}</b>"
                     f"{' · <b>URGENT</b>' if r['urgent'] else ''} · {html.escape(r['ref'])}"
                     f"{' · possible duplicate' if r['ref'] in dup else ''}<br>{html.escape(r['text'])}<br>"
                     f"<span class='s'>{photo}{html.escape(r['language'])} · by {html.escape(r['expected_by'])}"
                     f"{' · asks: ' + html.escape(r['ask']) if r.get('ask') else ''}</span></div>")
    body = (f"<h1>Requests on {html.escape(day)} ({len(today)})</h1><input placeholder='Search' oninput=\""
            "document.querySelectorAll('.c').forEach(c=>c.style.display=c.innerText.toLowerCase().includes("
            f"this.value.toLowerCase())?'':'none')\">{''.join(cards) or '<p>No requests yet today.</p>'}")
    return _page("Desk", body)


def handler(store: Store, key: str, cfg: dict):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/":
                return self._send(200, _page("Report a problem", FORM))
            if (q.get("key") or [""])[0] != key:
                return self._send(403, b"Forbidden", "text/plain")
            if u.path == "/desk":
                return self._send(200, desk(store.all(), key, (q.get("day") or [""])[0]))
            if u.path.startswith("/photo/"):
                name = Path(urllib.parse.unquote(u.path[7:])).name
                f = store.folder / "photos" / name
                if f.exists():
                    ext = f.suffix.lower()
                    return self._send(200, f.read_bytes(), {".png": "image/png", ".webp": "image/webp"}.get(
                        ext, "image/jpeg"))
            return self._send(404, b"Not found", "text/plain")

        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != "/submit":
                return self._send(404, b"Not found", "text/plain")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 10_000_000:
                return self._send(413, b"Too large", "text/plain")
            form = parse_form(self.rfile.read(n), self.headers.get("Content-Type", ""))
            text = str(form.get("text") or "").strip()[:2000]
            if not text:
                return self._send(400, _page("Report a problem", "<p>Please write what the problem is.</p>" + FORM))

            def num(k):
                try:
                    return float(form.get(k) or "")
                except ValueError:
                    return None
            recs = R.intake(text, lat=num("lat"), lon=num("lon"), cfg=cfg)
            photo = form.get("photo") if isinstance(form.get("photo"), tuple) else None
            store.add(recs, photo)
            items = "".join(f"<li><b>{html.escape(r['ref'])}</b>: {html.escape(r['department'])}, expected by "
                            f"{html.escape(r['expected_by'])}{' (urgent)' if r['urgent'] else ''}"
                            + (f"<br>{html.escape(r['ask'])}" if r.get("ask") else "") + "</li>" for r in recs)
            return self._send(200, _page("Thank you", f"<div class='ok'><h1>Received</h1><ul>{items}</ul>"
                                                      "<p>Keep the reference number.</p></div><p><a href='/'>Report "
                                                      "another problem</a></p>"))
    return H


def serve(folder: Path, port: int = 8795, lan: bool = False, cfg: Optional[dict] = None, key: str = "") -> None:
    key = key or secrets.token_urlsafe(12)
    srv = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), handler(Store(folder), key, cfg or R.load()))
    print(f"citizen form: http://127.0.0.1:{port}/\ndesk:         http://127.0.0.1:{port}/desk?key={key}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
