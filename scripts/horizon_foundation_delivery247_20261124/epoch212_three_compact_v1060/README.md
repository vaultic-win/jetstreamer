# Diagnose the three unexpected E212 slot lookups

The original comparison stopped at the first presence check. Its PID 1
invocation was `dbe9b36533ef4950b7f8b7f7f9d4453b`. The diagnostic requires
the accepted comparison build `9139b314`, the failed command `0eb8a260`,
the exit record `689f9d42` and the original failure and drain record
`b1185496`. The exact paths and full digests are in `compare.py`. Preserve
the original units, evidence, binary and output paths.

The three lookups remain **unclassified**. These edges come from the original
finalized pages, in which the left and right slots are consecutive blocks.

| Compact-only slot | Left finalized slot | Right finalized slot | Left block height |
|---|---|---|---|
| 91,699,447 | 91,699,443 | 91,699,448 | 81,902,626 |
| 91,700,826 | 91,700,824 | 91,700,829 | 81,903,857 |
| 91,712,944 | 91,712,943 | 91,712,952 | 81,914,545 |

## Offline checks

Run these from the published checkout root. The first two commands read
only checked-in files. The third adds the authenticated 127 files of the
original RPC capture (620,273 bytes) and seven small original failure and
build records. It simulates the 25 future header files in memory and
does not open the new capture path or either original index.

```sh
pkg=scripts/horizon_foundation_delivery247_20261124/epoch212_three_compact_v1060
/usr/bin/python3 -IB "$pkg/test_capture.py"
/usr/bin/python3 -IB "$pkg/test_diagnostic.py"
sudo -n env E212_APPROVED_DIAGNOSTIC=1 /usr/bin/python3 -IB "$pkg/test_diagnostic.py"
```

## Independent finalized metadata

The owner runs this once as UID 1000 in a separately authorized metadata
window. Use the reviewed source file with SHA-256
`452c05d019d77ce957fef5ef2d18929a0c750fb7156d28fa91da05c7da273fa2`.
It uses the public mainnet endpoint, no credentials, no redirects and
no proxy. Budget 128 MiB of memory, 2 MiB of evidence and an outside limit
of 120 seconds for the internal 90-second deadline.

```sh
/usr/bin/python3 -IB "$pkg/capture.py"
```

The new directory is
`/home/ubuntu/.jetstreamer-private/epoch212-three-compact-headers-dec13-v1`.
It must be absent when starting. Preserve any partial generation.
The capture makes three exact finalized `getBlocks` calls and nine
header-only finalized `getBlock` calls. Each request allows one transport
retry. Use the printed SHA-256 of `retrieval.json` as `headers_sha`.
A missing response with code −32009 or −32007 alone establishes no gap.
Inspect the two independent page and linkage booleans and the exact candidate
response for each slot. A contradictory returned block or a broken bridge
must remain visible.

## One offline build and diagnostic

Retain the ancestry of `8f52a13c34258197d2012d53ea99ae11d848bcc8` and
publish the additive source. Use the full published commit as `revision`.
Use `report` and `report_sha` for the latest compatible routine completion
and its digest. These are explicit inputs. A historical completion is
insufficient for admission. Keep the tree and remote tip stable through
collection.

The owner serializes this unit with other unregistered work and avoids
verification handoffs. Admission requires more than 210 seconds before
the next routine observation. The exact V5b pricing code checks E227,
E229, E231, their guards, E256 delivery, the controller, the 26 GiB
retained memory charge, other owners, RAM and disk. A changed topology
requires a reviewed compatible fit. The single service uses CPUs 20–21,
checks siblings 84–85, charges 1 GiB including private temporary storage
and 128 MiB persistent growth, disallows swap, and has a 120-second limit.
Its network namespace is private. No role here reserves capacity by itself.

```sh
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
stage="$audit/212-three-compact-diagnostic-dec13-v1"
kit=/var/lib/jetstreamer/horizon212-after91692166-three-compact-diagnostic-dec13-v1
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review diagnose --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --headers-sha "$headers_sha"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare diagnose --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --headers-sha "$headers_sha"
sudo -n /usr/bin/python3 -IB "$stage/seal.py"
```

Match the two preparation digests and the actual Rust sealer's
`plan_sha256`. Use that value as `plan_sha`.

```sh
sudo -n /usr/bin/python3 -IB "$kit/qualify.py" --deployment-plan-sha "$plan_sha"
```

This command owns the fresh census and fit, the inert startup and release,
the exact two offline compiler invocations and three test runs, and the
diagnostic. It requires 18 ordinary tests and the two explicit ignored
selectors `tests::actual_prior_closed_receipts_and_identity_negatives` and
`tests::genuine_comparison_failed_and_drained`. The controller rechecks
the source, depfiles, results, PID 1 success, physical cgroup exit and
private namespace drain before accepting the diagnostic.

Only if a genuine successful `exit.json` exists and collection was
interrupted **before** `verified-drain.json` was written, collect it by
its actual `exit_sha`. This mode never starts a service.

```sh
sudo -n /usr/bin/python3 -IB "$kit/qualify.py" --deployment-plan-sha "$plan_sha" --collect-exit-sha "$exit_sha"
```

## What a successful diagnostic proves

The Rust program rechecks the closed predecessor, the prior correction at
91,686,820 and the exact refusal over all 84,913 positions. It reads the
14,609,503-byte slot index, checks all 432,000 epoch keys and performs
bounded keyed reads of the 7,736,993,734-byte CID index. The source indexes
remain unchanged. The program compares file identities before and after
the work. It reads no archive, snapshot or raw block payload.

Keep `accepted-build.json`, `verified-drain.json`, `output/build.json`
and `output/diagnostic.json` together. The last file contains every
candidate and every observed key for its CID, the original bucket and
row bytes, complete Eytzinger search paths, full and truncated hashes,
CID section offsets and lengths, and independent neighbor observations.
A match to the same CID can have a different row. The four existing
exclusions stay unchanged. All new candidates remain unclassified.

## Separate future certification

Use only the actual `alternate_slots_requiring_independent_finality` list.
For each key, obtain a separately reviewed finalized `getBlocks` page
within four slots on either side, clipped to epoch bounds, and a finalized
metadata-only `getBlock` for the key. Retain the exact request and response
pairs. Review the original finalized page, the new page, consecutive
heights, right parent slot and matching previous blockhash at each gap.
Inspect every alternate key, including those outside the replay span.
Unresolved or conflicting evidence remains a blocker.

A future, independently qualified comparison must bind all that material,
recompute each exact row and hash collision from both original indexes,
and check every finalized CID section through the seam and all four
checkpoints. It must preserve all 56,625 prior positions for strict overlap.
The diagnostic contains no generalized exception rule, approval to modify
the bitmap or source, authentication of future GCS objects, replay admission
or publication authority.
