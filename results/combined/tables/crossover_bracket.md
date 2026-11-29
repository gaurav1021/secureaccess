# Where A becomes the fastest strategy as the read:write ratio falls

Per ratio: other = B or C fastest; A robust = A fastest by a margin larger than A's phase gap; A within gap = A fastest by a smaller margin; n/a = fewer than two strategies (one of them A) complete.
measured: the ratios between which the fastest strategy changes to A, from the measured totals. conservative: the same, counting only 'A robust' ratios as A wins. Complete sequences only (mixed.md).

| scale | shape | 1000:1 | 100:1 | 10:1 | 1:1 | measured | conservative | A_reads_over_mixed |
|---|---|---|---|---|---|---|---|---|
| S | shallow_wide | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.733 |
| S | deep_narrow | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.681 |
| S | cyclic | other | other | other | A within gap | between 10:1 and 1:1 | A fastest at no ratio | 3.883 |
| S | diamond_heavy | other | other | other | A robust | between 10:1 and 1:1 | between 10:1 and 1:1 | 1.069 |
| M | shallow_wide | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 4.271 |
| M | deep_narrow | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.519 |
| M | cyclic | other | other | other | A within gap | between 10:1 and 1:1 | A fastest at no ratio | 2.491 |
| M | diamond_heavy | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.640 |
| L | shallow_wide | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 3.605 |
| L | deep_narrow | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.835 |
| L | cyclic | other | n/a |  |  | A fastest at no ratio | A fastest at no ratio | 1.619 |
| L | diamond_heavy | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 2.991 |
| XL | shallow_wide | other | other | A within gap | A robust | between 100:1 and 10:1 | between 10:1 and 1:1 | 3.247 |
| XL | deep_narrow | other | other | other | A robust | between 10:1 and 1:1 | between 10:1 and 1:1 | 2.029 |
| XL | cyclic | n/a | n/a | n/a | n/a | n/a (fewer than two complete strategies) | n/a (fewer than two complete strategies) | 2.692 |
| XL | diamond_heavy | other | other | other | A robust | between 10:1 and 1:1 | between 10:1 and 1:1 | 1.628 |
