# Epoch 212 strict-overlap recovery preparation

This source continues only the strict overlap for checkpoint 91656907. It preserves the
original failed verifier `f7bd253c5e7c4c10a9a4a678efd3ffcd`, its completed full-PoH result,
and every original receipt. Nothing here reruns full PoH, starts a service, grants R2
publication, or rewrites the legacy verification state.

The actual comparator is reused unchanged at its pinned SHA `563fd904...`, including
its source/terminal/transcript gates. The failure was the Python caller's 900-second
strict-comparison timeout. Prior measured 7,107-position strict work took 501.692 s;
the actual current raw-event ratio gives approximately 1,014.711 s. The candidate
strict timeout is 1,800 s, bounded by a 1,980 s `Type=exec` service. It requires its
own fresh resource admission and exact native registration across reporting cuts.

## Required qualification order

1. Merge the isolated source into the coordinated published union. Use the exact
   `actor-build-recipe.json` rustc/dependency vectors, adjusting only the checkout
   location after proving every source hash equal. Do not invoke the recipe outside
   a newly qualified bounded compiler admission. Proposed compiler: CPUs 30–31
   (SMT 94–95), 1 GiB/no swap, 128 MiB disk, 120 s.
2. Require six normal Rust tests and the explicitly selected ignored metadata fixture;
   the latter reads only small retained receipts/transcripts and output inode metadata.
   Archive bodies are not scanned. These tests have NOT run during source preparation.
   Bind compiler output, exact sources/dependencies, actual PID1 success and physical
   drain into a fresh immutable acceptance.
3. Replace only the native module's `UNQUALIFIED_ACTOR_REQUIRES_ACTUAL_BUILD_ACCEPTANCE`
   with the actual accepted actor SHA. Until then `active()` intentionally rejects all
   recovery units. Publish this source pin and qualify the shared native/collector/fleet
   union, retaining all existing selectors. The existing comparator binary stays pinned
   to its prior exact acceptance; no algorithm or historical evidence changes.
4. Rust-seal a new unused canonical recovery state with `recover`, `plan.json`, unit
   templates rendered with actual digests, seal receipt and SHA256SUMS. Keep static
   members root-owned and immutable. Proposed units are `.service.in` source templates,
   not installed services. Require source containment/equivalence at deployment.
5. Under the qualified root controller's existing cycle lock, obtain a fresh full fit
   for run CPUs 40–41 (SMT 104–105), 5 GiB/no swap and 64 MiB evidence. Reserve the
   sequential collection CPU 45 (SMT 109), 1 GiB/no swap and 4 MiB as well. Conservative
   standing accounting charges both phases (6 GiB + 68 MiB); release only after actual
   drain. No inactive historical capacity floor may be fabricated. Seal admission
   referencing the exact native census/release, nonnegative actual margins and current
   boot. The actor requires admission age <=90 s at run entry. Check private-path
   access and receipt creation under the exact sandbox before installation/admission;
   root-only metadata mode changes are not permission workarounds.
6. Install the rendered collection unit first, then the run unit with `OnSuccess=`.
   The actor validates actual PID1 identity/argv image/limits/affinity. It checks the
   retained producer, watcher, failed verifier and guard are physically drained; the
   guard timer is inactive. It validates original terminal/full-PoH/failure references,
   original stdout/stderr, accepted comparator, and output inode identities, then invokes
   only terminal/transcript metadata checks and the strict comparator. All subprocess
   outputs and new receipts remain in the new state. Root keeps all original units,
   failed evidence and archives unchanged.
7. The recovery collector requires the new run's exact PID1 start/success (never the
   failed original), original/new distinct IIDs, current recorded boot, and physical
   cgroup drain. It emits `verified-drain.json`. Use the newly qualified collector:

   `horizon266-overlap-compare check-retained212-91656907-recovered-full-overlap DRAIN_SHA`

   This command validates the composite chain and returns a **separate** recovery
   acceptance. Downstream consumers must explicitly bind that acceptance; do not copy
   it over legacy completion/drain or claim original PID1 success. Publication remains
   unauthorized and requires all existing independent campaign gates.

## Plan and admission schema

`plan.json` schema `foundation-epoch212-strict-overlap-recovery-plan-v1` contains:

- `actor`: canonical `STATE/recover` reference using actual accepted SHA.
- `source_sha256` and `policy_sha256`: exact compiled actor/policy byte hashes.
- `comparator` and `comparator_acceptance`: exact constants in the shared policy.
- `terminal`, `full_poh`, `failure`: exact policy references.
- `comparison_timeout_seconds=1800`, `memory_bytes=5368709120`,
  `evidence_bytes=67108864`, `collection_memory_bytes=1073741824`,
  `collection_evidence_bytes=4194304`.
- `replay_authorized=false`, `publication_authorized=false`.

`admission.json` schema `foundation-epoch212-strict-overlap-recovery-admission-v1`
contains `plan`, `actor`, `terminal`, `full_poh`, `failure`, current `boot_id`, actual
`admitted_unix_ms`, and `publication_authorized=false`. `fit` carries the exact above
memory/evidence values, `cpus=[40,41]`, `siblings=[104,105]`,
`collection_cpus=[45]`, `collection_siblings=[109]`, the two collection budgets,
`margins={disk,hard_ram,available_ram}`, and immutable `census`/`roster_release` refs.
The root fitter—not this executor—owns creating those values and ensuring the held
sequential reservation remains valid through completion. Do not populate placeholders.

## Source selectors and constraints

- Actor: six `policy::tests::*`, plus ignored
  `tests::actual_retained_poh_failure_and_output_metadata_match`.
- Native:
  `native262::foundation_roster::strict212_recovery::tests::strict_recovery_pins_source_limits_and_distinct_operation`.
- Collector: six `terminal::strict212_recovery::policy::tests::*` (same production
  predicates as the actor). Include existing retained212 selectors unchanged.
- Fleet compiles native registration source, so its exact input map changes too.

Common hooks are limited to native `foundation_roster.rs`, collector `main.rs` and
`terminal.rs`; coordinate their merge with the ready epoch 227 generation. The
existing comparator algorithm, legacy Python verifier, and epoch 227 files are untouched.

Epoch 231 can reuse this lifecycle only in a separate exact-scope generation. Its
full-PoH and failed IID, counts, raw cursors, paths, corrected comparator acceptance and
historical-boot evidence differ. The current code intentionally cannot accept 231 inputs.
The root's historical journal correction must qualify before any 231 strict-only run.
