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
OPERATOR="$W/foundation266-independent115174703-qualification-dec13-v1"
PACKAGE="$OPERATOR/$D/epoch266_115174703_source_qualification"
STAGE="$W/queue-audit-20261210.vrXfEf6g/266-next-115174703-joint-source-dec13-v1"
KIT=/var/lib/jetstreamer/horizon266-115174703-retained-source-build-dec13-v1
sudo -n /usr/bin/python3 -IB "$SOURCE/$D/epoch266_115174703_retained_source/test_metadata.py"
/usr/bin/python3 -IB "$PACKAGE/test_qualification.py"
sudo -n /usr/bin/python3 -IB "$PACKAGE/prepare.py" --revision "$OPERATOR_REV" --stage "$STAGE"
```

Use the emitted deployment plan's exact SHA-256 as PLAN_SHA. Check the sealer
receipt and the 19 immutable members, then create only the new output directory.

```sh
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment \
  "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" \
  --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n mkdir -m 0700 "$KIT/output"
```

## Admission window

Use a completed post-launch observation from v1040 onward. It must descend
through v1039, show the E212 and E264 producers active and include the actual
joint controls, direct E264 transition and staged E253 controls. A prelaunch
review cannot satisfy this contract. Run before a new E227 producer is admitted
and before either active producer hands off to verification. A changed topology
requires its own qualified fit.

The four required SHA-256 arguments refer to these exact documents.

| Argument | Receipt |
| --- | --- |
| --qualified | queue-audit-20261210.vrXfEf6g/212-91692166-joint-controls-dec13-v1/qualified-controls.json |
| --dispatch | /var/lib/jetstreamer/horizon264-114156709-retained-after212-dispatch-dec13-v1/verified-installation.json |
| --handoff | /var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1/qualified-controls-handoff.json |
| --registration | /var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1/cadence-registration.json |

If staged E253 has completed, add `--completion253 "$COMPLETION253_SHA"` using
the verified completion under horizon253-staged-reader-delivery-dec13-v2.
Otherwise the census must charge the live staged E253 owner. Historical
failed owners stay drained. The fresh native census and the locked check
must agree on the report, producer and watcher identities, source ancestry,
guard timers, remaining growth, reservations and held mount charges.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/admit.py" \
  --qualified "$QUALIFIED_SHA" --dispatch "$DISPATCH_SHA" \
  --handoff "$HANDOFF_SHA" --registration "$REGISTRATION_SHA" \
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
