# E230 diagnostic parent after E227 closes

This operator is for the coordinator. It reuses the one accepted V1 clone and requires a genuine V3 worker acceptance. It leaves all installed controls unchanged. There is no new clone role.

## Choose one route

* While the original E227 producer, controller and guard are all live, the existing V3 parent can still be used with a fresh eligible report and enough time through its physical drain. Avoid crossing the E227 automatic verification dispatch with an unregistered parent.
* After E227 has a terminal receipt and the producer, controller and guard have drained, use **pair** if the V3 compiler and reader were never issued. This V4 route can run the compiler and then the independent reader.
* If the V3 compiler already succeeded and drained but its reader was never issued, use **readback**. This V4R route verifies that compiler acceptance through the original V3 issuer in read-only mode. It has no compiler role. Supply its exact V3 compiler acceptance SHA when sealing.
* If a writer failed, preserve the image and evidence for diagnosis. Neither route can replace an issued writer. Never issue a second reader or run an older package on the same volume after selecting a successor.

The usual E231 replay, its watcher and guard, E256 delivery, E229 failure and the held 26 GiB must all remain accounted for. Every role requires the complete current native census, the existing V5b controls, both E227 dispatcher links and both original collectors. The older E231 projection is used only for membership checks. The full, unmodified census determines the price.

The latest report may still show the original E227 replay if the native census proves its subsequent closure with the same terminal receipt. A later report may show it unavailable while retaining the same registration. The old controller memory charge must be zero and its process absent. The verifier must match the old worker admission, the replacement dispatcher and the expected PID, start ticks and system manager identity. Its 16 GiB memory and 128 MiB disk stay in the price.

Full PoH verification is priced but blocks issue because the following strict comparison needs a fresh census. Outstanding dispatch, collection, pending transitions, missing terminals and unproved disappearances also block issue. Allow a fresh fit during active strict comparison, after both verified drains, or after an authenticated terminal or verification failure with no active verifier. The strict comparison covers 40,250 positions and the full run covers 47,893. No failed E227 outcome counts as successful verification.

## Review and seal

Run from a clean published checkout containing this directory and the V3 parent. The two source reviews run in memory. Use the system interpreter with assertions enabled. The optional archived tests read only the named V1065 reports and use a synthetic observer.

~~~sh
F=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_stock_after227_v1066
D=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
REV=$(git rev-parse HEAD)
/usr/bin/python3 -IB "$F/test_phase.py"
/usr/bin/python3 -IB "$F/test_parent.py"
/usr/bin/python3 -IB "$F/prepare.py" review pair --revision "$REV"
/usr/bin/python3 -IB "$F/prepare.py" review readback --revision "$REV"
~~~

The coordinator selects one mode and seals it in a fresh location. The V3 worker controls must already be sealed. Preserve both the old failed worker and every historical acceptance.

~~~sh
SERIES=230-99695961-stock-parent-after227-v1066-dec13-v4
sudo -n /usr/bin/python3 -IB "$F/prepare.py" seal pair --revision "$REV" --stage "$D/$SERIES"
~~~

For the V3 compiler readback alternative use the following command in place of the pair command. Its compiler acceptance must be the original `/var/lib/jetstreamer/horizon230-99695961-stock-parent-v1065-dec13-v3/compiler/accepted.json`.

~~~sh
SERIES=230-99695961-stock-parent-after227-v1066-dec13-v4r
sudo -n /usr/bin/python3 -IB "$F/prepare.py" seal readback --revision "$REV" --stage "$D/$SERIES" --compiler "$V3_COMPILER_ACCEPTED_SHA"
~~~

## Issue roles separately

Use the SHA of `/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1065-dec13-v3/worker/accepted.json` for `WORKER_ACCEPTED_SHA`. Select the latest genuine report completion path and SHA for each admission. The one V1 clone is bound to invocation `e71ca43588104eaf871b2b1192462a69`.

~~~sh
K="/var/lib/jetstreamer/horizon$SERIES/controls/admit.py"
CLONE_ACCEPTED_SHA=98aa3ade6d2bbd224b9f95dad9c9689dd2d103c2d00707e242be890279d5653b
~~~

Only the pair can issue this compiler.

~~~sh
sudo -n /usr/bin/python3 -IB "$K" run compiler --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA" --clone "$CLONE_ACCEPTED_SHA"
~~~

After genuine compiler acceptance and complete drain, reassess report timing and E227 phase. The selected route can then issue its independent readback.

~~~sh
sudo -n /usr/bin/python3 -IB "$K" run readback --completion "$COMPLETION_PATH" "$COMPLETION_SHA" --worker "$WORKER_ACCEPTED_SHA" --clone "$CLONE_ACCEPTED_SHA"
~~~

Both roles use CPUs 12–15 with siblings 76–79 excluded and no swap. Each requires a separate fit under the normal lock, a second phase check before permission and its own PID 1 success with physical drain.

| Role | Service RAM | Controller RAM | Additional persistent allowance | Limit | Time required before next report |
| --- | --- | --- | --- | --- | --- |
| Compiler | 28 GiB | 256 MiB | 12 GiB less clone allocation plus 256 MiB | 1,200 s | Over 1,380 s |
| Reader | 1 GiB | 256 MiB | 256 MiB | 180 s | Over 270 s |

Use `finish ROLE` only to finish an interrupted acceptance with recorded successful exit, and `verify ROLE` only for an existing acceptance. Both replay the saved phase evidence without requiring the same verifier to remain live.

The qualification keeps all 2,731 private source paths, 1,171 registry packages, two Cargo vectors, 21 parent tests and four CLI probes. Only an accepted reader qualifies the diagnostic pair. The historical cause of E230 slot 99695961 transaction 383 remains unproved. Subsequent work still requires original inputs, namespace and executable-copy checks, guarded replay, all four checkpoints, all thirteen authenticated traces and independent one-leaf reconstruction. This package cannot launch a replay or authorize publication.
