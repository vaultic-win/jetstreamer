# Retained epoch 227 parent Cargo controller

This controller builds the parent for bootstrap 98217355 through 98249569 using the accepted 227 worker `a546add6…`. It reuses the actual accepted 212 Cargo-image lifecycle and the current 212-aware native roster. Importing the modules performs no census, image access, compilation or service action.

The exact immutable metadata contract is `recipe-template.json`: two Cargo vectors, fifteen exact tests (including two explicitly ignored 212 fixtures), feature closure `epoch227-v1-6-25-checkpoint-98095759,epoch227-v1-6-25-retained-98249569`, and the nonzero compile-time worker digest. Cargo metadata, both compiler-artifact streams and independent readback must agree on that same closure. The accepted 212 receipt contract is `cache-donor-contract.json`; no old 231 recovery fields are expected from the 212 drain. `retained_protocol.py` separately authenticates the recorded 212→231 protocol include inheritance through both actual artifact manifests.

The candidate uses CPUs 28–31 (physical siblings 92–95), 28 GiB RAM without swap, 8 GiB private tmpfs included within that RAM, incremental growth of the existing 12 GiB ext4 image plus 256 MiB evidence. Compiler maximum is 1,200 seconds, with 180 seconds reserved for independent verification. Admission requires `now + 1200 + 180 < next_routine_observation_not_before_utc`; use the newly accepted report if the previous report no longer has that window. No shortened duration or stale fit is accepted.

## Failed v1 cache recovery

The first parent attempt, IID `4b60a5c6509d400d98a157b6bfd13f62`, failed in the build-script exclusive-feature assertion before creating an accepted parent, test harness transcripts or capability probes. `build.rs` omitted `EPOCH227_RETAINED_98249569` from the exact window list. The v2 source adds only that constant/list member and preserves both the one-window and exclusive-feature gates. Five metadata tests interpret the actual production Boolean predicate and Cargo closure; the actual Rust build remains a required v2 qualification.

Keep the failed v1 package and its clean checkout at `foundation227-parent-build-dec11` unchanged. Use a **new detached v2 checkout**. `recovery.py` binds the root-captured immutable failure, actual v1 admission/launch/source and PID1 exit, with no successful-parent claim. Accepted 212 remains the semantic donor; failed 227 is only a changed, untrusted cache. Its actual allocation, modification time and change time must be freshly captured. The old custody `a9f6afa9…` is historical evidence and cannot admit v2.

The new custody command below requires failed v1 physically drained, no job/cgroup, all loop/process/mount aliases absent, exact image identity and UUID, and clean read-only filesystem verification. It does not repair or mount the image. It publishes a separate recovery-custody receipt. The v2 launcher rechecks it under the cycle lock and prices actual remaining image growth. Full Cargo/artifact/source/registry readback and all fifteen tests remain required after actual v2 success. The strict 231→212 protocol-alias gate is unchanged; an unproved new foreign alias still fails closed.

## Root-owned execution sequence

First publish the isolated controller commit with the already published parent source, then use a clean **detached** checkout at that exact remotely contained revision. The source-watch verifier requires detached HEAD; a moving branch checkout is rejected before preparation. The examples use `/home/ubuntu/.jetstreamer-private/foundation227-parent-build-dec11-v2` as that checkout. The two canonical runtime metadata inputs must already be Rust-sealed at `/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-runtime-inputs-v1`; their exact hashes are in the recipe. They were sealed by root before this controller handoff.

The custody capture below performs actual exclusive image-consumer checks and unmounted filesystem verification. It is not a preparation-only command. Root must first assign the shared image and choose the full compiler/verification window.

```sh
sudo -n /usr/bin/python3 -IB /home/ubuntu/.jetstreamer-private/foundation227-parent-build-dec11-v2/scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_parent/custody.py capture /var/lib/jetstreamer/horizon212-91656907-parent-build-dec11-v1/verified-drain.json b0d6c1466ea065f33e12ef7f9b06f09607cd483e597bad15de3a197cc4dda354 /var/lib/jetstreamer/horizon227-98249569-parent-cache-custody-dec11-v2.json
```

Use the actual returned custody SHA and actual accepted report completion in the preparer. `PUBLISHED_REVISION`, `REPORT_PATH`, `REPORT_SHA` and `CUSTODY_SHA` below are required actual inputs, not supplied evidence. `--seal` is explicit and creates a fresh canonical package only; omit it to produce a metadata-only deployment plan in a fresh stage. No compiler starts during preparation or sealing.

```sh
sudo -n /usr/bin/python3 -IB /home/ubuntu/.jetstreamer-private/foundation227-parent-build-dec11-v2/scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_parent/prepare.py --revision PUBLISHED_REVISION --native-release /var/lib/jetstreamer/horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json 009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386 --report-completion REPORT_PATH REPORT_SHA --donor-drain /var/lib/jetstreamer/horizon212-91656907-parent-build-dec11-v1/verified-drain.json b0d6c1466ea065f33e12ef7f9b06f09607cd483e597bad15de3a197cc4dda354 --released-custody /var/lib/jetstreamer/horizon227-98249569-parent-cache-custody-dec11-v2.json CUSTODY_SHA --stage /tmp/227-parent-cargo-stage-dec11-v2 --seal
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/controls/launch.py check
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/controls/launch.py run
```

`run` acquires a new native census, locks the shared lifecycle, revalidates exact image custody and applies the unchanged qualified full fitter before starting `qa-foundation-227-98249569-parent-build-dec11-v2.service`. It accounts all native owners, their guards and retained receiver RAM; it adds no duplicate terminal supplement.

After actual PID1 success and service/cgroup/mount drain, root runs the independent verifier. It reads the unmounted ext4 image, checks every declared artifact from both Cargo passes, all registry packages, exact source and Git watches, all fifteen test transcripts and five workerless probes, then writes the only parent acceptance receipt:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/controls/verify-drain.py
```

Output parent: `/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/output/jetstreamer-node`.
Acceptance: `/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/verified-drain.json`.

The four negative probes prove the exact argv gate and candidate-environment gate. The positive `--epoch227-98249569-retained-capability` checks the accepted worker digest, real sealed checkpoint names, snapshot metadata, predecessor and raw overlap checkpoint. It never executes the historical worker or creates the compiled replay ROOT. Namespace preflight, replay, full 32,214-position PoH and strict raw 24,300-position overlap remain subsequent independent gates.

## Preparation validation

Run with `python3 -IB`: `test_controller.py` (10 tests), `test_protocol.py` (9 tests), `test_readback.py` (6 tests), `test_build_features.py` (5 tests), and `test_recovery.py` (5 tests). These exercise production metadata predicates using actual retained receipts and explicit synthetic Cargo streams, including failure mutations. They perform no image access, mount, resource census, compiler, service or network call. Native Rust tests and runtime probes are prepared obligations, not claimed execution.
