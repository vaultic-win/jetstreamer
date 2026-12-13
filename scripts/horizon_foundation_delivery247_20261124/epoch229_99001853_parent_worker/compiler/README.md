# Epoch 229 retained worker and parent compiler controls

The owner admits each stage separately. These controls build and verify a worker and a parent. Replay, network publication, and deletion have no admission in this package. Preserve previous releases, failed evidence and all original images.

## Source check

Keep both checkouts detached. The operator checkout must remain at the final handoff revision. The build checkout must remain at `020072ed000f238993ace34744ea21f4d6ef6195`. Publish only the restored history containing both parents of `7041b944a` and this compiler directory. A subsequent merge can use a third checkout. Each compiler rechecks the published branch, all candidate aliases and original paths, and the immutable operator sources.

```sh
set -eo pipefail
P=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
ROOT="$P/foundation229-parent-worker-v1019-dec12"
D="$ROOT/scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_parent_worker"
OPS="$D/compiler"
BASE="$V/horizon229-99001853-retained"
W="$BASE-worker-build-dec12-v1"
K="$BASE-parent-build-dec12-v1"
COPY="$BASE-cargo-clone-dec12-v1/custody.json"
REV=$(git -C "$ROOT" rev-parse HEAD)
TIP=$(git -C "$ROOT" rev-parse refs/remotes/origin/account-updates)
```

For an offline review before shared publication use `TIP="$REV"`. After publication repeat against the contained shared tip. The privileged side reads only named closed metadata. Git runs under the configured checkout owner.

```sh
/usr/bin/python3 -IB "$D/check_source.py" "$TIP"
/usr/bin/python3 -IB "$D/test_source.py" Source
sudo -n /usr/bin/python3 -IB "$D/check_closed.py"
sudo -n /usr/bin/python3 -IB "$D/test_source.py" --closed Closed
/usr/bin/python3 -IB "$OPS/test_compilers.py"
/usr/bin/python3 -IB "$OPS/test_capacity.py"
sudo -n /usr/bin/python3 -IB "$OPS/test_history.py"
sudo -n /usr/bin/python3 -IB "$OPS/review.py" records |
    /usr/bin/python3 -IB "$OPS/review.py" check "$REV" "$TIP"
```

## Placement and reporting

Use CPUs 0–1, with 64–65 clear throughout each independent admission. Both Cargo jobs use two threads of build parallelism. Every new fit includes all incumbent owners, guards, held allocations and controller charges. E212's current accepted native, collector, fleet and release are `75935ce4`, `4650db70`, `6d0df277` and `dd81c4e8`. The supplemental E230 dispatch installation `ee81a856` uses release `161eb81b` only during dispatch. Serialize that brief action with the fits below. Active E253 delivery must retain its exact invocation and 32 GiB RAM plus 1 GiB evidence. The v1020 records supply a closed test case. Set `REPORT` and `REPORT_SHA` to the applicable accepted routine completion for each operation.

| Stage | Maximum seconds | Memory without swap | Additional disk |
| --- | ---: | --- | --- |
| Worker | 1,440 plus 180 for custody | 24 GiB including 8 GiB tmpfs plus 64 MiB handback | 64 MiB |
| Handoff after exit | 180 allowed | 64 MiB retained | 64 MiB |
| Independent clone | 360 | 1 GiB | 12 GiB plus 16 MiB |
| Parent | 1,200 plus 180 for verification | 28 GiB including 8 GiB tmpfs | Unallocated image remainder plus 256 MiB |
| Parent readback | 180 | 1 GiB | 256 MiB |

The previous four-core builds took 1,174.46 and 819.51 seconds from the launch record to PID 1 success. The proposed two-core limits are unmeasured. Worker launch requires more than 1,620 seconds to the next routine cut and parent launch requires more than 1,380. Start only at an owner-approved time, preserving each phase's complete report allowance. Keep `WORKER_STAGE` and `PARENT_STAGE` distinct, fresh and absolute outside the checkouts.

## Worker

```sh
sudo -n /usr/bin/python3 -IB "$OPS/worker/prepare.py" --revision "$REV" --stage "${WORKER_STAGE:?}" --seal
sudo -n /usr/bin/python3 -IB "$W/controls/launch.py" run "${REPORT:?}" "${REPORT_SHA:?}"
```

After the exact service exits and its cgroup drains, verify and seal its handback. Use the current accepted report. The finisher independently binds the original admission even if the report has advanced.

```sh
sudo -n /usr/bin/python3 -IB "$W/controls/finish.py" finish "${REPORT:?}" "${REPORT_SHA:?}"
```

Record the SHA of the emitted `worker-drain.json` as `WORKER_SHA`. The 27 offline commands must pass all 26 tests, including four runtime tests, four previous-feature negatives, and the new 21-signature registry test. Command 8 preserves the actual production worker on a distinct inode. The final stdio test at index 26 must use those exact retained bytes.

## Independent clone

Require more than 360 seconds to the next cut. The scope applies its own affinity after the locked fit.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation229-99001853-retained-cache-copy-v1.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=360s -- \
  /usr/bin/python3 -IB "$OPS/parent/seed_cache.py" "${REPORT:?}" "${REPORT_SHA:?}" "$REV" "${WORKER_SHA:?}"
```

The original is the sixth E229 parent image, bound to drain `a173a20b` and completed readback `85968538`. Its recorded postexit allocation is 5,905,739,776 bytes. The earlier copy's hash predates the sixth writer. This copy independently rehashes all 1,852 required files from the closed original and compares the two whole-image hashes before assigning the private UUID. Both images must remain free of other consumers. Set `COPY_SHA` from the emitted custody reference after successful scope exit.

## Parent

```sh
sudo -n /usr/bin/python3 -IB "$OPS/parent/prepare.py" --revision "$REV" \
  --worker-drain "$W/worker-drain.json" "${WORKER_SHA:?}" --released-custody "$COPY" "${COPY_SHA:?}" \
  --report-completion "${REPORT:?}" "${REPORT_SHA:?}" --stage "${PARENT_STAGE:?}" --seal
sudo -n /usr/bin/python3 -IB "$K/controls/launch.py" run "${REPORT:?}" "${REPORT_SHA:?}"
```

The frozen build binds the actual new worker, 765 source entries, nine selected features, 1,171 registry packages and the fixed RocksDB and linker inputs. Require five exact native tests and all three capability probes.

## Closed image readback

After the parent service drains, require more than 180 seconds to the next cut. The verifier independently checks the unmounted clone, the build event stream, every declared release product, the actual depfile and the source watches. The only eligible inherited protocol include is the sixth E229 path with both exact rebuilt artifacts. Use the actual emitted SHA as `VERIFIED_DRAIN_SHA` after the readback scope exits.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation229-99001853-retained-parent-readback-v1.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- \
  /usr/bin/python3 -IB "$K/controls/verify-drain.py" "${REPORT:?}" "${REPORT_SHA:?}"
sudo -n /usr/bin/python3 -IB "$K/controls/confirm.py" "${VERIFIED_DRAIN_SHA:?}"
```

The parent handoff needs both the verified drain and `postexit-confirmed.json`. The namespace, consumer controls, real causal and checkpoint proofs, independent full PoH over 23,385 positions, and strict overlap over 15,636 positions remain separate.
