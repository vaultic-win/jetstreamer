# Capturing rooted mainnet epochs

`jetstreamer-node --live-rooted PLAN.json SHA256` follows a local Agave
validator and writes Horizon V2 archives for epochs 1000 onward. The validator
handles consensus. The node opens the ledger as a RocksDB secondary, restores
a separate Bank, verifies entries and signatures, executes transactions, and
checks the frozen Bank at **every rooted block**. It records account writes
from the replayed Bank and transaction metadata from local Blockstore.

The node has no network source fallback or publication capability. RPC below
is useful for diagnosing a validator. Archive generation reads original
entries, status records and roots directly from disk.

## Prepare a compatible ledger

The live writer uses Agave 3.1.12. **Agave 4.5.0 snapshots are incompatible**
even though their archive version still reads `1.2.0`. The newer writer
leaves the legacy storage map empty and writes zero in the old Bank epoch
field. The pinned replay runtime needs both fields. Keep a newer validator's
database separate from this follower.

Use a dedicated Agave 3.1.12 mainnet validator with an isolated identity,
sufficient I/O bandwidth, RAM for two account databases, and space for both
the ledger and replay. Verify your binary's supported options with
`agave-validator --help`. The following is a launch template for an
independently managed, non-voting validator. Replace the variables with your
own reviewed paths, trusted validator identity and shred retention budget.
Keep local RPC on loopback.

```sh
agave-validator \
  --identity "$VALIDATOR_IDENTITY" \
  --no-voting \
  --ledger "$LEDGER" \
  --accounts "$VALIDATOR_ACCOUNTS" \
  --entrypoint entrypoint.mainnet-beta.solana.com:8001 \
  --expected-genesis-hash 5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d \
  --known-validator "$TRUSTED_VALIDATOR_PUBKEY" --only-known-rpc \
  --rpc-bind-address 127.0.0.1 --rpc-port 8899 --private-rpc --full-rpc-api \
  --enable-rpc-transaction-history --enable-extended-tx-metadata-storage \
  --limit-ledger-size "$RETAIN_SHREDS"
```

Start the validator **before** the desired boundary. A fresh validator that
just restored a cluster snapshot can lack the corresponding slot's shreds.
Let it catch up and produce a local full snapshot while recording history.
Retain a stable copy of that full `snapshot-SLOT-HASH.tar.zst` under its
original name outside any automatically pruned directory. Its slot must be
at least 406080000 and strictly below `first_epoch * 432000`. Retain
`genesis.bin`, the matching root and frozen Bank hash, the snapshot slot's
own shreds, and continuous rooted data with status metadata from that slot
onward. Incremental snapshots alone cannot start this reader.

Check the retained full snapshot before enrolling a capture.

```sh
jetstreamer-node --probe-live-snapshot "$SNAPSHOT"
```

The probe reads a bounded prefix without extracting accounts. When it can
decode the header it prints JSON with `slot`, `bank_epoch` and `storage_slots`.
Exit 2 means the header is unreadable or incompatible. Exit 0 only clears
this preliminary check. The writer repeats it before each restore, including
when it selects a newer snapshot on restart. Full Bank and account hash
verification and the independent ledger checks below are still required.

Budget `--limit-ledger-size` in **shreds**, including the time to restore,
replay, catch up and recover after outages. A ledger gap, a skipped history
interval after validator reboot, or enabling extended metadata too late
can make old epochs unrecoverable from this source. Use a retained compatible
ledger or the separate backfill workflow in that case. Never classify a
missing root, missing parent entries or missing transaction status as a skip.

Check the configured cleanup strategy before estimating coverage. For
example, Agave 4.5's `--limit-blockstore-size` counts data and coding shreds
together. At 775 shreds per slot, 200 million shreds cover roughly 258,000
slots. Keeping a complete 432,000-slot epoch for a later replay would
require about 335 million just for the epoch, plus the lead-in from the
retained snapshot and room for load changes and recovery. Measure disk
growth separately, including extended transaction history.

The node needs access to `LEDGER/rocksdb` and a writable
`LEDGER/rocksdb/solana-secondary` for Agave's secondary files. It never opens
the primary for writes. Size for up to 256 roots per read view and temporary
retention of RocksDB files across primary compactions. Avoid another follower
using that same secondary path. The node requires no validator signing keys.

## Check readiness locally

Run these optional read-only requests against the private validator. Supply
the numeric slot of the full snapshot as `SNAPSHOT_SLOT`.

```sh
rpc() {
  curl --silent --show-error --fail --max-time 30 \
    -H 'Content-Type: application/json' \
    --data "$(jq -nc --arg method "$1" --argjson params "$2" \
      '{jsonrpc:"2.0",id:1,method:$method,params:$params}')" \
    http://127.0.0.1:8899 | jq -e 'if .error then error(.error.message) else .result end'
}
rpc getGenesisHash '[]'
rpc getFirstAvailableBlock '[]'
rpc getSlot '[{"commitment":"finalized"}]'
rpc getBlocksWithLimit "[$SNAPSHOT_SLOT,2,{\"commitment\":\"finalized\"}]"
```

Confirm the expected genesis hash, history reaching the snapshot, and a
finalized root beyond it. Pick the first produced child from the last response
as `CHILD_SLOT` and inspect its metadata.

```sh
rpc getBlock "[$CHILD_SLOT,{\"commitment\":\"finalized\",\"encoding\":\"json\",\"maxSupportedTransactionVersion\":0}]" |
  jq '{parentSlot,previousBlockhash,blockhash,blockHeight,blockTime,
       transactions:(.transactions | length),
       missing:[.transactions[].meta | select(. == null or
         .computeUnitsConsumed == null or
         (.err == null and (.logMessages == null or .innerInstructions == null)))] | length}'
```

Check that `parentSlot` equals the snapshot slot, hashes, time and height are
present, and `missing` is zero. If RPC rejects version 0 with error `-32015`,
check for newer transactions with the [offline signed transaction check](../tools/live-wire-check/README.md).
This writer and the current Horizon reader support legacy and v0 messages.
Version 1 transactions require a compatible replay runtime and a lossless
archive and reader upgrade. Raising the RPC version only changes the diagnostic.

These spot checks cannot prove every intervening
root. The replay verifies each actual parent, complete tick stream, PoH,
signature, transaction outcome, final FEC set, Bank hash, timestamp and
rewards. Asynchronous metadata may lag. A stalled source times out without
advancing the durable prefix.

## Configure the producer

Create two empty, separate, dedicated directories owned by the replay user
with mode 0700. Use canonical absolute paths outside the validator's ledger
and account paths. For supervisor operation, reserve replay and spool capacity
on the supervisor's artifact volume. The snapshot can be on another volume.
Replace all example paths and the snapshot hash with actual values.

```json
{
  "schema": "jetstreamer-live-rooted-v1",
  "ledger": "/srv/agave/ledger",
  "snapshot": "/srv/snapshots/snapshot-431988000-HASH.tar.zst",
  "scratch": "/srv/replay/live-work",
  "output": "/srv/replay/live-archives",
  "first_epoch": 1000,
  "last_epoch": 1001,
  "poll_ms": 1000,
  "stall_secs": 300
}
```

`last_epoch` is inclusive. Omit it for continuous operation. Supported epochs
are 1000 through 1000000. Epoch 1000 starts at slot 432000000, so the example
uses a full snapshot from epoch 999. The poll interval accepts 250–30000
milliseconds and the stall timeout accepts 30–86400 seconds. The example
uses the defaults for both.
Pin the exact plan bytes and executable in the supervisor. The standalone
invocation for an isolated run is

```sh
PLAN=/srv/replay/live.json
DIGEST=$(sha256sum "$PLAN" | cut -d' ' -f1)
jetstreamer-node --live-rooted "$PLAN" "$DIGEST"
```

Choose one owner. The node takes directory locks and refuses a changed plan,
overlapping paths or disabled snapshot verification. It loads a verified
mainnet genesis and snapshot, replays the warmup interval, and carries the Bank
across epochs. A skipped tail requires an actual rooted successor naming the
last produced block as its parent. The successor belongs to the next archive.

## Account write numbers

In a live archive, `write_version` is the zero-based ordinal of the update
within the epoch. The sequence includes pre-transaction writes, each
transaction's updates in ledger order, and post-transaction writes. Before
encoding a rooted block, the node checks that notifications cover the entire
Agave write counter interval from Bank creation through freeze exactly once.
Writes to the same account must retain their execution order. Independent
batches may reserve counter ranges in either order.

The validator's snapshot can carry a different starting counter. On restart
the first new ordinal comes from the number of updates in durable buckets.
The original header, including creation time and bootstrap identity, remains
part of the archive. A separate, freshly created archive can have a different
creation timestamp.

## Progress, restart and retirement

* During active replay, `SCRATCH/live-progress.json` identifies
  `OUTPUT/epoch-N.jet.partial`. Only `flushed_slot` (inclusive) and
  `flushed_bytes` describe the durable prefix. The replayed `recorded_slot`
  and validator's `finalized_slot` may be ahead. Wait for nonzero
  `flushed_bytes` before publishing any prefix. Eight slots form a bucket.
  The progress file can be absent during bootstrap, restore or cutover.
* Restart with the same plan, revision, output and scratch directories.
  Preserve `live-plan.sha256` and `live-checkpoint.json`. The node can choose
  a newer full snapshot in the ledger root up through the checkpoint's last
  produced block. Keep the initially pinned snapshot accessible as well.
  Recovery checks the checkpoint metadata checksum, replays the Bank and
  verifies the terminal Bank, prefix hash and inode before discarding any
  unpublished tail. The checksum covers the write count, slot cursor and
  chain anchors. A partial without an acknowledged prefix is preserved
  separately. Budget space for a separate replay tree per
  restored snapshot. No previous snapshot tree is automatically retired.
* At close the node syncs the index and footer, renames the same inode to
  `epoch-N.jet`, and installs `epoch-N.jet.sha256` and `live-N.json`.
  A pending close is recoverable, including after the rename. The receipt
  binds the SHA-256 of the archive and encoded provenance, chain edges, frozen
  Bank and snapshot hashes, counts, plan and build revision. It establishes
  producer closure only. Full independent reader checks, authoritative
  boundaries, corroboration and publication are separate supervisor steps.
* Keep the local pair until the supervisor authorizes retirement. If both
  archive and checksum are gone, restart requires the original `live-N.json`
  and an owner-only, single-link, read-only `live-N.retired.json` issued by
  the supervisor with schema `jetstreamer-live-retired-v1`, `epoch`,
  `plan_sha256`, `receipt_sha256`, `archive_sha256`, `verification_sha256`,
  `landing_sha256` and `corroboration_sha256`. The producer checks these
  references locally. It cannot independently certify remote storage.

## Offline regression tests

```sh
cargo test --locked --offline -p jetstreamer-node --bin jetstreamer-node live_rooted
cargo test --locked --offline -p jetstreamer-node --bin jetstreamer-node horizon::tests
```

The tests build temporary primary and secondary Blockstores with Merkle shreds,
a signed transfer, a delayed transaction status and an independent reference
Bank. They also compare every byte of an interrupted dense epoch against an
uninterrupted run with the same opening header, simulate a reset counter
and reordered reservations, and check receipt recovery.
Mainnet catch-up rate, retention needs and future Agave protocol changes
require separate qualification on the intended host.
