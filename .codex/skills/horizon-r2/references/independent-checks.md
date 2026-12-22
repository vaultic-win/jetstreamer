# Independent checks and legacy jobs

Use this guide for an authorized audit or an existing job with a specific older contract. For an active supervisor, start with [the existing controller](coordinator.md) and [its delivery evidence](delivery-and-storage.md). Check ownership, capacity and release scope first. An audit does not take ownership of delivery, reporting or cleanup.

## Play an existing public archive

1. Use the qualified current `account-updates` reader. Record the branch revision, relevant source and dependencies, build features, executable digest and archive format. If the branch advances, recheck equivalence. An ancestor relation alone is insufficient.
2. Pin the exact `epoch-N.jet` key, strong ETag and length in an authenticated inventory. Use the campaign's anonymous public origin for playback. Keep the authenticated S3 endpoint and credentials private. Public access is configured at the bucket origin. Leave ACLs and objects untouched.
3. Set `reader` to the absolute path of the qualified `horizon_pipeline` binary, `epoch` to one integer, `public_origin` to the public base URL, `inventory` to the absolute inventory path and `reports` to an existing fresh private absolute directory. Apply the reader plan's `minimum_thread_stack_bytes` as `RUST_MIN_STACK` to this process when specified. Check CPU and memory fit first.

```sh
"$reader" "${epoch}:$epoch" "$public_origin" --verify-only --slot-ranges \
  --threads 256 --archive-inventory "$inventory" --verification-report-dir "$reports"
```

This reads the public archive directly. Budget decoder memory, network, inventory, logs and reports. No local archive copy is needed. Where supported, add `--max-active-partitions N` to limit simultaneous decoders without changing the partition boundaries. For a contiguous audit use `"${first}:$last"` with inventory coverage for every key. Slot-range reports appear after the range succeeds. Use the ordinary per-epoch mode without `--slot-ranges` when progressive receipts are required.

Require clean exit, plugin finalization, full slot coverage including skips, record counts and stream digest. Bind reports to the invocation, reader and inventory. Recheck the authenticated identity at the end. Compare digests only across identical ranges, modes and worker counts. A successful audit of a staged archive still leaves publication pending. For readiness, verify the corresponding canonical marker separately.

For a failure preserve the first incomplete epoch, exact input identity and earliest failing operation. Separate transport interruption, changed identity, malformed bytes and reader regression. A sampled bucket establishes only its own coverage. Never manufacture a supervisor receipt from this audit. The ordinary Rust uploader performs its own full authenticated readback and public playback before the marker write.

## Resolve an imported job

Match the original launch, invocation, enrolled source, evidence chain and surviving owners first. Use only the relevant historical contract. For exact prior instructions, read `git show "${original_revision}:.codex/skills/horizon-r2/SKILL.md"` at the enrolled source revision and compare its digest with the retained receipt. An old command or resource target carries no current authority. Record what remains held and which independent check or explicit handoff can release it.

| Historical question | Reference |
| --- | --- |
| Which host, range, source or runtime was qualified? | [Fresh server and unsupported ranges](fresh-server.md) |
| How was a prior host's plan or checkpoint handoff accounted for? | [Host utilization](host-utilization.md) |
| Does a retained prefix prove a reusable checkpoint? | [Checkpoint continuation](checkpoint-continuation.md) |
| Who owns extraction, and which proof permits reuse? | [Prefix extraction](prefix-extraction.md) |
| Which evidence must survive a reserve stop? | [Reserve-stop retirement](reserve-stop-retirement.md) |
| Where is an earlier encrypted holding set and who can restore it? | [Host-specific holding](r2-holding.md) |
| What did a previous status writer publish? | [Dashboard and status evidence](dashboard-status.md) |

Keep original packages immutable. For a replacement, derive features and compiler inputs from the last accepted build plus the new routes. Test the actual predecessor through the full consumer with a distinct successor image. Verify the installed artifact and bindings. Where the prior contract requires `jetstreamer-seal-deployment`, use its independently pinned executable and plan, a fresh no-replace destination and the resulting receipt. A seal grants no admission or publication rights.

Keep established deadlines, capacity, mount, guard, scope, signature, lineage, drain and current-reader checks. Do not revive retired timers, replace the coordinator's status writer, use historical fallback publishers for managed epochs, free legacy resources or discard partials based on elapsed time. Escalate conflicting owners and missing custody to the operator.
