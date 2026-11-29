# Correctness evidence, totals over all configurations

checks_run: benchmarked checks (reads phase: all repetitions; mixed phase: all ratios, including checks run while a write was pending). compared / mismatches / not_compared as in verification.md.

| phase | checks_run | compared | mismatches | not_compared | configurations |
|---|---|---|---|---|---|
| reads | 549,000 | 548,145 | 0 | depth_limit=855 | 16 |
| mixed | 258,255 | 257,275 | 0 | depth_limit=980 | 16 |
