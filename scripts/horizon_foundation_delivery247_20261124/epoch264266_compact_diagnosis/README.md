# E264/E266 compact exception diagnosis

All nine observed lookups are compact-only and have zero offset/size in the original
raw table. The exact accepted comparison receipts are E264 `7cd5bf98` and E266
`b1dd3e57`, from shared build `36bf197a` / artifact `39be488a`. Their original
records and every original source/index remain unchanged.

The separate named-metadata review found all nine absent from earlier finalized
source data. It found no accepted compact-collision proof for any of these keys.
That is a finding about the named records, not a host-wide exception inventory.
The prior raw/finalized checks are not an implicit compact exception approval.

| Epoch | Candidate | Historical left finalized | Historical right finalized | Comparison scope |
| --- | --- | --- | --- | --- |
| 264 | 114136033 | 114136027 | 114136036 | retained prefix |
| 264 | 114158848 | 114158847 | 114158849 | new suffix |
| 266 | 115135272 | 115135271 | 115135280 | retained prefix |
| 266 | 115137250 | 115137243 | 115137252 | retained prefix |
| 266 | 115137824 | 115137823 | 115137828 | retained prefix |
| 266 | 115145692 | 115145691 | 115145693 | retained prefix |
| 266 | 115155809 | 115155803 | 115155812 | retained prefix |
| 266 | 115168248 | 115168247 | 115168252 | retained prefix |
| 266 | 115173324 | 115173323 | 115173332 | retained prefix |

`history-review.json` pins every source and exact public request/response used for
that table. These historical neighbors determine no new normalization. Fresh
independent headers and an original compact/CAR explanation remain necessary.

## GCS-free next steps

1. Root publishes this additive descendant of `caec93d1b`, then qualifies the
   single shared diagnostic build and the two separately admitted diagnoses.
   Each diagnosis reproduces its entire accepted comparison exactly, retains all
   nine expected exceptions, and searches all 432,000 epoch keys.
2. Independently capture the fixed candidate batches below. These are public,
   finalized header-only RPC calls, with no GCloud or R2 credentials. Do not delay
   the offline diagnostic while waiting for the capture; they are separate tasks.
3. Use only the actual diagnostic's `independent_finality_slots`. It includes the
   candidates and **every** full-epoch query key returning the same CID, including
   keys outside the requested replay span and matches in different rows. Prepare
   bounded independent finalized page/header checks for each additional actual key.
   Those additional keys are unknown until the native diagnosis runs; this package
   does not invent or preauthorize their classification.
4. Bind each candidate's exact slot-index bucket, descriptor, original row bytes,
   full XXH64, stored truncated hash, Eytzinger path and actual alternative key.
   Bind the bounded keyed CID-index trace and its section offset/length to the
   alternative's original raw extent. Matching CID alone is insufficient; do not
   conflate different rows with a demonstrated same-row truncated-hash collision.
5. Separately qualify the exact original CAR frame's CID and decoded block slot at
   that section, with a pinned original CAR object identity and bounded range
   receipt or already verified equivalent evidence. The new diagnostic reads no
   CAR payload and explicitly reports `car_payload_verified=false`. Availability
   of a suitable CAR route has not been probed by this source-only task.
6. Only a future independently qualified source-certification step can combine
   the exact per-key collision/section proof, candidate and alternate finality,
   parent blockhash/slot and consecutive-height bridges, and complete original
   source/strict-history coverage. No general exception rule, raw-index mutation,
   allowlist or normalization is supplied here.

These steps can advance without GCS. They do not satisfy any remaining
bootstrap/checkpoint identity, runtime admission or publication requirement.

## Native diagnosis

`epoch264266_compact_diagnosis.rs` preserves the original compact parser, seed-zero
XXH64, raw-table parser, full-span comparison and all eight original tests. Its
trace implementation is adapted from C's published E212 three-compact tool. It
adds three ordinary tests and one explicitly selected ignored test for the actual
accepted diagnostic metadata: **11 ordinary plus 1 explicit ignored**.

The program first reopens the exact accepted original comparison/build/drain/source
metadata and reproduces the original comparison byte-for-byte as JSON, including
every input stamp and disagreement. It then traces all candidate keys and every
matching full-epoch key. An unexpected changed candidate set refuses instead of
quietly broadening exceptions.

The small original raw and slot-to-CID indexes are fully rehashed. The large
CID-to-offset indexes are opened read-only with no-follow, their exact old
inode/device/size/UID/GID/mode/timestamps must match, and metadata is rechecked
afterward. Total keyed reads of the large index are capped at **1 MiB per process**;
the program reports `whole_cid_index_hashed=false`. It never reads an archive,
snapshot or CAR payload. Stale held-CID metadata is an explicit refusal requiring
a separately justified custody update, not relaxed permissions or guessed bytes.

Both diagnoses output `diagnostic.json`. Every candidate remains `unclassified`,
with `correction_authorized`, `normalization_authorized`, `source_qualified`,
`authenticated_gcs`, `replay_admitted` and `publication_authorized` false.

## Owner admission and collection

Use a clean published descendant and the same exact revision/checkout for all
three phases. Fresh compatible V5b completion, native census and full fit remain
required per phase. Root serializes against E230 matrix and all unregistered work.
Existing E227/E229/E231 guards, E256 delivery, E227 controller and 26 GiB held RAM
are unchanged. No resource reservation has been made by this package.

| Phase | CPUs / excluded siblings | Hard RAM | Included noswap tmpfs | Evidence | Wall / reporting headroom |
| --- | --- | --- | --- | --- | --- |
| build | 30–31 / 94–95 | 1 GiB | 128 MiB | 128 MiB | 120 s / 90 s |
| 264 | 30–31 / 94–95 | 1 GiB | 128 MiB | 128 MiB | 120 s / 90 s |
| 266 | 60–61 / 124–125 | 1 GiB | 128 MiB | 128 MiB | 120 s / 90 s |

The build is one service containing test compilation, all 11 tests, the explicit
real-metadata selector and executable compilation. Both comparisons reuse that
same artifact and accepted-build receipt. The actual dependency files must cover
exactly the new Rust source, unchanged original pins and new `evidence.json`.
The Rust sealer, real startup permit, private namespace, cgroup limits, PID 1 exit
and all-process namespace drain use the prior accepted controller contract.

From this source checkout:

```sh
collision_tree=/home/ubuntu/.jetstreamer-private/foundation264266-compact-diagnosis-dec13
collision_package="$collision_tree/scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_diagnosis"
collision_revision=ACTUAL_PUBLISHED_COMMIT
collision_report=ACTUAL_COMPATIBLE_COMPLETION_PATH
collision_report_sha=ACTUAL_COMPLETION_SHA256
collision_stage=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264266-compact-diagnosis-build-dec13-v1
sudo -n /usr/bin/python3 -IB "$collision_package/prepare.py" review build --revision "$collision_revision" --report "$collision_report" "$collision_report_sha" --stage "$collision_stage"
sudo -n /usr/bin/python3 -IB "$collision_package/prepare.py" prepare build --revision "$collision_revision" --report "$collision_report" "$collision_report_sha" --stage "$collision_stage"
sudo -n /usr/bin/python3 -IB "$collision_stage/seal.py"
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264266-compact-diagnosis-build-dec13-v1/qualify.py --deployment-plan-sha ACTUAL_BUILD_PLAN_SHA
```

For each mode `264` and `266`, prepare/seal a fresh matching stage exactly as above,
using `--compiler-sha ACTUAL_SHARED_ACCEPTED_BUILD_SHA`. The sealed kits are:

```text
/var/lib/jetstreamer/horizon264-114163221-compact-diagnosis-dec13-v1
/var/lib/jetstreamer/horizon266-115181040-compact-diagnosis-dec13-v1
```

Then run that kit's `qualify.py --deployment-plan-sha ACTUAL_PHASE_PLAN_SHA`.
The durable handoff has all four complete vectors for all phases. The normal call
collects automatically. `--collect-exit-sha ACTUAL_EXIT_SHA` can collect an already
recorded successful exit without starting anything; preserve any prior failed
or partially collected generation. No script overwrites an existing kit/output.

## Separately admitted candidate metadata captures

The three fixed batches are `264` (two candidates), `266a` (first four) and `266b`
(last three). Each uses an exclusive new directory under
`~/.jetstreamer-private/epochBATCH-compact-candidates-finality-dec13-v1`.
Root must admit the source-hash-bound actor as UID1000 in a real systemd invocation:

```sh
/usr/bin/python3 -IB "$collision_package/capture.py" 264
/usr/bin/python3 -IB "$collision_package/capture.py" 266a
/usr/bin/python3 -IB "$collision_package/capture.py" 266b
```

Run each as a separate bounded task: 128 MiB no swap, 4 MiB evidence, 120 s
outside service limit, 90 s internal limit, and four-second spacing. Each candidate
gets one fixed finalized getBlocks window of at most 257 slots and up to three
finalized headers: candidate and dynamically observed adjacent produced slots.
The maximum call counts are 8, 16 and 12. Only one transport retry is allowed per
request. No proxy, redirect, authentication, transactions or account data is used.
Keep any partial capture; retry requires its own reviewed generation.

After genuine PID 1 success/drain, root validates the exact returned metadata:

```sh
sudo -n /usr/bin/python3 -IB "$collision_package/capture.py" BATCH --invocation-id ACTUAL_IID --check-receipt-sha ACTUAL_RETRIEVAL_SHA
```

The check consumes exact UID1000 0400 files, rejects extra files, replays all
queries/observations, verifies individual hashes, original comparison linkage,
actual invocation and timestamps. It still explicitly requires owner PID 1/drain
proof. A missing-block error alone never proves a gap. Missing neighbors, a broken
bridge or contradictory returned candidate header remain visible and unaccepted.

## Offline validation

`sudo -n /usr/bin/python3 -IB "$collision_package/test_diagnosis.py"` runs 17
metadata/synthetic tests, including all nine historical absences, original
diag acceptance joins, source equivalence, unchanged full-roster accounting,
shared build/permit/drain chains, all in-memory seals, diagnostic mutation tests,
all three simulated capture sequences and exact readback negatives.

The 11 native tests, one explicit metadata test, new compilers, new index traces,
public RPC captures and all operational fits remain unrun by this source task.

### Precreated sandbox output

For each unchanged `264`, `266a`, or `266b` batch, root may provision its exact
fixed destination as an empty directory owned by UID:GID 1000, mode 0700. Pass
the measured device and inode to the UID1000 capture service:

```text
capture.py BATCH --precreated DEVICE INODE
```

The service may retain `ProtectHome=read-only` and grant only
`ReadWritePaths=EXACT_BATCH_DIRECTORY`. The capture opens that directory with
`O_DIRECTORY|O_NOFOLLOW`, checks its canonical path, ownership, mode and exact
device/inode, refuses nonempty directories, and writes exclusively relative to
the retained FD. Before and after each write it checks directory identity and
the complete bounded ledger of file identities and hashes. No parent mutation
is needed. The receipt records the directory binding.

Transient HTTP 408/429/500/502/503/504 may receive one retry. Numeric Retry-After
is honored with a four-second minimum and the existing 90-second total deadline;
unsupported or oversized delays fail closed. Redirects remain forbidden.
Completed queries are never retried. Failure evidence and completed files remain
in place. Resuming nonempty partial output is deliberately unsupported: an
owner-approved sealed resume is a separate future change, not a fresh rerun.
All previous request counts, metadata-only scope, file/total limits, service
bounds, comparison bindings and unclassified/no-authority flags remain intact.
