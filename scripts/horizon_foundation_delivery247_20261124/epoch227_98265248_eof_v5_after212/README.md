# Epoch 227 EOF-only V5 retry

This generation repairs the exact V4 EOF transport failure `3283ea1c0fcd565f71bc9933d8b25e8be5a98d6d7445d5cb81bbd348fd777956`. The V4 guard ran, but the controller refused its guard-copy helper before worker release. No copied-worker EOF or checkpoint credit is inferred. V4 source, roots, samples, readiness and both physical drains remain unchanged.

The V4 negative is reused by exact SHA `7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0`. Its source is `a48350275936703d1eb78432053071b6cac68d9b216f82805fa85dc057419a5e`. The complete deployed V4 source map and seal are checked before using its original source, guard, input, negative and historical validators.

V5 code is sealed to `/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-tools-dec13-v5`. Mutable receipts use `/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-dec13-v5`; the producer unit is `horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service`. Its host root is `/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v5-worker-eof`. No V4 negative is rerun.

The guard transport binds both the V5 kit and unit during creation and validation. A mocked end-to-end create/readable/recheck test uses the actual failed attempt's metadata with explicitly changed test identity, rejects foreign attempts, and performs no copy or service operation. The exact probe profile and all eight mount bindings are tested together from closed V4 metadata. The V4 capability set is unchanged; host namespace capture remains controller-only.

The V1 admission branch delegates the immutable V4 gate and requires E212 V1 inhibited. It charges CPUs 38–41 and sibling exclusions 102–105, 3 GiB combined no-swap RAM, 144 MiB persistent storage, 90 seconds execution and 90 seconds reporting headroom, with fresh full-roster/native pricing. It cannot admit after E212 V2 activates. That requires a separately published V2 adapter, never an assumption of absence.

Parent-only commands, from a clean published checkout:

    sudo -n python3 -IB PACKAGE/prepare.py review --revision PUBLISHED_REVISION
    sudo -n python3 -IB PACKAGE/prepare.py seal --revision PUBLISHED_REVISION --aggregate REVIEWED_AGGREGATE --stage /home/ubuntu/.jetstreamer-private/227-eof-retry-operator-stage-dec13-v5
    sudo -n python3 -IB /var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-tools-dec13-v5/fixture_eof.py qualify --source-sha ACTUAL_V5_SOURCE_SHA --report ACCEPTED_COMPLETION_PATH ACCEPTED_COMPLETION_SHA --drain-sha 7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0
    sudo -n python3 -IB /var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-tools-dec13-v5/handoff.py --source-sha a48350275936703d1eb78432053071b6cac68d9b216f82805fa85dc057419a5e --denial-sha 7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0 --eof-sha ACTUAL_V5_EOF_DRAIN_SHA --out /home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v4-eof5

Then use sibling `epoch227_98265248_startup_v4_aftereof5` for inert preparation. That code has a separate tools-v4-eof5 destination and consumes the actual V5 receipt while preserving V4 production root, unit, fixture and qualified guard. The original donor predecessor checker lacked its `pin` helper; this separate source supplies that pure validator. Actual inert acceptance and separately qualified native/collector/fleet controls remain prerequisites for replay.

Offline checks: `python3 -IB PACKAGE/test_v5.py` and the sibling startup `test_v3.py`. No operational qualification is claimed by those tests.
