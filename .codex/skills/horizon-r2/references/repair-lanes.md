# Tending a stopped epoch

Use the campaign's deployed interface. This is the operator's guide to the protocols in [replay recovery](../../../../generation-supervisor/README-replay.md#investigate-a-stopped-replay). A managed role works only from the packet and instructions the coordinator gives it. This guide grants no access.

## Find the active protocol

| Where the request came from | What the agent can return | Who can act |
| --- | --- | --- |
| [Imported work advisor](../../../../generation-supervisor/src/recovery/agent.rs) with `--repair-source` | A bounded `summary`, `next` and paired `original` / `replacement` strings for the supplied excerpt. Some targets are immutable. | The parent checks the result. An import observation or syntax check cannot release a legacy owner. |
| `--investigate-replay` | Isolated advice on a drained local incident. | The coordinator records the diagnosis. There is no automatic patch or retry from advice. |
| [Dedicated goals](../../../../generation-supervisor/src/recovery/agent/goal.rs) with `--repair-lanes` | One persistent epoch investigation followed by a separate structured decision. | This option permits the coordinator's tested direct merge workflow. A separately enabled diagnostic can reproduce an incident in an isolated workspace. |
| [Optional broker](../../../../generation-supervisor/src/repair/provider.rs) with `repairs.enabled` | One schema-bound diagnosis with a possible single-file unified diff. | Separate sandbox, independent review, operator integration, qualified release and approval. |
| [Independent merge review](../../../../generation-supervisor/src/recovery/agent/review.rs) | Evaluate the exact candidate against the supplied base, evidence and checks. | The coordinator owns validation, publication of tested source and reconciliation of uncertain pushes. |

Keep these modes distinct. An installed binary can support only a subset. Enabling a model, sending private evidence, enabling direct pushes and running a diagnostic each need the applicable authorization. A manager's shell access never transfers to a managed agent.

## Triage from a private terminal

Use the same `GS`, `STATE` and numeric `N` as [coordinator tending](coordinator.md).

```sh
"$GS" --state "$STATE" explain --epoch "$N"
"$GS" --state "$STATE" diagnose --epoch "$N"
"$GS" --state "$STATE" routes
```

1. Match the epoch, attempt, ticket, operation UUID, assigned role and failed phase. For a worker, cross-check the original `ops/<uuid>/order.json`, spawn and owner, progress, `result.json` and `drain.json`. Match the order digest in the result and the result digest in the drain. An older controller generation on the original order can be valid after a restart. A missing result, contradictory wait or unresolved cgroup remains a claim.
2. Check the plan and actual executable hashes separately. Compare runtime, boot, PID and start ticks, unit invocation, snapshot generation and content identity, start Bank, slot-range overrides, profile, memory and diagnostic instrumentation. A path, same base plan or matching branch alone does not establish executable or input equivalence.
3. Use `replay-failure.json` only when bound to this result. Distinguish observed phase from the initial action label. Establish the earliest supported difference and identify the next discriminating observation. Never copy raw evidence into status, chat or a patch.
4. Look for progress of the investigation itself. Compare last decision, source focus, newly supplied evidence, diagnostic status, review and retry basis. A growing turn count and a new due time alone do not constitute a repair. Preserve scheduled backoff. Investigate repeated requests for an unavailable record at the evidence producer.
5. Leave other claims and the failed lane's inputs intact. Check that the scheduler is restoring or admitting other eligible work when capacity permits. Record any real blocker and its owner.

### Distinguish similar symptoms

| Observation | Next evidence and decision |
| --- | --- |
| A node reports a closed channel or unexpected exit | Check recorder conversion, worker response and the first retained error. Process exit and signal describe the observed process. A worker exit status can be absent. Compare recent cgroup event deltas, pressure, free bytes and limits. |
| Input cursor ahead of applied work | Use the typed mismatch's slot, entry, transaction, signature digest, instruction index and expected/actual statuses. Join `worker_execution.matched` only on its checked identity. Neither the highest slot nor a pre-execution wave locates the fault. |
| `InvalidAccountData` where history records success | Check program identity, account order and state, loaded program and runtime at that slot. Separate loader, VM, outer and inner instruction evidence. Missing Bank evidence cannot justify mapping the error to success. |
| Vote or Bank divergence | Compare the opening frozen Bank and predecessor Bank hashes, child transition, applicable features, rewards and account writes. A vote alone cannot prove local state. A PoH blockhash and a Bank hash answer different questions. Equal aggregate balances can hide per-account differences. |
| Apparent capacity failure | Identify the exact exhausted resource and units. A record count, encoded byte bound and cgroup limit have different remedies. Check both count and arena bounds before changing historical type conversion. Include repeated indices and boundary rejects in regression coverage. |
| Snapshot, access, resource, transfer or ownership issue | Resolve the input or operational gate. A late permission error, failed request or older runtime estimate does not justify a compatibility patch. |
| Diagnostic passed the original site | Check complete diagnostic exit, coverage, plan and differences from production. A private archive has no production authority. Return the result to the same incident. |

For a suspected loader mismatch, compare the recorded program and instruction digests separately. In versions that supply it, `finalized_position.loader` identifies a canonical top-level deployment. A familiar account layout cannot prove that. Match the worker's loader step to the same transaction. Buffer handling, native invocation, ELF parsing and verifier rejection imply different checks. Local program length and digest describe the local bytes after the buffer header. Compare deployment capacity separately. Do not request raw program, account or instruction bytes.

## Check the proposed response

**Excerpt advisor.** Use the exact requested schema. Give the shortest supported explanation in `summary` and one next check in `next`, each at most 400 characters. Respect per-epoch constraints. Leave both edit fields empty for immutable evidence or when the edit would affect only a different source revision. An edit must replace one unique, nonempty substring of the assigned excerpt with nonempty code. Reference files are read-only.

**Broker.** Echo the exact ticket, attempt and turn. Use its diagnosis enum. The coordinator normally handles credential failures locally as `access`. If the broker receives a permission failure, its diagnosis is `permission`. Only `replay_bug` and `reader_bug` can accompany a nonempty `patch`. Limit the diff to one enrolled target with the requested headers and context. Keep the patch empty for all other diagnoses. Never change tests in this mode. Resource requests are zero without a corresponding prior exhaustion receipt. Give a justified minimum total free resource in bytes, never an increment or an estimated extension.

**Dedicated lane.** The investigation uses only the native goal operations its controller permits. A final message alone leaves a goal active. For missing evidence, pending work, an edit or no retry basis, the assigned agent uses `goals.update_goal` with status `blocked`, gives a short finding and next step, then ends the turn. No polling or messaging. A separate disposition question takes JSON only, with no tools or further goal changes. Follow the supplied schema even on a resumed turn. Operators inspecting a goal leave its state alone.

| Decision | Required evidence |
| --- | --- |
| `request_more_time` | Specify a materially useful next focus, missing evidence or one proposed change. Edits require `source_allowed` and both exact edit strings. A waiting agent cannot fetch missing evidence itself. |
| `reset_goal` | The investigation goal itself has stalled. A reset cannot restore logs or authorize work. |
| `offload_for_capacity` | The question explicitly reports `pressure=true`. This asks the controller to assess eligibility. It conveys no path or deletion permission. |
| `resolved_retry` | The goal is complete, there is a current matching `retry_basis`, and the evidence supports the retry. Copy its exact `id` into `basis` and its boolean `restart_stage` unchanged. Supply no edit. |

Unless the outcome is `resolved_retry`, use an empty basis and boolean false. Only `request_more_time` may carry an edit. Use the focus that can resolve the uncertainty. Replay handles execution and slot processing, exchange and response cover worker IPC, reader covers decoding, delivery covers the uploader and guard covers incident capture. The supplied target controls the edit.

Report activity only when missing or meaningfully changed. Use a short phrase of at most 64 plain ASCII characters with no private details. A handover, when supported, goes in the designated field, never a file written by the agent. Follow the supplied character restrictions and 2,048-character limit. It may preserve observations and questions only. It cannot replace a signed transaction, worker receipt or retry grant.

**Independent reviewer.** Before review, the controller checks the production rules at the branch tip against the pinned repair revision. Review the candidate against the supplied current source and identify why a fresh installation needs it. For an exact clean permanent edit, `next=approve_permanent` passes it to controller testing. For a correctable conflict or regression use `next=revise_permanent` with a minimal replacement against `current_source`. After failed checks the candidate must actually change. Reject temporary, mixed, uncertain or unsafe edits with `next=reject`. Approval and rejection both require empty edit strings.

## Follow the handback to a result

- **Waiting for a diagnostic.** Verify the original attempt drained, the release enables the diagnostic, and the owner, isolated workspace, resource fit and source are eligible. An advancing diagnostic can outlive its scheduling priority. The current guardian uses a 30-minute inactivity limit. A new observer needs explicit qualification. Do not duplicate a pending diagnostic.
- **Repeated turns.** Compare `turns`, `decisions`, `failures`, `repeated`, `due`, provider delay, review state and the diagnostic identifier and result. A messaging loop can end a turn before disposition. Check that the controller either waits for a running diagnostic or retries under its backoff. A subsequent successful decision can clear failures while the original incident remains unresolved. A long series of requests for the same missing evidence merits an investigation of capture and release coverage.
- **Operator intervention requested.** Only for that state, use `diagnose --epoch "$N" --resume-command` privately. Preserve the printed lock and epoch home. Close the session before any authorized `control recheck`. Recheck can also invalidate the cached GCS check. It cannot force R2 publication.
- **Edit proposed.** Require a supported cause, narrow production scope, failing example, nearby passing control and no weakened safety checks. A hypothesis may justify an investigation, never a bypass. A syntax pass still needs independent review and the [actual merge checks](../../../../generation-supervisor/README-replay.md#what-the-controller-checks). Review the selected archive samples, real reader coverage, exact tested tree and current remote tip. The controller shares one 30-minute budget across initial checks and up to two corrections. A concurrent push requires reconciliation and retesting of outstanding changes. Never force-push.
- **Merge blocked.** Distinguish missing source or SSH access, stale inventory, unavailable sandbox, failed tests, changed production rules and confirmed corruption. For a confirmed alert, use `r2-handoff` for the sampled archive epoch. Keep the alert, byte ranges and identities intact. A failed read alone proves no corruption.
- **Merged, awaiting release.** Check that the fix survived later edits. Qualify the matching artifacts and release under the usual approval process. Keep the old worker, credentials and release intact until a compatible transition. A merge cannot authorize a production restart.
- **Retry offered.** Confirm the same ticket, attempt, generation, intended stage, tested correction, current release and unconsumed grant. [Handback logic](../../../../generation-supervisor/src/repair/handback.rs) distinguishes restarting replay from rechecking preserved output. Recheck the actual successor order, owner and advancing sample. Never synthesize a grant, clear a lock or edit the state database.

## When changing this skill

The import advisor and optional broker receive five literal sections from `SKILL.md`. The dedicated lane gets its own Rust-defined prompt. A skill edit does not update a running goal's instructions. Inspect [the extractor](../../../../generation-supervisor/src/repair/provider.rs), [advisor](../../../../generation-supervisor/src/recovery/agent.rs), [goal](../../../../generation-supervisor/src/recovery/agent/goal.rs) and [merge gate](../../../../generation-supervisor/src/recovery/agent/pull.rs) at the deployed revision.

Keep the five headings unique and exact, LF line endings and the safety section last. The extractor takes everything up to the next level-two heading, including nested sections and code blocks. Keep commands, operational details and authentication settings outside the excerpts. Run the provider tests against the actual file. Check representative responses against the role-specific tests.

Direct merges compare the whole Git tree entry for `SKILL.md` at the pinned repair revision with the branch tip. A changed byte or file mode can block them before review. Before publishing a changed entrypoint, coordinate compatible repair-source revisions on all active writers. Confirm existing source targets still resolve. Compare the enrolled broker blob with the released rules hash when enabled. Preserve the immutable release rules path and digest. A rules change in an execution config can also change runtime and retry identity. Follow the normal approval and qualification gates for a new release. Never edit sealed rules in place.

From a clean checkout use `git ls-tree "$revision" -- .codex/skills/horizon-r2/SKILL.md` for each revision, including the freshly fetched branch. Run the following offline check against the candidate file from the repository root.

```sh
cargo test --locked --offline --manifest-path generation-supervisor/Cargo.toml \
  --lib repair::provider::tests -- --test-threads=1
```

The extractor test checks structure and disclosure limits. Separately test how the rules handle missing evidence, immutable inputs, one permitted fix and an inappropriate request to bypass a check. For an approved release, use a canonical absolute path to a single-link regular rules file without group or other write permission. Hash the exact bytes including the final newline. A shared checkout can be group-writable.
