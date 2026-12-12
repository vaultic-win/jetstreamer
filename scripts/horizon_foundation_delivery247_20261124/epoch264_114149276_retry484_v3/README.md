# Epoch 264 v3 namespace qualification repair

Both phases use fresh v3 unit, package and fixture-root names. The failed v2
workerless invocation `08999e47099745bf8399004de5a90e73`, its successful guard
`54eb8185940d4f96b37fe46feb299e3a` and failure receipt `700cab5f` are bound by
`failure_policy.py`; all old files remain untouched.

The guard transport reuses the qualified E266 helper's exact byte-copy, sample
validation and readable-file logic. It freezes the new original sample root:root
0400 in its root-only 0700 directory and publishes a byte-identical root:1000
0440 mirror beneath a root:1000 2750 directory. The unprivileged actor reads only
the mirror. The root controller rechecks both identities and hashes after drain.
`permission_plan.py` records every declared post-drop path and mode.

EOF uses no `ExecPaths` exception. After proving the private mount namespace and
making propagation private, the bootstrap self-binds the empty, UID/GID1000
mode0700 `scratch/worker-execution-proof` child. It bind-remounts only that exact
child rw,nosuid,nodev,exec. It records the distinct mount ID, exact parent mount,
unchanged directory identity and parent noexec policy, and rechecks all eight
noexec source bindings. It then drops every capability before the guarded copy
and zero-frame EOF probe. No host mount is changed.

Both actual qualifications, fresh fits and sealing remain root-owned. This source
was tested only with offline metadata and parser models; it was not activated.
Run `prepare.py` only with the current genuine report and published source
revision. The resulting plans target new v3 locations and contain the failure and
inside-access contracts. The production renderer requires both genuine v3 drains.

Offline checks: `test_namespace.py` (15), `test_v3.py` (6), and the sibling
`epoch264_114149276_production484/test_metadata.py` (12).

# Epoch 264 retry namespace and copied-worker EOF source

This additive package prepares two separate, serial qualifications for the unchanged
114128537–114149276 replay from bootstrap 114128536. The root and ledger/state/scratch/output/observer directories are explicitly
uid/gid1000 mode0700 on one backing device. The runtime checks these properties
before its ready receipt and node execution, rejecting E230 failure f89723e2.
ReadWritePaths and NoExecPaths co-locate on every writable parent/child; the
original E264 successfully qualified whole-root writable layout is retained,
while all eight input file mounts remain separately read-only. Neither qualifies or launches
production. The original v1 evidence, failed scratch and retained inputs are untouched.
The source acceptance is da65e9dc, candidate 41a5d74d, original plan 4e898236.
All four checkpoint names, full-PoH and strict-overlap receipts, cold Bank witness,
raw write cursor and ten checkpoint fields remain unchanged.

The 484 GiB hard tree cap is 519,691,042,816 bytes. Separate 10 GiB sampling and
128 MiB controls make the prospective production charge 530,562,678,784 bytes.
The exact budget is 5d038094 and retains the original 1,227-sample basis 439005c1.
Its nine post-restore projections reach 511,690,600,079 bytes; the original
531,866,703,128-byte stress projection still exceeds the cap. The guard hard stop
is required. This source reserves no space, transfers no input and authorizes no
retirement. Production placement is CPUs 28–33, guard 34, terminal 35, with SMT
siblings 92–99 excluded, only after a fresh fit preserving all actual owners.

Each fixture proposes CPU 28 and guard 34 (siblings 92 and 98 excluded), 2 GiB
producer plus 1 GiB guard, zero swap, 144 MiB disk, and a 90-second maximum.
The full native fit and optional registered-controller accounting run separately
for each phase under the existing controller lock. The current native/fleet pair
is 445efa30/d5e78610, release 97a34607. The full runtime check verifies the same
accepted pair, all nine historical build entries, published restored source,
actual PID1 closures and a completed v1007-or-later observation. No absent E227
owner is invented or reserved. A stale report or occupied CPU fails closed.

The negative fixture creates a private mount namespace, proves all seven exact
inputs plus the exact worker source have ro,nosuid,nodev,noexec file mounts, drops
all capabilities/groups to uid/gid1000, waits for the real guard sample and invokes
the pinned node. It accepts only the exact kernel EACCES from the attempted copied
worker, the four-checkpoint CLI preflight and actual PID1/guard drain.

The second phase requires that exact negative receipt. Its only executable
scratch exception is scratch/worker-execution-proof. It independently mounts all
eight files, verifies the real guard release, streams and hashes the 6,511,712-byte
worker into a distinct inode, and executes it with empty stdin. It writes zero
protocol bytes and sends no Initialize or replay request. The child must have the
exact parent, executable, cgroup, namespace, zero capabilities, uid/gid1000 and
no-new-privileges, then exit zero with empty output and be reaped within five
seconds. The copy mode is 0555, matching the actual parent 4dc85f96 algorithm
(source mode minus write bits), rather than the E266 donor's 0550 source mode.

The three retained compact-index originals are exactly uid/gid1000 mode0600;
this package neither chmods nor copies them. Their original full metadata and
hashes are pinned narrowly. The remaining input originals and worker remain
root-owned. Every input is remounted read-only and non-executable in the fixture.
The payload bytes are not rehashed during preparation; runtime identity checks
protect the original source custody. Only the small copied worker is hashed.

## Root preparation after source integration

Use the full local additive commit for REV and an integrated checkout for TREE.
Fetch and merge the source through the root's normal publication procedure first.
Use the latest accepted native reporting completion for REPORT and REPORT_SHA;
the report is metadata input, not a new observation or authorization.

```sh
sudo -n /usr/bin/python3 -IB "$TREE/scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_retry484_v3/prepare.py" \
  --namespace-revision "$REV" --namespace-tree "$TREE" \
  --report "$REPORT" "$REPORT_SHA" --stage "$FRESH_STAGE"
```

Preparation captures only the small worker's current file metadata and writes
inert deployment-plan JSONs under the fresh stage. It does not seal, fit, mount,
execute a binary, contact a credential endpoint or start a service. Inspect each
plan and seal through the qualified root-owned deployment mechanism. The roots
are new and must not exist. The kits are:

- /var/lib/jetstreamer/horizon264-114149276-retained-workerless-dec12-v3
- /var/lib/jetstreamer/horizon264-114149276-retained-worker-eof-dec12-v3

The root may then run these separately, advancing only after actual success and
drain. Each performs a new full fit and checks the same live report window:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114149276-retained-workerless-dec12-v3/fixture.py qualify
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114149276-retained-worker-eof-dec12-v3/fixture.py qualify "$ACTUAL_WORKERLESS_VERIFIED_DRAIN_SHA256"
```

Each phase preserves its consumed fixture root and its source/guard/PID1 receipts.
Neither command starts replay or updates the roster. Production still needs the
new retry runtime/collector/fleet integration and a fresh admission using these
actual receipts; no acceptance is manufactured by this package.

## Offline validation

```sh
sudo -n /usr/bin/python3 -IB "$TREE/scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_retry484_v3/test_namespace.py"
```

These tests read only source and metadata, with subprocess calls forbidden in
the render path. Synthetic worker inode and invocation values are parser test
inputs only. They are never stored as accepted receipts or deployment plans.
