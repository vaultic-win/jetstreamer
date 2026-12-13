# E212 successor source review: 91,692,166

The next object in the retained NY5 listing after 91,685,157 is
`snapshot-91692166-5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t.tar.zst`,
generation `1629232342933916`, 8,672,408,392 bytes, CRC32C `YoSOhQ==`, MD5
`F142sHRkFxmwdAljjdqJNw==`. The cached object identity is a preparation input;
this package does not claim a fresh authentication or complete listing rehash.
Only a bounded 4,300-byte fragment of the named retained listing was copied into
review, identified in `basis.json`. The whole recorded listing digest remains
historical. Root must authenticate the pinned generations before source sealing.

The proposed new suffix is 91,685,158–91,692,166: 7,009 positions. Retained replay
from bootstrap 91,635,541 would emit 91,635,542–91,692,166: 56,625 positions.
New block/skip counts, first finalized suffix slot, terminal blockhash, original
index coverage and bytes are unknown until the requested capture and keyed index
comparison complete. Do not assume the next block count from previous intervals.

## Held input availability

Current sealed profile `489de479` and bootstrap custody `005a6e74` record the
8,615,654,334-byte slot 91,635,541 bootstrap with SHA `8bb6912d`, generation
`1629232349262936`, genesis and both exact original compact indexes. Four sources
total 16,367,277,715 logical bytes. Their existing paths and full identities are
in `basis.json`. The same store8 worker `3f5e8efe` and known cold cursor
92,024,232,604 apply. This is record-backed prospective reuse, not a fresh inode
or payload observation. Root rechecks the exact identities; no new snapshot
payload is requested for the retained replay route. A new small checkpoint-name
file will contain the eight existing names plus the new terminal name.

## Capture request and owner-only vector

`request-plan.json` contains all three exact GCS object requests, all 15 finalized
`getBlocks` requests (500 positions maximum), and the three header requests:
prior seam, first returned finalized slot, and new terminal. Headers request no
transactions or rewards. The capture authenticates the held bootstrap, the prior
seam object and the proposed terminal generation; it never downloads payloads.

Publish this source package and verify its bytes before root dispatches anything.
Root must fit and account for any actual metadata service. Proposed bound:
256 MiB RAM, no swap, 32 MiB evidence, one parent-selected free CPU, 900 seconds.
This is a candidate envelope, with no reservation or service created here. The
script also enforces the total monotonic deadline, file/total evidence limits,
45-second GCloud calls, 20-second RPC timeouts and at most two attempts per RPC.
It uses the already enrolled account without saving or printing credentials.
Root may run the following inside that separately admitted bounded context:

```sh
sudo -n -u ubuntu -H /usr/bin/python3 -IB "$source_package/capture_headers.py"
```

The fixed new capture directory is
`/home/ubuntu/.jetstreamer-private/epoch212-91692166-header-capture-dec13-v1`.
Every request and response is preserved with SHA-256 references. Incomplete
retries may reuse identical immutable bytes; completed receipt replacement is
refused. After root supplies the resulting receipt digest, offline review is:

```sh
sudo -n /usr/bin/python3 -IB "$source_package/review_capture.py" "$capture_sha256"
```

This validates identities, request/response bindings, finalized bounds and header
continuity. It does not qualify the original index or predecessor closure.

## Subsequent exact source and closure requirements

The new Rust draft `tools/horizon257-source-profile/src/bin/epoch212_91692166_retained_source.rs`
owns original-index qualification and closure. It reuses the published E229
compact parser and E212 keyed CID lookup layout. After its separate compiler and
test qualification, root runs it under a fresh admitted bound. It hashes the
14,609,503-byte slot index, compares all 56,625 output positions, and resolves
only the seam plus new suffix CIDs in the 7,736,993,734-byte index. It compares
the seam entry with the last prior accepted row and require its end offset
57,098,682,501. Compare every finalized suffix slot, preserve original CID and CAR
section offsets and record any compact-only collision. The prior exclusions
91,638,123 / 91,647,491 / 91,659,980 remain exact; do not extend or normalize them
without independent finalized evidence. No original-index body was read by this
source-preparation task. That phase must not accidentally reread the full 7.7 GB
index when keyed lookups and the accepted immutable identity suffice.

The actual producer terminal `b32b82d4` records invocation `81595794`, a successful
PID1 exit, eight checkpoints and private archive `4d202944` (13,740,466,293 bytes).
Its native seam tuple has raw next-write-version 92,134,885,252 and Bank hash
`sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa`. Native producer success is not
independent full PoH or strict verification. Genuine verifier launch `469c8a82`
uses invocation `1433ce1d`; root reported full PoH success at 04:48 UTC, with strict still running. The exact
full, strict, completion and drain references must still be supplied to the
validator by root; this source preparation did not poll the verifier.

Require full PoH over 49,616 positions / 43,300 blocks / 6,316 skips, plus strict
comparison over the preceding 42,394 positions with raw range
92,024,232,604–92,118,811,955. Cross-join the actual terminal, archive/manifest,
launch, admission, full/strict receipts, completion, PID1, watcher and physical
drain. Preserve and explain late guard invocation `f7a88737` (recorded exit-code
1 after producer exit); do not silently turn that into guard success. Root must
supply its exact event and current no-consumer/no-mount evidence as necessary.
The next replay then requires strict comparison of **all 49,616 positions** and
eight ten-field checkpoints over raw versions 92,024,232,604–92,134,885,252,
without translation. The terminal tuple for 91,692,166 is not known yet.

## Qualification and later plan

The accepted parent `0ca9d54a` at `1a465462` enables the presence correction only
for the exact 91,685,157 endpoint. `epoch212_presence.rs` currently has no
91,692,166 route. After actual capture/index/closure, add a narrow new endpoint,
source packet and finalized bitmap with old routes unchanged, retain all 22
previous exact parent tests and six ignored fixtures, and add genuine all-position
comparison plus changed-bound/checkpoint/cursor negatives. Qualify the parent
under the then-current controls and actual cache custody. Do not assume that an
old compiler target remains available or clean.

The new runtime also needs its own workerless noexec rejection, copied-worker EOF
fixture, sealed profile, guard, terminal collector, native/fleet registrations and
automatic full/strict verifier under the live E229/E227 control generation. Reuse
the established four-input retained route and minimal worker execution exception;
no extra protocol frames may be sent by the EOF fixture. Keep all older controls,
completed receipts and retained archive custody unchanged.

Historical allocation was CPUs 20–23 / guard24 / terminal25, 144 GiB producer,
160 GiB tree plus 10 GiB sampling and 128 MiB evidence, 36,000 seconds. Root needs
actual terminal physical tree/sampling evidence before selecting the successor
budget. No historical cap is enlarged here and no retirement credit is taken.
Scaling the recorded 20,643-second producer wall time by 56,625 / 49,616 suggests
about 6.54 hours, but the last interval slowed; this is planning context, not a
landing ETA. Full/strict limits should use the actual current verifier timings.

Run offline checks with:

```sh
sudo -n /usr/bin/python3 -IB "$source_package/test_metadata.py"
```

Ten tests pass, covering actual small immutable prior metadata and explicitly
synthetic future capture cases. No network, payload, service, seal, build,
admission, reservation or publication was performed by this source review.

## Native source compiler and invocation contract

The Rust validator is source only: it has not been compiled or executed by this
task. Eight Rust unit tests are drafted for exact closure joins, missing evidence,
late guard identity and monotonic order, checkpoint shape, compact bounds and the
byte-aligned prefix bitmap. The existing ten offline metadata tests remain the
only executed tests in this preparation. A fresh bounded compiler must retain
`anyhow`, `serde_json`, `sha2`, the libc `geteuid` ABI and the existing `libxxhash.so.0` ABI. No
Cargo dependency changes are proposed. Record actual compiler vectors, dependency
hashes, binary hash, test output and PID1 drain before sealing the source tool.

The static request JSON has exactly the following scope (the capture SHA must be
filled from the genuine capture): schema
`foundation-212-91692166-static-request-v1`, `capture={path,sha256}` pointing to
the fixed capture `retrieval.json`, and `publication_authorized=false`. Root
creates a fresh root-owned 0700 output directory in its admitted service.

```text
epoch212_91692166_retained_source prepare REQUEST SHA256 EXISTING_ROOT_0700_OUTPUT_DIR
epoch212_91692166_retained_source close STATIC SHA256 CLOSURE_REFERENCES SHA256 NEW_OUTPUT
```

`prepare` writes immutable names, bitmap, original rows and `static-source.json`.
`close` independently repeats the metadata and bounded index qualification, then
requires all actual predecessor receipts. It never reads the archive payload;
full archive validity comes from the independently completed verifier receipts,
while its exact retained inode and native manifest are rechecked.

The closure request schema is `foundation-212-91692166-closure-references-v1`,
with `prepared={path,sha256}`, `publication_authorized=false`, and `receipts`
containing `terminal`, `full_poh`, `strict_overlap`, `completion`, `drain`,
`launch`, `admission`, `watcher`, `pid1_exit`, `physical_closure`, and
`guard_late_event`, each an actual hash-bound reference. Fixed historical inputs
are pinned in the source. The physical receipt schema is
`foundation-212-91685157-physical-closure-v1`, matching the established E264
physical-export shape but using E212's genuine units, invocation IDs, PID
113318 and run root. It must bind the terminal and verifier drain, exact terminal
producer/guard/timer dictionaries, current successful drained watcher/verifier
properties, no surviving producer PID/cgroup members/mounts, and three actual
PID1 success events joined by their recorded cursors. The late guard event is
required separately and must prove the specific failure occurred after successful
producer exit; no event has been inferred from the E264 precedent.

The adjacent `epoch212_91692166_qualification` package selects the actual
reporting cohort explicitly; its README describes the remaining parent-owned gates. The V4 `f6c93bf1` release must not be carried across E229 adoption. The
reported new E229 native/collector/fleet acceptances are `ece92f40`, `c8ccaa1f`,
`bdd4cab2`, with native release `e1857897`; the root's then-current report must
join those actual proofs and preserve any retained E212/E266 verifier. A later
E227 native/collector/fleet transition must be bound separately. This source package provides no admission bypass, reservation or timer.
The qualifier remains uncompiled and cannot run until root selects and verifies
the exact current cohort, publishes the source and admits the bounded service.
