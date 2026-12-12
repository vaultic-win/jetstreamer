# Optional E264 checker for the E212 control pair

Use this separate generation only if the published E212 control change precedes
the E264 checked-ledger phase. Keep any prior v2 checker and its evidence intact.
A completed v2 check already covers all four numeric shards. This adapter neither
resumes nor replaces a partial check and issues no disposition authority.

The original dry proof must still be the completed E231-bound v2 proof from
`horizon264-114149276-original-reference-review-dec12-v2`, with build acceptance
`959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111`. Supply
the genuine proof digest. Both original receipts and their actual compiler,
unit, invocation, staging, placement and classification evidence remain required.
A new dry-proof generation would require its own review.

## Scope of the new control pair

The only supported E212 source lineage starts at
`34e5dca041e304b1cd86156b13f59461df7dcf13`. The commissioning checkout must
contain that build and this adapter together, be clean and be published. The
control source maps must equal the reviewed projection exactly, even on a later
descendant. The native and fleet acceptance files must come from the same
revision and the same sealed E212 production compiler packet. The authenticated
packet covers three compiler kits. This checker consumes the native and fleet
receipts. It grants no E212 replay or collector authorization.

* Native must retain all 112 previous exact tests and pass the 5 new tests.
  Its 306 compiled source paths include the new six-checkpoint verifier route.
* Fleet must retain all 49 previous exact tests and pass the 2 new tests.
  Its 679 compiled source paths include the E212 route. The registry requires
  78 exact native prerequisite results. It claims no separate fleet execution.
* Together the builds cover 709 distinct files. The E231 control validator
  rechecks seals, real PID1 success, physical drains, every source, artifacts,
  launch/admission links and registry bindings. This adapter also checks the
  immutable source-map digests, test sets, projected registry and exact Git
  bytes at the build revision and published tip. A completed routine observation
  from v1000 onward must bind that same pair. No future acceptance hash has
  been supplied in the implementation.

The CPU group remains 20–21 with siblings 84–85. **An E212 compiler, running
replay or private verifier on those CPUs prevents this placement.** Preserve
the existing operators. The original E212 parent release `fd8e0806` is required
in addition to a fresh fit, both at admission and in the worker. The fit uses
the original E227 absence projector `2755ff6a` and fitter `e38a73d5`, every
current owner and guard, auxiliary and held RAM. Each phase needs 2 GiB
nonswappable memory including 128 MiB private tmpfs, 512 MiB persistent headroom
and more than 330 seconds to the next observation. Runtime is capped at 240
seconds and report headroom is 90 seconds.

## Primary operator sequence

Use the clean merged checkout and actual authenticated packet, release, fleet
and report digests. The default packet path below corresponds to the original
E212 production plan. If that path differs, use the actual sealed packet under
the private audit directory. Preparation reuses the reviewed original source
for all seven Rust modules, changing only the v3 checker kit and unit strings.
The two compiler vectors, 23 tests, three ignored selectors, dependency hashes,
authority checks and same-device metadata store are preserved. A fresh v3
qualification is required.

```sh
Q="$PWD/tools/epoch264-failed-scratch"
P=/home/ubuntu/.jetstreamer-private
F="$P/queue-audit-20261210.vrXfEf6g/controls-retained-v998-dec12-v1/sealed-kits.json"
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v3
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
V=/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1
N="$V-native/native-roster-release.json"
G="$V-fleet/accepted-build.json"
E=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
EH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
DBH=959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111
DH="$ACTUAL_E264_DRY_PROOF_SHA"
FH="$ACTUAL_E212_SEALED_COMPILER_PACKET_SHA"
NH="$ACTUAL_E212_NATIVE_RELEASE_SHA"
GH="$ACTUAL_E212_FLEET_ACCEPTANCE_SHA"
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA"
sudo -n /usr/bin/python3 -IB "$Q/check_placement_212/prepare.py" \
  --stage "$P/epoch264-original-shard-ledger-stage-dec12-v3" \
  --dry-proof "$OLD/control/proof/accepted.json" "$DH" \
  --dry-build "$OLD/control/build/accepted.json" "$DBH" \
  --compiler-packet "$F" "$FH" --native-release "$N" "$NH" \
  --fleet-acceptance "$G" "$GH" --completed-report "$R" "$RH" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
# Wait for genuine success and full drain.
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Collect a new current seven-category review bound to the actual E212 pair.
Reconcile current admissions and owners. Follow the
[original authority instructions](../check/README.md#current-independent-staging-and-per-scope-check-authority)
through the authority composer only, using the variables above. Each check declaration must bind the **new** checker
artifact and current E212 evidence. Preserve the original E264 four classifier
acceptances, original E231 v2 reproduction receipt and seven input identities.
Use freshly reviewed owner and staging evidence if time or placement changes.
Only the primary may assert that there are no pending consumers. Once the
evidence and check authorities have been composed and validated, run the
check once with the v3 kit and matching report.

```sh
sudo -n /usr/bin/python3 -IB "$K/admit.py" check \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" \
  --review-inputs "$INPUTS" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
# Wait for genuine success and full drain.
sudo -n /usr/bin/python3 -IB "$K/finish.py" check
```

The output remains limited to four ledger files and four check receipts under
the separate metadata directory. No capacity is reclaimed or credited.

## Offline source review

Run `sudo -n /usr/bin/python3 -IB "$Q/check_placement_212/test_source.py"` in
the source checkout with the reviewed Git revision available. Nine tests derive
the projected maps from historical source and the E212 Git objects. All new
receipts in these tests are synthetic and stay in memory. The tests parse the
generated Python and Rust, reject changed sources, units and evidence, and
exercise no service, resource query, actual ledger or compilation.
