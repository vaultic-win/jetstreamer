# Original E264 failed-scratch dry proof

This package prepares a bounded, read-only proof for selected numeric AppendVec
shards `accounts-state/0` through `accounts-state/3` in the original failed E264
generation. It provides no retirement, move, quarantine, replay or publication
operation. The separate `unpacked/accounts` classification is excluded; it needs
an authenticated snapshot-member/content comparison before any later disposition.
Successful proof still reports zero retired bytes and grants no disposition authority.

The exact failed producer IID is `51bc42829c2a405aaee31939f6417dc9`, target
114149276 from bootstrap 114128536. Its original state directory is
`/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1`; its run root is
`/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1`.
The original guard stopped it at 412,978,851,840 physical bytes against a
412,316,860,416-byte budget. The terminal has no private output. Original failure,
registration, guard and SIGTERM/drain checks come from the accepted classifier.
Retried generations and their evidence remain separate.

## Source and accepted provenance

The E264 classifier was built from `c891d84727037c85702af009b3299ad6168775e5`.
Its actual build acceptance SHA-256 is
`c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866`.
The classification summary SHA-256 is
`1d061a380c496a3cc34b5400a614e7128966fd918feafce9f6f136f56333ebcc`.
The four selected shards contain 270,247 leaves and 376,706,600,960 allocated
leaf bytes. These are classified bytes, not reclaimed capacity.

The generic reference checks come from E230 v3 at
`0702e4954c5e7bde508bfc59462dbffc045d138a`, whose accepted build is
`7e17d42c60c8593c78473fd9217990b43e445406be61392aed7a9726d9ba9bcd` and
actual accepted dry proof is
`9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761`.
`kernel_view.rs` is byte-identical to that accepted source, SHA-256
`3baede662cfde597f6737743f1ede1b5b958834a0eb6494f34ebe638c86c7e2f`.
The preparer authenticates the donor recipes, test selectors, PID1 events,
physical drains and actual E230 proof before constructing an E264 package.
E230's acceptance is provenance, not acceptance of this new adapter.

The renderer retains the exact E264 descriptor/classifier functions up to its
old CLI. The new binary exposes only `proof PLAN SHA`. It preserves the original
small failure reader under a private name and adds a bounded JSON bridge for
the generic reviewer. All seventeen E230 reviewer selectors are retained, with
two E264 reproduction selectors added. The recipe has twenty-one commands:
test compilation, nineteen individual exact tests, and final binary compilation.
Three selected ignored tests read only the original failure metadata, historical
E230 namespace diagnostics, or E264 reproduction declarations. The build also
runs the inherited disposable ext4 descriptor test. Native qualification has to
run in its own admitted build; Python tests and Rust parsing do not replace it.

## Operator sequence

All commands in this section are for the controlling Foundation operator. Publish
the reviewed source to `account-updates` and verify containment before preparing
or sealing the package. Use a clean checkout of that published source. Preparation
will reject changed donor bytes, missing dependencies, unpublished source, an
existing stage, or an existing kit. It does not fabricate accepted evidence.

```sh
Q="$PWD/tools/epoch264-failed-scratch/review"
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
K=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v1
P=/home/ubuntu/.jetstreamer-private
N=/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json
NH=3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA"
BH=c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866
C0H=f773140eac7442905de8689380d52916a5d7abbd3c06b171dce882d1647211bd
C1H=f4b89854f4271ea48e77fb1fa8a53b86e2bc32e926524f72b1f8e406828d6619
C2H=24288b075004e1841b66e2ff7d72f3de5a119bbd766305014d6ebf62acc75b60
C3H=b7fa3e302332f326afbc3686294dcc9df6203ad47f7cf035d52922b4d040ef68

sudo -n /usr/bin/python3 -IB "$Q/prepare.py" \
  --stage "$P/epoch264-original-reference-review-stage-dec12-v1" \
  --classifier-acceptance "$B/control/build/accepted.json" "$BH" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build \
  --release "$N" "$NH" --report "$R" "$RH"
# After the actual invocation exits and drains:
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Select the actual current qualified native release for each phase; `N`/`NH`
above identify the baseline, not a reservation. The release validator checks
current compiled-source equivalence, required donor tests, exact build/drain and
publication containment. `R`/`RH` must name an actual accepted routine completion
at v992 or later with sufficient remaining time, not a future observation.
No resource census or fit has been performed by source preparation.

Before proof, the independent reviewer must supply an actual staging document.
After that review, compose inputs from the selected real classifier acceptances.
The following example selects all four shards. `STAGING` and `SH` are the genuine
review's path and SHA-256. `INPUTS` is a new file under a root-owned private
evidence directory; set `IH` to the composer's printed SHA-256.

```sh
sudo -n /usr/bin/python3 -IB "$Q/compose.py" \
  --build "$B/control/build/accepted.json" "$BH" \
  --classification "$B/control/classify-0/accepted.json" "$C0H" \
  --classification "$B/control/classify-1/accepted.json" "$C1H" \
  --classification "$B/control/classify-2/accepted.json" "$C2H" \
  --classification "$B/control/classify-3/accepted.json" "$C3H" \
  --independent-staging "$STAGING" "$SH" --output "$INPUTS"
sudo -n /usr/bin/python3 -IB "$K/admit.py" proof \
  --release "$N" "$NH" --report "$R" "$RH" \
  --review-inputs "$INPUTS" "$IH"
# After the actual invocation exits and drains:
sudo -n /usr/bin/python3 -IB "$K/finish.py" proof
```

Each admission uses a fresh native full-roster census and locked fit. Proposed
bounds are CPUs 32–33 with siblings 96–97 accounted, 2 GiB hard RAM, zero swap,
512 MiB persistent space and 128 MiB private noswap tmpfs within RAM. Build has
a 240-second ceiling; proof has 780 seconds. Each requires its duration plus
90 seconds before the reporting deadline. Existing owners, guard timers, held
RAM and current E227 controller are charged through the unchanged accepted
`8a3e00b4` projector and fitter. Unknown concurrent workloads require resolution
before admission. A configured ceiling does not establish completion time.

Build uses private networking/devices and `CAP_DAC_READ_SEARCH`. Proof retains
private networking and read-only system/home, exposes host procfs, permits
read-only loop status, and uses only `CAP_DAC_READ_SEARCH` and `CAP_SYS_PTRACE`.
Effective, permitted and bounding capabilities are checked separately. Output
and private temporary storage are the only writable paths. No `CAP_SYS_ADMIN`,
namespace entry or mount operation is added. Finish accepts only the exact
invocation, all required output/test lines, PID1 success and physical drain.

## Independent authority evidence

Supply a root-owned, nonwritable, single-link JSON with schema
`foundation-264-original-independent-staging-review-v2`, a nonempty actual
`reviewer`, current `boot_id`, the original failed `invocation_id`, exact
`current_report` and `native_release` references, `selected_shards`, and matching
`reviewed_classifications` rows of `{shard,acceptance:{path,sha256}}`.
`reviewed_unix_seconds` through `expires_unix_seconds` may span at most 1,800
seconds and must cover the proof through its final recheck. Both
`retirement_authorized` and `publication_authorized` are false.

`owner_invocations` must contain the actual native and auxiliary owner IIDs,
including the E227 controller if present. `owners.py ADMISSION SHA` prints them
from already recorded admission and census evidence. The fresh proof fit must
agree exactly. It is unnecessary to create a second census or predict the
proof's future IID merely to prepare the review. Actual current ownership and
queue authority still require independent examination.

`inventory` must cover all seven categories in `inputs.py:CATEGORIES`: system
and user service/job/timer/path/socket state; activation hooks/templates/generators
and environment; Gent/queue/retry registrations; sealed prepared and delayed
launches; native owners/guards/auxiliary/retained mounts; kernel handles/namespaces
and message queues; reproduction and failed-generation metadata. Each category
contains `conclusion="no-selected-shard-consumer"`, `unresolved=[]`, `entries`,
and nonempty exact `{path,sha256}` JSON `sources`. Each entry has an actual
`identity`, factual `basis`, valid `source_index`, and one relationship of
`disjoint-current-owner`, `historical-readonly-metadata`, `inactive-no-trigger`
or `no-candidate-reference`. Empty queues can have empty entries when supported
by their source. Sources are bounded to 4 MiB and 128 unique references total;
one genuine source may support several categories. Do not include credentials.

Optional `inactive_original_definitions` rows bind exact inactive unit files by
path, SHA-256 and unit, with `no_queued_or_indirect_activation:true` only after
individual review. Seven exact original units are checked before and after:

* `horizon-qualify-264-114149276-retained-disk-v1.service`
* `horizon-264-114149276-retained-disk-protective-v1.service`
* `horizon-264-114149276-retained-disk-protective-v1.timer`
* `epoch264-114149276-retained-disk-terminal-v1.service`
* `foundation-264-114149276-retained-verification-dispatch-v1.service`
* `qa-foundation-264-114149276-retained-private-verification-v1.service`
* `foundation-264-114149276-retained-verification-collect-v1.service`

Historical path references do not alone prove consumption. Resolve actual
reachability through wrappers, environment files, templates, activation edges,
opaque queues and delayed triggers. Unknown consumers, unresolved kernel queues,
active references or uninspectable authority remain concrete proof blockers.
The preparer and composer never manufacture this staging attestation.

## Reproduction and live proof

The selected original directory inodes are 65244295–65244298, under run inode
64236678 and worker inode 64237245 on device 66305. Accepted descriptor-based
classification rechecks each full ledger before and after proof, including exact
file identities, timestamps, link counts, modes and allocated blocks. It does
not read the candidate AppendVec payloads.

Seven exact external inputs are whole-file rehashed once, shared across every
selected shard. Their pinned profile declares full paths, physical identity,
owner/group/mode, size, mtime/ctime and SHA-256:

| Input | Bytes | Inode |
| --- | ---: | ---: |
| Slot 114128536 bootstrap | 15,549,422,023 | 42205950 |
| Genesis | 20,144 | 236832890 |
| E263 raw slot ranges | 5,184,000 | 176900226 |
| E264 raw slot ranges | 5,184,000 | 203482682 |
| E263 slot-to-CID index | 15,528,868 | 5587167 |
| E264 CID-to-offset/size index | 11,370,508,842 | 5587170 |
| E264 slot-to-CID index | 15,875,725 | 5587169 |
| **Total** | **26,961,723,602** | |

The hash loop uses a 1 MiB buffer and checks descriptor/path stability. An
individual input is capped at 16 GiB. Supplemental reproduction covers the
profile, checkpoints, extent, custody, Bank witness, source and source packet,
predecessor terminal/drain/completion/profile, namespace fixture drain, slot
ranges, node/worker/guard binaries and original bound-worker copy. Controls are
capped at 16 MiB and binaries at 512 MiB. These bytes are additional to the seven
input total. All identities are compared before and after the complete proof.

The only historical read-only metadata FD/mapping exceptions are the exact
SHA-bound original terminal, profile, stop intent, stop completion and PID1 exit
JSONs. Candidate aliases remain forbidden even when read-only. The inherited
scanner checks tasks, FDs, executable/cwd/root, maps, actual native/guard IIDs,
mount aliases, staged definitions, loop/swap/lock/event handles and namespace
holders. The unchanged corrected kernel check permits only independently
verified PF_KTHREAD membership with a single private devtmpfs root on a device
different from the campaign device. It rechecks mount graph, task identity,
start ticks and membership; unresolved userspace/held namespaces still fail.

Only the resulting `$K/control/proof/accepted.json` proves an actual completed
review for its selected scopes and interval. Preserve original evidence and
failed attempts. Any later disposition needs its own reviewed implementation,
fresh identity/no-consumer checks and operator admission. This package contains
none and reports no reclaimed capacity.

## Source-only validation

```sh
/usr/bin/python3 -IB "$Q/test_source.py"
sudo -n /usr/bin/python3 -IB "$Q/test_accepted.py"
```

The first command has six synthetic/source tests. The second has five tests of
small accepted metadata/source receipts. Neither executes the nineteen required
native tests, opens payloads, scans candidate directories or observes live units.
Rust syntax parsing is separate from compilation and runtime acceptance.
