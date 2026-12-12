# E266 namespace v2: readable, bound guard proof

V1 passed its private mount and privilege-drop checks, then failed because UID1000
attempted to read the native guard's root-only sample. V1 did **not** reach the
expected worker-spawn EACCES and is not a namespace qualification.

The exact failure reference is
`AUDIT/266-next-115161723/namespace-v1002-dec12-v1/failed-drain.json`, SHA-256
`9aa6b5f8f455aa9ebe13dc2f3bef528e820fa4045023b24ff04a8d6b04db4c4d`.
Producer invocation: `37e8a93e80c94e75885c7a2f0949bf1c`; guard invocation:
`8db79012064548eebc606ea0856d6873`. The controller recorded actual PID1 events
and both physical drains. V2 binds this receipt, exact scope/release/remount proof,
stderr denial and guard sample. All V1 source, units, files and roots stay intact.

## Repair and access contract

After the **new V2** guard completes and drains, root validates its exact sample,
freezes that original from root:root0600 to root:root0400, then creates a
byte-identical root:1000 **0440** copy at `guard-proof-readable/sample.json`.
The copy's parent is root:1000 **2750**. The original guard directory stays
root:root **0700**. No original V1 permission changes.

The release binds both SHA-256s, distinct inodes, full identities, original
pre-freeze/frozen modes, producer invocation/PID and scope digest. Inside UID1000
checks only the readable copy and its bound provenance. Root rechecks both files
and identities after producer drain. Positive EOF admission also rechecks the
new negative fixture's guard transport. No guard check is bypassed.

`actor-access-plan.json` covers every inside read/write class:

- Sealed scripts/checkpoint text: root-owned0444 under the0555 kit.
- Scope/release: root:1000 0440; remount/copied-guard proof parents:2750.
- All six bound inputs retain their recorded owners, modes and noexec flags.
  Every actual row grants UID/GID1000 read access. The actual node/worker images
  are root:1000 0550 below root:1000 0750, with traversable ancestors.
- Runtime directories:1000:1000 0700. Only the exact EOF proof child receives
  `ExecPaths`; source/remaining scratch stay noexec. Its copy is1000:1000 0550,
  stdout/stderr1000:1000 0600. No protocol frame is sent. `/proc` inspection is
  of self or the same-UID child.
- Original guard, source/control acceptances, guard plan and failure evidence
  are root-controller reads. The dropped actor never opens those originals.

## Fresh generation and controller sequence

New kits:

- `/var/lib/jetstreamer/horizon266-115161723-retained-workerless-dec12-v2`
- `/var/lib/jetstreamer/horizon266-115161723-retained-worker-eof-dec12-v2`

New units:
`horizon-qualify-266-115161723-retained-namespace-dec12-v2.service` and
`horizon-qualify-266-115161723-retained-worker-eof-dec12-v2.service`, each with its
own `-guard.service`. Runtime roots end in `retained-v2` and
`retained-v2-worker-eof`. No V1 runtime path is reused.

Each phase proposes CPU60 plus guard61, excluded siblings124–125, 2GiB producer
plus1GiB guard, no swap,144MiB disk and90seconds maximum. They run serially with
separate fresh full-roster fits and150seconds reporting headroom. These are
proposed charges, not reservations. No compiler or payload transfer is needed.

Accepted E266 source remains `0dfbb8b9…` / candidate `9590d1d3…`; all five
checkpoints and the raw predecessor cursor are unchanged. Exact E212 controls
remain `4c596a03…` / `0c653b67…`. **A completed v1002 or later report binding that
same pair is an explicit preparation/runtime parameter. V1001 is rejected.**

1. Review/publish this additive source and verify exact remote containment.
2. Run `prepare.py --base-plan PATH SHA256 --acceptance PATH SHA256 --candidate
   PATH SHA256 --source-sha256 SHA256 --source-revision COMMIT --report
   COMPLETED_V1002_OR_LATER_PATH SHA256 --namespace-revision PUBLISHED_COMMIT
   --namespace-tree CHECKOUT --stage NEW_PRIVATE_STAGE`. This writes inert
   metadata/scripts and two deployment plans. It does not seal or run.
3. Seal both fresh V2 plans through the qualified sealer.
4. Freshly admit `sudo -n /usr/bin/python3 -IB WORKERLESS_V2_KIT/fixture.py qualify`.
   Require actual EACCES, empty output, guard/PID1 closure and its new drain.
5. Freshly admit `sudo -n /usr/bin/python3 -IB EOF_V2_KIT/fixture.py qualify
   EXACT_NEW_WORKERLESS_DRAIN_SHA256`. Require copy exit0, zero bytes/frames,
   reaping within5seconds and actual fixture/guard drain.
6. A later production launcher needs both proofs and its own controls/guard/fit.
   These receipts do not authorize replay or publication.

## Offline checks

`test_namespace.py` covers actual source, failed V1 and completed report metadata,
private mounts/credentials, checkpoint/authority/failure mutations, seal member
sets, new paths, actor access plan and regenerated source equality. It requires
a genuine completed v1002 report when present. While it is pending, only the
report parser uses a marked in-memory future-generation fixture derived from
v1001 metadata; it writes no report or receipt. Runtime preparation always
requires a genuine completed v1002 or later report.

`test_permissions.py --stage NEW_PRIVATE_PATH` stages small representative
metadata, copies existing guard sample bytes, drops a Python child to
UID/GID1000 without groups/capabilities and with NoNewPrivileges, and checks14
reads, owned writes and two denials: original guard unreadable and copy
unwritable. It never executes a worker or uses a service/mount/namespace. Staged
files are retained. The suite also tests guard sample/transport mutations.

```sh
sudo -n python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_namespace_v2/test_namespace.py -v
sudo -n python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_namespace_v2/test_permissions.py --stage /tmp/NEW_PRIVATE_UID_FIXTURE -v
```

GCS identity remains historical-only. No credentials or payloads change.
Controller owns publication, sealing, admission and actual fixture execution.
