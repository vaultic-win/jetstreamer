# Epoch 212 recovered-parent Bank qualification

This route prepares a zero-entry restore of checkpoint **91635541** before replay
of **91635542–91642648** (7,107 positions, 6,200 blocks and 907 skips). It reuses
the held bootstrap and qualified v1.6.16 worker. The host controller owns all
compilation, deployment, observation, resource admission and service execution.
The commands below are a deployment recipe, not evidence that a phase ran.

The retained parent was independently requalified after its original compiler
wrapper failed. Consume the distinct recovery receipt:

```json
{
  "path": "/var/lib/jetstreamer/horizon212-91642648-parent-requalification-dec11-v2/verified-drain.json",
  "sha256": "7ce8ab32d3badd0a376bf52bdb735d79aca3eb3c6072afae277ca5e38868dfb7"
}
```

Its schema is
`foundation-212-91642648-parent-artifact-requalified-drain-v1`. The original
compiler invocation `7454fd9d61914f82916931ab73ea1189` remains an `exit-code`
failure. Preserve that failure and its metadata. Do not create an old `build.json`,
rename the recovery receipt to a compiler-success schema, or repeat Cargo to
manufacture the old result. The copied parent has SHA-256
`50b73ad8fea4d7270cb90e6ac9d045b07ae0b0986850f17b23a9c7afc4983127`;
the existing worker has SHA-256
`3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a`.

## Qualify and publish the new controls

1. Publish the Rust consumer, this directory and the native Bank enrollment to
   `origin/account-updates`. Fetch and verify remote containment, then compare
   the exact compiled and deployed source bytes with that revision. Preserve
   unrelated working-tree changes and previously sealed generations.
2. Use a fresh admitted, bounded standalone compiler job for
   `tools/horizon257-source-profile/src/bin/epoch212_91642648_bank.rs`.
   Reuse the actual accepted Rust toolchain and hash-checked `anyhow`,
   `serde_json` and `sha2` rlibs from the qualified donor recipe, retaining its
   flags, dependency search paths and feature sets. Compile the production
   binary and a `--test` harness separately; run every nonignored test in that
   harness. The logical compiler calls are:

   ```text
   <accepted rustc and flags> --edition=2024 --crate-name epoch212_91642648_bank
     -L dependency=<accepted dependency directory>
     --extern anyhow=<accepted anyhow rlib>
     --extern serde_json=<accepted serde_json rlib>
     --extern sha2=<accepted sha2 rlib>
     tools/horizon257-source-profile/src/bin/epoch212_91642648_bank.rs
     -o <new compiler output>/bank-consumer

   <same accepted rustc, flags and dependencies> --test --edition=2024
     --crate-name epoch212_91642648_bank
     tools/horizon257-source-profile/src/bin/epoch212_91642648_bank.rs
     -o <new compiler output>/bank-consumer-tests

   <new compiler output>/bank-consumer-tests --test-threads=1
   <new compiler output>/bank-consumer-tests --ignored --exact
     tests::actual_recovery_preserves_failed_compilation_and_new_qualification
     --test-threads=1
   ```

   Replace every placeholder from actual accepted provenance before sealing
   the recipe. Record exact argv, source/dependency hashes, artifact hashes,
   tests and the actual invocation. Accept only after genuine PID 1 success
   and physical compiler/cgroup drain. Parsing or source tests alone do not
   qualify this binary. Eight normal tests are prepared. The additional ignored
   test binds the genuine recovery receipt and checks its eight transcripts,
   kernel-denial proof and copied artifact hashes; it never opens the retained
   build image. Run it under the intended root reader and record its exact
   output separately. All Rust tests remain pending until this new compiler
   phase actually runs.
3. Qualify a native roster containing the new route and all retained routes.
   Its accepted build must record a successful exact selector under
   `additional_exact_tests`:

   ```text
   native262::foundation_roster::frozen_bank::tests::recovered_212_bank_binds_exact_new_parent_and_bootstrap
   ```

   Preserve the retained feature/test union. Bind the actual accepted build,
   invocation, drain, roster artifact and source revision in its native release.
   This is a Bank enrollment only; it does not enroll the subsequent replay.

## Seal the Bank package

The canonical package is:

```text
/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1
```

Use the existing qualified Rust deployment sealer, under `umask 0022`, with an
immutable `jetstreamer-sealed-deployment-plan-v1` plan. The destination must be
unused. Each member binds its exact source path, SHA-256 and mode:

| Member | Source | Mode |
| --- | --- | --- |
| `probe.py` | Published `actor.py` | `0444` |
| `prepare_scope.py` | Published transport shim | `0444` |
| `bank-consumer` | Actual accepted standalone artifact | `0555` |
| `rust-consumer.json` | Canonical binary reference below | `0444` |
| `input-binding.json` | Actual recovery/native/source bindings below | `0444` |

The root-owned metadata preparation must first validate the standalone build's
actual acceptance and drain, its source/dependency proof and output hash. Keep
those receipt references in the deployment handoff. A supplied artifact digest
without that acceptance is insufficient. The shim only verifies the sealed
binary reference and transports JSON; Rust owns recovery, scope and Bank
comparison decisions.

Construct `rust-consumer.json` with exactly `path` and `sha256`. The path is
`/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1/bank-consumer`;
the digest is the actual accepted binary digest. Hash the exact JSON bytes,
including their chosen newline, before constructing `input-binding.json`:

```text
schema: foundation-212-91642648-recovered-bank-binding-v1
parent_requalification: the exact recovery reference above
native_release: {path, sha256} of the newly accepted Bank-aware native release
scope_preparer_sha256: SHA-256 of the exact published prepare_scope.py bytes
rust_consumer_binding_sha256: SHA-256 of the exact rust-consumer.json bytes
source_revision: the remotely contained revision of these deployed controls
```

Do not substitute future or synthetic success values. Use the sealer:

```text
/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment
  <immutable plan path> --plan-sha256 <actual plan SHA-256>
  --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
```

Retain and verify the resulting deployment receipt and member digests. Do not
modify a sealed member to correct a failed deployment. Prepare a separately
qualified generation and preserve the failed evidence instead.

## Create the scope and admit the restore

After an accepted observation, send the sealed `input-binding.json` value and
the genuine `{path, sha256}` observation completion reference to
`bank-consumer scope` on stdin:

```text
{"binding": <input-binding value>, "accepted_observation": <actual completion reference>}
```

Rust reconstructs the scope from the recovery chain, legacy terminal/full-PoH
receipts, exact held bootstrap, native qualification and deployed controls. It
does not restore a snapshot or admit a service. Use an accepted observation
younger than 750 seconds and leave enough time for the actor's fresh census.
The actor repeats the age and full-fit checks at actual admission.

Publish the returned scope as the canonical `scope.json` through the qualified
actor's existing `publish(path, value, owner=1000)` function. This creates a
root-owned, group-ubuntu `0440` file with no-clobber publication and fsync. A
root-only `0400` scope cannot be read by the restore service. Before launch,
use the actual UID/GID 1000 reader to call the sealed actor's
`load_scope(canonical_path, actual_scope_sha256)` and confirm its control paths
are readable under the intended service identity. Also validate the exact
namespace, mounts and capabilities in the deployment preflight.

The root dispatch command takes **both** the path and digest:

```text
sudo -n /usr/bin/python3 -IB
  /var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1/probe.py run
  /var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1/scope.json
  <actual scope SHA-256>
```

The proposed envelope is CPUs 40–43 (SMT siblings 104–107), guard CPU 44/108,
144 GiB worker plus 1 GiB guard RAM without swap, a 104 GiB root and 64 MiB
evidence, bounded to 900 seconds. These are candidate limits, not reservations.
The actor requires a fresh complete native fit, current owners/guards and the
invocation-bound guard release before useful restore work. Existing healthy
lanes remain protected.

Accept the Bank result only after actual producer/guard success and drain,
all eight consensus fields matching the warm checkpoint, zero replay entries
and `write_count=0`. The warm write cursor is `92000597123`; the cold cursor
must come from this restore and is recorded separately. Cursor inequality does
not itself establish normalized history or authorize archive assembly.

## Subsequent replay work

After the real Bank drain, prepare and qualify the workerless namespace with
the recovered parent, immutable inputs and kernel execution-denial proof.
Then build the actual replay profile and qualify native, collector, fleet and
automatic full-PoH consumers against those genuine receipts. Finally, the host
controller performs the fresh guarded replay admission. Those consumers and
that admission are separate downstream work; this package alone does not make
the 91642648 replay ready. The prior boundary witness explicitly has
`strict_overlap_accepted=false`, so no normalized-history or assembly acceptance
may be inferred from it.
