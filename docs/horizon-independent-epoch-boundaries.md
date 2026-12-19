# Independent epoch boundary expectations

`tools/horizon_epoch_boundaries.rs` prepares independent parent and terminal
expectations for the current reader before delivery. It reads finalized metadata
from `https://api.mainnet-beta.solana.com` without opening an archive, launching
replay or writing to R2.

## Choose a collection plan

| Plan schema | Epochs (inclusive) | Collection behavior |
| --- | --- | --- |
| `horizon-independent-epoch-boundary-plan-v1` | 201–300 | Exact terminal lookup. A proven skipped tail leaves evidence only. |
| `horizon-independent-epoch-boundary-plan-v2` | 101–300 | Exact lookup with a skipped-tail fallback. |
| `horizon-independent-epoch-boundary-plan-v3` | 1,000–1,000,000 | Same lookup as v2, with required Agave provenance. |
| `horizon-independent-epoch-boundary-plan-v4` | 1,000–1,000,000 | Both finalized cross-epoch links, including a successor for an exact terminal. Requires Agave provenance. |

For a modern epoch, select v4 when the supervisor needs independent evidence
for both links. Wait until a block in the following epoch has finalized. Replace
the example directory and digest placeholder with the actual approved values.

```json
{
  "schema": "horizon-independent-epoch-boundary-plan-v4",
  "epoch": 1000,
  "output_directory": "/srv/campaign/evidence/1000",
  "provenance_sha256": "<SHA-256 of the independently approved encoded Agave provenance>"
}
```

Plans v3 and v4 require a nonzero digest of exactly 64 lowercase hexadecimal
characters. RPC block headers cannot establish the runtime identity. Plans v1
and v2 omit `provenance_sha256` entirely.

Use canonical absolute paths for a root-owned, single-link mode-0444 plan
and an existing empty root-owned mode-0700 output directory. Run the sealed
binary as root with the SHA-256 digests of the plan bytes and executable.

```sh
horizon-epoch-boundaries "$PLAN" --plan-sha256 "$PLAN_SHA" --self-sha256 "$TOOL_SHA"
```

The collector creates `intent.json` exclusively before making requests. Preserve
failed attempts and use a fresh directory for each retry. Each request has a
30-second timeout and a 1 MiB response limit. TLS validation stays enabled and
redirects are disabled. Bound the enclosing service runtime as well.

## Both finalized links with a v4 plan

For epoch `N`, let `start = N × 432000` and `next = start + 432000`.
The six finalized requests use these exact names and inclusive slot ranges.

| Name | Method | Requested slots |
| --- | --- | --- |
| `first-block-census` | `getBlocks` | `start` through `start + 1023` |
| `first-block` | `getBlock` | First produced slot in that census |
| `parent-block` | `getBlock` | Parent named by the first block, before `start` |
| `terminal-block-census` | `getBlocks` | `next - 1024` through `next + 1023` |
| `terminal-block` | `getBlock` | Last produced slot before `next` |
| `successor-block` | `getBlock` | First produced slot at or after `next` |

Each census must contain strictly increasing slots within its range. The
combined 2,048-slot census must contain a block on both sides of the boundary.
The terminal must name the preceding produced slot if the census includes it.
Otherwise its parent must precede the census and remain inside the epoch.
For each link, the child must name its parent's slot and blockhash, and its
block height must equal the parent's height plus one. All four headers must
have an earlier parent, a height no greater than the slot and hashes that
decode to 32 bytes. Epoch-opening headers may include an unsigned
`numRewardPartitions` count even with rewards disabled.

Each response `NAME.json` has a `NAME-request.json` record binding the endpoint,
finalized parameters, request ID, collection times and response SHA-256. The
collector lists all 12 paths and digests in `epoch-N.json` under
`independent_evidence`. An exact terminal uses a v1 expectation with the
successor pair retained only in that evidence. A skipped tail uses a v2
expectation that also references the same pair in `successor`. A missing link
or inconsistent reply stops v4 collection before it writes an expectation.

Plans v1–v3 retain their original sequence. After the first census and
first/parent lookup, they request the exact final slot. A failed lookup triggers
separate tail and successor censuses. A skipped tail requires a direct successor
with the matching parent slot and previous blockhash. These plans do not collect
the combined census used by the supervisor.

Every file is created without overwriting and synced with its parent directory.
Preserve the recorded paths, seal the expectation and evidence read-only, and
grant the reader access before binding `epoch-N.json` in `epoch_expectations`.
The [supervisor](../generation-supervisor/src/engine/landing_links.rs) rechecks
the reader's pinned evidence. Collection alone authorizes neither publication
nor local removal. Full verification, local and authenticated remote playback,
and the supervisor's other landing checks still apply.

## Epochs ending in skipped slots

`horizon-current-reader-epoch-expectation-v1` still requires a produced block at
the epoch's final slot. A v2 expectation requires a last produced slot inside the
epoch and a `successor` object containing `slot`, `response` and `request`. The
latter two are immutable path/SHA-256 bindings and must also appear in
`independent_evidence`. The request must name the public mainnet RPC endpoint,
`getBlock`, finalized commitment and the exact successor slot. The response must
match its request ID and name the expected terminal slot/hash as its parent.
The successor must lie beyond the epoch's end; malformed or missing evidence
fails closed.

The uploader passes this evidence to strict full verification using
`--expected-successor SLOT PARENT_SLOT PARENT_HASH`, together with the independent
anchor and expected terminal. The verifier requires its actual final decoded
block to match that parent and requires a genuinely skipped tail. This option
does not allow partial or internal-only verification, omit PoH validation, or
replace full local and remote plugin playback.

Epoch 251's last produced block is 108863995,
followed by four skipped slots, and finalized successor 108864012 names that
block and its hash as parent. The immutable request/response evidence was
collected independently of the replay archive. The v2 collector plan binds
the retained successor request and response to the expectation.

Qualification covers a synthetic full 432,000-slot archive with a skipped tail,
ordinary complete playback, and rejection of missing/wrong successors, partial
coverage, missing epoch metadata and bad PoH. A root-only ignored native test in
`current_reader.rs` accepts `HORIZON_TEST_TAIL_EXPECTATION` as a JSON path/SHA-256
binding and validates the real sealed epoch-251 evidence through production
argument construction. Run native playback with the qualified
`RUST_MIN_STACK=67108864` setting. These tests do not verify a canonical mainnet
archive or authorize R2 publication. Rebuild and qualify the uploader and reader
acceptance against the published source before using v2 for production delivery.

### Foundation qualification, 2026-11-19

Published source `db1c31fe4e6d462a8e45c18c61f6b331a9c1a1c6` passed
25 verifier tests, nine ordinary reader-gate tests, the explicit native test of
sealed epoch-251 evidence, Clippy with warnings denied, and the synthetic native
playback cases above. The 131,073-update historical-capacity probe also passed.
The verifier and fixture were rebuilt from a fresh archive of that exact Git
commit and reproduced the tested binaries byte-for-byte. The accepted dependency
manifest's 165 hashes were rechecked successfully. The plugin and reader library
sources remain identical to the preceding `135657fe` acceptance; the only changed
reader paths are the verifier and synthetic fixture examples.

The rebuilt uploader and acceptance dossier are sealed on Foundation at
`/var/lib/jetstreamer/horizon-skipped-tail-qualified-db1c31fe-20261119-v1`.
Uploader SHA-256 is
`02ae4dd1eafbb614b8ddf984817b3d544cbf68180e62613818fd49ff972c4ba4`;
verifier SHA-256 is
`f31ada10fd7e25247176c602f72fdaecff51d2fcb95bf40a6956f4db837f1e1f`.
The dossier retains build commands, systemd test/build evidence, native results,
dependency checks and the exact predecessor acceptance. Serial compilation and
native qualification used a 2 GB memory cap, zero swap and four CPU cores' quota.
An initial synthetic retry omitted the required worker-stack setting and failed;
its evidence is retained. The corrected invocation passed with the 64 MiB
thread-stack value bound into the acceptance.

Fresh dormant reader plans for 247–251 are sealed at
`/var/lib/jetstreamer/horizon-reader-delivery247-251-db1c31fe-20261119-v2`.
They bind the new acceptance and independent boundaries, including the v2
successor expectation for 251. These plans are preparation only: fresh terminal
handoff, delivery resource admission, verification, upload and remote playback
remain required. The running epoch-205 audit retains its original plan and
cannot establish latest-branch compatibility after this verifier source change;
preserve its work and requalify through the normal current-reader gates.
