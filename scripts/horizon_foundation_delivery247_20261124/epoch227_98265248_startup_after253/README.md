# Separate E227 startup proof after the V2 namespace fixtures

This package is a prerequisite only. It does not start the retained node or
historical replay worker. The actual V2 kernel-denial and copied-worker EOF
fixtures and their emitted `startup-prerequisites.json` must already exist.
Their independent drains, private alias proof, original parent/worker hashes,
seven input identities, full checkpoint semantics and recovered strict prefix
are rechecked before the inert layout is admitted.

The existing accepted V2 guard (`73d291ca…`) observes the fresh V2 HOME
backing. A private bind presents that backing at the V1 path compiled into
the original node. The original V1 host tree remains unchanged. Source,
input, placeholder and receipt handling distinguishes the host path from
the producer-visible path; only the four embedded input targets are mapped
to the new host backing. Each of the seven source binds remains read-only
and non-executable. Scratch is a separate executable, no-swap tmpfs.

The inert process must wait for a genuine guard sample, then copy and run
the exact already-qualified inert executable. Root observes that executable
in a second successful guard sample. The main shell waits while root drains
the timer and last guard invocation. Only then may the shell exit. The
original eight fixture files are retained by no-replace rename; genuine
PID 1 closure and an empty reusable V2 root are required for the profile.
The guard's oneshot deadline uses `TimeoutStartSec=20`.

## Current placement

The single inert proposal uses CPU 38 and guard CPU 44, excluding siblings
102 and 108. Its producer, guard and controller budgets total 2 GiB without
swap. Incremental persistent storage is 144 MiB. The 160 GiB virtual tmpfs
is charged within the producer's 512 MiB memory limit; it is not filled.
Runtime is bounded by 120 seconds with another 90 seconds before the next
routine report. The complete E253 V3 roster, existing E264 ownership,
guards and held memory are checked through the literal previously qualified
admission helpers. No owner is omitted or projected away.

This prerequisite is intentionally scheduled before the new E212 controls
are activated. It refuses a different roster or a live E212 generation it
cannot account for. Final E227 production enrollment must use the new
E212-aware controls, preserve E253 and E264, and obtain another fresh fit.
The resulting profile explicitly keeps resource qualification and consumer
enrollment pending; it grants no replay, strict-overlap or publication credit.

## Root-owned commands

The source-only offline test is:

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_after253/test_startup.py
```

Publish the source and use a clean detached checkout. `STARTUP_SHA` must
be the actual V2 handoff receipt digest. `REVIEW_SHA` is the exact aggregate
returned by the review. No placeholder or prospective fixture result is valid.

```sh
P="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_after253"
STAGE=/home/ubuntu/.jetstreamer-private/227-98265248-inert-startup-stage-dec13-v2
T=/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v2
sudo -n /usr/bin/python3 -IB "$P/prepare_startup.py" review --revision "$REVISION" --startup-sha "$STARTUP_SHA"
sudo -n /usr/bin/python3 -IB "$P/prepare_startup.py" seal --revision "$REVISION" --startup-sha "$STARTUP_SHA" --aggregate "$REVIEW_SHA" --stage "$STAGE"
sudo -n /usr/bin/python3 -IB "$T/startup-controller.py" qualify --report "$REPORT" --report-sha256 "$REPORT_SHA"
```

If the exact staged E253 delivery has since completed, the admission requires
its genuine digest as `--completion253 "$COMPLETION_SHA"` as well as verified
absence of the previous owner. It does not adopt a different E253 invocation.

Expected final paths are:

- `/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v2/startup-fixture.json`
- `/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-production-v2/profile.json`

A failed generation retains its evidence. No compiler, fixture, stage,
resource admission or production service was run to prepare these sources.
