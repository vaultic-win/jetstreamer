# Epoch 230 retained namespace and copied worker

These two serial fixtures qualify the stock 1.6.20 execution route for slots
99,665,645 through 99,698,428. They carry no replay or publication authority.
The 32,784 positions cover 31,100 blocks and 1,684 skips. All 23,727 previous
positions require a separate strict comparison of every record field. No raw
cursor translation is allowed. The new suffix contributes 9,057 positions.

The offline renderer consumes the accepted source build `7ea2e0a2` and proposal
`5fc6fedc`, rechecks the actual `721f54b9` producer and `f5f31215` verifier
receipts, and binds all ten fields at slots 99,665,644, 99,673,304, 99,681,184
and 99,689,371. The original zero-entry Bank `f94abace` supplies the cold
cursor 117325814527. The final retained checkpoint ends at 117404387187.
No new snapshot transfer, independent Bank restore or predecessor replay is needed
for these fixtures. The stock source at `46b4b4ad` documents how the parent
copies the worker and how the worker exits on EOF. The actual installed
binary digests and the earlier private-path denial are pinned independently.

## Mount correction

The v1 negative producer a9e7bef9bbe148beb81c35c34b00c760 failed at the
combined rw, noexec and ext4 assertion before a guard started. The failure
receipt bf8ddbce and seven bound metadata files preserve that event. The
original assertion did not record the missing flag. The previous qualified
fixture paired its writable and noexec declarations at the root. The failed
attempt instead gave its children separate write grants and inherited the
parent noexec declaration.

The v2 producer 7af4e7ab passed the mount and guard checks, then the stock
parent rejected the root-owned 0750 fixture directory. The retained receipt
f89723e2 binds its only exec, guard drain and diagnostic. V3 restores the
qualified 99,689,371 layout for the fresh fixture root and private directories.
The root, state, ledger, scratch, output and receipts belong to UID and GID
1000 with mode 0700. Input and metadata stay root-owned 0550. Both phases
verify directory identity, ownership and filesystem before guard release,
after release and at drain. The stock CLI creates destination-specific
evidence, locks and work under the owner-only state directory.

The new units explicitly pair
the child write grants with noexec on the ledger, state, scratch, output and
receipts. Only the positive worker copy subtree receives a separate exec grant.
The effective mount and superblock flags are checked from mountinfo before
guard release and again inside the child. Both drains preserve those mount
records. The v1 and v2 attempts stay intact.

## Source review

Run from the source checkout. These tests read small historical receipts
and local Git objects. They render in memory and use synthetic process data.

```sh
op=scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_namespace_v3
sudo -n /usr/bin/python3 -IB "$op/test_namespace.py"
sudo -n /usr/bin/python3 -IB "${op%/*}/epoch230_99698428_retained_v2/test_source.py"
```

## Root handoff

Only the root coordinator should perform the following actions. Publish the
isolated commit or a merge containing it, confirm the remote and refresh the
local `origin/account-updates` ref. Set `revision` to a published commit
containing the exact operator bytes. The default below uses the published tip.
The stage must be fresh and the parent must already exist. Both kits use
dedicated paths. If an attempt reaches admission, retain it for review.

```sh
set -eu
op=scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_namespace_v3
revision=$(git rev-parse origin/account-updates)
stage=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-next-99698428/namespace-99698428-v1008-dec12-v3
sudo -n /usr/bin/python3 -IB "$op/prepare.py" --revision "$revision" --stage "$stage" --seal
```

Both kits require the corrected E266 pair `445efa30` and `d5e78610` with
native release `97a34607` and registry `e322117f`. The old controls embedded
in the source acceptance are historical evidence. Each invocation requires
a current accepted routine report from v1008 or later with the corrected pair.
Use the next accepted report with sufficient remaining time. Supply
the exact available completion path and SHA for each phase. Use a newer
completion for the second phase if the reporting cycle changed.

Each invocation checks all nine predecessor build chains, 836 source paths,
77 reader paths, and the two corrected compiler artifacts and systemd drains.
It takes a new native census, locks the shared cycle, applies the exact
`2755ff6a` controller projection and `e38a73d5` full fit, and checks E256 and
E266 as present in that census. The same run checks all incumbent charges,
held mounts and SMT siblings. Each fixture requires CPUs 38 and 39 with
siblings 102 and 103 free, 2 GiB for the producer and 1 GiB for the guard,
zero swap and 144 MiB persistent headroom. It requires more than 240 seconds
until the next reporting boundary, allowing 90 seconds plus 150 seconds.
Keep other fresh admissions serialized until both units drain.

```sh
negative=/var/lib/jetstreamer/horizon230-99698428-retained-workerless-dec12-v3
positive=/var/lib/jetstreamer/horizon230-99698428-retained-worker-eof-dec12-v3
sudo -n /usr/bin/python3 -IB "$negative/fixture.py" qualify "${completion:?}" "${completion_sha:?}"
```

The negative phase runs the real parent in a private namespace as UID 1000.
It verifies all four held source bindings, checkpoint names and worker source
read-only and noexec. The root controller rehashes the writable 15,715,981-byte
slot index before and after. The other held files are checked by full identity
and UID opens. The real parent must report all five snapshot hashes and four
post-bootstrap checkpoints. The only bound-worker exec attempt must fail
with kernel EACCES on the exact path in the terminal diagnostic. Both service
and guard must have matching successful PID 1 events and no remaining cgroup.

Only after reviewing the negative drain, set `denial_sha` to the SHA from
that command's actual `verified-drain.json` result.

```sh
sudo -n /usr/bin/python3 -IB "$positive/fixture.py" qualify "${completion:?}" "${completion_sha:?}" "${denial_sha:?}"
```

The second phase rechecks that immutable drain, trace, guard and original
source identities. It mounts the same sources read-only and noexec, with
execution enabled only for the new scratch proof directory within the fixture.
After the guard releases it, the helper hashes and copies the exact root-owned
0555 worker on device 66305, inode 12294047, size 8972560. The child runs
only from a distinct UID 1000 inode. It receives zero input and no protocol
frames. Its credentials, zero capabilities, cgroup, namespace, parent,
executable, start ticks, zero exit and empty output are mandatory.

Preserve both verified drains, their scope and fit receipts, guard samples,
the retained trace and the copied-worker proof. A future replay profile must
bind both actual drains, preserve the four checkpoints and all predecessor
coverage, and qualify its own controls, automatic full PoH and strict overlap.
CPUs 38 through 45 are an unreserved proposal for that later replay. No fit
or outcome is inferred from the offline preparation.
