# Corrected epoch 212 parent, 91,635,542–91,642,648

This package prepares one new generic parent. It preserves source correction
`38f30cf8273e9969f31f237b6b69ffec031258c3` and the accepted worker
`3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a`.
The source fixes only the proven compact-index false positive at 91,638,123 in
this exact window, retaining the previous window and adjacent-slot behavior.
It does not rebuild or replace the worker, alter replay semantics, or claim a
cold Bank, namespace, replay, PoH or strict-overlap result.

The prior direct-rustc parent recipe is unusable: all 75 old library paths are
absent, and no byte-identical retained copies were found. The new donor method is
`horizon266-115121901-generic-parent-cargo-dec10-v1`: accepted default-feature
Cargo release and test passes, Rust 1.98, exactly empty resolved node features,
1,171 locked registry archives, pinned static RocksDB and the same linker wrapper.
Both Cargo vectors are preserved in `recipe.json`. The generic donor took
469.612 seconds, with 5,421,367,296 bytes peak memory; this is historical evidence,
not a duration guarantee for the new build.

Four exact native tests are required: both epoch212 presence tests, generic
compatibility routing, and checkpoint filtering. The parent CLI must resolve
bootstrap 91,635,541 and replay 91,635,542–91,642,648, then stop at the candidate
policy before opening the intentionally absent snapshot or spawning a worker.
That check does not substitute for the later kernel noexec namespace fixture.

The proposed envelope is CPUs30–31 (physical siblings94–95 excluded), 28GiB
MemoryMax, no swap, 8GiB private noswap tmpfs within that RAM, the existing 12GiB
ext4 target image, and 256MiB output/evidence. The hard maximum is1200 seconds;
180 additional seconds must fit strictly before the next accepted routine cut
for independent artifact readback and physical drain. Root must assign timing
and preserve other automatic admissions. No resources are reserved by preparing
these files.

Root authorized the 1200-second limit against the accepted 469.612-second donor
measurement. It leaves 420 seconds per 30-minute cycle for reporting and fresh
admission after retaining the full 180-second verification allowance. This is a
hard timeout, not a claim that the new build will finish within it. Any timeout
must retain its failed attempt and drain evidence; no automatic retry or larger
limit is permitted. All integrity checks, native tests and resource limits remain
unchanged.

The cache remains owned by epoch229 until its compiler and independent verifier
have drained. Its old receipt is historical. This package accepts only an explicit
successful `foundation-epoch229-cold-98981869-parent-verified-drain-v1` receipt,
with its exact invocation, PID1 success, three tests, features, artifact and
nested references. A separate future capture binds the complete current image
identity. It retains the inherited exhaustive loop/process/mount checks, readonly
filesystem check, UUID, and before/after equality under the shared lock. The
canonical image is never copied, reset or deleted. Importing any module is inert.

After source publication and the actual epoch229 drain, root can capture custody:

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch212_91642648_parent/custody.py capture DONOR_DRAIN_PATH DONOR_DRAIN_SHA NEW_RELEASE_CUSTODY_PATH
```

Run that from this isolated operator checkout. The destination parent must exist;
the output is root0400 and created with no overwrite. This command reads the
image and must not run while epoch229 still owns it. Preparation performed so far
has never invoked it.

Then bind exact future receipts and seal metadata:

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch212_91642648_parent/prepare.py --native-release NATIVE_PATH NATIVE_SHA --report-completion CUT_PATH CUT_SHA --donor-drain DONOR_DRAIN_PATH DONOR_DRAIN_SHA --released-custody RELEASE_CUSTODY_PATH RELEASE_CUSTODY_SHA --maximum-seconds 1200
```

The metadata preparer verifies published source and controls, current native
acceptance, worker/source evidence and future donor custody. It does not inspect
the image, sample resources, mount filesystems or start a compiler. It seals a
new canonical kit and prints these exact qualification commands:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon212-91642648-parent-build-dec10-v1/controls/launch.py run
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon212-91642648-parent-build-dec10-v1/controls/verify-drain.py
```

The launcher takes a fresh accepted native census, then checks exact custody and
all consumers under the cycle lock. It uses the unchanged qualified full fitter,
charges remaining image growth plus evidence and held RAM, and rechecks the hard
timing window. It refuses existing admission or any used unit. The independent
finisher verifies both Cargo streams against their full declared file maps,
authenticates release/test alias turnover through retained hashed siblings,
rehashes files from the closed image, validates the actual source depfile,
checks all four native results and CLI evidence, and publishes a new drain.

`test_preparation.py` exercises production metadata predicates, foreign and
incomplete donor rejection, stale custody rejection, actual retained source and
worker bounds, precise correction hashes, default features, fitter/consumer AST
equivalence, strict timing boundary and authenticated alias turnover. All
fixtures are synthetic unless explicitly read from retained metadata. Tests do
not invoke compilers, nodes, images, services, resource census or remote APIs.

After parent qualification, epoch212 still needs its own actual cold zero-entry
Bank91635541, workerless namespace, genuine profile, native/collector/fleet and
automatic PoH enrollment, a fresh guarded replay admission, and independent final
closure/PoH/join. Prior boundary account history remains proven;
`strict_overlap_accepted=false` remains unchanged.

The new independent verifier carries the qualified epoch229 watch classification
into this prospective default-feature build. It requires all five directory/Git
watches, complete tracked/index/blob directory coverage, exact detached worktree
metadata, and the one protocol-schema include alias declared by source38f. It
reads the actual node build-script event/output from the authenticated release
Cargo stream and requires the six emitted watches and exact compiled revision.
Every actual regular dependency is still manifest-bound and rehashed. Epoch229's
198/203 counts and two demotion-fixture aliases are not reused. A second complete
source/watch check runs immediately before the final receipt. No future depfile
or build acceptance is claimed by the synthetic metadata tests.
