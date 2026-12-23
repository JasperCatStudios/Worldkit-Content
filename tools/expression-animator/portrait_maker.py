"""The moving portrait on a page with buttons: see every face blink and talk, mend what is wrong, and take the file.

  python portrait_maker.py FOLDER

The folder may hold one character or many (Felix-Happy.png, Dimitri-Sad.png): then the page has a list of them.

The page is served by this program on this computer only, and everything stays in FOLDER. Choices are kept in FOLDER/portrait.json.
"""
import argparse, http.server, json, os, secrets, subprocess, sys, threading, webbrowser
from pathlib import Path

import group
import worldkit

HERE = Path(__file__).parent


class Maker:
    def __init__(self, folder):
        self.folder = folder
        self.lock = threading.Lock()
        self.eyes = None

    def cast(self):
        """Read afresh each time, so pictures may be added while the page is open."""
        return group.many(self.folder) or ({}, [])

    def list(self):
        cast, left = self.cast()
        return {"cast": [{"name": n, "faces": list(one["faces"]), "notes": one["notes"], "made": worldkit.made(self.folder, n, one)} for n, one in cast.items()],
                "left": [{"file": f, "why": why} for f, why in left], "folder": str(self.folder)}

    def choices(self, who=None):
        return {"talk": True, "match": True, "quiet": [], "whole": [], "faces": {}, **worldkit.choices_of(self.folder, who)}

    def save(self, new, who=None):
        """Only what the page may choose, and only pictures that are in the folder."""
        names = {f.stem for f in self.folder.glob("*.png")}
        listed = lambda v: sorted({n for n in v if n in names}) if isinstance(v, list) else []
        faces = new.get("faces") if isinstance(new.get("faces"), dict) else {}
        keep = {"talk": bool(new.get("talk")), "match": bool(new.get("match")), "quiet": listed(new.get("quiet")), "whole": listed(new.get("whole")),
                "faces": {k: v for k, v in faces.items() if k in worldkit.FACES and v in names}}
        if who:
            whole = worldkit.choices_of(self.folder)
            keep = {**whole, "cast": {**(whole["cast"] if isinstance(whole.get("cast"), dict) else {}), who: keep}}
        (self.folder / "portrait.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")

    def make(self, who=None):
        with self.lock:
            one = self.cast()[0].get(who) if who else None
            if who and not one:
                return {"error": f"The pictures of {who} are not in the folder any more."}
            try:
                done = worldkit.make(self.folder, talk=self.choices(who)["talk"], who=who, one=one)
            except ValueError as err:
                return {"error": str(err)}
            except Exception as err:  # a broken picture must not stop the page
                return {"error": f"That did not work: {err}"}
            return {"done": done, "choices": self.choices(who), "pictures": sorted(f.stem for f in (one["files"] if one else self.folder.glob("*.png"))),
                    "pack": json.loads(Path(done["file"]).read_text())}

    def fix_eyes(self, who=None):
        """The window of fix_eyes.bat. Waits until it is closed."""
        if self.eyes and self.eyes.poll() is None:
            return {"error": "The window for the eyes is already open."}
        one = self.cast()[0].get(who) if who else None
        if who and not one:
            return {"error": f"The pictures of {who} are not in the folder any more."}
        only = ["--only", *(f.stem for f in one["files"])] if one else []
        self.eyes = subprocess.Popen([sys.executable, str(HERE / "animate.py"), str(self.folder), "--edit", *only])
        self.eyes.wait()
        return self.make(who)


def serve(folder, port=0, show=True):
    maker, key = Maker(folder), secrets.token_urlsafe(16)

    class Page(http.server.BaseHTTPRequestHandler):
        def answer(self, body, kind="application/json", code=200):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == f"/{key}/":
                return self.answer((HERE / "portrait_maker.html").read_bytes(), "text/html")
            self.answer({"error": "Not here."}, code=404)

        def do_POST(self):
            # the key in the address keeps other pages in the browser out
            if not self.path.startswith(f"/{key}/"):
                return self.answer({"error": "Not here."}, code=403)
            what = self.path.rsplit("/", 1)[1]
            try:
                sent = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100000)) or "{}")
            except ValueError:
                return self.answer({"error": "That could not be read."}, code=400)
            sent = sent if isinstance(sent, dict) else {}
            who = str(sent["who"]) if sent.get("who") else None
            if what == "list":
                return self.answer(maker.list())
            if what == "save":
                if who and who not in maker.cast()[0]:
                    return self.answer({"error": f"The pictures of {who} are not in the folder any more."})
                maker.save(sent, who)
                return self.answer(maker.make(who))
            if what == "make":
                return self.answer(maker.make(who))
            if what == "eyes":
                return self.answer(maker.fix_eyes(who))
            if what == "folder":
                if hasattr(os, "startfile"):
                    (maker.folder / "animated").mkdir(exist_ok=True)
                    os.startfile(maker.folder / "animated")
                return self.answer({})
            if what == "stop":
                self.answer({})
                return threading.Thread(target=self.server.shutdown).start()
            self.answer({"error": "Not here."}, code=404)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Page)
    where = f"http://127.0.0.1:{server.server_address[1]}/{key}/"
    print(f"The page is open in your browser: {where}\nClose this window when you are finished.", flush=True)
    if show:
        webbrowser.open(where)
    server.serve_forever()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args()
    if not a.folder.is_dir():
        sys.exit(f"There is no folder {a.folder}.")
    folder = a.folder
    # the folder of the character works as well as the one with the pictures
    if not list(folder.glob("*.png")) and (folder / "Expressions").is_dir():
        folder = folder / "Expressions"
    try:
        serve(folder.resolve(), a.port, not a.no_browser)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
