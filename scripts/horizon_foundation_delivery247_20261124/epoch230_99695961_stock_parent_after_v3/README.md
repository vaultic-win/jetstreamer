# E230 diagnostic parent after the V3 worker

Only the coordinator may issue these commands. The original E230 parent package remains the sole clone issuer. Its compiler and readback must stay unused, and the failed V2 worker must remain loaded with its original failure evidence. The V3 successor accepts only compiler and readback roles.

The original clone can run before or after the worker with a separate fresh fit. If the coordinator already has an accepted clone, skip the clone command. Preserve its acceptance SHA, image, inode, UUID and original PID 1 evidence. Never repeat a failed or already issued role. Use the following command only for the original unused clone with more than 450 seconds remaining.

~~~sh
OLD=/var/lib/jetstreamer/horizon230-99695961-stock-parent-v1062-dec13-v1
sudo -n /usr/bin/python3 -IB "$OLD/controls/admit.py" run clone --completion "$COMPLETION_PATH" "$COMPLETION_SHA"
~~~

## Review and sealing

Run the source review from a clean checkout at a published revision containing the additive operator and unchanged worker and parent sources. The worker V3 controls must be sealed before sealing these parent controls. Actual worker and clone acceptances can arrive later.

~~~sh
F=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_parent_after_v3
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
K=/var/lib/jetstreamer/horizon230-99695961-stock-parent-v1065-dec13-v3
/usr/bin/python3 -IB "$F/test_parent.py"
sudo -n env CLOSED_PARENT=1 /usr/bin/python3 -IB "$F/test_parent.py" Parent.test_three_original_metadata_files
/usr/bin/python3 -IB "$F/prepare.py" review --revision "$(git rev-parse HEAD)"
sudo -n /usr/bin/python3 -IB "$F/prepare.py" seal --revision "$(git rev-parse HEAD)" --stage "$D/230-99695961-stock-parent-v1065-dec13-v3"
~~~

The source review reconstructs the original 19 members and 38 Git inputs from 43bce4c6. It reproduces the 47 worker inputs and checks the entire worker role. The new catalog c0b0ad5e changes only the released worker path and the two new unit names. The same sealed wrapper, checkpoint arguments, 2,731 source paths, 1,171 registry inputs, two frozen Cargo vectors, 21 tests and four CLI probes are mandatory. The original E231 cache stays read-only. The successor has no command to create a volume.

## Compiler and independent readback

Supply SHA-256 values from the two real issuer acceptances. The clone reference is the original parent’s `clone/accepted.json`. The worker reference is `/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1065-dec13-v3/worker/accepted.json`. Both are mandatory for each new admission. The coordinator must select the current genuine completion for each role.

~~~sh
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run compiler --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA" --clone "$CLONE_ACCEPTED_SHA"
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run readback --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA" --clone "$CLONE_ACCEPTED_SHA"
~~~

Each role must finish with PID 1 success and complete drain before the next. Each requires its own fresh full V5b fit on CPUs 12–15 with siblings 76–79 excluded. Retain every E227, E231 and E256 owner, controller, guard and held-memory charge. Preserve E229’s exact failure and closed role. Use an observation with the same qualified topology. Reassess before a new phase.

| Role | Service RAM, no swap | Additional controller RAM | Persistent bytes | Cap | Required remaining time |
| --- | --- | --- | --- | --- | --- |
| Compiler | 28 GiB | 256 MiB | 12 GiB less original clone allocation plus 256 MiB | 1,200 s | Over 1,380 s |
| Readback | 1 GiB | 256 MiB | 256 MiB | 180 s | Over 270 s |

The compiler must use the original, unmodified clone allocation and identity. After the compiler has unmounted it, readback must use the recorded post-compiler allocation on the same inode. Both admissions and acceptances reconstruct the original clone and worker issuers in verification mode. Preserve all failure files. Only after an interrupted acceptance with a recorded successful exit can the coordinator use `finish compiler` or `finish readback` with the deployed admission operator. `verify ROLE` rechecks existing acceptance without a restart.

The original recorded 640 bytes from the synthetic ten-leaf test only qualify the worker test environment. Only a genuine parent `readback/accepted.json` can qualify the pair. Historical evidence still requires exact held-input custody, a private namespace, an executable-copy proof, full controls qualification, a guarded replay, all four checkpoints, all thirteen authenticated traces, slot 99695961 transaction 383 and independent one-leaf reconstruction. No historical cause, repair, replay or publication is authorized here.
