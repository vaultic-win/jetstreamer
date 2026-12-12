# E229 six-CPU admission and verification

Use the published descendant of the restored commit `e81bf57d79cf37e8c6c09ccb665a11be9e243d41` containing these operator files. The build revision is `af822499d0b938a3631be6de889aa9202b0f2d95`. Its native and fleet modules include the V3 verifier. The original runtime, V2 launcher and both existing releases stay under their original custody.

The following commands are for the primary operator. No command here creates an automatic schedule. The offline regression reads the original control receipts and Git blobs. Its prospective build receipts are synthetic. Only actual accepted builds and PID 1 success records can produce a new release.

```bash
BASE=scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675
OP=${BASE}_operator_v3
KIT=/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3
LAUNCH=/var/lib/jetstreamer/horizon229-98994104-bank98989675-operator-dec12-v2/launch.py
sudo -n /usr/bin/python3 -IB "$OP/test_joint.py" -v
```

After all three builds pass and drain, use the same published operator revision throughout. The wrapper checks previous release `dec4baee`, both seals, every accepted test and source, all eight new mappings, the eight restored original paths, five previous copies and previous fleet memory correction.

```bash
controls=(--revision "$PUBLISHED_OPERATOR_REVISION"
          --roster "$KIT-native/accepted-build.json"
          --collector "$KIT-collector/accepted-build.json"
          --fleet "$KIT-fleet/accepted-build.json")
sudo -n /usr/bin/python3 -IB "$OP/seal_dispatch.py" "${controls[@]}"
```

Use the printed reference digest as RELEASE. After coordinating the active E230 and E266 verification handoffs, run the existing launcher's metadata check. A production launch requires its own fresh quote and locked resource fit.

```bash
sudo -n /usr/bin/python3 -IB "$LAUNCH" check "$RELEASE"
sudo -n systemd-run --scope --quiet --unit=foundation229-98994104-bank98989675-disk-startup-v1.scope \
  --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
  /usr/bin/python3 -IB "$LAUNCH" launch "$RELEASE"
```

Once the exact producer and terminal watcher have registered, use that registration digest and a fresh absolute staging path. The verification preparer rechecks the release, validates the reader plan and seals only the original unused verification state. The existing installer validates the current watcher and takes a fresh fit before attaching the terminal success trigger. Pass the preparer's returned digest as PREPARED.

```bash
sudo -n /usr/bin/python3 -IB "$OP/prepare_verification.py" "${controls[@]}" \
  --producer-release-sha "$RELEASE" --registration-sha "$REGISTRATION" --stage "$STAGE"
sudo -n /usr/bin/python3 -IB "$BASE/install_verification.py" "$PREPARED"
```

Only successful terminal closure permits the existing independent full PoH lifecycle. The strict prefix comparison still requires both genuine closures and separate admission through the original `strict_prefix.py`. None of these steps grants publication authority.
