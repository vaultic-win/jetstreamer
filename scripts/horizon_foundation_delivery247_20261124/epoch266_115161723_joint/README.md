# E266 dispatch for the joint control generation

This route changes the census used by the still-unused E266 dispatch service. The running producer and its terminal watcher stay in place. The existing launch registration binds the original worker and collector. Their actors, seven control files, two release records and replay inputs retain their original locations. No new service is added. The original watcher's successful exit remains the sole trigger.

## Private build and published representation

Merge the E266 generator, dispatcher, selectors and joint compiler changes from `34ae4f414` with the E230 restoration code from `7aeac0b2b` before the E230 overlay. Apply E230 and E229 first, then E264 when included. Capture the resulting commit as `PRE_266`. From that clean detached private tree as UID 1000, run the following commands.

```bash
DIR=scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_joint
PRE_266=$(git rev-parse HEAD)
/usr/bin/python3 -IB "$DIR/overlay.py" emit
git add -- tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs "$DIR/emitted266.json"
git commit -m 'Enroll the E266 dispatcher while retaining its worker and collector'
BUILD=$(git rev-parse HEAD)
```

Use the E230 restore procedure in a separate checkout with `--with-229 --epoch266-base "$PRE_266"`. If E264 was included, also give it `--epoch229-emitted` with the revision immediately before E264. Set `PUBLISHED` to the actual restoration commit. Publish the restored descendant as a single branch update. The installer files can be added as an operator-only descendant. Keep `BUILD_TREE` clean and detached at `BUILD`. Use the joint compiler instructions after deploying the requested fixture profiles. Require all three successful, physically drained compiler runs and the full native and fleet test evidence. The additional native selector is nonignored.

| Included overlays | Native, collector, fleet source paths | Exact tests | Native selectors in fleet |
| --- | --- | --- | --- |
| E230, E229, E266 | 318, 137, 691 | 149, 300, 57 | 110 |
| E230, E229, E264, E266 | 320, 138, 693 | 154, 304, 58 | 115 |

## Preparation and activation

The operator must use the published version of `transition.py` and `dispatch.py` and a new absolute staging path in the private evidence tree. The following commands run separately under the coordinating operator's timing. Supply the actual returned digests at each step. The prepare and install checks both authenticate the private and restored sources, all compiler records, the old 127-file collector and the 77-file reader. They invoke the old collector's metadata-only source qualification command. They issue no replay or verifier admission.

```bash
OP="$PUBLIC_TREE/scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_joint"
STAGE=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115161723/joint-dispatch-v1009-v1
sudo -n /usr/bin/python3 -IB "$OP/transition.py" prepare --build-tree "$BUILD_TREE" --revision "$BUILD" --published "$PUBLISHED" --stage "$STAGE"
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$OP/transition.py" install --build-tree "$BUILD_TREE" --revision "$BUILD" --published "$PUBLISHED" --stage "$STAGE" --prepared-sha "$PREPARED_SHA"
sudo -n /usr/bin/python3 -IB "$OP/transition.py" evidence --installation-sha "$VERIFIED_INSTALL_SHA"
```

The prepare result reports `plan.sha256` and `prepared.sha256`. Its plan seals the new dispatcher, source gate, scope and service at `/var/lib/jetstreamer/horizon266-115161723-retained-joint-dispatch-v1`. Keep the stage and its preparation receipt in custody. The old package stays at `/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1`.

Install only while the exact original producer and watcher remain active, their timer and guard are healthy and all three verification services have never started. The cycle lock and repeated checks protect the switch. Installation exchanges the direct dispatcher symlink and its staged replacement with `RENAME_EXCHANGE`, saving the original link under the hidden name recorded in `installation.json`. It reloads PID 1 and verifies both handlers. The sole PID 1 mutation is `daemon-reload`. The operator never requests a start or resets a failure. The old collector link is checked before and after. A branch advancement between staging and installation requires a descendant whose complete revalidation reproduces all other preparation fields.

The staged `installation.json` records intent. A successful switch requires `verified-installation.json` and its actual digest. If interrupted, preserve both links, all receipts and every job. The same installation command can reconcile only the authenticated staged or exchanged layout while all ownership and unused checks still pass. A terminal record, a prior invocation or a changed link blocks the switch. For a verifier already admitted by the original dispatcher, keep that route through collection. For a failed dispatcher preserve all records for a separately qualified recovery.

## Reporting and verification

The evidence command is read-only. Its output has an empty prior custody mapping and additive evidence for the dispatch transition. Keep the original worker scope, installation, launch, completion and verified drain references. The joint dispatch writes `dispatch-<invocation>.json` in the new directory. The original worker's `admission.json` has an additional `joint_scope` reference. Its launch still contains the admission, terminal and owner. Credit for verification requires the original invocation-bound advancement and completion evidence.

The dispatcher waits for actual producer, guard and watcher closure, then obtains a fresh joint census and reconciles current ownership, guard limits, controller projection, held memory and disk under the existing cycle lock. It uses CPU 63 with 1 GiB for 180 seconds. The original worker requires CPUs 56–57 and siblings 120–121, 5 GiB without swap, and 64 MiB of evidence allowance. The 3,600-second limit includes up to 1,420 seconds for 27,990 positions of independent verification and 1,800 for 21,683 positions of strict overlap. The collector retains CPU 63 and 1 GiB. Scheduling, fit and genuine completion are independent of source preparation.
