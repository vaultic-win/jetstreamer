# Epoch 212 parent for slots 91,635,542 through 91,677,935

This kit qualifies only a parent binary. It makes no reservation, starts no replay, and conveys no publication authority. The new interval contains 6,000 blocks and 886 skipped positions. The full retained interval contains 37,000 blocks and 5,394 skips. The next strict comparison covers 35,508 earlier positions and requires the six genuine checkpoint tuples from the predecessor. Its cold write range is [92,024,232,604, 92,103,290,853). The prospective terminal Bank hash is still unknown.

The parent uses the same Rust 1.98.0 toolchain, empty feature set, two frozen Cargo vectors, linker wrapper, static RocksDB archive, 1,171 registry packages and 17 prior selectors as the accepted parent at 91,671,049. Two new Rust fixtures bring the total to 19. Five selectors use `--ignored`. The new host fixture reopens the 14 captured finalized pages and three boundary headers under readonly home protection. It checks the 24,900 and 6,100 earlier finalized blocks plus the 6,000 new blocks against the compiled bitmap and verifies every position against the original slot-to-CID index. Only the three established compact-index collisions are excluded. The compiler checks the index identity and digest before and after the harness. The worker stays at `3f5e8efe` and never executes here.

## Cache custody

The E212 compiler recipe and the last image writer have separate receipts. E212 parent drain `51743b21` recorded 5,605,908,480 allocated bytes. The later E229 fifth parent opened that exact image in place. Its target custody `28fa0dc8` binds the old E212 receipt, allocation, device 66305, inode 4084181 and filesystem UUID `2ec1357b-d0b1-4310-8558-abca28cb2272`. Its verified drain `ec69df46` recorded 5,816,406,016 allocated bytes. This explains the first copy's refusal before any staging. Retain the original failed scope and both builds. The new copy uses its own v2 scope.

The copy checks the E229 invocation, capability, source manifest, seven resolved features, three exact tests, worker proof, drain and PID 1 evidence. The original inode's mtime and ctime must both equal 1797057302761111442 ns, 4,193,558 ns before the PID 1 success cursor. The original must be unmounted and free of consumers. Under a fresh fit and the shared lock, a read-only descriptor checks the original UUID, filesystem and all 1,840 E229 Cargo products. Seven additional hashes cover the E229 build stream, dependency file, build-script output, static RocksDB archive, both historical E212 streams and the distinct E212 harness. All 1,847 checks are mandatory. The E229 parent occupies the release path. Both retained external parent binaries must still match their own receipts.

The copy uses a distinct inode and UUID. Before changing its UUID, the copy's full digest must equal the original. Preserve both originals and the retained worker. E229 settings never enter the E212 build. Cargo may rebuild the protocol crate. If it retains an earlier dependency path, the only permitted spelling is the exact protocol-schema include from the E229 checkout. The E229 release manifest shows it rebuilt the crate. Both new E212 Cargo runs must report those same artifacts fresh if the alias is present. The exact rlib and rmeta hashes, all three source hashes, historical manifests, both relevant checkouts and unmounted image must agree. An older E212 alias or any other foreign path stops verification.

## Handoff and timing

The owner publishes the combined detached revision on `origin/account-updates` and verifies branch containment and current compiled inputs before use. Keep the build checkout detached and clean. The release binding is the accepted fifth-229 native and fleet pair. The E227 controller must be absent in the actual fresh census. The existing qualified projector takes its empty branch and leaves any real strict verifier and all capacity charges intact. A different reporting generation with changed controls needs a reviewed binding update.

The original Cargo log measured 220 seconds for release and 245 seconds for the harness build. Allow about 8–10 minutes for a comparable warm-cache compiler including focused tests, plus separate copy, census, metadata sealing and readback time. The hard maximum remains 1,200 seconds plus 180 seconds of deadline headroom. Admission requires more than 1,380 seconds until the next routine observation, checked again inside the lock. The independent clone can be prepared earlier with more than 360 seconds left. The copy uses 1 GiB without swap and budgets 12 GiB plus 16 MiB on disk. The compiler uses 28 GiB without swap including an 8 GiB temporary filesystem, 20–21 with siblings 84–85 protected, the still-unallocated fraction of the 12 GiB image, and 256 MiB for output and receipts.

Use the operator-supplied completed observation path and its actual accepted SHA-256. Version 996 is an offline fixture only. Its compiler window ended at 10:55:12 UTC and its copy window ended at 11:12:12 UTC. Both steps need a later eligible observation with the qualified native and fleet pair. No step below polls for a new observation.

## Owner commands

Run the offline review on this host from the clean integrated checkout. The historical v996 completion serves as a test fixture. All live admission commands need the selected current completed report.

```sh
ROOT=/home/ubuntu/.jetstreamer-private/foundation212-parent-copy-fix-v996-dec12
OPS="$ROOT/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_parent"
V=/var/lib/jetstreamer
REV=$(git -C "$ROOT" rev-parse HEAD)
NATIVE="$V/horizon229-98989414-controls-fifth-v995-dec12-v2-native/native-roster-release.json"
NATIVE_SHA=df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa
DONOR="$V/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json"
DONOR_SHA=ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07
SOURCE=/home/ubuntu/.jetstreamer-private/epoch212-91677935-source-dec12-v1/source.json
SOURCE_SHA=ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34
CUSTODY="$V/horizon212-91677935-cargo-clone-dec12-v1/custody.json"
CONTROL="$V/horizon212-91677935-parent-build-dec12-v1/controls"
STAGE=/home/ubuntu/.jetstreamer-private/epoch212-91677935-parent-stage-v996-dec12-v2
sudo -n /usr/bin/python3 -IB "$OPS/test_metadata.py" -v
```

Set `REPORT` and `REPORT_SHA` to the actual accepted completion before the copy. Confirm timing with the campaign owner. The scope constrains memory before the census. The script applies the CPU affinity after the fitter confirms the cores are free and before copying.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation212-91677935-cache-copy-v2.scope \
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
