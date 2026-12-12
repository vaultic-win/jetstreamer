# Epoch 231 strict comparison after the timeout

The producer reached slot 99,950,049. Invocation
`ce2a5958bffe4d188f0219a43bf45cac` independently verified all 30,675
positions (28,000 blocks and 2,675 skipped slots) and saved
`poh-completion.json` at digest `3269e8b2`. Its subsequent strict
comparison timed out after 800 seconds. PID 1 recorded exit status 1 and
7,874,248,704 bytes of peak memory with zero swap. Keep this failed worker
and the producer's post-exit guard failure loaded. Preserve their histories,
the original verifier tree and both private outputs.

This generation reuses the completed PoH and calls the original Rust
comparator `a860c816` with the same terminal and PoH digests. It compares
22,465 positions through slot 99,941,839 (20,700 blocks and 1,765 skips),
all record fields, ten checkpoint fields, the three earlier seams and
the raw write interval [118278697028, 118351150055). The end cursor of
the current terminal is 118376056735. The prior recovery for 15,114
positions took about 1,411 seconds between its launch and completion
receipts. A linear estimate is about 2,097 seconds here. The actual
time depends on record density and host load.

## Source qualification

Wait for E227 strict recovery and its collection to drain before publishing
the changed registry. Its active gates require the previous registry at the
published tip. Keep all consumers of the recovery's roster on compatible
native and fleet builds while it runs. In particular, handle any upcoming
automatic dispatch that still points to the earlier census before admitting
this worker. Do not replace or reset an old verification unit.

Use the matched native and fleet qualification commands, features, dependency
sets and suites from the canonical `48e3ba873` generation. Keep the sealed
kit packet format, all 111 native and 49 fleet exact selectors and all
existing native registry prerequisites. Append the nonignored selector in
`recovery-selectors.json` to native `additional_exact_tests` and to the
fleet kit's native registry prerequisite list. This selector runs in native.

```
native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact
```

Both compiled maps must include this directory's `verify_private.py` and the
canonical `tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs`.
Only that registry changes among 873 unique original control and reader
paths. The retained reader contributes 77 paths with 23 overlaps. The new
actor adds one path. With this change alone expect 301 native and 674 fleet
paths. The 112 original comparator inputs and the 119 current collector
inputs must remain byte-identical. No collector build is required. The
operator reviews the historical 804 inputs against their historical revision
and the retained 872 against the new revision. New native and fleet inputs
must match the build and published tip through final collection.

## Root operator sequence

Use a clean checkout containing the published build and operator changes.
The installed authority must come from the newly accepted native and fleet
builds. Use actual paths and authenticated SHA-256 digests of the sealed
kits packet, native roster release and fleet acceptance. Preserve any prior
staging attempts and use a fresh absolute staging directory.

```sh
set -euo pipefail
q="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery"
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
stage="$audit/231-strict-99950049-recovery-v996-dec12-v1"
sudo -n /usr/bin/python3 -IB "$q/test_recovery.py"
sudo -n /usr/bin/python3 -IB "$q/review_retained.py" "$(git rev-parse HEAD)"
sudo -n /usr/bin/python3 -IB "$q/prepare.py" \
  --packet "$SEALED_KITS_PATH" "$SEALED_KITS_SHA" \
  --native "$NATIVE_RELEASE_PATH" "$NATIVE_RELEASE_SHA" \
  --fleet "$FLEET_ACCEPTANCE_PATH" "$FLEET_ACCEPTANCE_SHA" \
  --stage "$stage" --seal
```

Preparation checks the two new compiler invocations, PID 1 successes,
physical drains, source maps and unchanged historical evidence. It verifies
the unit templates and seals a new directory under
`/var/lib/jetstreamer/horizon231-99950049-strict-recovery-dec12-v1`.
Use the exact prepared receipt digest and installation command it returns.

```sh
sudo -n systemd-run --scope --quiet \
  --unit=foundation231-99950049-strict-recovery-install-v1.scope \
  --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
  /usr/bin/python3 -IB "$q/install.py" "$stage/prepared.json" "$PREPARED_SHA"
```

The installer takes a fresh locked fit for CPUs 38–41 and 44 plus siblings
102–105 and 108, 17.5 GiB of memory with zero swap, and 136 MiB of evidence.
It checks that the E227 controller has exited and retains all real owners
and held receiver charges using `2755ff6a` and `e38a73d5`. It installs two
idle handlers. Confirm the installation receipt and physical drain of the
installer before starting the dispatcher in an approved window.

```sh
sudo -n /usr/bin/systemctl start foundation-231-99950049-strict-recovery-dispatch-v1.service
```

Dispatch and collection each use CPU 44, 1 GiB memory, no swap, a 4 MiB
evidence allowance and 240 seconds maximum. Keep 44 and sibling 108 available
for collection. Dispatch takes a new full fit for the 16 GiB worker on CPUs
38–41 and siblings 102–105 with no swap and 128 MiB for evidence. The
comparison timeout is 4,110 seconds within a 4,200-second service. The
worker writes separate launch, comparison plan, overlap and completion
receipts. Its successful exit schedules collection. The collector verifies
the new worker's PID 1 success and physical drain. After collection itself
exits and drains, bind its actual `verified-drain.json` digest.

```sh
sudo -n /usr/bin/python3 -IB "$q/accept.py" "$ACTUAL_VERIFIED_DRAIN_SHA"
```

The last command checks both successful invocations and their physical
drains, revalidates the original failure and full PoH, then writes the
new `root-accepted-composite.json`. Consumers must bind the new evidence
explicitly. Until then the strict prefix remains unverified. This route
grants no replay, cursor translation, join, upload or publication authority.
