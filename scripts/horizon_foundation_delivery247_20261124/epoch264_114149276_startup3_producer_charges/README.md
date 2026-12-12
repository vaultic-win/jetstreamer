# E264 producer with corrected watcher accounting

The earlier production CLI recognized this generation. Its capacity quote priced
the watcher at 1 GiB. The watcher runs with a 2 GiB limit. This generation
requires the replay's 144 GiB, guard's 1 GiB, watcher's 2 GiB and startup scope's
512 MiB. Both native quote fields must equal 158,376,919,040 bytes. CPU 34 guards
the replay on 28–33. CPU 35 watches for its terminal state. This source change
does not reserve resources, establish a fit or authorize publication.

## Source and build custody

Publish only a descendant of the restored bd0679727 containing this operator.
The private build revision 5a69ae127 has a single change to focused.rs.
The public tree maintains the prior canonical file and all V3 and joint aliases.
The added focused_startup264_charges_v1.rs is byte-identical to that private
change. The charge-relocations.json digest binds the two required native
selectors for watcher accounting and mandatory producer drain.

Use the accepted, drained native and linked fleet wrappers from that private
build. The operator rechecks both old build receipts, all source and dependency
maps, every exact selector, the two additional native regressions and the
127-selector registry linking fleet to native. The existing collector, seven
data bindings, replay profile, startup assets and verifier are unchanged.
Verifier release 5107fd6a and installation fa4164a1 retain their original
native build. A separate producer release references both original records.

## Scheduling

The earlier V3 and joint E230 rosters cannot price this active replay. Their
admission check compares the candidate total against the old total. Their live
watcher check requires the exact old memory limit. The E230 joint dispatcher
requests its roster after producer drain. E229's V3 dispatcher requests a
census for full PoH. E229's separate strict_prefix.py launch requests another
one after full PoH. Its collect branch requests none.

The safest order is to let both predecessor verification chains finish.
If scheduling overlaps, wait for successful E230 verifier admission and
dispatcher drain, and for E229 strict admission or explicit deferral of that
strict launch until E264 drains. Avoid stale-roster censuses throughout the
E264 replay and watcher lifetime. Only use the corrected pair for reporting
and new admissions then. The E230 full and strict worker and already admitted
E229 strict worker require no repeat census. Any overlap still needs the
current full fit. E264's original dispatcher runs only after replay, watcher
and guard closure, with no incompatible new dispatcher during its census.
Its admission receipt hardcodes sibling labels 64 and 65. The actual affinity
and disjointness checks correctly use 28, 29, 92 and 93. Derive placement from
the verified owner, topology and native scope.

## Root handoff

Use the standard deployment sealer for exactly launch.py, seal_producer.py and
source_gate.py in the new operator kit below. Keep all previous kits intact.
After real compiler success and drain, supply the published operator revision.

```sh
V=/var/lib/jetstreamer
KIT="$V/horizon264-114149276-startup3-producer-charges-v1"
PAIR="$V/horizon264-114149276-memory-controls-v1015-dec12-v1"
OLD=5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e
sudo -n /usr/bin/python3 -IB "$KIT/seal_producer.py" \
    --roster "$PAIR-native/accepted-build.json" --fleet "$PAIR-fleet/accepted-build.json" \
    --revision "$PUBLISHED_OPERATOR_REVISION" \
    --original-release "$V/horizon264-114149276-retained-disk-v3/dispatch-release-$OLD.json" \
    --original-sha256 "$OLD"
```

Use the returned producer release digest for the metadata check, then a new
full quote when ready. The launch takes another fresh quote and rechecks
placement under the cycle lock.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/launch.py" check "$PRODUCER_RELEASE_SHA256"
sudo -n /usr/bin/python3 -IB "$KIT/launch.py" quote "$PRODUCER_RELEASE_SHA256"
sudo -n systemd-run --scope --quiet --unit=foundation264-114149276-retained-disk-startup-v3.scope \
    --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
    /usr/bin/python3 -IB "$KIT/launch.py" launch "$PRODUCER_RELEASE_SHA256"
```

The 13 offline tests use the prior acceptance and old quote metadata, real
Git content and synthetic future test transcripts. They do not run a census,
build, sealer, verifier or replay.
