# Compute a tip reader's provenance SHA-256 offline

Use `tip-provenance` to prepare the `provenance_sha256` field of a
[boundary plan](../../generation-supervisor/TIP-replay.md#3-establish-independent-reader-expectations)
for one epoch from 1000 through 1000000. Run it separately for each producer.
The Cargo example leaves the `compare_tip` executable and its CLI unchanged.

The tool checks the SHA-256 of the exact JSON input bytes against an
independently approved digest. Obtain that digest through the review process.
Computing a fresh pin from unreviewed input would defeat this check. The tool
cannot authenticate the approval, verify the producer build or prove Bank
state. Never take inputs from a candidate archive, its metadata or its receipts.

## Approve the build and initial Bank

For an epoch 1000 CAR singleton, prepare a JSON document using this template.
Replace all angle-bracket placeholders with reviewed values. The slot is a
JSON integer. The compact or formatted document must fit in 8192 bytes.

```text
{
  "schema": "tip-provenance-v1",
  "epoch": 1000,
  "node_version": "<node CARGO_PKG_VERSION>",
  "build_revision": "<JETSTREAMER_BUILD_REVISION>",
  "build_rustc": "<JETSTREAMER_BUILD_RUSTC>",
  "build_target": "<JETSTREAMER_BUILD_TARGET>",
  "genesis_hash": "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
  "origin": {
    "kind": "car",
    "slot": <approved bootstrap slot in epoch 999>,
    "snapshot_hash": "<approved base58 snapshot accounts hash>"
  }
}
```

Use the approved **producer's** exact build values. [The node build script](../../jetstreamer-node/build.rs)
records the full revision including any dirty suffix, or a `package-VERSION`
fallback. Review source and binary correspondence independently, especially
for a fallback. `build_rustc` is the `rustc `, `commit-hash:` and `host:` lines
of the producing compiler's verbose version, joined in order with `; `.
`build_target` is Cargo's target, which may differ from the compiler's host.
The tool appends `; target=TARGET` exactly once. It never inspects local Git,
the current compiler or an executable to infer any of these fields.

* **CAR** uses the reviewed manifest's exact bootstrap record. For E1000 its
  slot is in `[431568000, 432000000)` and at or before the first block's parent.
  The first block's parent must be checked independently.
* **Rooted CAR** requires the [separately built historical node](../../jetstreamer-node/snapshot-compat/README.md)
  for E1000. Use the exact origin below and a clean, nonzero, 40-character
  lowercase Git revision. Confirm the producer was built with
  `JETSTREAMER_ROOTED_SNAPSHOT=1` and the reviewed runtime patch. Retain the
  binary digest, compiler inputs and test transcript with the approval.
* **First live epoch** uses the capture plan's independently verified original
  full snapshot. For capture starting at E1000, replace only `origin` with
  `{"kind":"live-snapshot","first_epoch":1000,"slot":SLOT,"snapshot_hash":"HASH"}`.
  The slot is in `[406080000, 432000000)`. A later restore used to warm up
  a resumed stream leaves the original header intact.
* **Later live epoch** uses the last produced parent Bank from the preceding
  epoch. For E1001 after starting capture at E1000 set `epoch` to 1001 and use
  `{"kind":"live-carried","first_epoch":1000,"parent_slot":SLOT,"parent_snapshot_hash":"HASH"}`.
  Obtain the actual slot and `bank.get_snapshot_hash().0` independently.
  Skipped tail slots can move the parent earlier. The frozen Bank hash and
  finalized RPC blockhash cannot substitute for this snapshot hash. If it is
  unavailable, leave the expectation unapproved.

### Rooted CAR origin for E1000

Replace the template's `origin` with this object.

```json
{
  "kind": "car-rooted",
  "slot": 431981560,
  "snapshot_hash": "CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY"
}
```

The tool checks the slot and base58 accounts hash. Independently verify the
archive's GCS generation `1783867713260395`, length 108260267354 bytes and
SHA-256 `23be3d211dfda484fd8b0649f589516edcefb010bdfc881e1de28b0a2b8c64fc`.
These three custody checks are outside the V1 envelope. The selected origin
determines the profile even if another producer uses the same snapshot.

### E1000 with the historical sBPF v3 loader

For the [isolated sBPF producer](../../jetstreamer-node/snapshot-compat/sbpf/README.md),
use the same rooted CAR slot and accounts hash, changing the origin kind
to `"car-rooted-sbpf"`. Use the exact new producer revision and toolchain.
Verify both build settings and the private lockfile against the approved
release. The profile is `old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3`.
This recipe is limited to E1000. The default and earlier rooted profiles
remain distinct, even when the input archive is identical.

### E1000 with Vote authorization and delayed commission

For the [historical Vote producer](../../jetstreamer-node/snapshot-compat/vote/README.md)
select `"kind":"car-rooted-sbpf-vote"` with the same pinned E1000 slot
and snapshot hash. Require the producer's new clean revision and verified
toolchain, all three build settings, the private lock and the exact node
image. This profile adds `-vote-v1` after `-sbpf-v3`. It binds neither
a live source nor any later epoch. Retain the approved reader and every
boundary record. Change only the E1000 provenance and its plan references.

### E1000 Vote proof profile

For the proof build, use `"kind":"car-rooted-sbpf-vote-proof"` with the same
E1000 slot and accounts hash. Supply the producer's clean 40-character Git
revision and verified toolchain. The profile is
`old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1`.
Pin the new approval JSON separately from the earlier Vote input.

### E1001 with the separate proof build

Use `"kind":"car-rooted-e1001"` only with the qualified E1001 build. Set
`epoch` to 1001 and use the actual clean producer revision. This profile
adds `-e1001` to the E1000 Vote proof profile. It accepts only the final
E1000 root checkpoint at slot 432431795 with snapshot hash
`4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC`. Verify the compressed
archive separately against the pinned generation and checksums.
The digest identifies the build and expected input. The replay must
still verify the restored Bank and all E1001 checkpoints.

### E1002 with the loader minimum

Use `"kind":"car-rooted-e1002"` and `epoch` 1002 with the independently
reviewed [E1002 build](../../jetstreamer-node/snapshot-compat/extend/README.md).
The E1000 Vote proof profile gains the suffix `-e1002`. Pin the exact
producer revision, slot 432832020 and accounts hash
`8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui`. Check the versioned
snapshot separately. Only replay can establish the SIMD-0431 activation
and verify the restored Bank.

### E1003 inflation commission

Use `"kind":"car-rooted-e1003"` with epoch 1003, the exact
[E1003 producer](../../jetstreamer-node/snapshot-compat/commission/README.md)
revision and profile suffix `-e1003`. The snapshot slot is 433284232 and
the accounts hash is `N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb`.
Verify the versioned archive independently and require the replayed Bank
to activate SIMD-0291 at 433296000.

### E1004 with commission already active

Use `"kind":"car-rooted-e1004"` with epoch 1004, the exact producer
revision and profile suffix `-e1004`. Use slot 433688166 and accounts
hash `2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS`. Require the
original SIMD-0291 activation at 433296000 in the restored Bank and
across the epoch boundary. This profile covers only E1004.

### E1005 with SIMD-0337 activation

Use `"kind":"car-rooted-e1005"` with epoch 1005, the exact producer
revision and profile suffix `-e1005`. Use slot 434139094 and accounts
hash `2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8`. Check the
canonical SIMD-0337 feature account on the frozen E1004 parent and
its activation at 434160000 in the first E1005 Bank.

### E1006 with validator admission

Use `"kind":"car-rooted-e1006"` with epoch 1006, the exact producer
revision and profile suffix `-e1006`. Use slot 434589727 and accounts
hash `2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov`. Check the prior
SIMD-0337 activation and the pending validator admission ticket on the
frozen parent. Require SIMD-0357 active in the first Bank at 434592000.
See the [admission tests](../../jetstreamer-node/snapshot-compat/admission/README.md).

### E1007 with validator admission already active

Use `"kind":"car-rooted-e1007"` with epoch 1007, the exact clean producer
revision and profile suffix `-e1007`. The E1006 terminal snapshot has slot
434990666 and accounts hash `GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh`.
Verify GCS generation `1785128434331578`, length 108201030476 bytes and
checksums independently. Require SIMD-0337 active since 434160000 and
SIMD-0357 since 434592000. After processing transactions, check the frozen
Bank at 435455999 for a pending LTDS request. E1007 cannot establish
activation in E1008.

### E1008 and fees-only transactions

Use `"kind":"car-rooted-e1008"` with epoch 1008, the exact producer revision
and profile suffix `-e1008`. Check the snapshot at slot 435441013 against
accounts hash `6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku`,
GCS generation `1785310206786031`, size 108317951967 bytes and both source
checksums. Verify the pending LTDS request on the frozen parent and its
activation on the first Bank at 435456000. At 435887999 verify the pending
request to raise the block limit in the next epoch.

### E1009 block limits

Use `"kind":"car-rooted-e1009"`, epoch 1009, the exact producer revision
and profile suffix `-e1009`. Verify the E1008 snapshot at 435841528 against
accounts hash `HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr`,
generation `1785493349213869`, 108485662072 bytes and the source checksums.
Require the pending SIMD-0286 request at 435887999 and the stored activation
at 435888000. Check the [Bank limits](../../jetstreamer-node/snapshot-compat/block_limit/README.md)
through the final freeze.

### Historical backfill after E1000

For E1001 through E1034, use `"kind":"car-rooted-build"` only if the
separately reviewed rooted binary is reused with an ordinary compatible
snapshot from the preceding epoch. Supply the actual new snapshot's
`slot` and `snapshot_hash` as for CAR and the exact clean 40-character
build revision. The binary selects its generation profile at compile time,
so the suffix `-rooted-snapshot-v1` remains in the provenance even though
the historical Bank conversion is restricted to the E1000 bootstrap.
The ordinary binary continues to use `"kind":"car"`. Neither recipe proves
the new snapshot is compatible or permits weakening Bank verification.

## Compute each digest

From the repository root, with cached dependencies and the approved input
paths and lowercase SHA-256 pins already supplied, run

```sh
cargo run --offline --locked --quiet --manifest-path tools/compare-tip/Cargo.toml \
  --example tip-provenance -- --approval-sha256 "$CAR_APPROVAL_SHA256" < "$CAR_APPROVAL"
cargo run --offline --locked --quiet --manifest-path tools/compare-tip/Cargo.toml \
  --example tip-provenance -- --approval-sha256 "$LIVE_APPROVAL_SHA256" < "$LIVE_APPROVAL"
```

Each successful invocation prints one lowercase SHA-256 digest. Errors exit
nonzero without a digest. The result covers the full
[encoded Horizon V1 envelope](../../jetstreamer-horizon/src/archive/provenance.rs),
including its magic and version. It binds the verified `agave-v3` descriptor,
observed transaction metadata, bootstrap, all 432000 slots starting at
`epoch * 432000`, and the producer's generation profile. Ordinary CAR uses
`old-faithful-to-horizon-v2`, rooted CAR uses
`old-faithful-to-horizon-v2-rooted-snapshot-v1` and live uses
`rooted-blockstore-v1`. Use each result only for that producer's reader.
The approval digest pins the JSON and serves a separate purpose.

For a rooted restore handback, copy the existing E1000 expectation to a fresh
path and change only `provenance_sha256` to the result. Preserve every boundary,
evidence pin and any successor. Copy the reader plan to a fresh path and update
only `epoch_expectations["1000"]` with the new path and file SHA-256. Bind that
plan's own file SHA-256 and the computed provenance digest separately in the
operator qualification. The calculation grants no authority to retry.
