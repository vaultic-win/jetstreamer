# E227 V3 private-mount guard qualification

This source adds the V3 producer, backing and receipt paths while retaining the V1 and V2 guard routes. The worker-visible path remains V1. It rejects shared, master and propagate_from mount propagation, wrong backing, extra writable aliases, wrong cgroup, and original retained inodes. No accepted V3 guard exists until the real compiler, all tests and PID 1 drain pass.

The historical donor, features, compiler and six exact dependencies remain unchanged. Full qualification expects 95 passing tests and one ignored historical test, followed by 15 exact selectors. The build remains 4 GiB no-swap RAM, 512 MiB tmpfs included in that RAM, 128 MiB output growth, CPUs 38–39 plus excluded siblings, 180 seconds. It must drain with 90 seconds of reporting headroom.

The admission uses the exact E212 joint qualification, actual E212 registration/handoff, direct E264 after212 installation and staged E253 ownership or genuine completion. It requires an accepted report containing those actual owners. A prelaunch report cannot qualify this compiler. All companion sources are separately published and sealed; the shared native source, E253 ownership and E264 worker collector remain unchanged.

Offline source checks:

    sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard_v3_after212/test_v3.py

Parent-only preparation from a clean published checkout, with four actual receipt digests:

    sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard_v3_after212/prepare.py review --revision REV --qualified QUALIFIED --dispatch DISPATCH --handoff HANDOFF --registration REGISTRATION

Repeat as `seal --aggregate AGGREGATE --stage /home/ubuntu/.jetstreamer-private/227-98265248-guard-compiler-stage-dec13-v3` with the same bindings after review. If E253 completed, supply the same `--completion253` receipt in preparation and execution. The new destination is `/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v3`.

Parent-only compilation:

    sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v3/qualify.py run --report REPORT --report-sha256 SHA

`run` admits, launches and collects the one bounded compiler. `collect` only reconciles that exact existing attempt. No replay, namespace fixture, staging, compiler or admission was performed by the source owner.
