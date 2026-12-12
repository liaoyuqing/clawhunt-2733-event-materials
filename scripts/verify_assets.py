#!/usr/bin/env python3
"""Verify the bundled font assets against assets/fonts/SHA256SUMS.

Every data line of the manifest is <sha256>  <bytes>  <path>; paths are
relative to the manifest directory (UTF-8). Both digest and byte size must
match, otherwise the check fails closed and build_all.py refuses to run.
Exit codes: 0 all files match, 1 anything differs or is missing.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "assets" / "fonts"
DATA_LINE = re.compile(r"^([0-9a-f]{64})\s+(\d+)\s+(\S.*)$")


class AssetError(RuntimeError):
    """Raised when a bundled asset does not match the manifest."""


def parse_manifest(path):
    """Return [(sha256, bytes, name)] for every non-comment manifest line."""
    rows = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = DATA_LINE.match(line)
        if match is None:
            raise AssetError("unparsable manifest line: %s" % raw)
        rows.append((match.group(1).lower(), int(match.group(2)), match.group(3)))
    if not rows:
        raise AssetError("manifest lists no files: %s" % path)
    return rows


def verify(directory=None):
    """Check every manifest entry; raise AssetError when one mismatch is found."""
    directory = Path(directory or DEFAULT_DIR)
    manifest = directory / "SHA256SUMS"
    if not manifest.is_file():
        raise AssetError("missing manifest: %s" % manifest)
    rows = parse_manifest(manifest)
    problems = []
    for digest, size, name in rows:
        target = directory / name
        if not target.is_file():
            problems.append("%s: missing" % name)
            continue
        data = target.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        if len(data) != size:
            problems.append("%s: %d bytes, manifest says %d" % (name, len(data), size))
        if actual != digest:
            problems.append("%s: sha256 %s..., manifest says %s..." % (
                name, actual[:12], digest[:12]))
    if problems:
        raise AssetError("asset verification failed:\n  " + "\n  ".join(problems))
    return {"files": len(rows), "dir": str(directory), "manifest": str(manifest)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="verify bundled font assets")
    ap.add_argument("--dir", default=str(DEFAULT_DIR),
                    help="directory holding SHA256SUMS and the referenced files")
    args = ap.parse_args(argv)
    try:
        stats = verify(args.dir)
    except AssetError as exc:
        print("ASSETS FAILED")
        print(str(exc))
        return 1
    for _digest, size, name in parse_manifest(Path(stats["manifest"])):
        print("ok %s  %d bytes" % (name, size))
    print("ASSETS OK (%d files)" % stats["files"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
