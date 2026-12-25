# Historical full snapshot compatibility

The mainnet full archive at slot 431981560 has legacy Bank epoch zero and an
empty RentCollector. The slot belongs to epoch 999. The old loader trusts both
fields until it has built the index. The historical node now checks the archive
before extraction. A stock build rejects the retired fields. The live snapshot
probe and live backend continue to require a compatible legacy Bank.

The [Agave 4.1 serializer](https://github.com/anza-xyz/agave/blob/v4.1.0/runtime/src/serde_snapshot.rs)
writes zeroes into the retired fields. The [Agave 4.1 Bank loader](https://github.com/anza-xyz/agave/blob/v4.1.0/runtime/src/bank.rs)
reconstructs them from the schedule and the rooted Rent sysvar. The version
marker 1.2.0 alone cannot identify the writer.

## What reaches a .jet archive

The Bank's cached epoch and RentCollector belong to the input snapshot. Older
snapshots supply their original values. Only the pinned retired layout takes
the reconstruction path. Neither cache occupies any bytes in V1 or V2 archives.

The archive header and first block identify the **output** epoch. For example,
a snapshot from epoch 999 can seed an archive for epoch 1000. Account writes
also carry their own `rent_epoch`. Preserve that value exactly, including zero,
ordinary epoch numbers and `u64::MAX`. The snapshot layout cannot predict it.

The [archive regression](../tests/snapshot_archive_fields.rs) checks the size
of the epoch notification before compression and reads back account metadata
for both wire versions at epochs 229 and 1000.

## Separate historical node build

Use a clean checkout of the approved revision. Keep the runtime copy outside
the repository in a private build directory on the designated volume. Run the
following from the repository root with TMPDIR and CARGO_TARGET_DIR set to
private absolute build paths. The patch applies solely to this node build.
Leave the shared vendored runtime, Cargo configuration, lockfile, and R2
publication reader unchanged.

```bash
set -euo pipefail
umask 077
: "${TMPDIR:?}" "${CARGO_TARGET_DIR:?}"
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD:vendor/solana-runtime-3.1.12)" = 73d43b9fbab0d737d780ce7d7d8dec6688f5084c
runtime="$(mktemp -d "$TMPDIR/snapshot-runtime.XXXXXXXX")"
git archive HEAD:vendor/solana-runtime-3.1.12 | tar -x -C "$runtime"
source_dir="$PWD/jetstreamer-node/snapshot-compat"
(cd "$runtime" && git apply --check "$source_dir/runtime.patch" && git apply "$source_dir/runtime.patch")
cp "$source_dir/rooted.rs" "$runtime/src/serde_snapshot/rooted.rs"
(cd "$runtime" && sha256sum --check "$source_dir/runtime.sha256")
override="patch.crates-io.solana-runtime.path=\"$runtime\""
JETSTREAMER_ROOTED_SNAPSHOT=1 cargo --config "$override" test --locked --offline \
  -p jetstreamer-node --bin jetstreamer-node -- --test-threads=1
```

Use the same override and build variable for the separately reviewed release
build. Keep the actual compiler inputs, features, source revision, binary hash,
test record and distinct generation profile with the release. A missing override
with the variable set is a compile error. Neither setting is needed by a stock
node. The opt-in call is scoped to the synchronous load of the pinned full
archive on one thread. Its temporary state is cleared even on errors.

## Review before use

Run the separately built historical image against the canonical absolute path
of the second attempt's retained full archive. Write the result to a fresh
private file outside the campaign.

```sh
(umask 077 && set -C && "$ROOTED_NODE" --probe-rooted-snapshot "$A2_SNAPSHOT" > "$HEADER")
```

This bounded header read checks the archive name, length, retired layout and
file identity before and after the read. Keep the exact JSON bytes. Expect
`jetstreamer-rooted-snapshot-header-v1`, 421344 storage slots, stored epoch
0, scheduled epoch 999, zero legacy rent and `bank_verified` false.
The [supervisor review](../../generation-supervisor/E1000-restore.md) compares
the observation with the earlier acquisition record. The probe does not
recompute the archive digest, extract accounts or certify the Bank. The stock
loader and live snapshot probe continue to reject this retired layout.

Bind the exact GCS generation 1783867713260395, 108260267354 bytes,
SHA-256 `23be3d211dfda484fd8b0649f589516edcefb010bdfc881e1de28b0a2b8c64fc`
in the usual acquisition and custody checks. The node also requires mainnet
genesis and the exact archive slot and accounts hash. Use fresh private scratch.
The compatibility code never edits archived Bank or account bytes. It requires
a full recomputed accounts lattice hash and checks the rooted Clock, EpochSchedule
and Rent before constructing the Bank. The ordinary Bank hash, stakes, status
cache, bootstrap and replay checkpoints remain mandatory.

The synthetic tests exercise the retired layout, real index construction and
directory loading. They cannot certify the producer version, actual bootstrap,
active feature set or cross-epoch replay. Check those separately, including
feature changes around the epoch boundary. Bind the fresh archive provenance
and independent boundaries in the approved reader plan. Require matching full
playback, remote readback and conditional publication before claiming delivery.
This code grants no retry, cleanup or runtime transition.

## E1000 loader compatibility

A successful snapshot restore alone does not qualify the execution environment.
For the third attempt's warmup mismatch at slot 431984064, see the
[isolated sBPF v3 producer and loader checks](sbpf/README.md). Its build profile
and release review are separate from those of the first rooted build.
