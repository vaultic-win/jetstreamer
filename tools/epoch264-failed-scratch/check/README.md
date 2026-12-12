# E264 checked ledgers for original shards 0–3

This source adapter prepares a read-only check of the original failed E264
invocation `51bc42829c2a405aaee31939f6417dc9`, target 114149276 from bootstrap
114128536. It checks only the four numeric `accounts-state` directories:
270,247 leaves and 376,706,600,960 classified allocated bytes. It can write four
immutable ledger JSONs and four matching check receipts into a separate,
root-controlled metadata directory. It contains no replay-tree mutation,
retirement, move, quarantine or publication operation. `unpacked/accounts` is
excluded. Zero retired bytes remain zero reclaimed capacity.

## Required evidence and reference implementation

The source comes from the E264 dry-review generation and the accepted E230
metadata checker at `aeca6f4de6e600052054c5dc3cf4e343f6a7695f`. The E230 accepted
check receipt is
`f8ef17efd043220c18ac29314dd359744e3e9bcef71b70aef00a4ef1f620f43a` at
`/var/lib/jetstreamer/horizon230-99689371-original-shard-ledger-dec12-v1/control/check/accepted.json`.
It is source and timing provenance only. It cannot satisfy any E264 proof gate.
Only the donor's metadata Store, bounded readers and numeric-scope owner-review
functions are included; the source slice stops before its disposition functions.

**Actual completed E264 dry-proof and build receipts are mandatory preparer
arguments.** Their paths are fixed to `OLD/control/proof/accepted.json` and
`OLD/control/build/accepted.json`, where `OLD` is defined below. Their SHA-256
values are supplied after real acceptance. There is no default, placeholder
acceptance, guessed digest or future success claim. `authority.py` leaves both
source bindings unset; the preparer authenticates the operator's actual receipts,
then pins those values into the generated authority module, native checker and
sealed manifest. Synthetic tests use clearly synthetic receipts only in memory.

The preparer validates both exact PID1 events and complete drains, equal boot,
manifest and artifact, all nineteen required E264 dry-review test selectors, all
four accepted classifications and the exact 26,961,723,602-byte reproduction
result. It compares every generated donor module to the actual accepted dry
build's source. Later check admission again validates immutable receipts and the
sealed build. The native checker independently authenticates both original
receipts and their successful phase identities. A stale, different or incomplete
receipt fails; a changed dry-review implementation needs review before reuse.

## Qualification commands for the Foundation controller

First integrate this source into `account-updates` and verify containment in a
clean checkout. The commands below are operator instructions, not actions taken
by source preparation. `DH` and `DBH` must come from actual completed E264 dry
proof/build receipts. `R`/`RH` must be the accepted current routine report at
v992 or later. Select the current compatible native release for each admission;
the `N`/`NH` shown identify the qualified baseline, not a reservation.

```sh
Q="$PWD/tools/epoch264-failed-scratch"
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v1
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v1
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
P=/home/ubuntu/.jetstreamer-private
N=/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json
NH=3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA"
DH="$ACTUAL_E264_DRY_PROOF_SHA"
DBH="$ACTUAL_E264_DRY_BUILD_SHA"
sudo -n /usr/bin/python3 -IB "$Q/check/prepare.py" \
  --stage "$P/epoch264-original-shard-ledger-stage-dec12-v1" \
  --dry-proof "$OLD/control/proof/accepted.json" "$DH" \
  --dry-build "$OLD/control/build/accepted.json" "$DBH" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build \
  --release "$N" "$NH" --report "$R" "$RH"
# Only after the actual unit exits and drains:
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Both compilation vectors and all nineteen E264 selectors are retained unchanged.
Two accepted E230 checker selectors test check-only authority and an actual
metadata-only disposable ext4 Store roundtrip. A third added selector rejects
foreign/incomplete E264 dry-proof and build generations. The manifest contains
22 native tests and 24 commands. They are unrun until this separate admitted
build completes. The final acceptance checks every exact passing test line and
both compiler dependency/source maps, actual PID1 success and physical drain.

The proposed envelope is CPUs 32–33 with sibling CPUs 96–97 accounted, 2 GiB
hard RAM, zero swap, 512 MiB persistent bytes, and 128 MiB private noswap tmpfs
inside RAM. **Each phase has a 240-second ceiling**, with an additional 90 seconds
required before the reporting deadline. The controlling operator reported a
25-second E230 check. E264 input volume is 1.293 times E230's and its candidate
count is smaller (270,247 versus 423,253); 240 seconds allows substantial margin
without occupying the reporting window unnecessarily. This is a proposed ceiling,
not measured E264 completion time. E230's accepted serialized ledgers total
77,933,201 bytes. The new check caps aggregate ledger serialization at 384 MiB
within the 512 MiB persistent budget.

Every phase still obtains a fresh full native roster and locked fit, rechecking
current owners, sibling CPUs, guards, held RAM, current source and routine-report
headroom. The unchanged `8a3e00b4` E227 projector handles the registered controller
or its proved absence. Unknown concurrent workloads must be reconciled first.
Build uses private networking/devices and `CAP_DAC_READ_SEARCH`. Check uses only
that capability plus `CAP_SYS_PTRACE`, host procfs and read-only loop status;
it retains private networking and read-only system/home. Only its phase output,
private temporary storage and `$OUT` metadata directory are writable. The original
replay tree and all seven retained inputs remain read-only.

## Current independent staging and per-scope check authority

Use the current independent staging format from `../review/README.md`. Its seven
authority categories, actual owner IIDs, selected scopes, boot, native release
and routine report must be reviewed anew as needed and still agree with the fresh
check admission. A past successful dry proof does not establish current absence
of consumers. Its owner-inventory source must bind `source_census`,
`owner_invocations`, `boot_id`, `report` and `native_release`. The reviewed census
may precede this check; the current native fit and scanner revalidate actual
owners and projected controllers. Do not invent a future census or invocation.

Compose actual current review inputs using these original classifier receipts:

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
`$OUT/review-<SHA256>.json` files. Each has:

* Schema `foundation-264-original-failed-scratch-review-v1`, original IID above,
  actual boot, original run root, run inode 64236678, worker inode 64237245,
  `scope=accounts-state/i`, target inode 65244295, 65244296, 65244297 or 65244298,
  and `scope_ledger_sha256` from that actual classifier result.
* `recorded_unix_seconds` within 1,800 seconds, and
  `qualified_binary_sha256` from this actual accepted checker build.
* True independently reviewed assertions `no_staged_or_indirect_reader`,
  `private_failed_generation_obsolete`, `retained_inputs_sufficient_for_reproduction`,
  `replay_owner_will_not_resume_failed_generation` and `all_activation_sources_reviewed`.
* Exact path/SHA references: `accepted_owner_roster` names the independently
  reviewed owner source census; `staged_launch_review` names the current staging
  document; `reproduction_review` names the actual E264 dry acceptance supplied
  at preparation, never the E230 reference receipt.
* `check_only=true`, `disposition_authorized=false`, `publication_authorized=false`.
  Omit `checked_review_sha256` and `retirement_authorized_ledger_sha256`.

Neither helper authors those assertions. It only validates and bundles them.
`IH` is the digest from the review composer, `S0`–`S3` are the existing individual
review hashes, and `AH` is returned by the authority composer:

```sh
sudo -n /usr/bin/python3 -IB "$K/authority.py" \
  --review-inputs "$INPUTS" "$IH" --owner-census "$REVIEWED_CENSUS" "$REVIEWED_CENSUS_SHA" \
  --scope-review "$OUT/review-$S0.json" "$S0" --scope-review "$OUT/review-$S1.json" "$S1" \
  --scope-review "$OUT/review-$S2.json" "$S2" --scope-review "$OUT/review-$S3.json" "$S3" \
  --output "$AUTHORITY_BUNDLE"
sudo -n /usr/bin/python3 -IB "$K/admit.py" check \
  --release "$N" "$NH" --report "$R" "$RH" \
  --review-inputs "$INPUTS" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
# Only after the actual unit exits and drains:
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
candidate files are read only through descriptor metadata; their payloads are
never opened. Ledger bytes are serialized into anonymous same-directory files,
fsynced and published with atomic no-clobber links, followed by directory fsync
and exact readback. A conflicting file fails. Partial metadata remains retained;
a later attempt needs qualification and must match every existing byte. No partial
phase is accepted as the complete four-shard result.

Only the final same-invocation PID1 success, physical drain and all-four readback
acceptance establish completion. Each ledger receipt includes file SHA, device,
inode, size, mtime/ctime, matching classifier digest and original scope review.
The check grants no later disposition authority. No capacity may be credited from
its result. Any later retirement needs a separate reviewed implementation and
fresh identity/no-consumer gates; none is implemented here.

## Offline preparation checks

`python3 -IB "$Q/check/test_check.py"` runs seven synthetic/source tests, including
Python AST and Rust parsing. It reads no actual future E264 acceptance, payload,
candidate directory or live state. The immutable E230 `f8ef17ef` receipt and its
source manifest can separately authenticate provenance through
`prepare.py:reference_checker()`. All 22 native tests and both real phases remain
pending until separately admitted by the controlling operator.
