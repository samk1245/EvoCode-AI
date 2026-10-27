# EvoCode AI Benchmarking Methodology

Benchmarking software algorithms accurately requires separating measurement noise from true algorithmic throughput gains.

## Key Tenets

### 1. Warm-Up Cycles
JIT effects, bytecode compilation, and CPU instruction cache misses can distort initial runs. EvoCode AI executes warm-up iterations prior to recording timings.

### 2. High-Resolution Timing
Timings use `time.perf_counter_ns` to capture nanosecond-resolution intervals.

### 3. Garbage Collection Pauses
`gc.disable()` is called during timed test intervals and `gc.collect()` is run beforehand to prevent non-deterministic GC sweeps during algorithm execution.

### 4. Memory Profiling
Peak heap memory is measured via `tracemalloc.get_traced_memory()`.

### 5. Empirical Complexity Fitting
Times across input sizes $N$ are fitted to theoretical complexity curves:
- $O(1)$: Constant
- $O(\log N)$: Logarithmic
- $O(N)$: Linear
- $O(N \log N)$: Linearithmic
- $O(N^2)$: Quadratic

The model with the highest determination coefficient ($R^2$) is reported as the empirical complexity fit.
