# Epoch 227 V6 private scratch startup candidate

This additive source candidate has not run. It preserves the original V4 and
V5 failures, roots and receipts. The actual V5b observation `0d3eea3` shows
scratch mount 542 as ext4 and compact-index parent 537 without noexec; the
failure receipt is `16aacafc`. Seven immutable input mounts passed. Those facts
are checked independently by `failed_v5.py`; they receive no success credit.

V6 has its own unit, host, fixture, tools and prospective production paths. The
compiled visible root remains V1. The original negative V4 and successful V5
EOF prerequisite `be38dd53` remain byte-identical. Both failed hosts are checked
as retained history before preparing the new generation.

`scratch_bootstrap.py` replaces the conflicting systemd scratch mount and exec
exceptions with one explicit mount after PID1 has constructed the private
namespace. It verifies the sealed layout, boot, cgroup, host/private namespace
separation, original alias, seven readonly/noexec inputs and readonly/noexec
index parent. A pre-existing scratch mount is rejected. With exactly the
previous EOF bootstrap capability set it mounts 160 GiB no-swap tmpfs using
MS_NOSUID|MS_NODEV. No unmount, remount or host namespace action exists. The
complete table must otherwise remain byte-equivalent after parsing.

The same PID then runs setpriv to clear all groups and all inherited, permitted,
effective, bounding and ambient capabilities and set UID/GID1000. The dropped
phase independently verifies those restrictions and the effective executable
tmpfs before entering the unchanged guarded runner. The parent still captures
the entire mount table before release, validates descriptor identities and
rejects all extra scratch views and hidden writable backing views. The index
parent has explicit readonly bind and noexec declarations. The inert child
provides the actual executable proof; no source test claims that this has run.

There are 48 sealed members. `profile_draft` binds the exact bootstrap script
and both failed-generation receipts. The matching production source lives in
`epoch227_98265248_production_v6_after266`, uses the same bootstrap and mount
contract, and still requires its own qualified native/collector/fleet controls.
The historical V4 guard is unchanged.

The current helper is byte-identical to shared closed-264 helper
`9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b`
from local commit `c7d74928e`. It requires verified full and strict 264 closure
and its PID1 reconciliation, active exact E212/E266, and E253 independently of
reader-child count. V1046 `d37bc877` and its 104 metadata references pass offline;
V1045 cannot admit this generation. The original full native census, pricing
and fitter bytes remain unchanged. New E231/E256 owners require a further
reviewed adapter before use.

Parent-only preparation, after publishing a clean checkout:

```
sudo -n /usr/bin/python3 -IB SOURCE/prepare_startup.py review --revision REVISION --startup-sha be38dd5344c40df64bb8287dabcb8073391e90c78a16ee1c1d24adfc0cb57c0e
```

Use the returned actual aggregate for separate sealing at
`/home/ubuntu/.jetstreamer-private/227-98265248-inert-startup-stage-dec13-v6-eof5-postscratchfailure`.
The target tools directory is
`/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v6-eof5-postscratchfailure`.
Budget stays CPUs38/44, 2 GiB combined RAM, 144 MiB evidence, 120 seconds plus
90 seconds report headroom. A fresh complete native fit and actual successful
inert fixture/drain are mandatory; source preparation starts nothing.
