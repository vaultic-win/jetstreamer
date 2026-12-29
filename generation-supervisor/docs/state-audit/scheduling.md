# Scheduling, retries and live capture

Static review of the coordinator and its Rust workers. The findings are ranked by the work at risk and whether the scheduler can recover unaided. Test cases below are proposals. No incident frequency or measured savings are inferred.

The controller [polls existing orders](../../src/engine.rs#L4129) before [ordinary admission](../../src/engine.rs#L4272). A [successful diagnostic](../../src/engine/diagnostic.rs#L415) records a private result. The controller [queues candidate archives for separate verification](../../src/engine/diagnostic.rs#L476) while retaining the original failure. A production replay needs a [verified archive](../../src/engine.rs#L2352). A remote pair can establish [delivery completeness](../../src/state.rs#L360) without authorizing a local landing or cleanup.

## High priority

### 1. A late pressure yield can discard a successful producer exit

[Relief](../../src/engine/relief.rs#L117) checks the producer, commits a decision, then publishes the request. The child can exit successfully during that gap. The [guardian accepts exit zero](../../src/executor.rs#L1593), but the same request still trips the scoped [scan guard](../../src/executor.rs#L949) during [archive verification](../../src/executor.rs#L1845). The result has exit zero, an error and no safe archive. It fails [yield confirmation](../../src/engine/relief.rs#L136) and goes to [repair](../../src/engine.rs#L2422). The files survive but the epoch may repeat production.

Limit the request to its live producer. After a proven clean exit and descendant drain, finish verification under the existing identity, resource and deadline checks. If verification cannot run safely, retain a separate pending verification step. Test a matching request arriving between the last live check and exit zero. Also test a real kill, an expired deadline and an altered archive.

### 2. An occupied destination can still get a new replay

After download, another publisher can complete the remote pair while Warmup waits. [Inventory refresh](../../src/engine.rs#L722) updates the label for a pair or a lone archive but [leaves the allocated phase unchanged](../../src/engine.rs#L828). [Enrollment](../../src/engine.rs#L1013) skips them, yet [dispatch policy](../../src/storage/policy.rs#L74) still allows the existing phase. [Matching or absent status](../../src/r2/report.rs#L1697) can clear reporting. The controller can [start replay](../../src/engine.rs#L1212) and discover the conflict only at [delivery](../../src/engine.rs#L1270).

Recheck the accepted inventory before new ordinary source work and replay. Park conflicting rows for reconciliation with their local claims intact. Preserve running work, explicit E256 recovery, private audit authority and fresh delivery checks. Test an inventory change after Probe and after Download, with both status records absent. Expect no new production, overwrite or synthetic landing.

### 3. A single failed CAR audit can strand a live landing

Even a transient Probe failure with a valid [drain](../../src/engine/corroborate.rs#L270) makes the run [settled](../../src/engine/corroborate.rs#L75). [Commit](../../src/engine/corroborate.rs#L329) clears the active order without an archive. Every [later tick](../../src/engine/corroborate.rs#L669) skips that epoch. [Comparison](../../src/engine/stream.rs#L557) and [retirement](../../src/engine/landed.rs#L45) consequently cannot complete. There is a second permanent block if the [immutable capture binding](../../src/tip/capture.rs#L459) omitted its optional comparator. [Grant validation](../../src/tip/capture.rs#L87) allows it, but [retirement requires it](../../src/engine/live_retire.rs#L176).

Report missing comparison prerequisites before delivery. Allow a separately reviewed comparator attachment and bounded successor audits for classified, physically drained transient failures. Preserve the failed chain, original landing and independent workspace identities. Test failed Probe, restart, renewed credentials and a disjoint successful audit. A lost owner, disputed comparison or changed receipt must still block cleanup.

### 4. Ordinary orders can outlive the ownership window checked at admission

[Plan and inventory checks](../../src/engine.rs#L1879) and the [runtime plus 125 seconds](../../src/engine.rs#L2046) check precede allocation, executable verification and potentially slow [remote inspection](../../src/engine.rs#L1231). The [issue timestamp](../../src/engine.rs#L2119) comes later. The [commit](../../src/engine.rs#L2162) lacks a final ordinary freshness check. The [worker](../../src/executor.rs#L1873) checks order age, so an order can be fresh even after preparation consumed its release margin.

Recheck the binding, generation, inventory, plan, fit and remaining lifetime before committing. Preserve allocated IDs on deferral. Follow the [diagnostic](../../src/engine/diagnostic.rs#L805) and [audit](../../src/engine/corroborate.rs#L738) checks. Advance a fake clock past each cutoff during preparation and assert no effect, grant consumption or duplicate allocation.

### 5. Planning and restore can spend disk reserved for live work

[Admission](../../src/engine.rs#L1646) charges [capture and the independent audit](../../src/engine/stream.rs#L32). The [forecast](../../src/planner.rs#L2145) builds capacity from host totals and epoch jobs. [Storage pressure](../../src/storage/manage.rs#L467) likewise counts epoch owners. Capture and audit use separate records. A [restore](../../src/storage/manage.rs#L825) can therefore fit its own calculation while consuming the remaining growth allowance of a live writer on the [same volume](../../src/tip/capture.rs#L426). A later floor stop can waste work.

Use one reservation snapshot across forecast, storage and admission. Include outstanding growth once and account for transfer overlap in [writer placement](../../src/engine/stream.rs#L396). Test a restore fitting only when the audit is omitted, then drain that audit and recompute. Keep runtime floors independent of forecasts.

### 6. A restart can leave a finished audit waiting for its old release

After expiry or failed binding validation, [the main loop](../../src/engine.rs#L4078) continues polling ordinary orders but sends [only an enabled release](../../src/engine.rs#L4134) to the stream. [Pending audits](../../src/engine/stream.rs#L415) need that release, a matching reader and the [original image](../../src/engine/corroborate.rs#L610) before polling. A changed controller can leave a physically finished order occupying a lane and blocking [drain](../../src/engine/stream.rs#L371).

Separate collection from new placement. Authenticate the persisted order, ownership and original image under explicit adoption rules. Keep unresolved ownership fenced. Test pause, expiry and a changed image between physical exit and collection. A qualified collector should record one closure without starting another stage.

### 7. A sealed bootstrap can be charged twice

The staged file already reduces free space. [Fit](../../src/engine.rs#L1585) verifies its identity but uses the [ordinary stage charge](../../src/engine.rs#L1806). [Planned and Preflight](../../src/planner.rs#L896) reserve the full snapshot again, as does Acquire before fresh progress. This can prevent even Probe. The [guardian](../../src/executor.rs#L1388) reads the file and [renames it on the same mount](../../src/replay/files/handoff.rs#L168).

Price verified same-mount handoffs by incremental allocation in admission, forecasts and storage. Keep metadata, attempt, digest and install-intent checks, plus staging and disk floors. Test with room for staging but no second snapshot. A changed inode or mount must fail. An ordinary download and a diagnostic copy must retain their full charge.

## Medium priority

### 8. Blocked jobs reserve disk ahead of runnable work

[Dispatch order](../../src/engine.rs#L1895) includes planned start. [Queue precedence](../../src/engine.rs#L1512) omits it. [Pending disk charges](../../src/engine.rs#L1756) also include rows skipped for [retry or cleanup](../../src/engine.rs#L1991) or insufficient ownership time. For example, with 45 GB left after hard reservations, a Warmup awaiting renewal can reserve 32 GB and block a 25 GB intake under [default limits](../../src/planner.rs#L187). A [preferred restore](../../src/engine.rs#L2026) can even [advance a download](../../src/storage/manage.rs#L1594) before checking the replay window.

Share the ranking and static eligibility checks across dispatch, queue protection and preferred restores. Test that example, inverted start and age order, then renewal. Keep commitments for active owners and in-flight returns.

### 9. One failed object check can block unrelated intake

[Login refresh](../../src/engine.rs#L558) prefers the lowest idle assigned epoch, including Warmup. It runs [object preflight](../../src/auth.rs#L374) and [records every failure globally](../../src/engine.rs#L582). A stale object generation for A can repeatedly block [Probe and Acquire for B](../../src/engine.rs#L1427). The [synchronous refresh](../../src/engine.rs#L4261) also delays the next controller poll by up to [45 seconds per SDK command](../../src/auth.rs#L233).

Prioritize pending source operations. Separate proven object-specific errors from login, billing and ambiguous failures. Keep mandatory personal account checks and exact per-object preflight. Test an unavailable A and valid B, then a revoked account blocking both. Bound refresh work independently of owner polling.

### 10. Pressure selection can stop the wrong writer and force reacquisition

[Victim ranking](../../src/engine/relief.rs#L17) prefers diagnostics and uses [resident disk bytes](../../src/engine/relief.rs#L97). A stationary diagnostic can be stopped while a smaller producer keeps growing. The [ranking test](../../src/engine/relief.rs#L175) even selects a one-byte diagnostic over a producer large enough to cover a 200-byte shortage. Stopping the diagnostic frees no guaranteed disk space. A [confirmed production yield](../../src/engine.rs#L2397) normally [archives and clears the assignment](../../src/engine.rs#L3105). A [transport retry](../../src/engine.rs#L3216) can do the same. Ordinary input must be reacquired. A one-attempt [bootstrap pin](../../src/replay/files/handoff.rs#L37) blocks [reenrollment](../../src/engine.rs#L1095) until separately reviewed.

Rank avoidable growth from fresh samples, retain the one-victim limit and measure relief before another stop. Report the required source renewal immediately. Consider reusing only independently revalidated immutable inputs under a fresh assignment. Test stationary versus growing output and a yielded bootstrap across restart. Preserve the [reviewed-attempt hold](../../src/engine/tests.rs#L1486) and [parking controls for partial output](../../src/engine/tests.rs#L1521).

### 11. Successive storage batches can starve tip discovery

The [tracker](../../src/engine.rs#L4035) checks for an empty maintenance slot before [joining the previous batch](../../src/engine.rs#L4054). [MoreParts](../../src/storage/manage.rs#L1812) resets the delay, so [another batch](../../src/engine.rs#L4287) can occupy that slot before the next iteration. Even a finished probe can sit uncollected. A head older than [180 seconds](../../src/tip/capture.rs#L955) blocks writer restart.

Give the tracker one turn after joining and before starting the next batch. Test a continuous multipart transfer with a completed poll. Preserve serialized range expansion, lease checks and the authenticated inventory requirement.

### 12. Discovery order delays assigned work

[Eight probes per poll](../../src/tip/discovery.rs#L125) cover the full historical range, newest unseen first. With 800 unseen epochs, the oldest assigned epoch waits at least 99 [one-minute intervals](../../src/tip/discovery.rs#L411) even when intervening rows need no work. A [ready observation expires](../../src/tip/discovery.rs#L186). Separately, [range growth](../../src/tip/discovery.rs#L417) invalidates the current inventory and can defer all ordinary admission until the [next 30-minute cycle](../../src/engine.rs#L3731).

Give assigned demand, pending audits and recent holes a fair share of the existing request budget. Test one old assignment among 800 rows and continuous tip growth. Show the next eligible inventory time. Never infer coverage of an extended range from the previous cut.

### 13. Pausing at live handoff can repeat two archive reads

[Preparation](../../src/engine/stream.rs#L605) measures the [whole source](../../src/replay/checks/live.rs#L151) and stages a private copy. [Collection](../../src/engine/stream.rs#L463) consumes the completed result before checking pause, authority and inventory freshness. If any check defers handoff, the next attempt measures the source again and [hashes the existing copy](../../src/engine/stream.rs#L230). The copy stays private.

Keep a pending result through a temporary pause. Recheck authority, receipts and both immutable file identities before adoption. Require full verification after loss of custody. Test a pause immediately after staging, then resume with unchanged files and with a substituted copy.

### 14. One failing `.live` manifest can monopolize the publisher

[Early access](../../src/engine/stream.rs#L633) starts at the first epoch and [stops after selecting one](../../src/engine/stream.rs#L791). A repeated remote conflict leaves the older epoch eligible. Each retry can [verify the entire closed prefix](../../src/tip/progressive.rs#L319) before discovering the [same conflict](../../src/tip/progressive/remote.rs#L67). Later epochs wait even for private spooling.

Track per-epoch backoff and rotate eligible work. Separate sealed local progress from replication. Test two epochs with a persistent conflict on the older one. The newer epoch should advance while the old manifest stays untouched. Preserve conditional writes, prefix verification and the unverified status of early data.

### 15. A finite capture keeps reserving resources after completion

[Capture load](../../src/tip/capture.rs#L459) restores the persisted plan even without a new live-plan argument. [Writer drain](../../src/tip/capture.rs#L932) removes owner and intent. Even when the entire finite range has closed, the [reservation](../../src/tip/capture.rs#L182) remains charged to ordinary work and [CAR audit placement](../../src/engine/corroborate.rs#L453).

Keep the provenance binding. Release only the writer share after authenticated final closure, physical drain and proof of no outstanding partial or writer intent. Budget spooling, staging and audits separately. Test controller restart after the final receipt versus pause, a missing receipt and a head still below the end epoch.

### 16. Capture can restart repeatedly at the same missing receipt

The [120-second retry delay](../../src/tip/capture.rs#L969) starts at launch. A writer that repeatedly fails after three minutes can restart immediately after [physical drain](../../src/tip/capture.rs#L932). Each launch can revisit the [same missing epoch](../../src/tip/capture.rs#L336) while the head and capacity remain valid.

Count consecutive failures since the last durable progress point. Apply bounded backoff from drain and distinguish explicit stops. Keep boot, owner, intake and placement checks on every restart. Test two three-minute failures at the same position, then a durable advance and a controlled drain.

### 17. A crash can block diagnostic replacement after an undelivered yield

[Relief](../../src/engine/relief.rs#L128) records the request in SQLite before publishing the file. A crash between those writes can leave a genuine diagnostic failure and drain alongside a request the guardian never saw. Both [capture upgrades](../../src/engine/diagnostic/capture.rs#L999) and [legacy replacements](../../src/engine/diagnostic/legacy.rs#L87) refuse the saved request. The [admission path](../../src/engine/diagnostic.rs#L702) then has no ordinary replacement.

Record whether the guardian received and acted on the request. Require positive evidence or reviewed reconciliation for ambiguous cases. Test a crash after the commit, a delivered request that races an independent failure, and a confirmed yield. A missing file alone must never authorize a retry.
