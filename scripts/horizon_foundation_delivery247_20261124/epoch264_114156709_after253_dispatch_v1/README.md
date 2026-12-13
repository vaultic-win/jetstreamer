# E264 dispatcher after staged E253 V3

This additive source transition lets the existing E264 terminal watcher admit its original V4 private verifier while the staged E253 uploader is active. The original E264 dispatcher uses a census generation that does not recognize that uploader. Only the dispatcher fragment and its census generation change. The producer, watcher, guard, worker, collector, reader, original scope and completed evidence stay at their original paths.

The source is prepared, with offline checks. It is not a build acceptance, installation or launch. Root owns publication, compiler qualification, sealing and installation. The E253 V3 native/fleet pair must first qualify. Preserve the failed V2 attempt and both V2 source aliases.

## Frozen generations

- Base: `df6406b8fac687198ea5ea296e106d4e97572c56`
- Private: `14a09b4da38fbcfcb41b207c401e09756ddd914a`
- Restored: `90a224a26295b601eac539326500838a7d9b54b1`
- Clean private checkout: `/home/ubuntu/.jetstreamer-private/foundation264-after253-v3-private-dec13`
- Required staged E253 private: `3059499cd61d3c9e7cfbf2a0d111b0f59496d714`
- Required staged E253 restored: `cb0683afdea385845ad10a6348c067f9ed79ddae`

Publish an operator descendant of the restored generation, never the private generation alone. `render.source(base, private, restored, tip)` validates the complete 20-input private overlay, canonical restoration and retained aliases. Earlier E264 source generations remain preserved and are not the final V3 basis.

## Compiler contract

Use separate `horizon264-114156709-after253-controls-dec13-v1-native` and `-fleet` kits, preserving the genuine staged V3 pair. The unchanged collector acceptance is `6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35`.

Against staged E253, only `verification_handoff.rs` changes and `dispatch.py` becomes one new compiled input. Add that actor only to depfiles containing the route module. Retain the staged V3 registry's 217 selectors in order and append the two selectors in `selectors.json`. Native: 355 source inputs and 258 exact tests. Fleet: 725 source inputs and 75 exact tests. Registry: 219 selectors. Combined compiled inputs: 900; published paths including both staged generations: 973. `qualification-contract.json` pins the envelopes and revisions.

`source_gate.py` verifies both genuine staged acceptances and the new pair, their admission/launch/build/drain chains, original registry extension, source maps and all 973 published paths. It rejects authority flags and foreign kit paths. It does not manufacture build receipts. The offline tests use explicitly in-memory synthetic receipts only.

The E253 launch still uses its exact staged V3 native. The new E264 native is the census/reporting generation and dispatcher dependency. It must not replace the E253 launch helper: the staged helper deliberately requires its original exact build inputs.

## Root-owned transition

After qualifying and draining the new pair, root supplies a small immutable JSON document with schema `foundation-264-after253-qualified-controls-v1`, exact `private` and `restored` revisions, `publication_authorized: false`, `admission_issued: false`, and `scope_bindings` with exactly:

`native`, `fleet`, `drains`, `registry`, `roster_release`, `staged_native`, `staged_fleet`, `staged_release`, `staged_drains`, `staged_registry`.

Each build, release and registry is a `{path, sha256}` reference. Both drain objects map `native` and `fleet` to their exact verified-drain references. These must be genuine qualified receipts, not the offline fixtures.

Use the published operator's `transition.py prepare` with `--controls PATH --controls-sha SHA --stage NEW_PRIVATE_DIRECTORY --revision PRIVATE --published RESTORED`. The exact native sealer argv is returned with the preparation. After sealing, run the same operator and arguments with `install --prepared-sha SHA`. `evidence --installation-sha SHA` authenticates the completed installation for reporting without a fresh PID 1 query. The CLI does not start a producer, watcher or verifier.

Preparation revalidates the original scope, worker and reader. Installation requires the original producer/watcher identities, a healthy current guard and an unused verification handoff. Under the shared lock it uses `RENAME_EXCHANGE` on the dispatcher symlink only. The old symlink remains at a separately bound backup entry. Collection remains on the original fragment. It confirms the actual service manager, original file identities, owners and guard after the exchange. A pending job, prior verification attempt, producer closure or changed binding is a failed gate, not authority to reset evidence.

The new runtime is `/var/lib/jetstreamer/horizon264-114156709-retained-after253-dispatch-dec13-v1`. It retains the original dispatcher service name. The watcher can then trigger the new dispatcher at genuine terminal closure. That dispatcher validates the unchanged terminal/output custody and full current roster, retains its own evidence in the new directory, and writes the original worker admission with the original `actor` and `scope` plus an additive `joint_scope`. The original V4 worker runs on CPUs 28–29 with 16 GiB, no swap and an 11,100-second bound; its launch options are byte-for-byte AST equivalent to the installed V4 actor. Full PoH, strict overlap, original collection and PID 1 drain remain required.

## Offline validation

Run `sudo -n /usr/bin/python3 -IB test_transition.py` from this package. It checks actual immutable original metadata and frozen Git blobs, inherited aliases, worker options, full compiler and registry chains with mutations, complete gate compatibility, atomic link layout and CLI parsing through inert stubs. No compiler, staging, seal, PID 1 operation or payload read occurs.
