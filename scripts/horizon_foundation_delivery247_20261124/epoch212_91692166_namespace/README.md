# E212 retained namespace through slot 91,692,166

Qualify the exact parent built at `33f58b33d` with the retained worker. The parent gate checks both real resource fits, the independent readback, all 26 exact compiler transcripts including seven ignored tests, and the confirmed executable digest. It preserves the interrupted build and failed restart as historical evidence. Its confirmed successor reused the single v2 cache copy.

The two fixture phases run separately. Each takes a fresh native roster, an exclusive cycle lock, and a new fit against the requested report. Each needs CPUs 20 and 21 with siblings 84 and 85 excluded, 3.5 GiB total including the controller, zero swap, 512 MiB on disk and over 150 seconds to the next routine observation. The service limit is 90 seconds. Both phases keep the same held bytes and six read-only, nodev, nosuid, noexec bind mounts. After private mount setup, the process drops to UID and GID 1000 with no groups or capabilities. Guard evidence must match before either test proceeds.

1. `workerless` runs the precise parent command under a traced kernel denial. Its private scratch copy must fail with EACCES before the worker starts.
2. `worker-eof` requires the first phase's actual verified drain. It grants execute access on the dedicated private scratch mount, starts a distinct hash-checked copy of the worker and sends EOF without any protocol frame. The worker must exit successfully and be reaped.

## Select evidence

Use a clean checkout of the published source. Set `SCRIPT` to the absolute path of this directory and `REV` to that checkout's full Git commit. The operator must be contained in the published branch. Set `REPORT` and `REPORT_SHA` to the exact current completion path and digest for each phase. The ten previous E264 control bindings, the E212 parent confirmation `1c2ac128` and its drain `c93037b7` are fixed in the command generator.

When the original E264 controls remain current and no staged E253 owner exists, use an empty `EXTRA` array. Once the E253 v3 pair is accepted, use all six SHA-256 values below. They come from `/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-{native,fleet}`. They bind both accepted builds, the native release, both verified drains and the fleet's native registry test prerequisite. Include the new pipeline claim if the uploader has launched. Add the completion only after a genuine successful drain and authenticated readback. These two receipts belong to `horizon253-staged-reader-delivery-dec13-v2`. The earlier failed claim remains historical.

```bash
EXTRA=(--staged253 "$NATIVE_SHA" "$FLEET_SHA" "$RELEASE_SHA" \
       "$NATIVE_DRAIN_SHA" "$FLEET_DRAIN_SHA" "$REGISTRY_SHA")
if [[ -n "${CLAIM_SHA:-}" ]]; then EXTRA+=(--claim253 "$CLAIM_SHA"); fi
if [[ -n "${COMPLETION_SHA:-}" ]]; then EXTRA+=(--completion253 "$COMPLETION_SHA"); fi
```

The paired controls accept the original E264 report sampled before the transition or a report with the exact staged controls and historical E264 evidence. Fresh pricing uses the selected release. While the uploader runs, the roster must include its exact invocation, process lifetime, service command, CPU 48–51 allocation, 32 GiB cap, zero swap and one-day maximum. The native protected disk total already includes 1 GiB for staged evidence. The legacy delivery charge and former owner must stay absent. Both branches retain the full E264 registration, all active owners and guards, and all held input obligations. A different live replay or control generation needs a compatible proof.

## Render and run one step at a time

`vectors.py` only prints a JSON object containing an argument array and its shell command. Inspect and execute each printed command separately. It performs no service action itself. Choose a fresh absolute staging directory outside the checkout for each fixture. Set `PHASE=workerless` first.

```bash
/usr/bin/python3 -IB "$SCRIPT/vectors.py" prepare --revision "$REV" \
  --phase "$PHASE" --stage "$STAGE" --report "$REPORT" "$REPORT_SHA" "${EXTRA[@]}"
```

Verify the resulting `prepared.json` digest. Use its `deployment_plan.sha256` as `PLAN_SHA` and `request_sha256` as `REQUEST_SHA`.

```bash
/usr/bin/python3 -IB "$SCRIPT/vectors.py" seal --stage "$STAGE" --plan-sha "$PLAN_SHA"
/usr/bin/python3 -IB "$SCRIPT/vectors.py" qualify --phase workerless --request-sha "$REQUEST_SHA"
```

Use the returned `verified-drain.json` digest as `NEGATIVE_SHA`. For `PHASE=worker-eof`, repeat the prepare and seal steps with a new `STAGE`, new plan and request hashes, and current evidence. Then render the second qualifier.

```bash
/usr/bin/python3 -IB "$SCRIPT/vectors.py" qualify --phase worker-eof \
  --request-sha "$REQUEST_SHA" --negative-drain "$NEGATIVE_SHA"
```

After both successful drains, set `POSITIVE_SHA` to the second verified drain digest and `FRESH_STAGE` to an unused directory directly under `/home/ubuntu/.jetstreamer-private`.

```bash
/usr/bin/python3 -IB "$SCRIPT/vectors.py" finish --negative-drain "$NEGATIVE_SHA" \
  --positive-drain "$POSITIVE_SHA" --stage "$FRESH_STAGE"
```

The five resulting documents describe a candidate replay. They grant no reservation, deployment, replay, or publication. Production still needs qualified controls and fresh admission. The full range contains 56,625 positions, 49,400 blocks and 7,225 skips. Its strict prefix contains 49,616 positions, 43,300 blocks and 6,316 skips. The suffix contributes 7,009 positions, 6,100 blocks and 909 skips. All eight ten-field checkpoints remain mandatory. Preserve the cold cursor 92,024,232,604, warm cursor 92,000,597,123 and strict prefix end 92,134,885,252 without translation. Terminal equality, full local PoH, and strict overlap still require actual verification.

## Offline regression checks

```bash
sudo -n /usr/bin/python3 -IB "$SCRIPT/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$SCRIPT/test_bridge.py"
```

These tests use the saved confirmed parent, E264 controls and report, the E253 sealed kit descriptors and local Git source. Fixture runs, staged build results, uploader states and later reports are synthetic. The tests never invoke the compiler, roster, sealer, service manager, worker or network.
