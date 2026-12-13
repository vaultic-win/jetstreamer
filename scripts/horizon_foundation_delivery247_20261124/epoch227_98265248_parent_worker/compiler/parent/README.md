# E227 parent and independent target through slot 98,265,248

The E227 parent at 98,257,605 supplies the recipe and source lineage.
E231 at 99,950,049 last wrote the shared Cargo image under invocation
`d5c021dfa7114abf88d77805bf96f78f`. Its target custody links back to
E227 invocation `08c5422cc1f74a588d63f6690adf91d3`. V2 stopped after
the fit and before staging because the image allocation changed from
5,576,830,976 to 5,688,086,528 bytes. Keep the original refusal
`227-cache-copy-refusal-v1024-dec13-v2.json` with SHA-256
`bd3d12ad9367e0c1f25fac572032256fa6d2dfef4b205d48fe499db326b2a08d`.

V3 checks both generation receipts and the exact final image stamp.
It rehashes both E231 Cargo streams and all 1,981 final files before
copying the 12 GiB image to a distinct inode and UUID. The two rebuilt
protocol artifacts must match the E231 manifests if Cargo reuses them.
Any later writer requires a fresh custody review.

Only the final operator descendant may be merged into the publication branch.
Keep the private compiler tree, the worker checkout and the parent checkout
at their exact detached revisions. The private tree has seven changes to
existing source files. Public canonical source retains its original bytes.
The separate literal copies under `compiled` bind the actual compiler bytes.
The worker checkout remains fixed at `0b57b334b903e45ce14735429daad8d3ad85f80c`.

## Evidence review

Set the locations once. The review uses only Git source and small closed
metadata. It does not establish current custody or issue a reservation.

```sh
set -o pipefail
P=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
O="$P/foundation227-parent-worker-v1022-dec12"
D="$O/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_parent_worker/compiler"
A="$D/parent"
REV=$(git -C "$O" rev-parse HEAD)
NATIVE="$V/horizon266-115167580-controls-v1020-dec12-v1-native/native-roster-release.json"
RELEASE=894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e
WORKER="$V/horizon227-98265248-worker-build-dec12-v1/accepted-build.json"
CLONE="$V/horizon227-98265248-cargo-clone-dec12-v1/custody.json"
K="$V/horizon227-98265248-parent-build-dec12-v1"
/usr/bin/python3 -IB "$D/worker/test_offline.py"
/usr/bin/python3 -IB "$A/test_build_features.py"
/usr/bin/python3 -IB "$A/test_readback.py"
/usr/bin/python3 -IB "$A/test_offline.py"
sudo -n /usr/bin/python3 -IB "$A/offline_evidence.py" review
sudo -n /usr/bin/python3 -IB "$A/offline_evidence.py" group | /usr/bin/python3 -IB "$A/review_sources.py" "$REV"
```

The actual v1022 fixture tests the 894c4c99 roster. v1023 and v1024 are
synthetic schema and time-window regressions. Each real action uses the
latest accepted completion path and digest in REPORT and SHA. The current
report must bind the qualified native, fleet and collector controls, all
eight earlier and current control builds, prior E227 recovery and current
producer registrations. A changed control set needs a reviewed update.
A future E231 owner requires corresponding enrollment before overlap.

## Independent copy

V1 stopped before admission when its preassigned CPU mask conflicted with
the shared fitter. Keep the original refusal evidence and the v1 scope
history. The original refusal receipt is `227-cache-copy-refusal-v1023-dec13-v1.json`
with SHA-256 `3e3238761e993e90b30563705093a527f1d2a9f72f550682a0ba07181b0cae5a`.
The v3 command enters the memory and runtime limited scope with
the full inherited CPU mask. After the locked fit succeeds, the copy
process restricts itself and its children to CPUs 38–41 before reading
the cache. Preparation and launch recheck the v3 scope's PID 1 completion
and physical drain. The worker and parent compiler entrypoints already
apply their CPU limits only to the admitted child.

Root may schedule this after publication, separately from the worker and
any other admission. It requires CPUs 38–41 and excludes siblings 102–105,
1 GiB RAM, zero swap, 12 GiB plus 16 MiB disk and strictly more than 360
seconds to the next report. It checks the original image only inside the
admitted scope after a fresh capacity fit and exclusive cycle lock. The
copy scope ends within 300 seconds. Its final 60 seconds of cadence
headroom are separate. A failed staging directory remains available for
diagnosis.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation227-98265248-cache-copy-v3.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 \
  --property=RuntimeMaxSec=300 -- /usr/bin/python3 -IB "$A/seed_cache.py" \
  "$REPORT" "$SHA" "$REV" "$NATIVE" "$RELEASE"
```

Keep CLONE_SHA from the actual custody result. Confirm the copy scope has
drained before admitting the next operation. The worker step in
[the worker instructions](../worker/README.md) may run first if the copy
has no current reader, compiler or writer. Keep WORKER_SHA from the accepted
worker after PID 1 success and complete drain.

## Parent controls and native checks

Root must supply the genuine two runtime inputs in
`/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1`.
The exact worker digest and its acceptance must both be known.

| Runtime member | SHA-256 | Source path in the operator tree |
|---|---|---|
| predecessor-segment.json | f8a102d894f9c1b16d6f489ce884a5f5d5a76e0637a9a66052e1e7043df6181d | jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json |
| epoch-hashes.txt | c6f10d1e536a1b91ac71c29de2077037fa3a769a0ce190ca134cd681ca90a3e8 | scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_source/checkpoint-names-retained.txt |

The clean parent tree includes 3,572 source records covering all 3,539
prior paths. The two exact frozen Cargo commands preserve Rust 1.98,
the two explicit features, two jobs, 1,171 locked registry packages,
static RocksDB and the linker. The compiler runs on 38–41 with 28 GiB RAM,
zero swap and 8 GiB private tmpfs inside that limit. The disk charge is
the remaining image growth plus 256 MiB of evidence. Admission requires
strictly more than 1,380 seconds of cadence time, including the 1,200-second
compiler bound and a separate 180-second custody allowance.

```sh
sudo -n /usr/bin/python3 -IB "$A/prepare.py" "$REV" "$P/epoch227-98265248-parent-stage-dec12-v1" \
  --worker "$WORKER" "$WORKER_SHA" --clone "$CLONE" "$CLONE_SHA" --report "$REPORT" "$SHA" --seal
sudo -n /usr/bin/python3 -IB "$K/controls/launch.py" run "$REPORT" "$SHA"
```

After the exact compiler invocation exits and drains, run the following.

```sh
sudo -n /usr/bin/python3 -IB "$K/controls/verify-drain.py"
```

A verified drain requires both Cargo streams and their artifacts, all 14
selectors including the two explicitly ignored index tests, four rejected
argument probes, the bounded capability probe, exact source watches,
and clean unmounted filesystem checks. If Cargo reuses a protocol artifact,
only the exact donor protocol schema include is eligible. An actual
endpoint-specific namespace, capacity check, protected replay, full proof
over 47,893 positions and strict overlap over 40,250 positions remain
separate. This compiler route grants no replay or publishing authority.
