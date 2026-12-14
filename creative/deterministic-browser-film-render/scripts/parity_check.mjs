#!/usr/bin/env node
// Seek-vs-sequential frame parity for a renderAt(t) scene. Node >= 18, no dependencies.
//
//   node parity_check.mjs SCENE.mjs [--times 0,0.5,1,1.5] [--seed 1234] [--json]
//
// SCENE.mjs must export createScene({ seed }) -> { renderAt(t) -> Uint8Array | Buffer }.
// A fresh createScene() is a cold seek. A frame is deterministic only if all of these agree:
//   sequential (ascending), reverse (descending) and cold seek (new scene per frame),
//   plus a repeat of the same t on the same scene.
// Exit 0 = parity, 1 = mismatch, 2 = usage error.
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const argv = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = argv.indexOf(name);
  return i < 0 ? dflt : argv[i + 1];
};
const scenePath = argv.find((a) => !a.startsWith("--") && argv[argv.indexOf(a) - 1]?.startsWith("--") !== true);
if (!scenePath) {
  console.error("usage: parity_check.mjs SCENE.mjs [--times a,b,c] [--seed N] [--json]");
  process.exit(2);
}
const times = opt("--times", "0,0.5,1,1.5,2").split(",").map(Number);
const seed = Number(opt("--seed", "1234"));
if (times.some(Number.isNaN) || Number.isNaN(seed)) {
  console.error("bad --times or --seed");
  process.exit(2);
}

const mod = await import(pathToFileURL(resolve(scenePath)).href);
const sha = (frame) => createHash("sha256").update(frame).digest("hex");
const make = () => mod.createScene({ seed });

const run = (order, scene) => Object.fromEntries(order.map((t) => [t, sha(scene.renderAt(t))]));
const sequential = run(times, make());
const reverse = run([...times].reverse(), make());
const cold = Object.fromEntries(times.map((t) => [t, sha(make().renderAt(t))]));
const repeat = (() => {
  const s = make();
  return Object.fromEntries(times.map((t) => [t, [sha(s.renderAt(t)), sha(s.renderAt(t))]]));
})();

const mismatches = [];
for (const t of times) {
  if (sequential[t] !== cold[t]) mismatches.push({ t, kind: "sequential-vs-cold-seek" });
  if (reverse[t] !== cold[t]) mismatches.push({ t, kind: "reverse-vs-cold-seek" });
  if (repeat[t][0] !== repeat[t][1]) mismatches.push({ t, kind: "repeat-same-t" });
}
const report = { ok: mismatches.length === 0, seed, times, mismatches, frames: cold };
console.log(argv.includes("--json") ? JSON.stringify(report) : JSON.stringify(report, null, 2));
process.exit(report.ok ? 0 : 1);
