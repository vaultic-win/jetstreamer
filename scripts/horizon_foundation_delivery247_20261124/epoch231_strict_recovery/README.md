# Epoch 231 strict-overlap-only recovery

This source continues only the exact retained overlap after the current 22,465-position
full PoH proof passed. It preserves the failed original verifier (8867878f) and all
original receipts. It never repeats full PoH, launches replay, authorizes archive
publication, or makes R2 requests. No operational Python is added.

The corrected, already qualified comparator 65e1c5e9 uses the historical predecessor
boot 3b17d005 rather than the current boot 6d947943. Its acceptance e177b6cd contains the
actual historical-boot and foreign-event tests. Recovery requires 15,114 overlap
positions, 13,900 blocks, 1,214 skips and exact raw interval
[118278697028, 118327765463). The shared Rust policy binds the failure's exact
historical query, both full-PoH proofs, predecessor drain, current output identities,
new admission, comparison transcript and distinct successful recovery invocation.
The original full-PoH invocation is never reclassified as successful.

## Qualification order (root controller only)

1. Review and publish this source to account-updates; prove remote containment and
   exact source equivalence. The local source commit is not runtime authorization.
2. Use actor-build-recipe.json in a fresh admitted, bounded build. Recheck all pinned
   rustc/rlib hashes; execute both offline rustc vectors, seven normal policy tests,
   and the ignored actual metadata test. The ignored test reads metadata/transcripts
   and stats outputs; it does not scan archive bodies or query live owners.
3. Require actual build PID1 success, zero PIDs and absent physical cgroup. Bind the
   resulting actor hash and source maps in immutable acceptance. The native route
   deliberately contains UNQUALIFIED_STRICT231_ACTOR and fails closed until root
   substitutes the actual accepted hash.
4. Publish that pin, then qualify native, collector and fleet from their latest
   accepted command/features/dependency/test unions. All three embed changed source.
   Retain the historical-boot selectors and actual ignored input selectors.
5. Prepare exact new plan and admission through a reviewed Rust deployment/admission
   path or an unchanged qualified generic fitter and Rust sealer. No new Python
   operational implementation is included or authorized by this packet. Match the
   source/policy hashes, corrected comparator acceptance, exact terminal/PoH/failure
   refs, 6 GiB run + 1 GiB collection, 64 + 4 MiB evidence and complete CPU reservation.
   The admission controller itself needs a separate finite envelope and charge.
6. Prove both service sandboxes before activation, then take a fresh full fit under
   the campaign lock retaining 227/253/256, all guards/controllers and held RAM.
   Reserve 40/41 (+104/105) and 45 (+109) through both actual drains. Native registration
   accounts the active stage; root must preserve the complete deferred reservation.
   Start only the strict actor; its OnSuccess invokes the distinct collector.
7. After both exact invocations succeed and physically drain, run the newly qualified
   collector CLI check-retained231-99941839-recovered-full-overlap DRAIN_SHA. Only
   its composite acceptance can advance private verification. Publication stays false.

## Deployment contract and retained operational lessons

The service templates are inert until PLAN_SHA and ADMISSION_SHA are replaced by
actual immutable references. Keep the receipt directory root-owned 0555. Both units
need effective CAP_DAC_OVERRIDE and CAP_DAC_READ_SEARCH to create only their receipts;
ProtectSystem=strict and ProtectHome=read-only retain input protection. Bind every
static member (actor, plan, admission, seal receipt, SHA256SUMS) read-only within the
writable receipt directory. A private sandbox proof must demonstrate intended receipt
write/fsync/read, reject writes to every static member and outside the directory,
and verify the actual actor can read all exact private metadata.

Recheck the entire effective unit contract, including full argv, source hashes,
capabilities, environment, limits, mount paths, dependencies and absence of foreign
unit/drop-in overrides. systemctl text can omit empty properties: accept omission
only after typed D-Bus evidence proves the exact empty array. Compare After dependencies
as sets. Do not weaken required scalars or treat a missing property as evidence.
The successful 212 lifecycle corrections are operational requirements, not permission
to copy its Python runner or old plan into this scope. Preserve all original failed
231 units/receipts; create a separate immutable recovery generation.

## Resource basis and limits

The saved v969 sample (21:11:04 UTC) has the three healthy producer scopes 227/253/256.
The recorded 212 recovery released CPUs 40/41/45 after both actual drains at 21:27.
Its strict comparison used 980.646 s wall and about 556.6 MiB peak. The original 231
full-PoH-plus-failed-overlap unit peaked at 5,286,109,184 bytes, which is not a successful
strict timing. The proposed 6 GiB run ceiling provides margin over that observed peak;
1 GiB collector and 68 MiB total evidence remain charged. The 1,800 s comparison limit
is a finite proposal, not a predicted successful duration. Root must fit current
owners; saved metadata cannot grant admission. Proposed tiny build uses CPUs 38/39
(+102/103), 1 GiB noswap, 128 MiB persistent evidence and 120 s, separate from runtime.

Rustfmt parsing and metadata assertions are source checks only. Rust compiler/tests,
sandbox proof, deployment, fresh fit, strict comparison and new composite receipt
remain pending. Existing 212 sources are unchanged.
