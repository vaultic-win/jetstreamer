# Exact E264/E266 alternate finality capture

This source-only operator follows the accepted E212 `0b5d2b804` capture contract.
It checks the actual 11+1 compiler acceptance and independently drained E264/E266
diagnostic receipts, the exact three completed candidate captures, and their
actual owner PID1/process/cgroup drain receipts. The old pure candidate-review
logic is carried forward to rederive every request, response, absence bridge,
comparison binding and attempt spacing. It requests only the nine alternate slots identified by
those immutable diagnoses. Existing candidate captures and original indexes
remain unchanged. No source, correction, replay or publication authority follows
from this capture. Candidate absence, compact collision and original-source
qualification remain separate native proof gates.

| Batch | Candidate → alternate | Requests |
|---|---|---|
| 264 | 114136033 → 114261275; 114158848 → 114096100 | 6 |
| 266a | 115135272 → 115212034; 115137250 → 114916455; 115137824 → 114972707; 115145692 → 115084028 | 12 |
| 266b | 115155809 → 115262296; 115168248 → 115019506; 115173324 → 115002014 | 9 |

Each alternate uses exactly three finalized requests: header, its real parent
header, and a `getBlocks` page that contains both consecutively. The parent is
limited to a 256-slot lookback. Header requests set transactionDetails=none,
rewards=false and maxSupportedTransactionVersion=0. Parent blockhash and height
continuity are mandatory; returned block hashes must decode to 32 bytes.

The endpoint remains `https://api.mainnet-beta.solana.com/`, proxies are disabled,
and redirects are rejected. Four-second spacing, one transient retry, numeric
Retry-After, a 90-second actor alarm/deadline, 8 KiB response cap, 128 KiB record
cap and 2 MiB aggregate output limit apply separately to each batch. The owner
retains the existing fresh-fit/serialized service admission, UID:GID 1000,
128 MiB RAM, no swap and 120-second service maximum. No resource reservation or
service creation is part of this source handoff.

## Owner sequence

Use the same immutable source bytes for all commands. BATCH is exactly one of
`264`, `266a`, `266b`. The root-only verification produces the batch-specific
release digest after checking the pinned historical receipts:

```text
sudo -n /usr/bin/python3 -IB alternate_headers.py BATCH verify
```

Root provisions the exact `/home/ubuntu/.jetstreamer-private/epochBATCH-alternate-finality-headers-dec13-v1`
as an empty 0700 UID:GID 1000 directory and records its device/inode. The separate
admitted UID1000 service, with a genuine `INVOCATION_ID`, runs:

```text
/usr/bin/python3 -IB alternate_headers.py BATCH capture RELEASE_SHA --precreated DEVICE INODE
```

Only `ReadWritePaths=EXACT_BATCH_DIRECTORY` is required with ProtectHome=read-only.
Directory FD identity, canonical path, UID/GID/mode and complete bounded ledger
are checked before and after every exclusive write. Each successful request is
retained as a single ordinal JSON with exact raw response, query, timing, SHA-256
and invocation. Requests that received HTTP refusal do not consume an ordinal.

After actual PID1 exit and process/cgroup drain, root checks a completed receipt:

```text
sudo -n /usr/bin/python3 -IB alternate_headers.py BATCH check RELEASE_SHA ACTUAL_IID RETRIEVAL_SHA
```

For a partial run, root must first close and drain its actual service, then inspect
the retained prefix without any network request:

```text
sudo -n /usr/bin/python3 -IB alternate_headers.py BATCH inspect RELEASE_SHA PRIOR_IID
```

Seal the returned prefix digest, prior invocation, exact directory identity and
actual drained owner evidence into a newly admitted service command:

```text
/usr/bin/python3 -IB alternate_headers.py BATCH capture RELEASE_SHA --resume PRIOR_IID PREFIX_SHA
```

The new invocation must differ. Resume rehashes the exact complete retained
ledger and validates all earlier query/response/timing records, then requests
only missing ordinals. No previously completed request is repeated. `--resume`
and `--precreated` are mutually exclusive. The capture cannot itself authorize
a resume or satisfy the root's PID1/drain/fresh-admission checks. Corrupted,
unordered, foreign, changed, or incomplete ordinal files are refused.

The owner should retain a separate immutable receipt for each successful or
failed invocation, including any resumptions, with the exact launch, physical
exit, original-PID/cgroup drain and final check result. Future native proof must
join those receipts to both candidate and alternate metadata; no prospective
receipt or synthetic fixture substitutes for that actual chain.

## Offline validation

```text
sudo -n /usr/bin/python3 -IB test_alternate_headers.py
```

Tests use in-memory responses and exact approved immutable diagnostic metadata.
No test contacts RPC, accesses a source index/payload, probes services, or starts
a native build. The original native diagnostic remains byte-identical.
