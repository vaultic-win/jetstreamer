# Epoch 230 vote at slot 99695961

The replay failed at entry 383, transaction 383. The expected result was success.
The worker returned instruction 0, Custom(2). The signed transaction invokes
Vote and commits to the parent Bank. The hypothesis is an extra physical write
to the Token executable in parent transaction 927. The original run retained
neither the two Bank deltas nor the child's SlotHashes. **Causation is open.**

This directory is additive source and a review of public transaction data.
No observable production behavior changes when it is committed. No native test
has run. No updated replay worker, build environment, fit, admission or replay
is claimed.

## Reproduce the evidence offline

From the checkout root, run the following with read access to the pinned
control metadata. The last three commands need only repository source and
local Git objects. No external requests are made.

```sh
set -euo pipefail
D=scripts/horizon_foundation_delivery247_20261124/epoch230_99695961_native_review
sudo -n /usr/bin/python3 -IB "$D/diagnose.py" | cmp "$D/signed-review.json" -
/usr/bin/python3 -IB "$D/render.py"
/usr/bin/python3 -IB "$D/test_source.py"
/usr/bin/python3 -IB "$D/test_review.py"
```

The input failure receipt is ed457b36, producer 3f780e3592e74c52b5a00d43f6e3ca02
and worker f39140b9. The observed progress at 99695973 cannot establish
successful execution. Terminal 627aa03c reports failure and no private output.
Dispatch 79a3d74a did not authorize verification.

The offline reader authenticates the original registration, profile, exit and
terminal, both finalized blocks and the independent header for 99695960. It
uses the pinned legacy wire decoder from epoch229_98989676_candidate.
It verifies Ed25519 signatures on the raw messages independently of the RPC
status metadata. Signed votes establish what the signers voted for. Fees,
success statuses, CPI records and balances are separate finalized RPC facts.
No account data digest is inferred from an unchanged balance.

| Slot | Transactions | Valid signatures | Token references | As top-level program | Passed as argument | Header writable |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 99695960 | 3858 | 3875 | 43 | 18 | 33 | 927 only |
| 99695961 | 1092 | 1103 | 134 | 47 | 93 | none |

In 99695960, transaction 927 is a 625-byte wire with SHA-256
`6ded2aa8f9a45b9c468346c51d4f152473469c438b8b7550342597e49db7354f`.
Its header is [1,0,4], with 15 keys. Index 8 is Token, header-writable and
passed to instruction 0. That instruction invokes Token through CPI for
a Transfer of 15,803,079 units. Instruction 1 directly invokes the same key
for TransferChecked of 31,606 units. The upgradeable loader key is absent.
Success, fee 5000 and unchanged program lamports 1,089,991,680 are recorded.
The CPI transfer is a call, not evidence of a program-account data mutation.

Child transaction 383 is a 330-byte wire with SHA-256
`bec0bc4cc20daf7b5c56966b116bc69a6cf48eae3962492e26522140d75ec097`.
It votes only on 99695960. Four successful distinct vote accounts at child
indices 383, 937, 940 and 1090 agree on parent Bank
`F5XhwNe68EiE7wegRQjFedWzZjALdtaXfB8p2rdG5dAb`.
The RPC blockhash `495vnaaTgzZfLJTeDfMsxgR27ny2eTDq9P1vSe6FVkwm`
is a PoH value. Another 1029 distinct successful vote accounts bind prior Bank
99695959 to `7b147hwJkpcd4Tiwb6KowL5h7hPfkbKys3BrSukAvTe`.
The worker still needs to demonstrate both runtime values.

## Source comparison

* Stock 46b4b4ad551b9f7866a8aa6fb8569dc9e9917908 uses Solana
  77bdb45d4af61fc687161ec06cc0178ff79726d5 from Cargo.lock. Its worker
  exposes only the force-soft PoH feature. The stock SDK was a git dependency.
  Recheck it via the original native test. The current vendor copy alone
  cannot establish its actual compiled behavior.
* In historical-runtime/v1_6_20, the runtime's accounts.rs, accounts_hash.rs
  and rent_collector.rs are byte-identical at stock and f5046001f. A program
  used as an instruction argument is a non-loader key. On success,
  Accounts::collect_accounts_to_store includes each writable non-loader key
  without requiring changed bytes. The executable rent exemption alone does
  not suppress this store. A program-only reference is different.
* At f5046001f, the optional September 29 backport documented in
  solana-program-1.6.20/src/message.rs as a005a6b8 demotes invoked programs
  only when the Bank's demote_sysvar_write_locks is active and the upgradeable
  loader is absent. The Bank's actual feature state remains to be measured.
  The 99368201 and 99435889 tests in worker/src/epoch230_bank.rs cover similar
  dual roles. The old hourly selector in epoch229_hourly_demotion.rs knows
  only 99605380 or 99635808 for epoch 230. Neither applies here. The generic
  feature's worker profile is bound to another interval. It is used below
  solely for a comparison test, never as a successor worker.
* A physical write can change a Bank delta even if the executable is identical.
  AccountsDb hashes the nominal slot with the account, takes the latest write
  per key, then accumulates sorted hashes at fanout 16. The nominal Token hash
  for comparison must use slot 99695960 on both sides. Its actual modified
  slot is separately observed. Without a fork contribution, the Bank hashes
  the prior Bank, delta, signature count as little-endian u64 and last PoH hash.

## Bounded native comparison proposed for independent qualification

The complete test overlay, source hashes, five test names and argument vectors
are in recipe.json. Each of three separate clean private checkouts would receive
only epoch230_99695961.rs at the indicated worker integration test path. The
roles are stock 46b4b4a, default f5046001f and the same f5046001f with its
existing epoch230-called-program-demotion feature. Keep the inactive and active
predicate checks, actual account lock behavior and unsigned mutation negatives.
Use the exact 1.51.0 toolchain, locked and offline dependencies, isolated target
directories and one test thread. No production worker is an output of this step.

The real wires must round-trip and verify. The store test supplies a **synthetic**
successful loaded transaction to the real store API with a synthetic executable
unchanged from the previous slot. Its public-key order, raw write cursor and
physical leaves are checked. Expected counts are 10, 10 and 9. The sysvar Clock
at index 9 is already read-only with active demotion. The remaining difference
must be exactly key 8. After each bounded, authenticated successful compiler and
test drain, pass the three actual test stdout byte strings by role to
native_review.compare. It checks exact test sets and the two-way synthetic delta
comparison. The signed Vote test exercises decoding, Custom(2) mapping and the
SlotHashes lookup on a synthetic sysvar. It does not execute that vote in a
restored Bank.

Proposed upper bounds are 2 dedicated physical cores, 24 GiB RAM with swap
disabled, 20 GiB private temporary space charged within RAM, 128 MiB evidence
and 1200 seconds per role, serial. These are unreserved estimates. Each needs
fresh full owner and resource accounting, compiler and cache provenance, fixed
source and output identities, guard and actual drain. Do not run the manifest
directly on the shared host. No previous admission applies.

## Stock replay discriminator

render.overlay returns nine proposed source byte strings in memory. The
diagnostic parent and worker have an exclusive shared backend ID. The original
historical_replay.rs, account storage, fees, statuses, execution waves, wire
protocol and lock policy remain unchanged. Neither old actor can be mixed with
its diagnostic counterpart. The observer runs after each entry's real writes
and outcomes have been formed. It inspects just the two selected transactions.
The leaf hook sorts a copy of the exact delta vector and leaves accumulation
intact. All 13 trace members are create-new, bounded to 67,281,472 bytes
combined. The proposed private root is qualification-230-99698428-stock-diagnostic-v1047
under the existing private directory, with a separate empty trace directory.
The suffix identifies source generation only. A future observation must be fresh.

This is a source plan. It still needs independently qualified private parent
and worker builds, guard and controllers, exact role and snapshots, original
held inode bindings, namespace and executable checks, private trace path,
lifecycle identity and custody, and a fully priced admission. Bring forward
the original replay bounds as a candidate only. The profile used 192 GiB for
the producer, 1 GiB guard, 2 GiB terminal and 512 MiB startup, 28,800 seconds,
384 GiB whole tree, 10 GiB sampling and 128 MiB evidence, total placement
423,188,496,384 bytes. Charge trace space explicitly inside the private tree or
raise the envelope. No CPU assignment, capacity credit or transfer is implied.

Use the original cold start at 99665644 through the original target 99698428.
Require every one of the ten recorded fields at 99665644, 99673304, 99681184
and 99689371. Keep normal execution comparison. The stock discriminator is
expected to fail organically at the original vote. Preserve the failure and
drain. If it does not reproduce, stop and investigate. An external trusted
collector must authenticate those facts and each trace file before handing
the byte map to trace_review.control. It has no path or lifecycle authority.

The reader checks ordered SHA-256 wire vectors for all 3858 parent transactions
and the child prefix through 383. It checks active feature state, fork absence,
fee, status, attribution, executable identity and checkpoint counters. Both
sorted leaf vectors must independently reconstruct the measured Banks and
agree with the child's SlotHashes. Stock must match the prior signed Bank,
differ at the parent, and contain the exact attributed Token leaf. Removing
only that leaf must recover the signed parent Bank. Failure of any condition
rules out this repair as currently specified. Start earlier if the prior
Bank already differs. Investigate feature state, the write path and all
remaining delta components if the leaf prediction fails.

Only after that evidence should a separately reviewed diagnostic sibling be
considered. Require validator provenance for the precise feature and activation,
the same cold start, a distinct private identity, no key or wire whitelist, no
global demotion change and no outcome substitutions. The historical comparison
test supplies a candidate mechanism only. No sibling runtime is generated here.
trace_review.paired requires unchanged prior data, no program write, identical
remaining leaves, reverse insertion recovering the measured failure, and actual
success at the same signed vote and fee. Then require the original terminal
accounts hash and blockhash, full independent PoH over 32,784 positions with
31,100 blocks and 1,684 skips, and strict all-record comparison over the prior
23,727 positions with 22,500 blocks and 1,227 skips. The raw write interval is
[117325814527,117404387187). No translations or normalization are authorized.
