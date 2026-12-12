# E264 checked ledgers for original shards 0–3

This source adapter prepares a read-only check of the original failed E264
invocation `51bc42829c2a405aaee31939f6417dc9`, target 114149276 from bootstrap
114128536. It checks only the four numeric `accounts-state` directories,
which hold 270,247 leaves and 376,706,600,960 classified allocated bytes. It can write four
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
functions are included. The source slice stops before any disposition function.

**Actual completed E264 dry-proof and build receipts are mandatory preparer
arguments.** Their paths are fixed to `OLD/control/proof/accepted.json` and
`OLD/control/build/accepted.json`, where `OLD` is defined below. Their SHA-256
values must come from completed phases. The v2 build acceptance is pinned to
`959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111`.
The v2 proof digest has no default. The preparer authenticates both operator
arguments before binding their values in the generated authority module,
native checker and sealed manifest. Tests use synthetic proof data in memory.

The preparer validates distinct invocation IDs, both PID1 successes and full
drains, the same boot, manifest, artifact, E212 compiler release and E231
control pair, the proof plan, original admission and result, all nineteen
required E264 dry-review test selectors, all four accepted classifications and the exact 26,961,723,602-byte reproduction
result. It compares every generated donor module to the actual accepted dry
build's source. Later check admission again validates immutable receipts and the
sealed build. The native checker independently authenticates both original
receipts and their successful phase identities. A stale, different or incomplete
receipt fails. A changed dry-review implementation needs review before reuse.

## Qualification commands for the Foundation controller

First integrate this source into `account-updates` and verify containment in a
clean checkout. These commands are for the primary operator after a genuine
v2 dry proof. Supply `DH` from that acceptance. Use the current routine
completion `R` and digest `RH` with the same E231 control pair for each phase.
The v2 source was qualified at `c2b40c0c8b6cc69a09db9f0c390fb4f9e0210aec`.
The v2 manifest binds all 14 original generated files, the E231 activation
and the original compiler. Preparation regenerates and compares every file.

The E231 release requires native acceptance
`f238e976bd4acd9c4334f6317905ef55622ecde8eaeca0f7e2c8b3f7494edc6d`
and fleet acceptance
`7c273964244c3fb610e23b912a0897708972848d245276b52d6991504fafa7e3`.
The admission rechecks 112 native and 49 fleet test results, 73 native registry
selectors, 301 native and 674 fleet source paths, 704 distinct files, current
published Git bytes and the E231 report lineage from v998 onward. The v998
receipt inside the activation records history. Each phase still needs an
unexpired report, independent admission, and current matching owner evidence.

Any new publication changing these compiled inputs blocks this route. In
particular, the proposed E212 production source changes three native and four
fleet paths. Before a new control pair can be used it must have its own
qualified activation with actual matching receipts and report. Active E212
production on CPUs 20–25 also conflicts with this placement. The compiler
turnover receipt alone cannot release those live CPUs.

```sh
Q="$PWD/tools/epoch264-failed-scratch"
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v2
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
P=/home/ubuntu/.jetstreamer-private
N=/var/lib/jetstreamer/horizon231-99950049-controls-strict-v997-dec12-v1-native/native-roster-release.json
NH=b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783
E=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
EH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA"
DH="$ACTUAL_E264_DRY_PROOF_SHA"
DBH=959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111
sudo -n /usr/bin/python3 -IB "$Q/check/prepare.py" \
  --stage "$P/epoch264-original-shard-ledger-stage-dec12-v2" \
  --dry-proof "$OLD/control/proof/accepted.json" "$DH" \
  --dry-build "$OLD/control/build/accepted.json" "$DBH" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
# Run after actual success and full physical drain.
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Both compilation vectors retain every flag, dependency and selector, with
the kit and crate renamed for this check. All nineteen E264 selectors run,
including the three ignored real metadata tests.
Two accepted E230 checker selectors test check-only authority and an actual
metadata-only disposable ext4 Store roundtrip. A third added selector rejects
foreign or incomplete E264 dry-proof and build generations. The new fourth
selector rejects reused invocations and altered compiler evidence.
The manifest contains 23 native tests and 25 commands. The primary operator
must qualify them under a separate admission. The final acceptance checks every exact passing test line and
both compiler dependency/source maps, actual PID1 success and physical drain.

The proposed envelope is CPUs 20–21 with sibling CPUs 84–85 accounted, 2 GiB
hard RAM, zero swap, 512 MiB persistent bytes, and 128 MiB private noswap tmpfs
inside RAM. **Each phase has a 240-second ceiling**, with an additional 90 seconds
required before the reporting deadline. The controlling operator reported a
25-second E230 check. E264 input volume is 1.293 times E230's and its candidate
count is smaller (270,247 versus 423,253). The 240-second bound allows substantial margin
without occupying the reporting window unnecessarily. E264 completion time remains unmeasured. E230's accepted serialized ledgers total
77,933,201 bytes. The new check caps aggregate ledger serialization at 384 MiB
within the 512 MiB persistent budget.

Every phase still obtains a fresh full native roster and locked fit, rechecking
current owners, sibling CPUs, guards, held RAM, current source and routine-report
headroom. The original `2755ff6a` E227 projector must prove the controller
absent and preserve every owner and charge. The `e38a73d5` fitter remains
unchanged. The E212 parent compiler release is checked before the census,
under lock, immediately before starting and at actor entry. This checks the
original 19-test receipt, PID1 event, cgroup and mount drains. Unknown concurrent
workloads must be reconciled first.
Build uses private networking/devices and `CAP_DAC_READ_SEARCH`. Check uses only
that capability plus `CAP_SYS_PTRACE`, host procfs and read-only loop status.
The check retains private networking and read-only system/home. Only its phase output,
private temporary storage and `$OUT` metadata directory are writable. The original
replay tree and all seven retained inputs remain read-only.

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
  at preparation, never the E230 reference receipt.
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
sudo -n /usr/bin/python3 -IB "$K/admit.py" check \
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

## Offline preparation checks

Run these in an isolated checkout with the original accepted metadata available.

```sh
/usr/bin/python3 -IB "$Q/check/test_check.py"
sudo -n /usr/bin/python3 -IB "$Q/check/test_transition.py"
/usr/bin/python3 -IB "$Q/review_placement_v997/test_source.py"
/usr/bin/python3 -IB "$Q/review_placement_v997/test_activation.py"
sudo -n /usr/bin/python3 -IB "$Q/review_placement_v997/test_metadata.py"
```

The seven check tests and seven transition tests cover synthetic proof mutations,
exact original source reconstruction and the accepted E230 metadata checker.
Fifteen inherited tests verify placement, compiler release, E231 controls
and synthetic rejections. These checks read only source and bounded control
metadata. They do not inspect live owners, read the proof or ledgers, execute
the native binary, qualify the build or authorize a check.
