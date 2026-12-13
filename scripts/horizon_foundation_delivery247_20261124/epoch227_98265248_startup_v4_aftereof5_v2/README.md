# E227 V4 inert split-storage startup proof

Run only after genuine V4 namespace denial and V5 copied-worker EOF receipts and the new V4 guard acceptance. V1, V2 and V3 source and custody stay untouched. This package uses distinct V4 tools, producer/guard units, startup fixture, production profile and host backing, while preserving the original compiled V1-visible paths.

MountFlags=private is explicit. Before releasing the producer, root checks all original input stamps, canonical metadata read-only/no-exec mounts, the private alias and mount propagation. The original guard-before-exec and guard-before-shell-exit protocol is preserved. Only the existing inert binary executes; this package cannot start the historical worker or replay.

The exact scope is CPU38 for the inert producer and CPU44 for the guard, 512 MiB producer plus 1 GiB guard plus 512 MiB controller, no swap, 144 MiB incremental persistent storage and a 160 GiB virtual scratch ceiling within the producer cgroup. Runtime is bounded to 120 seconds and needs 90 seconds reporting headroom. Fresh pricing must match the currently qualified E212/E264/E253 control generation.

Offline source checks:

    sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_v4_aftereof5_v2/test_v3.py

Parent-only preparation from a clean published checkout:

    sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_v4_aftereof5_v2/prepare_startup.py review --revision REV --startup-sha ACTUAL_V4_NAMESPACE_HANDOFF_SHA

Repeat as `seal --aggregate AGGREGATE --stage /home/ubuntu/.jetstreamer-private/227-98265248-inert-startup-stage-dec13-v4-eof5-after212v2` after reviewing the exact files. This inherits the namespace kit's immutable control binding. Actual inert fixture acceptance and a separately qualified full native/collector/fleet generation remain necessary before any production admission.

The admission inherits the new EOF V5-after212v2 code kit's exact four controls, including active E212 V2 registration. The original V4 negative remains immutable historical evidence and does not supply a current fit. Both startup and EOF use the fresh V2 full roster. Do not use this package before E212 V2 handoff, installation, registration and terminal watcher are verified. The V1-inhibited source remains separate and unchanged.
