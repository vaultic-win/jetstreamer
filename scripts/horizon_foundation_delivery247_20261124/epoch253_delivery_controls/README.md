# Epoch 253 delivery control qualification

This prepares an offline Rust helper and the paired native roster and fleet reader. A build acceptance grants no publication permission. The native entry point separately checks the closed local cohort, credentials through an isolated pipe, real inventory, write permission, locks, Git and actual resources. Keep E256 out of the E253 delivery window.

## Source lineage

Publish the current descendant of `555d1b661570cb773ce16be5d45c8c95a5d638ee` containing this directory and the original helper commit `c796cf62ebce5b84519b6a598e8785d14d1bf57c` together with the current shared tip. Keep those commits in the ancestry. Publish only the final restored head. The private build checkout must stay clean at `07acf786e60b46e32edc11dde81a2fd270dcbd55`. The five restored paths, their historical copies, the new alias, 726 predecessor inputs, 77 current reader inputs and 28 conservative reader paths are verified separately. The credential-bearing operator needs an approved SSH agent available to the isolated Git checks under UID 1000.

## Offline check

```sh
W=/home/ubuntu/.jetstreamer-private
KS=$W/foundation253-kits-v1017-dec12/scripts/horizon_foundation_delivery247_20261124/epoch253_delivery_controls
B=$W/queue-audit-20261210.vrXfEf6g/253-delivery-v1017-dec12-v1
sudo -n /usr/bin/python3 -IB "$KS/test_prepare.py" -v
sudo -n /usr/bin/python3 -IB "$KS/prepare.py" review
```

These commands read pinned controls and local Git objects and keep the prospective files in memory. They do not import any generated build script. The aggregate SHA-256 is `fb761d296d86f71de45a112b41da437803803a7b3a4c680d1663ef5f48fda82d`. The prepared descriptor SHA-256 is `2032268eb7cfec832fd7eac6c34763462e595ef64802651aa758fadc417ade14` and joint review SHA-256 is `35bda1a7b5dfb0f1fda53e4ab2293db738cb3fd095cc5f83319379b1c9a6e6ea`.

## Root qualification

Once source is published, the local origin pointer agrees with the remote, and the root operator has released the corresponding step, run the commands below in order.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$KS/prepare.py" prepare fb761d296d86f71de45a112b41da437803803a7b3a4c680d1663ef5f48fda82d
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$B/seal-kits.py"
sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB "$B/qualify.py" helper native fleet
```

The last command can be split into three calls with a single role when the observation window requires it. Every role needs a separate fresh full fit and the preceding role's real PID 1 drain. Never rerun an admitted role blindly. Preserve failures for reviewed recovery. CPUs 48–51 exclude SMT siblings 112–115. Each build gets 6 GiB with swap disabled, including 1 GiB private tmpfs. Helper, native and fleet respectively use 512, 128 and 128 MiB persistent and 180, 180 and 240 seconds maximum. The inherited live fitter, controller projection and full owner checks are retained.

* The helper binds two compiler vectors, nine dependencies and three sources, plus all 14 exact tests. The deployed acceptance at `/var/lib/jetstreamer/horizon253-r2-write-preflight-dec12-v1/accepted-build.json` retains the compiler acceptance, deployment and actual drain. The first qualification never transfers credentials or contacts object storage.
* The paired controls each retain three vectors and 34 dependencies. Native needs 324 actual compiled paths, all 166 retained selectors and 16 new ones. Fleet needs 697 paths and all 62 retained selectors. Its native prerequisite separately binds all 143 native registry tests. Qualification rechecks the exact per-depfile maps, PID 1 successes and current remote source closure.
* The native release and fleet acceptance below are the only intended paired outputs. Use their observed digests. A completed local handoff is a separate requirement.

## Separately authorized delivery

```sh
V=/var/lib/jetstreamer
N=$V/horizon253-delivery-controls-v1017-dec12-v1-native
F=$V/horizon253-delivery-controls-v1017-dec12-v1-fleet
P=$W/foundation253-delivery-v1017-restored-dec12/scripts/horizon_foundation_delivery247_20261124/epoch253_delivery
sudo -n --preserve-env=SSH_AUTH_SOCK "$N/output/horizon-native262-foundation-roster" --delivery253-check "$N/native-roster-release.json" "$RELEASE_SHA" "$F/accepted-build.json" "$FLEET_SHA" 6b63f4c2522a306acfd54308f99fb9baed66d7b4d9ee5be5fefc6b8065cd3eb3
/usr/bin/python3 -IB "$P/submit.py" launch "$RELEASE_SHA" "$FLEET_SHA" "$HANDOFF_SHA" "$DEPLOYED_HELPER_ACCEPTANCE_SHA"
sudo -n --preserve-env=SSH_AUTH_SOCK "$N/output/horizon-native262-foundation-roster" --delivery253-collect "$LAUNCH_SHA"
```

Run the middle command only as the approved original operator with its existing credentials and genuine SHA-256 values. Never put secret values into arguments, logs, manager properties or files. The helper makes no part uploads or completion request. A lost create response may leave an unknown upload ID. Stop on ambiguity. Only the original durable own-ID journal and a separate reviewed authorization permit the `abort-own` operation. Never create a second probe or abort another owner's upload.

The ordinary Rust sync has a separate 32 GiB no-swap limit, 1 GiB evidence allowance and 86,400-second limit. Its own local PoH, playback, fresh authenticated remote readback and successful terminal drain are required. There is no payload retirement step.
