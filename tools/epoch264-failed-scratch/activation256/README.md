# E264 four-shard proof and checked ledgers under E256 delivery controls

Only the primary controller runs these commands. Work from the clean, published
checkout containing this directory and its full ancestry. Keep all earlier kits,
receipts and failed units intact. An original command reference stopped the v2
proof. Finish inspection commands before admission. Run each command separately
with no original replay paths, unit names or waiting shell snippets in any
coordinator or monitor command line. The same kernel and indirect-reference
vetoes apply.

The sealed E212-only v3 package pins CPUs 0–1, its kit, its own unit, its actor
and the old release. The v4 proof authenticates its 15 files and manifest, uses
the same E212 historical compiler release and checks the same recorded veto.
Only the proof's own kit and unit literals change in Rust. Preserve the earlier
proof generation untouched. The v5 checker requires the actual new v4 build and
proof, each with its own successful PID 1 invocation and physical drain.

All four admissions require an E256-aware completed routine report, v1003 or
later, with the actual uploader claim, launch, admission, replay handoff and
matching fleet sample. Supply its absolute completion path in R and SHA-256 in
RH. A later cut may advance the same uploader to a verified Rust completion
with full readback and ready pair. A missing uploader without that completion,
a new uploader identity or a census disagreement requires investigation before
proceeding. Each admission authenticates both E256 builds, all 127 native and
51 fleet selectors, 88 registry prerequisites, three earlier E212 builds and
823 prior plus 710 current compiled paths. The exact E256 module copy and the
restored original must both match. A new controls generation needs separate
review.

Request CPUs 4–5 and exclude siblings 68–69 only through a fresh full fit.
The limit is 2 GiB RAM, zero swap, 128 MiB private tmpfs inside RAM and 512 MiB
persistent space. Account for every current owner, guard, auxiliary, held mount
and the absence of the prior E227 controller. The older compiler's CPUs 20–21
are historical. Each build and the check have 240 seconds and require over
330 seconds before the next report. The proof has 780 seconds and requires
over 870 seconds. No capacity is reserved. Use a new staging folder and repeat
independent review on a report or owner change.

## Shared inputs and v4 build

Set R and RH to the genuine current completion before invoking the commands.
Each finish requires success and full drain of that exact admission. Use the
reviewed Git transport settings for the current-tip check.

```sh
P=/home/ubuntu/.jetstreamer-private
A="$P/queue-audit-20261210.vrXfEf6g"
Q="$PWD/tools/epoch264-failed-scratch"
OP="$Q/activation256"
V=/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1
N="$V-native/native-roster-release.json"
NH=c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634
G="$V-fleet/accepted-build.json"
GH=08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a
PK="$A/256-delivery-controls-v1002-dec12-v1/sealed-kits.json"
PKH=6d17a7f7b3627cd749c9e194525ea9364497af1a80d9639266133ecc0b4e35e0
E=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
EH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
K=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v4
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/proof.py" --stage "$P/epoch264-review-stage-dec12-v4" \
  --compiler-packet "$PK" "$PKH" --native-release "$N" "$NH" \
  --fleet-acceptance "$G" "$GH" --completed-report "$R" "$RH" --seal
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
# After successful drain
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

## Independent review for each role

Set ROLE to proof for v4 or check for v5. Set BH to that role's accepted
build SHA. Choose an unused suffix in F. The inspector emits an incomplete
template and supporting references. Resolve all seven categories using the
[primary review checklist](../review_retry_v1001/README.md#primary-controllers-independent-review)
with the current E256 delivery report and actual owners, including E212
and all incumbents. Only the numeric accounts-state shards 0–3 are eligible.
Exclude unpacked accounts. Use new root-owned 0400 evidence, at most 4 MiB per
source and 128 unique references. The launch owner list must equal the current
native and auxiliary invocation map. Timers are verified separately.
The checker additionally needs an immutable source in the owner category with
the fields source_census, owner_invocations, boot_id, report and native_release.
Use the actual census recorded under this report, with a matching completion.
A past build census alone cannot establish who owns the data now.

```sh
F=original-264-review-staging-v1003-dec12-v1
T="$A/$F"
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role "$ROLE" --build-sha "$BH" --report "$R" "$RH" --folder "$F"
```

Only after the independent review has resolved each open question, record
independent-staging.json under T. Supply its SHA in SH and that of the
unaltered template in TH. The following commands only validate and compose.

```sh
sudo -n /usr/bin/python3 -IB "$OP/inspect264.py" --role "$ROLE" --build-sha "$BH" --validate "$F" "$TH" "$SH"
B=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1/control
sudo -n /usr/bin/python3 -IB "$Q/review/compose.py" \
 --build "$B/build/accepted.json" c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866 \
 --classification "$B/classify-0/accepted.json" f773140eac7442905de8689380d52916a5d7abbd3c06b171dce882d1647211bd \
 --classification "$B/classify-1/accepted.json" f4b89854f4271ea48e77fb1fa8a53b86e2bc32e926524f72b1f8e406828d6619 \
 --classification "$B/classify-2/accepted.json" 24288b075004e1841b66e2ff7d72f3de5a119bbd766305014d6ebf62acc75b60 \
 --classification "$B/classify-3/accepted.json" b7fa3e302332f326afbc3686294dcc9df6203ad47f7cf035d52922b4d040ef68 \
 --independent-staging "$T/independent-staging.json" "$SH" --output "$T/review-inputs.json"
```

## Read-only v4 proof

Use IH from the actual review-inputs.json above. This run independently checks
all four classification ledgers, hashes the seven retained inputs once
(26,961,723,602 bytes) and rechecks reproduction evidence, owners, staging,
processes, kernel references, mounts and queues under both locks. A failed
veto or missing success blocks all later steps.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" proof --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" --review-inputs "$T/review-inputs.json" "$IH"
# After successful drain
sudo -n /usr/bin/python3 -IB "$K/finish.py" proof
```

## V5 checker build

Set DH and DBH from the actual v4 proof and build acceptance digests. Refresh
R and RH when necessary. The checker rebuilds all 17 expected proof sources
in memory and checks the on-disk files. The two offline compiler commands use
the same six dependencies. The 19 proof tests remain mandatory and the checker
adds five selectors, including the historical v3-named rejection test with
the v4 paths, invocation IDs and genuine result hashes.

```sh
OLD=/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v4
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v5
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/check.py" \
  --stage "$P/epoch264-original-shard-ledger-stage-dec12-v5" \
  --dry-proof "$OLD/control/proof/accepted.json" "$DH" --dry-build "$OLD/control/build/accepted.json" "$DBH" \
  --compiler-packet "$PK" "$PKH" --native-release "$N" "$NH" \
  --fleet-acceptance "$G" "$GH" --completed-report "$R" "$RH" --seal
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH"
# After successful drain
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

## Check-only authority and v5 ledger run

Repeat the independent review section with ROLE set to check, a fresh F,
the new BH, and newly bound TH, SH and IH. Supply the reviewed owner's census
as REVIEWED_CENSUS and REVIEWED_CENSUS_SHA. The controller must separately
establish the canonical OUT directory on device 66305 as root-owned 0700,
preserving conflicts. Provide four new immutable root-owned single-link
review files. Follow the [four declaration fields and evidence requirements](../check_retry_v1001/README.md#current-independent-staging-and-per-scope-check-authority)
using this v4 proof, v5 checker binary and the new owner review. The schema is
foundation-264-original-failed-scratch-review-v1. Use the original failed
invocation 51bc42829c2a405aaee31939f6417dc9. Only check_only is true among
action permissions. No tool here authors an approval. S0 through S3 are the
actual review digests. Set AH from the authority composer before admission.

```sh
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
INPUTS="$T/review-inputs.json"
AUTHORITY_BUNDLE="$T/check-authorities.json"
sudo -n /usr/bin/python3 -IB "$K/authority.py" \
  --review-inputs "$INPUTS" "$IH" --owner-census "$REVIEWED_CENSUS" "$REVIEWED_CENSUS_SHA" \
  --scope-review "$OUT/review-$S0.json" "$S0" --scope-review "$OUT/review-$S1.json" "$S1" \
  --scope-review "$OUT/review-$S2.json" "$S2" --scope-review "$OUT/review-$S3.json" "$S3" \
  --output "$AUTHORITY_BUNDLE"
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$K/admit.py" check \
  --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$E" "$EH" \
  --review-inputs "$INPUTS" "$IH" --check-authorities "$AUTHORITY_BUNDLE" "$AH"
# After successful drain and all four receipts
sudo -n /usr/bin/python3 -IB "$K/finish.py" check
```

The checker repeats the current proof and writes only new control evidence,
the four ledgers and their receipts. It never changes replay data or retires
storage. Both phases authorize zero capacity credit and no publication.

## Offline tests

Run the following in isolation for in-memory reports, receipts, source
rendering and parser checks. The native selectors must run under actual root
qualification before any operational claim.

```sh
sudo -n /usr/bin/python3 -IB "$OP/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$OP/test_check.py"
```
