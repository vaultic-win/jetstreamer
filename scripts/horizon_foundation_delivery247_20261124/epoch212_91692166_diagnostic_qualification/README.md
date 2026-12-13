# E212 91692166 compact-index diagnostic

This is an additive diagnostic generation based on fe0e0e661. The original
source validator and qualifier stay unchanged. V1 compiled, passed its eight
native tests, and refused the exact new-candidate gate; it never accepted source.
The fixed failure receipt 16a73690 binds IID1084436a, all preserved V1 references,
the unsuccessful PID1 exit and its physical drain. The diagnostic pins the same
static request 2e4886cc and authenticated capture 3082c4ba. It must not be used to
rewrite V1 evidence or to manufacture an accepted source packet.

The new Rust file has the eight original tests plus two diagnostic tests. It
hashes the 14,609,503-byte original slot index and compares all 56,625 retained
output positions against the accepted prefix bitmap and complete new finalized
capture (6,100 blocks, 909 skips). It records every additional compact-only query
slot, preserving the exact three historical exclusions. For each extra it emits
raw compact directory and tree-row bytes, hash preimage, full and truncated hash,
matched CID, keyed CID-index traversal and original CAR section offsets/length.
It scans the same already-loaded small slot index over exactly 432,000 epoch
positions to find all alternate query keys resolving to each candidate CID.
This does not scan or rehash the 7.7 GB CID index and reads no block or snapshot
payload. CID reads are bounded header/directory/tree-row reads only.

Each candidate includes nearest finalized predecessor/successor and any already
captured header links. Absent neighbor/candidate headers are marked as requiring
independent capture, not guessed. A compact lookup match alone does not identify
which query key is the original slot. Classification remains `unclassified` and
source acceptance, correction authority, replay and publication are all false.
The complete JSON evidence must fit within 16 MiB; no truncated result can pass.

The executable exposes only:

```text
epoch212_91692166_compact_diagnostic diagnose REQUEST SHA256 NEW_OUTPUT
```

The bounded qualifier selects `--cohort v4` or `--cohort e229` explicitly. V4
uses the current accepted v1031+ original controls plus E231 width/supplemental
proof. E229 requires private137005b/restored8302d's exact actual native, collector
and fleet evidence and an accepted report with each retained E212 peer either
still retained or genuinely full/strict closed. E227 requires another explicit
cohort. No old or synthetic report is published by the qualifier.

Root's inert review vector, after publishing and checking this source, is:

```text
sudo -n /usr/bin/python3 -IB PACKAGE/prepare.py review --mode compile
  --cohort v4|e229 --source-request REQUEST 2e4886cc10735391ccde4f56e0dd17a3c1fa47ba755378351b469466c0d3a450
  --report COMPLETION SHA256 --dispatch-release V4_DISPATCH_RELEASE SHA256
  --native-release SELECTED_NATIVE_RELEASE SHA256
  --registration231 ACTUAL_REGISTRATION SHA256
  --source-tree PUBLISHED_SOURCE_TREE --published-revision PUBLISHED_COMMIT
  --cpus CPU0 CPU1 --stage NEW_STAGE
```

`REQUEST` is the fixed static-request.json in
`/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/metadata-212-91692166-1032-v1`.
Root uses `prepare` to create its chosen fresh stage, the generated `seal.py`, and
then the sealed kit's `qualify.py --deployment-plan-sha DEPLOYMENT_PLAN_SHA`. Fixed fresh kit:
`/var/lib/jetstreamer/horizon212-91692166-compact-diagnostic-build-dec13-v1`.
No closure mode or replay admission exists in this diagnostic command surface.

Inherited limits: two selected physical CPUs, 1 GiB RAM including the capped
private tmpfs, no swap, 128 MiB persistent evidence, 120 seconds. Every admission
uses a fresh selected native census, complete accepted fitter, exact live guard
set, E231/E229 startup exclusions and the shared cycle lock. The observation
must leave the genuine 120+90 seconds before its next 1800-second floor.
Qualification records ten actual native tests, both depfiles, all command exits,
artifact digest, exact diagnostic packet, PID1 success and actual service drain.
An accepted *build* receipt means only that the diagnostic completed; its
`source_accepted` and `correction_authorized` fields remain false.

Offline Python tests exercise genuine failure/control metadata, explicit future
E229 retained-peer views in memory, negative promotion cases, exact request and
command paths, and unchanged V1 source. The Rust diagnostic is source only until
root separately compiles and admits it. No runtime, index, payload, credential,
network, seal or publication action was performed by this preparation.
