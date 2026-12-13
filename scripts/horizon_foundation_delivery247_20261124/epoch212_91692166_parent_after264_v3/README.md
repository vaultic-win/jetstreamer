# Epoch 212 parent through slot 91,692,166 with the active epoch 264 roster

The upgrade interrupted the v1 compiler. The restarted invocation also failed. Retain both attempts and all original files. The v2 cache was copied under v1035 and its compiler was sealed but never started. Keep the v2 service idle. The v3 compiler uses this same copy under the cycle lock.

Reuse requires the original donor and v2 copy identity and UUID, unchanged custody, PID 1 success, absent v2 compiler and readback scopes, no v2 admission markers, no consumers and a clean unmounted filesystem. The failed v1 target and original writer remain excluded.

The ten control digests below cover native, collector, fleet, release, three corresponding drains, plan, handoff and registration. The current routine completion from v1036 or later must show the registered E264 producer as the only active replay, preserve the five interrupted attempts and bind the exact accepted generation. A new control generation or changed owner requires requalification.

The 26 Rust selectors include seven explicit ignored tests. The fourth corrected lookup excludes 91,686,820 only within this 56,625-position scope.

## Prepare and seal

Use the detached source checkout after remote containment. Set REPORT and REPORT_SHA to the actual current completion path and SHA-256 before each fit. The metadata tests use historical JSONs, Git source and a simulated report. The production commands require actual evidence.

```sh
W=/home/ubuntu/.jetstreamer-private
ROOT="$W/foundation212-parent-after264-v1036-dec13"
REV=$(git -C "$ROOT" rev-parse HEAD)
OPS="$ROOT/scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3"
V=/var/lib/jetstreamer
CLOSE="$V/horizon212-91692166-retained-source-close-dec13-v2"
RELEASE="$V/horizon264-114156709-membership-controls-dec13-v3-native/native-roster-release.json"
WRITER="$V/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json"
CUSTODY="$V/horizon212-91692166-cargo-clone-dec13-v2/custody.json"
KIT="$V/horizon212-91692166-parent-build-dec13-v3"
CONTROL="$KIT/controls"
STAGE="$W/epoch212-91692166-parent-stage-dec13-v3"
sudo -n /usr/bin/python3 -IB "$OPS/test_metadata.py" -v
sudo -n /usr/bin/python3 -IB "$OPS/test_retry.py" -v
sudo -n /usr/bin/python3 -IB "$OPS/test_after264.py" -v
sudo -n /usr/bin/python3 -IB "$OPS/prepare.py" --revision "$REV" \
  --native-release "$RELEASE" d2085f883a7ff7e1a43b0da110c2dae917a970c8df8c407ed3553a26d46e386f \
  --controls264 \
    71e9ec5e5a2c412860201a789e09621f9590663bc9b0ff52ce992c5f799b2ec5 \
    6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35 \
    34aec553a4ec614ba754c7e49a2e7750b9e7d40b6ea9aad2ca582566ee912cdf \
    d2085f883a7ff7e1a43b0da110c2dae917a970c8df8c407ed3553a26d46e386f \
    aefbd82e976e331e7b512a3381a8fc3663d1b4c9a50f6895c7cc65f58bb05d07 \
    cc82865cbba91d0fd52b2b4f7a674804d08bdcb59d1618c478256c65d898f0b8 \
    d55bd15b5c585ed7219529ba0a32da76673bca4182450cf00f37906ded6281a6 \
    39c210c6b64f2684e50e051e2abb05c0b1439376b8cdefaacc70eed8b9839c82 \
    24ae7b88a937feb746c1226a723f74ad866e4144935c4d818d94b8ef1f3acdac \
    0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536 \
  --report-completion "$REPORT" "$REPORT_SHA" \
  --donor-drain "$WRITER" ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07 \
  --released-custody "$CUSTODY" 7254253f3ccf183995d804f1b82b114d747a2288c2c0af4825dce4cc73fe7d1b \
  --source "$CLOSE/output/source-candidate.json" 4f18d832821d0f57cb30f334b89fa79ba45caba987ecb78db1fcba9d98ebdf8e \
  --stage "$STAGE" --seal
```

## Compile and independently verify

Allow more than 1,380 seconds before the next report. Both placements require CPUs 20 and 21 with siblings 84 and 85 free. The 28 GiB no-swap compiler includes 8 GiB private tmpfs, up to 1,200 seconds, remaining image allocation and 256 MiB evidence. These unregistered phases must stay clear of other census-dependent handoffs.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/launch.py" run "$REPORT" "$REPORT_SHA"
```

Require actual PID1 success and physical compiler drain first. The readback needs more than 180 seconds, 1 GiB RAM and 256 MiB disk.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation212-91692166-parent-readback-v3.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- \
  /usr/bin/python3 -IB "$CONTROL/verify-drain.py" "$REPORT" "$REPORT_SHA"
```

After the readback scope drains, set DRAIN_SHA to the actual verified-drain.json SHA-256. Confirm that exact receipt.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/verify-drain.py" "$DRAIN_SHA"
```

Real namespace denial, guarded worker-copy execution on EOF, production controls, replay, full PoH and strict prefix comparison remain independent requirements.
