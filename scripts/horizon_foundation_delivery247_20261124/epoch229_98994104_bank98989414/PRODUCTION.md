# Epoch 229 private replay through 98,994,104

The measured fifth workerless namespace uses parent 011da09f and worker ffe83e7c. Its candidate profile has SHA-256 `8c5c3e88b76a1bc20c672c8ef265343cbb81d1719e22322c12baaea1b177b1c7`. Six immutable inputs, the expected worker-copy EACCES, producer/guard drain and image retirement bind the distinct bank98989414 runtime. The previous failed invocation `51beb8eb33db4d699cf02812eb2f79c1` retains its original paths. The fifth replay uses the same input range, the three authenticated checkpoint names and a separate output tree.

## Placement and closure

At 07:24:03 UTC on December 12, the E264 invocation `51bc42829c2a405aaee31939f6417dc9` closed with a failed terminal. Its terminal SHA-256 `47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26` binds registration `df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765`, producer and guard drain, and an inactive guard timer. The E229 launcher rechecks those units and requires a fresh full-roster fit on producer CPUs 0–3, guard 4 and terminal 5, including physical siblings 64–69. At 07:40 the E266 invocation took the disjoint 56–63 group. Use current owner records for E212, E227, E230, E231, E253, E256, E264, E266 and any other live commitments. Replay, compiler and verification admissions all use the same projection of the registered E227 controller. The installed helper SHA-256 is `9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae`. The sealed E266 admission records controller PID 2385053 on CPU 27 and binds the same producer launch. The helper checks the actual current controller and producer identities for each new admission.

The producer has 144 GiB of RAM, the guard 1 GiB, the terminal 2 GiB and the startup controller 512 MiB, all without swap. The 256 GiB whole tree includes trace files. Sampling adds 10 GiB and evidence 128 MiB, for 285,749,542,912 bytes of incremental disk at admission. The worker has a 9,000-second upper bound.

The terminal must reprove the five signed repairs at 98,979,572, 98,981,869, 98,984,299, 98,985,338 and 98,989,414. The fifth discriminator binds transaction 97 and the unchanged vote at 98,989,415, entry 231, transaction 342. It reconstructs the signed Bank 7NDLPp5zZ4He23UEmFYivFb5Ke5iYyzjJ9NNuxukjZGW and reproduces the failed Bank 7qTbT7kUJeJUKwVos7cpAy7tjfvRQWvTgjANga84MirX after reinserting exactly one Token leaf. Each full-PoH and strict successor check requires the same invocation, executable and Bank evidence. Full-PoH covers 15,636 positions, 14,500 blocks and 1,136 skips. Strict overlap covers 7,741 positions, 7,200 blocks and 541 skips and compares all ten checkpoint fields, raw cursor boundaries and decoded records.

## Qualification

Use a clean revision integrating this route, the E266 union and E230 controls on account-updates. Set W to that checkout, REV to its full commit and STAGE to a new private staging directory with an existing parent. The following commands are for the controlling operator.

```sh
OP=$W/scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989414
V=/var/lib/jetstreamer
RT=$V/horizon229-98994104-bank98989414-disk-v1
KITS=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-next-98994104/controls-fifth-dec12-v2
STEM=$V/horizon229-98989414-controls-fifth-dec12-v2
sudo -n /usr/bin/python3 -IB "$OP/test_controls.py"
sudo -n /usr/bin/python3 -IB "$OP/test_verification.py"
sudo -n /usr/bin/python3 -IB "$OP/test_worker_identity.py"
sudo -n /usr/bin/python3 -IB "$OP/stage_deployment.py" --revision "$REV" --stage "$STAGE"
```

Stage validates the committed source bytes and original evidence and prints separate plan digests. Set RUNTIME_PLAN_SHA and ASSETS_PLAN_SHA from that output. The Rust sealer installs the runtime followed by its assets.

```sh
SEALER=$V/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment
SEALER_SHA=2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n "$SEALER" "$STAGE/runtime/deployment-plan.json" --plan-sha256 "$RUNTIME_PLAN_SHA" --self-sha256 "$SEALER_SHA"
sudo -n "$SEALER" "$STAGE/assets/deployment-plan.json" --plan-sha256 "$ASSETS_PLAN_SHA" --self-sha256 "$SEALER_SHA"
sudo -n /usr/bin/python3 -IB "$OP/prepare_compiler_kits.py" "$W" "$REV"
sudo -n /usr/bin/python3 -IB "$KITS/seal-kits.py"
sudo -n /usr/bin/python3 -IB "$KITS/qualify.py" native collector fleet
```

The default census release is the qualified E266 native release `3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab`. If the host has since qualified a newer census release, pass `--census-release "$ACTIVE_NATIVE_RELEASE" "$ACTIVE_NATIVE_RELEASE_SHA"` to the preparer. To inspect only the inert compiler metadata, use `--dry-stage "$NEW_DIRECTORY"` and read the resulting review and prepared-kit manifest. Use the same checkout and revision for staging, qualification and later deployment.

All three compiler generations inherit the accepted E266 union at `858a99b973d3084c4d18d2eef6c37423a328cae6`. Their native, collector and fleet acceptance SHA-256 values are `ca9ec836828d7f82005ce5fccbd3ecee6e838f26c2e2185fd239e88f97407719`, `b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f` and `c39abfd64254cd984bc6e9c4ea73f576c929708c9ad06905f0007f89f7fc4775`. The preparer preserves the 3/5/3 command vectors, 34/56/34 dependency digests, each donor's source coverage and all E230 and E266 selectors. Each future qualified build must repeat its donor's passing tests, including the 104/214/46 additional exact tests, plus the fifth route's 7 native, 32 collector and 4 fleet selections. The full names and ignored flags appear in [control-selectors.json](prepared/control-selectors.json). Each compiled control needs its own successful fit, exact test output, artifact identity and PID 1 drain. The compiler proposals use CPUs 32–35 plus siblings 96–99, 6 GiB no-swap RAM and 128 MiB persistent storage. Their limits are 180, 180 and 240 seconds respectively. Coordinate these successive builds with the 230 placement and the host observation window. A reference to a current sealed deployment is required for each test that reads real fixtures.

```sh
sudo -n /usr/bin/python3 -IB "$OP/seal_dispatch.py" --revision "$REV" --roster "$STEM-native/accepted-build.json" --collector "$STEM-collector/accepted-build.json" --fleet "$STEM-fleet/accepted-build.json"
sudo -n /usr/bin/python3 -IB "$RT/launch.py" check "$DISPATCH_RELEASE_SHA"
sudo -n systemd-run --scope --quiet --unit=foundation229-98994104-bank98989414-disk-startup-v1.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB "$RT/launch.py" launch "$DISPATCH_RELEASE_SHA"
```

Use the actual DISPATCH_RELEASE_SHA from seal_dispatch. Launch performs a fresh roster, reconciles the registered 227 controller and the live six-core group under the cycle lock, ties the guard to the exact new invocation and publishes the first active guard receipt. With the live registration and watcher installed, capture protected progress and install the full-PoH dispatch before the watcher exits. Use a new VERIFY_STAGE and the digests returned by the preceding operations.

```sh
sudo -n /usr/bin/python3 -IB "$OP/prepare_verification.py" --revision "$REV" --registration-sha "$REGISTRATION_SHA" --producer-release-sha "$DISPATCH_RELEASE_SHA" --stage "$VERIFY_STAGE" --roster "$STEM-native/accepted-build.json" --collector "$STEM-collector/accepted-build.json" --fleet "$STEM-fleet/accepted-build.json"
sudo -n /usr/bin/python3 -IB "$OP/install_verification.py" "$VERIFICATION_PREPARED_SHA"
sudo -n /usr/bin/python3 -IB "$OP/first_progress.py" "$REGISTRATION_SHA"
```

Full-PoH on CPUs 0–1 uses 5 GiB and 64 MiB of evidence after producer drain. After genuine full-PoH completion and verified drain, run the distinct 6 GiB, 64 MiB strict verifier on CPUs 0–1 with its separate fresh fit.

```sh
sudo -n /usr/bin/python3 -IB "$OP/strict_prefix.py" launch "$DISPATCH_RELEASE_SHA"
# After the strict service exits
sudo -n /usr/bin/python3 -IB "$OP/strict_prefix.py" collect "$DISPATCH_RELEASE_SHA"
```

The successful private handoff requires the new terminal, full-PoH completion and verified drain, strict output and same-invocation drain. Canonical publication requires separate authorization.
