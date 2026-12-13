# Stock observation parent for E230

This operator qualifies the parent from **36073ba2491a2c64700d593f46730076afcd2b68**. Preserve the existing detached checkout at `/home/ubuntu/.jetstreamer-private/foundation230-stock-build-v1062-dec13`. This private revision stays in the ancestry of the restored history. Never publish the private revision as the branch head. The original stock source has exactly seven worker edits and two parent edits, and the restored checkout carries all nine aliases. The source map covers all 2,731 tracked paths, 79,505,453 bytes, the full Cargo lock, 1,171 pinned registry inputs, the original RocksDB archive and the Rust 1.98.0 tools.

The current root coordinator alone may run the following sequence. Use a clean checkout with both the operator and its worker companion at the published tip. The worker companion directory is `epoch230_99695961_stock_after229_v1063`. Its original worker seal stays unchanged. Its additional V2 clock kit must be installed before worker admission. Do not deploy the older standalone v1 clock.

## Placement

Every step separately requires a fresh native V5b census, accepted observation and cycle lock with all incumbent owner, held-RAM and guard charges. CPU 12–15 also excludes siblings 76–79. No reservation is implied. Every step adds 256 MiB to cover its controller. Runtime limits and required remaining time are in seconds, measured against the next eligible observation.

| Step | Service memory, no swap | Persistent allowance | Runtime cap | Remaining time must exceed |
| --- | --- | --- | ---: | ---: |
| Clone | 1 GiB | 12 GiB + 256 MiB | 360 | 450 |
| Worker, separately controlled | 24 GiB | 128 MiB | 1,200 | 1,380 |
| Parent compiler | 28 GiB | 12 GiB less accepted clone allocation + 256 MiB | 1,200 | 1,380 |
| Independent readback | 1 GiB | 256 MiB | 180 | 270 |

The only accepted E229 transition is the exact original producer failure 51c8e3c4 and PID 1 exit df32a20c. Bind the nine original small controls at seal, admission and acceptance. At admission and again immediately before releasing the compiler, require all seven E229 units and timer closed and no verifier launch or output. V1063 may show the original E229 invocation as history. Subsequent observations must show E229 retired. The unmodified current census alone supplies capacity. E227, its controller, E231 and E256 retain their original identity and placement checks, including both remaining replay guards. If any remaining role changes, wait for the new exact adapter. No previous census is an admission.

## Commands

```sh
F=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_parent_v1062
K=/var/lib/jetstreamer/horizon230-99695961-stock-parent-v1062-dec13-v1
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
/usr/bin/python3 -IB "$F/test_parent.py"
/usr/bin/python3 -IB "$F/prepare.py" review --revision "$(git rev-parse HEAD)"
sudo -n /usr/bin/python3 -IB "$F/prepare.py" seal --revision "$(git rev-parse HEAD)" --stage "$D/230-99695961-stock-parent-v1062-dec13-v1"
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run clone --completion "$COMPLETION_PATH" "$COMPLETION_SHA"
```

The clone may precede the worker. It requires the exact original E231 donor drain 621b39d7 and the previous verified copy receipt f65b3bfc. At the named root-owned image, recheck device 66305, inode 75578728, original allocated bytes 5,784,829,952, size 12 GiB, both timestamps, UUID and no consumers. Create a separate non-reflink sparse copy. Hash both images and 1,986 products, change the copy UUID only, verify its filesystem and read every declared product again. Record the actual physical drain before another action. The original stays read-only.

After the V2 worker command returns its **actual** accepted.json reference and both services have drained, use the completion for each current cut. The worker and parent compiler will require separate windows.

```sh
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run compiler --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA"
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run readback --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA"
```

The compiler requires the exact sealed worker, all 19 real tests and its verified drain. Use only the sealed release and test Cargo vectors, no features or network, a private 8 GiB scratch volume within memory and the exclusive clone mounted at `/work`. The 21 exact tests and four bounded CLI checks include the stock candidate-era rejection with no snapshot or opt-in. Readback separately reopens both Cargo streams on the unmounted clone, checks every output and hash, validates source and Git watches and proves any retained protocol alias from both fresh artifact manifests and the original source files. Readback never launches the candidate.

Each `run` verifies its own actual PID 1 success and cgroup drain and publishes one acceptance. `check` needs the same arguments and only inspects prerequisites. `finish ROLE` may complete interrupted acceptance after an actual successful issued exit. It never restarts the service. `verify ROLE` reconstructs the historical proof. Preserve failures and never replay an unchanged failed command.

Only `readback/accepted.json` can qualify this diagnostic pair. A successful pair still requires exact held-input custody, a real private namespace and executable-copy proof, full controls qualification, guarded execution, all four complete checkpoints and thirteen authenticated traces, the original slot 99695961 transaction 383 and the one-leaf discriminator. No historical cause, repair, replay or publication is authorized here.
