# E212 independent alternate finality and original index comparison

This package keeps the four prior exclusions, the original refusal and
the unclassified diagnostic intact. The three new lookup pairs below come
from the accepted full epoch search. They need separate evidence of
ancestry and presence on the finalized chain.

| Gap query | Alternate query | Bucket | Low 24 bits | Shared byte offset in the slot index |
|---|---|---|---|---|
| 91,699,447 | 91,691,175 | 32 | 1,654,221 | 12,464,542 |
| 91,700,826 | 91,862,028 | 15 | 11,646,448 | 5,901,934 |
| 91,712,944 | 91,804,409 | 26 | 2,077,786 | 10,176,958 |

The first alternate belongs to the previously verified prefix. It must
retain its original slot, CID and extent, with block height 81,895,544.
The other two alternates lie outside the requested 84,913 positions.
Neither extends the requested range.

## Offline review

Run these commands from the published repository root. They read the
specified original controls and metadata, use synthetic alternate replies
in memory and do no live capture, index reading, build or staging.

```sh
pkg=scripts/horizon_foundation_delivery247_20261124/epoch212_alternate_finality_v1062
sudo -n env E212_APPROVED_FINALITY=1 /usr/bin/python3 -IB "$pkg/test_alternate_headers.py"
sudo -n env E212_APPROVED_FINALITY=1 /usr/bin/python3 -IB "$pkg/test_finality.py"
sudo -n /usr/bin/python3 -IB "$pkg/alternate_headers.py" verify
```

The actor SHA-256 is
`f92cb1307c053fbbe5712bfbf99f5694e9a92c0cc7148acbcff1ef0393401def`.
The release SHA-256 printed by verify is
`0e64c3d412e7709f45ab1596a9d9670e1d0806ab5279e05d59be005edd9cddf8`.
This digest binds the actor and the prior acceptance, diagnostic packet,
PID 1 drains, edge capture and all authorized query parameters.

## Capture window

Use the owner’s bounded metadata service after publication and a fresh
fit. The owner creates and syncs one new empty directory at
`/home/ubuntu/.jetstreamer-private/epoch212-alternate-finality-headers-dec13-v1`,
owned by UID and GID 1000 with mode 0700. Expose only this directory for
writes with the rest of the home filesystem read only. Pass its genuine
device and inode in the authorized service command.

```sh
release=0e64c3d412e7709f45ab1596a9d9670e1d0806ab5279e05d59be005edd9cddf8
/usr/bin/python3 -IB "$pkg/alternate_headers.py" capture "$release" --precreated "$device" "$inode"
```

Run as UID and GID 1000 under a new actual systemd invocation with 128 MiB
of RAM, no swap, at most 2 MiB of metadata, a 120-second service cap
and the internal 90-second deadline. The actor issues exactly nine
finalized public requests, spaced at least four seconds apart, allowing at
most one transient retry per request. It uses no credentials, proxy or redirects.
For each alternate in ascending order it requests a header only, the exact
parent header and the finalized page spanning both positions, with at least
four positions on either side of the alternate. A parent more than 256
slots behind is outside the reviewed scope. Each request and its exact raw
response are bound in one exclusive 0400 numbered file. The tenth file is
`retrieval.json`.

After successful PID 1 exit and physical drain, check the actual receipt
against the invocation in the launch record.

```sh
sudo -n /usr/bin/python3 -IB "$pkg/alternate_headers.py" check "$release" "$iid" "$alternate_sha"
```

Keep the root-owned 0400 owner receipt at
`$audit/212-alternate-finality-owner-dec13-v1/drain.json`. The comparison
requires the authenticated receipt digest and a
`foundation-212-headers-exit-v1` object with the actual `invocation_id`,
the `report` reference to retrieval.json and `summary` from check, a
`pid1_success` cursor, and both `original_pid_drained` and
`cgroup_drained` true. The owner retains the launch, exit and fit records.

### Interrupted metadata capture

Preserve the failed service and evidence. Only after its owner has proved
the actual invocation and physical drain, inspect that invocation’s
numbered prefix. Record the printed `prefix_sha256` in the next admission.
Use a new invocation, a fresh fit and the same directory.

```sh
sudo -n /usr/bin/python3 -IB "$pkg/alternate_headers.py" inspect "$release" "$previous_iid"
/usr/bin/python3 -IB "$pkg/alternate_headers.py" capture "$release" --resume "$previous_iid" "$prefix_sha"
```

The prefix digest includes directory and file identities, hashes, the
previous invocation and the release. Only missing records can be appended.
Malformed files, unexpected entries, contradictory headers and a completed
generation stop recovery. Keep all contradictory evidence for review.

## Offline comparison window

Use the published revision containing this package and the original E212
sources. Supply the current compatible routine completion and its digest.
The actual owner drain and alternate retrieval digests are required, and
remain independent from the old diagnostic hash.

```sh
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
owner_drain="$audit/212-alternate-finality-owner-dec13-v1/drain.json"
stage="$audit/212-alternate-finality-offline-dec13-v1"
kit=/var/lib/jetstreamer/horizon212-after91692166-alternate-finality-dec13-v1
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" review verify --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --alternate-sha "$alternate_sha" --owner-drain "$owner_drain" "$owner_sha"
sudo -n /usr/bin/python3 -IB "$pkg/prepare.py" prepare verify --revision "$revision" --report "$report" "$report_sha" --stage "$stage" --alternate-sha "$alternate_sha" --owner-drain "$owner_drain" "$owner_sha"
sudo -n /usr/bin/python3 -IB "$stage/seal.py"
```

Require matching plan digests from review, preparation and the Rust sealer.
Use the actual plan SHA-256 below. This admits one private offline service.
It retains the V5b owner and guard checks, the E227 controller, E256
delivery and 26 GiB held memory charge. It requires the current owners,
a fresh native census, CPUs 20 and 21 with siblings 84 and 85 available,
1 GiB of RAM including private temporary storage, no swap, 128 MiB
persistent growth and more than 210 seconds of report headroom. The
service limit is 120 seconds. Serialize it with other unregistered work
and keep clear of pending verifier handoffs.

```sh
sudo -n /usr/bin/python3 -IB "$kit/qualify.py" --deployment-plan-sha "$plan_sha"
```

The action retains all 18 ordinary and two explicitly selected diagnostic
tests, adds five ordinary and one real-receipt test, then executes the
comparison. The wrapper checks all 26 test results, compiler outputs,
source maps, PID 1 success, physical drain and namespace closure before
issuing `accepted-build.json`. If collection was interrupted following a
successful service exit, append `--collect-exit-sha "$exit_sha"` to the
same command to collect the recorded exit without a second launch.

## How to interpret the result

The original diagnostic must reproduce exactly, including all 432,000
query keys, the complete discrepancy set and each index path. Only the
checkout location of the byte-identical basis may differ. For each pair,
the distinct preimages and full XXH64 hashes must give the same descriptor,
low 24 bits, tree search, physical row, CID and original keyed extent.
Both the original finalized gap bridge and the alternate parent and child
must verify. The checker discards only the three gap lookups from this
in-memory comparison and runs the original four-exclusion check again.
It compares the original seam and all 24,700 suffix rows in ordered extents
and reads back the 84,913-position bitmap, checkpoint names and 24,701
section rows before writing `output/original-comparison.json`.

This result establishes an index comparison. It reads no CAR payload,
does not decode a block, and gives no authority to normalize data, alter
an index, qualify a successor source, start replay, publish output or
claim successor PoH. Those require separate evidence and admission.
