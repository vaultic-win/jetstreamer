# Epoch 256 delivery reporting template

This is an integration reference for the owner of the next Foundation report.
The five scripts in v1001.patch are a historical source baseline. Never run
the old cycle as a new report. Port the changes into the current generation,
keeping its actual observer, cut, board revision, E230 lifecycle, grants and
all unrelated lanes. Install report256.py alongside the resulting scripts
with its SHA-256 pinned as shown. The historical digest, filename and cadence
constants in the patch do not authorize another cycle.

The nonexecuting generator reads only five named Python source files and
checks the resulting source with the AST parser. Test from the repository root.

```sh
base=scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_reporting
python3 -IB "$base/test_report256.py" -v
```

Use the following additional arguments in the new root wrapper only after
the actual uploader has published its immutable pipeline claim. Supply both
full accepted-build references under horizon256-delivery-controls-v1002-dec12-v1-
with suffixes native and fleet. Parent-reported digest prefixes are c0e732dd
and 08df3cb8. The handoff contains no future invocation or digest.

```
--controls NATIVE_PATH NATIVE_SHA FLEET_PATH FLEET_SHA --pipeline256 CLAIM_SHA
[--completed256 COMPLETION_SHA [--deleted256 DELETION_PATH DELETION_SHA]]
```

* Keep the original E212 controls pinned when validating its existing replay
  handoff. Apply the new reporting pair afterward. Recheck every actual
  compiled file. The only name change allowed is the exact published
  foundation_roster_delivery256.rs copy of the private registry. The original
  canonical registry must still match the donor. Repeat all known lifecycle
  references in later cycles to prevent a backward transition.
* Remove only the closed E256 replay from the ordinary observer. Use the
  separately tracked upload-readback pipeline claim and the post-replay
  gate. Match the real producer, drained guard, live owner and pre/post
  fleet evidence. A missing upload RSS row may invalidate the current memory
  target. Follow the bound previous_fleet chain to display the last valid
  denominator and its age and gate. This grants no admission or capacity.
* The accepted v8 publication helper must expose live_owner, proc_ticks,
  checkpoint_counters, STAGES, progress_at, task and refresh, as in the
  checked-in foundation_periodic_status.py. Use its normal status owner
  recheck, ETag condition, sidecar veto and authenticated byte readback.
  Match PID, start ticks, argv, parent and cgroup for a reader. Reader
  CPU delta indicates activity only. It gives no decoded coverage. The
  uploader appends JSON milestones to operation.log. Read at most 2 MiB
  from the owned tail. Count only same-stage byte increases spanning at
  least ten seconds within five minutes, with a complete attributable last
  append. An unmeasured live phase remains stalled. A race at publication
  fails the recheck. No old replay or slot-rate badge carries over.
* A ready pair requires the actual Rust completion and matching fleet and
  fresh inventories. A pair racing the cut requires explicit reconciliation.
  Never refresh a status after the sidecar. Until a conditional cleanup has
  its own genuine proof the old key stays an incident and full acceptance
  remains blocked. Other status refreshes still run. The separate upcoming
  periodic256 handler must create its durable intent and deletion receipt
  as immutable root-private 0400 files. The original 0600 periodic296
  artifacts are unchanged. Compare the deletion binding to that exact
  intent and require authenticated absence across all 100 keys before
  reducing the expected status set. The template performs no cleanup.

The tests use synthetic data for all operational evidence and read the
published source relocation from local Git objects only. The template has
never been run as a report or tested against live delivery.
