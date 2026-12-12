# Compatibility of E229 and E230 verification with E212 through 91,677,935

The installed automatic dispatches use the E229 fifth census at `48e3ba873`. It recognizes both verifier chains and the separate E229 strict prefix. It has no route for the new E212 producer, guard, watcher or verification chain. A dispatch taking its fresh census during that replay can therefore refuse admission. That also applies to the original standalone E229 strict prefix launcher.

## Audited source

The pending E212 revision is `34e5dca041e304b1cd86156b13f59461df7dcf13`. Preserve the original production checkout and generate the production manifests there. This compatibility directory is a separate operator package. It adds no compiled input. Its offline review covers 873 distinct previously compiled paths and all 883 expected after including E212 and preserving both old collectors and the reader.

| Installed binding | Paths checked | Changed by E212 | Verification gate |
| --- | ---: | ---: | --- |
| Native 73e4512b | 300 | 3 | Registry source at build revision, actor digest, published ancestry, active owner census |
| Fleet ffa8b3fc | 673 | 4 | Paired release, current inventory |
| E229 collector 42a8ebfc | 119 | 0 | Eight specific current-tip hashes in the actor |
| E230 collector b7826911 | 112 | 0 | Four specific current-tip hashes in the actor |
| Reader 54b6ca9b | 77 | 0 | All hashes plus a separate 28-path Git comparison |

Native changes are `foundation_roster.rs`, `foundation_roster/focused.rs` and `foundation_roster/verification_handoff.rs`. Fleet also changes `fleet/focused_foundation.rs`. See `expected.json` for exact paths, before/after digests, expected actual test names, presets and recorded measurements. `prior.json` identifies 18 original package entries and 29 protected evidence files. `support.json` pins 14 actual helper files, including both controller paths, the E229 strict fitter, its two support scripts and the original E229 launcher. The existing verifier actors check their own launcher source on the published tip. Their native check reads the registry at the build revision and requires published ancestry. Publishing E212 after the E231 drain preserves these checks. Admitting E212 additionally requires a compatible live resource census.

Historical launch-receipt to drain-receipt intervals were 44.188 seconds for native, 45.311 seconds for collector and 147.249 seconds for fleet. Total 236.748 seconds excludes pre-launch fits. These are receipt intervals measured on prior builds. E212 limits remain 180, 180 and 240 seconds with fresh admissions. The dispatch transitions have no measured production time yet.

## Offline review

Run before changing either verifier package. The tests use earlier receipts, Git and in-memory mutations. No new qualification is claimed.

```sh
P=/home/ubuntu/.jetstreamer-private
D=$P/foundation212-compat-v999-dec12/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_dispatch_compatibility
sudo -n /usr/bin/python3 -IB "$D/test_transition.py"
sudo -n /usr/bin/python3 -IB "$D/audit.py" | sha256sum
```

The audit must reproduce `b4fe112b5160e73a90ee08f9a97e3c45fe31b1b2d999d4927ae5d1e3cee2f17b`. The test comparing the structural transition with old E231 artifacts cannot authorize deployment.

## Parent operator sequence

1. Confirm genuine E231 strict comparison and collection drain before publishing any overlapping source. Follow the original [production instructions](../epoch212_91677935_retained/PRODUCTION.md) through all three successful compiler drains, E212 idle verifier installation and startup check. Use the original build revision above. Keep E212 replay unstarted until the next steps are resolved.
2. Authenticate the exact E212 `qualified-controls-handoff.json` digest returned by the production finisher. The adapter also verifies the prepared manifest `781a6801`, all three actual build maps (306/123/679), original comparison maps, all additional exact tests (117/254/51), 78 native registry prerequisites, PID 1 success and physical drain. Keep each existing collector, actor and registration unchanged.
3. Apply the transition only to a still-healthy producer with an unused automatic handoff. Prepare and install E229 first, then E230. Skip a chain already dispatched. If a terminal or dispatch is imminent or already running, keep the old package and wait for actual verifier admission plus dispatch drain or verified closure. The old worker and collector require no new census after admission. Recheck any failed or interrupted chain before admitting E212. An unregistered compiler also conflicts with a dispatch census.
4. Each preparation seals a complete inert sibling. Install rechecks the guard and unused state under the cycle lock, exchanges the whole package, retains all original members at their original inodes, and reloads the unit manager. Only the dispatch argument hash changes in effective unit commands. It neither starts a verifier nor restarts the replay. A detected phase race requires inspection of the retained receipt. Keep all earlier installations and releases.
5. After resolving both handoffs, use the original fresh-fit launch from the E212 finisher. Preserve E229's later, separately timed prefix check.

Set `H212` to the actual E212 handoff SHA. The following commands are for the parent only. Confirm each printed receipt before its dependent command.

```sh
A=$P/queue-audit-20261210.vrXfEf6g
O=$A/unused-verifier-to-retained212-v999-dec12-v1/operator
printf '%s  %s\n' 412b0f0bee884f2bdc7ab5871e4ba58fdb9d8778b928c31a08da2a1246971d00 "$D/copy_operator.py" | sudo -n sha256sum -c -
sudo -n /usr/bin/python3 -IB "$D/copy_operator.py"
sudo -n /usr/bin/python3 -IB "$O/transition.py" prepare 229 "$H212"
sudo -n /usr/bin/python3 -IB "$O/transition.py" install 229 "$PREPARED229"
sudo -n /usr/bin/python3 -IB "$O/transition.py" report-evidence 229 "$INSTALLED229"
sudo -n /usr/bin/python3 -IB "$O/transition.py" prepare 230 "$H212"
sudo -n /usr/bin/python3 -IB "$O/transition.py" install 230 "$PREPARED230"
sudo -n /usr/bin/python3 -IB "$O/transition.py" report-evidence 230 "$INSTALLED230"
```

## E229 strict prefix

The original `strict_prefix.py` always reads the roster from producer release `5893bdc5`. Changing the verification package cannot change this second admission. If E212 will overlap the strict launch, use the separate operator below. The old release stays in the plan and authenticates the original profile and fifth collector. The separate census proof binds the actual E212 acceptance, handoff, current source revision and operator. A fresh complete fit is mandatory. This route works even if E229 full verification was admitted before E212 and never required a verifier move.

After genuine terminal success, full PoH over 15,636 positions and physical drain, the strict matcher uses CPUs 0–1 excluding 64–65, 6 GiB nonswappable RAM, 64 MiB evidence and 1,800 seconds. Preserve the exact matcher and all original preconditions. Collect only after actual drain. Require 7,741 positions, 7,200 blocks, 541 skips and same-invocation success. If strict was already admitted, use its original collector command. E230 already runs its own 15,540-position strict comparison in the same admission as its 23,727-position full PoH.

```sh
P229=5893bdc5a14efe7b2d652cee2518849dfa4bb28a8165f90eeb06542045dd03b8
sudo -n /usr/bin/python3 -IB "$O/strict_prefix.py" launch "$P229" "$H212"
sudo -n /usr/bin/python3 -IB "$O/strict_prefix.py" collect "$P229" "$H212"
```

## Historical reporting references

Use only actual installed receipts. The `report-evidence` subcommand validates custody and prints substitutions and evidence locally. `report_template.render` demonstrates the three possible combinations on the v999 source in memory. Use the same new custody module in the next configuration and phases, preserving both the old and successor references. E229's old installation was `773e13f3`. E230's transition `c877b99c` referenced `d3e9cadc` after `5bd799ad`. The earlier E212 verifier remains bound to its own 91,671,049 registration in the v999 custody source. Separately wire the actual new E212 registration into the next live inventory after launch. Never repoint prior E212 evidence at a new registration. The template covers only the E229/E230 moves. It does not take a sample or publish.
