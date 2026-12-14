# E230 stock worker V4 and private mount qualification

The V2 worker failed a synthetic trace test in command 14. V3 stopped in its root check for propagation fields before the worker received permission. Its historical evidence does not identify which field triggered that refusal. Keep both failed units, their controls, journals and files unchanged. Keep the original clone at its exact V1 location.

The two V4 services add `PrivateMounts=yes` and `MountFlags=private` to the V3 envelope. They retain the exact 1 MiB noexec, nodev, nosuid, noswap trace tmpfs, the separate 20 GiB work tmpfs and every original trace check. The host diagnostic path must stay absent. Root and the child inspect the same two initially empty filesystems, propagation fields, aliases, mount IDs, namespace, process identity, no-new-privileges bit and five empty capability sets. The child starts as UID and GID 1000 with a private loopback network. It receives no credentials. Each service needs its own root permit after a fresh fit.

The fixture creates only the two empty trace directories after permission. It has no Cargo or worker invocation. The issuer requires its exact success, physical drain, no remaining namespace consumer and a fixture acceptance under these same controls before even considering the worker. The worker retains the original 175-file input set, 16 command vectors, 19 checks, immutable production-source executable and signed 640-byte synthetic proof. Acceptance provides no finding on the historical divergence, no replay admission and no publication authority.

## Offline review

From a clean checkout with the V3 source, the post-E227 adapter and these additive files, use the system interpreter. Review renders the controls in memory. The final optional test reads the exact approved historical V3 metadata.

~~~sh
W=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_worker_v4
REV=$(git rev-parse HEAD)
/usr/bin/python3 -IB "$W/test_worker.py"
/usr/bin/python3 -IB "$W/prepare.py" review --revision "$REV"
sudo -n /usr/bin/env CLOSED_V3=1 /usr/bin/python3 -IB "$W/test_worker.py"
~~~

## Coordinator actions

After publication of the reviewed source, seal only once at unused paths.

~~~sh
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
SERIES=230-99695961-stock-worker-v1066-dec13-v4
sudo -n /usr/bin/python3 -IB "$W/prepare.py" seal --revision "$REV" --stage "$D/$SERIES"
K="/var/lib/jetstreamer/horizon$SERIES/controls/admit.py"
~~~

For each role supply its latest compatible accepted routine completion path and SHA. Choose `PHASE=replay` only with the exact E227 producer, watcher, controller and guards, leaving the automatic terminal dispatch a clean window. Choose `PHASE=after` when E227 has a proven closure and no controller. The post-terminal route permits active strict comparison, both completed verifications, or authenticated closed failure. Full PoH, dispatch, collection and unproved transitions block issue. The original E229 failure, E231, E256, retained mounts, 26 GiB charge and native capacity checks still apply. A historical fixture with a different phase is reconstructed with its original fit.

| Role | Time limit | Required remaining time to next report |
| --- | --- | --- |
| Fixture | 90 s | More than 180 s |
| Worker | 1,200 s | More than 1,380 s |

Each service has CPUs 12–15, siblings 76–79 excluded, 24 GiB with no swap, 256 MiB controller allowance and 128 MiB disk allowance. Each admission uses the shared cycle lock, a new complete census and a final permit check. Serialize these services with other exclusive fits. Run the fixture first.

~~~sh
sudo -n /usr/bin/python3 -IB "$K" run fixture "$COMPLETION_PATH" "$COMPLETION_SHA" --phase "$PHASE"
~~~

After successful fixture acceptance, re-evaluate the phase, available interval and completion before issuing the worker independently.

~~~sh
sudo -n /usr/bin/python3 -IB "$K" run worker "$COMPLETION_PATH" "$COMPLETION_SHA" --phase "$PHASE"
~~~

Use `finish ROLE` only for an interrupted acceptance after recorded success. Retain every refusal for review. Only a later parent issuer bound to this V4 worker can consume its eventual `worker/accepted.json` and the original clone. Never repeat a failed unit or a clone through this route.
