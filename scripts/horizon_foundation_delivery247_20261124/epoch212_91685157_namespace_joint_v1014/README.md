# E212 retained successor namespace checks

These two dedicated fixtures use the retained source, the confirmed 91,685,157 parent and the unchanged worker. The first proves an actual kernel denial on the scratch copy. The second proves a distinct copy can start, receive EOF without any protocol frame, and exit successfully. Both preserve all six read-only, nodev, nosuid, noexec input mounts. Only the second permits the private scratch copy to execute. The mount bootstrap drops to UID and GID 1000 with zero capabilities and groups before the guard releases the process.

## Prerequisites

Use a clean checkout containing this commit, published through account-updates. The parent remains fixed at 1a4654620, with all 22 exact parent selectors, including six ignored tests, and genuine post-exit readback and confirmation. Use the seven actual V3 control digests below with the current matching v1014 or later completion. Recorded historical reports used by tests cannot satisfy the live clock. Stop if E264 startup3 is running. V3 lacks its corrected memory and terminal handling. A later control pair needs a separately reviewed binding.

Run each phase separately in order. For each, set SCRIPT to this directory in the clean checkout, REV to that checkout commit, REPORT and REPORT_SHA to the current matching completion path and digest, CONFIRM_SHA to the actual parent qualification digest, and DRAIN_SHA to the actual verified parent drain digest. Set PHASE to workerless first and worker-eof second, and STAGE to a fresh absolute directory outside the checkout each time. The controller enforces a fresh roster and fit under the cycle lock. Allow CPUs 20 and 21 with siblings 84 and 85 excluded, 3.5 GiB including controller, zero swap, 512 MiB disk, a 90 second service bound and at least 150 seconds of reporting headroom.

```bash
set -euo pipefail
KIT="/var/lib/jetstreamer/horizon212-91685157-${PHASE}-joint-dec12-v1"
sudo -n /usr/bin/python3 -IB "$SCRIPT/prepare.py" \
  --revision "$REV" --phase "$PHASE" --stage "$STAGE" \
  --report "$REPORT" "$REPORT_SHA" --parent-confirmation "$CONFIRM_SHA" --parent-drain "$DRAIN_SHA" \
  --native 97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18 \
  --collector 1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33 \
  --fleet 6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee \
  --release 849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387 \
  --native-drain e4f2a7038040222c93884ad4fdd8974972ffb82e7b0811625675b212dc538458 \
  --collector-drain d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c \
  --fleet-drain 5c4ef3b377de25474888fc91d5b8d0bb8a57d91a3b8cc6c54e053ed6eb2ed67b
```

Verify the printed prepared.json digest. Obtain PLAN_SHA from deployment_plan.sha256 and REQUEST_SHA from request_sha256 in that receipt. Carry the actual first verified-drain.json digest into the second phase as NEGATIVE_SHA.

```bash
sudo -n /var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment \
  "$STAGE/deployment-plan.json" --plan-sha256 "$PLAN_SHA" \
  --self-sha256 2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
ARGS=("$REQUEST_SHA")
if [[ "$PHASE" == worker-eof ]]; then ARGS+=("$NEGATIVE_SHA"); fi
sudo -n systemd-run --scope --quiet --unit="foundation212-91685157-${PHASE}-controller-joint-dec12-v1.scope" \
  --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
  /usr/bin/python3 -IB "$KIT/qualify.py" "${ARGS[@]}"
```

After both successful drains, set POSITIVE_SHA to the actual second verified-drain.json digest and FRESH_STAGE to an unused directory directly under /home/ubuntu/.jetstreamer-private.

```bash
sudo -n /usr/bin/python3 -IB "$SCRIPT/finish.py" --negative-drain "$NEGATIVE_SHA" \
  --positive-drain "$POSITIVE_SHA" --stage "$FRESH_STAGE"
```

The five staged documents issue no reservation, deployment, replay or publication. Production still needs independently qualified controls, fresh admission and an exact 42,394-position overlap comparison with seven ten-field checkpoint obligations. The full range has 49,616 positions, 43,300 blocks and 6,316 skips. The prior cold and warm cursors stay distinct. The new terminal and complete local PoH remain unproved.

## Offline checks

Run `sudo -n /usr/bin/python3 -IB "$SCRIPT/test_metadata.py"` with access to the named historical metadata and Git objects. All future confirmations, guard observations and test outputs in this suite are synthetic. The suite invokes no compiler, payload reads, service manager, census, mount or worker.
