# E229 sixth parent using the accepted E266 controls

This operator starts from the already closed worker and cache copy. Leave both intact. The compiler is still the original `2c41352a8` core with the original `108779e52` operator recipes. The worker source checkout stays at `ffe228753`. Keep this fourth checkout detached at the revision in the handoff. Publish that revision or a descendant retaining the same paths and bytes before preparing controls.

## Which controls apply

The worker ran under the E256 pair against v1003. Its handback used the same pair at a later Git tip, and the clone used v1004. The 27 original parent files including the two signed fixtures, 18 worker operator files, 765 core inputs and the nine historical source relocations are checked independently of the new admission files. The existing worker validation still requires 25 exact tests and the retained stdio executable. The cache still requires the original 1,847-product evidence and copy-scope success.

The new preparation, admission and independent readback require a routine completion from v1005 or later with E266 native acceptance `44687f43` and fleet `cbfc6555`. They validate seven build histories, five E266 module relocations, the E256 overlay and the direct fleet dependency proof `01db7f94`. The fitter preserves E212, all other owners, periodic guards, the registered E227 controller projection and all held mounts. It charges a registered E256 uploader once whenever present.

**Active E266 restriction.** The accepted release `8ad3e9b3` lacks the E266 115161723 quote CPU and width selectors at lines 4049 and 2319 of `foundation_roster.rs` at `2aff9ff02`. The live first-hourly path calls `guard_binding` at 4868. The executable list at 2510 omits the new guard, falling through to the E251 image at 2525. The actual E266 profile binds the E229 guard. Use this generation while that replay and guard are absent. A repaired pair requires its own matching acceptance, source checks and report. Synthetic E266 pricing tests do not establish live recognition.

## Parent commands

Use Bash. Set `ROOT_REV` from the handoff, `STAGE` to an unused absolute path outside the checkouts, and `REPORT` and `REPORT_SHA` to the actual current completion and digest. Refresh those report arguments for each phase. Leave the earlier worker and cache alone.

```sh
P=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
OPS="$P/foundation229-sixth-parent-to266-v1004-dec12/scripts/horizon_foundation_delivery247_20261124/epoch229_98989675_parent_to_266"
KIT="$V/horizon229-98994104-bank98989675-parent-build-dec12-v1"
WORKER="$V/horizon229-98994104-bank98989675-worker-build-dec12-v1/worker-drain.json"
COPY="$V/horizon229-98994104-bank98989675-cargo-clone-dec12-v1/custody.json"
PAIR=("$V/horizon266-115161723-controls-production-v1003-dec12-v1-native/native-roster-release.json"
      8ad3e9b3a0c28eb4e4487e8a2b44c875c7ac3be77e39f08feb9c0b8d56695553
      "$V/horizon266-115161723-controls-production-v1003-dec12-v1-fleet/accepted-build.json"
      cbfc65550b283fad14902bfe4f9eac53c4e71f9fb7f88637d608f18ffe89e99c)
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
