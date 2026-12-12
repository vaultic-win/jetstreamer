# E212 verification with the E266 controls

The parent operator can move the unused verifier for slot 91,677,935 directly from the original E212 controls to the accepted E266 native and fleet pair. Leave the earlier E256 migration uninstalled. The existing E212 watcher remains the only dispatch trigger. The producer, both guard records, registration, execution profile, verifier actor, collector, collection service and reader stay unchanged.

The original producer and watcher must still be active. Preparation checks the exact invocations, an untripped guard sample no more than 18 seconds old, no terminal or verification activity, the historical metadata and the actual collector and reader checks. At closure the verifier still needs an independent fresh fit. Its full check covers 42,394 positions with 37,000 blocks and 5,394 skips. The strict comparison includes 35,508 overlap positions and 6,886 new positions with 6,000 blocks and 886 skips.

## Offline review

```sh
SRC=/home/ubuntu/.jetstreamer-private/foundation212-verifier-to266-v1004-dec12/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_to_266
ROOT=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-v1004-dec12-v1
OP=$ROOT/operator/transition.py
sudo -n /usr/bin/python3 -IB "$SRC/../epoch212_91677935_delivery_transition/test_transition.py" -v
sudo -n /usr/bin/python3 -IB "$SRC/test_transition.py" -v
sudo -n /usr/bin/python3 -IB "$SRC/operator_sources.py"
```

The tests use historical controls and local Git. They simulate the live system, binary checks, collector CLI, resource scenarios and post-exchange custody. The seven accepted build histories cover the original E212 trio and the E256 and E266 pairs. The E256 build at `942e72394` and restoration at `46180d737` preserve 823 original inputs and extend the restored set to 825. The E266 build at `2aff9ff02` and restoration at `3a2ffd4a1` retain five exact module copies and extend the restored set to 834. The checks also bind the relocation map, fleet direct contract dependencies, 123 original collector inputs, 77 reader inputs and 28 comparison paths.

The synthetic fitter covers E266 idle, replay, dispatch, verification and collection, each with and without E256 delivery. It preserves the controller projection and charges registered owners once. This compatibility says nothing about the live population. The actual v1004 cutoff recorded an inactive failed E256 uploader. Report each subsequent phase from its own evidence.

## Parent procedure

Review the reporting changes below before the exchange. The copy command writes eight pinned operator files only. Preparation stages the package and writes a verification-only release in the runtime directory.

```sh
sudo -n /usr/bin/python3 -IB "$SRC/copy_operator.py"
sudo -n /usr/bin/python3 -IB "$OP" prepare 212 44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63
```

Check the returned reference against `$ROOT/212/prepared.json`. The following hashes describe deterministic candidates only.

| Candidate | SHA-256 |
| --- | --- |
| Dispatch scope | `84b0090360bdf17601929659b53c2aeaef9b5f8f9fbe2b377955254a36ae58ec` |
| Verification release | `79838495b42a57c1eb59773d8f5913117cd4e5273fa9c003462edc302976ca90` |
| Package installation metadata | `456952753e9863d2f32cbe504512b7fe66754bd2b43efb3f1292f40e19ad3df5` |
| Seal plan | `5a5f3a0603fe49b3edd5392295535a34958fda4c03e9b98fdf93c05930392de6` |

Set `ACTUAL_PREPARED_SHA` to the digest of that checked preparation receipt.

```sh
sudo -n /usr/bin/python3 -IB "$OP" install 212 "$ACTUAL_PREPARED_SHA"
```

Under the shared cycle lock, installation rechecks the unused chain, atomically exchanges the directories, retains all seven prior files by inode and digest under `/var/lib/jetstreamer/horizon212-91677935-retained-private-verification-v1-retained-controls266-v1004-dec12-v1`, reloads the unit definitions and checks the effective configuration and actor again. Only the dispatch scope, package installation metadata and dispatch command change among the five program and control members. This operation starts no service.

If interrupted, inspect the directories and the original chain before reconciling with the same installation command. Reconciliation requires the verifier to remain unused. If `phase_event_during_transition` is true, stop and review the event. Otherwise verify the returned `$ROOT/212/installed.json` bytes. Set `ACTUAL_INSTALLED_SHA` to that receipt's digest. The package's `installation.json` has a separate purpose and digest.

```sh
sudo -n /usr/bin/python3 -IB "$OP" report-evidence 212 "$ACTUAL_INSTALLED_SHA"
```

## First report after the exchange

The original E230 custody resolver reopens E212 installation, scope and seal files at their former locations. Use the new resolver before the next report. It rechecks the retained original inodes and hashes, reproduces E230's five moves and thirteen references, and adds five E212 moves. The new E212 evidence starts with the installation receipt, preparation receipt, archived installation and archived scope. Keep the earlier E212 installation for slot 91,671,049 in its own historical role.

```python
import runpy

template = runpy.run_path(str(source_directory / "report_template.py"))
sources = template["fixture"](1004)
custody, phases, config, accept, review = template["render"](
    *sources,
    installed_sha=actual_installed_sha,
    old_name="v1004-custody-root-v3.py",
    new_name=next_custody_filename,
)
```

The example reads v1004 as source data and returns five strings in memory. Preserve any newer source changes when adapting the next generation. Stage new filenames, update and review all references and hashes, and leave previous reports untouched. The template handles verifier custody only. Bind the report's own E266 native and fleet registrations and actual E256 status independently.
