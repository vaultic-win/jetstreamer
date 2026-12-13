# Retry the epoch 212 parent build through slot 91,692,166

The original compiler invocation `f2e5d823` was stopped during the unattended upgrade at 06:30:16 UTC. Its replacement `6df08ea8` exited with status 1. Neither qualifies the parent. Preserve both invocations, the v1 kit, target, seals and all logs. The retry uses a new kit, image, filesystem UUID, copy scope, compile service, admission, readback scope and receipts. The E229 donor is the sole source of the new cache.

This package qualifies the parent CLI from a clean detached checkout that has been merged into account-updates. It keeps the accepted store8 worker, original four held inputs, complete previous archive and eight ten-field checkpoints. The corrected compact lookup excludes 91,686,820 only within the exact new 56,625-position scope. Its low-24 candidate has a different full hash. The parent test suite retains all 22 previous selectors and adds four. Seven of the 26 require explicit ignored-test invocations. The missing-snapshot CLI check cannot launch the worker.

The v2 validator is bound to both genuine acceptances and the complete previous verification. Copying the image does not qualify the parent. The owner must satisfy separate copy, build and independent readback fits. The metadata tests read selected real small documents and leave image eligibility and actual hardware placement to those fits. Each phase uses CPUs 20 and 21 with physical siblings 84 and 85 clear. Use a routine completion from v1035 or later, sampled at or after 06:54:18 UTC on December 13, 2026. The E227 controls, launches and dispatcher installations remain bound as historical evidence. The post-incident report must preserve the failed owners and original registrations with empty active fleet. The retry revalidates incident `1cc08ae9`, orphan guard drain `63c6c51c` and the original compiler launch, admission and custody. Under the cycle lock, check the failed services, guards, timers and all verification roles for physical absence. The unchanged E227 projector must take its no-controller path. Fresh fitting charges all remaining held RAM and disk. No failed payload is reused or credited to free space. A control generation change requires a separate qualification. Preserve the detached checkout and its compiled inputs.

## Prepare operator variables

Set REPORT and REPORT_SHA to the exact current routine completion path and SHA-256 before each fit. The actual revision, accepted writer, native roster and v2 correction below are mandatory. Use a fresh stage outside the checkout.

```sh
W=/home/ubuntu/.jetstreamer-private
ROOT="$W/foundation212-next-parent-retry-v1035-dec13"
REV=$(git -C "$ROOT" rev-parse HEAD)
OPS="$ROOT/scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_retry_v2"
V=/var/lib/jetstreamer
CLOSE="$V/horizon212-91692166-retained-source-close-dec13-v2"
RELEASE="$V/horizon227-98265248-replay-build-dec13-v1-native/native-roster-release.json"
WRITER="$V/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json"
CUSTODY="$V/horizon212-91692166-cargo-clone-dec13-v2/custody.json"
KIT="$V/horizon212-91692166-parent-build-dec13-v2"
CONTROL="$KIT/controls"
STAGE="$W/epoch212-91692166-parent-stage-dec13-v2"
sudo -n /usr/bin/python3 -IB "$OPS/test_metadata.py" -v
sudo -n /usr/bin/python3 -IB "$OPS/test_retry.py" -v
```

## Copy and seal

The source image must still be the released E229 writer image with 1,847 products, inode 4084181 and 5,816,406,016 bytes allocated. The 1 GiB scope requires more than 360 seconds remaining and 12 GiB plus 16 MiB available. Keep the original image. The copy has its own UUID and custody. Do not copy again after success. A successful copy does not release the old image. The new UUID is `0504a8e4-6f7a-5595-b455-8568b796a3ef`. The original donor inode 4084181 and failed clone inode 93884189 are both forbidden as the new target.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation212-91692166-cache-copy-v2.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=360s -- \
  /usr/bin/python3 -IB "$OPS/seed_cache.py" "$REPORT" "$REPORT_SHA" "$REV" \
  "$CLOSE/accepted-build.json" a299523660f06c161ea3b99ce95c68ef3ed3729996d2fcaf335ad70dceb3d8bf
```

After successful PID1 exit and physical drain, set CUSTODY_SHA to the SHA-256 of the actual new custody receipt.

```sh
sudo -n /usr/bin/python3 -IB "$OPS/prepare.py" --revision "$REV" \
  --native-release "$RELEASE" c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317 \
  --report-completion "$REPORT" "$REPORT_SHA" \
  --donor-drain "$WRITER" ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07 \
  --released-custody "$CUSTODY" "$CUSTODY_SHA" \
  --source "$CLOSE/output/source-candidate.json" 4f18d832821d0f57cb30f334b89fa79ba45caba987ecb78db1fcba9d98ebdf8e \
  --stage "$STAGE" --seal
```

## Compile and independently verify

Allow more than 1,380 seconds before the next report. A later eligible report can be used after the copy. The 28 GiB no-swap compiler includes 8 GiB private tmpfs, up to 1,200 seconds, remaining image allocation and 256 MiB evidence. These unregistered phases must stay clear of other census-dependent handoffs.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/launch.py" run "$REPORT" "$REPORT_SHA"
```

Require actual PID1 success and physical compiler drain first. The readback needs more than 180 seconds, 1 GiB RAM and 256 MiB disk.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation212-91692166-parent-readback-v2.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- \
  /usr/bin/python3 -IB "$CONTROL/verify-drain.py" "$REPORT" "$REPORT_SHA"
```

After the readback scope drains, set DRAIN_SHA to the actual verified-drain.json SHA-256. Confirm that exact receipt.

```sh
sudo -n /usr/bin/python3 -IB "$CONTROL/verify-drain.py" "$DRAIN_SHA"
```

Real namespace denial, guarded worker-copy execution on EOF, production controls, replay, full PoH and strict prefix comparison remain independent requirements.
