# generation-supervisor · Status metadata and R2 promotion

**Review draft for `account-updates`** · [Supervisor design](generation-supervisor.md) · [Live status](#2-live-status-contract) · [Promotion](#4-archive-promotion) · [Recovery](#5-restart-and-conflict-rules) · [Cleanup](#6-status-retirement)

**The public commit is the conditional creation of `epoch-N.jet.sha256`.** The supervisor may create it only after verifying the exact archive from R2. It records **Fully verified** after authenticated readback of the pair and a durable, independently checked proof. It then removes the live countdown. Failure to remove that countdown is a separate incident. It never reverses the landing or repeats the upload.

See the [publishing guide](../generation-supervisor/README-publishing.md) for the implemented subset and the evidence required before live use.

## 1. Names, authority and facts

For this campaign `N` is an unsigned decimal epoch in **201–300**, without leading zeroes. The registered destination is the exact account, bucket `solana-archive-with-accounts-data` and approved public origin. Bind each proof to the destination. Reject aliases, unregistered origins, path components, alternate encodings and out-of-range epochs. Derive keys from a checked epoch in Rust.

| Canonical key | Meaning | Sole writer and allowed change |
|---|---|---|
| `epoch-N.jet` | Immutable archive bytes. Alone these are staged. | Parent's Rust publisher can complete a multipart upload only if absent. |
| `epoch-N.jet.sha256` | Immutable public readiness marker binding that archive to its SHA-256. | Same publisher can create once after every promotion check. |
| `epoch-N.epoch-status.json` | Mutable estimate for one actively owned, uncommitted epoch. | Parent's status service can conditionally create, replace or retire exactly this key. |

Keep generation files, host scratch, status evidence, repair context and receipts out of the canonical keyspace. No temporary ready key, mutable archive tag, copied object, ACL change, `verified.json` or `phase=verified` participates in promotion. Do not rewrite a 250 GB archive to change its metadata. Agents and remote executors cannot directly mutate any of these three objects.

The parent keeps three separate facts per destination and epoch.

| Fact | Values and meaning |
|---|---|
| Inventory | The Rust inventory classification in §5. An authenticated observation of what is present. |
| Verification | `Unproved`, `Checking`, `CommitPending`, `ReceiptPending`, `FullyVerified` or `Disputed`. Only §4 or the equivalent proof recovery in §5 can enter `FullyVerified`. |
| Live metadata | `Absent`, `WritePending`, `Current`, `RetirePending` or `Conflict`. The status state cannot promote or demote the archive. |

Use a single fenced destination writer across machines and restarts. Persist a monotonically increasing writer generation and one per-epoch operation queue shared by status publication, marker creation and status deletion. Fence the old writer at the credential broker or mutation gateway before granting a new generation. Reject stale calls, recheck ownership after queueing and settle outstanding requests before transferring ownership. A local mutex, a missing heartbeat or an R2 object by itself provides no cross-host fence. Never assume an atomic transaction across R2 keys. Enforce the individual object preconditions below, restrict direct canonical mutation to the publisher, and stop on contradictory observations.

## 2. Live status contract

One example for an active producer, with a projected landing at 23:30 UTC on the same day.

```json
{
  "epoch": 227,
  "jet_size_bytes": 5537203817,
  "elapsed_execution_millis": 9019838,
  "estimated_remaining_millis": 9000000,
  "sampled_at_utc": "2026-12-13T21:00:00Z",
  "phase": "replay"
}
```

Emit exactly these six fields in the Rust `EpochStatus` order, two-space pretty JSON, UTF-8 without BOM, one final LF, at most 16 KiB. Decode existing compatible JSON regardless of member order, retaining its **original bytes** for comparisons. Reject duplicate, missing or unknown fields, invalid encoding, wrong epoch, noncanonical times and invalid types. The first four fields are checked unsigned 64-bit JSON integer tokens. Reject nulls, strings, booleans, floats, exponents, negatives, overflow and unrepresentable time arithmetic.

| Field | Source and validation |
|---|---|
| `epoch` | Matches the key, campaign, accepted claim and evidence. A live multi-epoch claim covers every uncommitted member, including ones waiting for the same producer. |
| `jet_size_bytes` | Observed logical length in bytes of the exact current regular, single-link private output or sealed archive. Read the owning attempt's directory, including private cohort staging. Use 0 for a proved absent file before creation or an actual zero-length file. Reject a missing expected file, inaccessible path, changed identity or stale attempt. Exclude estimates, allocated blocks, cache, partial upload bytes and scratch. |
| `elapsed_execution_millis` | Floor of elapsed milliseconds at the sample from the manager-confirmed origin start. Preserve the real producer clock across controller, verification and delivery handoffs. Bind the current owner separately. For preparation or an independent repair without a producer origin use the accepted task's real start. A new producer attempt starts a new clock. Reject backdating. Keep cumulative lane time separately. |
| `estimated_remaining_millis` | Positive remaining wall time through verified sidecar publication. Compute `ceil((predicted_landing - sampled_at_utc) in milliseconds)` from §4 of the main design. Replan an elapsed prediction immediately with a positive, evidenced recovery allowance. Zero is reserved for an already committed pair awaiting deletion. The supervisor never writes a fresh zero or a terminal status. |
| `sampled_at_utc` | The accepted measurement or handoff event, truncated to whole seconds as `YYYY-MM-DDTHH:MM:SSZ`, valid Gregorian UTC. Preserve precise timestamps privately. Never use PUT time to refresh an old estimate. |
| `phase` | Exactly one lowercase value from the next table. Retain the precise activity and reason in private state. |

| Wire value | Authoritative activity |
|---|---|
| `verification` | Active input acquisition, snapshot restore, qualification, assembly, close, repair, local full or plugin checking, and owned preparation for upload. Includes local checks inside the uploader. |
| `replay` | Actual transaction execution during warmup or generation, including a diagnostic route executing transactions. A legacy cohort reports its executing producer for its claimed members until handoff. |
| `upload` | Actual transfer of the canonical archive, multipart reconciliation and completion. |
| `readback` | Authenticated remote reads, public plugin playback, final source and branch rechecks and readiness commit until the sidecar exists. |

A pending plan alone has no status. A stall with an established live owner retains its actual phase and gets a revised numeric estimate. An active repair gets `verification` with fresh task evidence even when no replay process exists. Spill and restore remain private substeps within the owned task. A stand-alone re-audit of an existing ready pair has no countdown. Multiple actors for one epoch have one recorded lead owner and an explicit succession record. Conflicting claims stop mutation.

**ETA scope.** Include remaining preparation, repair, retry delay, restore, warmup, replay, close and import, every prerequisite verification, cohort dependencies, the entire queue to the publisher, upload, readback, public playback, final source checks and marker commit. Estimate readback separately from upload using that invocation's progress and age of the last advancement. Exclude retirement-only neighbor checks and cleanup. An epoch's ETA can move later. Expose the same instant in the TUI and dashboard as `sampled_at_utc + estimated_remaining_millis`. Track phase ETA, TPS, slots/s, model inputs and confidence separately. Replanning every minute does not trigger periodic R2 writes every minute.

### Interpreting a repair estimate

A failed attempt can leave a partial JET on disk. The exclusive writer can update its existing countdown after checking the ticket, terminal result, drain and retained output. The six public fields stay the same. During repair, `verification` uses elapsed time since the ticket opened. A private diagnostic with measured slot movement reports `replay` on its own clock. Its progress cannot shorten a future production run.

The planner separates the diagnostic, work to resolve the ticket, lane availability and the remaining production and delivery stages. The agent estimates only the work to reach a retry decision, including test and release time. The controller accepts estimates up to seven days for the current ticket and decision, for at most six hours. If the estimate expires or the agent lacks evidence, the planner uses comparable repair durations or a ticket-age allowance. A blocked date remains conditional on obtaining the missing evidence or release. The private plan records the basis. The estimate cannot approve a retry, change ownership or certify delivery.

## 3. Status publisher and reconciliation

**Cadence and events.** On startup reconcile pending operations before issuing new work. At each coordinated observation, at least 1,800 seconds after the last accepted native sample, authenticate archive HEAD, sidecar GET and status GET for **all 100 epochs**, with bounded parallelism and ordered results. Include idle epochs and all enrolled hosts. Establish a stable owner census before and after sampling. Record one outcome per key including authenticated missing keys. Only definitive not-found responses mean absence. Reject partial inventories, timeouts, bad bodies, wrong credentials and permission failures as evidence of absence. Preserve the previous accepted sample on a failed observation. No stale countdown is silently carried forward as fresh.

Refresh every active epoch from that sample. Reconcile every inactive or committed status through §6. Record failures by key and finish independent reconciliations. Keep the cycle marked incomplete for every unresolved discrepancy. Render and verify the existing Gent board with the same evidence, including idle cycles. Show unresolved observations with their last trusted time. Do not manufacture a new accepted observation to repair an interrupted downstream step.

**Correct immediately** on initial admission, handoff, observed error, recovery, owner change, missed ETA, material schedule change, sidecar commit or confirmed inactivity. A targeted event rechecks the affected identity, its exact keys and dependencies. It neither advances the routine observation clock nor creates a second polling loop. Correct stale estimates before spending time on subsequent repairs or builds. If publication fails, record the reason, prioritize reconciliation, and label the old estimate stale. Never switch to a less restrictive writer.

### Conditional write protocol

1. Validate the exact claim and stable owner, including campaign, epoch, host, boot ID, unit or task ID, invocation, restart count, PID and start ticks when applicable, origin, prior handoff and active phase. Require zero unexpected restarts, an accepted observation or a separately authenticated event, a writable private receipt store and a current plan. A failed rate estimate takes a planning estimate. A failed identity check requires new ownership evidence.
2. Under the epoch fence, GET the existing status with its strong ETag and exact bytes. Authenticate sidecar absence. If any marker exists, suppress writes and reconcile the pair. Verify the previous publication or a proven ownership handoff. An unowned report follows §6. A malformed or divergent owned report enters `Conflict` for explicit reconciliation. Age alone never transfers ownership.
3. Compare sample instants. Reject older samples. Equal time plus identical bytes can only recover a matching pending receipt, without PUT. Equal time with different bytes cannot replace the object. For a real change in the same second, coalesce pending events and take a fresh measurement in the next actual second. Never advance the timestamp artificially.
4. Persist `WritePending` and a no-clobber intent with exact old identity or proven absence, new bytes and SHA-256, owner, operation ID and generation. Recheck the fence, current ownership and sidecar absence just before mutation. PUT with `If-None-Match: *` on creation or `If-Match: "<observed-etag>"` on replacement. Set `Content-Type: application/json; charset=utf-8`, `Cache-Control: no-store`, exact byte length and `Content-MD5` as base64 of the binary MD5. Require support for the condition. No unconditional fallback.
5. Authenticated GET must return the exact proposed bytes and length plus a valid ETag consistent with the response. Recheck the sidecar and ownership. Fsync the private receipt and containing directory, then record `Current`. If the marker appeared, preserve the receipt and go directly to reconciliation and completion cleanup. A lost reply goes back to GET. If the old object is unchanged and the event still valid, retry only the same guarded intent. A precondition failure, a newer owner or different bytes ends that attempt. Never replace a fresher sample.
6. Bind the status record to the authenticated raw payload and its digest, bucket, key, previous and current ETag, precise observation time, model and plan hashes, owner and origin IDs, event or fleet receipt, credential-free request outcome, observed readback digest and verification time. Preserve native, pipeline and legacy fallback receipt formats. Select the latest validated owned receipt by greatest canonical sample time, never by file name or mtime. Equal-time conflicts block cleanup. Keep these records private and outside `HORIZON_DIR`.

**Uncertain replacement.** An HTTP 500, 502, 503 or 504 on a same-owner conditional status PUT can arrive after the write took effect. Preserve the request and record uncertainty. If authenticated readback matches the proposed bytes, record recovery without writing again. Otherwise require two observations of the unchanged predecessor and pair, renewed authority, and the original request before consuming one durable retry. A second uncertain send blocks further attempts. A definitive 429 uses its own backoff journal. Creates, deletes and ownership transfers cannot use this server-error retry.

For a repair replacement sent before this journal existed, review the original request, predecessor and ordered blocked events. Only the immediate successor running with `--follow --review-status-request <SHA256 of request.json>` may use this review. It must still prove the same open ticket, drain, file identity, valid forecast, exclusive assignment and writer authority. Keep the pending operation intact until authenticated reconciliation succeeds.

## 4. Archive promotion

An eligible complete diagnostic enters this same path through a [checked ledger transfer](../generation-supervisor/README-replay.md#reusing-a-complete-diagnostic-archive). The diagnostic has no R2 write authority. Its final public replay sample remains attributable to its own operation. The first delivery sample must link the previous owner to the matching drain and new delivery. A definitive throttled handoff can retry only with the same conditional request, fresh authority and unchanged predecessor. An ambiguous write stays subject to reconciliation. The delivery clock starts with the new owner. A failed diagnostic or an exit code alone supplies no archive proof.

Let `D` be the lowercase hex SHA-256 of the entire closed local archive, `L` its byte length, `P` the multipart part size in bytes, and `E` the normalized strong archive ETag. The identity is `(account, bucket, epoch, archive key, L, E, D, P)` plus an object version when available. Quote the strong tag for HTTP conditions. The sidecar ETag, status ETag, object SHA-256, composite checksum and plugin stream digest each have distinct types.

**Exact publication format**

| Object | Required representation for new publication |
|---|---|
| Archive | Identical to the verified local bytes, `application/octet-stream`. S3 user metadata `sha256=D`, `horizon-format=jet`, `multipart-part-size=P` as a decimal byte count. These map to the corresponding `x-amz-meta-*` headers. Record the actual part size, including when the final part is short. |
| Checksum | ASCII bytes `<D>  epoch-<N>.jet\n`, substituting the 64 lowercase hex digits and decimal epoch. Exactly two spaces and one LF, no path, extra line, CR or BOM. Exactly **80 bytes** for these three-digit epochs. Set `Content-Type: text/plain; charset=us-ascii`, exact length and base64 `Content-MD5`. Compare the body byte for byte. |

`sidecar_sha256` in the existing inventory means the **archive digest parsed from the sidecar**. Record the checksum object's own raw body hash separately as `sidecar_body_sha256`. Likewise, `native_composite_sha256` in inventory indicates presence of evidence. Validation must check the actual value.

### Successful transition sequence

| Step and private state | Required proof before advancing |
|---|---|
| 1 · `LocalAccepted` | Validate the exact closed regular archive and local checksum, stable inode, length and digest. Require successful complete generation, independent full verification with finalized bounds, expected parent and tail checks, and local current-plugin playback on this digest. Reject partial intervals, private tails, synthetic proofs and mismatched files. Preserve the qualified reader plan, verifier and plugin hashes, actual argv, resource and exit evidence. |
| 2 · `Uploading` | Lock the destination, prove no competing producer or handoff, validate local and remote receipt stores, recheck object state, reserve readback space and durably journal the upload intent. Use the repository's multipart engine. Record upload ID before sending parts. Bind every acknowledged part to its number, length, local digest and ETag. Verify R2-enforced Content-MD5 and part ETags. Complete only with `If-None-Match: *`. |
| 3 · `Staged` | Authenticate HEAD against `L`, computed multipart ETag, metadata and any native checksum. Require a canonical sidecar to be absent. The multipart ETag is the lowercase hex MD5 of the concatenated binary part MD5s followed by a dash and part count. If R2 provides SHA-256 it must be type `COMPOSITE` and match the Rust engine's calculation from the ordered part SHA-256 values. |
| 4 · `BytesVerified` | Read **all** archive bytes from authenticated R2 with conditional requests pinned to the same identity. Check lengths, content ranges and offsets. Hash the ordered contiguous byte stream `[0,L)` exactly once. Require the final count `L` and SHA-256 `D`, even with a native checksum. A HEAD, a prefix read or a multipart ETag cannot replace this pass. |
| 5 · `PlaybackVerified` | Run the current qualified Jetstreamer plugin from the pinned public archive URL from beginning to end. Pass the exact authenticated inventory. Require the expected ETag and length throughout, successful finalization, original invocation success and complete agreement with local playback as defined below. No credentials in the public worker. |
| 6 · `CommitPending` | Revalidate the original local archive and checksum identities and digest, fetch and recheck `account-updates` and the complete qualified reader inputs, rehash executables, re-HEAD the staged object and recheck exclusive ownership. Persist the remote playback acceptance, every supporting reference and the exact proposed marker bytes in a durable commit intent. Resolve every earlier status mutation. |
| 7 · `ReceiptPending` | Recheck generation, archive identity and absence of the marker. Issue one conditional `PutObject` of the checksum with `If-None-Match: *`. Once the marker exists, suppress all further countdown writes. An ambiguous result enters reconciliation, never a blind second write. |
| 8 · `FullyVerified` | Authenticated GET must return the exact canonical checksum. Authenticated HEAD must still match the accepted archive, including metadata and any native evidence. Validate the durable Rust archive receipt and every referenced proof. Commit the unique landing and enqueue status retirement, statistics, plan update and newly eligible local reclamation together. |

A single existing Rust `sync` invocation can perform these transitions. Integrate the durable step events and fence checks **inside its publication path** before enabling supervised writes. Parsing a completion log after the fact cannot guard an earlier side effect. Retain a private timeline of the original checks. Use the public archive read for step 5 and authenticated R2 for steps 4 and 8. If the public archive is unavailable, remain staged. After step 8 an optional anonymous sidecar visibility check has its own result and retry schedule. CDN delay cannot authorize re-upload or block authenticated status cleanup.

**Playback contract.** Independently validate both `jetstreamer-horizon-plugin-playback-v1` envelopes against their actual source and invocation. Require `full_epoch_verified=true`, bounds `N × 432000` through `N × 432000 + 431999` inclusive, `slots=432000`, `blocks+skipped=432000`, a positive worker count and every required unsigned counter. Validate skips and finalized chain continuity against independent boundary evidence, including skipped tails when applicable. Match playback mode, partitioning, worker count, boundaries and reader semantics. Compare the **entire nested report** for equality, including epoch, first and last slots, worker count, slots, blocks, skipped, entries, transactions, transaction updates, orphan updates, epoch updates, account data bytes and the 32-byte `stream_digest`. Source paths and argv are validated separately for each execution. A differing mode or count requires comparable reruns. A mismatch goes to the epoch's repair session. Never publish a marker from a diagnostic, partial or unchecked result.

**Evidence and identity.** Store native evidence without editing its schema. Hash-bound references are `{path, sha256}` to immutable private records. Verify the reference and the record contents on use.

- The local acceptance is `horizon-current-reader-local-acceptance-v1`. The remote playback acceptance is `horizon-r2-current-reader-playback-acceptance-v1`. Its `readiness_sidecar_committed=false` is correct forever because it precedes the commit. Never flip that flag.
- Require the exact `jetstreamer-horizon-r2-receipt-v1` fields `schema`, `bucket`, `epoch`, `archive_key`, `checksum_key`, `archive_length`, `archive_sha256`, `archive_etag`, `multipart_part_size`, `r2_composite_sha256` (null only when absent), `remote_sha256_readback=true`, a valid `current_reader_playback` reference and `verified_unix_seconds`. Cross-check against the current pair and earlier proofs.
- Add a private immutable `generation-supervisor-landing-v1` record with the destination identity, attempt and operation IDs, writer generation, local and remote proof references, current-reader qualification and branch recheck, commit intent, marker body SHA-256 and ETag, final authenticated observations and UTC times. Fsync evidence and its directory before committing the database row. Distinguish the server's marker modification time, first observed presence and local acceptance time. Use the proved marker commit time for the graph, or label the first proved time if the original time is unknown. Never use the most recent audit time.
- A branch advance with proven equivalent inputs may retain the exact qualified reader. A relevant change invalidates affected reader checks and triggers requalification with comparable local and remote runs. If the remote bytes changed, invalidate every proof tied to that object. Keep original evidence and expose the reason.

```text
fully_verified(identity) =
    accepted_local_full_and_plugin(identity.D)
    AND verified_authenticated_readback(identity)
    AND matching_complete_public_playback(identity)
    AND final_local_source_and_reader_recheck_passed(identity)
    AND authenticated_pair_matches_after_commit(identity)
    AND durable_valid_archive_and_landing_proofs(identity)
```

Use one active outcome per `(account, bucket, epoch)` and a unique historical landing ID per exact object identity. A retry of the same landing is a no-op. An unexpected different identity is a dispute. A later confirmed integrity failure suspends current verified credit and blocks retirement, with the old historical landing and evidence preserved. A transient inability to observe R2 marks the last verified view stale. It proves neither loss nor success.

## 5. Restart and conflict rules

Start with authenticated archive HEAD and checksum GET. Read status independently. A simultaneous change during the two reads requires a fresh consistent view under the fence. Inspect at most 512 bytes for the checksum and reject an oversized body. Apply these rules in order before deciding whether to issue a PUT, schedule replay or retire anything.

| Inventory or interruption | Deterministic action |
|---|---|
| Any lookup uncertain or another active publisher identified | Retain the evidence, yield to the proven owner or block on the failed lookup. Reconcile later. |
| `missing` | Neither key exists. Adopt any genuine live work, resume an owned unfinished transfer or use the earliest valid local input. A missing pair after a proved landing is a dispute. |
| `archive-only` | Keep staged. Adopt only a proven handoff or a matching owned write, with the exact expected length, part size, ETag, digest and metadata. Recheck against local evidence and resume the first unproved check. Hold unknown or conflicting objects. |
| `sidecar-only`, `invalid-sidecar`, `metadata-mismatch` | Block the destination. Preserve both keys and evidence. No orphan repair, replacement, marker removal or automatic overwrite. |
| `ready-pair` with matching complete proofs | Reverify the authenticated pair and proof chain. Adopt or recover the existing landing once and reconcile any status. |
| `ready-pair` with absent or incomplete proof | Mark **Pair present · evidence pending**. Do not create a second archive or sidecar. Recover the original qualified evidence at its owning host or perform an independently qualified, read-only proof rebuild. Never copy another host's private receipt to impersonate local acceptance. |
| Any pair with positive conflicting evidence | Mark **Disputed**, preserve evidence and investigate per §5 of the main design. A proven bad canonical archive requires explicit separate replacement authority outside this machine. |

**Read-only proof rebuild.** If the original evidence is unavailable, pin both existing objects, obtain a verified private local copy with a full conditional authenticated hash against the canonical checksum, re-establish part and source identity, and run the same full, local and public current-reader checks. Re-observe both objects unchanged. Use a separately qualified verification-only adapter with no remote write capability to produce equivalent proofs, retaining its recovery provenance. If required identity, independent bounds or the original generation evidence mandated by policy cannot be established, keep evidence pending. A historical full-epoch public verifier success by itself is an audit result. It supplies neither an authenticated whole-object hash nor authority to publish, retire local data or count a fresh landing.

**Lost acknowledgements and concurrent writes**

- Reconcile an interrupted multipart transfer using its own durable upload ID, manifest and validated completed parts. Recheck destination absence before resuming. If completion may have succeeded, compare the canonical object first. Never infer an upload ID from a prefix listing, abort a foreign upload or create a duplicate while ownership is ambiguous.
- Resume hash readback only from a verified contiguous prefix and a validated digest state for the same immutable object. Otherwise start the hash again. Repeat an interrupted plugin run from its first slot unless the qualified verifier explicitly supports proof-preserving recovery. Missing acceptance means that step is unproved.
- If the process stops after successful playback but before the PUT, validate the proof chain, current source and writer again. If the marker is still absent, reissue the same guarded commit under a valid fence. If a marker is present, never rewrite it. A different body or archive freezes the epoch.
- A lost PUT acknowledgement or HTTP precondition failure requires a fresh authenticated pair check. If the marker matches, only a complete, matching chain permits receipt recovery. Record unknown or external authorship honestly. Existing proofs from a different identity cannot be joined. Missing evidence goes through the pending branch above. A matching marker never proves who wrote it.
- If the archive receipt is durable and the transaction was interrupted, replay the unique landing event. If the event is durable and the countdown remains, resume **only** status retirement. If R2 still cannot confirm the result, keep reconciliation pending and protect every required local recovery copy.

Report inventory-ready count, fully verified count, proof backlog, disputes, and status incidents separately. Preserve historical ready-pair observations and the existing dashboard's landing policy. Show only proved outcomes in the supervisor's verified graph. An audit or evidence recovery for an old pair fills a historical gap at its original time, without increasing the new-publication rate. Include pending validations and conditional dispute recovery in the remaining plan and range ETA. A known incident never vanishes from the model because a status key is absent.

## 6. Status retirement

The only deletable canonical key is the exact mutable status. For owned publications use verified completion or confirmed inactivity. The controller can separately reconcile an orphan on a range it exclusively owns.

| Reason | Required proof and postcondition |
|---|---|
| Verified completion | The durable whole-object receipt, accepted matching playback and landing proof, fresh authenticated pair check and latest owned status publication. Recheck the same ready pair after deletion. No anonymous lookup is required for this cleanup. |
| Confirmed inactivity | Durable terminal and drain evidence for the prior owner. A complete cross-host census must exclude a replacement or activating claim, pending cohort member, active recovery or repair, verifier, uploader, readback and handoff. Recheck the census immediately before and after. Preserve the unresolved job and its recovery plan. |
| Orphaned status | A fresh authenticated range inventory, an active exclusive assignment with prior writers drained, and no current claim, pending operation, repair or handoff. Preserve held and imported claims unless explicitly released. Require an exact repeated observation and a JSON body naming the same epoch. Journal the request before conditional deletion and require authenticated absence with an unchanged pair. |

A stale clock, missing counters, process lookup failure, user pause, full disk, failed guard alone, lost host or elapsed lease cannot prove inactivity. A marker present without complete proof triggers pair reconciliation. It cannot be used as an inactivity shortcut.

1. Under the epoch fence, identify the latest valid owned publication. Match the exact bucket, derived key, original bytes and current ETag to that receipt. Use the correct native, pipeline or fallback format. An owned or imported publication always requires a matching receipt. For an orphan without a publication receipt, bind the accepted observation and the repeated read instead. If no report was ever published and the key is absent, record observed absence with no deletion claim.
2. Persist `RetirePending` with reason, evidence hashes, owner generation, before image, expected ETag, operation ID and exact key. Run the corresponding Rust ready, inactive or orphan checks. Recheck prerequisites immediately before sending **one** conditional DELETE with `If-Match` on that version. If the backend cannot enforce the condition, disable that deletion path. A collision, changed ETag or changed owner aborts this intent.
3. Require authenticated GET confirming absence, recheck the reason-specific postcondition and fsync a private deletion receipt. Record whether a request was sent and whether the response was definitive. If interrupted, an exact intent and authenticated prior publication plus fresh postconditions can reconcile an already absent key. Unexplained absence is never a successful delete receipt.
4. If a new valid owner appeared, preserve its report or publish the new estimate immediately if still uncommitted. A completed pair with a residual stale report is **Fully verified · status cleanup pending**. Retry the exact cleanup flow without changing either archive object. Release unrelated local cache and worktrees immediately when their own predicates pass. The verified archive itself still requires the matching proofs, both adjacent boundaries, no hold and no remaining consumers.

## 7. Required acceptance tests

Use recorded, redacted Rust fixtures, a deterministic clock and an isolated disposable destination. Inject a crash on each side of every persisted intent, request, acknowledgement, receipt fsync and database commit. Reopen with a different controller generation. Check all of the following.

- Round-trip each of the four supported wire phases through both writer and consumer fixtures. Reject extra or duplicate fields, a bad UTC day, offsets or subsecond timestamps, integer errors, invalid phase, wrong epoch and zero before commit. Cover missing output, a growing file, a sealed file, symlink substitution and replaced inodes.
- Simulate a warmup, repair during a stall, producer-to-uploader handoff, same-second event, elapsed forecast, credential outage, idle range and active multi-epoch claim. Reconcile exactly 100 statuses per cycle. Test an interrupted board write without a second accepted sample.
- Race two writers, delayed old-owner PUT, marker creation and conditional deletion. Test wrong ETag, lost replies, unsupported conditions and stale and malformed receipts. Never erase a new live report or write a countdown after commit.
- Exercise every inventory row, a metadata-less legacy pair, malformed checksum, one-byte mutation, wrong part size, checksum type mismatch, public cache drift, wrong reader, truncated last slot, differing digest or worker count, unproved tail and nonzero exit after a seemingly successful report. Require **zero** marker requests on missing or failed preconditions.
- Verify the happy sequence once and across restarts. Exactly one canonical archive and checksum survive, one landing exists, the status is absent, both distinct cleanup proofs are exercised and a missing neighbor still prevents local archive retirement. An unauthorized canonical DELETE or overwrite attempt must be impossible in both the typed interface and deployed permission boundary.

### Repository contract references

- [Horizon operating rules](../.codex/skills/horizon-r2/SKILL.md) and [dashboard lifecycle](../.codex/skills/horizon-r2/references/dashboard-status.md)
- [Archive synchronization, inventory and status receipts](../jetstreamer-r2/src/main.rs) and [current-reader evidence](../jetstreamer-r2/src/current_reader.rs)
- [Pipeline binding and clocks](../jetstreamer-r2/src/pipeline_status.rs), [fallback ready cleanup](../jetstreamer-r2/src/status_fallback_ready.rs) and [fallback inactive cleanup](../jetstreamer-r2/src/status_fallback_inactive.rs)

The contract above describes the proposed supervisor. The existing individual commands and schema names are compatibility inputs. Supervised fencing, crash recovery across commands, event wiring, qualified evidence rebuild and the complete test matrix are implementation work after review.
