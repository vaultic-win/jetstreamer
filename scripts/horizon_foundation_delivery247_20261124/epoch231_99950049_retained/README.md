# Retained epoch 231 source through 99,950,049

This source-only candidate follows the accepted composite for 99,941,839:
`bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d`.
It is not a replay admission or a new runtime implementation.

The nearest endpoint in the retained NY5 listing is 99,950,049, accounts hash
`DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz`, generation
`1633715441455710`, size 10,286,397,692 bytes. The listing is historical metadata,
not a fresh authenticated observation of that object. Refresh that exact metadata
before it is used as a runtime target authority; no target snapshot download is needed.

Reuse the held snapshot at 99,919,374. It is 10,205,180,990 bytes, SHA-256
`4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1`,
and its actual retained custody is bound by the source packet. This path requires
zero new bootstrap payload bytes. It requires recording the entire replay,
including overlap, beginning at 99,919,375.

| Scope | Positions | Blocks | Skips |
| --- | ---: | ---: | ---: |
| Full 99,919,375–99,950,049 | 30,675 | 28,000 | 2,675 |
| Prior overlap through 99,941,839 | 22,465 | 20,700 | 1,765 |
| New 99,941,840–99,950,049 | 8,210 | 7,300 | 910 |

The new 7,300 compact-index block members exactly match nine finalized getBlocks
pages. Three new finalized getBlock headers bind the first new block and the final
two blocks. The existing finalized 99,941,839 header is reused. The endpoint
blockhash is `Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF`, height 89,539,500.
No archive or snapshot payload was read to prepare this source.

The source validator accepts the genuine prior full-PoH result and separate strict
recovery result through the root-accepted composite. The original verifier
`8867878fe7054c25a4333cb124f66790` failed its later strict phase. Its success must
never be invented. Successful recovery `c63fdb7280dc44aeac8f842d80ba2a45` proves
the prior 15,114-position overlap through 99,934,488. That proof does not replace
the next 22,465-position strict overlap requirement through 99,941,839.

The next replay must compare every raw account/write/transaction/slot field in the
entire overlap, and all ten checkpoint fields at 99,926,737, 99,934,488 and
99,941,839. The common raw-write start is 118,278,697,028. The new overlap's end
exclusive is 118,351,150,055; its seam write_count is 635. Cursor normalization is
not authorized. Existing comparator output uses a historical `normalized_sha256`
field name; the new route must retain the production strict raw-field comparison.

## Qualification still required

1. Publish this source through the root's coordinated account-updates union, prove
   exact source equivalence, then use the bounded source recipe in the handoff.
   Seven pure Rust tests, one explicitly selected ignored actual-metadata test,
   and actual source-candidate generation remain unexecuted.
2. Extend the worker in a separate `epoch231-retained-99950049` feature. Preserve
   bootstrap 99,919,374 and set END_EXCLUSIVE=99,950,050. The accepted worker
   `2af55a13…` currently stops at 99,941,840 and cannot run this endpoint unchanged.
3. Add the corresponding parent feature, build provenance inputs and a new
   retained_99950049 module. Bind the exact source proposal, all three intermediate
   checkpoints, the accepted composite, and a new private execution root. The
   accepted parent `e184dd60…` currently caps END at 99,941,839.
4. Qualify worker/parent, kernel workerless namespace, live accounting, guard,
   terminal collector and fleet routes; then install the full-PoH plus strict
   22,465-position successor handoff. Preserve current qualified routes and healthy
   epoch 227/253/256 work.
5. Root must admit the replay using current measured resources and source/runtime
   provenance. This packet reserves no CPU, RAM, disk or execution window.

The source validator uses hash-pinned bounded metadata reads, the compact index,
stat-only held input identities and a final recheck before exclusive output
creation. It does not read an archive or snapshot body. Its output deliberately
keeps runtime reuse, new replay/full-PoH/strict verification and publication false.
