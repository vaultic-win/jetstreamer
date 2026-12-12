# Epoch 266 retained namespace v2

This is the source-only replacement for the failed v1 namespace fixture. It reuses
accepted Rust source build `81f05e10150b87e54b8b9b87ad2eea2cf34ca1fc788c40a15c1cb1d9ee18c4fc`
and candidate `f19c36ad4b9da942284dc7cf7d5efa66fc5e3d7e97168022e75916ec57f3eb5b`.
It does not rebuild source or request another bootstrap/ledger payload.

The old namespace kit, root, scope, stderr and failed PID1 evidence remain intact.
V2 uses a new kit `horizon266-115155416-retained-workerless-dec12-v2`, service
`horizon-qualify-266-115155416-retained-namespace-dec12-v2.service`, and runtime
root `qualification-266-115155416-retained-v2`.

`BindReadOnlyPaths=` supports `rbind` and `norbind`, not a `nodev` mount option.
The bounded fixture therefore starts a root bootstrap inside an explicit
`PrivateMounts=yes` service. Before any mount syscall, it checks the current mount
namespace against the launcher's boot-bound PID1 namespace and validates the six
exact existing regular-file bind destinations. It makes propagation private in
that namespace, then applies only `MS_REMOUNT|MS_BIND|MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC`
to those six files. Mount IDs, inode metadata, effective per-mount flags and
private propagation are checked again. No payload is copied and no filesystem-wide
remount is performed. The host namespace is never an allowed target.

The bootstrap capability set is restricted to `CAP_DAC_READ_SEARCH`, `CAP_SETGID`,
`CAP_SETUID`, `CAP_SETPCAP` and `CAP_SYS_ADMIN`. Its proof directory is root-owned,
group 1000, mode 02750; newly created proofs inherit group 1000 without CAP_CHOWN.
The writer fsyncs the individual file and containing directory. `setpriv` then
executes the same-PID inside phase as UID/GID 1000 with no supplementary groups,
zero inheritable/permitted/effective/bounding/ambient capabilities and kernel
no-new-privileges. The inside phase checks all these facts before guard readiness
or running the parent. The genuine worker execve must still fail with EACCES on
the noexec scratch mount, and actual PID1/guard/cgroup/mount drain is required.

Pure tests:

```sh
python3 -IB -m unittest discover -s scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_namespace_v2 -p 'test_*.py' -v
```

Only after the controller publishes this source to `account-updates`, verifies
remote containment, and releases the actual fixture slot:

```sh
sudo -n /usr/bin/python3 -IB /ABSOLUTE/PUBLISHED/CHECKOUT/scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_namespace_v2/seal_namespace.py 81f05e10150b87e54b8b9b87ad2eea2cf34ca1fc788c40a15c1cb1d9ee18c4fc
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115155416-retained-workerless-dec12-v2/fixture.py qualify
```

The second command takes a fresh current full-roster quote and shared admission
lock before running CPU 60 plus guard 61, 2+1 GiB no-swap RAM, 144 MiB disk, and a
90-second fixture bound. Its existing qualified fitter and registered-controller
projection are unchanged. These source tests are not actual namespace or replay
qualification. Production integration must consume the actual v2 verified-drain
receipt and newly measured profile; no v1 namespace success may be substituted.
