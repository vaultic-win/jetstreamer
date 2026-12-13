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

Root separately runs the accepted original-index lookup under an admitted bound,
using the exact two held indexes and pinned audit helper in `request-plan.json`.
The existing `epoch212_91685157_source/prepare_source.py:index_rows` and
`epoch212_91671049_source/verify_prospect.py:legacy_section` supply the reviewed
bounded lookup method. Query 7,010 positions including the seam 91,685,157, compare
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
uses invocation `1433ce1d`; its full, strict, completion and drain receipts were
not available when this source review was prepared and must be supplied by root.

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

Eight tests pass, covering actual small immutable prior metadata and explicitly
synthetic future capture cases. No network, payload, service, seal, build,
admission, reservation or publication was performed by this source review.
