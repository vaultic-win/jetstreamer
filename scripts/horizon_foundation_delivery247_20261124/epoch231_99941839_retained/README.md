# Epoch 231 retained 99,941,839 controls

Source and preparation for the already qualified parent/worker and actual namespace.
The guarded replay covers 99,919,375–99,941,839 (22,465 positions, 20,700 blocks,
1,765 skips). It uses the existing single-copy bootstrap at 99,919,374 and binds
its actual predecessor terminal/full PoH at 99,934,488. The first 15,114 positions
must pass strict raw-history overlap after a complete independent PoH scan.
No normalized write-version exception is authorized.

The root coordinator owns all deployment sealing, builds, fits, installation and
service starts. This source package performs none automatically when imported.
No parent, worker, helper or namespace rebuild is required.

## Root preparation and qualification

1. Run `prepare_deployment.py CANDIDATE_READY_PATH SHA --stage NEW_STAGE` against the
   actual candidate-ready receipt under `231-runtime-profile-actual-dec11-v1`.
   This validates the existing guard with `--validate-plan-only` (zero samples),
   writes only static metadata, and emits a Rust deployment plan. Its profile and
   preflight hashes must be `8e5483b90cd1ae12e90c15ef53057bfd617bc094cc5a9f6aac23dd5f8cfd3cab`
   and `9cdbad04140936626ba086717775503934ef3dc9a3e5cc48b2233b10b700f766`.
2. Rust-seal the static runtime plan using the qualified umask-fixed sealer. The
   production ROOT already contains only the actual namespace's empty index
   mountpoints; preserve them. No archive input is copied or rehashed.
3. Publish the source union. Qualify native, collector and fleet with the exact
   accepted shared build command/features/dependency/test union. Add every selector
   in `seal_dispatch.py::REQUIRED_TESTS` (the actual fixture selectors need
   `--ignored --exact`). All new profile pins are literal, requiring no new env vars.
   Keep the existing bootstrap/parent/worker features and receipts unchanged.
4. After all three actual compiler successes and drains, run canonical
   `seal_dispatch.py --roster ACCEPTED_NATIVE --collector ACCEPTED_COLLECTOR
   --fleet ACCEPTED_FLEET --revision MERGED_REV`. The binder checks each selected
   test and every compiled source digest against current origin/account-updates.
5. Run `prepare_verification.py RELEASE_SHA MERGED_REV --stage NEW_STAGE` and Rust-seal
   its emitted package. Then use its `--install` mode to install inactive handlers.
   This does not admit a verifier. Full PoH and strict overlap remain gated on the
   actual replay terminal and physical producer/guard/watcher drain.
6. Run canonical `launch.py check RELEASE_SHA`. Review the exact scope and only then
   run the guarded production command below under the coordinator's timing.

The root may perform steps 4–6 through canonical `finish_controls.py --roster
ACCEPTED_NATIVE --collector ACCEPTED_COLLECTOR --fleet ACCEPTED_FLEET --revision
MERGED_REV --verification-stage NEW_STAGE`. It writes a qualified-controls handoff
and prints the command, without admitting replay or taking a resource census.

```
sudo -n systemd-run --scope --quiet \
  --unit=foundation231-99941839-retained-startup-dec11-v1.scope \
  --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
  /usr/bin/python3 -IB \
  /var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1/launch.py \
  launch RELEASE_SHA
```

The launcher requotes and holds the shared cycle lock through actual guard release.
It charges producer 192 GiB, guard 1 GiB, watcher 2 GiB, bounded startup 512 MiB,
all registered owners and retained receiver RAM. Scratch is private 96 GiB noswap
inside producer RAM; the guarded ext4 tree cap is 16 GiB plus 128 MiB evidence.
CPUs are producer 0–5, guard 7 and watcher 6, including their SMT siblings.
All 11 metadata aliases are exact readonly/noexec file binds over private overlays;
indexes and snapshot are readonly/noexec, node and worker remain executable.
The existing startup-hook method is bound to its actual missing/stale/matching token
qualification; the new launch still requires its own actual IID, guard sample,
timer, token and before-release namespace verification. Failed startup keeps the
protective guard armed until the exact producer has no PID, job or kernel cgroup;
foreign invocations or incomplete drains fail closed. Failure evidence and any
published registration are retained separately from a successful launch.

After terminal success, OnSuccess dispatches the exact installed verifier. Its
sequential full-reader/strict-overlap service has CPUs 0–3, 16 GiB noswap,
128 MiB evidence and a 1,800-second bound; admin CPU 6 is sequential after watcher.
Only the combined successful result can be collected. Publication remains false.

The admin-CPU repair preserves the actual namespace completion and its original
request. That workerless fixture ran only on CPU7; watcher9 was an unexecuted
proposal. The new runtime changes only watcher_cpu and exclusive_cpus to6 and
0-7,64-71. Native, collector and fleet bind the new profile digest. The old
runtime and idle verifier packages must be retained before canonical resealing;
no parent, worker, namespace-helper or payload rebuild is needed.
