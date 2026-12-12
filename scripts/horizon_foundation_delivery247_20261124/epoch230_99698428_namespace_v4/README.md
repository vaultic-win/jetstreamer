# Epoch 230 retained worker EOF qualification

Only the worker EOF fixture has a new generation. The v3 workerless denial
aa417930 and its kernel trace remain authoritative. V3 EOF 9a8caf2e failed
before guard readiness when the proposed copy path resolved to mount 577,
the noexec scratch directory. Receipt bd86da04 records no guard or worker
start. Preserve both v3 packages and the failed fixture root.

The successful E266 EOF fixture cbd87b12 grants write access to scratch and
reserves ExecPaths for its child. E230 v4 follows that layout. The scratch
parent and four other mutable directories have explicit noexec declarations.
The only exec exception under the fixture is scratch/worker-execution-proof.
It must have a distinct writable ext4 mount with execution enabled, on the
same device as scratch. The ready receipt, root guard gate and worker proof
must agree. UID and GID remain 1000, capabilities remain empty and the six
inputs stay read-only and noexec. Only a copy of the pinned worker receives
EOF. No protocol frames, replay or publication are permitted.

## Offline checks

Run from the source checkout. Tests use historical small metadata and local
Git objects. They do not qualify the v4 kernel mount.

```sh
op=scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_namespace_v4
sudo -n /usr/bin/python3 -IB "$op/test_namespace.py"
```

## Root coordinator commands

Publish a commit containing the operator and original v3 ancestry first.
Verify containment in origin/account-updates. Seal only the new v4 EOF kit.
Keep the stage parent present and the new stage empty.

```sh
set -eu
op=scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_namespace_v4
revision=$(git rev-parse origin/account-updates)
stage=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-next-99698428/namespace-99698428-v1009-dec12-v4
sudo -n /usr/bin/python3 -IB "$op/prepare.py" --revision "$revision" --stage "$stage" --seal
```

Set completion and completion_sha to the current accepted report and digest.
The fixture rechecks the real v3 denial and failure, published old and new
sources, native release 97a34607, 836 prior sources and 77 reader files.
Allow more than 240 seconds to the next report for the 90-second limit plus
150 seconds of headroom. Admission uses a fresh locked fit with CPUs 38
and 39, siblings 102 and 103, 2 GiB producer, 1 GiB guard, no swap and
144 MiB disk. Serialize fresh fits through both unit drains.

```sh
positive=/var/lib/jetstreamer/horizon230-99698428-retained-worker-eof-dec12-v4
denial_sha=aa41793000b2de8bd86e0691edc5a6b1eab1cbca50c8a4224cc76155cda3c12d
sudo -n /usr/bin/python3 -IB "$positive/fixture.py" qualify "${completion:?}" "${completion_sha:?}" "$denial_sha"
```

Retain the v4 verified drain, guard, fit and copied-worker identity.
Production must consume the genuine v3 denial and v4 EOF verified drains
together and qualify its own controls before any separate admission.
