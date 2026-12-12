# Epoch 231: separate sealed parent execution-view qualification source

This package adds source for one bounded, guarded execution-view check. It does
not install, launch, probe, admit or qualify anything when imported. No compiler
is required by the source route; none was run. No controls, aliases or existing
fixture evidence are changed. Root owns copying, sealing, admission, execution,
collection and any eventual production approval.

## What it proves

All 18 previously accepted source views remain read-only, nosuid, nodev and
noexec. The separately root-sealed parent image remains at
`/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1/images/jetstreamer-node`,
SHA-256 `fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987`,
49,777,536 bytes, root:ubuntu mode 0555, single-link and a distinct inode from
all original source files. Its bind starts noexec as well. The exact shared
`epoch231_99958116_production/namespace.py` helper removes noexec only from that
one file, after establishing an independent private mount namespace and strictly
remounting all source views. It checks the same mount ID, device and inode before
and after. Production startup now calls these same functions.

The actor drops UID/GID/groups and all capabilities using the already accepted
mount helper's exact `setpriv` route. It publishes a readiness record, waits for
a root-authenticated guard release covering that PID and invocation, rechecks
the mount identities, empty 96 GiB noswap scratch, guard deadline and parent
hash, then `execve`s the parent **in the same PID** with exactly one argument:

`--foundation231-parent-exec-view-reject-only`

The actual compiled parent revision `54c4e0424910287e903488eb549609ed4367aca5`
rejects that one argument before opening a continuation plan or performing normal
node initialization. Expected exit is 2, no parent stdout and exact stderr:

```text
usage: 231 DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX
```

`source_contract.py` binds the three original Git blobs and the exact eight-feature
closure, with no default features. It intentionally reads the actual build
revision: today's checkpoint source differs elsewhere. Tokio initializes its
entry runtime before async main; this is not a claim that zero threads run.
The child environment is a small fixed public map, without credentials or dynamic
loader overrides. The actor stdout is a pre-exec **attempt**, never a success
receipt. The independent collector must combine it with actual PID1 exit-2
identity, exact stderr, and physical producer/guard/task/mount drain.

A passing verdict means `parent_view_exec_proven=true`. It leaves
`production_actor_qualified=false`, `replay_started=false` and
`publication_authorized=false`. It does not prove the full five-argument node
plan, Bank restore, accounts hash, replay or worker execution. Production startup
requires a separate root-owned production namespace acceptance with
`production_actor_qualified=true`; this probe alone cannot unlock it.

## Proposed bounded lifecycle

- Actor: CPU 16, 2 GiB noswap, 64 tasks, 90-second hard runtime.
- Guard: CPU 26, 1 GiB, retained until physical producer and scratch drain.
- Controller: 512 MiB; total simultaneous proposal 3.5 GiB.
- Physical sibling exclusions: 80 and 90.
- HOME: 512 MiB total future cap, including the 49,777,536-byte new parent copy,
  root/readable guard evidence, bootstrap proof, small actor output and closure.
- Scratch: empty 96 GiB logical tmpfs matching production; actual allocations
  are charged within the actor's 2 GiB cgroup. This probe cannot run replay.
- No snapshot, index or archive copy. All existing retained input allocations
  stay measured independently. No deletion authority is granted.

The group is a proposal, not a reservation. Root must capture a fresh full-roster
fit using qualified controls that support every current owner (including corrected
E264 and any E253 transition). An old V3 label cannot substitute. No source in
this package chooses, probes or invokes a current native binary.

## Operational integration for root

1. Publish the source union and verify containment. Read-only local source check:

   ```sh
   sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_exec_view/source_contract.py
   ```

2. Under separate admitted copy/seal authority, prepare the distinct immutable
   parent inode and original deterministic production profile `591a120c…`.
   Preserve original input inodes and V5/V6 evidence. Do not run this probe if the
   production root or images have a live consumer. Capture exact new inode fields.
3. Prepare the new kit only at
   `/var/lib/jetstreamer/horizon231-99958116-parent-exec-view-dec12-v1`.
   Package this module's `contract.py`, `fixture.py`, `render.py` and
   `source-contract.json`; place the production `contract.py` and changed shared
   `namespace.py` under `production/`. Copy the accepted mount helper byte-for-byte
   as `mount_namespace.py` (SHA `158b4f38…`). Do not copy executable payload through
   this unqualified Python source.
4. Root supplies a fresh admission at `admitted/admission.json`, exact guard plan,
   boot ID, captured PID1 mount/network namespace identities and native release
   SHA. `render.render(profile, node_binding, request, source_hashes)` is pure and
   returns the scope only. It cannot manufacture an admission or observation.
   Source references must point at the new sealed kit. The admission contract
   requires exact current release/census/fit/report/source-containment/absence
   references, full charges and a monotonic expiry.
5. Keep immutable kit metadata root:ubuntu 0440/0444 and traversable, with
   root:ubuntu 2750 `bootstrap-proof`, ubuntu:ubuntu 0700 `observer`, and
   root:ubuntu 2750 `guard-proof-readable`. Private original guard samples stay
   root-only. Prepare the known run-root/ledger/index projection exactly as in V6,
   with host-network policy as in production. Do not change original permissions.
6. Under the root controller's qualified service admission, run the exact sealed
   actor vector `/usr/bin/python3 -IB KIT/fixture.py bootstrap SCOPE_SHA256` with
   `contract.properties` unchanged. `SuccessExitStatus=2` is intentional. The actor
   writes readiness and waits at most 35 seconds. Root captures an actual guard
   sample, validates it against readiness, freezes a readable copy without
   exposing credentials, then writes immutable `release.json`. The release must
   cover this invocation/PID, exact admission/guard plan, sample SHA, an armed
   guard timer and a short monotonic expiry. A failed or missing release starts
   no parent. Keep guard and controller charges through final drain.
7. Collect the single actor stdout JSON and exact parent stderr under the charged
   output cap. Confirm actual PID1 `ExecMainPID`, invocation, exit code/status,
   no surviving producer/tasks/mounts, and only then drain guard/timer. Feed those
   closed observations to pure `contract.finish`; preserve both output references,
   actual scope/release/admission references, source comparison and physical drain
   evidence alongside the verdict. Never relabel an attempt record as success.
8. Complete production actor/admission, native/fleet/collector enrollment and
   automatic full-PoH plus strict 30,675-position comparison separately. The
   original failed verifier and successful strict recovery remain distinct.

## Source validation

17 new offline tests and 14 production contract tests exercise exact replay
rejection, all 18 source views, immutable parent custody, initial noexec policy,
shared-remount behavior, guard mismatch/expiry, complete charges, every control
reference, actual PID1 status, exact stderr and strict physical-drain booleans.
All fixture records in tests are synthetic, not runtime receipts. The real
parent's three Git source blobs were checked without reading or running images.
No host probes, payload/cache reads, services, staging, sealing or source push
were performed by this preparation.
