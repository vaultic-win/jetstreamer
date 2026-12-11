# Epoch 227 retained 98249569 guard preparation

The new exact route is `horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service`, with compiled replay ROOT `/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1`. It accepts only the corresponding `horizon227-checkpoint-98249569-retained-{production,startup-fixture}-v1/guard-receipts` locations. Historical scope branches remain unchanged.

This is **uncompiled preparation**, not a resource reservation or production profile. The candidate uses the predecessor's 112 GiB noswap scratch mount, with a trip threshold 64 MiB below that mount capacity. The 10,215,888,051-byte parent bootstrap copy is inside that scratch allocation. Candidate HOME allocation is 16 GiB of archive space plus the predecessor's 80 MiB metadata allowance, increased from 10 GiB for the larger 32,214-position replay. These caps are not a measured sufficiency claim. The final envelope still requires root's reviewed footprint/profile and a fresh full fit. Producer memory and CPU placement are deliberately absent from the candidate metadata. If root changes the chosen storage caps, update the exact Rust constants and metadata together before qualification; no generic capacity escape is introduced.

The guard itself preserves the existing production checks: actual unit/IID/main PID and start identity, unique mount IDs and birth times, separate tmpfs/output devices, executable noswap scratch with exact size and inode count, exact HOME backing identity, both storage caps, one producer and the unrenewable startup deadline. The production route and the short parent-owned namespace fixture are separate. The generic namespace guard does not require this production guard binary. Neither fixture proves a cold Bank witness or replay correctness.

The two new Rust tests invoke the production `validate_plan` predicate. They require the exact route/root and both receipt paths, and reject foreign predecessor identities, unit/IID/root/filesystem/receipt drift, HOME and scratch-cap drift, VMA drift, missing startup scope, zero start ticks/systemd time, and a startup duration beyond 120 seconds. Run the retained predecessor test, both new selectors, and the full guard test suite. No Rust test has been run during source preparation.

`method-donor.json` binds the actual accepted 98241655 guard `d77c3dd1...`, its admission and launch, both compiler vectors, six pinned rlibs and the compiler digest. `prepare.py` only renders metadata. It preserves every compiler argument except the isolated checkout source pathname and intended output path. The two feature cfgs remain `epoch227-split-layout-check` and `epoch227-split-periodic-guard`; it does not switch to all features or Cargo defaults. All five local Rust modules are hashed, including unchanged helper sources.

After root has published the coordinated source, use a clean checkout at that exact published revision. Root computes the actual `candidate-envelope.json` SHA from that committed checkout, then renders the recipe into a new stage:

```sh
sudo -n /usr/bin/python3 -IB PUBLISHED_CHECKOUT/scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_guard/prepare.py --checkout PUBLISHED_CHECKOUT --revision PUBLISHED_REVISION --candidate-envelope-sha256 ACTUAL_ENVELOPE_SHA --stage NEW_STAGE
```

The emitted recipe contains exact two compiler argv arrays, three exact test argv arrays and the full test argv array. It proposes compiler CPUs 28–29 plus physical siblings 92–93, 4 GiB RAM without swap, 512 MiB private tmpfs included in RAM, 128 MiB incremental ext4 evidence and 180 seconds maximum. This proposal is not an admission. Root must bind a current qualified native release, complete-owner/guard/held-RAM fitter, current source containment and actual service properties, then seal/admit the payload through the currently qualified bounded compiler lifecycle. The historical donor's old CPU12, cadence and fitter must not be reused.

Only actual compiler success, selected/full test output, unchanged source/dependency hashes and PID1/cgroup drain may produce a new guard acceptance. The later startup fixture/profile must consume that exact acceptance and binary digest. No fake acceptance, fixture result, CPU availability or parent/Bank outcome is supplied here.

Metadata checks (no compiler/census/service/image/payload access):

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_guard/test_prepare.py
```

The four tests validate actual immutable donor metadata/dependency hashes, exact vector transformations, invalid checkout paths, and candidate-cap/non-authority mutations. Rustfmt parser checks and `git diff --check` were also run; these are not Rust compilation.
