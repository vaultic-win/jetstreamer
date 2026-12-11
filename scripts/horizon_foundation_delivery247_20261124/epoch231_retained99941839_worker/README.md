# Retained epoch 231 worker qualification

This source package adapts the reviewed `epoch229_98985338_worker` compiler and custody lifecycle to the retained `99941839` worker. It does not admit a parent or replay. The existing Python admission/custody implementation is retained as the narrow lifecycle exception; candidate consensus behavior and the actual worker tests remain in Rust. `fit.live` is AST-identical to the donor. The auxiliary receiver and direct-receiver helpers are byte-identical.

The five exact offline Rust 1.51 Cargo commands are:

1. Run the predecessor `epoch231-retained-99934488` boundary test.
2. Build production `epoch231-retained-99941839` and immediately retain a separate immutable executable inode.
3. Run the candidate prefix-shrink debt/consensus/write-cursor test.
4. Run the candidate closed-range boundary test.
5. Run framed-I/O testing with `JETSTREAMER_WORKER_TEST_EXECUTABLE` explicitly naming the retained production inode; verify its identity/hash before and after.

Acceptance requires all four selected tests, including **two** occurrences of the range test from different feature commands. Cargo may create a different test companion; that is recorded honestly and does not replace the retained production worker. No epoch 229 runtime-library overlay, manifest replacement or lock replacement is applied. Source files are checked before and after the commands.

The proposed envelope is CPUs 30–31, with SMT siblings 94–95 excluded from other owners, 24 GiB noswap including an 8 GiB private build tmpfs, an additional 64 MiB handback RAM charge, 64 MiB persistent evidence, and a 1000-second compiler limit. Admission also requires a separate 180-second custody allowance before the next routine observation. These are proposals until root performs the fresh native fit; they reserve no resources.

The historical retained231 donor completed in 612.505 seconds. The predecessor feature graph adds work, so that timing does not qualify the new build. All donor source, toolchain, recipe and genuine drain hashes are bound. The manifest pins 285 exact source blobs (4,915,784 bytes), including the workspace and lock. `prepare.py --revision` accepts a future remotely contained revision only when its complete worker scope equals that manifest and its runtime subtree equals the reviewed tree. Operator source publication is checked separately, avoiding self-referential commit pins. Native compiled inputs must still equal current `origin/account-updates` at preparation, launch and custody.

Root commands after coordinated source publication and an actual accepted report, using full absolute paths:

```sh
sudo -n /usr/bin/python3 -IB /home/ubuntu/.jetstreamer-private/foundation231-retained99941839-worker-v2-dec11/scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_worker/prepare.py \
  --revision ACTUAL_PUBLISHED_FULL_REVISION \
  --native-release /var/lib/jetstreamer/horizon229-98985338-controls-native-build-dec11-v1/native-roster-release.json 79c8dbe6fdb642f2a68fcdd3442139b22ba865d801efa302312f538015ca222a \
  --report-completion ACTUAL_REPORT_COMPLETION_PATH ACTUAL_SHA256 \
  --stage FRESH_ABSOLUTE_METADATA_DIRECTORY --seal
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/controls/launch.py run
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/controls/finish.py finish
```

Preparation seals metadata only and never runs the compiler. Omitting `--seal` emits the deployment plan for review. Root must execute the launch only in its assigned admission window and call `finish` after actual PID1 success and complete cgroup drain. `finish` takes a new native custody fit, Rust-seals the output, unmounts the exact handback tmpfs, and publishes `worker-drain.json` binding the real production executable, four tests, command vector, stdio evidence and physical drain.

No compiler, native census, deployment sealing, runtime service or admission was performed while creating this source package. Future parent qualification must consume the actual source-validator output and this worker's actual digest; neither may be replaced by a placeholder or the predecessor artifact.

Metadata checks:

```sh
python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_worker/test_metadata.py
python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_worker/test_artifact_custody.py
```
