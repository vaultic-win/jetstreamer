# Epoch 264 EOF-only v4 qualification repair

This source prepares one new guarded, zero-frame EOF probe for target 114149276.
The actual v3 negative passed and is reused unchanged:
`/var/lib/jetstreamer/horizon264-114149276-retained-workerless-dec12-v3/verified-drain.json`,
SHA-256 `6736057a55072f9c43b99f20de6724bc1dc83892866cec7e88008fd88a5abdc0`.
No negative fixture is emitted or rerun. The failed v2 guard-read receipt and
failed v3 EOF receipt `1138a979` remain immutable prerequisites, not acceptance.

The v3 EOF stopped before readiness because its mount helper required a literal
scratch mount; systemd had coalesced that mount. V4 follows the successful E230
v4 layout: only mutable parent directories appear in `ReadWritePaths`, and
`ExecPaths` names only `scratch/worker-execution-proof`. The helper observes
systemd's execution mount without self-binding or remounting it. It accepts the
effective noexec parent at RUN or RUN/scratch and requires an exact, distinct,
private ext4 child, rw,nosuid without ro/noexec, an unchanged UID/GID1000 mode0700
directory, and a writable backing superblock. Failure diagnostics include up to
32 mount rows and 16 KiB. The execution child need not have nodev; all eight
immutable source file mounts retain ro,nosuid,nodev,noexec without exception.

The existing private-namespace propagation and eight source-file remounts remain.
All capabilities and groups are dropped before the actor runs. The proven guard
transport freezes the original root:root0400 sample and exposes a byte-identical
root:1000 mode0440 mirror beneath mode2750. Original and mirror are rechecked
after drain. No existing fixture or guard evidence is modified.

The guarded probe copies and hashes the exact 6,511,712-byte worker to a distinct
UID/GID1000 mode0555 inode. It sends zero protocol frames and no Initialize or
replay request, verifies the child's executable, cgroup, namespace, credentials,
capabilities and parent, then requires zero exit and empty output within five
seconds. Its runtime is a new v4 unit and root; production is never admitted.

The original seven inputs, source acceptance, four checkpoint names, cold Bank,
strict overlap, parent node and worker remain unchanged. The future production
placement is CPUs 28–33, guard 34, terminal 35, excluded siblings 92–99, with a 484 GiB
tree cap and 530562678784 total HOME bytes. This source makes no reservation.
The fixture itself retains CPU 28 and guard 34, 2 GiB plus 1 GiB RAM, zero swap, 144 MiB
disk and a 90-second maximum. Root owns fresh full fit, sealing and execution.

## Root preparation after publication

Use the published source revision and integrated tree, plus the latest accepted
native report path and digest. Preparation emits only the new EOF package:

```sh
sudo -n /usr/bin/python3 -IB "$TREE/scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_retry484_eof_v4/prepare.py" \
  --namespace-revision "$REV" --namespace-tree "$TREE" \
  --report "$REPORT" "$REPORT_SHA" --stage "$FRESH_STAGE"
```

This creates inert files only. Inspect and seal the new deployment through the
existing root-owned mechanism. The new kit must not already exist:
`/var/lib/jetstreamer/horizon264-114149276-retained-worker-eof-dec12-v4`.
Its run root is
`/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2-fixture-v4-worker-eof`.
After root admission, the exact qualifier command is:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114149276-retained-worker-eof-dec12-v4/fixture.py qualify 6736057a55072f9c43b99f20de6724bc1dc83892866cec7e88008fd88a5abdc0
```

Production rendering uses the old v3 helper hashes for the genuine negative and
the new v4 helper hashes for EOF. It requires both independently drained proofs,
binds the previous EOF failure, and rejects old positive paths. No compiler
vectors, output source paths or selector lists change with this repair.

## Offline checks

`test_v4.py` has seven tests covering the actual passed negative and failure,
EOF-only preparation, separate and coalesced parents, ten rejected mount mutations,
exact unit settings, strict source flags and production parser gates. The sibling
`epoch264_114149276_production484/test_metadata.py` has twelve composition and
parser tests. All future EOF models remain in memory and are never acceptance.
