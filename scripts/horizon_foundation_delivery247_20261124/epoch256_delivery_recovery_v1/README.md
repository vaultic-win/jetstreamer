# E256 ordinary delivery recovery

This source prepares a new uploader invocation after the Git authorization
failure and the later multipart denial. The source, compiler plans and peer
switches carry no permission to upload, publish an epoch status or retire data.
The coordinator owns those decisions. This directory has no scheduler.

## Scope and compatibility

The retained evidence includes the first failed unit's archived receipts, the
second unit's unchanged state, and its local playback proof. The new uploader
checks the same 178,812,904,553-byte archive and 80-byte sidecar. It runs fresh
local playback, a complete remote digest readback and public playback. The
earlier successful local read alone gives no delivery credit.

The compiler admission requires the E266 V2 controls, the original active
E212 and E266 registrations and guards, and the staged E253 uploader or its
accepted completion. The closure helper comes from
`c7d74928e0ef566194cae82c8556d0aed27eda16`. Its SHA-256 is
`9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b`.
It verifies E264's 28,173-position full result, 20,740-position strict overlap,
PID 1 success for both worker and collector, and physical drain. V1046 is the
earliest compatible observation. A later observation must retain the exact
lineage and an eligible owner set. The original V1046 deadline was 13:19:34 UTC
on 2026-12-13.

A new E227 or E231 owner, another registration, a closing peer, or a changed
control generation requires a fresh compatibility review before using this
route. Rebind and qualify the affected controls if their source or owner checks
no longer match. Never remove a live owner from a census. Keep the collector
and verification workers on their original scopes.

## Source history and compiler inputs

Merge the whole restored descendant and the shared closure helper into the
publication branch. Preserve the private revision in history while keeping the
canonical source paths at their original published bytes. The public tip must
contain the E227 V5 and V5b commits as well. The complete original 18 aliases
remain available. The new native and fleet builds use two changed module
paths and three added inputs. The E266 V2 collector stays byte-identical.

Use a clean published checkout for the operator scripts and two clean detached
worktrees for the pinned compiler inputs. The following commands are for the
coordinator only. Run the worktree commands once if the locations are unused.
Keep the existing repository identity and the shared origin tracking ref.

```sh
W=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
A="$W/queue-audit-20261210.vrXfEf6g/256-delivery-recovery-dec13-v1"
D=scripts/horizon_foundation_delivery247_20261124
Q="$D/epoch256_delivery_recovery_v1"
J="$D/epoch256_recovery_compilers_v1"
BUILD=a29b3e1d9bdaa54666c4baba34406fe5bc829d18
PUBLISHED=4c18ac8ac05e7401ae41c09ec21d42f371b50f59
HELPER=cf4a6e82b2078e879ffc714d9b8c546d1fc13e06
git worktree add --detach "$W/foundation256-delivery-private-dec13-v1" "$BUILD"
git worktree add --detach "$W/foundation256-write-probe-private-dec13-v1" "$HELPER"
```

The metadata tests read only the designated immutable controls. The final two
need a privileged reader. They do not invoke a compiler or a service.

```sh
/usr/bin/python3 -IB "$Q/test_dispatch.py"
/usr/bin/python3 -IB "$Q/test_transport.py"
sudo -n /usr/bin/python3 -IB "$Q/test_transition.py"
sudo -n /usr/bin/python3 -IB "$J/test_compiler.py"
```

After source publication and an explicit release for qualification, prepare and
seal the three kits. Check the static source policy against
`2bc6b2b4328fe5b0fe99d13a33030c6dd32d86606c5ee2b38c2fb4d59041c27f`.
Each role has 27 sealed members. Use the current completed report path
`REPORT` and its actual digest `REPORT_SHA`. If E253 has closed, supply
`--completion253` followed by its real completion SHA on each compiler call.

```sh
sudo -n /usr/bin/python3 -IB "$J/qualify.py" prepare
sudo -n /usr/bin/python3 -IB "$J/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$J/qualify.py" helper --completed-report "$REPORT" "$REPORT_SHA"
sudo -n /usr/bin/python3 -IB "$J/qualify.py" native --completed-report "$REPORT" "$REPORT_SHA"
sudo -n /usr/bin/python3 -IB "$J/qualify.py" fleet --completed-report "$REPORT" "$REPORT_SHA"
sudo -n /usr/bin/python3 -IB "$J/qualify.py" finish
```

Run the roles in order. Each obtains an independent admission, checks all
owners, guards, CPUs, sibling threads, memory and storage, and requires its
full duration plus 90 seconds before the reporting boundary. If the next role
does not fit the window, keep the accepted receipts and use the next genuine
report for that role. Preserve any failed attempt and its evidence for review.

| Role | CPUs | Memory, swap disabled | Persistent allowance | Maximum runtime | Required exact selectors |
| --- | --- | --- | --- | --- | --- |
| Helper | 52–55 | 6 GiB | 512 MiB | 180 s | 16 |
| Native roster | 52–55 | 6 GiB | 128 MiB | 180 s | 305 |
| Fleet | 52–55 | 6 GiB | 128 MiB | 240 s | 84 |

The private 1 GiB temporary filesystem is charged inside each role's memory
cap. Exclude SMT siblings 116–119. The unchanged collector has 405 exact
selectors. The native registry carries 243 historical and 23 additional
selectors. The native suite must actually pass the ignored historical E256
fixture. Qualification authenticates 929 unique compiled paths and 1,027
published paths. The helper compiler acceptance and its deployed acceptance
are separate. Only the latter may be passed to the dispatcher.

## Switch the two unused peer dispatchers

Record `QUALIFIED_SHA` from the actual `finish` result. Perform these steps
for `EPOCH=212`, then `EPOCH=266`. Each needs a distinct unused absolute
`STAGE` below `$W`. Use the exact sealer argument vector returned by that
epoch's prepare step as root, then use its genuine prepared SHA.

```sh
sudo -n /usr/bin/python3 -IB "$Q/transition$EPOCH.py" prepare \
  --controls "$A/qualified-controls.json" --controls-sha "$QUALIFIED_SHA" \
  --revision "$BUILD" --published "$PUBLISHED" --stage "$STAGE"
```

After checking the seal, install the dispatch link and collect its evidence.

```sh
sudo -n /usr/bin/python3 -IB "$Q/transition$EPOCH.py" install \
  --controls "$A/qualified-controls.json" --controls-sha "$QUALIFIED_SHA" \
  --revision "$BUILD" --published "$PUBLISHED" --stage "$STAGE" \
  --prepared-sha "$PREPARED_SHA"
sudo -n /usr/bin/python3 -IB "$Q/transition$EPOCH.py" evidence \
  --installation-sha "$INSTALLATION_SHA"
```

Each transition requires the exact active producer and watcher lifetime, the
original protected controls, healthy guards, and an unused verifier. Only the
dispatcher unit link is exchanged. The prior symlink remains under a distinct
backup name. The E212 transition also verifies its previous dispatcher switch.
Preserve every worker, collector, registration and existing evidence file. Feed
the two additive evidence records to the reporting owner. Stop at any changed
watcher, terminal or used verifier, and review the actual phase.

## Pair check and controlled delivery

Use `SWITCH212_SHA` and `SWITCH266_SHA` from the two verified installation
receipts. The review returns the authorized paths and hashes for the native
release, fleet acceptance and deployed helper. Record those as `RELEASE_SHA`,
`FLEET_SHA` and `DEPLOYED_SHA`. The native check reads the shared origin.

```sh
sudo -n /usr/bin/python3 -IB "$Q/review_ready.py" "$QUALIFIED_SHA" "$SWITCH212_SHA" "$SWITCH266_SHA"
N="$V/horizon256-delivery-recovery-dec13-v1-native"
F="$V/horizon256-delivery-recovery-dec13-v1-fleet"
BINARY="$N/output/horizon-native262-foundation-roster"
PREP=e77db51ce60b122fb62e1c7741ecd2cb01157b25efc29742dd94d25feb5358ac
CLOSED=ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b
sudo -n "$BINARY" --delivery256-recovery-check "$N/native-roster-release.json" \
  "$RELEASE_SHA" "$F/accepted-build.json" "$FLEET_SHA" "$PREP"
```

Before launch, the coordinator must integrate the new paired controls,
dispatcher evidence and pipeline claim format into reporting and confirm the
approved private credential channel and Git agent. Never put credentials in
arguments, logs, output or operator files. A previous multipart denial is
retained as failure evidence. It gives no proof of current write access.

Only under actual shipment authorization, run the private sender under the
configured operator account. It performs its own narrowly scoped privilege
transition. The native dispatcher takes fresh locks, inventory, source,
ownership and resource checks. The 32 GiB uploader uses CPUs 52–55, excludes
116–119, permits no swap, reserves 1 GiB of local evidence, and has an
86,400-second ceiling. No capacity is reserved by this document.

```sh
/usr/bin/python3 -IB "$Q/submit.py" launch "$RELEASE_SHA" "$FLEET_SHA" "$CLOSED" "$DEPLOYED_SHA"
```

The permission probe creates one multipart ID for the exact archive key, sends
no parts, journals the ID privately, aborts its own upload and checks absence.
If interrupted after the own-ID journal exists, retain the entire state.
Only separately authorized cleanup may use the following command. It verifies
the original plan and intent, targets that ID alone and cannot start delivery.

```sh
/usr/bin/python3 -IB "$Q/submit.py" abort-own "$RELEASE_SHA" "$FLEET_SHA" "$CLOSED" "$DEPLOYED_SHA"
```

The actual unit is `horizon-upload-256-recovery-reader-dec13-v1.service`.
Add the genuine `pipeline-claim.json` from
`/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1` as
epoch 256, phase `upload-readback`. Bind its exact unit, invocation ID,
expected command, admission and launch. Report success only after actual PID 1
success, physical drain and the following collector check with the real launch SHA.

```sh
sudo -n "$BINARY" --delivery256-recovery-collect "$LAUNCH_SHA"
```

The command leaves the original archive, sidecar, reader scratch and failed
attempts in custody. Retirement, capacity credit and external status changes
are outside these commands.
