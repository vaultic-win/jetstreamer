# E264/E266 comparison before GCS authentication

This additive source compares already captured public finalized metadata against the
retained compact slot membership and original raw table. It is deliberately separate
from source qualification. No GCS freshness or authentication gate is removed; the
comparison never normalizes a table, accepts a new source, admits replay or publishes.
Original E264/E266 source packages and earlier cap policies remain unchanged.

The source worktree preserves both11a21fd4 and published999422288 ancestry, including
f592f766e. Named V1059 completion9b7471 and its four live owner registrations were
verified offline. No current owner, process, capacity, credential, index or payload
was read. Both actual `pricing*.report` paths accept that historical cut unchanged.
A later compatible cut must be bound at real admission; V1059 is no longer a current fit.

## Exact comparison

| Epoch | Retained prefix | New suffix | Finalized pages | Original raw | Compact bytes |
| --- | --- | --- | ---: | --- | ---: |
|264|114128537–114156709|114156710–114163221|26|c3f2979e…|15,875,725|
|266|115133734–115174703|115174704–115181040|25|9a78c74e…|14,576,860|

Each raw table is5,184,000 bytes. The admitted native comparison therefore reads
21,059,725 or19,760,860 index bytes, plus small metadata, and rehashes them before output.
It does not read a snapshot, archive or the multi-gigabyte CID-to-offset index. All
public request/response refs are immutable source pins; the child revalidates complete,
nonoverlapping finalized pages, sorted integer slots, exact first/seam/terminal/parent
headers and all their hashes. E2646300/212 and E2665400/937 blocks/skips must match.
The successful previous full/strict closure is separately rehashed and bound.

The compact parser follows the existing compact layout, salted XXH64 fingerprints and
Eytzinger search. Inline seed-zero XXH64 avoids adding a libxxhash binary dependency;
three fixed reference vectors and synthetic compact positives/mutations are in the
native tests. Source review and rustfmt are not native execution. The future real
comparison independently exercises every membership lookup in the new suffix and
also compares raw/compact membership throughout the retained prefix. RPC truth is
limited to the new suffix; prefix disagreements are labeled separately and never
reclassified using uncaptured RPC. Report every disagreement with slot, raw extent,
compact CID bytes, finalized membership (null for old prefix) and `unclassified`.
Zero disagreements is not GCS authentication, historical normalization or a Bank proof.

## Current-control wrapper and executable recipe

`pricing264.py` and `pricing266.py` derive from the published V5b E230 pricing source
SHA c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62.
Exactly two source substitutions select this package's candidate contract and the
relevant epoch inventory row. The four owner, E229 reversible membership, guard,
E227 controller, E256 delivery, full unmodified census and26 GiB held-RAM checks stay
byte-identical. No owner is removed from the actual fitted census. The older membership
view exists only to validate the inherited controller, as in the accepted E230 route.

Proposed candidates are30–31 (exclude94–95) for264 and60–61 (exclude124–125) for266:
1 GiB no-swap hard RAM including128 MiB tmpfs,128 MiB evidence,120 seconds total and
90 seconds reporting headroom. They are not reservations or a current fit. The
candidate ROOT is `/var/lib/jetstreamer/horizonE-TARGET-pre-gcs-compact-v1`.

`qualification.recipe(epoch, completion_ref, ROOT/output, published_revision)` returns
four exact command arrays: test compile; eight normal native tests; executable compile;
actual comparison. It copies the accepted E266 Rust1.98 source-builder argv and its
three pinned anyhow/serde_json/sha2 rlibs verbatim. No new Cargo dependency or native
archive is required. The output path is exclusive `ROOT/output/comparison.json`.
`recipe-*-v1059-example.json` are explicitly non-admissible templates with no source
revision; do not present them as source publication or a fresh fit. Regenerate after
root publishes/reviews the actual source and selects the current accepted cut.

The program entry point after genuine build qualification is:

```
/path/to/qualified/compare 264 /var/lib/jetstreamer/horizon264-114163221-pre-gcs-compact-v1/output/comparison.json
/path/to/qualified/compare 266 /var/lib/jetstreamer/horizon266-115181040-pre-gcs-compact-v1/output/comparison.json
```

An already accepted identical executable can serve the second epoch; bind its real
artifact, tests, depfiles, source map and PID1 drain, then admit the second comparison
separately. Do not compile it again solely to change the epoch argument. Neither
comparison overlaps a shared admission without explicit native owner enrollment.

Root's existing qualified execution controller must:

1. Publish and verify all exact source bytes, bind the actual toolchain/rlibs, Rust-seal
   the deployment and retain the entire pricing dependency closure (peer229 and its
   inherited sources), not just these new adapter files.
2. Under the existing cycle lock call `checked_controls(I)`, bind the current `report`,
   collect the exact accepted native census, then `live(I, census, report, controls)`.
   The fresh method requires census age under90 seconds and enough report headroom.
3. Account both compiler and comparison through actual PID1 admission/guard proof before
   useful work. Use read-only/noexec bindings for all index inputs and genuine metadata;
   executable output is confined to charged private scratch. Root-owned0400 metadata
   and the user-owned0600 E264 compact require the intended privileged reader with only
   necessary traversal/read capability, proven in that sandbox. Do not weaken modes.
4. Execute all native tests and the actual comparison; collect exact commands, stdout,
   depfiles, hashes, invocation-bound PID1 result and whole cgroup/guard/tmpfs drain.
   The pure `validate` matcher is not an authenticated acceptance writer. Preserve any
   failure or disagreement. Root's real controller/permit and seal are still required;
   this package has no autonomous service launcher or lock operation.

The original fresh authenticated GCS3-describe gate for each successor remains mandatory
for later source acceptance, followed by original-index/native capability, custody,
Bank/history/terminal, guard/ledger and fresh full-roster fit. This comparison cannot
consume the old484/704/864 GiB runtime-cap ambiguity as permission to change a cap.

## Validation performed by this source task

Only named immutable/saved public metadata and repository source were read. All51 pages
were rehashed and their shapes/counts validated offline; all eight edge pairs are pinned.
Native tests and actual index comparison remain unrun. Static tests verify the original
pricing delta, both real V1059 owner joins, receipts, page coverage, budget, current-cut
mutations, and separation from source/GCS authority. No build, staging, live observation,
resource change, transfer, payload access or push occurred.
