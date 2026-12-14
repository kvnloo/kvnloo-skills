// Synthetic scenes for parity_check.mjs. No assets, no network, no wall clock.
// Usage: node parity_check.mjs example_scenes.mjs        (clean: exits 0)
//        SCENE_LEAK=1 node parity_check.mjs example_scenes.mjs   (leaky: exits 1)

// mulberry32: tiny seeded PRNG (public domain).
export function mulberry32(a) {
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const W = 32, H = 18;

export function createScene({ seed }) {
  const leak = process.env.SCENE_LEAK === "1";
  let calls = 0; // leaked state when SCENE_LEAK=1: the bug parity checks exist to catch
  return {
    renderAt(t) {
      calls += 1;
      // Derive every random value from (seed, t), never from a running generator.
      const rng = mulberry32((seed ^ Math.round(t * 1000)) >>> 0);
      const out = new Uint8Array(W * H * 4);
      const drift = leak ? calls : 0;
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          const i = (y * W + x) * 4;
          const wave = 0.5 + 0.5 * Math.sin(t * 2 + x * 0.3 + y * 0.2);
          out[i] = Math.floor(wave * 255);
          out[i + 1] = Math.floor(rng() * 64) + drift;
          out[i + 2] = Math.floor((x / W) * 255);
          out[i + 3] = 255;
        }
      }
      return out;
    },
  };
}
