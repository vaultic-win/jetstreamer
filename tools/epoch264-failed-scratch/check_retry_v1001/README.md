# E264 v4 checked ledgers after the successful v3 dry proof

The earlier proof stopped safely on a coordinator command reference. This
source keeps its exact failure and E229 release evidence, and explicitly
refuses the stopped proof, its builder, any other generation, incomplete
drains and stale reports. The only inputs for new pins are a genuine v3
proof acceptance and the matching v3 build acceptance. Preparation verifies
all 15 generated dry members, actor and launch identities, the matching
E212 control pair, four classifications and original independent staging.
All four shards must be rechecked. Fresh operator decisions and both lifecycle
locks are mandatory. No unpacked accounts are selected.

The E212 pair requires exactly the source maps, test union, native registry
and actual acceptance chain described by the [v3 proof](../review_retry_v1001/README.md).
Use its clean merged checkout published together with this additional source,
including the actual v3 build revision. A new completed v1001 or later report
may cover the same pair. Each phase takes its own full fresh fit on CPUs 0–1,
accounting for siblings 64–65, all current and held resources, zero swap,
2 GiB RAM including 128 MiB private tmpfs and 512 MiB persistent space. The
E227 absence-safe projection remains required. Both phases have a 240-second
limit and require over 330 seconds to the next report. Keep earlier failure
records and units intact. The proof and checker require different packages,
admissions and successful drains.

## Actual root preparation and build

Provide DH and DBH from the genuine completed v3 proof and build. Use PKH,
NH, GH, R and RH from the current sealed E212 packet, native release, fleet
acceptance, completed report path and digest. Use the actual sealed compiler
packet under the private audit directory if its location changed.

```sh
P=/home/ubuntu/.jetstreamer-private
A="$P/queue-audit-20261210.vrXfEf6g"
Q="$PWD/tools/epoch264-failed-scratch"
OP="$Q/review_retry_v1001"
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v4
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
V=/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1
N="$V-native/native-roster-release.json"
G="$V-fleet/accepted-build.json"
PK="$A/controls-retained-v998-dec12-v1/sealed-kits.json"
E=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
EH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$Q/check_retry_v1001/prepare.py" \
  --stage "$P/epoch264-original-shard-ledger-stage-dec12-v4" \
  --dry-proof "$OLD/control/proof/accepted.json" "$DH" --dry-build "$OLD/control/build/accepted.json" "$DBH" \
  --compiler-packet "$PK" "$PKH" --native-release "$N" "$NH" \
  --fleet-acceptance "$G" "$GH" --completed-report "$R" "$RH" --seal
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" build \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
# After actual successful physical drain
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

The compiler uses the same digest-bound compiler, six dependencies and two
offline rustc vectors with only the checker crate, output and kit substitutions.
It runs all 19 proof selectors and all four existing checker selectors with
the same ignored flags, plus the new v3 binding rejection test. All 24 tests
and both link actions must succeed. No qualification has been run by this source
task. The earlier E230 check is only the metadata store and authority donor.

## Collect fresh independent staging

Set BH to the new accepted checker build digest. Pick a fresh staging suffix.
The inspector requires the current report and those exact controls, emits
an incomplete template and grants no authority. The original v3 staging
reference cannot be reused. Finish all inspection commands before admission.
Run the check and later finish as separate commands with no original unit
names or replay paths embedded in any coordinator or waiter command line.

```sh
F=original-264-review-staging-v1001-dec12-v2
T="$A/$F"
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role check --build-sha "$BH" --report "$R" "$RH" --folder "$F"
```

Follow all seven independent checks from the v3 proof README. Supply an
additional root-owned immutable source in the owner category binding the
reviewed source census, identities, boot, report and native release. If the
owner set or report changes, review again. Use the new template and actual
staging digests TH and STAGING_SHA, respectively.

```sh
STAGING="$T/independent-staging.json"
INPUTS="$T/review-inputs.json"
AUTHORITY_BUNDLE="$T/check-authorities.json"
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role check --build-sha "$BH" --validate "$F" "$TH" "$STAGING_SHA"
```

## Current independent staging and per-scope check authority

Use the current independent staging format from `../review/README.md`. Its seven
authority categories, actual owner IIDs, selected scopes, boot, native release
and routine report must be reviewed anew as needed and still agree with the fresh
check admission. A past successful dry proof does not establish current absence
of consumers. Its owner-inventory source must bind `source_census`,
`owner_invocations`, `boot_id`, `report` and `native_release`. The reviewed census
may precede this check. The current native fit and scanner revalidate actual
owners and projected controllers. Do not invent a future census or invocation.

Compose the review inputs with the four original classifier receipts below.

```sh
sudo -n /usr/bin/python3 -IB "$Q/review/compose.py" \
  --build "$B/control/build/accepted.json" c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866 \
  --classification "$B/control/classify-0/accepted.json" f773140eac7442905de8689380d52916a5d7abbd3c06b171dce882d1647211bd \
  --classification "$B/control/classify-1/accepted.json" f4b89854f4271ea48e77fb1fa8a53b86e2bc32e926524f72b1f8e406828d6619 \
  --classification "$B/control/classify-2/accepted.json" 24288b075004e1841b66e2ff7d72f3de5a119bbd766305014d6ebf62acc75b60 \
  --classification "$B/control/classify-3/accepted.json" b7fa3e302332f326afbc3686294dcc9df6203ad47f7cf035d52922b4d040ef68 \
  --independent-staging "$STAGING" "$STAGING_SHA" --output "$INPUTS"
```

The operator establishes `$OUT` as a canonical root:root 0700 directory on device
66305 when absent, preserving conflicting evidence. Four independently authored
check declarations are installed as immutable, root-owned, single-link
`$OUT/review-<SHA256>.json` files. Include all of the following fields.

* Schema `foundation-264-original-failed-scratch-review-v1`, original IID above,
  actual boot, original run root, run inode 64236678, worker inode 64237245,
  `scope=accounts-state/i`, target inode 65244295, 65244296, 65244297 or 65244298,
  and `scope_ledger_sha256` from that actual classifier result.
* `recorded_unix_seconds` within 1,800 seconds, and
  `qualified_binary_sha256` from this actual accepted checker build.
* True independently reviewed assertions `no_staged_or_indirect_reader`,
  `private_failed_generation_obsolete`, `retained_inputs_sufficient_for_reproduction`,
  `replay_owner_will_not_resume_failed_generation` and `all_activation_sources_reviewed`.
* For the path and SHA pairs, `accepted_owner_roster` names the independently
  reviewed owner source census, `staged_launch_review` names the current staging
  document and `reproduction_review` names the actual E264 dry acceptance supplied
  at preparation.
* `check_only=true`, `disposition_authorized=false`, `publication_authorized=false`.
  Omit `checked_review_sha256` and `retirement_authorized_ledger_sha256`.

Neither helper authors those assertions. It only validates and bundles them.
`IH` is the digest from the review composer, `S0`–`S3` are the existing individual
review hashes, and `AH` is returned by the authority composer.

```sh
sudo -n /usr/bin/python3 -IB "$K/authority.py" \
  --review-inputs "$INPUTS" "$IH" --owner-census "$REVIEWED_CENSUS" "$REVIEWED_CENSUS_SHA" \
  --scope-review "$OUT/review-$S0.json" "$S0" --scope-review "$OUT/review-$S1.json" "$S1" \
  --scope-review "$OUT/review-$S2.json" "$S2" --scope-review "$OUT/review-$S3.json" "$S3" \
  --output "$AUTHORITY_BUNDLE"
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" check \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" \
  --review-inputs "$INPUTS" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
# Run after actual success and full physical drain.
sudo -n /usr/bin/python3 -IB "$K/finish.py" check
```

## Check and receipt scope

The native checker holds both lifecycle locks. It checks actual accepted dry/build
receipts and per-scope authority, recomputes the four exact classified ledgers,
performs one shared 26,961,723,602-byte hash pass over all seven original external
inputs plus supplemental control/source/node/worker/guard/bound-worker evidence,
and runs the inherited current owner/FD/map/mount/kernel/queue authority checks.
The original E264 descriptor functions, reproduction module and failure reader
are unchanged. The corrected devtmpfs kernel module is unchanged. All seven exact
original units and five authenticated historical metadata exceptions are retained.

It then recomputes the ledgers, rechecks retained identities and current staging,
and validates all four authorities again before persisting metadata. Original
candidate files are read only through descriptor metadata. Their payloads are
never opened. Ledger bytes are serialized into anonymous same-directory files,
fsynced and published with atomic no-clobber links, followed by directory fsync
and exact readback. A conflicting file fails. Partial metadata remains retained.
A later attempt needs qualification and must match every existing byte. No partial
phase is accepted as the complete four-shard result.

Only the final same-invocation PID1 success, physical drain and all-four readback
acceptance establish completion. Each ledger receipt includes file SHA, device,
inode, size, mtime/ctime, matching classifier digest and original scope review.
The check grants no later disposition authority. No capacity may be credited from
its result. Any later retirement needs a separate reviewed implementation and
fresh identity and no-consumer gates.
