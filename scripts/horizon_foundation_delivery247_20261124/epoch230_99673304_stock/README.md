# Epoch 230 next stock interval

The interval is 99665645–99673304: 7660 positions, 7200 blocks and 460 skips.
The stock parent/worker and four held inputs are reused; no payload transfer is required.

`prepare_inputs.py BANK_DRAIN_SHA` validates the actual Bank invocation, all eight
consensus fields, zero processed replay entries, PID 1 success, complete drain,
bootstrap custody and original held inodes. It prints metadata for the deployment
sealer, and does not publish a receipt or start a service. Restored and predecessor
write cursors come from the real Bank result; they are not assumed equivalent.

Seal that metadata as `prospective-inputs.json` in
`horizon230-99673304-stock-replay-preparation-dec10-v1`. The namespace actor is
`../epoch230_99673304_stock_namespace.py`. Its sealed `source.json` must bind the
prospective inputs, actor, accepted current native release and qualified shared
compiler `live` fitter. It requests CPU32 plus guard38, 3GiB noswap, 144MiB disk,
and 90 seconds. Root owns actual admission after preceding auxiliary work drains.
Noexec EACCES proves namespace/CLI behavior only, never Bank equivalence.

After a real namespace success and drain, `seal_profile.py` renders the runtime
profile/preflight using the actual Bank and namespace receipts. Runtime static
assets and native/collector/fleet routes must be separately sealed, compiled and
qualified before production. The generic snapshot parent and stock worker remain
exactly the donor artifacts. Root owns replay admission and reporting.

Run `sudo -n python3 -IB test_prepare.py` for the genuine retained kernel-denial
parser tests and Bank comparison negatives. These tests emit no campaign proofs.
