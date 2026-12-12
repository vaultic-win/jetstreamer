# Epoch 212 production review through 91,677,935

The accepted Rust helper and workerless kernel proof are complete. Their original four JSON files stay untouched. Reproduction verifies all 1,846 earlier guard samples, the final exhausted guard invocation after producer success, and the accepted compiler and kernel receipts. Only the whole-tree cap and total placement cost change. The historical peak of 63,642,398,720 bytes extrapolates to 75,984,450,021 bytes for 42,394 positions. A 128 GiB guarded cap, separate 10 GiB sampling allowance and 128 MiB evidence cost total 148,310,589,440 bytes. A prior 19-second sampling gap and 8,517,197,824-byte largest observed growth are recorded. This is an observed guard budget. The filesystem has no per-tree quota.

Production retains the four input inodes and requires zero new transfer. The producer uses CPUs 20–23 and 144 GiB, the guard uses 24 and 1 GiB, and the terminal uses 25 and 2 GiB. The startup scope costs another 512 MiB. Exclude siblings 84–89. A 36,000-second wall limit covers replay. Fresh pricing retains actual owners, guard timers, current E227 projection and any held RAM mounts. All phases disable swap. None of these numbers reserves capacity.

## Sequence for the root coordinator

First confirm E231 strict collection completed and physically drained. Its 874-input review includes four files the new controls require. Preserve the two installed collectors and reader verbatim. Integrate the exact local E212 tip as an ancestor of the published branch. Retain this checkout at that tip. The new E212 collector has a dedicated crate root and two separate routing modules. It uses the same library, flags and other modules as the E229 fifth collector.

```sh
P=/home/ubuntu/.jetstreamer-private
W=$P/foundation212-91677935-production-v998-dec12
N=$W/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained
A=$P/queue-audit-20261210.vrXfEf6g
M=$A/controls-retained-v998-dec12-v1
V=/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1
REV=$(git -c safe.directory="$W" -C "$W" rev-parse HEAD)
sudo -n /usr/bin/python3 -IB "$N/test_controls.py"
sudo -n /usr/bin/python3 -IB "$N/review_production.py"
sudo -n /usr/bin/python3 -IB "$N/prepare_production_kits.py" --revision "$REV"
```

The three checks above read only Git, source files and earlier control metadata. They do not invoke any compiler. Once integrated, stage the restricted profile and plans into fresh directories.

```sh
sudo -n /usr/bin/python3 -IB "$N/derive_profile.py" --stage "$A/212-91677935-guarded-profile-v998"
sudo -n /usr/bin/python3 -IB "$N/prepare_deployment.py" --revision "$REV" --profile-dir "$A/212-91677935-guarded-profile-v998" --stage "$A/212-91677935-deployment-v998"
```

Review and execute the two exact sealer argument vectors printed by preparation, runtime first and assets second. The four selected tests using real fixture metadata require these canonical bytes. The profile digest is `30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1` and preflight digest is `9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe`.

```sh
sudo -n /usr/bin/python3 -IB "$N/prepare_production_kits.py" --revision "$REV" --stage "$M"
sudo -n /usr/bin/python3 -IB "$M/seal-kits.py"
```

Each compiler needs 20–21 and siblings 84–85 available, 6 GiB nonswappable RAM including a private 1 GiB temporary filesystem, and 128 MiB disk. Maximum durations are 180, 180 and 240 seconds. The selector union includes the 443, 257 and 74 tests that passed on the three donors and adds five native, eight collector and two fleet tests. The qualifier performs a fresh full fit per role, checks the actual service drain, and compares compiled inputs at each stage. It uses E231 release `b6f3856f`. A changed roster may require a newly reviewed donor before qualification. Use separate single-role commands in the same order if the reporting window is short.

```sh
sudo -n /usr/bin/python3 -IB "$M/qualify.py" native collector fleet
sudo -n /usr/bin/python3 -IB "$N/finish_controls.py" --revision "$REV" --roster "$V-native/accepted-build.json" --collector "$V-collector/accepted-build.json" --fleet "$V-fleet/accepted-build.json" --verification-stage "$A/212-91677935-verification-v998"
```

Only after those real acceptance receipts, the idle verifier installation and a startup check may the coordinator use the exact launch vector from `qualified-controls-handoff.json`. The controller quotes the current roster again. Preserve the original failed guard and the prior verified output. Require any outstanding automatic verifier to recognize the new E212 owner or to be fully drained before starting replay.

## Completion

A successful new terminal schedules private dispatch. The verifier uses CPUs 20–21, 5 GiB, 64 MiB evidence and 6,600 seconds after release of the replay cores. Dispatch and collection use CPU 25 and 1 GiB each sequentially. The reader must verify 42,394 positions with 37,000 blocks and 5,394 skips through the canonical terminal. The separate strict comparison covers 35,508 positions, 31,000 blocks and 4,508 skips ending at 91,671,049. Its raw cursor range is [92024232604, 92103290853). The prior warm cursor 92000597123 remains distinct. The full reader has 2,400 seconds, strict comparison 3,600 seconds. All six known ten-field checkpoints, raw boundaries, final invocation and actual physical drain are required. No normalized-history exception or publication authority is granted here.
