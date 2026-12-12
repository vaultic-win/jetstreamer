# E264 numeric-shard proof v7 and checked-ledger v8

This additive operator prepares a fresh proof and metadata-only checked ledgers for the
four original `accounts-state/0` through `accounts-state/3` directories. It preserves
all older packages, receipts, failures, units and runtime data. It has no retirement,
quarantine, replay, publication or R2 operation. Root owns every command below.

The accepted historical classification records 270,247 numeric leaves and
376,706,600,960 allocated bytes. These are prospective candidates, not freed capacity.
The quoted E264 shortage is 82,850,699,415 bytes (530,562,678,784 required minus
447,711,979,369 remaining); root requested a remediation target above 83 GiB.
The four-shard candidate pool exceeds that target. A successful new proof and checked
ledger still grant **zero capacity credit**. A separate reviewed disposition and actual
fresh measurement must establish any reclaimed bytes before E264 replay admission.
Unpacked accounts, inputs, outputs, receipts and all reproduction evidence are excluded.

The donor is the accepted v5 source/build, `d69d726f5e510447aa4977cacbb1bc52f9453c15ff31dc5915e60a0bbe573b8b`.
The unchanged kernel scanner retains all process-command, FD, mount, inode, namespace,
indirect-handle and queue vetoes, including the original `1f0a40f6…` failure. Only its
own new unit literal changes. Never whitelist a coordinator or bypass a veto. Finish
inspection commands before proof admission; an old unit/root in a concurrent shell's
command line can itself be a genuine consumer/reference finding.

The seven V3 control receipts are fixed in `bindings.json` and must also be supplied
explicitly. They bind native 97c6e60b, collector 1bfcf5fd, fleet 6fd64753, release849e62db
and all three actual drains. The copied current helper preserves a186ff44's narrow
absent-E256 evidence fix; its only extra difference is candidate CPU18–19. All9+4 build
histories, 852 unique current compiled paths, retained aliases and77 reader paths remain
mandatory. No overlap is permitted with the unrepresented short new E230 dispatcher.
Root may instead wait for its drain; this package does not silently switch control pairs.

Every admission uses a genuine matching v1014+ routine report and a new full census/fit.
The exact accepted v1014 `bf8aa68f…` may use two explicit immutable supplements: failed
E256 custody `536e9b6e…` and complete E266 verifier drain `040ecd2d…`. This does not modify
its observations. Future reports require `failure256` explicitly when the old uploader
is still failed. E256's prior claim, input/output identities, failed invocation and drain
are checked separately from successful delivery; no completion or ready pair is inferred.
E266 still requires its actual full, strict and drain chain. A changed/restarted uploader
or new owner requires a new qualification, not a fallback to this old claim.

Candidate CPUs18–19 exclude siblings82–83. Each phase has2GiB RAM, zero swap,128MiB
private tmpfs inside RAM and512MiB persistent output. Builds/checks are bounded240s;
proof is bounded780s. Require330s or870s respectively before the report deadline.
These are proposed envelopes, not reservations. V7 has19 native selectors; V8 has24.
Three genuine-evidence selectors remain explicitly ignored and must be run by name.
No compiler or native selector has been run by this source handoff.

## Prepare and qualify the proof

After root has published and verified source containment, use a clean source checkout.
Set `R` and `RH` to the accepted current matching completion. Every command is separate;
there is no waiting shell containing old original replay literals.

```sh
ROOT=/home/ubuntu/.jetstreamer-private/foundation264-capacity-v1014-dec12
P=/home/ubuntu/.jetstreamer-private
A="$P/queue-audit-20261210.vrXfEf6g"
Q="$ROOT/tools/epoch264-failed-scratch"
OP="$Q/activation_joint_v1014"
V=/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3
N="$V-native/native-roster-release.json"
NH=849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387
E=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
EH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
CONTROL_ARGS=(
 --native 97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18
 --collector 1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33
 --fleet 6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee
 --release "$NH"
 --native-drain e4f2a7038040222c93884ad4fdd8974972ffb82e7b0811625675b212dc538458
 --collector-drain d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c
 --fleet-drain 5c4ef3b377de25474888fc91d5b8d0bb8a57d91a3b8cc6c54e053ed6eb2ed67b
)
K=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v7
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/proof.py" \
 --stage "$P/epoch264-original-reference-stage-dec12-v7" "${CONTROL_ARGS[@]}" --completed-report "$R" "$RH" --seal
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" build \
 --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Run `finish.py` only after the exact successful PID1 invocation and physical drain.
Before proof, root must resolve the seven independent owner/activation categories. Set
`ROLE=proof`, `BH` to its actual build digest, and a new `F=original-264-review-staging-v1014-dec12-v7`.
The inspector emits an **incomplete** template. It never authors an approval.

```sh
T="$A/$F"
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role "$ROLE" --build-sha "$BH" --report "$R" "$RH" --folder "$F"
```

Resolve every category under the [original controller checklist](../review_retry_v1001/README.md#primary-controllers-independent-review).
Use the actual native plus auxiliary invocation map and current timers; four immutable
scope authority files are additionally required for the checker. Preserve the unaltered
template digest `TH`, authored independent-staging digest `SH`, and all supporting refs.

```sh
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role "$ROLE" --build-sha "$BH" --validate "$F" "$TH" "$SH"
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1/control
sudo -n /usr/bin/python3 -IB "$Q/review/compose.py" \
 --build "$B/build/accepted.json" c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866 \
 --classification "$B/classify-0/accepted.json" f773140eac7442905de8689380d52916a5d7abbd3c06b171dce882d1647211bd \
 --classification "$B/classify-1/accepted.json" f4b89854f4271ea48e77fb1fa8a53b86e2bc32e926524f72b1f8e406828d6619 \
 --classification "$B/classify-2/accepted.json" 24288b075004e1841b66e2ff7d72f3de5a119bbd766305014d6ebf62acc75b60 \
 --classification "$B/classify-3/accepted.json" b7fa3e302332f326afbc3686294dcc9df6203ad47f7cf035d52922b4d040ef68 \
 --independent-staging "$T/independent-staging.json" "$SH" --output "$T/review-inputs.json"
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" proof \
 --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" --review-inputs "$T/review-inputs.json" "$IH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" proof
```

`IH` is the actual composed review digest. The proof rechecks all four ledgers and hashes
26,961,723,602 retained input bytes exactly once, then rechecks reproduction, live references,
queues and staging under both original locks. Any failed/missing proof blocks the checker.

## Checked-ledger build and authority

Set `DH` and `DBH` to the actual v7 proof and build digests. The generator reconstructs
all25 v7 source/control members and checks both distinct successful invocations.

```sh
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v7
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v8
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/check.py" \
 --stage "$P/epoch264-original-shard-ledger-stage-dec12-v8" \
 --dry-proof "$OLD/control/proof/accepted.json" "$DH" --dry-build "$OLD/control/build/accepted.json" "$DBH" \
 "${CONTROL_ARGS[@]}" --completed-report "$R" "$RH" --seal
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" build \
 --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Repeat the independent review with `ROLE=check`, a new folder and actual checker `BH`.
The current owner category must bind `source_census`, `owner_invocations`, `boot_id`,
`report`, and `native_release`. Root separately establishes the canonical output directory
(device66305, root-owned0700) and supplies four new root-owned0400 single-link reviews.
Only `check_only` is authorized; no retirement fields. Use the exact
[scope fields](../check_retry_v1001/README.md#current-independent-staging-and-per-scope-check-authority).

```sh
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
AUTHORITY_BUNDLE="$T/check-authorities.json"
sudo -n /usr/bin/python3 -IB "$K/authority.py" --review-inputs "$T/review-inputs.json" "$IH" \
 --owner-census "$REVIEWED_CENSUS" "$REVIEWED_CENSUS_SHA" \
 --scope-review "$OUT/review-$S0.json" "$S0" --scope-review "$OUT/review-$S1.json" "$S1" \
 --scope-review "$OUT/review-$S2.json" "$S2" --scope-review "$OUT/review-$S3.json" "$S3" --output "$AUTHORITY_BUNDLE"
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" check \
 --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" \
 --review-inputs "$T/review-inputs.json" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" check
```

All four checked ledgers and their immutable receipts must be present. This is the end
of this package's authority. It does not dispose of numeric shards or credit space.

Offline checks, which do not compile or execute native code:

```sh
sudo -n /usr/bin/python3 -IB "$OP/test_source.py"
sudo -n /usr/bin/python3 -IB "$OP/test_controls.py"
sudo -n /usr/bin/python3 -IB "$OP/test_check.py"
```
