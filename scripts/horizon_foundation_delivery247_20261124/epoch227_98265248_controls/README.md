# Retained E227 through 98265248

This package prepares two consumer builds and the first replay supervisor. The producer replays 47,893 positions from 98217356 through 98265248, with 44,900 blocks and 2,993 skips. The first 40,250 positions must match the preceding closed output at the raw cursors 112109474228 and 112232703399. Its six Bank checkpoints have ten immutable fields each. The new terminal cursor is unknown until replay. Preserve both the original strict timeout and its successful recovery. Nothing here authorizes normalization, joins, publication or a claim of successful replay.

## Source layout

Keep three detached commits in order. The base adds these sources and the new native module. The private commit reconstructs the E229 build, then changes only the native roster, checkpoint route and fleet checkpoint module for E227. The restored commit puts all 16 canonical paths back and adds three exact copies. Retain all 69 earlier paths and the existing E229 collector. Only the restored commit or a descendant with its ancestry and exact bytes may be published. Keep the private checkout clean for compilation. Use the producer checkout that holds this README for the commands below.

Use the full SHA values recorded in the handoff for BASE, PRIVATE, RESTORED and REVIEW. Run the following under the configured repository identity.

```sh
C="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_controls"
python3 -IB "$C/overlay.py" verify --base "$BASE" --revision "$PRIVATE" --restored "$RESTORED" --review-sha "$REVIEW"
sudo -n /usr/bin/python3 -IB "$C/test_launch.py"
```

## Preparation and qualification

The root operator supplies REPORT and REPORT_SHA for a real, immutable accepted completion that binds the E229 native, collector and fleet acceptances plus release e1857897 under after229_dispatches. The restored tip must already be contained in origin/account-updates. The reviewer checks the actual startup receipts, seven retained inputs, both namespace proofs, preserved original root, all prior donor builds and every restored source mapping. It reads the original fixture unit and journal evidence. Any failed check requires diagnosis before staging.

```sh
A=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
K="$A/227-98265248-replay-build-dec13-v1"
args=(--base "$BASE" --revision "$PRIVATE" --restored "$RESTORED"
      --report "$REPORT" "$REPORT_SHA"
      --profile-sha 320e3270a358031c464b9eac2056b7c9cc8cb8a6ab7d948cc30d591bb41d1a24
      --startup-sha 3d3f0696ceb85ce2840cea0dd62b31546c6fc283fda7914555dccce388576e9c
      --accepted-guard bd2f884907332c2c2fe9f09cf059faed60c94c5030d44e0f2873c538e04433ac)
sudo -n /usr/bin/python3 -IB "$C/operators.py" review "${args[@]}"
```

After checking the review output, set AGGREGATE to its aggregate_sha256. Use the same arguments and unchanged published source tip for preparation. Check both driver hashes against the review result before running them.

```sh
sudo -n /usr/bin/python3 -IB "$C/operators.py" prepare "${args[@]}" --aggregate-sha "$AGGREGATE"
sudo -n /usr/bin/python3 -IB "$K/seal-kits.py"
```

The next command starts actual compilers. Coordinate with the root operator. Each role must pass its own fresh native census and locked fit with CPUs 8–11 and sibling exclusions 72–75, 6 GiB RAM, no swap, 128 MiB disk and 1 GiB private tmpfs inside memory. Native allows 180 seconds and fleet 240 seconds. Each requires a further 90 seconds of room before the next observation. The same driver accepts a single role if the two windows must be separate. Fleet needs the actual native success and drain.

```sh
sudo -n /usr/bin/python3 -IB "$K/qualify.py" native fleet
```

Expected exact selector counts are 222 native, 74 fleet and 183 in the registry. This includes six new native selectors, two of which explicitly use the genuine sealed fixtures, and one new fleet selector. Preserve all donor suite results, commands and dependencies. The accepted E229 collector stays at 368 exact selectors with 154 source paths. No collector rebuild is requested by this package.

## First replay

Use the real native release and fleet acceptance SHA values from qualification. STAGE must be a new absolute path outside the checkout with a real parent.

```sh
U=/var/lib/jetstreamer/horizon227-98265248-replay-build-dec13-v1
sudo -n /usr/bin/python3 -IB "$C/prepare_launch.py" "${args[@]}" \
  --native-release "$U-native/native-roster-release.json" "$NATIVE_RELEASE_SHA" \
  --fleet "$U-fleet/accepted-build.json" "$FLEET_SHA" --stage "$STAGE" --seal
```

Use the exact check vector from the emitted prepared.json. The separate admit vector starts the first controller. Before using it, the root operator must confirm compatible peer dispatchers for every future verification census or genuine closure of the affected routes. In particular the old E229 and E231 dispatchers cannot identify the new E227 owner. Coordinate the next reporter and verification scope. This package only qualifies the replay route. Independent full PoH and strict prefix verification still require their own accepted consumer, worker and collector controls.

Admission and the bound controller each request paired active and focused native snapshots. Both require fresh full accounting under the cycle lock, including any held RAM and the single controller allowance. CPUs 38–41 serve the producer, 44 the guard and 45 the controller. Reserve siblings 102–105 and 108–109. The producer allows 208 GiB including the 160 GiB scratch tmpfs, the guard 1 GiB and the controller 512 MiB. All have zero swap. Account for 20 GiB plus 80 MiB inside the replay root, 10 GiB sampling and 128 MiB external evidence. The producer limit is 64,800 seconds. The controller has 600 more seconds for cleanup. A valid fit is required at admission. A profile, successful build or guarded fixture alone carries no resource reservation.

For later fits, use the sealed account_controller.py on the actual census and repeat the identity check after fitting. Its projection exposes the exact supervisor while preserving the native capacity and every incumbent. Use the real launch.json, controller-launch.json and launch plan to bind reporting and subsequent verification. Keep any failed attempt intact.
