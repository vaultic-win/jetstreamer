# E227 V7 controls after E256 delivery

Source preparation and offline tests only. No build, qualification, seal, census,
report, dispatcher installation, delivery, or replay is performed by this package.
The original E256 source, helper, native release, launcher, publisher and collector
remain unchanged. E256 must start on that original qualified native executable
before E227 production. The E227 launch route here deliberately requires that exact
E256 invocation to remain active; an E256-completed branch is not qualified here.

The genuine E256 control receipt is `3052c7210904fe97269ca3de6faaa3789ff2b23ffa7c0f46adf7316f51b3d66a`.
The source-only predecessor map in `../epoch227_98265248_after256_peers_v1/predecessors.json`
was derived from actual `38477df3...` E212 and `d2d89cc0...` E266 verified installations.
Both complete ten-member directories and the original worker/collector receipts
were authenticated before generating the two new dispatcher sources. No new
installation receipt is present or implied.

## Source and compiler preparation

1. Read `../epoch227_98265248_combined_source_v1/render.py` with `runpy`.
   Load the retained predecessor map and regenerate each actor with the peer
   `prepare.py:render(epoch, predecessor)` API. `with_peers(generated)` returns
   the exact combined source files and their aliases. Preserve every
   `retained_aliases` entry when restoring ordinary public paths.
2. The controlling parent creates the private source commit and immediate restored
   child commit, publishes the complete ancestry, and retains the exact base,
   private and restored revisions. This package does not invent those revisions.
   Neither the baseline E227 recipe nor a plain E256 native generation is a
   replacement for this combined source map.
3. Use the shared `epoch229_after256_v1049/current256.py` final qualified source from
   agent c. Its `binding(previous, qualified_sha, switch212_sha, switch266_sha,
   claim256_sha=None)` accepts the original staged E253 proof or its genuine closure.
   An E256 claim requires the genuine E253 completion. Supply the actual latest
   accepted report separately at each compiler admission. If the phase changes,
   reprepare the still-unused generation with the genuine new binding; do not
   modify a sealed binding or infer a completion.
4. `prepare_contract.py:prepare(donor, mapping, inputs, read, base, private,
   restored, current_controls, controller_module, controller_source_bytes,
   generated)` returns in-memory `metadata`, `roles`, and the contract reference.
   The `donor` API is the original V7 `compiler_plan.py:donor` with authenticated
   small metadata/source readers. `mapping` contains its full source union plus
   all exact `with_peers` sources. `inputs` is the genuine V7 EOF, prerequisite,
   profile `a6e31b61...` and startup `dc60024c...` reference map.
5. Each role has 28 sealed members: the original 22 helpers, `current256.py`,
   metadata helper, source/controls manifests, child and admission actor. The
   parent may materialize exactly these returned bytes, seal them through the
   existing qualified sealer, and invoke the role's sealed `admit.py` with
   `--completed-report PATH SHA --deployment-plan PATH SHA`.
   Each child authenticates the flat helper set and calls `current256.archived`
   before running any retained compiler command. Each admission uses the new
   E256 full roster, unchanged live fitter, all guards/held RAM, 8–11 plus SMT
   72–75, 6 GiB no-swap including 1 GiB private tmpfs, 128 MiB evidence, and a
   180-second native/collector or 240-second fleet bound. No pre-fit CPU affinity
   is introduced. Fleet requires the genuine new native registry first.
6. Accept and drain each actual role through the existing compiler receipt
   lifecycle. `qualification.py` uses unchanged original PID1/admission/drain
   validation, exact test union, source manifests and every previous source gate.
   It requires native 380/319, collector 174/414 and fleet 749/85 compiled inputs /
   exact tests. The policy retains 936 unique compiled and 1,043 published paths.
   No native test has been run by this source task.

## Final source gate and peer switch

`materialize_gate.py:render(contract_ref, contract)` returns a self-contained
`source_gate.py`. Its embedded original E266 gate, unchanged E256 gate, combined
qualifier and peer validator are hash checked before use. After genuine contract
preparation, publish the returned source at
`epoch227_98265248_after256_peers_v1/source_gate.py` in a descendant operator commit.
The contract pins all eight earlier generated peer operator source files, so the
operator commit cannot replace them unnoticed. The gate filename is intentionally
absent until this real contract is prepared.

The qualified controls JSON uses schema
`foundation-227-98265248-after256-qualified-controls-v1`, actual `private`,
`restored`, `scope_bindings`, and false `admission_issued` /
`publication_authorized`. Bindings contain the original triple fields plus
`contract` and `delivery256_controls`. The registry carries all 37 extra native
selectors over the original E266 registry, not only the 12 E227 selectors.

After qualification, each generated `transition212.py` / `transition266.py` keeps
the original prepare, seal, install and evidence CLI. Pass the new qualified
controls path/hash and exact private/restored revisions. The operator preserves
atomic link exchange and all original owner/guard/unused-worker checks. It validates
21 compiler drains: the retained 18 plus the new triple. It changes only dispatcher
selection and its controller projector. `scope.collector` remains the original
E266 collector; `scope.joint_collector` records the newly built E227 collector.
The E212 worker still uses its exact original E212 collector. A dispatcher already
used or a completed producer cannot be switched by this operator.

## E227 launch-plan integration

Keep the existing V7 profile, guards, startup result, current reader, launch
controller and exact full/strict verifier gates. Use the combined contract gate and
new triple. Add these launch-plan fields:

- `joint_source_gate_family = "after256-self-contained-v1"`;
- `joint_source_gate_dependencies = {}` (dependencies are embedded);
- `delivery256_controls`, equal to the combined scope binding;
- `delivery256_claim`, the genuine E256 pipeline claim produced after E253 closure
  and its authenticated status deletion;
- `preceding_report_controls`, the exact native/collector/fleet bindings from that
  original E256 control receipt;
- `peer_bindings["212"|"266"]`, genuine new after227v7 installation receipts;
  `peer_bindings["264"]` stays the original verified closure map.

Use `render.py:production_overlay(overlay)` for the launch plan's selector view;
retain the complete combined selector union in `required_tests`. The source gate
still checks all tests. The report may use the new combined triple or the exact
preceding E256 triple. In both cases the live native census must contain the exact
E256 launch, invocation, process ticks, 32 GiB owner and 1 GiB evidence debit, and
no staged E253 owner. This permits launch after an accepted E256-generation cut
without treating stale report rows as live owners.

Parent still owns source publication, helper qualification, all seals, actual
compilation/drains, peer installation, reporting integration and final production
admission. E231 and E229 production additions must use separate exact composition
and qualification; they are not implicitly enrolled by this package.

## Peers whose after256 dispatcher has already run

A used dispatcher must remain installed. Pass each actual peer independently as
either the new after227 verified-installation reference or the original-after256
disposition returned by the sealed gate's `capture_peer`. A terminal receipt
alone does not authorize this branch. It requires the original verifier launch,
admission, successful dispatcher PID 1 event and physical drain. Full closure
additionally requires the matching full PoH, strict overlap and verified drain.
Both old E256 controls and the new E227 triple/release remain bound.

The parent holds the campaign lock and calls
`gate['capture_peer'](bindings, epoch_string, mode, bound, reference, git, tip)`
for mode `verification-started` or `verified-closed`. It returns metadata only:
no files, service, link or reservation is changed. Persist its two records
exclusively at the returned canonical paths with the normal durable immutable
writer, revalidate the gate and readbacks, and include the returned disposition
reference in `plan['peer_bindings']`. Preserve the recorded original dispatcher
and collector symlinks. The producer launcher then requires the fresh native
census's exact original verifier admission, unit, PID and invocation. A closing
collector remains fully charged if it is still active. A changed phase between
capture and launch refuses admission until the actual disposition is updated.

For compiler admission after either peer turns over, use the shared additive
`epoch256_peer_lifecycle_v1/lifecycle256.py` controller API and pass its exact
source as the optional last `lifecycle_source` argument to `prepare`. The old
`controller_source` argument remains the original current256.py bytes. This
produces 29 members, preserving original current256.py and adding lifecycle256.py.
Both the admission and child archived check use the additive helper; the contract
and acceptance pin both member digests. The 28-member mode remains available only
for its original live-producer preconditions. No new native build was run here.
