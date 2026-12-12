# Joint compiler metadata for E230, E229 and optional E264

These scripts prepare three compiler recipes from closed E266 evidence. The source-only tests build manifests in memory with synthetic future file hashes. They never run a compiler, inspect a live service or grant execution authority. Only the coordinating operator can run the subsequent phases.

## Revisions and evidence

1. Merge these files, the E230 and E229 generators, and any E264 generator before the first overlay. Keep each generator's required ancestry. Render and commit E230 first, E229 second and E264 last if its two genuine fixture receipts are available.
2. Keep a clean, detached private checkout at BUILD. Use the E230 overlay restore and audit in the other checkout. Pass the E230 emit revision and `--with-229`. For E264 also pass `--epoch229-emitted` with the revision immediately before E264. PUBLISHED is the exact restoration commit containing the relocation ledger. Publish the restored descendant through the coordinating operator's workflow and verify its containment in the locally updated `origin/account-updates`.
3. Follow each route's deployment instructions for runtime and assets. The real ignored selectors need those sealed profiles. The joint operator checks the E229 profile and preflight against a021c4cb and 4c25f69f, the E230 references from its actual emission, and the optional E264 files from its generated metadata. It requires the startup and launch actors at their respective sealed paths. No producer or verifier admission occurs here.
4. Set BUILD and PUBLISHED to the full 40-character commit IDs, BUILD_TREE to the retained private checkout and STAGE to a fresh absolute directory outside that checkout. Keep BUILD_TREE unchanged through all three phases.

## Metadata and qualification

From the private BUILD checkout the following commands check the source and emit the plans. Include `--e264 "$BUILD_TREE/scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_production484"` on the test command to exercise the actual optional selectors. Without that option, the additional test case uses synthetic selector names. The real preparation discovers E264 from the restoration ledger alone.

```bash
DIR="$BUILD_TREE/scripts/horizon_foundation_delivery247_20261124/epoch229_230_joint_controls_v1008"
sudo -n /usr/bin/python3 -IB "$DIR/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$DIR/prepare.py" --revision "$BUILD" --published "$PUBLISHED" --stage "$STAGE"
```

Review the returned file digests and `joint-review.json` before the separate sealer step. The generated sealer and qualifier retain the E212 driver checks. The operator verifies the exact descriptor, seals, role, invocation, source revision, PID 1 exit and physical drain. It keeps the controller projection and live fit under the existing cycle lock. Run each compiler only in its released admission window.

```bash
sudo -n /usr/bin/python3 -IB "$STAGE/seal-kits.py"
sudo -n /usr/bin/python3 -IB "$STAGE/qualify.py" native collector fleet
```

Individual phase names also work in order. After a refusal before admission, an existing matching registry can be reused. Preserve any real admission, launch, partial output or failed unit for review. The operator does not clean or replace an attempted build. Read each of the three genuine `accepted-build.json` and `verified-drain.json` records before any dispatch action. The kit prefix is `/var/lib/jetstreamer/horizon230-99698428-joint-controls-v1008-dec12-v1-` with suffix `native`, `collector` or `fleet`. The native kit also receives `native-roster-release.json`.

## Limits and coverage

Each phase separately requires CPUs 0–3, 6 GiB memory, zero swap, 1 GiB private tmpfs within that allowance and 128 MiB disk. Native and collector have 180-second limits. Fleet has 240 seconds. Every fit depends on the 97a34607 release and exact 445efa30 and d5e78610 acceptances, preserving the 2755ff6a controller wrapper and e38a73d5 fitter. No capacity is reserved by metadata preparation.

The standing compatibility check covers 836 prior inputs and 77 reader paths, including the historical E212 collector. The compiler uses the newer E266 c565ee14 collector, with 127 previously compiled files. All 11 vectors and 34, 56 and 34 dependency entries are retained. The only command argument changes are the private checkout and the two collector entry paths. All prior test calls stay intact. Shared required tests keep their original ignored flags, and each new required selector runs separately.

| Route set | Expected compiled files by native, collector, fleet | Required exact results | Native registry |
| --- | --- | --- | --- |
| E266 donor | 311 / 127 / 684 | 138 / 259 / 53 | 99 |
| E230 and E229 | 317 / 137 / 690 | 148 / 300 / 57 | 109 |
| With proposed E264 | 319 / 138 / 692 | 153 / 304 / 58 | 114 |

The actual restoration and per-dependency-file maps control acceptance. Every private compiled source must match its restored representation and current tip. The five public canonical paths retain their base bytes and each published sibling retains the exact compiled bytes. Collector production and test builds use `main_retained230_next.rs`. The sixth terminal policy fixture is test-only. Each prior passing test must remain present and every exact result must report one pass. The fleet waits for the native registry and collector drain, then rechecks the shared library map against native.
