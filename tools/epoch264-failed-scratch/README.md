# Original failed E264 scratch classification

This source prepares read-only measurement of five scratch directories from the original
E264 replay ending at slot 114149276. It does not retire files, inspect consumers, read
snapshot or index payloads, or authorize disposition. Root controls publication, build
qualification, current admission and any later action.

The original invocation is `51bc42829c2a405aaee31939f6417dc9`, unit
`horizon-qualify-264-114149276-retained-disk-v1.service`. Its pinned terminal records
`failed-needs-repair`, SIGTERM, producer and guard drain, and no private output. The guard
reported 412,978,851,840 physical bytes against its 412,316,860,416-byte (384 GiB) tree cap.
Filesystem availability in that sample was 1,783,775,371,264 bytes. The stop proves a
configured tree-budget failure, not a filesystem-capacity failure or successful replay.

The failed whole-tree figure is an upper bound from the retained guard sample, not a
candidate leaf measurement. **Candidate sizes remain unknown and bytes retired are zero.**
Only a qualified classifier's accepted receipt establishes candidate leaf bytes. Directory
blocks alone must never be reported as payload size or reclaimed space.

## Exact scope

The original root is:

`/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1`

The worker beneath it is:

`scratch/.historical-runtime/jetstreamer-historical-parent-fBrgWG/jetstreamer-historical-v1.7.15-O6Zqm7`

Every listed directory is on device 66305 and owned by UID/GID 1000/1000. Preparation
collected only bounded immediate metadata from seven scaffold directories (at most 32
entries each), with no numeric leaf enumeration. The exact observation is in
[`topology.json`](topology.json).

| Scaffold | Inode | Mode |
| --- | ---: | --- |
| original root | 64236678 | 0700 |
| scratch | 64237342 | 0700 |
| scratch/.historical-runtime | 64237092 | 0700 |
| historical parent fBrgWG | 64237100 | 0700 |
| historical worker O6Zqm7 | 64237245 | 0700 |
| worker/accounts-state | 65244294 | 0700 |
| worker/unpacked | 64237834 | 0700 |

| Phase | Literal scope relative to worker | Inode | Mode | Directory blocks only |
| --- | --- | ---: | --- | ---: |
| classify-0 | accounts-state/0 | 65244295 | 0700 | 5400 |
| classify-1 | accounts-state/1 | 65244296 | 0700 | 5552 |
| classify-2 | accounts-state/2 | 65244297 | 0700 | 5400 |
| classify-3 | accounts-state/3 | 65244298 | 0700 | 5448 |
| classify-4 | unpacked/accounts | 64237843 | 0755 | 31984 |

The descriptor scanner is derived from the accepted E230 v2 scanner. It retains
`openat2` resolution beneath exact ancestor descriptors with no symlink or mount crossing,
canonical numeric `<slot>.<id>` names, regular-file/owner/mode/link checks, duplicate-inode
refusal, a one-million-leaf bound and target identity rechecks. Runtime account slots may
not exceed 114149276; unpacked account slots may not exceed bootstrap 114128536. Each
leaf is opened with `O_PATH` for metadata only. The output contains allocated leaf bytes,
the target directory's block count, candidate count and a deterministic ledger digest.
The scanner takes both original lifecycle locks; these locks do not establish a fresh
no-consumer claim and no such claim is made by classification.

## Failure and preservation evidence

`evidence.rs` checks seven exact small root-owned receipts: terminal, stop intent, stop
completion, PID1 exit, cadence registration, guard plan and profile. It also follows the
registration's six bounded control references, including bootstrap custody. Reads have
a 1 MiB ceiling, no symlink traversal, stable file identity and exact SHA-256 checks.
The existing owner-writable 0600 guard receipts remain unchanged; they are accepted
only with their original digest and single-link root ownership. Other known immutable
receipts and the profile are left at their existing modes.

The pinned profile records all seven held inputs: bootstrap, genesis, two slot-range
tables and three compact index files. Their recorded path, destination, device, inode,
size and kind are checked for the exact original roster and separation from scratch.
This authenticates the stored binding metadata, not current payload contents. Neither
those source files nor their bind destinations are opened by the classifier. The original
input/index/ledger/output/receipts/state directories, trace, worker, genesis, snapshots
and all reproduction evidence stay intact. No E230 source is changed.

## Qualification

See [`qualification/README.md`](qualification/README.md) for root-owned publication,
sealing, bounded compilation and separate classification admissions. This source alone
does not qualify a binary or reserve resources. Future deletion or broader consumer/input
checks need separate reviewed code and authorization; this binary has no such operations.
