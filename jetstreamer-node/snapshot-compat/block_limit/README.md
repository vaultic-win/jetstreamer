# E1009 replay

Build the [proof overlay](../proof/README.md) with `--e1009`. It retains
[LTDS](../ltds/README.md) and uses Agave's existing cost tracker. Restore
the E1008 checkpoint at 435841528. The [Bank checks](boundary.rs) require
SIMD-0306 active since slot 379296000 and LTDS active since 435456000.

The request for SIMD-0286 may arrive during warmup. The frozen parent at
435887999 must hold the canonical pending request. Agave activates it
while creating the Bank for 435888000. Read the stored activation and
check the limits on each Bank, including the frozen terminal at 436319999.

| Compute units | Before activation | From slot 435888000 |
| --- | ---: | ---: |
| Block | 60,000,000 | 100,000,000 |
| Writable account | 24,000,000 | 40,000,000 |
| Vote | 36,000,000 | 36,000,000 |

These checks verify the configured limits. They do not measure cumulative
compute usage. Replay still requires exact transaction outcomes, verified
snapshot contents and final archive checks.
