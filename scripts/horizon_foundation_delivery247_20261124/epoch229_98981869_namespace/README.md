# Epoch 229 post-parent namespace and replay preparation

This new source generation preserves the accepted 98979572 Rust namespace lifecycle and changes only its private ROOT, kit, receipt/image/mount paths and unit identities. It never reuses or retires the failed 98979572 replay state. Metadata preparation and receipt validation live in Rust.

The actual candidate worker is `f4821419a32f2e07d2a615e4e485d1a9922b72de9f1622da82699c4673a9203e`, qualified by worker-drain `8cacf51dcea55642a37fbf3ecb0c4fd7b21a614bfd4b6af21a35bd8ffea74995`. Parent `378fbf181c64a5336ce015fb77c78d678581d3adebb0b4bdf3ffffb7e440b2e5` is now qualified by actual verified drain `e68dd8725f0ca4c886a169e07b247aef84c51607490017c8ddbef6bb474be49c`, invocation `b633715f0a8849bf92fb172cdae1298a`. The helper's v3 build passed all nine tests; the real fixture subsequently passed and physically drained (`7ca6c565c32a192e53640aa980aa002965ee5e02b003b006d5b97e11619f47f7`), and Rust finalization produced candidate `020371d4147875e9918c0ed6902f5e82c34d8d22064b282a28f114f623056a1b`. Those completed actions must not be repeated. The commands below document the retained qualification sequence. Separate downstream source is in `../epoch229_98986209_bank98981869/`.

After root completes the parent and independent image verifier, qualify this small helper using the attached inherited compiler recipe. No Cargo build or parent-image access is needed for that helper. Preserve the four exact pinned Rust rlibs, compiler flags, original three pure tests, and all three real network-namespace tests. Three new pure tests validate the new parent receipt, exact path substitution and actual namespace drain requirements. All nine tests passed in the actual v3 helper build; this paragraph describes the retained recipe.

The exact inherited compiler payload (root must admit it first) is:

```
/usr/bin/python3 -IB /home/ubuntu/.jetstreamer-private/foundation229-post-parent-98981869-dec10/scripts/horizon_foundation_delivery247_20261124/epoch229_98981869_namespace/compile.py
```

Its proposed envelope is CPU30–31/exclude94–95,1 GiB no swap,128 MiB output,120 seconds. The service must preserve the original private-network and namespace-test capabilities; the recipe contains explicit host-network rejection and isolated dummy-interface rejection. No resource reservation is made by this file.

After the helper is actually qualified, this metadata-only command consumes the real parent receipt and emits a new no-clobber staging directory:

```
sudo -n ACTUAL_QUALIFIED_HELPER prepare ACTUAL_HELPER_SHA ACTUAL_PARENT_VERIFIED_DRAIN_SHA /var/lib/jetstreamer/horizon264-114135306-consumer-native-build-dec10-v1/native-roster-release.json 8600aa974f4ec14a9502ad34797a95ca89e6b2d7bf8e72ef551d83943d6e9eed NEW_PRIVATE_STAGE
```

If the current qualified native changes before execution, pass its actual release path and digest instead. The preparer reads the release's exact `build` and `roster` fields and binds the accepted artifact; no native census occurs in this command. The fixture's inherited `price-aux.full()` still rejects live frozen-Bank floors; root must use a serial no-live-Bank window or separately qualify a fitter transition. No capacity gate is weakened here.

The new capability intentionally retains `bank_hash_slot=98979572` (the first repaired checkpoint); the changed schema `foundation-epoch229-cold-98981869-parent-capability-v1`, exact new ROOT, feature union and worker digest distinguish the candidate. The independent parent verifier remains mandatory and all three original parent tests are required.

The metadata output includes `fixture-plan.json`, `candidate-systemd-command.json`, an inert `candidate-profile.json`, and `deployment-plan.json`. Root must use the qualified Rust deployment sealer with the actual plan digest to publish `/var/lib/jetstreamer/horizon229-98981869-causal-namespace-dec10-v1`. Nothing in preparation seals or starts the runtime itself. Validate the generated scope and final UID1000 read paths before admission. The actual fixture command emitted in `prepared.json` is:

```
sudo -n /var/lib/jetstreamer/horizon229-98981869-causal-namespace-dec10-v1/epoch229-namespace qualify ACTUAL_FIXTURE_PLAN_SHA
```

This command has its own fresh native full fit and shared lock, using the retained 4 GiB fixture + 1 GiB guard, CPUs22/24 (exclude86/88), 12 GiB private noexec ext4 image +64 MiB evidence +node copy, 600-second observation timeout (720-second systemd hard ceiling). It does not authorize a worker to execute. It proves the exact new parent reached the copied bound worker and the kernel denied that exec with EACCES, then physically drains the fixture, guard, namespace and image. Root must schedule this exclusive fixture after all compiler/image verification drains; its transient service is not native-enrolled for overlap.

After the actual namespace succeeds and retires its image, consume its real receipt:

```
sudo -n ACTUAL_QUALIFIED_HELPER finalize ACTUAL_HELPER_SHA ACTUAL_FIXTURE_PLAN_SHA ACTUAL_FIXTURE_DRAIN_SHA PREPARED_STAGE ACTUAL_PREPARED_JSON_SHA NEW_PRIVATE_FINAL_STAGE
```

This rechecks all six held input identities, real producer/guard PID1 successes, physical drains, actual kernel denial, sealed log/trace evidence, fit/start hashes and image retirement, then emits only `fixture-qualified-candidate-profile.json`. Control enrollment, launchability, causal proof and publication remain false.

The replay candidate retains CPUs20–23 with guard24 and terminal25;144 GiB producer +1 GiB guard +2 GiB terminal +512 MiB startup, no swap;256 GiB complete tree +10 GiB guard sampling allowance +128 MiB evidence;9000 seconds. These are inherited proposals, not resource reservations. The new trace alias maps the new ROOT/trace onto the new evidence pathname, charging all trace bytes inside the guarded tree. Existing failed trees remain retained and their physical bytes remain charged through filesystem availability.

## Remaining control source qualification after the real namespace

The genuine candidate profile/preflight hashes are unavailable until the fixture. A separate generation must enroll the new root/profile/node/worker/fixture in:

- `tools/singleton211-launch/src/native262/foundation_roster/causal229_98986209.rs` and its parent dispatch. Keep the existing causal route for its retained failure evidence; add a disjoint 98981869 route with actual fixture selector.
- `tools/horizon266-overlap-compare/src/terminal/hourly229_causal.rs`, plus terminal/main routing. Preserve the original 98979571/72 causal proof and add production validation of unchanged98981866–68, candidate98981869, one-leaf stock reconstruction and the signed vote at98981870.
- `jetstreamer-r2/src/fleet/focused_foundation.rs`, preserving exact existing receipt custody modes; the new schema/pin set must reject the previous profile.
- The existing `epoch229_98986209_causal` startup, layout, launcher, terminal watcher and private-PoH lifecycle, copied to a new generation. Preserve the corrected worker check (guard tuple field2 is VMA count, not startticks), exact held-RAM accounting, guard floor logic and trace containment. Do not mutate or restart the old producer release.
- `verification_handoff.rs` and the collector `causal229_poh.rs` route for automatic independent full-PoH dispatch after natural terminal success. Preserve the genuine closure gate and exact78469–86209 source counts.

Qualify the required native/collector/fleet feature and test union from actual predecessor acceptance manifests. Seal the runtime, operator, dispatch and verification packages from actual acceptance/drain receipts, with new profile hashes. Source publication, fresh fit and actual production admission remain root-owned prerequisites.

## Runtime causal acceptance, separate from fixture success

Require unchanged banks:98981866=`BdwcZ6sDyLD5X85MKhD9S9oB1TebEwywzAM2fRLUyEgN`,98981867=`9FE9Z35ViSsWn8p3ohWdfvo86BTDWYV8tz9Z7zYDKieF`,98981868=`2Ebd5J8E3mhBj9wf1zPke9F9E4YV5UgPbWTnBYUJ7jnH`. The latter two are retained runtime comparisons, not independently signed canonical claims. Candidate98981869 must be `7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD`; reinserting exactly one measured Token leaf must reproduce the old `73b8R9K35xwpgyJSHRpoJdjxCyPfKEVFrPB2s4FazdYF`. Require the exact original signed415-byte tx116 (SHA0332b7a0...) to succeed with fee5000, and exact signed330-byte vote at98981870/entry180/tx151 (SHA9ddfabe2...) to succeed with fee5000. Bind traces and signed evidence to the actual invocation, parent and worker. Metadata expected values are not proof.

Finally require natural endpoint98986209, original accounts `GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW`, last blockhash `7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ`, physical producer/guard drain, and independent full7741positions/7200blocks/541skips. No namespace or causal witness authorizes archive publication.
