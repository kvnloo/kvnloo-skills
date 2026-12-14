"""Build a tiny procedural GLB (one triangle) for tests. Never ship it as a review asset."""
from __future__ import annotations

import json
import struct


def _pad(b: bytes, fill: bytes) -> bytes:
    return b + fill * (-len(b) % 4)


def build_triangle_glb(*, external_uri: str | None = None, with_mesh: bool = True,
                       gltf_version: str = "2.0") -> bytes:
    positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    doc: dict[str, object] = {
        "asset": {"version": gltf_version, "generator": "synthetic-fixture"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}] if with_mesh else [{}],
        "buffers": [{"byteLength": len(positions)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(positions), "target": 34962}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
    }
    if with_mesh:
        doc["meshes"] = [{"primitives": [{"attributes": {"POSITION": 0}}]}]
    if external_uri:
        doc["buffers"][0]["uri"] = external_uri
    js = _pad(json.dumps(doc).encode("utf-8"), b" ")
    bn = _pad(positions, b"\x00")
    chunks = struct.pack("<II", len(js), 0x4E4F534A) + js
    if not external_uri:
        chunks += struct.pack("<II", len(bn), 0x004E4942) + bn
    return struct.pack("<III", 0x46546C67, 2, 12 + len(chunks)) + chunks
