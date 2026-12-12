# Retained epoch 230 through 99,698,428

This generator extends the accepted CPU-corrected E266 build at `89edde922`.
It retains the previous E230 retry and its terminal v2 handling, E212, E227,
E229, E253, E256 and E266. Only the restored descendant may be published.
The private compiler commit and every intermediate commit must remain in
its history.

## Scope and estimates

The existing 99,665,644 bootstrap and zero-entry Bank supply the raw cursor
117325814527. Retain the authenticated chain through 99,673,304, 99,681,184
and 99,689,371, including all ten fields and raw end 117404387187. The prior
producer `721f54b9` and verifier `f5f31215` closed 23,727 positions. The new
suffix adds 9,057 positions, 8,600 blocks and 457 skips. Full independent PoH
covers 32,784 positions, 31,100 blocks and 1,684 skips. A separate strict
comparison covers 23,727 positions, 22,500 blocks and 1,227 skips. It requires
all record fields and exact raw boundaries. No cursor translation, new input
transfer, delivery, archive publication or capacity reservation is authorized.

The historical projection in `projection.json` uses 1,997 closed guard
samples from this same retained bootstrap. It estimates 325.42 GiB at the
highest extrapolation. The proposed tree is 384 GiB, plus 10 GiB for sampling
and 128 MiB of receipts, totaling 423,188,496,384 bytes. Producer 192 GiB,
guard 1 GiB, terminal 2 GiB and startup 512 MiB total 209,916,526,592 bytes
with zero swap. The full, fresh owner fit must clear CPUs 38–43, guard 44,
terminal 45 and siblings 102–109. The replay cap is 28,800 seconds, terminal
29,040. After a successful terminal and drain, verification takes a separate
fit on 38–39 with 5 GiB and 64 MiB of evidence. The administrative handlers
run on 45 with 1 GiB and a 180-second cap. `verifier-timing.json` records the
earlier launch-to-full and full-to-strict elapsed estimates derived from
receipt timestamps. The new limits are 1,800 and 4,350 seconds, with a 6,600
second total. The historical estimates cannot establish a live fit.

## Offline checks

Use the configured operator's clean, private detached checkout. Merge the
generators and the coordinated shared compiler source before rendering.
Keep the ancestry of the E230 v3 denial and v4 EOF fixture and any E229 or E264 sources.
Include the E266 dispatch generator, both Rust templates, dispatcher and
selector list before the first private commit if the joint dispatcher is needed.
Use absolute, fresh staging directories under a trusted parent.

```sh
set -eu
OP=scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3
sudo -n /usr/bin/python3 -IB "$OP/test_production.py"
sudo -n /usr/bin/python3 -IB "$OP/../epoch230_99698428_namespace_v4/test_namespace.py"
sudo -n /usr/bin/python3 -IB "$OP/../epoch230_99698428_retained_v2/test_source.py"
```

The offline tests use historical control receipts and local Git. They neither
need nor create successor success evidence. The approved source must remain
reachable from the checkout's Git object store.

## Private generation and restoration

The v1 failure `bf8ddbce` and v2 failed private-root check `f89723e2` are
retained alongside the v3 EOF pre-guard failure `bd86da04`. Use the verified
v3 denial `aa417930` and a genuine v4 copied-worker EOF verified drain.
The child copy must occupy a separate writable executable mount below the
noexec scratch parent. Keep the entire v3 EOF failure as historical evidence.
The v3 CLI root and private directories must be on one filesystem with UID
and GID 1000, mode 0700. Both fixtures must have valid, independently drained
guards and all six protected mounts. The closure renderer rejects missing,
reused or foreign evidence. Neither fixture starts a replay.

Run the first command as the checkout owner. Its sole privileged helper reads
the two actual drains, verifies retained controls and writes three profile
documents to PROFILE_STAGE. The installed profile and extent reference the
existing metadata in the v3 workerless package. Keep that package intact.

```sh
DENIAL_SHA=aa41793000b2de8bd86e0691edc5a6b1eab1cbca50c8a4224cc76155cda3c12d
/usr/bin/python3 -IB "$OP/overlay.py" emit --negative-sha "${DENIAL_SHA:?}" --eof-sha "${EOF_SHA:?}" --stage "${PROFILE_STAGE:?}"
git diff --check
```

Commit only the five replaced canonical files, the nine new source files
and `$OP/emitted230.json`. Assign that clean private commit to E230_EMIT.
For a combined release run the E229 generator per its own README next and
commit exactly its 7 changes and 23 additions as E229_EMIT.

If the E264 retry is ready, start from the clean E229_EMIT commit with the
E264 generator already present. Render E264 using the genuine v3 workerless
receipt `6736057a` and a successful v4 copied-worker EOF receipt. The v3 EOF
failed before readiness. Preserve that failure separately. Commit only the
seven modified files and twelve new ones. Its profile binds the retry's 484 GiB limit, 530,562,678,784 bytes of
total disk, seven retained inputs and cores 28–35 with siblings 92–99.
It shares the existing E264 checkpoint list. Its Rust additions include one
native module, one verification actor and one collector module.

To include the joint dispatcher for E266, record the current clean commit
as PRE_266. This must be the E264 private commit if included, otherwise
E229_EMIT. Run the following once as the checkout owner.

```sh
PRE_266=$(git rev-parse HEAD)
/usr/bin/python3 -IB "$OP/../epoch266_115161723_joint/overlay.py" emit
git diff --check
```

Commit only the modified `verification_handoff.rs` and new
`epoch266_115161723_joint/emitted266.json` directly on PRE_266. This step
leaves the original E266 actor and collector intact. The audit regenerates
the registry and binds the dispatcher, selector list, generator and both
Rust templates to the direct parent.

Set BUILD to the last private commit. Keep a clean detached checkout there
for compilation. In a separate detached checkout of BUILD, use exactly one
of the following restoration commands. For all four routes, run

```sh
/usr/bin/python3 -IB "$OP/overlay.py" restore --epoch230-emitted "${E230_EMIT:?}" --with-229 --epoch229-emitted "${E229_EMIT:?}" --epoch266-base "${PRE_266:?}"
```

For E230, E229 and the E266 dispatcher without the E264 retry, run

```sh
/usr/bin/python3 -IB "$OP/overlay.py" restore --epoch230-emitted "${E230_EMIT:?}" --with-229 --epoch266-base "${PRE_266:?}"
```

For E230, E229 and E264 without the additional E266 dispatcher, run

```sh
/usr/bin/python3 -IB "$OP/overlay.py" restore --epoch230-emitted "${E230_EMIT:?}" --with-229 --epoch229-emitted "${E229_EMIT:?}"
```

For E230 and E229 only, run

```sh
/usr/bin/python3 -IB "$OP/overlay.py" restore --epoch230-emitted "${E230_EMIT:?}" --with-229
```

For E230 alone, BUILD equals E230_EMIT. Run

```sh
/usr/bin/python3 -IB "$OP/overlay.py" restore --epoch230-emitted "${E230_EMIT:?}"
```

The restoration copies all five private sources to literal sibling files
ending in `_retained230_99698428.rs`, restores the canonical bytes from
`54949a8a` and adds `$OP/source-relocations.json`. Commit those eleven paths
as RESTORED. Verify that the final diff against the clean generator base
contains only additions, then run the following audit. It re-renders the
real E230 profile, checks the private parentage, verifies all 836 old control
paths and 77 reader inputs, and reports the expected compiler maps and tests.

```sh
sudo -n /usr/bin/python3 -IB "$OP/overlay.py" audit --restored "${RESTORED:?}"
```

Publish only after the local audit succeeds. Preserve ancestry and verify the
remote contains RESTORED and the original control paths remain unchanged.
Use the same restored revision for deployment and the dispatch release.
Use BUILD for all three compilers. Use the shared owner's reviewed admission
sequence, retaining every prior command option, dependency, test and ignored
selector, with the new collector entry `main_retained230_next.rs`. The
additional selectors live in `control-selectors.json` and any coupled selector
files listed in the relocation receipt. Each needs its own exact passing
output. Review `review_production.configure(tree, revision, published)` in
the BUILD checkout. Its arguments are the BUILD directory, BUILD commit and
RESTORED commit. It returns the file projections, expected per-dependency
maps and methods to verify actual acceptances. For the joint operator, see
`../epoch229_230_joint_controls_v1008/README.md`.

| Included routes | Native, collector and fleet source counts | Individually selected tests | Native registry |
| --- | --- | --- | --- |
| E230 and E229 | 317 / 137 / 690 | 148 / 300 / 57 | 109 |
| E230, E229 and E264 | 319 / 138 / 692 | 153 / 304 / 58 | 114 |
| E230, E229 and E266 dispatch | 318 / 137 / 691 | 149 / 300 / 57 | 110 |
| E230, E229, E264 and E266 dispatch | 320 / 138 / 693 | 154 / 304 / 58 | 115 |

E264 adds five native, four collector and one fleet test. Two native tests,
one collector test and the fleet test require explicit ignored-test runs.
The E266 dispatcher adds one nonignored native selector and one actor
input to each native and fleet dependency map containing the verifier
registry. Those same maps must retain the original worker and collector
actor. All other dependency maps retain their previous inputs. Verify the
E266 dispatcher transition separately before admitting owners that the
original dispatcher cannot recognize. The build grants no installation
or activation authority.

## Runtime and build boundary

Before the ignored fixture tests, prepare the immutable runtime and assets
from a fresh clean checkout of RESTORED. Use the three actual profile files
from PROFILE_STAGE. The following operator only emits plans. Check both
plan references against its returned hashes and run its exact Rust sealer
commands in order, first runtime and then assets.

```sh
sudo -n /usr/bin/python3 -IB "$OP/prepare_deployment.py" --revision "${RESTORED:?}" --profile-dir "${PROFILE_STAGE:?}" --stage "${DEPLOY_STAGE:?}"
```

All coordinated scopes must have their own authentic runtime fixtures before
the corresponding ignored tests. Require all three genuine compiler PID 1
successes, physical drains and accepted receipts. Only after those conditions
hold, run the following from the same RESTORED checkout.

```sh
sudo -n /usr/bin/python3 -IB "$OP/finish_controls.py" --revision "${RESTORED:?}" --roster "${NATIVE_ACCEPTANCE:?}" --collector "${COLLECTOR_ACCEPTANCE:?}" --fleet "${FLEET_ACCEPTANCE:?}" --verification-stage "${VERIFY_STAGE:?}"
```

This operation checks the actual build artifacts and source maps, writes a
release, seals the verifier, links its idle handlers and tests the startup
scope. It emits a guarded launch command tied to that release. The command
must pass the fresh focused quote and a locked full fit including active
owners and mounts. The launcher reopens the writable slot index, checks
its digest, retains the original guard and proves the real worker before
registration. The terminal watcher dispatches verification on success only.
An installed handler, registration or replay terminal does not grant full
PoH or strict overlap credit. Require the actual completion and verified
drain. The source work itself performs no publication or resource operation.
