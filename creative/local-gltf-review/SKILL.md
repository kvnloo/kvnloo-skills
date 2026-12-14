---
name: local-gltf-review
description: "Use when reviewing local GLBs. Verify asset hashes."
version: 0.1.0
author: Kevin Rajan (kvnloo), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [3D, glTF, GLB, Three.js, Review, Verification]
    category: creative
    related_skills: []
---

# Local GLB review without premature visual claims

Review a model the user exports locally. The point is to never claim "looks right" about a file you have not verified, and never to let a test fixture stand in for the real asset.

## When to Use

- A user hands you a `.glb` (or will) and wants it shown in a browser viewer.
- You are building the viewer before the export exists.

## Procedure

1. **Separate viewer readiness from asset acceptance.** Two independent states: `viewer-ready` (loader, controls, framing pass on a synthetic fixture) and `asset-accepted` (the real file passed step 3). Until the real export arrives, the viewer shows `asset-needed`. Never copy a fixture into the viewer's public directory.
2. **Pin the asset.** Create a manifest with an explicit version label, SHA-256 and byte length:
   `python3 scripts/gltf_asset_check.py manifest model.glb --version v1 --out manifest.json`
3. **Verify before publishing.** `python3 scripts/gltf_asset_check.py verify model.glb --manifest manifest.json` must exit 0. It checks GLB magic and container version, header length vs file size, chunk bounds, JSON chunk, glTF 2.x, at least one mesh, no external or remote URIs (self-contained), and the manifest hash. Exit 1 prints every failure; fix the export, not the checker.
4. **Re-verify at load time.** Compute the SHA-256 again in the viewer (or its server) before parsing, so a stale manifest/model pair fails loudly instead of rendering an old model.
5. **Serve locally and read-only.** Use Three.js from a local package (`npm ci --ignore-scripts` against a lockfile) with an import map; no CDN for private models. Bind the dev server to loopback, serve only the built artifact, reject write methods, and stop test servers in `try/finally`.
6. **Frame the real bounds.** Keep the standard Blender glTF Y-up conversion; do not add a second Z-up rotation. Fit the camera to the actual geometry bounds using the smaller of horizontal and vertical FOV so portrait viewports do not clip.
7. **Only then look.** Screenshot the accepted asset at fixed camera poses and judge those images. Attach the manifest version and hash to every claim.

## Verification

- `scripts/synth_glb.py` builds a one-triangle GLB in memory for CPU tests of the loader, controls, bounds framing, zoom and reset. Keep it out of any public or build output.
- Test the negatives: missing file, truncated binary, wrong magic, no meshes, external URI, stale hash, wrong byte length. The repo test `tests/test_creative_skills.py` shows each as a fixture mutation.
- Test public APIs (GLTFLoader, OrbitControls), not source strings.

## Pitfalls

- A passing fixture proves the viewer, not the model. Say "viewer-ready, asset-needed" rather than "looks good".
- Header length can be right while an external `uri` still points off-machine; check URIs, not only bytes.
- Hash the bytes you serve, not a source `.blend` or an earlier export.
