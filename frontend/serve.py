"""Serve the existing static release with the updated frontend overlaid."""
import argparse
import hashlib
import json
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


def build_bundle(bundle):
    bundle.mkdir(parents=True)
    site = bundle / "site"
    prepare_site(site)
    files = []
    for path in sorted(site.rglob("*")):
        if path.is_file():
            with path.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            files.append({"path": path.relative_to(site).as_posix(),
                          "size": path.stat().st_size, "sha256": checksum})
    manifest = {"schema_version": 1, "files": files}
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--build", type=Path, help="Schrijf een releasebundel naar een nieuwe map.")
    args = parser.parse_args()
    if args.build:
        try:
            build_bundle(args.build)
        except FileExistsError:
            parser.error(f"De uitvoermap bestaat al: {args.build}")
        return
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
