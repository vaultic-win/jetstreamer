# E212 automatic verifier and E256 delivery

This source prepares a change to the still-unused verifier for E212 through slot 91,677,935. The parent operator decides when to run it. No receipt, fit, deployment or activation is implied by this checkout.

The original E212 producer, watcher, profile, registration, guards, collector, verifier actor, collection unit and reader remain bound. A separate verification release selects the qualified E256 native and fleet tools. The new package changes only the scope, installation metadata and scope hash in the dispatch command. The existing watcher's success remains the sole trigger. The actor must independently prove closure and obtain a fresh fit. Its full check covers 42,394 positions, 37,000 blocks and 5,394 skips. Strict comparison covers 35,508 positions. The extension covers 6,886 positions, 6,000 blocks and 886 skips.

## Review before use

The operator must be staged from the reviewed source. Run the offline tests before exchanging the directory. They use immutable control records, local Git, synthetic owner and guard conditions, and simulated executable and collector results. The installed actor's real reader, collector, owner and unit checks remain mandatory at operation time.

```sh
SRC=/home/ubuntu/.jetstreamer-private/foundation212-delivery-transition-v1002-dec12/scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_delivery_transition
ROOT=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-delivery256-v1002-dec12-v1
OP=$ROOT/operator/transition.py
sudo -n /usr/bin/python3 -IB "$SRC/test_transition.py" -v
sudo -n /usr/bin/python3 -IB "$SRC/report_template.py"
```

The five build histories preserve 823 prior compiled source files. The two E256 additions bring the restored tree to 825. The E256 build at `942e72394` changed the roster module. The child at `46180d737` restored the original canonical file while preserving an identical delivery copy at `foundation_roster_delivery256.rs`. The verifier checks the full chain through the published revision, `cc88ba81b` and the local tracking tip. Its collector retains all 123 original inputs. Its reader retains 77 compiled paths and 28 comparison paths.

The delivery owner is charged once, including the 32 GiB memory cap, remaining memory growth and 1 GiB of evidence. CPUs 48–51 and siblings 112–115 are disjoint from verifier CPUs 20–21 and siblings 84–85. The E227 controller projection and held RAM checks remain in force. A missing or foreign delivery owner fails validation.

## Parent operation

Coordinate the change with the reporting operator before installation. The first subsequent report needs the adaptation below. Keep the earlier controls, all prior reports and the current production release intact.

```sh
sudo -n /usr/bin/python3 -IB "$SRC/copy_operator.py"
sudo -n /usr/bin/python3 -IB "$OP" prepare 212 592ce80df602f32732743e7f04609ce990d481b65dfd40d5d3e250db93f74e9d
```

Review the emitted reference to `$ROOT/212/prepared.json`. Confirm its hash from the actual bytes. Candidate member digests follow.

| Member | SHA-256 |
| --- | --- |
| Dispatch scope | `f4ebf6db89e5d70081bdd35efd0d38a56f46720ff37939b6138976bdcc4ba337` |
| Verification release | `459c431e590fff9e04281d6fb8aabc2f4469c09bab47ac0c41b185a08b106488` |
| Package installation metadata | `0123d10c34142121975d647e4c7cafb1b276b2acd699990cfff7f7a2ab0f9165` |
| Seal plan | `5c89b1cf8f96df82c3a8dc6c4acc770fab92d1063a04d8a53a75f6f2a6c1e0db` |

Use the actual preparation receipt digest for installation. Reserve enough time for both checks while the producer and watcher are still active. The operation rejects any terminal, previous verifier activity, stale guard, mismatched service or changed protected input.

```sh
sudo -n /usr/bin/python3 -IB "$OP" install 212 "$ACTUAL_PREPARED_SHA"
```

The operator takes the cycle lock, exchanges the directories, retains the original seven files by inode and digest under `/var/lib/jetstreamer/horizon212-91677935-retained-private-verification-v1-retained-delivery256-v1002-dec12-v1`, and reloads the unit definitions. It repeats the actor checks, including the original Rust collector source check, and validates the live watcher and guard. No service is started. If interrupted after the exchange, inspect the retained directories before invoking the same installation command. Reconciliation requires the original active producer and watcher and an unused verification chain. If `phase_event_during_transition` is true, stop and inspect the recorded phase event.

Review the emitted `$ROOT/212/installed.json` and its actual digest. Use this receipt for the following read-only check.

```sh
sudo -n /usr/bin/python3 -IB "$OP" report-evidence 212 "$ACTUAL_INSTALLED_SHA"
```

## First subsequent report

The previous E230 mapping opens the original E212 installation, scope and seal at their former paths. After the exchange it would reject the replacement. The new `legacy230.py` authenticates the retained originals, reproducing the historical E230 mapping of five moves and thirteen references. The new report adds migration evidence while preserving the earlier E212 installation for slot 91,671,049.

Use `report_template.render` on the next report's source strings with the actual installed digest and a new custody filename. The five returned strings are custody, phases, configuration, acceptance and review in that order. The function changes no files. The caller stages the returned programs as a new generation, updates their own path and digest references, and reviews them before normal report execution. The template checks the exact prior custody source and requires each replacement site to match. Reconcile any later drift explicitly.

```python
import runpy

template = runpy.run_path(str(source_directory / "report_template.py"))
sources = template["fixture"](1003)
adapted = template["render"](
    *sources,
    installed_sha=actual_installed_sha,
    old_name="v1003-custody-root-v3.py",
    new_name=next_custody_filename,
)
```

The example takes v1003 as the source for review. Preserve intervening report changes when generating a later version. Do not reuse the fixture's version identifiers for publication.
