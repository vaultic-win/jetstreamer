# E229 sixth parent using corrected E266 CPU accounting

This operator starts from the already closed worker and cache copy. Leave both intact. The compiler is still the original `2c41352a8` core with the original `108779e52` operator recipes. The worker source checkout stays at `ffe228753`. Keep the new E229 checkout detached at the revision in the handoff. Publish that revision or a descendant retaining the same paths and bytes before preparing controls.

## Which controls apply

The worker ran under the E256 pair against v1003. Its handback used the same pair at a later Git tip, and the clone used v1004. The 27 original parent files including the two signed fixtures, 18 worker operator files, 765 core inputs and the nine historical source relocations are checked independently of the new admission files. The existing worker validation still requires 25 exact tests and the retained stdio executable. The cache still requires the original 1,847-product evidence and copy-scope success.

The new preparation, admission and independent readback require a routine completion from v1006 or later sampled at or after 15:53:56 UTC on 12 December 2026 with E266 native acceptance `445efa30`, release `97a34607` and fleet acceptance `d5e78610`. All nine build histories must pass. The source proof checks 836 restored inputs, including both E266 corrections and the E256 overlay. The four entry points match the previous E229 operator at `eece0db5a` byte for byte. Keep its seven source files in history. Keep the new checkout detached and merge its exact commit into the published branch.

The authenticated native census can include the new E266 producer, watcher and guard together, or a complete absence of that replay. An active replay must have the registered E266 cadence path, actual guard and timer, expected process identities, reserved CPUs 56–61 and 63, and the 160 GiB tree ceiling. An incomplete or mixed replay fails closed. The fitter preserves E212, all other owners, periodic guards, the registered E227 controller projection and all held mounts. A registered E256 uploader is charged once. The historical worker and clone keep their original E256 controls.

## Parent commands

Use Bash. Set `ROOT_REV` from the handoff, `STAGE` to an unused absolute path outside the checkouts, and `REPORT` and `REPORT_SHA` to the actual current completion and digest. Refresh those report arguments for each phase. Leave the earlier worker and cache alone.

```sh
P=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
OPS="$P/foundation229-sixth-parent-cpu-v1006-dec12/scripts/horizon_foundation_delivery247_20261124/epoch229_98989675_parent_to_266_cpu"
KIT="$V/horizon229-98994104-bank98989675-parent-build-dec12-v1"
WORKER="$V/horizon229-98994104-bank98989675-worker-build-dec12-v1/worker-drain.json"
COPY="$V/horizon229-98994104-bank98989675-cargo-clone-dec12-v1/custody.json"
PAIR=("$V/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json"
      97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3
      "$V/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/accepted-build.json"
      d5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f)
sudo -n /usr/bin/python3 -IB "$OPS/test_transition.py" -v
sudo -n /usr/bin/python3 -IB "$OPS/prepare.py" --revision "${ROOT_REV:?}" \
  --worker-drain "$WORKER" a561e4262d5cc350255b4c9460ffda8901d535aacfdc5b6e32ee2556f757d626 \
  --released-custody "$COPY" c29786a38f9892ea9a6f270a65742bd859bb355e2a574ce48e342d1b9c939bb6 \
  --report-completion "${REPORT:?}" "${REPORT_SHA:?}" --stage "${STAGE:?}" --seal --controls-266 "${PAIR[@]}"
```

Inspect the preparation and sealed launch check. Require strictly more than 1,380 seconds to the next routine observation. The compiler has 1,200 seconds on CPUs 0–3 with siblings 64–67 clear, 28 GiB RAM including 8 GiB private tmpfs, zero swap and 7,338,102,784 bytes of additional disk including 256 MiB evidence. Admission performs two fresh-fit validations under the cycle lock. The retained build enforces 1,171 locked archives, three native tests and all worker-capability probes.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/controls/launch.py" run "${REPORT:?}" "${REPORT_SHA:?}" "${PAIR[@]}"
```

After physical compiler drain, require strictly more than 180 seconds to the next routine observation. The independent readback uses a fresh fit on the same processors, 1 GiB RAM, zero swap and 256 MiB disk. Let the checker set its affinity after the fit. It rehashes every declared Cargo product, validates the actual depfile, 198 inputs, five watches and the retained protocol path. If needed, wait for the next qualified report while keeping the image closed.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation229-98994104-bank98989675-parent-readback-v1.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- \
  /usr/bin/python3 -IB "$KIT/controls/verify-drain.py" "${REPORT:?}" "${REPORT_SHA:?}" "${PAIR[@]}"
```

Once the readback scope itself has drained, verify the digest of `$KIT/verified-drain.json` and use it for confirmation.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/controls/confirm.py" "${VERIFIED_DRAIN_SHA:?}"
```

This confirms compiler custody only. Namespace and consumer qualification, replay, all six causal checkpoints and 21 signed wires, the ten-field checkpoint, terminal comparison, independent full PoH and strict 7,741-position overlap remain separate.
