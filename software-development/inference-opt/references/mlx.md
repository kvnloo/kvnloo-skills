# Apple Silicon / MLX notes

Use with the [benchmarking contract](benchmarking.md).

## Measure correctly

- MLX is lazy. Call `mx.eval` on the outputs before stopping the clock, or you time graph construction.
- Profile at least three regimes: single item, interactive batch and throughput batch.
- Record `mx.get_peak_memory()` and call `mx.reset_peak_memory()` between slots.
- Report the first-use cold cost (compile, cache warm-up) separately from warm steady state.

## Check on every candidate

- Result order: if inputs are sorted for batching, verify results come back in the original order.
- Padding invariance: one input alone versus inside a padded batch must match within the declared tolerance.
- Cold compile: measure it in a fresh process, and check that cache invalidation (shape, dtype or bucket change) behaves as intended.
- Router and softmax precision: verify on real weights whether lower precision flips top-k choices.
- Quantized variants have their own numerical floor. Do not carry a speedup or cosine from fp16 to quantized weights.

## Ablate separately

Sort, dtype, bucket and compile changes each move throughput without improving the kernel. Give each its own cell so the kernel effect is not hidden behind them.

## Hygiene

Keep existing tests unchanged and passing. Add tests for caching, compile, bucket padding, order restoration and real-weight parity, and run them for real before merging. Document new defaults and keyword arguments.
