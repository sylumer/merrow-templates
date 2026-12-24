#!/usr/bin/env python3
"""Check every template, then write the index that Merrow reads.

Usage: ./build-index.py FILE... [--merrow PATH] [--base URL]

With no FILE it only checks. Commit changes to templates/ first: the index uses addresses fixed to
the last commit, so it always matches the files. --base is for testing with a local server.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/sylumer/merrow-templates/"


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, capture_output=True, text=True).stdout.strip()


def problems(source, merrow):
    """The same limits as TemplateIndex in the app, plus a test drawing."""
    metadata_file = source.with_suffix(".json")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", source.stem) or source.stem.startswith("user-"):
        yield "the name must be lower-case letters, digits and hyphens, and not start with user-"
    if source.stat().st_size > 64 * 1024:
        yield "larger than 64 KB"
    if not metadata_file.exists():
        yield f"no {metadata_file.name}"
        return
    metadata = json.loads(metadata_file.read_text("utf-8"))
    if set(metadata) != {"id", "title", "description", "tags"}:
        yield "the .json needs exactly id, title, description and tags"
        return
    if metadata["id"] != source.stem:
        yield "the id must match the file name"
    if not 0 < len(metadata["title"]) <= 100 or len(metadata["description"]) > 500:
        yield "the title or description is empty or too long"
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder, "out.svg")
        result = subprocess.run([merrow, "render", source, "--format", "svg", "--out", out],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        if result.returncode or not out.exists():
            yield "doesn't draw: " + (result.stderr.strip() or "no output")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", metavar="FILE", help="where to write the index")
    parser.add_argument("--merrow", default=shutil.which("merrow"), help="the merrow command (default: from PATH)")
    parser.add_argument("--base", help="address of the templates folder, instead of GitHub")
    args = parser.parse_args()
    if not args.merrow:
        sys.exit("Install the merrow command, or give its path with --merrow.")

    sources = sorted((ROOT / "templates").glob("*.mermaid"))
    failed = False
    for source in sources:
        for problem in problems(source, args.merrow):
            failed = True
            print(f"{source.name}: {problem}", file=sys.stderr)
    for metadata_file in (ROOT / "templates").glob("*.json"):
        if not metadata_file.with_suffix(".mermaid").exists():
            failed = True
            print(f"{metadata_file.name}: no diagram with this name", file=sys.stderr)
    if failed or not sources:
        sys.exit("No index written.")
    print(f"{len(sources)} templates are fine.")
    if not args.files:
        return

    if git("status", "--porcelain", "--", "templates"):
        sys.exit("Commit the changes in templates/ first. No index written.")
    commit = git("log", "-1", "--format=%H", "--", "templates")
    base = (args.base or f"{RAW}{commit}/templates").rstrip("/")
    index = {
        "revision": int(git("rev-list", "--count", "HEAD", "--", "templates")),
        "templates": [
            json.loads(source.with_suffix(".json").read_text("utf-8"))
            | {"url": f"{base}/{source.name}", "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
            for source in sources
        ],
    }
    for file in args.files:
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        Path(file).write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", "utf-8")
        print(f"Wrote {file} (revision {index['revision']})")


if __name__ == "__main__":
    main()
