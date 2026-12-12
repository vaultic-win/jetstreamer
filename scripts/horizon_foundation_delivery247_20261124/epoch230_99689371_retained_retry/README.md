# Epoch 230 resource retry at 99,689,371

Invocation `1d77cf51874f4131bfee8d78491abc84` drained after its guard measured 206,803,169,280 workspace bytes against 206,158,430,208 allowed. The terminal checksum is `baa8bf9f5257946f9f4b8045a317ce50c087a045949b3801335a10eeab5d4e0a`. The frozen 99,665,644 bootstrap, the verified 99,681,184 seam and the 99,689,371 endpoint retain the prior source and strict PoH contract. The resource retry replays 23,727 positions, including 15,540 positions of exact overlap and 8,187 subsequent positions. The expected totals are 22,500 blocks and 1,227 skipped slots. The checkpoint at 99,681,184 proves the seam. Starting a shorter run there requires separate snapshot custody, a qualified cold Bank restore, a new CAR slice and write-cursor/overlap qualification.

At slot 99,666,381 the closest retained guard measurement was 59,288,313,856 bytes. At the stop the latest recorded slot was 99,684,030. Linear extrapolation over those 17,649 positions gives 234.18 GiB at the endpoint. The retry uses a 288 GiB physical-tree guard, 10 GiB sampling allowance and 128 MiB evidence, totaling 320,109,281,280 bytes in the admission calculation. The stop sample reported 1,991,749,115,904 bytes free. Fresh native fit must price this attempt and the actual running roster at dispatch. The producer uses 144 GiB, and combined admission is 147.5 GiB. The existing 212 allocation has priority.

The old producer, verifier, archive, guard evidence and state stay under their original paths. The new producer writes `qualification-230-99689371-retained-v2/output/epoch-230-slots-99665645-99689371.jet`. The original attempted archive and verified predecessor never become the new write destination.

## Operator sequence

Use a checkout containing this source. Run the staging scripts with Python assertions enabled. The standing controller supplies each fresh admission. `V` below is `/var/lib/jetstreamer`, `W` is the qualified checkout, `D` is this source directory and `A` is a new, absolute staging directory outside the workspace. Do not previously populate the named staging subdirectories.

1. After source publication, prepare the isolated 3 GiB workerless fixture on CPU 32 with guard CPU 46. Use the pinned source compiler `9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be` and the 212-aware native roster `9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df`.

   ```sh
   sudo -n /usr/bin/python3 -IB "$D/prepare_namespace.py" 9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be "$V/horizon212-91671049-controls-dec12-v3-native/native-roster-release.json" 9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df "$A/fixture" --seal
   sudo -n /usr/bin/python3 -IB "$V/horizon230-99689371-retained-workerless-dec12-v2/fixture.py" qualify
   ```

2. Set `DRAIN` to the SHA-256 of that fixture's `verified-drain.json`. Render the v2 profile, preflight and extent. The pinning tool reproduces all three files from the actual fixture receipts before filling the deployment, native roster, fleet and collector pins. Commit the resulting bindings, publish them to the shared branch and set `REV` to the final source commit.

   ```sh
   sudo -n /usr/bin/python3 -IB "$D/render_profile.py" "$DRAIN" "$A/metadata"
   sudo -n /usr/bin/python3 -IB "$D/pin_controls.py" "$DRAIN" "$A/metadata" --apply
   ```

3. Prepare runtime and asset seals. Run the two exact Rust sealer argument vectors emitted in `prepared.json`, in their emitted order. The three-control preparer inherits the verified 212 compiler recipes and their tests and adds the six exact v2 selectors listed in `seal_dispatch.py`. Compile and qualify only under the site controller's fresh roster, after the 212 allocation. The three builds target CPUs 32–35 and each charges 6 GiB RAM, 1 GiB tmpfs and 128 MiB evidence.

   ```sh
   sudo -n /usr/bin/python3 -IB "$D/prepare_deployment.py" --revision "$REV" --profile-dir "$A/metadata" --stage "$A/deployment"
   sudo -n /usr/bin/python3 -IB "$D/prepare_compiler_kits.py" "$W" "$REV" controls-retry288-dec12-v2
   C=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-next-99689371/controls-retry288-dec12-v2
   sudo -n /usr/bin/python3 -IB "$C/seal-kits.py"
   sudo -n /usr/bin/python3 -IB "$C/qualify.py" native collector fleet
   ```

4. Bind the new verifier dispatch/collect units and the actual three build receipts, then use the exact scope command emitted by `finish_controls.py` when fresh admission passes. The six replay CPUs are 32–37, guard CPU 46, and terminal CPU 47. The roster selector is `--retained230-99689371-retry-disk-quote`. Terminal selector `monitor-hourly230-99689371-retry-retained-disk-terminal` binds the new invocation. Independent verification invokes `check-retained230-99689371-retry-poh-terminal`, `check-retained230-99689371-retry-poh-transcript`, `compare-retained230-99689371-retry-strict-overlap` and `check-retained230-99689371-retry-full-overlap-completion`.

   ```sh
   B="$V/horizon230-99689371-controls-retry288-dec12-v2"
   sudo -n /usr/bin/python3 -IB "$D/finish_controls.py" --revision "$REV" --roster "$B-native/accepted-build.json" --collector "$B-collector/accepted-build.json" --fleet "$B-fleet/accepted-build.json" --verification-stage "$A/verification"
   ```

The verified terminal and independent PoH/strict-overlap completion live under the v2 runtime and private verification directories. Downstream successor preparations need their exact v2 terminal and verifier bindings before dispatch.
