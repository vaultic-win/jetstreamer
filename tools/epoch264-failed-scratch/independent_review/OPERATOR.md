# Independent E264 historical and staged-reference review

This source-only contractor reconstructs the original failure from **64 small control
references (332,195 bytes)**. It does not observe current services, processes, application
queues or mounts; classify leaves; read payloads; or produce a no-consumer attestation.
It leaves the existing E230 reviewer and all runtime artifacts unchanged. Its source
checkout is based on published `c891d84727037c85702af009b3299ad6168775e5`.

Run the metadata/source commands below as the controller. They are the only executable
commands supplied by this package. Redirecting their stdout to a new private evidence
file is optional. Such a historical report is not a live authority statement.

```sh
E264_REVIEW=/home/ubuntu/.jetstreamer-private/foundation264-reference-review-v992-dec12/tools/epoch264-failed-scratch/independent_review
sudo -n /usr/bin/python3 -IB "$E264_REVIEW/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$E264_REVIEW/lineage.py"
sudo -n /usr/bin/python3 -IB "$E264_REVIEW/source_review.py"
```

`source_review.py` reads fixed Git blobs and executes only the extracted pure `retarget`
function. It never imports or executes the retry preparer, renderer, fixture or launcher.
The metadata reader rejects payload suffixes, candidate roots and paths outside its two
approved control roots. All reads require root ownership, one link, canonical paths,
bounded length, exact SHA-256 and stable stat identity. The two original 0600 guard stop
records are the only owner-writable exception, at their exact pinned paths/digests.

## What the historical evidence establishes

Original root:
`/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1`

Worker relative path:
`scratch/.historical-runtime/jetstreamer-historical-parent-fBrgWG/jetstreamer-historical-v1.7.15-O6Zqm7`

Original root/worker inodes are 64236678/64237245 on device 66305. The genuine
classification summary `1d061a38` and build acceptance `c5fb1389` bind source
`c891d8472`, six actual native selectors, PID1 success and each physical drain. The
helper authenticates every classification's accepted result and original stdout.

| Scope | Inode | Files | Allocated leaf bytes | Acceptance SHA prefix |
| --- | ---: | ---: | ---: | --- |
| accounts-state/0 | 65244295 | 67,202 | 93,725,028,352 | f773140e |
| accounts-state/1 | 65244296 | 67,497 | 95,080,955,904 | f4b89854 |
| accounts-state/2 | 65244297 | 67,788 | 93,756,968,960 | 24288b07 |
| accounts-state/3 | 65244298 | 67,760 | 94,143,647,744 | b7fa3e30 |
| unpacked/accounts, separate | 64237843 | 227,496 | 28,543,459,328 | fe973cd8 |

The four temporary shards total **270,247 leaves and 376,706,600,960 bytes**. None
has been retired by this review. The separate unpacked result must not be folded into
the temporary-shard proof. The classifier authenticated metadata only; it did not prove
file contents, current absence of consumers, or disposability.

The historical launch selected slots 114128537–114149276 from cold bootstrap 114128536.
Registration `df08b299`, profile `fb287351`, runner `0b319a12` and guard plan `c2b63bee`
bind PID 2521242, start ticks 18156910 and IID `51bc42829c2a405aaee31939f6417dc9`.
Stop intent `7dac35ae`, completion `bd8c5103`, terminal `47e49355` and PID1 exit
`d46d8e8f` establish the original SIGTERM tree-cap failure, drained producer/guard,
inactive timer at closure and null private output. Preserve all of those paths.

Original controls handoff `84bb6ad7` and dispatch `df702f9f` identify the corrected
guard operator at source `4d49c0fb`: launcher `43b0940a` and startup `de3c639c`.
The launcher requires the original run root not to exist before creating its layout.
The startup argv opens the declared ledger/snapshot and original scratch; the protective
guard watches the whole run root. These source facts explain historical behavior; they
do not establish that no alternative invocation is queued today.

Watcher `225061ad`, historical IID `8242ce6c41e94048bea7a1c3d40f6d73`, names the
OnSuccess dispatcher `foundation-264-114149276-retained-verification-dispatch-v1.service`.
The installed verifier actor `3aca75d8` calls `check-retained264-114149276-poh-terminal`
through `drained_inputs()` before fitting or starting the worker. A failed terminal is
not a valid successful replay input. Still inspect the actual queued/indirect routes.

The verifier installation pathname has three distinct recorded generations:

| Installation digest | Actual location of these bytes | Source revision |
| --- | --- | --- |
| d9783219 | `…-private-verification-v1-retained-before-controls231-dec12-v3` | 2acc0b4f |
| 70ccb3a3 | `…-private-verification-v1-retained-before-controls212-dec12-v3` | adf3bf54 |
| 8cc9f57b | `…-private-verification-v1` | 87b74f68 |

Each later installation binds its predecessor. Each retained scope, actor and service
file matches its own installation. The watcher points to d9783219, not the present
bytes at that permanent pathname. Do not replace historical identities with whichever
file occupies the pathname now.

## Reuse and reproduction

The exact source candidate `41a5d74d` records 20,740 positions, 19,700 original-entry
blocks and 1,040 skips, with 22,880,728,035 indexed bytes. Its source packet is
`84894841`; it retains the bootstrap, frozen Bank witness `11ce6c2e`, previous seam
and private PoH closure, and the original checkpoint names and slot-range override.
No fresh snapshot ingress is required for the retained route. No raw write translation
or normalized-history acceptance is inferred.

The seven source objects are outside the failed root. Their stored metadata agrees
between the source candidate and original runtime profile:

| Kind | Size | Inode |
| --- | ---: | ---: |
| bootstrap 114128536 | 15,549,422,023 | 42205950 |
| genesis | 20,144 | 236832890 |
| epoch 263 slot ranges | 5,184,000 | 176900226 |
| epoch 264 slot ranges | 5,184,000 | 203482682 |
| epoch 263 slot-to-CID | 15,528,868 | 5587167 |
| epoch 264 CID-to-offset | 11,370,508,842 | 5587170 |
| epoch 264 slot-to-CID | 15,875,725 | 5587169 |

Their total is **26,961,723,602 bytes**. Full paths, hashes, modes and timestamps are in
the generated historical graph. Bootstrap custody `03f83850` binds its single-copy
readback and generation 1641252998165930. This review reuses those recorded identities
and does not rehash any payload. A later reproduction proof must either bind an applicable
qualified complete input-integrity receipt plus unchanged custody or perform one admitted
shared pass over all seven objects. Do not reread them once per shard.

The planned retry at source `aa84cced9c8dd0eda418059db9373fed68c250ea` is a separate
576 GiB `retained-v2` generation. The source test applies its pure retarget function to
the exact sealed original namespace plan `4e898236`. All seven source bindings remain
byte-for-byte identical apart from destination paths; all argv/environment runtime paths
move to v2. The retry reads the original terminal, stop intent, stop completion and PID1
exit metadata. It declares no old account-shard input. This is source analysis only:
new namespace evidence, profile/control pins, build qualification, current fit and
deployment still need the controller's actual evidence. No v2 runtime was generated here.

Preserve the original root and its output, trace, receipts, state, ledger, input/index
destinations, bound worker, genesis and snapshots. A retry or subsequent checkpoint
may still use the seven external inputs and prior receipts. Their separation from the
four candidate directories is explicit; scratch disposition must never include them.

## Independent staged authority review

At the controller's next coordinated proof window, reuse the already accepted routine
report and native release. Do not take a duplicate fleet census to populate an independent
statement. The authority holder supplies actual sources for these seven categories:

1. System/user service definitions, jobs, timers, paths and sockets. Review the producer,
   guard service/timer, watcher, dispatcher, verifier worker and collection unit. Bound
   each observational systemctl query to 15 seconds and 4 MiB. An incomplete result is
   unresolved. Resolve installed inactive definitions and reverse activation links as
   well as loaded units; inspect existing user managers only where they own a route.
2. OnSuccess/OnFailure, aliases, templates, generators, wrappers and routing environment.
   Follow the watcher chain above and the exact corrected startup package. A live or queued
   direct launcher still counts even if a normal success gate would reject its input.
3. Local controller/Gent work registrations, paused actions, delayed retry callbacks and
   application queues. Use the controlling owner's established local inventory. A message
   or historical script alone is not an executable consumer; an accepted queued callback
   is not disproven by an empty inbox. Do not send new remote requests for this review.
4. Staged E229/E230/E264/E266 and other registered launches/prehooks. Resolve their actual
   argv, bind sources, working roots, file descriptors and aliases. The aa84 retry is
   declared disjoint in source, but its actual installed/queued generation must be checked.
5. Current native owners, guards, auxiliaries, E227 projection and retained mounts. Bind
   owner IIDs from the current accepted observation/admission; the proof reconciles them
   against its fresh locked fit. No hardcoded owner count or assumption that E227 is live.
6. Kernel references, alternate mount views and message queues. The native review needs
   cwd/root/exe, mappings, file descriptors/fdinfo, namespace handles, loop/swap/locks,
   event handles and registered asynchronous references. An actual route carrying selected
   FDs through SCM_RIGHTS or io_uring needs owner evidence of drain or exclusion. A generic
   unrelated socket is not a blocker; a reachable opaque holder remains unresolved.
7. Reproduction and original-generation metadata. Bind this historical graph, exact
   classifications, input-integrity proof and original/retry source. Treat reads of the
   precise authenticated historical JSONs separately from reads of shard files or parents.

For the original unit set, proposed read-only commands are:

```sh
timeout 15 systemctl --system --no-pager list-jobs --all
timeout 15 systemctl --system --no-pager list-timers --all
timeout 15 systemctl --system --no-pager list-sockets --all
timeout 15 systemctl --system --no-pager show \
  --property=Id,Names,LoadState,ActiveState,SubState,Job,InvocationID,FragmentPath,DropInPaths,UnitFileState,Triggers,TriggeredBy,Requires,Wants,UpheldBy,PartOf,OnSuccess,OnFailure,Restart,MainPID,ControlGroup \
  horizon-qualify-264-114149276-retained-disk-v1.service \
  horizon-264-114149276-retained-disk-protective-v1.service \
  horizon-264-114149276-retained-disk-protective-v1.timer \
  epoch264-114149276-retained-disk-terminal-v1.service \
  foundation-264-114149276-retained-verification-dispatch-v1.service \
  qa-foundation-264-114149276-retained-private-verification-v1.service \
  foundation-264-114149276-retained-verification-collect-v1.service
```

These commands have **not** been run by this source reviewer. The controller's capture
must enforce its byte bound without treating truncation as success and preserve command
status, UTC/boot and source authority. Follow actual edges discovered, not a recursive
workspace search. An inactive historical definition needs exact file identity and no
queued/indirect trigger; do not exempt a prefix. Stop the authority-capture helper before
the admitted native proof so it cannot become a transient reference itself.

The proposed E264 staging contract can preserve E230's seven `inventory` categories with
per-category `sources`, `entries`, `source_index`, `conclusion` and `unresolved`, plus
actual boot, failed IID, current report/release, selected classification references and
owner IIDs. Only the authority holder may set `no-selected-shard-consumer` and empty
unresolved lists after those checks. Keep expiry within 1,800 seconds and valid through
the proof. This package deliberately does not generate such a successful statement.

## Concrete native-proof adaptation gates

E230 revision `6efe1247fab629189aaf59c9b7a77f8a62f4bd50` is source reference only;
its corrected kernel-view qualification was pending when this task began. The existing
E230 binary/plan cannot be invoked for E264: it pins different roots, IID, units,
classifier generation, ten native tests, result schema and four reproduction inputs.

A separately qualified E264 dry-proof adapter must:

- Bind c5fb1389, the six E264 classifier selectors and original source c891d8472; check
  exact selected class acceptances and their full result schema, including the four
  explicit false/zero fields absent from E230's original classification JSON.
- Reuse the descriptor scanner and failed-evidence validator from E264; add a bounded
  reproduction implementation for the **seven** stored bindings and E264's actual source,
  Bank, predecessor, namespace and startup references. The E264 classifier intentionally
  has no `retained()` implementation. Its current evidence reader has a different
  `pinned_json` signature and visibility, so mechanical name substitution does not compile.
- Reuse reviewed generic scan/kernel routines from the corrected source and preserve
  applicable negative selectors. For the devtmpfs exception, require PF_KTHREAD on every
  member, the matching noncampaign root device/inode, exactly one devtmpfs `/` mount,
  unchanged task start ticks/mount digest in a second enumeration, and no unseen held
  namespace ID. Reject userspace sharing, other roots, campaign devices and changed views.
  Do not exempt a PID or namespace number from a historical observation.
- Replace E230-specific launch/verifier names and original metadata allowances with exact
  E264 identities. The planned retry reads four old JSON receipts, while E230's native
  metadata allowance covers only terminal/profile. Add only demonstrably necessary
  authenticated read-only metadata descriptors; never allow candidate ancestors or a
  broad state-directory prefix.
- Preserve current admission, owner/guard/projector, lifecycle locks, role capabilities,
  source containment, before/after ledger checks, bounded proof duration, actual PID1
  success and physical drain. An E264-specific source build is required; a source hash or
  prior classifier acceptance cannot substitute for it.

Start with the inherited two-CPU/2 GiB noswap/512 MiB output envelope, on a controller-
selected free slot. Price the 26.96 GB shared reproduction pass and both selected-leaf
metadata passes explicitly; E230's 780-second proof bound is not an E264 timing result.
Keep the next reporting deadline margin and all current owners. There is no reservation,
fresh fit, native E264 proof executable or successful no-consumer result from this task.

For `unpacked/accounts`, later add a separate bounded streaming comparison against the
authenticated retained bootstrap: canonical member names, exact complete membership,
lengths and contents, no traversal/links/duplicates, stable original/candidate identities,
and the same consumer proof. Stream without extracting a second snapshot. The current
227,496-file metadata ledger alone cannot establish that comparison. Leave those 28.54 GB
untouched while the independently eligible four-shard proof proceeds.

All dry proofs retire zero bytes. Any later disposition belongs to the controller under
the existing scratch authority and needs fresh consumption/custody revalidation at the
actual action. This package contains no destructive implementation or disposition command.
