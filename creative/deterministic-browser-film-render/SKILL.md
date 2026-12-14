---
name: deterministic-browser-film-render
description: "Use when rendering browser films. Capture exact frames."
version: 0.1.0
author: Kevin Rajan (kvnloo), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Video, Canvas, WebGL, Determinism, Rendering, ffmpeg]
    category: creative
    related_skills: []
---

# Deterministic browser film render

Turn a canvas/WebGL/DOM animation into a video where frame N is a pure function of `(seed, t)`. Never screen-record: wall-clock capture drops frames and differs run to run.

## When to Use

Films, explainers or music visuals drawn by browser code and captured frame by frame, then muxed with audio.

## Procedure

1. **Renderer contract.** Expose `window.renderAt(t)` (t in seconds) that draws the whole frame from `t` alone. No `Date.now()`, no `performance.now()`, no `requestAnimationFrame` timing, no unseeded `Math.random()`. Set `window.__ready = true` after async loads and `window.__info` (renderer string, GL version, counts).
2. **Virtual clock.** Route every time read through one function: `const clock = { t: 0 }`; `renderAt(t)` sets `clock.t = t`. Animations, CSS transitions (set `animation-play-state: paused` and use negative delays) and video elements must read it. Prefer fixed-step sims: advance from 0 in `1/fps` steps inside `renderAt`, or cache by step.
3. **Seeded randomness.** Derive each random value from `(seed, element id, frame or t)`, not from one running generator, so frame order cannot shift values. `scripts/example_scenes.mjs` has a 10-line seeded PRNG.
4. **Reset per frame.** Canvas 2D state (`lineCap`, `strokeStyle`, `filter`, shadows, transforms) leaks between calls: call `ctx.reset()` (or save/restore) at the start of `renderAt` and every offscreen layer. WebGL: set `preserveDrawingBuffer: true` if you read pixels after the frame, clear explicitly, and reset `renderer.info` if you read it.
5. **Parity gate before any long render.**
   `node scripts/parity_check.mjs scene.mjs --times 0,0.5,1,1.5,2 --seed 1234`
   Compares sequential, reverse, cold-seek (fresh scene per frame) and repeated-same-t hashes. Exit 0 required. The scene module exports `createScene({seed}) -> {renderAt(t) -> bytes}`; for a real browser page, wrap your capture call in that shape (same hashing, pixels from the screenshot).
6. **Capture.** Drive a headless browser (Playwright or raw CDP): load page, wait for `__ready`, then per frame call `renderAt(t)` and write numbered lossless PNGs (or high-quality JPEGs). Encode once with ffmpeg from the numbered sequence: `-framerate 30 -i %05d.png -c:v libx264 -crf 17 -pix_fmt yuv420p`, then mux audio. Pass `-nostdin` to ffmpeg inside shell loops.
7. **Parallelism.** Seek-driven capture parallelizes safely only because step 5 passed. Shard by frame range into separate pages; never share a page between shards.

## Verification

1. Parity gate (step 5) exits 0 with `SCENE_LEAK` unset; the bundled example exits 1 with `SCENE_LEAK=1`, proving the gate catches state leaks.
2. Render twice and compare per-frame hashes (`ffmpeg -i out.mp4 -f framemd5 -`): identical across runs on the same machine and browser build.
3. Count frames and duration with `ffprobe` against `fps * seconds`; require an exact match.
4. Look at a 12-frame contact sheet spread over the timeline before the full render.

## Pitfalls

- A frame that differs only when seeked means hidden state (canvas state, accumulated physics, caches keyed by call count). Fix the state, do not render sequentially to hide it.
- Headless rAF is throttled; its fps says nothing about render cost. Time `renderAt` plus a 1-pixel readback instead.
- Do not concatenate H.264 parts with the concat demuxer (frames drop at joins); encode one sequence.
- Convert RGB to yuv420p with an explicit matrix (`scale=out_color_matrix=bt709`) and tag it, or colors shift.
- Rebuilding the bundle during a background capture mixes old and new frames. Queue edits until the run ends.
- GPU output can differ across machines and drivers; claim determinism per machine and browser build.
