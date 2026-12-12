# E266 retained namespace and copied-worker EOF preparation

These are two independent, serial qualification fixtures for the accepted source
through slot **115161723**. They are source preparation, not admission or replay.
The original bootstrap remains 115133733. Full scope is 27990 positions / 22400
blocks / 5590 skips. The strict predecessor overlap is 21683 positions, preserving
all ten fields of each checkpoint and raw cursor `[188195934302,188269652132)`.
The new segment is 115155417–115161723 (5200 blocks and 1107 skips).

`prepare.py` validates actual accepted compiler output, its exact source candidate,
the prior full/strict collector closure, all five checkpoint identities and the
independent sealed copies of source metadata. It leaves the accepted original
paths unchanged. It takes explicit source receipt, source revision/hash and
completed report arguments; it never synthesizes accepted source evidence.

The current accepted source is:

- `horizon266-115161723-retained-source-build-dec12-v1/accepted-build.json`:
  `0dfbb8b93ddcb9cdab7ea10e1aba66f10129f31bf97cc5f6bd69e44516c504b8`.
- The same directory's `output/source-candidate.json`:
  `9590d1d308d75c7eeec5fcfaf76ac7ccb6eeb14901be16dd997452845f9cbc58`.
- Source revision `b2353ceadf0cd73526db8d8ccde0f33674b5a64b`, source file
  `tools/horizon257-source-profile/src/bin/epoch266_115161723_retained_source.rs`,
  SHA-256 `64b74b92243ea55e80936885a65196d73d57360d391e98f32d84aa456ec40880`.
- Existing draft namespace plan at
  `AUDIT/266-next-115161723/source-v1001-dec12-v1/namespace-plan.json`:
  `19380486674aac9eac13c98e98e7420b477ff985353b0a853bfa5f401db02c47`.

The controls are the genuinely qualified E212 native release `4c596a03…` and
fleet acceptance `0c653b67…`, not the earlier proposed controls. A completed
v1001 or later report must bind that exact pair. V1001 completion is
`9ab3c3eeb254b85ea39a7664cb27b905ffe03f2a01bae361fed0ce71c1cfc9f2`.
Each launch requires enough time for its 90-second bound plus 60 seconds of
reporting headroom before that report's next routine deadline. If the report is
too old, supply a newer completed report using this same pair; if controls have
changed, qualify a separately reviewed package. No stale fit is reused.

## Controller sequence

1. Review and publish the namespace source. Verify exact source bytes and remote
   containment. The runtime rechecks both committed and current branch bytes.
2. Run `prepare.py` with `--base-plan PATH SHA256`, `--acceptance PATH SHA256`,
   `--candidate PATH SHA256`, `--source-sha256`, `--source-revision`,
   `--report PATH SHA256`, `--namespace-revision`, `--namespace-tree` and a new
   `--stage` path. This writes only inert metadata and scripts beneath `--stage`.
   It neither seals nor deploys anything. Use the final published namespace
   revision and checkout for the last two provenance arguments.
3. Seal the two generated deployment plans through the qualified Rust sealer.
   Preserve the exact member set and the original mounts, files and receipts.
   No new payload transfer or compiler is needed for these Python fixtures.
4. Admit the workerless fixture with the current full-roster census and fresh fit.
   Its command is `sudo -n /usr/bin/python3 -IB
   /var/lib/jetstreamer/horizon266-115161723-retained-workerless-dec12-v1/fixture.py qualify`.
   The parent checks six snapshot names/five post-bootstrap checkpoints and then
   the kernel must reject its copied worker with EACCES on noexec scratch. The
   parent exit is exactly 1; the fixture wrapper exits 0 only after validating
   that expected failure, empty output, actual guard release and mount proof.
5. After the workerless producer and guard genuinely drain, independently admit
   the EOF fixture with another fresh census/fit. Command:
   `sudo -n /usr/bin/python3 -IB
   /var/lib/jetstreamer/horizon266-115161723-retained-worker-eof-dec12-v1/fixture.py
   qualify ACTUAL_WORKERLESS_VERIFIED_DRAIN_SHA256`.
   It requires the new workerless receipt, not a predecessor receipt.
6. Retain both independent `verified-drain.json` receipts and roots consumed into
   their kits. A separate production launcher must bind both proofs and obtain
   its own controls/guard/fit. These receipts do not authorize replay or publication.

Each phase proposes CPU60 plus guard61, excluding siblings124–125, 2 GiB producer
RAM plus 1 GiB guard, no swap, 144 MiB new disk and 90 seconds maximum. Each is
separately fitted, never overlapped with its predecessor. These are proposed
charges, not reservations. Retained payload copies are not duplicated.

The EOF fixture keeps six source mounts `ro,nosuid,nodev,noexec`. Scratch remains
noexec, except the exact precreated uid/gid1000 mode0700
`scratch/worker-execution-proof` child exposed through one `ExecPaths` entry.
It copies at most 8 MiB, validates the worker's full SHA-256, distinct inode and
0550 mode, executes it with an open empty stdin pipe, verifies its actual
credentials, PID ancestry, executable, cgroup and private mount namespace, then
closes stdin without any Initialize or replay frame. It requires exit0, zero
stdout/stderr and a reaped child within five seconds. Guard release is tied to
the exact fixture invocation and scope. No broad executable scratch exception
or source noexec relaxation is introduced.

## Offline checks

Run with the intended privileged reader, because genuine receipts are private:

```sh
sudo -n python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_namespace/test_namespace.py -v
```

The 13 tests cover actual accepted source/control/report/closure metadata,
source/authority/report mutations, ordered checkpoints, all six file identities
and mount flags, private propagation, privilege drop, prerequisite negative
receipt mutations, copied-worker identity/PID/cgroup/namespace/EOF mutations,
exact seal membership, inert imports, regenerated fixture equality and the
schema-only mount-helper delta. Synthetic parser receipts exist only in memory.
No test invokes a worker, compiler, service, mount, census or fitter.

The retained source's six native selectors already passed in the actual source
acceptance: `real_source_and_disjoint_intervals`, `altered_scope_or_counts_rejected`,
`held_inode_or_owner_drift_rejected`, `raw_extent_overflow_and_skipped_offsets_rejected`,
`verifier_digest_and_iid_require_lower_hex`, and `real_closure_and_mutations`.
They are not rerun or substituted here.

GCS terminal identity remains historical-only. These fixture checks do not
refresh GCloud authority or prove a new terminal Bank witness. Production and
full/strict verification remain separate work owned by the controller.
