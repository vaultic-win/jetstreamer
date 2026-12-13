# Guarded inert startup at E227 slot 98265248

This operator qualifies the startup layout only. The exact guard acceptance
must exist before preparation. Its five source digests, seven test commands,
full suite, PID 1 success and invocation-specific drain must all agree.
The original 98257605 fixture supplies an inert sleep binary. Its earlier
post-exit recovery applies only to that earlier fixture.

The input contract requires both the negative namespace fixture and the
independent zero-byte copied-worker EOF fixture. It binds their actual parent
and worker, all seven original input identities, six checkpoints with all ten
fields, the original failed predecessor overlap and its successful recovery.
The next replay must cover 47,893 positions, including 44,900 blocks and 2,993
skips. It must compare the first 40,250 positions with the previous archive
using raw cursors 112109474228 through 112232703399. No cursor translation,
new Bank witness, current overlap, replay or publication is authorized here.

## Review and deployment

Use a clean published checkout that preserves the sibling
`epoch227_98265248_guard` files. The tracked remote must contain this
checkout and the revision used to build the actual guard. Set GUARD_SHA
to the independently reviewed digest of the guard kit's accepted-build.json.
The offline tests read approved small historical receipts and Git source.
They run no service and access no payloads. The separate review and seal
commands also rehash the real guard, parent, worker, inert helper and small
input files. They never launch a service or perform an admission check.

```sh
R=$(git rev-parse HEAD)
P="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_retained"
STAGE=/home/ubuntu/.jetstreamer-private/227-98265248-inert-startup-stage-dec13-v1
T=/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v1
sudo -n /usr/bin/python3 -IB "$P/test_startup.py" -v
sudo -n /usr/bin/python3 -IB "$P/prepare_startup.py" review --revision "$R" --accepted-guard "$GUARD_SHA"
sudo -n /usr/bin/python3 -IB "$P/prepare_startup.py" seal --revision "$R" --accepted-guard "$GUARD_SHA" --aggregate "$REVIEW_SHA256" --stage "$STAGE"
```

Use the aggregate returned by the reviewed first command. An existing
stage, kit, trial directory, compiled replay root or profile is rejected.
Nineteen members are sealed. The profile inputs inside the kit have no
standing authority to launch.

## Root admission

The exact invocation is below. REPORT and REPORT_SHA identify the current
accepted observation. Use the actual 231 registration digest when that lane
is active after the latest observation. If E253 completed since that
observation also provide --completion253 with its accepted completion
digest. A local plugin receipt cannot replace the delivery completion.

```sh
REG231=7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8
sudo -n /usr/bin/python3 -IB "$T/startup-controller.py" qualify --report "$REPORT" --report-sha256 "$REPORT_SHA" --registration231 "$REG231"
```

The native V4 census and full owner, guard, held memory and disk checks
run at admission. The current fit and unit identities are checked under
the cycle lock. The operator uses CPU 38 for the inert fixture and 44 for
its guard, excluding SMT siblings 102 and 108. It prices 512 MiB for the
fixture, 1 GiB for the guard, 512 MiB for the controller and 144 MiB of
incremental resident storage. The 160 GiB virtual scratch mount is charged
within the fixture memory limit. The startup deadline is 90 seconds. The
service runtime limit is 120 seconds with 90 seconds of reporting margin.
Keep concurrent admissions clear of the inert fixture until actual drain.

The workerless runner requires a healthy completed guard sample before
executing the inert program. Root checks the exact inert executable in a
second completed sample. When the inert child exits, the main shell waits
without spawning other tasks. Root checks the original shell and cgroup,
stops the matching timer, waits for any last service invocation to drain,
checks all published sample identities and success events, then releases
the shell. A failed final guard invocation cannot be adopted by this
operator. On success the operator retains the original eight placeholder
and evidence files by no-replace rename, verifies their contents and inode
identity and rechecks the seven external input stamps. It restores an empty
reusable root and publishes the fixture and prepared profile.

Expected receipt paths are
`/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v1/startup-fixture.json`
and
`/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-production-v1/profile.json`.
The optional profile action revalidates the completed fixture and PID 1
receipt without rerunning a service. If a prior step failed, retain the
evidence and inspect the exact failure before taking any further action.
The production launch requires a later independent qualification of every
consumer, an accepted dispatch plan and a new full quote including guard
sampling, dependencies and the watcher.
