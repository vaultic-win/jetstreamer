# Tend the existing coordinator

Use this guide for a supervisor-managed campaign. [The coordinator manual](../../../../generation-supervisor/README.md) covers the CLI and TUI. Check the installed build's help and the matching source revision before relying on a newer feature. The deployed controller, enrolled worker, viewer and repair source can have different revisions. When the local checkout predates a linked file, read it at the corresponding revision with `git show "${revision}:generation-supervisor/README.md"` or use the matching worktree.

## Start from identity

1. Read the latest operator instructions, HOLD or pause, host-local `current_plan.md` and ownership records. Identify the host, campaign UUID, intake, exclusive epoch assignments, external owners and release expiry. A second host needs disjoint authority even if it cannot see this host's locks.
2. Locate the original private state directory, artifact root and service account. Vaultic Foundation uses `$HOME/.jetstreamer-private/generation-supervisor/foundation` for state. Resolve other campaigns from their actual launch records. Confirm the backing filesystem with `findmnt -T` and available bytes with `df -B1`. Avoid printing environment values, full command lines or unfiltered logs.
3. Match the controller to `controller.lock`, the saved generation, boot ID, PID, process start ticks and actual executable digest. Inspect the recorded service or tmux session. A TUI can display cached state after the controller exits. A lock file can outlive its holder. Check the actual lock owner without taking the lock.
4. Set `GS` to the matched executable's absolute path, `STATE` to the original canonical state directory, and `N` to the epoch under investigation. Use saved observations first. Keep output private.

```sh
"$GS" --state "$STATE" doctor
"$GS" --state "$STATE" status --all
"$GS" --state "$STATE" routes
"$GS" --state "$STATE" range
"$GS" --state "$STATE" plan
"$GS" --state "$STATE" explain --epoch "$N"
"$GS" --state "$STATE" disk-inventory
```

For a tmux deployment, `tmux list-panes -s -t generation-supervisor -F '#{window_name} #{pane_id} #{pane_pid} #{pane_current_command} #{pane_dead}'` distinguishes controller and viewer. Check the actual child if the pane runs a shell. For systemd, use the matching user unit and its invocation ID. Use `tui` or an enrolled `connect` endpoint to view a running campaign. Quitting the controller's own terminal can stop the writer.

If the CLI omits a needed correlation, use one short read-only SQLite transaction on the original `state.db` with WAL visibility. Inspect the deployed schema first. Join epochs, effects, tickets and evidence by exact IDs. Compare the original small receipt files and digests. Never edit tables, use an immutable view of a live WAL, copy only the database for recovery, or fabricate a receipt.

## Decide whether useful work is advancing

Compare two existing observations of the same attempt, operation, owner invocation, process start, phase, target and counter definitions. Use elapsed sample time. Reset the comparison across replacements, restarts that change ownership, phase transitions or counter regressions. For example, a replay can keep the same PID and reset its transaction count when warmup ends. Establish a new generation baseline, check the output inode and measure a second generation sample. Missing or stale data means unknown. Zero requires a measurement.

| Question | Evidence to use |
| --- | --- |
| Is the controller responsive? | Match the generation to the lock and live process. Compare `owners_checked`, plan ID and time, latest event and pending effects. Check `routes` for release, pressure, legacy claims and the last admission intent. |
| Is an owner still valid? | Join the guardian, node and worker where applicable to the original order, boot, unit, invocation ID, cgroup and executable. Verify membership and effective limits. An unmatched PID or vanished unit alone cannot release a claim. |
| Is replay advancing? | Report warmup separately from generation. Compare applied entries or slots, transactions and JET bytes. Explain a growing gap between notifications and applied work. Count each epoch once and keep diagnostic work separate. |
| Is delivery advancing? | Use verified stage-specific counters. Local reader ranges can read ahead. Upload tracks acknowledged bytes, readback tracks ordered hashed bytes, public playback can estimate from matched CPU work. Source recheck and final checksum are distinct passes. Require the next receipt. |
| Is there a new landing? | Compare durable landings, authenticated archive and canonical marker, status retirement and both boundaries. Follow [delivery and storage](delivery-and-storage.md) through physical absence and compact proof. |
| Is a repair progressing? | Check the ticket, new evidence, goal, decision, review, diagnostic and release. Track actionable transitions separately from turns. Follow [repair lanes](repair-lanes.md). |

Compute rates per comparable interval. Sum rates across distinct workers, labeling estimates and omitted samples. Avoid dividing totals from mixed windows by one nominal hour. Report stage ETA separately from predicted R2 commit. An estimate, including a plan-only forecast, gives no completion or cleanup credit.

The responsive controller replans on events and about once per minute. Check actual timestamps when a maintenance batch is running. Worker sampling, adaptive concurrency, private operator checks and authenticated publication have different clocks. In execute mode compare the accepted full-range inventory, status inventory, pending report, failures, and each relevant readback. Respect the 1,800-second reporting interval. A requested local status check need not start a new remote audit. Do not install a second timer, revive legacy Foundation reporting or issue independent status writes. Use the existing health schedule and report meaningful changes.

Keep one private plan per host and campaign. At each scheduled observation and on material changes, record the target, actual advancing lanes, expected openings, next eligible work, preparation time, last attempted action, outcome and next prerequisite. Favor sustained verified deliveries. When a lane opens, resolve its first failed gate or advance the next eligible candidate. While full, prepare replacements and investigate blocked work without disrupting active owners.

## When a lane is open

Work through the gates in this order. Check actual eligibility and the next controller action before concluding it is stuck.

1. **Authority.** Check `mode`, pause, drain, pressure, `binding_valid`, `execution_release_current`, remaining release time, assignment and intake. A plan includes future and blocked work. A shadow controller cannot admit production. A paused execute controller can still reconcile statuses and perform eligible cleanup.
2. **Claim.** Check authenticated inventory and status for the same destination, active or staged remote work, imported holds, surviving scopes, unmatched effects, pending handoffs and consumer pins. The absence of a local process does not resolve a remote writer. Investigate stale evidence through the owning controller.
3. **Candidate.** Inspect `lane_policy`, `admission_intent`, `storage_plan`, `last_storage_choice` and per-epoch reasons. Protect live work, advance delivery and favor fitting verified returns. A restore can reserve an opening while bytes are in transit. Check the downloaded volumes, installed manifest, acceptance, scratch cleanup and replay pin. Use other eligible work when a return cannot fit. A preflight or download is preparation.
4. **Inputs.** Check the exact runtime adapter, reviewed manifest, source range, snapshot identity, reader and release pins. With GCS errors, identify the service account context, personal SDK configuration, exact generation, size, checksums and any required Requester Pays project. Distinguish authentication, billing, permissions, missing object and transfer failure. A successful login on one host does not refresh another. Use the established private sign-in flow. Never share codes or tokens. Verify renewal by the controller's pinned metadata check. Leave retained-input work running.
5. **Capacity.** Check `plan`, `routes`, disk inventory, actual filesystem availability, cgroup v2 delegation, pressure, memory events, limits, affinity and map count. Count concurrent growth, staging and repair work once. The relevant constraints can include protected returns, reserved floors and streaming work. An intended removal supplies no free bytes.
6. **Result.** Confirm a new operation, matched owner and advancing counter or record the exact next gate. Investigate a repeated refusal from its receipt. Never start a parallel attempt to bypass the scheduler.

### Explain a concurrency decision

Use [adaptive concurrency](../../../../generation-supervisor/README.md#adaptive-concurrency), [memory accounting](../../../../generation-supervisor/src/memory.rs) and [the planner](../../../../generation-supervisor/src/planner.rs) for the installed version.

- Distinguish target, best proven concurrency, next trial, configured ceiling and forecast slots. With adaptive sizing, raising a proven high takes comparable observations 30–120 seconds apart with the same warmup or generating operations advancing. An idle host or a large disk alone cannot prove a new high.
- Default placement uses distinct physical cores. With `smt_overflow` the scheduler fills idle cores first, may use separate sibling threads across lanes and never assigns one logical CPU twice. Keep distinct physical cores within each lane. Existing orders retain affinity and limits.
- In the 33.33% model, fresh, matched local production generators with a slot and positive anonymous memory train a peak per profile and `(epoch.saturating_sub(1) / 100)` group. Working memory discounts clean file cache while retaining dirty, writeback, shared and unevictable pages. Reserve peak plus `ceil(peak * 3333 / 10000)`, clamped between half and all of the hard cap. Account for current working memory up to the cap. A qualified generating diagnostic can increase its own price and never trains production.
- Reserve the full limit for running warmup, stale samples and unknown profiles. SMT overflow requires the full cold-start allowance for prospective intake or warmup. Running downloads use their own limits. From host `MemAvailable`, subtract floor and outstanding reservations, crediting at most the resident anonymous bytes within each valid local charge. Exclude swap and avoid adding back file cache. Host swap, lane swap limits and actual per-lane swapping are three different facts.
- Reconcile `after_reserves_bytes` against plan free bytes, floors, active growth and storage overlap. Inspect incomplete or unassigned disk inventory. Account for the actual designated mount including nested mounts. Historical host utilization targets and cache ratios cannot override live fit. For an authorized change, verify the release transition with the deployed controller. Leave original worker limits intact.

## Recover the smallest failed component

- **Viewer alone lost.** Reattach to the same writer. Start a viewer only if needed. A missing pane does not justify a second controller.
- **Controller appears offline.** First distinguish an intended stop, maintenance writer, service restart, stale view and failed loop. Confirm lock release, campaign UUID, last generation, controller absence and surviving workers. Preserve DB, WAL, receipts, operations, status records, repair sessions, scratch keys, manifests, release files and original artifact paths.
- **Approved recovery.** Use one original service or one original tmux controller. Reuse the exact executable, identity, state, launch mode, pinned revisions and authorized flags. A bound `--follow` run can activate an existing binding. A fixed `--execute` run needs its original config and digest. Preserve repair, diagnostic, probe, storage and live capture options only where enrolled. Never add `--resume` to clear a saved pause. Verify one new writer, preserved worker identities, owner reconciliation, advancing receipts and no duplicate orders.
- **Unknown outcome.** Reconcile the same UUID and side effects before another request. Never clear locks, reset failed evidence, kill a healthy guardian, edit a binding, or use a new state directory to force a restart. Keep an unresolved operation fenced.
- **Controls.** Requests are generation-bound. Check the persisted result before repeating. Plain shadow accepts only replan. Pause suppresses new admissions. Drain has separate semantics and can stop a live writer. Neither proves physical exit. Resume requires existing authority. A bare `run`, `run --once`, normal `setup` or `init` can take the writer lock and advance generation. None is a status probe.

## Enrollment and changes

For a fresh host use the [replay enrollment guide](../../../../generation-supervisor/README-replay.md), [publishing guide](../../../../generation-supervisor/README-publishing.md) and [storage guide](../../../../generation-supervisor/README-storage.md) from the installed revision. Start paused with separate private state and artifact roots on the designated volume. Verify assignment, executable and source pins, personal login, census permissions, reader equivalence, conditional writes and exact destination before enabling production. Treat binding, controller handoff, publication and release of imported resources as separate decisions. Offline checks do not prove live access. A new binding can activate automatically.

For `1000-tip`, distinguish [moving discovery](../../../../generation-supervisor/TIP.md) from [historical replay and rooted capture](../../../../generation-supervisor/TIP-replay.md). Check the deployed binary supports these commands. Discovery can use public metadata while paused. A finalized chain tip, indexed Old Faithful coverage, actual capture start, observer and publication assignments are independent. A local validator outage requires fresh paired finalized roots, compatible rooted history and restored required monitoring before lifting a hold. Preserve private prefixes. Never infer historical coverage from a healthy tip. Early-access chunks are unverified. Keep live delivery, independent comparison and retirement permissions separate.

For a recurring fault, reproduce the specific refusal with a regression and a neighboring passing case. Fix the shared coordinator in Rust where warranted. For authorized repository work use the configured Git identity, SSH with a loaded identity verified via `ssh-add -l`, and a current `vaultic-win/jetstreamer` `origin/account-updates` base. Preserve unrelated edits and never force-push. Keep permanent production fixes, focused tests and maintained guidance on the shared branch. Omit private operational material and attribution trailers. Test, commit, push and verify remote containment in the same work cycle. Check the [repair rules gate](repair-lanes.md#when-changing-this-skill) before publishing skill changes.

Before admission, fetch the branch and verify every required source revision is contained in it. Match the artifact's actual source, dependencies, features and build provenance to those committed versions. Repeat after a repair. A local commit or deployment seal alone cannot satisfy this check. Qualify the new release and check deployment authority independently. Record the deployed version separately from branch HEAD.
