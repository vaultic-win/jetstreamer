# Retained v1.6.25 candidate through 98,265,248

The worker patch is ready for its isolated native-build window independently of the current replay. It adds a separate exact Cargo feature, fixes the bootstrap to 98,217,355, keeps the existing predecode batch guard and rejects entries from 98,265,249 onward. Old feature selectors keep their original limits. The parent patch binds every field of each of the six previous Banks and checks the terminal accounts hash and PoH blockhash. Three required Rust/JSON inputs come from actual predecessor closure. This source package deliberately contains no guessed values for them.

Root can apply these deltas on an integration checkout based on `0702e4954c5e7bde508bfc59462dbffc045d138a` after reviewing the source changes. The preceding source commit `1a1344f425656300bce1363747485c8a8bcbfe5c` supplies the checkpoint names. The patch files themselves are inert. The seven tracked source paths they modify have zero intersections with each of the 295 roster, 112 collector and 668 fleet input maps from E266 (804 unique). Recheck the actual integration tip. Existing service kits have endpoint-specific paths, source proof digests, package owners and enrollment; clone the relevant preparation/acceptance controls for this endpoint before invoking native compilation.

## Worker first

Run the source checks in this directory; these do not start compilers:

```sh
/usr/bin/python3 -IB test_retained.py
/usr/bin/python3 -IB recipes.py worker
/usr/bin/python3 -IB recipes.py parent-template
```

Use a clean integration worktree, with `src` set to the absolute directory containing this README. The following source commands are for root at integration time.

```sh
git apply --check "$src/worker.patch"
git apply --index "$src/worker.patch"
```

Commit the bounded worker and record its merged source revision. Materialize the exact Git blobs in the isolated worker compiler image. Reuse the previously accepted bounded controls in `epoch227_98257605_worker` as the donor for the new service, compiler custody checks, source group and collector. It proves the offline checkout of Solana at `7de8a55b54d3e11058b82f9483bb405d143b455c`. The proposed new independent kit root is `/var/lib/jetstreamer/horizon227-98265248-worker-build-dec12-v1`. The old kit pins old source/plan hashes and is not a dispatcher for this candidate. Root owns integration, publication and fresh compiler admission.

The native compiler's working directory is `/tmp/exact-source/historical-runtime/v1_6_25` inside its private namespace. `recipes.py worker` prints the exact 11 argv arrays and isolated environment. Build the production worker once with Rust 1.51.0, then run five exact selectors for the new feature and five for the incumbent. Four compiler CPUs and the donor's 28 GiB RAM limit (8 GiB tmpfs inside it), 320 MiB persistent output and 500-second unit bound are a proposed profile only. Require each expected test to execute exactly once, preserve the production executable before and after testing, and bind all command logs, source revision, artifact SHA, invocation, PID 1 success and drain in the accepted worker build.

## Closure and parent source

The predecessor closed at slot 98,257,605. The original strict comparison timed out after 1,710 seconds in invocation `a238f994f2574c51b482f4a0d2a85b1d`. Recovery `cdd0e16bc5374851bbfd365de73b3ac8` used the identical comparison plan. Collector `2f6fbf12a89447a59ea6484e615ae7b7` recorded and drained the result. The binder rechecks the actual failure, both copies of the full verification, the recovered comparison, PID 1 records in order, and the original archive identity. The verified prefix ends at raw cursor 112,232,703,399. The earlier strict overlap ends at 112,208,418,753.

```sh
full_drain_sha=f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65
strict_drain_sha=6f11885de17fcc5ad1b8d28e40cda30b35fd543de507012484eb6eced46d9fca
sudo -n /usr/bin/python3 -IB "$src/test_recovered_prefix.py"
sudo -n /usr/bin/python3 -IB "$src/bind_prefix.py" "$full_drain_sha" "$strict_drain_sha" "$binding_dir"
```

Full PoH must cover 40,250 positions and 37,800 blocks, and strict overlap must match all 32,214 previous positions and 30,300 blocks. Each verifier needs its own invocation and PID 1 success on the correct boot. The root-owned full verifier receipt authenticates the exact private mode-0600 manifest. The strict result must reproduce the old checkpoint table and add the actual terminal tuple. The binder compares all ten checkpoint fields with the actual manifest, plus full raw-range start and end, without any write-version normalization. It also binds the historical snapshot, node and worker through the exact launch/profile and prior strict lineage. A missing receipt, wrong owner, changed byte, different archive or wrong invocation halts before source materialization.

After the binder succeeds, integrate the parent sources in a checkout containing the worker and the checkpoint names:

```sh
git apply --check "$src/parent.patch"
git apply --index "$src/parent.patch"
cp -- "$src/retained_98265248.rs" jetstreamer-node/src/epoch227_checkpoint/
for member in retained_98265248-predecessor.json retained_98265248-checkpoints.json retained_98265248_identity.rs; do
    sudo -n install -m 0644 "$binding_dir/$member" "jetstreamer-node/src/epoch227_checkpoint/$member"
done
git add -- jetstreamer-node/src/epoch227_checkpoint/retained_98265248.rs \
           jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json \
           jetstreamer-node/src/epoch227_checkpoint/retained_98265248-checkpoints.json \
           jetstreamer-node/src/epoch227_checkpoint/retained_98265248_identity.rs
git diff --cached --check
```

Merge and verify the resulting source, then use the same manifest bytes as `predecessor-segment.json` and the 497-byte `../checkpoint-names-retained.txt` as `epoch-hashes.txt` for the new root-owned sealed inputs at `/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1`. The parent requires the native manifest checksum at runtime and compares its decoded contents to the complete manifest in its build. It loads the held snapshot on the unchanged v1.6.25 candidate path and pins its physical size and SHA at initialization. Authenticate the fifth preceding full tuple at 98,249,569 and the actual sixth at 98,257,605 in the new qualified parent; these comparisons include Bank, accounts, PoH, balances, counts, tick completion and raw write cursor.

## Parent qualification

```sh
sudo -n /usr/bin/python3 -IB "$src/recipes.py" parent "$worker_acceptance_sha" "$worker_source_revision"
```

This command checks the accepted worker, all 11 transcript references, ten exact test results and unchanged released binary SHA. Its output supplies the mandatory nonzero `JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256`, parent release and test-build command arrays, fourteen exact test-harness invocations and namespace/build proposals. The template form prints the vectors before worker acceptance with a null worker input and cannot release a binary. Root must bind the actual parent source set, lockfile, worker acceptance and native input seal to its new parent kit. Preserve the previous accepted borrow of the private linker wrapper, exact protocol source equality and hash-checked static RocksDB through the selected cache's dependency and native artifact validation. The incumbent `epoch227_98257605_parent` build, cargo readback and acceptance code is the reference; issue new scope, source and kit seals. Reconcile current compiler mounts and resources separately.

Build with Linux Rust 1.98.0 in the namespace's exact committed workspace, frozen offline Cargo dependencies, separate Cargo home/target and zero swap. Require both manifest-vector builds to return their exact executables. Run all fourteen harness commands including the two explicit `--ignored` fixtures. Add mismatch probes for wrong argv, endpoint, genesis/snapshot, checkpoint file, predecessor, worker and an unknown-ten-field mutation. Reuse the donor workerless startup and namespace qualification with the new paths. Require the new `--epoch227-98265248-retained-capability` to return the correct worker, overlap 98,257,605, candidate terminal accounts `DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV` and blockhash `Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH` while reporting worker_started=false.

The subsequent production handoff still needs endpoint-specific guard/launcher/native roster qualification, full-roster admission and capped private output. A successful candidate replay needs full verification of 47,893 positions and a fresh strict comparison of the 40,250-position prefix. Those operational controls remain with root.

The existing 98,257,605 production parent explicitly rejects `JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR`. Its terminal archive and compact index mappings therefore do not establish a native restart payload. The paid single-copy 98,217,355 snapshot remains the known eligible input. The shorter GCS route has no exact held payload in the named source/holding records used here; both pinned authenticated metadata reads previously returned noninteractive reauthentication. An already-receipted exact payload or refreshed pinned ingress plus a successful consensus/cursor comparison would reopen that route.
