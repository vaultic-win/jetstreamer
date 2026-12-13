# Verification handoff before the retained E229 replay through slot 99001853

Every peer needs either an unused dispatcher switched to these controls or a genuine terminal, full PoH, strict overlap, completed collection and physical drain. An earlier dispatcher invocation or terminal blocks replacement. Preserve all prior failures. An active or failed verifier cannot supply a closure.

Only the dispatcher link changes. Each producer, watcher, guard, reader, verifier and collector stays in place. The new dispatcher preserves the original worker scope, adds a separate census scope and takes a new full quote after the producer closes. The installer starts and stops no services.

| Epoch | Dispatcher and collector CPU | Verifier CPUs | Excluded siblings | Maximum verifier seconds | Preserved files |
| --- | ---: | --- | --- | ---: | ---: |
| 212 | 25 | 20–21 | 84–85 | 8,100 | 23 |
| 231 | 27 | 16–19 | 80–83 | 7,200 | 20 |
| 264 | 35 | 28–29 | 92–93 | 3,600 | 32 |
| 266 | 63 | 56–57 | 120–121 | 4,800 | 23 |

For E231 the original V4 verifier, six-CPU producer release, guard token and bootstrap proof must agree. For the other three epochs check both direct links against the V4 installation. E264 has another earlier dispatcher and a second retained link. Every protected file must retain its original bytes and inode.

## Source and compiler prerequisites

Follow [the E229 controls runbook](../joint_dispatch_229_controls_v1/README.md) from its own frozen checkout. Keep the peer checkout on the additive descendant containing these files. Publish only the additive head or a descendant preserving ancestry, the E231 launch repairs and all restored copies. Keep the private compiler checkout detached.

~~~bash
P=/home/ubuntu/.jetstreamer-private
A=$P/queue-audit-20261210.vrXfEf6g
PEER=$P/foundation229-peer-switch-v1029-dec13
S=$PEER/scripts/horizon_foundation_delivery247_20261124
J=$S/joint_dispatch_212_231_264_266
D=$S/epoch229_99001853_retained
OP=$(git -C "$PEER" rev-parse HEAD)
Q=$A/229-99001853-controls-v1029-dec13-v1
TREE=$P/foundation229-99001853-controls-private-v1029-dec13
BUILD=137005b5d119a094697f2d06bbfde1a354d8e09f
RESTORED=8302d1af7ccecca5f2a3a4a92916a0bcd73bd287
KITS_SHA=7f3c2566d5fc9ade09aeae02cfab0ff629918c143a48ca5db854dfd7cdca9fd4
BASE=/var/lib/jetstreamer/horizon229-99001853-controls-v1029-dec13-v1
NATIVE=$BASE-native/accepted-build.json
COLLECTOR=$BASE-collector/accepted-build.json
FLEET=$BASE-fleet/accepted-build.json
sudo -n /usr/bin/python3 -IB "$J/test_transition.py"
/usr/bin/python3 -IB "$D/test_peers.py"
~~~

The offline tests compare named static evidence and in-memory examples. Require three genuine compiler acceptances, PID 1 successes, physical drains and the current accepted observation before proceeding.

## Switch only an active replay with an unused dispatcher

Set E to the epoch under review. Only E231 is expected to need this action. Pass the three actual accepted-build digests. The tool checks service identities, process start ticks, timer, fresh guard, sealed inputs and launch scopes. It verifies the compiler plan and source mapping against the published tip.

~~~bash
E=231
STAGE="$Q/install-$E-v1"
args=(--build-tree "$TREE" --stage "$STAGE" --revision "$BUILD" --published "$RESTORED" --kits-sha "$KITS_SHA" --native-sha "$NATIVE_SHA" --collector-sha "$COLLECTOR_SHA" --fleet-sha "$FLEET_SHA")
sudo -n /usr/bin/python3 -IB "$J/transition.py" "$E" prepare "${args[@]}"
~~~

Use the resulting plan and prepared digests. The installer records the exact exchange intent, atomically exchanges both links under the campaign lock, reloads the system manager and rechecks owners, artifacts, service definitions and the guard. Keep the links and intent if interrupted. Only the same sealed inputs with the same untouched owners can resume. Use the returned verified installation digest for the peer.

~~~bash
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$J/transition.py" "$E" install "${args[@]}" --prepared-sha "$PREPARED_SHA"
sudo -n /usr/bin/python3 -IB "$J/transition.py" "$E" evidence --installation-sha "$INSTALL_SHA"
~~~

## Combine verified installations and completed peers

Set each PEER variable to its verified installation digest or the literal word `closed` after genuine completion. The combination checks only the installations. The release binder verifies each closed lane against its original registration, counts, raw cursor, PoH, strict overlap, PID 1 and physical drain. It also verifies the effective dispatcher and collector for each installed lane. All four choices are required, even with four closures.

~~~bash
peers=("$PEER_212" "$PEER_231" "$PEER_264" "$PEER_266")
release=(--revision "$OP" --roster "$NATIVE" --collector "$COLLECTOR" --fleet "$FLEET" --after229-dispatches "${peers[@]}")
sudo -n /usr/bin/python3 -IB "$J/combined_evidence.py" "${peers[@]}"
sudo -n /usr/bin/python3 -IB "$D/seal_dispatch.py" "${release[@]}"
~~~

## Admit the replay and verification separately

Use the dispatch release digest as RELEASE_SHA. Check startup and predecessor identities before launch. Launch takes a fresh focused quote and locked fit for CPUs 0–5, guard 6, terminal 7 and siblings 64–71. The full candidate charges 209,916,526,592 bytes of hard memory and 423,188,496,384 bytes of storage. A release reserves no resources.

~~~bash
R=/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1
sudo -n /usr/bin/python3 -IB "$R/launch.py" check "$RELEASE_SHA"
sudo -n systemd-run --scope --quiet --unit=foundation229-99001853-retained-disk-startup-v1.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB "$R/launch.py" launch "$RELEASE_SHA"
~~~

After launch use its registration digest and the same operator revision, compiler references, peer choices and release digest. Preparation includes the separate Rust seal. Installation takes a fresh standing fit and attaches the inactive verification handlers to the running watcher. The verifier requires its own post-terminal fit. Keep the source tip unchanged between these two commands.

~~~bash
VERIFY_STAGE=$A/229-99001853-retained-verification-v1
sudo -n /usr/bin/python3 -IB "$D/prepare_verification.py" "${release[@]}" --registration-sha "$REGISTRATION_SHA" --producer-release-sha "$RELEASE_SHA" --stage "$VERIFY_STAGE"
sudo -n /usr/bin/python3 -IB "$D/install_verification.py" "$PREPARED_VERIFY_SHA"
~~~

The full PoH check covers 23,385 positions. After its verified drain, independently admit and collect the 15,636-position strict prefix. The comparison uses CPUs 0–1, 6 GiB without swap, 64 MiB of evidence and a maximum of 1,800 seconds. Require actual PID 1 success and drain before collection. No command here authorizes epoch output publication.

~~~bash
sudo -n /usr/bin/python3 -IB "$D/strict_prefix.py" launch "$RELEASE_SHA"
sudo -n /usr/bin/python3 -IB "$D/strict_prefix.py" collect "$RELEASE_SHA"
~~~
