# Delivery, storage and landing

Fix the repair loan deadline and delivery retry cleanup first. Either can leave the coordinator retrying a step that cannot succeed under unchanged conditions. Counts below come from the Rust control flow. Production frequency was not measured.

## P1. Recovery and custody

### D0. A repair snapshot can be too large to evict under any retry

The [outbound permit](../../src/storage/manage/repair.rs#L871) lasts at most [60 seconds](../../src/storage/manage/repair.rs#L600). After successful remote verification, a fresh batch [records Parked and starts retirement](../../src/storage/scratch/upload.rs#L281). Before saving eviction intent it [rehashes the entire local tree, checks users and calls the lane fence](../../src/storage.rs#L1311). The [Parked fence](../../src/storage/lanes.rs#L517) requires [both permit clocks to remain valid](../../src/storage/manage/repair.rs#L82).

In [scoped maintenance](../../src/engine.rs#L4295), the [scanner](../../src/storage/scans.rs#L89) paces [file reads](../../src/storage/local.rs#L278) at the slowest device limit. For example, 10 GiB at 100 MiB/s takes about 102 seconds. Every fresh permit expires before unlink. [The pending repair preempts other transfers](../../src/storage/manage/repair.rs#L742), and [smaller network batches](../../src/storage/manage/repair.rs#L621) cannot help the local scan. No disk space is freed. The [ticket](../../src/repair.rs#L1295) and [worker enrollment](../../src/engine/routes/worker.rs#L195) also wait on this loan.

Check scan feasibility before suspending the consumer. Separate paced verification from the short mutation permit. Bind completed checks to the immutable manifest under continuous custody and revalidate the full file identities, owner census, pressure and release immediately before eviction. Restart the scan on drift. Test a simulated 102-second scan, a replaced inode and a pause before unlink. Never extend an expired permit or count space before confirmed removal.

### D1. An approved delivery retry can land and still block compaction

[Handback](../../src/repair/handback.rs#L465) allows a longer runtime or a [changed publisher or reader](../../src/repair/handback.rs#L510) for the [same sealed archive](../../src/repair/handback.rs#L599). For example, a guardian can enter delivery, exhaust its runtime before multipart creation, drain, and get an [approved second delivery](../../src/engine.rs#L3198) on the same attempt.

After the second delivery lands, [cleanup selects the winner](../../src/engine/landed/operations.rs#L747), [retires it](../../src/engine/landed/operations.rs#L839), then sends **all** earlier delivery effects through [pre-entry reconciliation](../../src/engine/landed/operations/unentered.rs#L137). That path requires an interrupted-dispatch count, equivalent plans, [a specific lost-job result and event sequence](../../src/engine/landed/operations/unentered.rs#L62), and [no owner, result or delivery journal](../../src/engine/landed/operations/unentered.rs#L6). A drained failure cannot qualify. The [JET can already be gone](../../src/engine/landed.rs#L368), while [reader retirement and cleanup completion](../../src/engine/landed/finish.rs#L57) remain blocked. A [60-second retry](../../src/engine/landed.rs#L471) cannot change that history.

Preflight all predecessors before removing the winner. Add a distinct retirement path for entered failures that proves the original order, owner, physical drain, approved retry, same archive, successor landing and disposition of every upload and marker intent. Keep ambiguous cases held. Retry permanent blockers only when evidence changes. Extend the [pre-entry tests](../../src/engine/landed/operations/tests/unentered_tests.rs#L117) through a legitimate failed-then-landed delivery, interrupted retirement and compaction. Refuse a changed owner, unknown file or unresolved upload.

### D2. A STATUS throttle can terminate publication after playback

The reporter still allows [Readback updates](../../src/r2/report.rs#L139) until [commit intent or receipt](../../src/r2/report.rs#L78). It records a [pending barrier](../../src/r2/report.rs#L1507) under the [commit lock](../../src/r2/report.rs#L1369). A [429 after request journaling](../../src/r2/mutation.rs#L626) leaves that barrier in place. If the uploader next reaches [marker commit](../../../jetstreamer-r2/src/main.rs#L4064), it [exits on the barrier](../../../jetstreamer-r2/src/supervised.rs#L364) despite having saved [successful playback](../../../jetstreamer-r2/src/main.rs#L4025).

Record readiness to commit under the lock and stop proposing fresh updates for this operation. Give the reporter a bounded chance to settle the exact pending request, releasing the lock between checks. Recheck custody, publication authority, pair and deadline before writing. Test a 429 followed by reconciliation, an ambiguous response and an expired lease. Only the first should reach marker creation.

### D3. A retry can spend approval before discovering an unresumable upload

The uploader [records the upload ID and preserves interrupted supervised uploads](../../../jetstreamer-r2/src/main.rs#L2561). The [retry decision](../../src/repair/handback.rs#L702) checks custody but [persists the spent and pending markers](../../src/repair/handback.rs#L822) before [order construction](../../src/engine.rs#L1234) checks the predecessor. A missing destination with a create intent [blocks that check](../../src/r2/journal.rs#L381), even with an exact ID and many completed parts. Ordinary [preparation failure](../../src/engine.rs#L2128) opens [another incident](../../src/engine.rs#L2215) before dispatch.

Check recoverability before consuming the grant and repeat at dispatch. For a known, exclusively owned ID, qualify a resume path using the [epoch 296 precedent](../../../jetstreamer-r2/src/multipart_resume.rs#L25). Match the destination, part boundaries, original completion condition and verified local part digests. Retain full object readback. Test a valid prefix, gaps, changed parts, a foreign ID and a lost create response. An unknown ID must still block.

### D4. Late retries discard completed verification stages

[Recovery](../../src/engine.rs#L1213) can reuse a staged object or verify a committed pair. It starts fresh reader receipts. [Predecessor checks](../../src/r2/journal.rs#L409) can read an earlier playback receipt but return only ownership and commit flags. The [normal supervised command](../../../jetstreamer-r2/src/supervised.rs#L260) excludes special recovery modes. Thus a retry after playback can repeat [local hashing](../../../jetstreamer-r2/src/main.rs#L3770), the [full verifier and local plugin](../../../jetstreamer-r2/src/current_reader.rs#L944), [authenticated readback](../../../jetstreamer-r2/src/main.rs#L3958) and [public plugin playback](../../../jetstreamer-r2/src/current_reader.rs#L1061).

Admit completed stages individually only with verified receipts bound to the drained order, archive identity and digest, reader binaries, source equivalence, boundaries and exact remote version where applicable. Require fresh public verification where freshness is part of the contract. Test interruption after each receipt, then vary one input at a time. An ETag alone cannot establish equivalence.

Keep the independent [guardian acceptance](../../src/executor.rs#L1852), [local hash and remote pair checks](../../src/r2/promotion.rs#L879), [marker reconciliation](../../src/r2/journal.rs#L608) and [precommit source recheck](../../../jetstreamer-r2/src/main.rs#L3994). They protect different custody boundaries. The ordinary authenticated stream uses a [hash-only sink](../../../jetstreamer-r2/src/current_reader.rs#L1051).

## P2. Storage and controller time

### D5. Scratch return prices one local check but performs four or five

[Return pricing](../../src/storage/manage.rs#L945), including [repair loans](../../src/storage/manage/repair.rs#L800), charges two transfers and one local verification. A successful [multi-batch return](../../src/storage/manage.rs#L1946) hashes the staged tree [after download](../../src/storage/scratch.rs#L986) and [before rename](../../src/storage/scratch.rs#L998), the [installed tree](../../src/storage/scratch.rs#L1015), then the installation again [before remote cleanup](../../src/storage/scratch.rs#L1095). Completing inside [restore itself](../../src/storage/scratch.rs#L814) adds a fifth pass. These are [full reads](../../src/storage/local.rs#L271). Subsequent bounded deletion batches use [metadata checks](../../src/storage/lanes.rs#L318).

Price the actual passes. Within one uninterrupted, exclusively held install, reuse the validated manifest with a fresh inode, metadata and directory check where possible. Fully rescan after restart or uncertain custody. Keep the independent pre-deletion verification, [conditional deletion and absence checks](../../src/storage/scratch.rs#L1122), and [repair headroom checks](../../src/storage/manage/repair.rs#L851). Count bytes read in direct and batched returns. Inject a crash after install intent and replace a staged inode before rename.

### D5a. One failed restore request discards up to 768 MiB of verified data

[Transfer workers](../../src/storage/parallel.rs#L28) finish each request and return ordered results. [Restore](../../src/storage/scratch.rs#L833) collects the whole window into a single result before [writing any of its blocks](../../src/storage/scratch.rs#L942). If the fourth [256 MiB volume](../../src/storage/archive.rs#L8) fails, three successful authenticated reads are discarded. [Outbound scratch uploads already preserve successful siblings](../../src/storage/scratch/upload.rs#L204).

Write only the consecutive verified prefix while custody and space checks still pass. Stop at the first error, propagate it, and resume at the first incomplete volume. Keep the final whole-tree hash. Inject faults in positions one and four. Check exact fetch counts, partial-file recovery and refusal on a replaced ETag.

### D6. A landing scan can occupy every free admission turn

[Landing work](../../src/engine/landed.rs#L20) has [priority over handoff, repair and admission](../../src/engine.rs#L4233). A writing archive requires a [full close](../../src/storage.rs#L1243) at the [configured scan rate](../../src/storage/scans.rs#L89). Polling continues, but [a pending inventory audit waits](../../src/engine.rs#L3786) and [live sampling can skip a busy store](../../src/r2/report.rs#L997). Several landings can leave unrelated capacity idle.

Bound scan work per turn, checkpoint only under verifiable file identity and reserve turns for unrelated eligible lanes. Keep mutations exclusive and recheck owners and capacity. The first [unlink already reuses metadata](../../src/storage.rs#L1314). [Partial deletion recovery](../../src/storage/local.rs#L747) must still verify survivors. Test two large landings with one eligible lane, a due report and a mid-scan replacement. Measure admission delay and forbid early disk credit.

### D7. Small forecast changes trigger serial STATUS transactions

[One second of ETA change](../../src/r2/report.rs#L852) defeats [same-owner suppression](../../src/r2/report.rs#L962). [Replans](../../src/engine.rs#L4171) and [report checks](../../src/engine.rs#L3716) can therefore trigger many updates. Each ordinary successful write performs three observations ([initial](../../src/r2/mutation.rs#L495), [before send](../../src/r2/mutation.rs#L552), [readback](../../src/r2/mutation.rs#L660)) plus the conditional write. Each [observation](../../src/r2/live.rs#L320) takes four requests, for 13 per write before retries. The [serial loop](../../src/r2/report.rs#L1665) can [expire the worker poll](../../src/engine.rs#L4205).

Coalesce unsent estimates if the reporting policy allows it. Preserve mandatory refreshes, phase and owner changes, conditional writes and authenticated readback. Bound work per poll and prioritize pending reconciliations. Test one-second oscillation under slow responses with a simultaneous owner handoff.

### D8. One late inventory error discards the range

[Inventory](../../src/r2/live.rs#L347) waits for groups of eight. [Refresh](../../src/engine.rs#L696) accumulates every group and range in memory before [one transaction](../../src/engine.rs#L847). A late failed read loses earlier successes and leaves the refresh due. A slow request also delays the next group.

Use bounded concurrent reads with ordered results and bounded retries of failed reads inside the same census and freshness window. Discard everything on changed ownership or expiry. Test a failure in the last group and a concurrent owner change. Never admit from a partial inventory.

## P3. Recovery delay and bookkeeping

### D9. Orphan cleanup waits for another inventory after a lost confirmation

[Takeover](../../src/engine/takeover.rs#L75) marks an inventory swept once the [audit timestamp](../../src/r2/report.rs#L1644) matches, even if [individual epochs fail](../../src/r2/report.rs#L1757). If a conditional delete succeeds but the [confirmation read](../../src/engine/takeover.rs#L285) fails, the pending request can wait for the next [30-minute inventory](../../src/engine.rs#L858) under unchanged ownership.

Allow a targeted read-only reconciliation of the exact pending intent. Require fresh authenticated absence, unchanged pair, release and intake. Preserve pause and drain gates and the [newer matching inventory requirement](../../src/engine/takeover.rs#L251) for a second delete. Test a lost confirmation followed by absence, stale ownership and a new ETag. Expect one delete.

### D10. Scratch batches revisit completed prefixes

Each [spill](../../src/storage/scratch/upload.rs#L28) starts at ordinal zero and [looks up completed parts](../../src/storage/scratch/upload.rs#L75) again. [Cleanup](../../src/storage/scratch.rs#L1122) does likewise. With [four transfers per batch](../../src/storage/archive.rs#L9), repeated prefix walks can make [journal lookups](../../src/storage/scratch.rs#L426) quadratic in volume count. The bounded paths skip previously verified network work within a generation. [Restore](../../src/storage/scratch.rs#L871) rereads the index every batch, then [seeks over staged blocks](../../src/storage/scratch.rs#L931) and syncs completed files again.

Fetch the next unfinished ordinals from indexed journal state. Validate set identity, contiguous progress and manifest ordering, and retain generation-specific readback. Count lookups across 1,024 volumes, then restart with a missing row and an older generation.

### D11. One unresolved STATUS error retains every campaign inventory

[Inventory evidence](../../src/engine.rs#L860) and [STATUS audits](../../src/r2/report.rs#L1644) accumulate while [cut expiry](../../src/engine/landed/compact.rs#L263) requires an empty campaign-wide failure map. A persistent discrepancy can grow history by two range-wide records per accepted cycle.

Keep the current paired inventory and preserve the exact evidence referenced by pending operations or investigations. Compact unrelated prior rows to authenticated summaries once their references are checked. Test several cycles with one persistent error, then reconcile it and verify retention bounds.

### D12. A compact landing cannot establish which worker succeeded

[Compaction](../../src/engine/landed/compact.rs#L326) preserves pair and boundary digests and [planner statistics](../../src/engine/landed/compact/metrics.rs#L24), then removes the operation and ticket evidence. [Worker repair planning](../../src/engine/routes/worker/plan.rs#L5) checks that landing and takes the proposed fix from the current configuration. It [explicitly disclaims proof of the historical binary](../../src/engine/routes/worker/plan.rs#L52). Reusing a successful fix can require a separate provenance review after local cleanup.

Before pruning, retain a minimal authenticated link from the successful replay order and approved correction through the archive digest to the exact landing. Keep ticket applicability and approval separate. Test a changed configured worker after compaction, an unrelated failure and a legacy landing without this proof. None should gain automatic retry authority.

### D13. Each landing searches unrelated STATUS directories

[Cleanup](../../src/r2/report/retire.rs#L116) derives owned journal IDs from the epoch's receipts. If the epoch has any status events, it also [walks the whole shared directory](../../src/r2/report/retire.rs#L180) to find legacy unsent requests. Even epochs whose requests all have recorded IDs pay for the directory listing and metadata checks on other epochs.

Index each new [operation ID and event digest](../../src/r2/report.rs#L1067) in the pending transaction. Restrict the legacy fallback to epochs without proven full coverage. Keep exact ownership and [per-journal removal checks](../../src/r2/report/retire.rs#L321). Test a fully indexed epoch beside many unrelated journals and a legacy epoch with an attributable unsent request. No unrelated file should change.

### D14. A successful transfer can disappear from planner history

Suppose the first delivery uploads the full archive and fails during playback. The [failure path](../../src/engine.rs#L2418) records no delivery timing. A successor can [prove the original upload](../../src/r2/journal.rs#L398), reuse it and land. Only the [winning operation](../../src/engine.rs#L2473) supplies timings, and [measurement correctly skips its reused object](../../src/engine.rs#L2312). The planner loses the one real upload sample.

After a verified landing, recover that duration only from a uniquely matched predecessor with authenticated, ordered local-acceptance and staging events and the same remote object. Preserve [one sample per epoch and phase](../../src/planner.rs#L1255). Extend the [reuse test](../../src/engine/tests.rs#L1460) with a failed first delivery, a successful retry and a mismatched predecessor. Never credit an imported object or count revalidation as transfer.
