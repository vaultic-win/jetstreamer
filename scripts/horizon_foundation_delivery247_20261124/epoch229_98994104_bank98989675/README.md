# Sixth E229 private replay

This directory contains the second source generator for the joint E230 and E229 build. Only the final operator may perform the actions below. Both E229 namespace fixtures have completed. They do not grant replay admission.

## Inputs and limits

* The verified parent is `e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27` from invocation `b658b0b49d884a6285baabaec5b52130`. The worker is `ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f`. The compiled namespace helper passed 14 tests. The denial and guarded copy receipts are bound below.
* The first fixture required actual EACCES and no worker. The second required six protected inputs, a distinct executable copy, a guard sample, UID 1000 with privileges dropped, zero request bytes and clean EOF. The original candidate remains immutable. The production profile selects a placement while retaining false admission, causal completion, strict comparison and publication flags.
* Reuse all six inputs, bootstrap Bank and independent prior closure. Replay 98,978,469 through 98,994,104 over 15,636 positions with 14,500 blocks and 1,136 skips. Require all six causal checks. Check the original signed Token transaction 469 at slot 98,989,675 and vote at slot 98,989,676, entry 3 transaction 0. Check all ten checkpoint fields at 98,986,209 and compare the full 7,741-position prefix with 7,200 blocks and 541 skips. No cursor translation or normalized history acceptance is granted.
* `projection.json` uses closed invocation c5853b1f and observations 997–999. Its highest tree estimate is 227,698,253,545 bytes and projected wall time is 7,972.10 seconds. The candidate uses a 256 GiB tree plus 10 GiB sampling and 128 MiB receipts, totaling 285,749,542,912 bytes. No reclaim credit is included. The failed replay reached its 144 GiB memory allowance. The candidate allows producer 192 GiB, guard 1 GiB, terminal 2 GiB and startup 512 MiB, totaling 209,916,526,592 bytes. Runtime limit is 9,000 seconds. Producer CPUs 0–5, guard 6 and terminal 7 require exclusive physical cores including siblings 64–71. Keep the exact tested environment with four replay threads. No fit or reservation is implied.

## Generate on the joint checkout

Merge this source with ancestry intact. Work in a clean disposable checkout descended from `60416b713c724c74f01073a4f4663970e3bb4cf0`, `89edde9223b8ed44ae03bbde8abeebc907d99fcf` and `54949a8a15f9fcee45e09a246a62f35916f10f15`. Render E230 first and commit its private changes. E230 must provide the three copied `*_retained230_next.rs` collector roots, its native and collector modules and the matched `source_gate.py`. Set E230_RENDER_COMMIT to this clean private revision.

```bash
DIR="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675"
DENIAL=97eb048b3a65e9a67b3fefcb6f404e3fba834b846635c511c7997ae99fb9c1ea
EOF_DRAIN=82358c3a2d38ad7a39389e88dbccff2df58476fb9f34799cf03f276d8d67f6ff
COPY=aff006ad8bbd4b61b6ef6d72a85ed120df71349f3979009f9d3c8d69b2751ea9
sudo -n /usr/bin/python3 -IB "$DIR/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$DIR/render.py" --base-revision "$E230_RENDER_COMMIT" --denial-sha "$DENIAL" --eof-sha "$EOF_DRAIN" --candidate-sha "$COPY"
sudo -n /usr/bin/python3 -IB "$DIR/render.py" --base-revision "$E230_RENDER_COMMIT" --denial-sha "$DENIAL" --eof-sha "$EOF_DRAIN" --candidate-sha "$COPY" --apply
```

The output comprises seven modified files and 23 additions. Verify the generated manifest in `prepared/sixth-render.json` and commit only that set. Use the joint private revision for all three builds. E230's restoration must then preserve those private bytes in literal `_retained230_99698428.rs` siblings for all five canonical paths including disk230.rs, restore the ordinary canonical files to 54949a8a, and retain the new modules, collector roots and generated operators. Publish the restored descendant as one head. Keep both revisions available to the source gates.

Expected profile SHA-256 is `a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455`, preflight `4c25f69f6504efada3ea42e97e851f96aab9af22ee5ec491824a53913e26a0f1`, and hourly collector `a888bea07022a72d446fb22a54cdb45898331d1dc983b6e8f36bb452914fa17a`.

## Stage, seal and qualify

Set DIR in the clean restored checkout at PUBLISHED. STAGE must be a new absolute directory under a trusted parent. Run these steps before ignored real-fixture tests.

```bash
STATE=/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1
SEALER=/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment
SELF=2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n /usr/bin/python3 -IB "$DIR/stage_deployment.py" --revision "$PUBLISHED" --stage "$STAGE"
sudo -n "$SEALER" "$STAGE/runtime/deployment-plan.json" --plan-sha256 "$RUNTIME_PLAN_SHA" --self-sha256 "$SELF"
sudo -n "$SEALER" "$STAGE/assets/deployment-plan.json" --plan-sha256 "$ASSETS_PLAN_SHA" --self-sha256 "$SELF"
```

Use the two actual returned plan digests in order. Preserve the E230 shared qualification recipes, donor test suites, flags, dependency maps and resource gates. Merge `prepared/control-selectors.json` into the shared manifest by exact selector and matching ignored flag. E229 requires 9 native, 37 collector and 4 fleet entries including 1, 6 and 1 ignored respectively. Run those ignored selectors explicitly and record each output in `additional_exact_tests` even when a suite covers the same test. The collector production and test entry is `main_retained230_next.rs`. Require all three real accepted builds, PID 1 successes and physical drains.

## Dispatch and independent checks

Set NATIVE, COLLECTOR and FLEET to the absolute accepted-build.json paths. RELEASE is the actual digest returned by seal_dispatch.py. Validate incumbent verifier coverage for the new E229 and E230 routes and preserve all prior receipts and protections. The launch takes a new roster and a locked fit.

```bash
sudo -n /usr/bin/python3 -IB "$DIR/seal_dispatch.py" --revision "$PUBLISHED" --roster "$NATIVE" --collector "$COLLECTOR" --fleet "$FLEET"
sudo -n /usr/bin/python3 -IB "$STATE/launch.py" check "$RELEASE"
sudo -n systemd-run --scope --quiet --unit=foundation229-98994104-bank98989675-disk-startup-v1.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB "$STATE/launch.py" launch "$RELEASE"
```

Use the real cadence-registration SHA for REGISTRATION while the exact terminal watcher remains active. VERIFY_STAGE must be a new absolute directory. The preparation seals the separate verifier bundle. Use the resulting prepared.json digest for PREPARED. Installation charges a sequential controller on CPU 7 after terminal success. Verification then requires a new fit on CPUs 0–1 after producer and guard closure. Check first progress only after two real advancing events.

```bash
sudo -n /usr/bin/python3 -IB "$DIR/prepare_verification.py" --revision "$PUBLISHED" --stage "$VERIFY_STAGE" --roster "$NATIVE" --collector "$COLLECTOR" --fleet "$FLEET" --registration-sha "$REGISTRATION" --producer-release-sha "$RELEASE"
sudo -n /usr/bin/python3 -IB "$DIR/install_verification.py" "$PREPARED"
sudo -n /usr/bin/python3 -IB "$DIR/first_progress.py" "$REGISTRATION"
```

Run strict comparison after true full independent proof and physical drain. Use the same RELEASE for both actions. Collect after the exact strict invocation exits and drains. These controls grant no publication authority.

```bash
sudo -n /usr/bin/python3 -IB "$DIR/strict_prefix.py" launch "$RELEASE"
sudo -n /usr/bin/python3 -IB "$DIR/strict_prefix.py" collect "$RELEASE"
```
