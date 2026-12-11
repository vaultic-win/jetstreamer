# Epoch 229 failure at 98984300: source-only candidate

The real c30f0c6608a34a81879bc4646aa763bf replay failed at slot 98984300,
entry 3, transaction 1. Its parent reported progress through 98984308; that
prefetched position is not successful execution or endpoint closure.

Three finalized RPC blocks (98984298–98984300) contain 3,191 transactions. Every
signature was verified offline. Signed successful votes match the retained worker
SlotHashes through 98984298 (`2VDv8uhwfpQ3yhXeqEwRPZWS1c5LEMLQEJEv5yAxhp2Z`).
Thirty-one distinct successful votes in 98984300 bind parent 98984299 to
`J9MFGGfEu8iJ93FuaE2wV19rrAZhCsWfV6KVWnGd4m2s`; the actual runtime recorded
`BKsAXU1kZdeWcBP6sAqyfY8juiUazCJqU6yrhdaJQ3kv` instead.

Exactly one called-writable program transaction occurs in those three blocks:
98984299, index 267, successful ATA-create plus Token-transfer, fee 5000, header
[1,0,5], Token key 3. Its signed wire is 415 bytes with SHA-256
`7ad80d63e8e9322bb3348d6338f1891d57113a970023880467d77021cda42329`.
The deployed f4821419 worker used feature
`epoch229-hourly-window-98986209-bank98981869` and a 17-wire registry ending at
98981869. The new wire was outside that registry. This is the same message
shape as earlier repaired divergences; native one-leaf causation is **not yet
proven** for this failure.

The new worker feature adds only that exact signed wire, preserving all earlier
bindings. It records account hashes, rewards, Bank hash and omitted Token leaf
at 98984298/98984299, plus the following SlotHashes at 98984300. The parent
feature uses a separate worker digest environment variable, root and capability
identity. Old feature behavior and the existing failed deployment remain intact.
The bootstrap stays 98978468; endpoint 98986209, terminal accounts/PoH, and
independent 7,741-position/7,200-block/541-skip verification remain required.

## Qualification still required

No Rust test, compiler, service, admission or replay ran for this candidate.
Rust parser, TOML parser and diff checks are static checks only. Preserve the six
actual predecessor worker selectors and add:

- `runtime::epoch230_bank::cold_98984299_preserves_every_other_native_lock`
- `runtime::epoch230_bank::cold_98984299_retains_the_genuine_failed_vote_as_unmodified_control`
- `runtime::epoch230_bank::cold_98984299_retains_all_seventeen_prior_signed_bindings`
- On the predecessor feature: `runtime::epoch230_bank::prior_98981869_feature_does_not_select_later_signed_transaction`
- In the runtime crate with `epoch229-bank-98984299-trace`:
  `epoch229_bank_trace::cold_98984299_trace_is_bounded_to_signed_matching_parent_and_divergence`

The shared native-lock helper rejects altered signatures, wrong slot, duplicate
transactions and changed Token program; it tests unaffected peers, payer locks,
write attribution and restoration after the scoped call. This candidate reuses
that production helper, rather than a parallel predicate.

The runtime experiment must require all of these independent discriminators:

1. Retain the genuine bootstrap and the previous 98979572/98981869 causal checks.
2. Reproduce the signed matching Bank98984298 unchanged.
3. Execute exact tx267 successfully with fee5000; obtain canonical Bank98984299
   `J9MFG...` from the native Bank without substituting a hash.
4. Independently reinsert exactly the measured omitted Token leaf into the native
   accounts hash computation and reproduce the failed `BKsAX...` Bank. Hold
   parent, PoH, signatures and every other leaf fixed.
5. The exact unchanged 338-byte vote wire at 98984300 entry3/tx1 must succeed with
   fee5000; require both corresponding SlotHashes.
6. Reach the original endpoint with matching accounts and PoH, natural exit,
   actual producer/guard drain, then separate full verification and custody.

If any discriminator differs, preserve the failure and investigate. This source
commit neither qualifies a generalized Token policy nor authorizes a retry.
Controls, namespace qualification and actual resource admission belong to the
root controller. The existing ready212 backfill keeps priority.

Private evidence: `/home/ubuntu/.jetstreamer-private/epoch229-98984300-mismatch-dec11-v1/signed-divergence.json`
(SHA-256 `0d69c1d7f3cb61a3c4ffcda22fb40c80145826ed4d9cd08da3aa0bb77ed5632b`).
Original capture SHA-256 `340fb61fc855b5ff479f57c39a73999a908a3736d3073815c7916c08949de60a`
is preserved. One missing long worker MESSAGE was recovered using its exact
retained journal cursor with `--all`, not a live or routine observation.
