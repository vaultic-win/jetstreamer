# Retained epoch231 runtime preparation

Source-only, uncompiled preparation for replay99919375–99941839 from the existing99919374 bootstrap. The22465 positions contain20700 blocks and1765 skips; all four checkpoints99919374/99926737/99934488/99941839 and their full Bank/raw-cursor evidence remain distinct. Strict15114-position predecessor overlap remains a later required verification. No snapshot transfer is needed.

This directory does not install or qualify a replay profile. `prepare.py` requires the actual future parent drain and a separately qualified Rust metadata helper. `qualify.py` is an explicit root action that makes a fresh resource fit and runs only a namespace fixture. `finalize.py` produces an inert candidate after the actual fixture closes. Native/collector/fleet, guard, terminal, full-PoH and strict-overlap consumer qualification and guarded replay admission remain separate root-owned work.

## Required evidence

- Source `/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json`, SHA256 `8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25`.
- Worker `/var/lib/jetstreamer/horizon231-99941839-retained-worker-build-dec11-v2/handback/jetstreamer-historical-worker-v1-6-20`, SHA256 `2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2`.
- Worker drain `f4a54472ac46fdeaa5653fac483a968b4272fbe030545bd498619542d82978ca` and recipe `cd56ecf02e9adaaceecb32f9aa7e0a7eaebae0b27efd5d2a277d2669107c96da` at that worker kit.
- **Actual parent evidence is a required future input:** `/var/lib/jetstreamer/horizon231-99941839-retained-parent-build-dec11-v3/verified-drain.json`. The parent artifact is its exact `output/jetstreamer-node`, with the digest taken from the successful twelve-test/eight-feature v2 chain: one release build and one `cargo test --no-run`, followed by twelve direct invocations of the single compiled harness. No synthetic parent in a metadata unit test is usable as this evidence. This code does not open the Cargo image or repeat its independent validator.
- Qualified `tools/horizon257-source-profile/src/bin/epoch231_99941839_runtime.rs`, with `anyhow`, `serde_json` and `sha2`, edition2024. Ten normal Rust tests are defined but were not compiled during source preparation. The root-controlled helper acceptance must bind `artifact`, `source` (including this source SHA256), `normal_tests_passed=10`, `cgroup_drained=true`, actual `launch` reference (with its admission reference), `invocation_id`, and the actual `pid1_success` cursor. Preparation rechecks that exact helper service's PID1 success and physical drain. Do not invent an acceptance receipt.
- Explicit current accepted native roster release and routine report completion. The current parent fit's `live()` is reused byte-for-byte at the AST level. Its donor support files remain byte-identical. There is no frozen census or inherited reservation.

The v2 drain schema is `foundation-epoch231-retained-99941839-parent-verified-drain-v2`. Both Python preparation and Rust revalidation bind the exact two Cargo argument vectors, the independently rehashed test artifact manifest, matching harness path/digest, and twelve distinct canonical `native-test-N.json` receipts. Each receipt must match the parent invocation, harness, successful exit, exact selector/ignored flag and captured output. The test harness stays inside the closed build image; only its accepted manifest metadata is read here. The twelve original selectors and all prior source, worker, feature, registry, custody and physical-drain checks remain required. The older v1 drain is rejected.

## Metadata access and immutable inputs

The parent hardcodes original predecessor metadata paths. Several originals are root:root0400 beneath private directories, so direct read-only file binds would not make them readable to UID1000. `prepare.py` therefore emits eleven flat byte-identical0444 metadata copies in the future sealed namespace package. The private fixture namespace uses seven small read-only/noexec/no-swap tmpfs directory overlays and binds those copies at the **original absolute paths**. No host evidence is chmodded or replaced; no payload is copied. Rust verifies the exact transformation from the retained donor, and the fixture proves each projected original and its sealed copy have the same inode and digest. Future production must carry the candidate's complete `metadata_aliases` and `metadata_overlay_roots` contract.

The three compact indexes and10,205,180,990-byte snapshot are only stat/opened by the fixture; their bodies are never read or copied. Small metadata and executable images are hashed. Both copied executables are read-only/noexec, and the fixture requires actual kernel EACCES for `execve`. The fixture requires UID/GID1000, CPU7,128MiB no-swap, private networking with exactly `lo`,96GiB no-swap scratch, and a tiny scratch create/read/unlink proof. It never runs the parent or historical worker. The metadata overlay and kernel behavior are **unqualified until that actual fixture succeeds**.

## Future root-owned sequence

First publish this source and qualify the helper under the root's bounded build procedure. Then, after actual parent success and physical drain, run from the clean published checkout (replace every uppercase argument with genuine evidence):

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_runtime/prepare.py \
  --parent-drain ACTUAL_PARENT_DRAIN_PATH ACTUAL_PARENT_DRAIN_SHA \
  --helper QUALIFIED_HELPER_PATH QUALIFIED_HELPER_SHA \
  --helper-acceptance ACTUAL_HELPER_ACCEPTANCE_PATH ACTUAL_HELPER_ACCEPTANCE_SHA \
  --native-release CURRENT_NATIVE_RELEASE_PATH CURRENT_NATIVE_RELEASE_SHA \
  --report-completion ACTUAL_COMPLETION_PATH ACTUAL_COMPLETION_SHA \
  --revision PUBLISHED_REVISION --stage FRESH_STAGE
```

This emits a plan for the existing Rust deployment sealer; it does not seal or admit. After root review/sealing, the exact command is emitted in `prepared.json`, using a512MiB no-swap controller scope and `qualify.py run REQUEST_SHA`. The unregistered short fixture is serial with other admissions/census until actual PID1 success and physical drain. It refuses fewer than150seconds before the next routine cut and refuses any preexisting ROOT/admission; there is no implicit retry or cleanup.

After actual success:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1/finalize.py \
  ACTUAL_REQUEST_SHA ACTUAL_COMPLETION_SHA --stage FRESH_CANDIDATE_STAGE
```

The candidate retains exact compiled ROOT `/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1` and producer `horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service`. Proposed replay envelope is CPUs0–5, guard7, watcher9;192GiB producer including96GiB scratch,1GiB guard,2GiB controllers,16GiB guarded tree plus128MiB receipts,32400seconds. This is an **unreserved proposal**. The guarded tree was increased from the retained route for the longer interval; root qualification must confirm it is appropriate before admission.

## Source-only validation

```sh
python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_runtime/test_metadata.py
rustfmt --edition 2024 --check tools/horizon257-source-profile/src/bin/epoch231_99941839_runtime.rs
```

Seventeen Python tests cover parent evidence and test/feature drift, path escapes, private metadata aliases, exact checkpoint table, noexec/no-swap options, fitter equivalence and non-authorizing candidate output. Rust formatting parses the source only; it is not compilation or native test evidence. A metadata-only actual donor/source comparison also checked ten JSON receipts and the two distinct intermediate raw cursors; it did not read genesis, snapshot, compact indexes or Cargo images. All source remains uncommitted for root publication at handoff.
