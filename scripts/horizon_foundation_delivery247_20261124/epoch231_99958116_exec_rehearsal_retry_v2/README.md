# E231 parent execution and startup rehearsal

These are two separate rejected-argument qualifications for the retained
99,919,375–99,958,116 range. Both require the new parent and the two complete V3
receipts. Neither command constructs a replay plan or grants publication.

The 18 original bindings include three indexes, the original bootstrap, 12
metadata files, the disabled parent image and the disabled worker image.
They remain read-only, nosuid, nodev and noexec. The private bootstrap starts
with noexec on the additional node and unlocks execution on that one separate
root-owned 0555 inode only after the first healthy guard sample. The actor drops
all supplementary groups and capabilities, switches to UID and GID 1000 with
no new privileges, then rechecks mounts, image hash and the guard lease.

The first invocation tests the executable view. The second uses the production
startup file on that same inode and adds read-only, noexec copies of the new
admission and rejection plan to the original 18 inputs. Both exec the exact
node with a single invalid argument. Its compiled parser must emit only the
pinned usage line on stderr and exit 2 before opening any plan. Tokio starts
before async main. The first guard timer stays armed until physical closure.
The controller requires a typed D-Bus timer deadline, at least eight seconds
at release and two seconds of remaining margin before final stop. It rechecks
the retained terminal identity and all consumers before and after stop and
retains the empty nine-entry skeleton under the matching kit by inode.

## Root sequence

Publish the additive commit while preserving ancestry. Run from a clean
checkout of the published revision containing both packages. Use a current
accepted V1048 or later report with the same active native, collector and fleet
receipts. Both phases require more than 180 seconds to the next reporting cut.

```sh
base=scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_exec_rehearsal_retry_v2
negative=268923bded82a2f5f98675db1eb20e6724fab3aca2f36aa7b68a70321a881f22
eof=7d955a757859632d56c0d1efc1cf13af259382942df90e3cac85390c5da4cd35
sudo -n /usr/bin/python3 -IB "$base/prepare.py" --phase parent-view \
  --negative-sha "$negative" --eof-sha "$eof" --revision "$(git rev-parse HEAD)" \
  --report "$report" "$report_sha" --stage "$new_absolute_view_stage"
```

Check the returned prepared.json digest and execute its ordered plans[].argv
vectors. The first three seals cover runtime metadata, five production files,
and the 15 controller files. Execute the returned run vector unchanged.
It performs the new census and locked fit, then seals the single parent
image. Require a genuine successful verified-drain.json and a drained
controller scope before continuing.

```sh
sudo -n /usr/bin/python3 -IB "$base/prepare.py" --phase actor-rehearsal \
  --negative-sha "$negative" --eof-sha "$eof" --view-sha "$actual_view_drain_sha" \
  --revision "$(git rev-parse HEAD)" --report "$report" "$report_sha" \
  --stage "$new_absolute_rehearsal_stage"
```

Verify the new prepared.json, seal its 37-member controller, then execute its
run vector. The 22 additional admission helpers preserve the active E264
closure and current E266 release. The only pricing change is the exact six-CPU
set. Neither controller scope may be CPU-pinned before its fresh fit. The
full fitter includes all tasks, both SMT threads and the 512 MiB controller.

| Phase | CPUs | Excluded siblings | RAM cap incl. controller | HOME | Service |
| --- | --- | --- | --- | --- | --- |
| Parent view | 16, 17 | 80, 81 | 3.5 GiB | 512 MiB | 90 s |
| Actor rehearsal | 16–19, 26, 27 | 80–83, 90, 91 | 195.5 GiB | 24.25 GiB | 90 s |

The 96 GiB noswap scratch cap is charged inside producer memory. Rehearsal
includes the prospective 2 GiB watcher and its CPU in the price. It starts
only the inert actor and protective guard. No later command may substitute
the parent-only result for accepted-actor.json. Revalidate the two results
with evidence.py, using the exact runtime image, sources and profile. A
future replay still requires separate native, collector and fleet admission,
authenticated terminal metadata, the independent full PoH and strict-overlap
verification handoff and a fresh production resource fit.

## Offline validation

Run `sudo -n /usr/bin/python3 -IB "$base/test_exec.py" -v` for 11 tests.
They re-read the genuine V3 control chains and parser Git inputs. Future
records are in-memory test cases only. No test starts a process under the
candidate service, creates a stage, reads payloads or claims a live fit.
