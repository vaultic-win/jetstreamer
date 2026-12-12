# E230 checked ledgers for original shards 0–3

The original producer invocation was `1d77cf51874f4131bfee8d78491abc84`. Its four numeric accounts-state directories contain 423,253 leaves and 198,044,381,184 allocated leaf bytes. The accepted v3 dry review `9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761` bound all four classifier ledgers, checked live/indirect consumers and verified 20,859,659,246 bytes of retained reproduction inputs. Its result records zero bytes retired. This generation produces the four durable, v2-compatible checked ledgers and four matching check receipts. It excludes the unpacked directory.

The v2 qualification admits build and classification. Its original check routine has neither an admitted writer role nor the newer owner/FD/kernel/namespace coverage. The earlier kernel-only mount rejection occurred in a different reviewer. The older check has no equivalent aggregate predicate. The new executable reuses the v3 proof and scanner, the v2 metadata Store and the v2 per-scope owner-review implementation. Its sole CLI is `check PLAN SHA`. The systemd sandbox grants write access to its phase output and the original checked-metadata directory. The replay generation and its retained dependencies remain read-only.

## Qualification

In a clean published checkout, the Foundation operator may prepare and admit the following two phases. Each admission takes a fresh full fit including the registered E227 controller, guards, sibling CPUs and held RAM. CPU 32/33 plus reserved siblings 96/97, 2 GiB no-swap RAM, 512 MiB persistent ext4. Build has a 240-second bound and check has a 780-second bound. The donor keeps a 90-second reserve before the next reporting cut. Use the currently accepted report for each admission. The native release shown is the qualified baseline. An updated release must satisfy the same source/test/owner checks. Run each finish command after the actual unit exits. The static source review exercises no actual phase.

```sh
Q="$PWD/tools/epoch230-failed-scratch"
K=/var/lib/jetstreamer/horizon230-99689371-original-shard-ledger-dec12-v1
OUT=/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-dec12-v1
B=/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v2
P=/home/ubuntu/.jetstreamer-private
N=/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json
NH=3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA"
sudo -n /usr/bin/python3 -IB "$Q/check/prepare.py" --stage "$P/epoch230-original-shard-ledger-stage-dec12-v1" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

The manifest binds the v3 dry and build receipts and the actual v2 sources. Both rustc command vectors, dependency identities, and all 17 previous selectors are retained. Two additional native tests cover check-only authorization and an actual disposable ext4 metadata write/readback. The production authority will bind the SHA of the resulting accepted checker executable.

## Four existing classifications and independent review

Use current independent staging in the format of `../review/README.md`, including the seven authority categories, current accepted report/native release, active owners, effective validity interval and the four actual classification acceptances. The previous dry review is immutable reproduction evidence. Staging for this check must remain valid and agree with its fresh admission. For its native owner inventory, supply the retained owner evidence document binding `source_census`, `owner_invocations`, `boot_id`, `report` and `native_release`. The compatible v3 owner document for the actual dry run demonstrates this structure. The independently reviewed census predates this check. At check time the v3 scanner compares the independently reviewed owner set and actual live identities against the new fit.

```sh
sudo -n /usr/bin/python3 -IB "$Q/review/compose.py" \
  --build "$B/control/build/accepted.json" 40f278d4e6cc7875e25a59738243d42843895fed317dc746d2d8075cbb1d189a \
  --classification "$B/control/classify-0/accepted.json" 2eecb40a5f6264fee5b132e0ccef58b91db866efd382d1b72bfed60b60ce1383 \
  --classification "$B/control/classify-1/accepted.json" ea992b1db14537c814894f27fc41485bb207fe586de74633898f078f141b35b2 \
  --classification "$B/control/classify-2/accepted.json" 6f9887fa41871a115b0c8aa38d2346ee8de5cc9c44c867c319c6e644f5e7a527 \
  --classification "$B/control/classify-3/accepted.json" e030c0f950523aba1904aad4d20167385f2ec484cb36945e43c9998532b88140 \
  --independent-staging "$STAGING" "$STAGING_SHA" --output "$INPUTS"
```

The operator reviews each declaration and installs its immutable bytes at `$OUT/review-<SHA256>.json`, root-owned, single-link and nonwritable, under root:root 0700 ext4 directory device 66305. Use the existing canonical directory, or have the operator establish it with that ownership when absent. Preserve conflicting evidence. Each declaration uses the following actual fields.

* `schema=foundation-230-original-failed-scratch-review-v1`, actual original `boot_id`, `original_iid`, original `run_root`, `run_inode=57709206`, `work_inode=57709242`, exact `scope=accounts-state/i`, corresponding `target_inode` (58204261, 58204264, 58204265 or 58204267), and `scope_ledger_sha256` from the matching classifier.
* `recorded_unix_seconds` within the last 1,800 seconds and `qualified_binary_sha256` from this accepted build. The original owner assertions are `no_staged_or_indirect_reader`, `private_failed_generation_obsolete`, `retained_inputs_sufficient_for_reproduction`, `replay_owner_will_not_resume_failed_generation` and `all_activation_sources_reviewed`. Only the independent owner supplies these facts.
* Three exact path/digest objects: `accepted_owner_roster` is the staged owner document's actual `source_census`, `staged_launch_review` is the current independently reviewed staging document, and `reproduction_review` is the v3 dry acceptance at `/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v3/control/proof/accepted.json` with the digest above.
* `check_only=true`, `disposition_authorized=false`, `publication_authorized=false`. Omit disposition decision fields.

Bind those four existing owner-authored receipts into the one check request below. `IH` is the digest returned by `compose.py`; `AH` is the digest returned by `authority.py`. `S0` through `S3` denote the four already-installed review digests. The helper validates their contents before writing the bundle.

```sh
sudo -n /usr/bin/python3 -IB "$K/authority.py" --review-inputs "$INPUTS" "$IH" \
  --owner-census "$REVIEWED_CENSUS" "$REVIEWED_CENSUS_SHA" \
  --scope-review "$OUT/review-$S0.json" "$S0" --scope-review "$OUT/review-$S1.json" "$S1" \
  --scope-review "$OUT/review-$S2.json" "$S2" --scope-review "$OUT/review-$S3.json" "$S3" \
  --output "$AUTHORITY_BUNDLE"
sudo -n /usr/bin/python3 -IB "$K/admit.py" check --release "$N" "$NH" --report "$R" "$RH" \
  --review-inputs "$INPUTS" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" check
```

While holding both lifecycle locks the checker validates the accepted dry proof, current authority and initial per-shard ledgers, performs one retained-input hash pass and the fresh live checks, then recomputes all four ledgers. It persists up to 384 MiB of aggregate ledger data after rechecking staging, retained identities and authority. Each file is fsynced before atomic no-clobber publication, followed by directory fsync and exact readback. Conflicting bytes stop the phase. Partial metadata from an interrupted phase is retained; a new qualified attempt must validate every file. Only the final same-IID PID 1 success, physical drain and all-four readback receipt constitute acceptance.

## Later disposition dependency

Each shard needs its own current disposition review binding the original failed IID, exact qualified disposition executable, the checked ledger digest in `retirement_authorized_ledger_sha256` and the original **check review** digest in `checked_review_sha256`. The authentic on-disk check must independently match the IID, scope and digest. That later qualification must retain the original reclassification, verified retained reproduction, full current indirect/live ownership, locking, durable progress and post-parking rechecks. The check result alone confers no disposition authority. No bytes are reclaimed by this program.
