# Epoch 212 parent for slots 91,635,542 through 91,677,935

This kit qualifies only a parent binary. It makes no reservation, starts no replay, and conveys no publication authority. The new interval contains 6,000 blocks and 886 skipped positions. The full retained interval contains 37,000 blocks and 5,394 skips. The next strict comparison covers 35,508 earlier positions and requires the six genuine checkpoint tuples from the predecessor. Its cold write range is [92,024,232,604, 92,103,290,853). The prospective terminal Bank hash is still unknown.

The parent uses the same Rust 1.98.0 toolchain, empty feature set, two frozen Cargo vectors, linker wrapper, static RocksDB archive, 1,171 registry packages and 17 prior selectors as the accepted parent at 91,671,049. Two new Rust fixtures bring the total to 19. Five selectors use `--ignored`. The new host fixture reopens the 14 captured finalized pages and three boundary headers under readonly home protection. It checks the 24,900 and 6,100 earlier finalized blocks plus the 6,000 new blocks against the compiled bitmap and verifies every position against the original slot-to-CID index. Only the three established compact-index collisions are excluded. The compiler checks the index identity and digest before and after the harness. The worker stays at `3f5e8efe` and never executes here.

The accepted parent produced a clean private 12 GiB cache with an independent release and test artifact readback. Its exact unmounted image is the only permitted seed. Require its unchanged identity, allocation, filesystem UUID, historical build/test streams, binaries, and closure. The copy has a distinct inode and filesystem UUID. The deployed original and its qualified parent remain intact. Cargo may recompile any dependency. A foreign source in the final dependency file is accepted only for the single inherited protocol-schema include when both new Cargo runs report the same fresh artifacts. Their exact rlib and rmeta, all three protocol source hashes, both checkouts and the unmounted image must agree with the accepted E212 donor. A different donor path, stale protocol, or any other foreign input stops verification.

## Handoff and timing

The owner publishes the combined detached revision on `origin/account-updates` and verifies branch containment and current compiled inputs before use. Keep the build checkout detached and clean. The release binding is the accepted fifth-229 native and fleet pair. The E227 controller must be absent in the actual fresh census. The existing qualified projector takes its empty branch and leaves any real strict verifier and all capacity charges intact. A different reporting generation with changed controls needs a reviewed binding update.

The original Cargo log measured 220 seconds for release and 245 seconds for the harness build. Allow about 8–10 minutes for a comparable warm-cache compiler including focused tests, plus separate copy, census, metadata sealing and readback time. The hard maximum remains 1,200 seconds plus 180 seconds of deadline headroom. Admission requires more than 1,380 seconds until the next routine observation, checked again inside the lock. The independent clone can be prepared earlier with more than 360 seconds left. The copy uses 1 GiB without swap and budgets 12 GiB plus 16 MiB on disk. The compiler uses 28 GiB without swap including an 8 GiB temporary filesystem, 20–21 with siblings 84–85 protected, the still-unallocated fraction of the 12 GiB image, and 256 MiB for output and receipts.

Use the operator-supplied completed observation path and its actual accepted SHA-256. Version 996 is suitable only while its own deadline allows the requested step. The initial observation was 10:48:12 UTC with a deadline of 11:18:12 UTC. Its compiler window ended at 10:55:12 UTC. Do not reuse that observation for a later compiler. No step below polls for a new observation.

## Owner commands

Run the offline review on this host from the clean integrated checkout. The historical v996 completion serves as a test fixture. All live admission commands need the selected current completed report.

```sh
ROOT=/home/ubuntu/.jetstreamer-private/foundation212-parent-repair-v996-dec12
OPS="$ROOT/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_parent"
V=/var/lib/jetstreamer
REV=$(git -C "$ROOT" rev-parse HEAD)
NATIVE="$V/horizon229-98989414-controls-fifth-v995-dec12-v2-native/native-roster-release.json"
NATIVE_SHA=df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa
DONOR="$V/horizon212-91671049-parent-build-dec12-v1/verified-drain.json"
DONOR_SHA=51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44
SOURCE=/home/ubuntu/.jetstreamer-private/epoch212-91677935-source-dec12-v1/source.json
SOURCE_SHA=ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34
CUSTODY="$V/horizon212-91677935-cargo-clone-dec12-v1/custody.json"
CONTROL="$V/horizon212-91677935-parent-build-dec12-v1/controls"
STAGE=/home/ubuntu/.jetstreamer-private/epoch212-91677935-parent-stage-v996-dec12-v1
sudo -n /usr/bin/python3 -IB "$OPS/test_metadata.py" -v
```

Set `REPORT` and `REPORT_SHA` to the actual accepted completion before the copy. Confirm timing with the campaign owner. The scope constrains memory before the census. The script applies the CPU affinity after the fitter confirms the cores are free and before copying.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation212-91677935-cache-copy-v1.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=360s -- \
  /usr/bin/python3 -IB "$OPS/seed_cache.py" "${REPORT:?}" "${REPORT_SHA:?}" "$REV" "$NATIVE" "$NATIVE_SHA"
```

Use the returned `custody.json` digest as `CUSTODY_SHA`. Confirm scope success and drain. The clone step is single-use. Preserve it across the report boundary. A failed fit gives no authority to start a compiler. The next command prepares and Rust-seals a new immutable kit, with the check-only launcher verifying all credentials, controls, membership, source and admission metadata.

```sh
sudo -n /usr/bin/python3 -IB "$OPS/prepare.py" --revision "$REV" \
  --native-release "$NATIVE" "$NATIVE_SHA" --report-completion "${REPORT:?}" "${REPORT_SHA:?}" \
  --donor-drain "$DONOR" "$DONOR_SHA" --released-custody "$CUSTODY" "${CUSTODY_SHA:?}" \
  --source "$SOURCE" "$SOURCE_SHA" --stage "$STAGE" --seal
```

Refresh `REPORT` and `REPORT_SHA` if a newer report has completed. Use the next eligible report window and keep unregistered work clear of dependent owner censuses.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/launch.py" run "${REPORT:?}" "${REPORT_SHA:?}"
```

After the exact compiler invocation succeeds and the cgroup and mount drain, independently verify the unmounted image, parent, harness, both Cargo streams, all declared products, all 19 test transcripts, the workerless route, source watches and PID 1 evidence.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/verify-drain.py"
```

The resulting `verified-drain.json` is the parent qualification handoff. The next helper, namespace proof, profile, full and strict comparator, roster, collector, fleet and actual replay each require their own binding and qualification. Keep the previous producer and verification evidence and all four original held inputs.
