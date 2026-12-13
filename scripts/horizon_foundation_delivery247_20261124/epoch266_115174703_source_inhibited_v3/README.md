# Epoch 266 retained source through 115174703

The validator extends the verified checkpoint at 115167580 by 7,123 positions,
including 6,400 finalized blocks and 723 skips. The retained cold bootstrap is
115133733. The full candidate has 40,970 positions, 34,000 blocks and 6,970 skips.
The previous 33,847 positions remain mandatory for strict comparison, including
every archive field and the ten checkpoint fields. The historical write cursor
delta stays historical. No new snapshot transfer is requested.

The Rust program accepts the previous collector reconciliation, exact output and
input identities, seven checkpoint records, authenticated metadata and finalized
pages. Only the final source-validation phase reads the pinned slot-range table
to determine the extension's indexed byte count. It cannot launch a replay,
verify the future overlap or authorize publication.

## Prepare under root control

Preserve both clean detached checkouts. Publish the operator revision from a
separate integration checkout, retaining the validator revision as an ancestor.
The renderer checks each selected file against the frozen trees and the published
account-updates tip. Use the actual operator commit in OPERATOR_REV. The private
stage must be new.

```sh
W=/home/ubuntu/.jetstreamer-private
D=scripts/horizon_foundation_delivery247_20261124
SOURCE="$W/foundation266-independent115174703-joint-dec13-v1"
OPERATOR="$W/foundation266-independent115174703-inhibited-dec13-v3"
PACKAGE="$OPERATOR/$D/epoch266_115174703_source_inhibited_v3"
STAGE="$W/queue-audit-20261210.vrXfEf6g/266-next-115174703-inhibited-source-dec13-v3"
KIT=/var/lib/jetstreamer/horizon266-115174703-retained-source-build-dec13-v3
sudo -n /usr/bin/python3 -IB "$SOURCE/$D/epoch266_115174703_retained_source/test_metadata.py"
/usr/bin/python3 -IB "$PACKAGE/test_qualification.py"
sudo -n /usr/bin/python3 -IB "$PACKAGE/prepare.py" --revision "$OPERATOR_REV" --stage "$STAGE"
```

Use the emitted deployment plan's exact SHA-256 as PLAN_SHA. Check the sealer
receipt and the 20 immutable members, then create only the new output directory.

```sh
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment \
  "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" \
  --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n mkdir -m 0700 "$KIT/output"
```

## Admission window

Use the authenticated report from v1040 or later descended from v1039.
It must include the qualified joint controls, the switched E264 dispatch,
the E212 handoff and its failed startup evidence. E212 is inhibited. Its failed
unit and all seven companion units must match the captured drain. An E212
registration, guard, new invocation or readiness blocks admission. E264 must
still be active. Use this route before any E227 production launch.

The three required SHA-256 arguments identify these exact documents.

| Argument | Receipt |
| --- | --- |
| --qualified | queue-audit-20261210.vrXfEf6g/212-91692166-joint-controls-dec13-v1/qualified-controls.json |
| --dispatch | /var/lib/jetstreamer/horizon264-114156709-retained-after212-dispatch-dec13-v1/verified-installation.json |
| --handoff | /var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1/qualified-controls-handoff.json |

If staged E253 has completed, add `--completion253 "$COMPLETION253_SHA"` using
the verified completion under horizon253-staged-reader-delivery-dec13-v2.
Otherwise the census must charge the live staged E253 owner. Historical
failed owners stay drained. The fresh native census and the locked check
must agree on the report, producer and watcher identities, source ancestry,
guard timers, remaining growth, reservations and held mount charges.

```sh
QUALIFIED_SHA=d61e435c657f5e401d17c63ccd50aa9764eafa5c601c292fc81ea1f7e42bce5b
DISPATCH_SHA=fec98ababc3740d399396835f76faaef3efc69303a42e43190bee699fc7e98e6
HANDOFF_SHA=9b5df99f1d4e22c50de3dd6a3ebb58945e29a24ce2fc429f5e9ccab8e5879bc4
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$KIT/admit.py" \
  --qualified "$QUALIFIED_SHA" --dispatch "$DISPATCH_SHA" \
  --handoff "$HANDOFF_SHA" \
  --completed-report "$COMPLETION_PATH" "$COMPLETION_SHA" \
  --deployment-plan "$STAGE/deployment-plan.json" "$PLAN_SHA"
```

The proposed transient service uses CPUs 56 and 57 and excludes the sibling
cores 120 and 121. It has 1 GiB of memory, zero swap and 128 MiB of persistent
space. The private 128 MiB tmpfs is inside the memory limit. The maximum
runtime is 120 seconds, with over 90 seconds left before the reporting boundary.
This compiler needs a serial admission window through its actual drain.

The five phases compile the tests, run the 13 normal selectors, explicitly run
the ignored `tests::actual_source_metadata`, compile the validator, and run
the validator against the real captured inputs. The recipe gives all selector
names, exact offline compiler arguments and dependency hashes.

After PID 1 has recorded success and the unit has drained, supply the actual
SHA-256 of `$KIT/output/build.json`.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/finish.py" "$BUILD_SHA"
```

The finalizer verifies the invocation, PID 1 cursor, physical drain, all five
commands, both transcripts, dependency maps and proposal digest before writing
`accepted-build.json`. The proposed source candidate stays private.

## E253 service identity

The third kit uses the reload check from the E212 retry. It accepts only the original service command and the exact status change sampled in v1040. The executable, arguments, PID, invocation, process start ticks, cgroup and limits must still match. The first two kits remain closed.
