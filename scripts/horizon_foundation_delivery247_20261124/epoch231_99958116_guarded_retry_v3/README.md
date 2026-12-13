# E231 guarded retry V3 at slot 99,958,116

This source prepares two separate prerequisites for the replacement parent. Neither command starts a replay. Each run requires its own current report, resource check and operator release.

## Recovery after the V2 controller refusal

V2 pinned its controller to the candidate CPUs early. The complete task scan consequently refused admission. The V2 scope exited and the fixture, guard and run root were never created. Keep the full V2 directory unchanged. Both V3 requests authenticate the original refusal, PID 1 records, request, seal and parent confirmation. Preparation and the under-lock recheck also require V2 unit and root absence. No V2 census, projected fit, image or metadata copy can be used in V3.

Require an accepted report at V1048 or later with the current owner set. Leave the controller scope unrestricted during the complete task scan. Do not add CPU options or wrap the controller in a restricted process. It verifies that all 128 CPUs are available on entry, immediately before the complete fit and after it returns. The fitter still examines every task and reserves the entire lifecycle. Only after that check does the controller pin itself to CPUs 16 and 17, then record the fit before creating the producer root. Both kernel denial and EOF require separate admissions and scopes.

## Before staging

* Publish the new directory while preserving the lineage of the private parent revision `4826f26fad5f61c30ce99925ff0ea6eaa35c0fab`, its restored public copies, and the E264 closure operator from `bd1ff17e5f9d134d019145d2cd12be119c10da4a`. Keep the detached fixture checkout clean. The fixture files must match the published tip.
* Finish the V2 compiler, independent unmounted readback and physical confirmation first. Obtain `PARENT_SHA` from the resulting `qualified-parent.json` and `TRANSITION_SHA` from the sealed E264 closure operator. Use the returned receipt hashes. The replacement parent, actual eight test records, both Cargo product manifests, readback unit, original clone and controller transition must all agree. The 1,986 products in the original clone describe its inputs. The output count comes from the two verified manifests.
* Use the current accepted report path and digest. The controller requires the registered E212 and E266 owners, the existing E253 stage, verified E264 closure, and the same admitted native release `151a6008`. A changed roster, controller or release requires separate reviewed admission support. Each run needs more than 180 seconds before the report deadline. Do not overlap any other new admission with either fixture or its closure checks.
* Preserve the interrupted attempt, both prior startup refusals and all original fixture evidence. Each phase has a fresh unit, kit, operator scope and guard. The staged request records thirteen immutable historical controls. Prior successes supply evidence about the old attempt only.

## Workerless kernel check

In the clean published checkout, set `TREE`, `PARENT_SHA`, `TRANSITION_SHA`, `REPORT` and `REPORT_SHA` to the actual values. Use fresh absolute staging directories outside the checkout.

```sh
PACKAGE="$TREE/scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_guarded_retry_v3"
REVISION=$(git -C "$TREE" rev-parse HEAD)
WORK=/home/ubuntu/.jetstreamer-private
PARENT_SHA=59180ae3e1a6f3e90323aaae5ad565f1b4901a61eb38b547c8f2dd4ec764b379
TRANSITION_SHA=b5bb99bbb392ce9b5c5d22e8dbbe0921d8bd4e354a6d02beae20257404946573
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$PACKAGE/prepare.py" \
  --phase workerless --revision "$REVISION" \
  --parent-sha "$PARENT_SHA" --transition-sha "$TRANSITION_SHA" \
  --report "$REPORT" "$REPORT_SHA" \
  --stage "$WORK/231-99958116-workerless-stage-dec13-v3"
```

Check the returned `prepared.json` digest and the referenced deployment plan. Its `seal` array contains the exact Rust deployment command. Execute that command, verify the seal, then use the `run` array as a separate command. The controller has a 512 MiB limit and zero swap throughout. The producer uses CPU 16 and 2 GiB. The one-shot guard uses CPU 17 and 1 GiB. Admission excludes SMT siblings 80 and 81 and accounts for 512 MiB of persistent growth. A 96 GiB private noswap scratch filesystem is a size limit inside the producer's memory cap. The service time limit is 90 seconds with 90 seconds of reporting headroom.

The service must see 18 exact read-only, noexec, nodev and nosuid file bindings. It remounts only in its private namespace, then drops all capabilities and supplementary groups and runs as UID and GID 1000. The controller validates the first guard sample and releases the actor. Both direct execution attempts must return kernel EACCES. The service cannot qualify a worker launch in this phase.

Wait for the controller to exit. Record the digest of `/var/lib/jetstreamer/horizon231-99958116-workerless-retry-dec13-v3/verified-drain.json` as `NEGATIVE_SHA`. The producer and guard must have PID1 success and physical closure. The controller checks the private namespace and open references, then retains the exact empty root skeleton under the kit using a no-replace rename. The node, worker and twelve metadata copies stay in the first kit for reuse. There is no snapshot or index copy.

## Guarded copied-worker check

Use the current report pair again, updating both together if a report intervened.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$PACKAGE/prepare.py" \
  --phase worker-eof --revision "$REVISION" \
  --parent-sha "$PARENT_SHA" --transition-sha "$TRANSITION_SHA" \
  --negative-sha "$NEGATIVE_SHA" --report "$REPORT" "$REPORT_SHA" \
  --stage "$WORK/231-99958116-worker-eof-stage-dec13-v3"
```

Verify the new `prepared.json`, execute its `seal` command, and execute its `run` command after reviewing the resulting seal. The positive check requires all 18 identities from the negative check and its original workerless controller to be inactive. It reuses the parent’s hash-copy execution method from `historical.rs` at `b703a57f`. After guard release the actor copies only the historical worker to an executable, distinct scratch inode, verifies both identities, waits for two consecutive exact child observations and closes stdin without writing any frame. The child must exit with status zero, produce empty stdout and stderr, and be reaped within the five-second proof budget. The controller requires a new PID1-backed physical drain and retains the second empty skeleton separately.

The final receipt is `/var/lib/jetstreamer/horizon231-99958116-worker-eof-retry-dec13-v3/verified-drain.json`. Its validator recursively checks the workerless receipt, parent, historical controls and both sets of guard and mount evidence. A refusal or interrupted run leaves evidence in place. Use a reviewed new generation if a retry is needed.

## Remaining work

These two checks leave the parent executable view and a rehearsal of the exact production actor pending. Reuse `actor_views.py` and the original 18 bindings in that preparation. Production controls, admission, protected replay, full PoH, all 30,675 positions of strict overlap and any publication require their own evidence.

## Offline tests

From this directory, use the privileged metadata reader for the approved small, immutable controls.

```sh
sudo -n /usr/bin/python3 -IB test_parent_gate.py -v
sudo -n /usr/bin/python3 -IB test_fixtures.py -v
sudo -n /usr/bin/python3 -IB test_recovery.py -v
```

The tests construct future parent and fixture outcomes in memory. They do not inspect live services, read payloads or execute the worker.
