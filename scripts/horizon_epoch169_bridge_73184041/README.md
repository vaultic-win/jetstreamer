# Private epoch 169 archive bridge

This exact candidate starts from the generation-bound snapshot at slot 73,184,041 and writes slots 73,184,042–73,238,440. The selected stopped prefix ends at 73,184,041, and the verified hourly archive starts at 73,238,441. The bridge includes 6,486 positions also present in complete physical buckets of the stopped prefix.

The restored archive is generation 1634787428884936, length 2,069,409,395 bytes and SHA-256 `2c2addcfa16d757ab6a885656e1a7e4da5ce1da6c39aa4d9de348cb348b03990`. The immutable intake closure SHA-256 is `8a121f4c8d1f503193c8f4ecb08fa276535ca06b4b331cf164efcf3e1d2d60d3`. The stopped prefix has original SHA-256 `af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4`. Its first child witnesses left Bank `DrW7vcEKy19m4ymD5F7MnexqbKz4q4t3jLpqAApZ6v1E` and parent PoH `3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz`. The first right hourly archive SHA-256 is `2f6b6619be61893821384dd455ca641cc12f94c5307b6360ae734bbcfb1620d2`. The retained strict verifier recomputed its 6,100 blocks from the right checkpoint with zero mismatches. The right native tuple is embedded in the candidate parent.

## Build the standalone verifiers

Use a clean checkout at the exact published source commit, with a fresh fetch of `origin/account-updates`. The builder checks commit ancestry, the local bytes of every explicitly included repository source, the locked workspace source for the cached reader and protocol crates, and the SHA-256 of each direct cached object. It emits both the binary and a digest-bound build receipt. The cache inputs came from the v1.5.6 epoch 169 signed-tail release build. The standalone verifiers do not link that replay worker.

```sh
git -c gc.auto=0 fetch --no-tags origin account-updates
bridge_source=$(git rev-parse HEAD)
bridge_cache=/home/sol/.jetstreamer-private/anza-epoch169-signed-tail-build-20261202/target/release
bridge_tools=/home/sol/.jetstreamer-private/epoch169-bridge-verifiers
mkdir -m 700 "$bridge_tools"
python3 -IB scripts/horizon_epoch169_bridge_73184041/build_cached.py \
  verify_left_prefix "$bridge_source" "$bridge_cache" "$bridge_tools/prefix"
python3 -IB scripts/horizon_epoch169_bridge_73184041/build_cached.py \
  probe_bridge_bank "$bridge_source" "$bridge_cache" "$bridge_tools/probe"
```

An explicit `--fixture` argument permits the same build from a local commit and runs the included small unit fixtures. That receipt records `published_source_bound: false`. Use fresh destination directories on every build.

## Qualify the stopped prefix

Seal `verify-left-prefix` from the published-source receipt. Run it in a priced private, non-restarting service with a 64 MiB process stack, one CPU, 2 GiB MemoryMax, zero swap, low I/O priority, private network and a three-hour cap. Bind its original source read-only. The command is the sealed binary with no arguments. Directly managed execution can set `LimitSTACK=64M` in the service. The same process limit under a shell is `ulimit -S -s 65536`.

```sh
/run/horizon-169-bridge-73184041/verify-left-prefix
```

It hashes the 50,432,191,681 original source bytes, reads the virtual selected archive from slot 73,008,000 through 73,184,041, checks native stream and raw cursor ordering, and emits one JSON proof. It creates no archive copy. Obtain the exact process exit and output from the service before sealing the stdout as `PREFIX_PROOF.json`.

## Fund the candidate build and restore-only probe

The baseline worker is the v1.5.8 runtime source at published commit `807a0ba0603a1fa588307940b84554916c901144`. Compare `historical-runtime/v1_5_8`, `historical-runtime/protocol-current` and `historical-runtime/protocol-schema` against that commit before applying the intentional worker scope patch. The retained left and right worker executable digests differ. The bridge worker needs its own sealed executable.

Use the normal serial build reservation, exact source mode and separate campaign cache targets. The old release-link plan under `/var/lib/jetstreamer/horizon_runtime_data/epoch169-hourly-release-1795425524098156521/RETAINED_RELEASE_LINK_INPUTS.json` is the reference for reusing qualified cached v1.5.8 link inputs. For locked Cargo builds, use the following scope.

```sh
CARGO_TARGET_DIR="$bridge_worker_target" cargo +1.49.0 test --locked --release \
  --manifest-path historical-runtime/v1_5_8/Cargo.toml \
  -p jetstreamer-historical-worker-v1-5-8 --bin jetstreamer-historical-worker-v1-5-8 \
  --features epoch169-v1-5-8-bridge-73184041 \
  epoch169_bridge_is_bound_to_its_snapshot_and_exact_interval
CARGO_TARGET_DIR="$bridge_worker_target" cargo +1.49.0 build --locked --release \
  --manifest-path historical-runtime/v1_5_8/Cargo.toml \
  -p jetstreamer-historical-worker-v1-5-8 --target x86_64-unknown-linux-gnu \
  --features epoch169-v1-5-8-bridge-73184041
CARGO_TARGET_DIR="$bridge_parent_target" cargo +1.98.0 build --locked --release \
  -p jetstreamer-node --bin jetstreamer-node --features epoch169-v1-5-8-bridge-73184041
```

Release the sealed new worker for a priced two-CPU, 56 GiB cgroup, 44 GiB noswap scratch, private-network restore-only probe. Use an empty, immutable ledger directory with the sole bound genesis archive `genesis.tar.bz2`, an empty private scratch mount and a 20-minute cap. The snapshot and custody paths are built into the probe. Bind them read-only.

```sh
/run/horizon-169-bridge-73184041/probe-bridge-bank \
  /run/horizon-169-bridge-73184041/v158-worker "$bridge_worker_sha" \
  "$bridge_probe_ledger" "$bridge_probe_scratch"
```

The only worker requests are Hello, Initialize, FreezeCheckpoint and Shutdown. The probe checks the left Bank witness, exact PoH, archive accounts hash, zero writes and natural shutdown. After checking the exit and scratch drain, seal its one JSON stdout record as `BOOTSTRAP_PROOF.json`. Place the root-owned, singly linked, non-writable prefix and bootstrap proof files under `/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1`. Supply their exact SHA-256s in `HORIZON169_BRIDGE_PREFIX_PROOF_SHA256` and `HORIZON169_BRIDGE_BOOTSTRAP_PROOF_SHA256` only after controller admission.

## Guarded replay

In `horizon-qualify-169-bridge-73184041-20261202-v1.service`, use the sealed parent and same worker as the probe. Bind the genesis archive and the existing epoch 168 and 169 compact indexes read-only. Make the fresh v158 destination and scratch separate from the stopped sources. The parent rechecks the actual worker digest, copies and checks the exact snapshot bytes, then proves the fresh Bank tuple before its first replay entry. The terminal consensus tuple must match the right-hand manifest. Preserve native write cursors independently across both restarts.

```sh
bridge_dest=/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158
bridge_snapshot=/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst
exec /run/horizon-169-bridge-73184041/jetstreamer-node 169 "$bridge_dest" --verify \
  --qualification-end-slot=73238440 --snapshot-archive="$bridge_snapshot" \
  --epoch-hashes="$bridge_dest/epoch-hashes-169-bridge.txt" \
  --horizon-output="$bridge_dest/epoch-169-through-73238440.jet" \
  --replay-scratch="$bridge_dest/scratch"
```

The manifest names the bootstrap and terminal snapshot files in that order. The terminal is `snapshot-73238440-GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5.tar.zst`. Set the explicit candidate opt-in and sealed worker alias. The launch uses the usual invocation-bound guard and fresh resource quote. The nearby 6,778-slot v1.5.8 run took 82m 33s at two CPUs with 37.9 GiB peak and zero swap. The full bridge forecast is about 11 hours, with a proposed 16-hour cap, 32 GiB new HOME allocation, 56 GiB cgroup memory, 44 GiB noswap scratch and the existing 3.5-million worker VMA limit subject to a new fit. Independent terminal verification and full archive assembly follow the private replay.
