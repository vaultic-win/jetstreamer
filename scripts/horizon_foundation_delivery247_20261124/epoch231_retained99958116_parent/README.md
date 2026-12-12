# Epoch 231 parent through 99,958,116

Source preparation only. No build, cache copy, namespace fixture or replay has run.
Merge the complete descendant history of private parent BUILD
`54c4e0424910287e903488eb549609ed4367aca5`; never publish that BUILD alone.
Five original canonical node source files are restored in the descendant, and their
exact compiler bytes are held in `compiled-inputs/`. The new route is additive.
The source manifest pins 3,549 files and 95,236,089 bytes. `parent_source.py` checks
both a clean detached BUILD checkout and all restored or copied published files.
The descendant also contains the separately handed-off worker history.

The route retains bootstrap 99,919,374 and checkpoints 99,926,737, 99,934,488,
99,941,839, 99,950,049 and 99,958,116. It compares all ten fields at each retained
post-bootstrap checkpoint. The actual 99,950,049 full proof and recovered strict
proof are pinned; the original strict unit remains failed. Source acceptance
827ec6a2 and proposal 42f3a8e8 authorize this source only. New namespace, cold Bank,
worker execution, production admission, full PoH and 30,675-position strict overlap
remain required after compiler qualification.

All operations below belong to the controlling conversation. Use the current
445efa30 native / d5e78610 fleet acceptance and 97a34607 release, a genuinely
completed matching v1007+ report, and fresh full-roster fit. Preserve E256, E266,
E212 and all other actual owners. CPUs 6–7 with SMT siblings 70–71 excluded are
proposals only. E229 on 0–3 and E230 on 38–39 retain priority. The new worker must
finish first on the same proposed group. No resources have been reserved.

## Separate Cargo cache

The exact donor is `/var/lib/jetstreamer/horizon231-99950049-retained-parent-build-dec12-v1/verified-drain.json`,
SHA-256 `a0b8a7b0d7948c819e75aea209fbb36bbf2b07f75078d57a996e2e878f4f3860`.
Its original cache is `/var/lib/jetstreamer/horizon230-99641735-parent-cargo-dec10-v1/target.raw`,
device 66305, inode 6275088, size 12 GiB, UUID
482cfde7-ae3e-4b37-944d-d392fc8819ed. The original must still match its actual
last-writer identity, allocation, timestamps and no-consumer scan. A changed
original fails; do not substitute an E229 or E212 cache.

The prepared copy uses a new inode and UUID 78c3d779-e1af-4344-90be-2b63bcb359a9
in `horizon231-99958116-parent-cargo-clone-dec12-v1`. The copy unit gets CPUs 6–7,
1 GiB no-swap RAM, 12 GiB additional disk plus 256 MiB evidence, and a 360-second
maximum; require over 420 seconds before the next report. It checks the complete
seed and pre-UUID clone SHA-256, all 1,986 declared products both before and after
UUID change, and a read-only filesystem check. Copy custody requires actual PID1
success and physical drain. The accepted original is never written.

Set OP to this directory in the published clean operator checkout. R and RH are
the actual current report path and digest; refresh them before each operation.

```sh
sudo -n /usr/bin/python3 -IB "$OP/prepare_clone.py" --stage /home/ubuntu/.jetstreamer-private/231-99958116-parent-clone-preparation-v1 --seal
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99958116-parent-cargo-clone-dec12-v1/controls/clone.py start "$R" "$RH"
```

After actual copy-unit success and drain:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99958116-parent-cargo-clone-dec12-v1/controls/clone.py finish
```

## Parent compilation

Root first creates a separate clean detached compiler checkout of the private
BUILD. This preserves the published canonical source files and the operator
checkout. Bind its absolute path as COMPILE_TREE. WD, WH and WR are the actual
new worker drain, retained executable and recipe SHA-256 values from the worker
qualification; CH is the actual new clone custody digest. No proposed or
synthetic worker or custody receipt is accepted.

```sh
V=/var/lib/jetstreamer
WK="$V/horizon231-99958116-retained-worker-build-dec12-v1"
PK="$V/horizon231-99958116-retained-parent-build-dec12-v1"
CK="$V/horizon231-99958116-parent-cargo-clone-dec12-v1"
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/prepare.py" \
  --revision 54c4e0424910287e903488eb549609ed4367aca5 --checkout "$COMPILE_TREE" \
  --native-release "$V/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json" 97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3 \
  --report-completion "$R" "$RH" --worker-drain "$WK/worker-drain.json" "$WD" \
  --worker "$WK/handback/jetstreamer-historical-worker-v1-6-20" "$WH" --worker-recipe "$WK/controls/recipe.json" "$WR" \
  --source "$V/horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json" 42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7 \
  --donor-drain "$V/horizon231-99950049-retained-parent-build-dec12-v1/verified-drain.json" a0b8a7b0d7948c819e75aea209fbb36bbf2b07f75078d57a996e2e878f4f3860 \
  --released-custody "$CK/custody.json" "$CH" --stage /home/ubuntu/.jetstreamer-private/231-99958116-parent-preparation-v1 --seal
```

The compiler uses 28 GiB RAM including 8 GiB tmpfs, zero swap, the existing
12 GiB clone, 256 MiB evidence and a 900-second maximum. Admission charges only
remaining clone growth plus evidence. Require over 1,080 seconds before the next
report. The exact two frozen/offline Cargo commands and all seven native tests
remain mandatory, including the ignored fixture over genuine retained receipts.
The parent pins the actual new worker digest and exact source proposal at build
time. Compilation does not run a Bank or qualify replay.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$PK/controls/launch.py" run "$R" "$RH"
```

After actual compiler drain, independently rehash all declared native products
from the unmounted clone. This has a fresh fit and 180-second report window on
CPUs 6–7, 1 GiB RAM, zero swap, 256 MiB evidence. It validates source depfiles,
Git/directory watches and the exact retained protocol dependency. E231's donor
actually rebuilt that crate (67c8e7f2 / f48f953b), so an inherited 227 artifact
identity cannot replace it.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation231-99958116-parent-readback-dec12-v1.scope \
  --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- \
  /usr/bin/python3 -IB "$PK/controls/verify-drain.py" "$R" "$RH"
```

After that scope also drains, use the actual verified-drain SHA-256 as PH:

```sh
sudo -n /usr/bin/python3 -IB "$PK/controls/confirm.py" "$PH"
```

The resulting `qualified-parent.json` binds physical compiler and independent
readback closure. Retain all failures and earlier evidence unchanged.

## Offline review

```sh
sudo -n /usr/bin/python3 -IB "$OP/test_metadata.py" -v
sudo -n /usr/bin/python3 -IB "$OP/test_source_watches.py" -v
```

These use source and metadata only. Seven native parent tests, the new worker,
cache copy, compiler, namespace, cold Bank and production are still unexecuted.
