import threading
import urllib.error
import urllib.request
from datetime import datetime
from http.server import ThreadingHTTPServer

from civicbridge_agentbench import web


def _multipart(fields, photo=None):
    b = "XyZb0und"
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()]
    body = "".join(parts).encode()
    if photo:
        body += (f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="p.png"\r\n'
                 "Content-Type: image/png\r\n\r\n").encode() + photo + b"\r\n"
    return body + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def test_submit_with_photo_then_desk(tmp_path):
    store = web.Store(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.handler(store, "k1", web.R.load()))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        assert "Report a problem" in urllib.request.urlopen(base + "/").read().decode()
        body, ctype = _multipart({"text": "Gali mein paani ka pipe phat gaya hai, call 0300 1234567", "lat": "",
                                  "lon": ""}, b"\x89PNG\r\n\x1a\nfake")
        req = urllib.request.Request(base + "/submit", data=body, headers={"Content-Type": ctype})
        page = urllib.request.urlopen(req).read().decode()
        assert "Received" in page and "SR-" in page
        rec = store.all()[0]
        assert rec["department"] == "water" and "[phone]" in rec["text"] and rec["photo"].endswith(".png")
        try:
            urllib.request.urlopen(base + "/desk")
            raise AssertionError("desk without key must be refused")
        except urllib.error.HTTPError as e:
            assert e.code == 403
        day = rec["received"][:10]
        d = urllib.request.urlopen(base + f"/desk?key=k1&day={day}").read().decode()
        assert rec["ref"] in d and "photo" in d
        assert urllib.request.urlopen(base + f"/photo/{rec['photo']}?key=k1").read().startswith(b"\x89PNG")
    finally:
        srv.shutdown()


def test_desk_urgent_first():
    now = datetime.now().isoformat(timespec="minutes")
    base = {"received": now, "language": "en", "expected_by": "x", "location": {}}
    recs = [{**base, "ref": "SR-A", "department": "waste", "urgent": False, "text": "bin not collected"},
            {**base, "ref": "SR-B", "department": "water", "urgent": True, "text": "flooding in the lane"}]
    page = web.desk(recs, "k").decode()
    assert page.index("flooding in the lane") < page.index("bin not collected")
