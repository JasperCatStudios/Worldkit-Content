"""The moving portrait on a page with buttons: see every face blink and talk, mend what is wrong, and take the file.

  python portrait_maker.py FOLDER

The page is served by this program on this computer only, and everything stays in FOLDER. Choices are kept in FOLDER/portrait.json.
"""
import argparse, http.server, json, os, secrets, subprocess, sys, threading, webbrowser
from pathlib import Path

import worldkit

HERE = Path(__file__).parent


class Maker:
    def __init__(self, folder):
        self.folder = folder
        self.lock = threading.Lock()
        self.eyes = None

    def choices(self):
        return {"talk": True, "match": True, "quiet": [], "whole": [], "faces": {}, **worldkit.choices_of(self.folder)}

    def save(self, new):
        """Only what the page may choose, and only pictures that are in the folder."""
        names = {f.stem for f in self.folder.glob("*.png")}
        listed = lambda v: sorted({n for n in v if n in names}) if isinstance(v, list) else []
        faces = new.get("faces") if isinstance(new.get("faces"), dict) else {}
        keep = {"talk": bool(new.get("talk")), "match": bool(new.get("match")), "quiet": listed(new.get("quiet")), "whole": listed(new.get("whole")),
                "faces": {k: v for k, v in faces.items() if k in worldkit.FACES and v in names}}
        (self.folder / "portrait.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")

    def make(self):
        with self.lock:
            try:
                done = worldkit.make(self.folder, **({} if (self.folder / "portrait.json").exists() else {"talk": True}))
            except ValueError as err:
                return {"error": str(err)}
            except Exception as err:  # a broken picture must not stop the page
                return {"error": f"That did not work: {err}"}
            return {"done": done, "choices": self.choices(), "pictures": sorted(f.stem for f in self.folder.glob("*.png")),
                    "pack": json.loads(Path(done["file"]).read_text())}

    def fix_eyes(self):
        """The window of fix_eyes.bat. Waits until it is closed."""
        if self.eyes and self.eyes.poll() is None:
            return {"error": "The window for the eyes is already open."}
        self.eyes = subprocess.Popen([sys.executable, str(HERE / "animate.py"), str(self.folder), "--edit"])
        self.eyes.wait()
        return self.make()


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
            if what == "save" and isinstance(sent, dict):
                maker.save(sent)
                return self.answer(maker.make())
            if what == "make":
                return self.answer(maker.make())
            if what == "eyes":
                return self.answer(maker.fix_eyes())
            if what == "folder":
                if hasattr(os, "startfile"):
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
