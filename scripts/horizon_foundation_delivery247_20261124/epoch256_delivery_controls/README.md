# E256 private native/fleet compiler kits

This directory prepares metadata and adapts the accepted E212 serial qualifier.
It does not implement publication, replay, verifier or cleanup behavior. The E256
source owner supplies the actual opt-in `publication256` implementation and two
source revisions. No compiler, `--describe`, sealer, fit, service, transfer, R2
request, credentials or live-owner probe is used during preparation.

The starting tree is `1ce451386798a2a0ff1b24641c917298f978985f`.
The build revision changes only the existing
`tools/singleton211-launch/src/native262/foundation_roster.rs` and adds
`foundation_roster/publication256.rs`. The published descendant restores the
canonical roster to its accepted E212 bytes and carries a byte-identical copy of
the modified build module at
`tools/singleton211-launch/src/native262/foundation_roster_delivery256.rs`.
The private build checkout remains at its build revision. Both native and fleet
compile that private canonical source; the copy is the public byte-equivalence
proof and does not substitute a compiler input path.

`review.py` checks this exact mapping, every accepted E212 native/fleet compiled
input and per-depfile expectation, all 77 reader input hashes, unchanged Cargo
resolution files and every pre-existing tracked path outside the single module.
It rejects hidden include macros or extra submodules in `publication256.rs`.
The new file is the sole added compiled path, giving expected native/fleet unions
of 307 and 680 paths from accepted counts 306 and 679. Actual depfiles must prove
those exact maps; predicted counts are not build evidence.

The exact donor is:

- Native release `horizon212-91677935-controls-retained-v998-dec12-v1-native/native-roster-release.json`,
  SHA-256 `4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111`.
- Native acceptance `b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f`.
- Fleet acceptance `0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d`.
- Fleet's native registry `a64c3c450c953888225d8efed200b9dc4d677355feff148710ab556bb4a4d7f1`,
  containing 78 exact native selectors.

Both roles retain their three actual compiler command vectors, 34 dependency
hashes, compiler hash, feature/environment arguments, complete donor suites,
ignored cases and explicit tests. Native retains all 117 additional selectors;
fleet retains all 51. Native appends exactly these ten **nonignored** selectors
under `native262::foundation_roster::publication256::tests::`:

`exact_sync`, `exact_reader`, `committed_only`, `correct_sample`, `publisher_only`,
`missing_only`, `exact_capacity`, `matched_playback`, `whole_readback`, `current_build`.

Fleet adds no selected test. Its prerequisite registry becomes 88 entries and
binds the actual new native acceptance, release, invocation and clean drain.
The qualifier requires individual successful test output for every selector and
the unchanged donor suite successes before accepting either artifact.

The borrowed admission retains full fitter
`e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8`,
the exact absent-controller projector
`2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994`,
and the existing cycle lock. Candidate execution CPUs are 0–3; the fitter
accounts for sibling CPUs 64–67 and every actual owner. Each role gets 6 GiB
no-swap RAM (including its 1 GiB private tmpfs), 128 MiB persistent output growth,
and a hard maximum of 180 seconds for native or 240 seconds for fleet. These are
serial phases with separate fresh fits and actual PID 1 success/drain evidence.
They are not reservations. Root must coordinate with E264 before starting either.

After the real source and this additive preparer are integrated, root can render
the inert kit metadata with the following command. Substitute the actual clean
private checkout, build revision and restored published revision; placeholders
cannot pass validation. The output directory must not already exist.

```sh
sudo -n /usr/bin/python3 -IB /ABSOLUTE/PATH/TO/epoch256_delivery_controls/prepare.py \
  --build-tree /ABSOLUTE/PRIVATE/BUILD/CHECKOUT \
  --build-revision ACTUAL_40_HEX_BUILD_REVISION \
  --published-revision ACTUAL_40_HEX_RESTORED_REVISION \
  --stage /home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-controls-v1002-dec12-v1
```

This writes only inert `admit.py`, `build.py`, `sources.json`, unchanged projector,
deployment-plan JSON, `prepared-kits.json`, review metadata and adapted
`seal-kits.py`/`qualify.py`. It never imports or runs a generated operational script.
Final sources and hashes cannot be generated before actual source integration.
The fixed proposed destinations are
`/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-{native,fleet}`.

Root separately publishes/fetches the exact sources, reviews and seals metadata,
then runs the generated `qualify.py native fleet` when the E229 cores are actually
clear and a fresh roster fit passes. The gate rechecks current remote-tracking
containment, restored canonical control bytes, private source bytes and the
published preparer source hashes before each role and again before acceptance.
It records no replay/publication authority. Existing E212/E230 controls, reader
artifacts and earlier handoffs are preserved.

Offline validation uses 14 metadata tests. It parses generated scripts and tests
real donor metadata, exact inherited vectors/selectors, placement, restored-tip
and per-depfile mutations, registry chaining, missing source refusal and the
unchanged absent-controller projection. No generated operational script is imported
or invoked, and the native tests remain unexecuted until root admission.
