"""Local web server for the stylist front end.

Usage: .venv/bin/python stylist/server.py [--port 8000]
Then open http://localhost:8000

Serves web/ and the closet photos, and runs the agent on POST /api/style,
streaming progress back as server-sent events. Listens on localhost only:
your Claude API sign-in stays on this machine.
"""
import argparse
import json
import mimetypes
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import my_closet  # noqa: E402
import stylist  # noqa: E402
import anthropic  # noqa: E402

ROOT = stylist.ROOT
WEB = os.path.join(ROOT, "web")
# only these folders are served, and only these file types
STATIC = {"web": WEB, "closet": os.path.join(ROOT, "closet"), "outfits": os.path.join(ROOT, "outfits"),
          "my_closet": os.path.join(ROOT, "my_closet")}  # catalog.json is never served: .json isn't in TYPES
TYPES = {".html", ".css", ".js", ".jpg", ".jpeg", ".png", ".svg", ".ico", ".webp"}


class Handler(BaseHTTPRequestHandler):
    server_version = "Fitcast/1.0"

    def log_message(self, fmt, *args):  # quieter console
        if not self.path.startswith(("/closet/", "/web/", "/my_closet/")):
            sys.stderr.write(f"  {self.command} {self.path.split('?')[0]}\n")

    # ---------- helpers ----------
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _file(self, path: str):
        ext = os.path.splitext(path)[1].lower()
        if ext not in TYPES or not os.path.isfile(path):
            return self._json(404, {"error": "not found"})
        with open(path, "rb") as f:
            body = f.read()
        self._send(200, body, mimetypes.guess_type(path)[0] or "application/octet-stream")

    # ---------- routes ----------
    def do_GET(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        if path in ("/", "/index.html"):
            return self._file(os.path.join(WEB, "index.html"))
        if path == "/api/closet":  # the closet the stylist will use right now
            try:
                want = parse_qs(url.query).get("source", ["auto"])[0]
                source, catalog = stylist.load_catalog(want if want in ("auto", "mine", "demo") else "auto")
            except stylist.StylistError as e:
                return self._json(500, {"error": str(e)})
            return self._json(200, {"source": source, "mine_count": len(my_closet.load()),
                                    "pieces": [{"id": k, "name": v["name"], "image": v["file"], "category": v["category"]}
                                               for k, v in sorted(catalog.items())]})
        if path == "/api/my-closet":
            cat = my_closet.load()
            pieces = sorted((my_closet.public(k, v) for k, v in cat.items()), key=lambda p: p.get("added", ""), reverse=True)
            return self._json(200, {"pieces": pieces, "coverage": my_closet.coverage(cat),
                                    "categories": my_closet.CATEGORIES})
        top, _, rest = path.lstrip("/").partition("/")
        if top in STATIC and rest:
            base = os.path.realpath(STATIC[top])
            full = os.path.realpath(os.path.join(base, rest))
            if full.startswith(base + os.sep):  # no escaping the folder with ../
                return self._file(full)
        return self._json(404, {"error": "not found"})

    def _piece_id(self, path: str):
        pid = path[len("/api/my-closet/"):]
        return pid if pid.startswith("my_") and pid[3:].isalnum() else None

    def do_DELETE(self):
        path = urlparse(self.path).path
        pid = self._piece_id(path) if path.startswith("/api/my-closet/") else None
        if not pid:
            return self._json(404, {"error": "not found"})
        try:
            my_closet.delete(pid)
        except KeyError:
            return self._json(404, {"error": "That piece isn't in your closet."})
        return self._json(200, {"ok": True})

    def _upload(self):
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= my_closet.MAX_UPLOAD:
            return self._json(400, {"error": "Send one photo, up to 25 MB."})
        raw = self.rfile.read(length)
        try:
            return self._json(200, my_closet.add_photo(raw))
        except ValueError as e:
            return self._json(400, {"error": str(e)})
        except anthropic.AuthenticationError:
            return self._json(500, {"error": "Not signed in to the Claude API. Run `ant auth login` or set ANTHROPIC_API_KEY."})
        except anthropic.RateLimitError:
            return self._json(429, {"error": "Claude is busy (rate limited). This photo will need another try in a minute."})
        except anthropic.APIConnectionError:
            return self._json(502, {"error": "Couldn't reach the Claude API. Check your internet connection."})
        except Exception as e:
            return self._json(500, {"error": f"Couldn't add this photo: {type(e).__name__}: {e}"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/my-closet/upload":
            return self._upload()
        if path.startswith("/api/my-closet/"):
            pid = self._piece_id(path)
            try:
                length = int(self.headers.get("Content-Length", 0))
                changes = json.loads(self.rfile.read(min(length, 10_000)) or b"{}")
                return self._json(200, my_closet.update(pid, changes)) if pid else self._json(404, {"error": "not found"})
            except KeyError:
                return self._json(404, {"error": "That piece isn't in your closet."})
            except (ValueError, json.JSONDecodeError) as e:
                return self._json(400, {"error": str(e) or "Bad request."})
        if path != "/api/style":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(min(length, 100_000)) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "Request body must be JSON."})
        previous, change = None, str(body.get("change") or "").strip()[:300]
        if body.get("previous"):  # a follow-up: the brief comes from the saved looks
            if not change:
                return self._json(400, {"error": "Tell me what to change."})
            try:
                previous = stylist.load_record(str(body["previous"]))
            except stylist.StylistError as e:
                return self._json(404, {"error": str(e)})
            asked = previous["request"]
            body = {**asked, "date": previous["date"], "closet": previous["closet"]}
        occasion = str(body.get("occasion", "")).strip()[:300]
        if not occasion:
            return self._json(400, {"error": "Tell me the occasion first."})
        try:
            n = max(1, min(4, int(body.get("outfits", 3))))
        except (TypeError, ValueError):
            n = 3

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        lock = threading.Lock()
        presented = []  # the stylist presents again after fixing problems

        def emit(event: str, data):
            with lock:
                self.wfile.write(f"event: {event}\ndata: {json.dumps(data)}\n\n".encode())
                self.wfile.flush()

        closet = body.get("closet") if body.get("closet") in ("auto", "mine", "demo") else "auto"
        catalog = {}
        try:
            _, catalog = stylist.load_catalog(closet)
        except stylist.StylistError as e:
            return emit("error", {"message": str(e)})

        def on_step(name, inp):
            if name == "get_weather":
                emit("step", {"kind": "weather", "location": inp.get("location", "")})
            elif name == "view_items":
                items = [{"id": i, "name": catalog[i]["name"], "image": catalog[i]["file"]}
                         for i in inp.get("item_ids", []) if i in catalog]
                emit("step", {"kind": "look", "items": items})
            elif name == "present_outfits":
                emit("step", {"kind": "fix" if presented else "final"})
                presented.append(True)

        try:
            emit("step", {"kind": "start", "change": change})
            record = stylist.recommend(
                occasion=occasion,
                location=str(body.get("location") or "New York, NY")[:100],
                when=str(body.get("date") or "today")[:20],
                time=str(body.get("time") or "")[:60],
                notes=str(body.get("notes") or "")[:500],
                n_outfits=n,
                on_step=on_step,
                closet=closet,
                previous=previous,
                change=change,
            )
            emit("result", record)
        except stylist.StylistError as e:
            emit("error", {"message": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser went away
        except Exception as e:  # keep the server alive, show the person something useful
            try:
                emit("error", {"message": f"Something broke: {type(e).__name__}: {e}"})
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"fitcast is live → http://localhost:{args.port}   (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye ✦")


if __name__ == "__main__":
    main()
