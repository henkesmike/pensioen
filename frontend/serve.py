"""Serve the existing static release with the updated frontend overlaid."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

FRONTEND = Path(__file__).resolve().parent
BASELINE = FRONTEND.parent / "releases" / "basis-2026-11-28" / "site"


def prepare_site(directory):
    copytree(BASELINE, directory, dirs_exist_ok=True)
    copytree(FRONTEND, directory, dirs_exist_ok=True,
             ignore=lambda folder, names: {"serve.py", "__pycache__"}.intersection(names))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        prepare_site(directory)
        handler = partial(SimpleHTTPRequestHandler, directory=directory)
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
