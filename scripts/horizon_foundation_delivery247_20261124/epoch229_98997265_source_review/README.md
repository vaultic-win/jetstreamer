# E229 V5 failure at 98,997,265: source-only review

The V5 producer failed its strict execution comparison at slot **98,997,265, entry 420, block transaction 438, instruction 0**. The signed transaction identified in the parent error was expected to succeed and returned `Custom(2)`. The exact signature and six fixed metadata identities are in [review.json](review.json). Invocation `2402d10cd5884ddcb55eb3f7ce3473d3` and its guard are recorded drained. There is no accepted private output. The reported target 99,001,853 and 23,385 positions are planned terminal fields, not achieved or independently verified coverage. PID 1 records exit-code/1, not an OOM result.

This review made no live polls, journal or trace-directory reads, payload/index reads, source capture, network requests, credential access, compilation, services, campaign locks, staging, replay or publication. It binds repository sources and the six owner-approved closed records. Dependencies were read only as Git source at the exact Cargo.lock revision. Nothing from the earlier completed E264/E266 review trees was changed.

## Actual compiled scope

The sealed V5 profile points to worker `eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017` and node `62ab70dd94d3936426185900690eaf8667692a441fb6b76b6994b69119be33c7`, with source revision `020072ed000f238993ace34744ea21f4d6ef6195`. The 291-file worker source ledger and generation-2 recipe bind that revision and feature `epoch229-hourly-window-99001853-retained`. The signed registry blob is `bc0976b791b7b895ccce12cd0ff236f04d87af155653426af674eeb4ad1fcec2`; the profile's distinct signed-wire registry digest is `3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3`.

Canonical paths in the shared source retain older definitions for compatibility. They alone do not describe the V5 executable. The review instead checks the actual recorded revision and published candidate alias metadata. The registry retains **21 exact signed wires**, including the six cold repair sites below. Fixture identities come from the committed source ledger; this review did not read or rehash any transaction payload.

| Existing causal slot | Token transaction | Following unchanged failed vote | Preserved native requirement |
| --- | ---: | --- | --- |
| 98,979,572 | 1060 | 98,979,573, entry 42 / tx 38 | Prior 98,979,571 Bank, candidate Bank and one-Token-leaf reconstruction |
| 98,981,869 | 116 | 98,981,870, entry 180 / tx 151 | Signed earlier 98,981,866 Bank; unchanged 867/868 bracket; one-leaf reconstruction at 869. Do not call both intermediate hashes independently vote-certified. |
| 98,984,299 | 267 | 98,984,300, entry 3 / tx 1 | Independently matching 98,984,298 and candidate 299; original signed vote |
| 98,985,338 | 481 | 98,985,339, entry 189 / tx 272 | Matching 98,985,337, candidate 338 and exact leaf reinsertion |
| 98,989,414 | 97 | 98,989,415, entry 231 / tx 342 | Matching 413, candidate 414, exact signed wires, native SlotHashes and one-leaf discriminator |
| 98,989,675 | 469 | 98,989,676, entry 3 / tx 0 | Matching 674, candidate 675, exact original vote, native sorted leaves and one-leaf discriminator |

The latter two committed source diagnoses bind independently signed votes and narrow original transaction samples. The sixth source diagnosis explicitly left native proof to the subsequent actual replay; the V5 profile separately references the closed predecessor through 98,994,104. This review neither opens nor requalifies those linked terminal/archive receipts. The sixth forward audit was targeted by observed programs, payers and mints, **not exhaustive**, and ended at 98,994,104. It gives no absence proof for the new failure at 98,997,265.

`with_signed_message` first requires the exact selected slot, then full signed wire equality, serialized message equality, the Token account at its declared key index and the second instruction's program index. Its thread-local pointer/index scope applies only to that native message and is restored on return. Other keys, messages, votes, payers and program locks retain original semantics. The new slot is absent from all 21 selected slots. This does not identify which new transaction, if any, needs a semantic change.

## Diagnostic boundary

The pinned parent compares signature and expected status strictly in `historical_replay.rs`. The error proves an execution disagreement; it does not identify a causal account delta.

The pinned worker's `runtime.rs` emits `historical trace` on *any* instruction `Custom(2)`. The row includes Bank slot, parent slot/hash, a best-effort decode of instruction zero as `VoteInstruction`, and SlotHashes. **It includes neither signature nor invoked program ID, and the decoder does not check the called program.** Multiple errors in a wave can therefore be ambiguous even when their rows look like votes. A successfully decoded `Vote(...)` string alone does not prove that the actual program is Vote. The first guarded PID 1330670 is a recorded initial identity, not an assumption that all later rows came from that same child.

The locked Solana dependency `77bdb45d4af61fc687161ec06cc0178ff79726d5` defines `VoteError::SlotHashMismatch` as ordinal 2, converts its numeric value to `InstructionError::Custom(2)`, and emits it when the selected SlotHashes hash differs from the vote hash. That interpretation is conditional on proving the actual error originates in the native Vote program. An unrelated program or propagated CPI error can use the same number.

Frozen Bank tracing is feature- and slot-bounded. The pinned `epoch229_bank_trace.rs` does not include 98,997,265 or a new predecessor here. The configured trace environment does not imply new native leaf files exist. No trace directory was searched. No divergent parent, canonical Bank hash, candidate Token wire or seventh repair is inferred. In particular, batch start 98,997,264 is **not** a causal-parent witness.

## Concrete next action for the controlling owner

[diagnostic-plan.json](diagnostic-plan.json) is a finite proposal, not executable admission. Root should qualify one small archived-row extraction (exact invocation, last 60 seconds, at most 64 rows / 2 MiB / 15 seconds) and one exact finalized `getTransaction` response (256 KiB / 20 seconds, no automatic retry). Preserve exact request/filter, original bytes and digest. The original parent failure, actual worker identity and signed first-instruction program must agree before interpreting a trace. An absent, ambiguous, oversized or identity-incomplete result stops this phase.

Only then fetch the failed finalized block and at most two evidence-selected bracket blocks, each at most 8 MiB / 20 seconds. Verify every signature, the exact transaction ordinal, successful vote witnesses and all called/header-writable programs. Use actual voted slots and native SlotHashes to select the bracket; do not assume contiguous slots or repeat only the earlier payer/mint search. The parent supplies entry420 attribution; RPC transaction order alone does not independently establish an entry number. Any wider or original-entry capture needs its own bounded scope.

If existing trace correlation cannot distinguish the actual failing transaction, the smallest possible worker diagnostic change is signature plus actual program/entry attribution in the error trace, without changing execution or status comparison. Such a change and its replay remain a separate root-owned proposal. Native sorted-leaf instrumentation at any newly identified causal sites also needs an exact feature, build, fixture and admitted replay. No instrumentation or seventh exception is added by this review.

A future repair must preserve all 21 prior signed bindings and all six causal checks. It must keep the original failed signed transaction unchanged; prove its success; recompute the matching/divergent native Banks; and, if the evidence supports the same Token-leaf cause, reinsert exactly the measured leaf to reconstruct the original failed Bank with every other hash input fixed. Preserve both ten-field checkpoints at 98,986,209 and 98,994,104; independent full PoH for 23,385 positions; complete strict overlap over 15,636 positions, including raw write cursors 114,826,385,320 through exclusive 114,874,997,569; original target 99,001,853; exact retained inputs; physical drain and custody. No generic program demotion, ignored mismatch or substitute checkpoint hash is proposed.

## Offline verification

The Python checker is a source-review test helper, not production orchestration, an integrity/acceptance substitute or a runtime deployment. It opens exactly the six fixed metadata paths with size/hash and stable-file checks, follows no receipt references and performs no subprocess or network action. Its output always denies replay/publication and leaves achieved coverage and new causal origin unknown.

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_source_review/test_metadata.py -v
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_source_review/check_metadata.py
```

The 13 tests cover the genuine six-record binding and reject foreign invocation/PID/signature, adjacent-slot substitution, undrained guard, synthetic output, omitted prior repair, premature seventh exception, planned-endpoint promotion, changed checkpoint cursor, unproven Vote-program attribution and broadened replay authority. No native compiler or real diagnostic capture has run.
