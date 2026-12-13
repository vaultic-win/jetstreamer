# E230 diagnostic worker V3

Preserve all 175 sources, catalog 43dcc497, 16 commands and 19 tests. The catalog's old unit remains source provenance. The controller and child require a fresh V3 unit, invocation, PID and cgroup. Keep 3480a268, the V2 clock and failed invocation b8930cf1 with its original PID 1 exit and both physical scans bound by 8d0224e4. Never reset or retry it.

The 24 GiB service cap includes the original 20 GiB compiler tmpfs and a separate 1 MiB noswap, noexec, nodev, nosuid tmpfs over the existing private directory inside the service mount namespace. Mounting this existing ancestor avoids creating the host diagnostic path. The sealed inputs, workspace Git, toolchain and registry remain outside the mask. Only the dropped child creates the two required subdirectories after controller and child independently attest the mount. Require an empty trace through the start of command 14 and the single expected file immediately afterward, unchanged through the retained-worker stdio test.

Preserve the 640 actual bytes in the transcript. Check them against the signed keys, exact order, nominal Token hash and both 10- and 9-leaf Merkle roots. The offline test reconstructs every byte from signed keys and synthetic account data. Synthetic evidence never establishes historical causality. Actual replay needs four checkpoints, all thirteen original traces, the signed vote at transaction 383 of 99695961 and independent one-leaf reconstruction.

Use a clean checkout contained in published restored history. The private build revision stays unchanged. Only the coordinator may seal or run.

~~~sh
L=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_worker_v3
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
K=/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1065-dec13-v3
/usr/bin/python3 -IB "$L/test_worker.py"
sudo -n env CLOSED_V2=1 /usr/bin/python3 -IB "$L/test_worker.py" Proof.test_actual_failure
/usr/bin/python3 -IB "$L/prepare.py" review --revision "$(git rev-parse HEAD)"
sudo -n /usr/bin/python3 -IB "$L/prepare.py" seal --revision "$(git rev-parse HEAD)" --stage "$D/230-99695961-stock-worker-v1065-dec13-v3"
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run worker "$COMPLETION_PATH" "$COMPLETION_SHA"
~~~

Require more than 1,380 seconds to the next cut at release, a genuine compatible report and fresh full V5b fit under the cycle lock. Retain CPUs 12–15 with siblings 76–79 excluded, 24 GiB service plus 256 MiB controller, no swap and 128 MiB disk. E229 failure and closed role, E227 controller, E227/E231 replays and guards, E256 delivery and held RAM remain mandatory. Runtime cap 1,200 seconds plus 180 seconds of custody. V2 took 611.395 seconds to fail at command 14. No estimate for a successful run is asserted.

Acceptance requires PID 1 success, complete physical drain, unchanged host directory and the sealed retained binary. Use finish worker only for interrupted acceptance after success. Preserve the original parent clone. Its compiler and readback require a successor operator consuming the V3 worker proof.
