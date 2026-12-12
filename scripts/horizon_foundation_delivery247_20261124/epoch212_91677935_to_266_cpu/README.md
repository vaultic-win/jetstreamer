# E212 verifier transition for the corrected E266 CPU assignment

This procedure upgrades the unused verifier for checkpoint 91,677,935. The original producer, guard, watcher, registration, replay release, collector, reader, verifier actor and collection command remain unchanged. The watcher remains the sole dispatch trigger. At closure the verifier must obtain a fresh fit for 42,394 positions, including 35,508 positions of strict overlap.

## Timing

The authenticated v1005 sample at 15:23:56 UTC on December 12 showed producer `024f341b6d3f4cd8a813d94616f2e1c8` at slot 91,660,290 with 17,645 positions remaining. The measured rate of 2.778 slots per second projected 17:09:48 UTC. The producer's rate of 3.01 projected 17:01:38. Aim to **complete the exchange before 16:30 UTC**, preferably as soon as both builds qualify and before the new E266 replay starts. A sustained 4.45 slots per second would consume that margin.

These estimates come exclusively from saved v1005 evidence, including board 778 and its authenticated status readback. No clock time guarantees safety. Both phases require an unchanged live producer and watcher, a fresh untripped guard, no terminal and an unused verifier. If verification has begun, preserve the existing chain and stop this procedure.

## Review before the exchange

```sh
SRC=/home/ubuntu/.jetstreamer-private/foundation212-to266-cpu-v1005-dec12/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_to_266_cpu
ROOT=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-cpu-v1005-dec12-v1
OP=$ROOT/operator/transition.py
sudo -n /usr/bin/python3 -IB "$SRC/timing.py"
sudo -n /usr/bin/python3 -IB "$SRC/test_prior.py"
sudo -n /usr/bin/python3 -IB "$SRC/test_transition.py"
sudo -n /usr/bin/python3 -IB "$SRC/operator_sources.py"
```

The 34 prior tests use the retained original files at their original logical paths in memory. The 11 new tests use the genuine installed E266 generation, the two reviewed source revisions, the merged source at `11a08c7ca` and simulated future build receipts, PID1 outcomes and package changes. Run these tests before moving the intermediate generation. No test authorizes an exchange or executes the future binaries.

The two corrected private inputs are `foundation_roster.rs` and `foundation_roster/disk230.rs` at `89edde922`. Its restored child `b47db3371` preserves the five original E266 copies and both E256 additions and retains two additional copies. The operator checks all 836 source bindings, the old and new relocation maps, every individual depfile, 138 native selectors, 53 fleet selectors and the new 99-selector native prerequisite. It requires nine distinct build histories. The E212 collector and its 123 inputs stay fixed.

## Parent procedure

The previous installation receipt is `e10cadfdec1648d172b8c0e666afc5ed72ed22856ba54c10cfc68129b327d7bd`. Leave its complete operator directory and the retained original package in place. The previous native release `8ad3e9b3` and its paired fleet are insufficient for the new active E266 placement.

After the new native and fleet controls have passed and drained, set the three variables to the exact approved SHA-256 digests. Under `/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-`, use the `native` and `fleet` directories for their respective `accepted-build.json` files and the `native` directory for `native-roster-release.json`.

```sh
sudo -n /usr/bin/python3 -IB "$SRC/copy_operator.py"
sudo -n /usr/bin/python3 -IB "$OP" prepare 212 "$NATIVE_ACCEPTANCE_SHA" --fleet-sha "$FLEET_ACCEPTANCE_SHA" --release-sha "$NATIVE_RELEASE_SHA"
```

The copy step writes ten pinned operator files. Preparation checks the actual build evidence and the unchanged actor, including the reader and collector source gate, then stages the package. Check the returned reference against `$ROOT/212/prepared.json`. Use that exact digest for installation.

```sh
sudo -n /usr/bin/python3 -IB "$OP" install 212 "$ACTUAL_PREPARED_SHA"
```

Under the cycle lock the installer rechecks the protected identities, guard, unused handlers and watcher. It publishes a separate verifier release, atomically exchanges the two packages, retains all seven intermediate files by inode and digest, reloads PID1 and checks the effective configuration. It starts no service. The only changed program and control members are the dispatch command, dispatch scope and installation metadata.

Both archived directories are siblings of `/var/lib/jetstreamer/horizon212-91677935-retained-private-verification-v1`. The first ends in `-retained-controls266-v1004-dec12-v1`. The intermediate ends in `-retained-controls266-cpu-v1005-dec12-v1`. The 22 original protected records, six support files, both earlier release records and both earlier seven-member packages retain their original identities.

Review the immutable result at `$ROOT/212/installed.json`. A phase event during the exchange requires separate review. After interruption only reconcile with the same approved preparation digest and an independently confirmed unused chain. Never exchange an active verifier or clear its evidence.

```sh
sudo -n /usr/bin/python3 -IB "$OP" report-evidence 212 "$ACTUAL_INSTALLED_SHA"
```

## Reporting after the exchange

The installation digest above refers to `installed.json`, distinct from `installation.json` inside the package. The resolver produces 15 historical mappings, covering five E230 changes and five changes from each E212 generation. It preserves all 13 E230 evidence references and the earlier E212 checkpoint 91,671,049. In E212 evidence, offsets 0 and 1 are the latest installation and preparation, 2 and 3 the original installation and scope referenced by the watcher, and 4 and 5 the intermediate installation and scope.

```python
import runpy

template = runpy.run_path(str(source_directory / "report_template.py"))
custody, phases, config, accept, review = template["render"](
    *template["fixture"](1005),
    installed_sha=actual_installed_sha,
    new_name=next_custody_filename,
)
```

The template checks the five exact v1005 inputs. It changes the operator path, operator digest and installation digest inside the custody helper, then updates the five references in the four dependent scripts. Compose other reporting changes separately and preserve prior reports. Until a verified installation exists, retain the current resolver.
