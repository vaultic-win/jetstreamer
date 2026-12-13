# Epoch 264 retained replay through 114,163,221

**The first NY5 hourly checkpoint after 114,156,709 is 114,163,221 in
the retained listing.** The object name is
`snapshot-114163221-ABwHacggRKdhzfX8JVTtKdNpampbVfNMxiJePMW67Yr8.tar.zst`.
The 60-row listing (`61518b2a`, December 10, 09:59:54 UTC) contains exactly
one such slot. The next listed slot is 114,170,444. Fresh generation, size,
digests and finalized block coverage are pending. No snapshot download is
needed for the retained route.

| Segment | Inclusive bounds | Positions | Known production evidence |
| --- | --- | ---: | --- |
| Previous independent strict comparison | 114128537–114149276 | 20,740 | Accepted under `f26bf410` |
| Required next strict comparison | 114128537–114156709 | 28,173 | Previously verified full PoH, 26,800 blocks, 1,373 skips |
| New suffix | 114156710–114163221 | 6,512 | Awaiting finalized RPC and original index comparison |
| Required next full PoH | 114128537–114163221 | 34,685 | Requires new replay and independent verification |

## Root-owned metadata steps

After reviewing and publishing these sources, use the following command vectors
only in the appropriate bounded operator context. The proposed capture limit is
one free core, 256 MiB RAM, no swap, 32 MiB evidence and 900 seconds. These are
planning values. No fit or resource reservation was issued. The offline tests
need root read access to pinned historical evidence and perform no remote calls.

```sh
P="$published_checkout/scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_source"
sudo -n /usr/bin/python3 -IB "$P/test_metadata.py"
sudo -n -u ubuntu -H /usr/bin/python3 -IB "$P/capture_headers.py"
```

The capture uses the existing configured GCloud identity. It prints the path
and SHA-256 of the new retrieval receipt. The fixed output directory is
`/home/ubuntu/.jetstreamer-private/epoch264-114163221-header-capture-dec13-v1`.
The script records 35 request/response pairs plus one retrieval receipt.
It requires owner-only, single-link, non-symlink files and refuses replacement.
An incomplete run may reuse identical finalized RPC evidence. It repeats all
GCloud calls and checks the captured bytes before finishing.

`request-plan.json` contains the exact command arrays and JSON-RPC request bodies.
The GCloud discovery response supplies the only dynamic GCloud argument.
For review, these are the equivalent metadata requests within the capture.
Do not run a duplicate capture by hand.

```sh
base='gs://mainnet-beta-ledger-us-ny5/114047032/hourly'
object="$base/snapshot-114163221-ABwHacggRKdhzfX8JVTtKdNpampbVfNMxiJePMW67Yr8.tar.zst"
gcloud storage ls "$base/snapshot-114*" --quiet
gcloud storage objects describe "$base/snapshot-114128536-8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2.tar.zst#1641252998165930" --format=json --quiet
gcloud storage objects describe "$base/snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst#1641253010123779" --format=json --quiet
gcloud storage objects describe "$object" --format=json --quiet
gcloud storage objects describe "$object#$discovered_generation" --format=json --quiet
```

Compare all six hourly names and confirm the two adjacent future slots. Reject
duplicate slots, inconsistent GCS aliases, missing generation-qualified identity,
or a mismatch in generation, size, CRC32C, MD5 or available ETag between the
discovery and pinned lookup. Only the three referenced objects are described.

The public RPC URL is `https://api.mainnet-beta.solana.com`. Send 26 finalized
`getBlocks` requests of at most 256 positions. The interval starts at
114156710–114156965 and ends at 114163110–114163221. The four finalized
`getBlock` queries request only headers, with transactions and rewards disabled.
Use the previous seam, first returned slot, penultimate returned slot and endpoint.
Require the exact pinned seam header (`3583b05c`, block height 102,954,500), both
boundary parent and hash joins, the penultimate parent slot and the terminal
height increment equal to the number of returned blocks. Skipped leading slots
are allowed. RPC alone cannot prove equality to the original ranges.

Run the offline checks on the actual capture digest in the operator's approved
context. The second command additionally needs permission to read the exact
5,184,000-byte E264 original index.

```sh
sudo -n /usr/bin/python3 -IB "$P/review_capture.py" "$capture_sha256"
sudo -n /usr/bin/python3 -IB "$P/compare_index.py" "$capture_sha256"
```

The first command reconstructs all 35 requests, responses, their hashes and
the exact inventory. The second verifies the original slot index inode and
`c3f2979e` digest. It uses the existing little-endian 12-byte rows, checks
zero skips, positive, consecutive extents across the seam, and the CAR bound
459,422,737,957. It requires all 26,800 old blocks and 30,951,839,983 indexed
bytes and exact equality to the new finalized slots. No CAR, archive or
snapshot is opened. Preserve the actual JSON outputs, process success and drain
in the owner record. These reviews supply inputs to subsequent native source
qualification. They convey no production or publication authority.

## Retained inputs and predecessor repair

`prior.py` reconstructs `basis.json` using the exact profile `32181df1`,
preflight `98c0e8d8`, source `e95089e3`, terminal `0e91a50b` and the approved
`current266.py` helper `9012c99a`. It checks the repaired dispatcher, verifier
admission, launch, full PoH `25b5f0d6`, prior strict `f26bf410`, completion
`a984c74d`, verified drain `0805c1cb` and separate collector reconciliation
`d75bd6a0`. Historical control references and replay identities are recorded.
The guard returned status 1 about 57 seconds after the successful producer
exit. Preserve its actual evidence. The first dispatcher (`a0c1dcea`) expected
a V3 terminal schema where the producer emitted V1. It drained without a verifier.
The repaired dispatcher (`77d2067d`) reached the genuine verifier (`d63aed96`).
Its strict collector completed at 12:49:01 UTC on December 13. Require a regression
for the producer's actual terminal schema across watcher, collector and dispatcher
before the next launch. Do not reset historical failures or infer a fresh owner
or mount observation from closed records.

1. Preserve the held bootstrap at 114128536 (`a56c5903`, generation
   `1641252998165930`, 15,549,422,023 bytes), Bank witness `11ce6c2e`,
   custody `03f83850`, genesis, both raw range files and three compact indexes.
   The seven distinct held sources total 26,961,723,602 logical bytes. Retarget
   destinations only under `qualification-264-114163221-retained-v1`. Revalidate
   all actual identities before use. Keep the accepted node `4e33c2fc` and stock
   worker `88581898` candidates. No change to their replay semantics is proposed.
2. Adapt the existing Rust `epoch264_114156709_retained_v3_source.rs` validator
   in a new scope. Require genuine capture, lookup, original index comparison,
   retained source closure, exact PID 1 and watcher evidence, late guard timing,
   current physical drain, no lingering mounts and unchanged closed output
   identities. Preserve all failed and repaired invocation references. The
   12,733,085,834-byte predecessor archive and 1,817-byte manifest are still
   required for strict comparison.
3. Run new guarded workerless and copied-worker EOF fixtures against the fresh
   root and exact six-name `epoch-hashes.txt`. Require the intended kernel
   rejection, no execution in the negative fixture, the correct copied worker
   hash, successful privilege drop, no initialization frames, zero EOF status
   and actual child reap in the positive fixture. Old results apply only to
   the old root and old five-name list.
4. Qualify the new native, collector and fleet controls against the then-current
   live roster, retaining current source maps, donor tests and exact actor
   identities. Check unused peer dispatchers for compatibility with the new
   owner or require genuine closure. Use fresh admission under the shared lock.
   Run full PoH over all 34,685 positions and compare every record through
   114156709 to the previous archive, preserving raw versions
   [182944945730, 183083200142) with zero translation. Require all ten fields
   at each of the five known checkpoints. The sixth accounts hash comes from
   the target name. Its final blockhash must come from genuine capture and
   its other checkpoint fields from actual replay.

## Capacity review

`budget.py` reproduces `budget-review.json` from earlier recorded samples.
The prior 704 GiB tree would fall short in all three estimates. Historical
measurements precede the latest closed tree. An actual final measurement could
change the choice.

| Projection | Tree bytes | Shortfall at 704 GiB |
| --- | ---: | ---: |
| Observed V3 slope, 68,796,940,288 bytes over 3,532 positions | 768,157,337,366 | 12,243,093,270 |
| Largest of nine anchored growth slopes | 808,357,696,886 | 52,443,452,790 |
| Proportional growth including fixed restore cost | 889,700,091,682 | 133,785,847,586 |

**Consider 864 GiB** for the tree. It gives 38,012,844,254 bytes above the
proportional stress estimate. The 832 GiB option leaves 3,653,105,886 bytes.
Including 10 GiB guard sampling and 128 MiB evidence, the 864 GiB option adds
938,584,571,904 bytes to the placement request. The output archive is inside
the tree. Existing occupied bytes stay in the filesystem baseline, including
the previous scratch tree and held inputs. No retirement credit is assumed.
Every projection is rounded up. That convention adds one byte to the previous
proportional estimate when recalculated.

The prior producer took 15,026.269033 seconds. Linear scaling by positions
projects 18,499.49 seconds (5 h 8 min) within the old 21,600-second cap.
Keep the previous 160 GiB producer, 1 GiB guard, 2 GiB terminal and 512 MiB
startup as separate planning amounts. The historical allocation used CPUs
28–33, guard 34 and terminal 35, excluding siblings 92–99. The previous
verifier used CPUs 28–29 and 16 GiB, with 3,600 seconds full and 7,200 seconds
strict under an 11,100-second cap. Full work rises by 23% and strict by 36%.
Reassess limits using actual current workload and timings before selection.
No CPU group or resources are reserved.

The offline tests cover pinned prior metadata and synthetic future and index
cases only. Fresh network retrieval, real index read, native builds, deployment,
live checks, resource fit, replay, verification and publication remain pending.
