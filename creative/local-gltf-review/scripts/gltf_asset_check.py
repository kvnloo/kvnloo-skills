#!/usr/bin/env python3
"""Verify a local .glb before a viewer is allowed to show it as "the asset".

Stdlib only. Exit codes: 0 ok, 1 verification failed, 2 usage error.

  gltf_asset_check.py verify  MODEL.glb --manifest manifest.json
  gltf_asset_check.py manifest MODEL.glb --version v1 [--out manifest.json]

The manifest is {"version": str, "file": str, "sha256": str, "bytes": int}.
Checks: GLB magic/version, header length == file size, chunk layout, JSON chunk
parses, glTF asset.version 2.x, at least one mesh, no external/remote URIs
(self-contained), SHA-256 and byte length match the manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

MAGIC = 0x46546C67  # "glTF"
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def parse_glb(data: bytes) -> tuple[dict, list[str]]:
    """Return (gltf_json, errors). Never raises on malformed input."""
    errs: list[str] = []
    if len(data) < 20:
        return {}, ["file shorter than GLB header + first chunk header"]
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != MAGIC:
        return {}, ["bad magic (not a GLB)"]
    if version != 2:
        errs.append(f"GLB container version {version}, expected 2")
    if length != len(data):
        errs.append(f"header length {length} != file size {len(data)}")
    off, doc, has_bin = 12, None, False
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from("<II", data, off)
        body = data[off + 8: off + 8 + clen]
        if len(body) != clen:
            errs.append("chunk runs past end of file")
            break
        if ctype == CHUNK_JSON and doc is None:
            try:
                doc = json.loads(body.decode("utf-8").rstrip(" \x00"))
            except (UnicodeDecodeError, ValueError) as exc:
                errs.append(f"JSON chunk unreadable: {exc}")
        elif ctype == CHUNK_BIN:
            has_bin = True
        off += 8 + clen
    if doc is None:
        errs.append("no JSON chunk")
        return {}, errs
    doc.setdefault("_has_bin_chunk", has_bin)
    return doc, errs


def check_content(doc: dict) -> list[str]:
    errs: list[str] = []
    ver = str(doc.get("asset", {}).get("version", ""))
    if not ver.startswith("2"):
        errs.append(f"glTF asset.version {ver!r}, expected 2.x")
    if not doc.get("meshes"):
        errs.append("no meshes")
    for kind in ("buffers", "images"):
        for i, item in enumerate(doc.get(kind, [])):
            uri = item.get("uri")
            if uri and not uri.startswith("data:"):
                errs.append(f"{kind}[{i}] references external resource {uri!r} (not self-contained)")
    if doc.get("buffers") and not doc["buffers"][0].get("uri") and not doc.get("_has_bin_chunk"):
        errs.append("buffer 0 has no URI and the GLB has no BIN chunk")
    return errs


def verify(model: Path, manifest_path: Path) -> list[str]:
    if not model.is_file():
        return [f"missing model: {model.name}"]
    if not manifest_path.is_file():
        return [f"missing manifest: {manifest_path.name}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"manifest unreadable: {exc}"]
    data = model.read_bytes()
    errs: list[str] = []
    if not manifest.get("version"):
        errs.append("manifest has no version label")
    if manifest.get("sha256") != hashlib.sha256(data).hexdigest():
        errs.append("sha256 mismatch: stale manifest/model pair")
    if manifest.get("bytes") != len(data):
        errs.append(f"byte length {len(data)} != manifest {manifest.get('bytes')}")
    doc, parse_errs = parse_glb(data)
    errs += parse_errs
    if doc:
        errs += check_content(doc)
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("model", type=Path)
    v.add_argument("--manifest", type=Path, required=True)
    m = sub.add_parser("manifest")
    m.add_argument("model", type=Path)
    m.add_argument("--version", required=True)
    m.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "manifest":
        if not args.model.is_file():
            print(f"missing model: {args.model}", file=sys.stderr)
            return 2
        data = args.model.read_bytes()
        body = json.dumps({"version": args.version, "file": args.model.name,
                           "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}, indent=2) + "\n"
        (args.out.write_text(body, encoding="utf-8") if args.out else sys.stdout.write(body))
        return 0
    errs = verify(args.model, args.manifest)
    print(json.dumps({"ok": not errs, "errors": errs}, indent=2))
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
