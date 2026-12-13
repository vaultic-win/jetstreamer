# Retained epoch 227 at slot 98,265,248

This package admits a retained replay after epoch 229 has started. It keeps the original epoch 229 and 231 workers, collectors, registrations and unit names. Each live peer needs its own verified dispatcher replacement before epoch 227 admission. A peer that has already completed both the full PoH check and the strict overlap check can supply its verified drain instead.

## Source and ordering

Use an operator checkout containing these files and the restored source generation. Publish the restored commit or a descendant that keeps the original blob at each canonical path. Keep the private build checkout clean at its exact revision. The source check uses all 17 retained aliases and the original paths.

1. Complete the three control builds and retain their actual success and drain receipts. Preserve the original epoch 231 after-229 dispatcher. Epoch 229 calls its installer checks during both launch and initial verifier preparation.
2. Seal the epoch 227 launch plan using the accepted report of the epoch 229 controls. This step has no replay admission. It may precede the epoch 229 launch.
3. Launch epoch 229 using its own package. Prepare and install its original verifier at one unchanged published Git tip. The epoch 229 installer compares the reader plan including this tip. If epoch 231 already completed full and strict verification, use its genuine closed evidence for epoch 229.
4. For each still unused live dispatcher, prepare, seal, install and verify the replacement below. Epoch 231 preparation alone may occur earlier. Keep the old link active through completion of step 3. Skip any peer with verified full and strict closure. When a dispatcher has already run, wait for the actual closure receipts.
5. Use the sealed epoch 227 launcher's check and admit commands. Only the root operator schedules these actions. Both the controller and producer need a fresh capacity check, a current owner roster, sufficient report time and the recorded peer conditions.
6. After epoch 227 starts, prepare its separate full and strict verification packages. Later, admit epoch 229 strict verification with the epoch 227 aware controller projection when eligible.

No command in this runbook authorizes remote publication or normalized joins. The following paths are for this exact generation. Use the recorded digest for every variable named with a SHA suffix.

```sh
W=/home/ubuntu/.jetstreamer-private
A=$W/queue-audit-20261210.vrXfEf6g
V=/var/lib/jetstreamer
D=scripts/horizon_foundation_delivery247_20261124
Q=$W/foundation227-peer-operator-v1032-dec13/$D/epoch227_after229_dispatch_v1
K=$A/227-98265248-replay-build-dec13-v1
B=$V/horizon227-98265248-replay-build-dec13-v1
L=$V/horizon227-checkpoint-98265248-retained-launch-tools-v1
REPORT=/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1032/completion.json
REPORT_SHA=ed5ec2d23d87410b38d9ec9221cd88ee668e9bbf170273f34d7f6e23a7cfa282
sudo -n /usr/bin/python3 -IB "$Q/prepare_launch.py" \
    --base 5b98c98ab026cfaa333c26aef2a0eaed3db98200 \
    --revision 234303882b99fc158a2116fb8dc0a64a6848e493 \
    --restored a2f2c89b7c148763ed006ca43e781592637176f1 \
    --report "$REPORT" "$REPORT_SHA" \
    --profile-sha 320e3270a358031c464b9eac2056b7c9cc8cb8a6ab7d948cc30d591bb41d1a24 \
    --startup-sha 3d3f0696ceb85ce2840cea0dd62b31546c6fc283fda7914555dccce388576e9c \
    --accepted-guard bd2f884907332c2c2fe9f09cf059faed60c94c5030d44e0f2873c538e04433ac \
    --native-release "$B-native/native-roster-release.json" c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317 \
    --collector "$B-collector/accepted-build.json" 7b3baa92245afc6fca0ce6a5de499da2c5401f4b325c521703c498c03524dee7 \
    --fleet "$B-fleet/accepted-build.json" 514f9c5a8b5a5b14543857be1a856ee7ba529da4dd6d5c54f61b786fc3207be5 \
    --stage "$A/227-98265248-launch-preparation-dec13-v1" --seal
```

Use the resulting `plan.sha256` as `PLAN_SHA`. The original report authenticates the predecessor controls. Actual admission uses the current report and a fresh census.

## Replace one unused dispatcher

Select exactly one block per installation. For epoch 229, read the registration from `horizon229-99001853-retained-disk-v1/cadence-registration.json` and use the original `horizon229-99001853-retained-private-verification-v1/installation.json`. The prior digest for epoch 231 belongs to the **verified** after-229 installation.

```sh
EPOCH=229
REGISTRATION_SHA=$ACTUAL_229_REGISTRATION_SHA
PRIOR_SHA=$ACTUAL_229_ORIGINAL_INSTALLATION_SHA
```

```sh
EPOCH=231
REGISTRATION_SHA=7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8
PRIOR_SHA=e0cd630004bb3786f9156d35f423eb202cd0ebd52af50a4eadc409395cb870b6
```

Use a new stage in the control audit directory. The operator checks that each original service is unused and inactive, that the exact watcher still owns its hook, and that the producer and fresh guard are healthy. It rechecks the full compiled source sets and the original reader and collector identities. It retains 22 original references for epoch 229 and 28 for epoch 231.

```sh
STAGE=$K/install-$EPOCH-v1
sudo -n /usr/bin/python3 -IB "$Q/transition.py" "$EPOCH" prepare \
    --stage "$STAGE" --plan-sha "$PLAN_SHA" \
    --registration-sha "$REGISTRATION_SHA" --prior-installation-sha "$PRIOR_SHA"
```

Inspect the returned `prepared`, `scope`, `plan` and `seal_command`. Use the returned `prepared.sha256` as `PREPARED_SHA` and `plan.sha256` as `DEPLOYMENT_SHA` for this peer. The sealer covers the new dispatcher source, scope and unit. The unit changes only the actor location and dispatch scope digest.

```sh
sudo -n "$V/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment" \
    "$STAGE/deployment-plan.json" --plan-sha256 "$DEPLOYMENT_SHA" \
    --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$Q/transition.py" "$EPOCH" install \
    --stage "$STAGE" --plan-sha "$PLAN_SHA" \
    --registration-sha "$REGISTRATION_SHA" --prior-installation-sha "$PRIOR_SHA" \
    --prepared-sha "$PREPARED_SHA"
```

The installer records intent, exchanges the two links atomically, reloads the manager and rechecks both owners, the timer, fresh guard, link inodes and preserved files. It never starts a verifier or restarts a producer. An interrupted exchange may resume with the same sealed package and intent only while all unused-state checks still hold. A terminal or dispatch attempt blocks this path. Preserve both links and receipts if any check fails. Only `verified-installation.json` proves the switch.

```sh
sudo -n /usr/bin/python3 -IB "$Q/transition.py" "$EPOCH" evidence \
    --installation-sha "$VERIFIED_INSTALLATION_SHA"
```

The evidence command reads saved control records. It makes no live status query. Repeat with the other peer when eligible.

## Independent work after the switch

```sh
sudo -n /usr/bin/python3 -IB "$L/launch.py" check "$PLAN_SHA"
sudo -n /usr/bin/python3 -IB "$L/launch.py" admit "$PLAN_SHA"
```

Use the genuine producer launch receipt for `ACTUAL_227_LAUNCH_SHA`. The controller admission receipt is a separate object. Inspect the prepared proof and use the scoped installer command it emits. The controller success hook dispatches the full PoH check, then successful collection dispatches the strict comparison. Both require independent admission. The full window has 47,893 positions, 44,900 blocks and 2,993 skips. The overlap has 40,250 positions, 37,800 blocks and 2,450 skips. The strict comparison checks all ten fields at six checkpoints and the raw cursor interval from 112109474228 to 112232703399 exclusive.

```sh
sudo -n /usr/bin/python3 -IB "$Q/prepare_verification.py" \
    --launch-sha "$ACTUAL_227_LAUNCH_SHA" \
    --stage "$A/227-98265248-verification-preparation-dec13-v1" --seal
```

For epoch 229, use the original producer release digest. Its full PoH and predecessor checks must first succeed. Launch requires a fresh fit on CPUs 0 and 1 with 6 GiB and a 1,800 second limit. Collect only after the exact strict service has drained. The comparator, 15,636 positions and cursor rules are unchanged.

```sh
sudo -n /usr/bin/python3 -IB "$Q/strict_prefix.py" launch "$ORIGINAL_229_PRODUCER_RELEASE_SHA" --plan-sha "$PLAN_SHA"
sudo -n /usr/bin/python3 -IB "$Q/strict_prefix.py" collect "$ORIGINAL_229_PRODUCER_RELEASE_SHA" --plan-sha "$PLAN_SHA"
```

## Offline review

Run `/usr/bin/python3 -IB "$Q/test_transition.py"` in the source checkout. It uses local source and synthetic records only. It exercises both worker argument vectors, saved and effective watcher identities, timer and guard gates, both file permission contracts, the two allowed exchange layouts, bounded evidence, and rejection of prior attempts. The tests authorize no switch or replay.
