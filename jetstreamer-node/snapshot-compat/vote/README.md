# Historical E1000 Vote authorization and commission

The fourth E1000 warmup stopped on 2026-12-25 at slot 431988464 in
epoch 999. Entry 0, block transaction 0, instruction 0 returned
`InvalidInstructionData`. The mainnet block time was **2026-07-10
09:53:15 UTC**. The same signed transaction succeeded for 36,600 compute
units (CU) and a fee of 10,000 lamports.

This private build adds four feature-gated changes to the
[rooted sBPF v3 producer](../sbpf/README.md). The first addresses the
instruction failure. The second covers reward accounting at the epoch
boundary. The third activates the instruction account limit from a
pending feature account. The fourth handles System Program account
prefunding. The restored Bank must report these exact
mainnet activations.
[The restore check](active.rs) also requires the corresponding runtime
flags. It never turns them on.

| Feature | Mainnet account | Activation slot |
| --- | --- | ---: |
| Vote state V4 | `Gx4XFcrVMt4HUvPzTpTSVkdDVgcDSjKhDN1RqRS6KDuZ` | 409968000 |
| SIMD-0312 account prefunding | `6sPDzwyARRExKH52LECxcGoqziH8G7SZofwuxi8Ja331` | 422928004 |
| SIMD-0249 delayed commission | `76dHtohc2s5dR3ahJyBxs7eJJVipFkaPdih9CLgTTb4B` | 428112000 |
| SIMD-0387 BLS key management | `AnAP9zPV4KL7czAPQbFhpDKV2tx7g4UGNbK9wvXwjaRo` | 431568000 |

The earlier sBPF v3 activation check at 428976000 remains mandatory.

### Check the pending feature at the epoch boundary

SIMD-0406 limits each top-level instruction to 255 account references,
including repeats. Its feature account is
`6aHuNsUmwSzCEMjrBzBCYaxHAyAcQBjVES92JigHBDuC`. Check the finalized
activation request at slot 431633304, transaction 1220, signature
`jn7WdnDhMvQpUPr522JRQaZEp9gnTPzuaN7Vi8T1x5n5NTK9hkReiTFqLtDt6HbFjXqz4aV9R3JPS2oHTK9Brde`.
The signed 335-byte legacy transaction has SHA-256
`cf05d7402fea05fe93106f120270993b5bf4108cbdf8e3d8b74ceff416f9de6b`.
It funded the account, allocated nine bytes and assigned it to the
feature program. Check both signatures and successful execution.

The snapshot at 431981560 must contain the pending feature. Verify
the first finalized E1000 block at 432000000 has parent 431999999.
The replay checks the pending state again on that parent, then checks
the activation slot and stored feature data on the actual child Bank.
Missing this activation changes Bank state even when every instruction
has fewer than 256 references. The reference count is independent of
SIMD-0160's instruction count and the number of distinct account locks.

## Reconstruct the public input

Use finalized mainnet `getBlock` with full transactions and base64
encoding for slot 431988464. Check parent 431988463. Match the first of
1,203 transactions against finalized `getTransaction` for signature
`55URoKGFZwAWLMjer1EWC8Rxksx4qqAKNZ6HK89UjF4CocaKUn8V6XupvF4xXFqjvpcAGd5gqKTb7oiUBAuB79ot`.
Check both signatures, the successful metadata, fee and CU count. Save
the decoded binary transaction as `WIRE` outside the checkout. Retain
the original responses and the independent feature account evidence.

| Item | Bytes | SHA-256 |
| --- | ---: | --- |
| Signed legacy transaction | 486 | `d580ae63ec3c893fcb1c1428b7655cbdea320f979dd45d51e11728fa7e90d292` |
| Vote instruction data | 152 | `12cbc8a99b105e8f4060ff18c9cbd48fd2f357ce7712d589b59dcd5f78d08104` |

The sole instruction is `AuthorizeChecked(VoterWithBLS)`. Keep program
index 4 and account indices `[2, 3, 1, 1]`, including the repeated authority.
The data contains little-endian u32 tags 7 and 2 followed by the 48-byte
compressed public key and 96-byte proof of possession. The Vote program
passes `ALPENGLOW` and the 32-byte vote account address as a 41-byte
message to `solana-bls-signatures` 3.3.0, which appends the compressed key.
The ordinary, checked and seeded authorization paths share this logic.
Vote remains a native program.

## Prepare two isolated builds

Run the blocks below in one Bash session at the root of a clean, reviewed
checkout. Use Rust 1.98.0, Python 3 and a prepopulated offline Cargo cache.
Reserve resources for both graphs. Set `BUILD` to a new absolute directory
outside the checkout under a private canonical parent. Use only ASCII
letters, digits, `_`, `/`, `.` and `-` in that path. Set `CACHE` to the
directory of reviewed registry archives and `VM` and `BLS` to the exact
files below. Use an absolute path for `WIRE`.

| Registry archive | SHA-256 |
| --- | --- |
| `solana-sbpf-0.14.4.crate` | `733b3657a0fab205102b799dbe17f85d3972cf984232c1b0b108fa6ba438e382` |
| `solana-bls-signatures-3.3.0.crate` | `654ea8d31bbb4b0b9c28f9c545edb32691de27d4e2fc0e252c1ff47da50c5f2a` |

```bash
set -euo pipefail
umask 077
test -z "$(git status --porcelain)"
unset JETSTREAMER_ROOTED_SNAPSHOT JETSTREAMER_ROOTED_SBPF JETSTREAMER_ROOTED_VOTE
src="$PWD/jetstreamer-node/snapshot-compat/vote"
mkdir -m 700 "$BUILD" "$BUILD/tmp"
export TMPDIR="$BUILD/tmp"
rustc +1.98.0 --edition 2024 -D warnings "$src/../sbpf/prepare.rs" -o "$BUILD/prepare"
"$BUILD/prepare" "$BUILD/before" "$CACHE" "$VM"
"$BUILD/prepare" "$BUILD/after" "$CACHE" "$VM" --vote "$BLS"

selection=(-p jetstreamer-node --bin jetstreamer-node)
for mode in before after; do
  export CARGO_TARGET_DIR="$BUILD/target-$mode"
  cargo +1.98.0 --config "$BUILD/$mode/overlay.toml" test --locked --offline \
    "${selection[@]}" --test snapshot_archive_fields --message-format=json \
    -- --test-threads=1 > "$BUILD/$mode.log"
done
```

The [sBPF preparer](../sbpf/prepare.rs) builds the prior rooted profile for
`before`. Its [Vote extension](prepare.rs) checks six additional packages
for `after` and applies [cost](cost.patch), [authorization](author.patch),
[rewards](rewards.patch), [instruction limit](limit.patch),
[lockfile](lock.patch) and [prefunding](prefund.patch) changes to private
copies only. It keeps the 3.1.12 runtime and 4.0.4 Vote interface, with
BLS 3.3.0 for the Vote program alongside existing 1.0.0 users. The final
private lockfile SHA-256 must be
`28fe4355143bf2c961d9497a944f0599e7d1f236eb8d3b6b3fdb285066c1ac04`.
Each preparation writes `overlay.toml` last. Discard an incomplete build
from consideration and start again in a fresh directory.

## Link the offline probes and Bank tests

Use Cargo's `compiler-artifact` records for each test build. Keep the
compiler arguments and check the selected target libraries, including
`sha2` 0.10.9 and `solana-pubkey` 3.0.0. The node's test dependencies enable
`dev-context-only-utils` for the Bank tests.

```bash
python3 - "$BUILD" "$src" <<'PY'
import json
from pathlib import Path
import subprocess
import sys

build, src = map(Path, sys.argv[1:])
probe = """agave_feature_set sha2 solana_account solana_clock
solana_compute_budget_instruction solana_instruction solana_program_runtime
solana_sdk_ids solana_svm_transaction solana_transaction solana_vote_program
bincode""".split()
bank = """agave_feature_set solana_runtime solana_account solana_pubkey
solana_vote_program""".split()
versions = {"sha2": "@0.10.9", "solana_pubkey": "@3.0.0"}

def link(mode, source, output, names, test=False):
    deps = build / ("target-" + mode) / "debug" / "deps"
    libs = {}
    with (build / (mode + ".log")).open() as records:
        for line in records:
            if not line.startswith('{"reason":"compiler-artifact"'):
                continue
            row = json.loads(line)
            name = row["target"]["name"]
            if name not in names or not row["package_id"].endswith(versions.get(name, "")):
                continue
            for file in row["filenames"]:
                if file.endswith(".rlib") and Path(file).parent == deps:
                    libs[name] = file
    missing = sorted(set(names) - libs.keys())
    if missing:
        raise SystemExit(f"{mode} missing target libraries {missing}")
    argv = ["rustc", "+1.98.0", "--edition", "2024", "-D", "warnings",
            "-L", "dependency=" + str(deps), str(src / source), "-o", str(build / output)]
    if test:
        argv.append("--test")
    for name, file in libs.items():
        argv.extend(["--extern", name + "=" + file])
    (build / (output + ".args")).write_text(json.dumps(argv))
    subprocess.run(argv, check=True)

for mode in ("before", "after"):
    link(mode, "probe.rs", "probe-" + mode, probe)
link("after", "rewards_tests.rs", "rewards-tests", bank, test=True)
boundary = """agave_feature_set solana_runtime solana_account solana_pubkey
solana_message solana_transaction solana_transaction_error""".split()
link("after", "boundary_tests.rs", "boundary-tests", boundary, test=True)
prefund = """agave_feature_set solana_account solana_instruction solana_pubkey
solana_program_runtime solana_sdk_ids solana_system_program""".split()
link("after", "prefund_tests.rs", "prefund-tests", prefund, test=True)
PY

fixtures="$PWD/generation-supervisor/src/engine/diagnostic/approval/vote"
for mode in before after; do
  "$BUILD/probe-$mode" "$mode" "$WIRE" > "$BUILD/$mode.json"
  cmp "$BUILD/$mode.json" "$fixtures/$mode.json"
done
sha256sum "$BUILD/before.json" "$BUILD/after.json"
"$BUILD/rewards-tests" --test-threads=1 > "$BUILD/rewards.log"
"$BUILD/boundary-tests" --test-threads=1 > "$BUILD/boundary.log"
"$BUILD/prefund-tests" --test-threads=1 > "$BUILD/prefund.log"
```

Keep the actual stdout bytes including their final LF. The comparison
files are regression fixtures. The expected `jetstreamer-e1000-vote-probe-v1`
receipts have these SHA-256 digests.

| Mode | Default CU | Used CU | Result | SHA-256 |
| --- | ---: | ---: | --- | --- |
| `before` | 3,000 | 2,100 | `InvalidInstructionData` | `0e8d38fb0ac16d3b1f764daf5501bfadd7f885e61670c0cb9a630d813b23eb1a` |
| `after` | 200,000 | 36,600 | `Ok` | `fe57e14d1031d73c9337c5f7f5a14e65ae1aeb5506c74ec26625850e4f47a014` |

[The probe](probe.rs) verifies both signatures and round-trips the signed
bytes. It calls the Vote entrypoint in a mock invocation with a **synthetic**
V4 vote account and clock. With both gates active, proof verification costs
34,500 CU in addition to the 2,100 CU base cost. The key is stored immediately
and the authorized voter is scheduled for epoch 1001. The probe checks
36,599 and 36,600 CU, a damaged proof, a different vote address, missing
signatures, truncated data, attempted key removal and disabled features.
These checks cover this instruction under the fixture's initial conditions.

[The five Bank tests](rewards_tests.rs) use a synthetic genesis with one
validator, one delegated stake and 64-slot epochs. Under SIMD-0249 the Vote
program permits late commission increases. The Bank delays their effect
when splitting rewards. For E999 rewards paid in E1000, look up each vote
key in epoch stakes 999, then 1000, then the distribution state. These
maps use leader schedule epochs. Only the commission comes from history.
Points, current credits and the credited vote account use distribution
state. With the delay disabled, the distribution rate applies.

The fixture uses rates of 17%, 51% and 83% and 37 fresh credits. It checks
both fallbacks, the inactive path, recalculation with the active rewards
sysvar after a live change, traces, voting and staking records and balances.
It never restores the mainnet Bank. Historical reward rows enter Horizon
from Old Faithful, so those rows alone cannot verify the replayed credits.
The separate basis-point feature activated at slot 433296000, after E1000.

[The five boundary tests](boundary_tests.rs) exercise the actual Bank
builder with synthetic state, including a transition at the mainnet
slot numbers. Check pending and missing accounts, early or late
transitions, the nine-byte activation write and the next Bank. For
legacy and v0 messages the entry, retry and verification paths must
count repeated indices per instruction and retain the independent
64-instruction cap. A synthetic transition cannot certify the contents
of the retained snapshot.

[The eight prefunding tests](prefund_tests.rs) invoke the native System
Program with synthetic accounts. The 3.1.12 interface ends at tag 12.
The private processor decodes tag 13 with the same bounded bincode decoder
and the field order used by `CreateAccountAllowPrefund` in Agave 4.1.
It reuses the System Program’s allocation, assignment and transfer checks.
The destination at index 0 must sign. A positive transfer requires the
funding signer at index 1. Check the 150 CU charge, legacy behavior,
activation, signatures, funded accounts and malformed input. This is
independent of the Vote failure at 431988464.

## Production limits

Build the replacement only from the reviewed `after` graph.

```bash
export CARGO_TARGET_DIR="$BUILD/target-after"
cargo +1.98.0 --config "$BUILD/after/overlay.toml" build --release --locked --offline \
  "${selection[@]}"
sha256sum "$CARGO_TARGET_DIR/release/jetstreamer-node"
test -z "$(git status --porcelain)"
```

Retain the exact revision, compiler, target, dependency graph, private
inputs, transcript and binary digest. Keep the overlay out of supervisor,
reader, uploader and live builds. The image accepts only the verified
E1000 job and its offline snapshot and trace probes. Use the full archive
at 431981560 with accounts hash `CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY`.
Directory restore is disabled.
E1000 covers slots 432000000 through 432431999. Use the
[provenance recipe](../../../tools/compare-tip/PROVENANCE.md) with
`origin.kind` set to `car-rooted-sbpf-vote` and a clean 40-character
revision. The exact profile is
`jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1@<revision>`.

Preserve attempts 1–4 and their diagnostics. For the
[supervisor review](../../../generation-supervisor/E1000-restore.md), use
the reviewed replacement image (`VOTE_NODE`) as the owner of attempt 4's
original retained snapshot (`A4_SNAPSHOT`). Supply canonical absolute paths
and a fresh private output (`HEADER`) outside the campaign.

```bash
(umask 077 && set -C && "$VOTE_NODE" --probe-rooted-snapshot "$A4_SNAPSHOT" > "$HEADER")
```

The header must identify the original file and leave `bank_verified` false.
Retain the header, both real Vote receipts, independent evidence and test
transcript as separate [qualification inputs](../../../generation-supervisor/src/engine/diagnostic/approval/vote.rs).
Review the release, provenance, reader plan and physical drain independently.
Require a fresh capacity check with earlier attempts retained and separate
authorization with the campaign paused and controller stopped. Do not
preallocate attempt 5. The probes grant no retry or cleanup.
They do not establish full Agave 4 compatibility or a successful replay.
Keep all transaction, Bank, archive and delivery checks. Stop and preserve
evidence at any divergence.
