# PyTorch / CUDA notes

Use with the [benchmarking contract](benchmarking.md).

## Measure correctly

- Call `torch.cuda.synchronize()` before starting and before stopping every timed section.
- Report device-event time and end-to-end wall time separately; wall time includes tokenization and host work.
- Call `torch.cuda.reset_peak_memory_stats()` between slots and record `torch.cuda.max_memory_allocated()`.
- Record GPU model, driver, framework and CUDA versions as observed, not typed by hand.
- Profile a few steady-state steps to separate dispatch overhead, host-device syncs (`.item()`, `.nonzero()`, `.cpu()`), compute and bandwidth.

## Check on every candidate

- Host syncs inside `forward()` stall the stream; confirm the candidate removes them rather than moving them.
- Cast or packed weights cached as non-persistent buffers must leave `state_dict()` and weight hashes unchanged, and must be rebuilt when device or dtype changes.
- Keep numerically sensitive math (router logits, normalization, top-k, final reductions) in its original precision unless the preregistration says otherwise and parity covers it.
- `torch.compile`: warm up outside the timed window, report compile time separately, and bound recompilation with stable or bucketed shapes.
- Fallback: with gradients enabled, on CPU or on unsupported GPUs, the stock path must still run. Verify the fallback actually executes.

## Ablate separately

Sort, dtype, bucket and compile changes each move throughput without improving the kernel. Give each its own cell.

## Tests

Provide CPU-runnable tests plus GPU parity and autograd tests, and run the GPU ones on a real GPU before claiming anything. A skipped GPU test is not a pass.
