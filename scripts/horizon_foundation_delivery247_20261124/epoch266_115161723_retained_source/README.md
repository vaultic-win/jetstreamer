# Epoch 266 retained successor through 115161723

Source-only preparation on isolated base `591d8b0bd`. No payload transfer, census,
resource fit, compiler, fixture, service, deployment seal, reservation or push was
performed. Root owns all production operations and source publication.

The next checkpoint in the retained authenticated NY5 listing is
`snapshot-115161723-7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm.tar.zst`,
generation `1641767231631915`, length 16,568,549,577, CRC32C `wOpgpg==`,
MD5 `JLswPVm+2Nh890lZEFnaug==`. An existing-account metadata-only GCloud command
failed during this preparation. The listing remains explicitly historical; no
fresh GCS authentication is claimed. No endpoint snapshot payload is needed for
this retained-bootstrap route.

Use the already held cold bootstrap at 115133733. Record 115133734–115161723:
27,990 positions, 22,400 blocks, 5,590 skips, 20,556,059,010 original indexed bytes.
The genuine new segment is 115155417–115161723: 6,307 positions, 5,200 blocks,
1,107 skips, 4,853,595,721 indexed bytes. Twenty-five bounded finalized RPC slot
pages exactly match the original raw index; three finalized headers prove the
seam ancestry, height difference and timestamps. Last blockhash is
`7q5DjxiyaxLttMmtrZQogdFNsANjRb7Drsz7Amtqh81c`.

The actual accepted 115155416 predecessor is bound by terminal `ba81b672`, full PoH
`426c0ccf`, strict overlap `8243d5c1`, drained verifier `4d26984d`, and independent
collector closure `e524f8c4`. Producer invocation is
`029ab32f15624c3ebaf9ef61d508ee45`; verifier invocation is
`2dea826892ed4ae7b3ff29bdcfc050fa`. `bind_closure.py` verifies all relationships,
PID 1 evidence, the exact ten-field checkpoint and raw cursor 188269652132.
It binds existing receipt evidence only; it does not recheck the output files or
grant admission. The root-run native validator separately checks retained input
and completed output identities before producing its source candidate.

Retain all six snapshot checkpoint names in `epoch-hashes.txt`, and all five known
ten-field checkpoint identities (cold plus 115139016, 115143762, 115150480 and
115155416). Require strict comparison of **all 21,683 predecessor positions and
every archive record field**, with raw cursor range
`[188195934302, 188269652132)`. No cursor normalization is authorized.

Evidence is under
`/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12`:

- `source-prospect.json`: `1d45a6ca08efd8c6a5d7a9a5705bb7e42718fc26f99b4a692c7aced873f342b5`
- `closure-binding-draft.json`: `ad38269fc73a4a85b50175b3e77e7a29504bd1cd7b1d8cf2aaf9c27803dfabb7`
- `finalized/finalized.json`: `7d03ddc07f6f4b276962c70b5bc6d90ffbbb692c2e1e254b6979e19cd2c70d0e`
- `source-build-recipe-final.json`: six native tests plus the actual source
  validation command, inherited Rust compiler and rlib hashes. Nothing was built.
- `runtime-preparation-final.json`: proposed path projection, exact held inputs,
  checkpoint chain, prior namespace/worker provenance and remaining gates.

The first operational dependency is root publication of the source and sealing of
the exact metadata and recipe, followed by a freshly admitted bounded source
compiler. The inherited proposal is 1 GiB no-swap RAM, 128 MiB output and 120 seconds;
root must choose actual CPUs and fit the current full roster. Its accepted source
candidate gates the new-scope workerless namespace fixture. A standalone compiler
command is not an admission or guard.

Reuse the qualified generic parent (`74025876`) and worker (`763f1aff`) and the
existing noexec mount helper (`d0c0f50c`) only with exact provenance checks. Adapt
`epoch266_115155416_retained/{namespace_inputs.py,fixture.py,mount_namespace.py}`
for the proposed root and new source. Keep the retained source worker mounted
`ro,nosuid,nodev,noexec`; the actual parent uses a private hash-checked executable
copy. Preserve `worker_exec_probe.py` and `disk_startup.py`'s guarded EOF probe,
zero protocol frames, actual worker UID/capabilities, and root approval. The old
namespace receipt does not qualify the new paths.

After source and namespace qualification, root must render and qualify the replay,
guard, terminal, collector, full PoH, strict overlap and automatic successor
controls, publish their required source, and obtain a fresh full-roster fit.
No production launcher is supplied or armed by this preparation.

Validation performed: 12 offline Python tests (actual receipts, all ten checkpoint
fields, invocation/drain/receipt mutations, exact finalized/raw counts, altered
metadata and raw extent negatives). Rustfmt parses the new Rust source; the six
native tests are **pending root-controlled compilation**, not passed here.

The prior replay took 2h36m47s for 17,200 blocks. This scope has 30.2% more blocks:
plan roughly 3–4h replay plus 1–2h full/strict verification after admission, subject
to actual contention and throughput. No absolute landing ETA or reservation exists.

## Inert operational preparation

`prepare_operational.py` renders a new, unused local stage. Its default output is
explicitly unpublished and cannot pass `admit.py`. It creates no canonical
runtime directories, reservations, source seals, census or services. The first
draft remains at `266-successor-v998-evidence-dec12/operational-kit-draft-v1`;
use the final handoff's separately rendered stage after the local commit.

The bounded source kit targets
`/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1`.
The actual donor source compiler is pinned by SHA-256
`8c8e9a5839c55e5e8e83200190cbbdd6b912f41773e08ee493816e4bd38d4ef6`.
Its generated recipe carries the exact Rust 1.98.0 binary and three rlib hashes,
four argv arrays (test compile, six tests, source compile, actual validation),
source and predecessor closure. These dependencies must be rehashed at runtime;
this preparation did not run or qualify a compiler. The candidate placement is
CPUs 56–57, excluding siblings 120–121, 1 GiB RAM/no swap (including the 1 GiB
capped `/tmp`), 128 MiB output and 120 seconds. Admission leaves at least 60
seconds before the next normal reporting boundary. No capacity is reserved.

Root's source/deployment sequence is:

1. Publish the required local source to `account-updates`, fetch and check exact
   source equivalence. Use the actual published checkout revision when rendering
   a fresh stage with `--published`; the preparer requires a clean checkout and
   exact committed operator and Rust source bytes.
2. Seal the exact referenced source metadata and apply `deployment-plan.json`
   through the ordinary deployment sealer. Preserve that plan itself as root-owned
   immutable metadata and retain its digest. Provision the exact empty private
   `output/` directory before admission. The adapter checks the sealer receipt and
   complete member list against the separately supplied plan reference. It does
   not seal, provision or fetch on the operator's behalf.
3. Choose the actually qualified control pair and its completed normal observation.
   Invoke the sealed adapter only after fresh fit is available through its checks:

   ```text
   sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1/admit.py MODE NATIVE_RELEASE SHA FLEET_ACCEPTANCE SHA COMPLETION SHA DEPLOYMENT_PLAN SHA
   ```

4. After actual compiler exit and physical drain, invoke:

   ```text
   sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1/finish.py ACTUAL_OUTPUT_BUILD_SHA256
   ```

The adapter's `current` mode accepts only E231 revision
`34c471534839083b35c1d3f97d33b0af18bd6371`, native release `b6f3856f…`,
native acceptance `f238e976…`, fleet acceptance `7c273964…`, all 112 native
and 49 fleet exact selectors and the 73-selector registry. `future` mode is
separate: E212 revision `34e5dca041e304b1cd86156b13f59461df7dcf13`, union
`horizon212-91677935-controls-retained-v998-dec12-v1`, the same retained tests
plus five native and two fleet selectors, and the 78-selector registry. Its
actual new release/acceptance hashes must be supplied after real qualification.
No future acceptance was manufactured. Both modes rehash artifacts, check
compiled source equivalence with the fetched branch, actual PID 1 success and
full drain, and the completed observation bound to that exact pair. Completion,
observer and fleet paths must name the same observation generation. Full fit
uses the pinned `e38a73d5…` fitter and `2755ff6a…` projector under the shared
cycle lock. This code does not bypass a mismatched or stale donor pair.

`namespace-plan.json` is the first independent new-scope plan. It carries the
six held identities and all six snapshot names, with source acceptance and
candidate unset. It projects only new runtime paths at
`qualification-266-115161723-retained-v1`; old boot/mount-namespace identities
are not copied. Proposed namespace placement is CPU 60 plus guard 61,
excluding siblings 124–125, 2 GiB plus 1 GiB guard/no swap, 144 MiB disk and
90 seconds. These are candidate budgets pending the actual fresh fit.
`namespace_plan.bind_source()` requires genuine source acceptance, compiler
invocation/commands, exact native output, checkpoint chain, complete 21,683
position strict overlap, and no cursor normalization. Retained parent/worker
source-copy paths remain distinct from the original build-artifact provenance;
the plan binds both exact paths and equal hashes.

Root must still implement and qualify the new scope's namespace helper/fixture
and replay controls. The old helper `d0c0f50c…` is provenance only, not an
acceptance for this scope. The new plan preserves the read-only noexec source
worker, private SHA-checked executable copy, dropped UID/GID/capabilities,
empty-stdin EOF probe with zero protocol frames, five-second exit bound and
invocation-bound guard approval before real replay. No executable namespace
fixture or production launcher is supplied or armed by this follow-up.

Follow-up validation: 24 offline tests cover the actual donor metadata, current
and future generation separation, observation linkage, inherited compiler recipe,
all six native selector output parsers, altered receipts, held identities,
checkpoint/argv drift, inert imports and source-to-namespace bindings. Synthetic
native/report parser fixtures exist only in test memory and are never written as
campaign receipts. Actual Rust tests, source qualification, namespace and copied
worker EOF qualification remain pending. Forecast remains 3–4 hours of replay
plus 1–2 hours full/strict verification after actual admission.
