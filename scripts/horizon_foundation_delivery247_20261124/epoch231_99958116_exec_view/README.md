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
E264 and any E253 transition). An old V3 label cannot substitute. The root operator selects only the exact qualified E212 release below; imports and
source tests perform no admission or runtime observation.

## Scoped root operator

After the source is merged, root runs `prepare_operator.py` from its unchanged
clean checkout with `--revision REVISION --stage FRESH_ABSOLUTE_DIRECTORY`,
`--release /var/lib/jetstreamer/horizon212-91685157-controls-v1018-dec12-v1-native/native-roster-release.json`,
`--release-sha dd81c4e8f23efc46c282c14edd3755a62d6f82453709eda74fd1d047dae0a21a`,
and the latest accepted `--report COMPLETION_PATH --report-sha SHA256`.
This creates small metadata plus three ordered native seal plans for the kit,
its flat `production/` child, and the deterministic production profile. It does
not copy an executable, create a fixture root, fit, start or reserve anything.
Root executes the exact `plans[].argv` from the prepared receipt in order.

The emitted operation is a root `systemd-run --scope` controller with
`MemoryMax=512M` and `MemorySwapMax=0`. It verifies source containment, the full
E212 native/collector/fleet union (863 files; 185/317/64 executed selectors),
all three actual compiler drains, exact published aliases, and the original
E253 observation and delivery claim independently. Its active E212 receipt is
`b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce`.
The current E212 producer is CPUs 20–23/144 GiB, guard 24 and watcher 25, so the
proposed fixture CPUs 16 and 26 are distinct.

The initial bridge accepts a current observation made with the prior E253
controls, preserving that historical sample exactly. The fresh E212 native
census must include the actual new producer, watcher and guard. A report using
another control generation, an E212 phase transition or the later E230
 dispatcher requires the separately reviewed adapter for that generation; there
is no fallback to an old roster or invented absence. The same full quantitative
fit retains every existing owner, guard, held RAM allocation and current disk
charge. A minimum 150 seconds must remain before the next reporting cut.

Inside the cycle lock and only after that fit, the controller invokes the pinned
native sealer for the distinct parent copy. The child has UID 0 and EGID 1000
using `setpriv --regid 1000 --clear-groups`; no installed inode is chowned after
sealing. Both native seal receipt and actual distinct inode/mode/SHA are checked.
The 49,777,536-byte copy is included in the 512 MiB charge. All 18 original
source identities and prior V5/V6 evidence remain unchanged.

The immutable prelaunch `guard-policy.json` contains no invented invocation ID.
Only after real actor readiness does root create `guard-plan.json` with that
actual PID1 invocation, start a 3-second periodic guard, verify its first PID1
success, and publish a 5-second immutable release. The root-only sample is kept
alongside a byte-identical root:ubuntu-readable copy. Only the separate parent
view becomes executable inside the private namespace.

`RemainAfterExit=yes` retains the actual exit-2 status for collection. Root
captures it before stopping the unit. The guard timer remains armed through
producer cgroup, all-process fd/maps, namespace and scratch-mount drain, then
root stops the timer and guard. Every sampled guard invocation is matched against
all actual PID1 invocation IDs, preserving the original release-bound invocation
when later samples occur. Missing samples, changed status, lingering consumers
or unmatched guard events refuse success. A failed physical drain retains
protection and writes a failure receipt; no deletion or synthetic closure occurs.

On success `verified-drain.json` binds the actual stdout/stderr, first guard,
all later guard journal events, admission, current fit, source proof, image seal
and physical closure. The empty host fixture root is retained as evidence;
before production, root must independently check and retire that exact empty
root under its separate lifecycle authority. This operator does not delete it.

Full production actor qualification, new native/fleet/collector enrollment and
automatic full-PoH plus strict 30,675-position raw comparison remain separate.
The original failed verifier and successful strict recovery remain distinct.

## Source validation

30 fixture/operator/control test groups and 14 production contract tests exercise exact replay
rejection, all 18 source views, immutable parent custody, initial noexec policy,
shared-remount behavior, guard mismatch/expiry, complete charges, every control
reference, actual PID1 status, exact stderr and strict physical-drain booleans.
Fixture records are synthetic; control tests read only approved closed metadata. The real
parent's three Git source blobs were checked without reading or running images.
No host probes, payload/cache reads, services, staging, sealing or source push
were performed by this preparation.
