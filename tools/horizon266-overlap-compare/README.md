# Epoch 266 private overlap comparison

Use the native comparator after the guarded private segment reaches its
verified terminal checkpoint and the original invocation drains. Its
bootstrap is generation 1641767192954871 at 114,923,430. The new segment
covers 114,923,431–114,929,697 and must end at the independently identified
accounts root and finalized block for 114,929,697.

`retained` checks the dense endpoint against the matching frame of the
read-only stopped producer. It then decodes exactly the original 89 retained
overlap slots 114,923,431–114,923,519. The bounded reader reuses the existing
synthetic index and reads the selected buckets.

## Terminal handoff

Arm the observer as root on the producer's boot once the guarded launch
receipt exists and the admitted producer is running. Supply the receipt's
SHA-256 from the launch handoff.

```sh
horizon266-overlap-compare capture-exit LAUNCH_SHA256 /absolute/sealed/epoch266-exit
```

The observer holds a systemd reference to the exact transient unit and
waits on the admitted PID's pidfd. It seals PID1's process exit properties
as `pid1-exit.json` and prints the file's SHA-256. A transient unit can be
collected immediately after it drains. Its successful-deactivation journal
entry omits the process exit code, so arm the observer while it is running.

After the producer drains, run the collector as root with the same launch
digest and the observer's receipt. The input launch path and archive scope
are fixed. Both commands require a new destination directory under a
root-controlled parent.

```sh
horizon266-overlap-compare collect-terminal LAUNCH_SHA256 /absolute/sealed/epoch266-terminal \
  /absolute/sealed/epoch266-exit/pid1-exit.json EXIT_SHA256
```

When systemd still retains the exact exit properties, the last two
arguments are optional. The collector binds the executable images,
admission, guard release and guard samples to the launch. It checks the
current boot, latest PID1 lifecycle for the unit, exact normal zero exit,
physical cgroup drain, the two native checkpoints and the ordered snapshot
and segment success records. The guard may remain held. The collector
independently hashes the complete archive and uses the native manifest
validator with one decoder. It checks the terminal block and resamples the
manager, journal and file identities before sealing the output.

The new directory contains root-owned mode `0400` files
`terminal-evidence.json` and `comparison-plan.json`. Both files appear
together. Use the plan path and SHA-256 printed by the collector for
`compare`. The collector derives these fields from the accepted evidence.

| Plan field | Data from the accepted invocation |
| --- | --- |
| `schema` | `foundation-epoch266-private-overlap-comparison-plan-v1` |
| `producer_invocation` | Exact 32-character systemd invocation ID |
| `launch_sha256` | SHA-256 of the guarded `cadence-registration.json` |
| `segment_manifest_sha256` | SHA-256 of the adjacent native `.jet.segment.json` |
| `segment_sha256` | Archive SHA-256 from the authenticated complete native source validation |
| `segment_identity` | Exact descriptor/path identity as integers `device`, `inode`, `bytes`, `mtime_ns`, `ctime_ns` |
| `producer_exit_status` | `0` from PID1’s exact main-process exit properties |
| `producer_drained` | `true` after verifying the invocation has drained |
| `native_manifest_complete_verified` | `true` after the full native manifest and archive validation are accepted |
| `publication_authorized` | `false` |

Use integer-preserving JSON for the filesystem times and checkpoint fields.
The bound plan supplies complete-archive evidence. The comparator checks the
native manifest's content and the stable archive identity and measures the
89-slot decoded sample. Its archive read budget is 128 MiB per reader, plus
the original synthetic-index reconstruction's short header reads.

```sh
horizon266-overlap-compare compare /absolute/sealed/comparison-plan.json PLAN_SHA256
```

The visitor is derived from the SHA-pinned epoch 168 comparison used by epoch
167's extraction workflow. It preserves transaction metadata, account bytes,
event ordering, entries, skipped slots and block links. It normalizes each
validator-local write-version space independently and checks each raw range
for gaps and duplicates. The two raw ranges are recorded in the result.

The native manifest bootstrap tuple must match the lossless independently
executed restore of the same hourly snapshot, including its exact restored
cursor and zero startup writes. A verified predecessor tuple remains a
separate requirement for canonical continuation. It needs independently
authenticated predecessor execution tied to the original prefix and the
checkpoint at 114,923,430. That evidence must supply Bank hash, accounts hash
and kind, last blockhash, capitalization, transaction count, tick height,
complete-slot state and the predecessor-local write cursor. Full-prefix PoH
and the original cohort root at 115,343,448 remain separate gates.

## Epoch 169 short repair overlap

Run the comparator after the guarded repair producer exits successfully and
drains. Use its closed archive and completed native segment manifest.

```sh
horizon266-overlap-compare compare-169-73231504-repair-overlap PLAN.json PLAN_SHA256
```

The sealed plan records the exact accepted invocation.

| Plan field | Value |
| --- | --- |
| `schema` | `horizon-169-short-repair-overlap-plan-v1` |
| `repair_archive` and `repair_identity` | Canonical private archive path and exact integer `device`, `inode`, `bytes`, `mtime_ns`, `ctime_ns` descriptor identity |
| `repair_manifest` | Path and SHA-256 of the candidate's adjacent native `.jet.segment.json` |
| `restore_probe` | Path and SHA-256 of the private restore-only worker checkpoint output |
| `producer_exit` | Path and SHA-256 of the exact successful PID 1 journal event |
| `producer_unit` and `producer_invocation` | Exact service name and systemd invocation ID |
| `producer_drained` | `true` from the drained invocation proof |
| `publication_authorized` | `false` |

Each receipt pin uses `{"path":"…","sha256":"…"}`. The plan, restore output
and producer exit event must be root-owned and nonwritable. The verifier
matches the manifest's bootstrap tuple to the independent restore and checks
the original right-hand Bank tuple through slot 73,238,440. It reads every
position in the repair and matches its final 127 positions against finalized
RPC slot inventory.

The older archive's sealed PoH receipt binds its inode and digest. Build the
retained bucket index in memory from its short headers, then seek to the
6,809-position overlap. The comparison preserves skipped positions, block
and transaction metadata, account payloads, write phases, transaction
association, and each account's own wire and raw write order. The two
validator-local raw cursors must each remain contiguous. Across different
accounts, write interleaving within a slot may differ. The result is private
overlap evidence for assembling the recovered segment.

## Epoch 288 retained-stream overlap

Run `horizon266-overlap-compare compare-288-retained-overlap TAIL.jet` with
the authenticated retained plaintext on stdin and the closed private tail
archive at an absolute path. The command matches the sealed retained request,
verifies the entire footerless plaintext and its block links, and compares
all 6,693 positions from 124,791,515 through 124,798,207 with the indexed
tail. It checks the tail's snapshot and runtime provenance and records the
two raw write ranges, normalized digest and local tail file identity.

Use the authenticated holding stream and retain its transport receipt with
the comparison. The result covers the overlap. Full tail validation through
124,854,441 and the archive publication checks remain separate.

The native R2 holding helper supplies the authenticated stream. Its
`holding-foundation-288-retained-overlap-check` action checks the sealed
comparator and the retained object's manifest and HEAD without fetching the
payload. Use the existing metadata-only retained-stream plan for this check.
For `holding-foundation-288-retained-overlap-compare`, bind the fresh native
retained-stream admission and the closed tail's absolute private archive path,
exact filesystem identity and sealed segment manifest in the plan's `tail`
field. The helper hashes that local archive and streams the pinned ciphertext
through authenticated decryption into the comparator. The completion binds
both byte identities and the overlap report to the exact invocation.
