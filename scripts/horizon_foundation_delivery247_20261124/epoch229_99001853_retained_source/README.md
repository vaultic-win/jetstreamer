# Epoch 229 retained checkpoint prospect

The fresh NY5 object metadata and 31 finalized pages plus four header responses
agree on endpoint 99,001,853. The accepted bootstrap stays at 98,978,468.
The closed producer, its later failed guard invocation, independent full PoH
and separate strict drain are immutable dependencies of the next candidate.

| Scope | First | Last | Positions | Blocks | Skips |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior strict proof | 98,978,469 | 98,986,209 | 7,741 | 7,200 | 541 |
| Newly closed segment | 98,986,210 | 98,994,104 | 7,895 | 7,300 | 595 |
| Next required strict proof | 98,978,469 | 98,994,104 | 15,636 | 14,500 | 1,136 |
| Disjoint extension | 98,994,105 | 99,001,853 | 7,749 | 7,300 | 449 |
| Next full replay | 98,978,469 | 99,001,853 | 23,385 | 21,800 | 1,585 |

The approved closure binds 16 exact documents. Its guard started after producer
exit and failed with status 1. The original failure and its invocation remain
required. Full PoH covered all 15,636 positions. The successful 7,741-position
strict check belongs to that predecessor. The next replay must independently
prove 23,385 positions and strictly compare the entire 15,636-position prefix
with raw write versions in [114826385320, 114874997569). Preserve both intermediate
Bank checkpoints, all ten fields, all six causal proofs and all 21 signed repairs.
The projected archive size is about 7.12 GB, scaling the last archive by positions.

The alternative checkpoint at 98,994,104 is a listing only. Its 10,214,443,118
bytes have no new custody or cold-restore proof in this lineage. No transfer or
direct-history exception is requested. The retained route reuses the bootstrap,
genesis and both compact indexes. Its checkpoint names and worker must change.
The approved private worker source at 2c41352a pins END_EXCLUSIVE to 98,994,105.
The parent there pins END to 98,994,104 and a fixed output and scratch root.
Extend the private source with explicit worker, parent and checkpoint tests,
preserving the restored current paths. The new scope also needs fresh guarded
namespace and worker execution proof, native, collector and fleet qualification,
automatic full and strict verification and a current admission.

## Planning estimates

The previous producer ran 7,850.333596 seconds. Straight-line scaling by slot
positions gives 11,741 seconds. Use a 14,400-second candidate for review. Scaling
the old 256 GiB tree limit gives about 383 GiB. The proposed 384 GiB tree plus
10 GiB sampling and 128 MiB evidence totals 423,188,496,384 bytes. This is a
budget projection from the previous cap, with no claim about actual peak usage.
The proposed producer, guard, terminal and startup limits are 192, 1, 2 and
0.5 GiB respectively, totaling 209,916,526,592 bytes. The earlier aggregate
profile field was too small. These numbers reserve no space, memory or CPUs.

## Reproducibility

The owner already captured the finalized RPC records with capture_headers.py.
Reuse those exact bytes with the independently authenticated GCS metadata.
Run the following tests under an authorized local metadata reader.

```sh
/usr/bin/python3 -IB test_metadata.py --approved -v
```

Only the separately admitted native command may compare all three finalized
slot sets with the compact slot-to-CID index and restat actual closed identities.
It reads no archive or bootstrap payload. All production and publication flags
in the resulting source candidate remain false.
