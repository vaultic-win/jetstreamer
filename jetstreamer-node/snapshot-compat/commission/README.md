# E1003 inflation commission

Start from E1002's last checkpoint at slot 433284232. Compare the previous
manifest with independent object metadata for generation `1784401069322364`,
108,284,812,129 bytes and accounts hash
`N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb`. Keep both finalized
block boundaries and verify every Bank checkpoint during replay.

The [Bank checks](../../src/live_rooted/manifest/successor.rs) require
SIMD-0291 inactive at restore, pending on the frozen parent at 433295999
and active in the first Bank at 433296000. The feature account is
`Eg7tXEwMZzS98xaZ1YHUbdRHsaYZiCsSaR6sKgxreoaj`. Vote state V4, delayed
commission and the E1002 loader minimum must already be active.

The [patch](commission.patch) decodes Vote instruction 18 with the
authorized withdrawer and updates inflation commission in basis points.
It leaves block revenue sharing disabled. The distribution Bank selects
the historical rate, caps the payout rate at 10,000 basis points and
rounds each share down independently. The 3.1 reward records still show
whole percentages. An epoch boundary can pay rewards for the preceding
epoch under the newly active rules.

## Reproduce the tests

Use the [Proof inputs](../proof/README.md) and a new private absolute
`BUILD` directory. Start in a clean checkout. Run the following under
an approved build budget.

```bash
set -euo pipefail
umask 077
unset JETSTREAMER_ROOTED_E1001 JETSTREAMER_ROOTED_E1002 JETSTREAMER_ROOTED_E1003
src="$PWD/jetstreamer-node/snapshot-compat"
rustc +1.98.0 --edition 2024 -D warnings "$src/sbpf/prepare.rs" -o "$BUILD/prepare"
"$BUILD/prepare" "$BUILD/after" "$CACHE" "$VM" --vote "$BLS" --proof "$SDK" --e1003
export CARGO_TARGET_DIR="$BUILD/target-after"
node=(cargo +1.98.0 --config "$BUILD/after/overlay.toml" test --locked --offline
      -p jetstreamer-node --features tikv-jemallocator/stats --bin jetstreamer-node)
"${node[@]}" --message-format=json -- --test-threads=1 > "$BUILD/after.log"
"${node[@]}" -- --test-threads=1 > "$BUILD/node.log"
cargo +1.98.0 test --manifest-path tools/compare-tip/Cargo.toml --offline \
  --locked --test tip_provenance -- --test-threads=1
```

The preparer applies the E1002 loader patch before the commission patch.
Only the E1003 selector should be set among the three successor selectors.
Check the private lockfile SHA-256 against
`c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3`.

Use the [Vote linking helper](../vote/README.md#link-the-offline-probes-and-bank-tests)
through the definition of `link`, with `$src` set as above. Use the registry
`solana-signer@3.0.0` artifact. Replace the helper's calls with these.

```python
versions = {n: "@3.0.0" for n in ("solana_instruction", "solana_pubkey", "solana_signer")}
vote = """agave_feature_set solana_account solana_clock solana_compute_budget_instruction
solana_epoch_schedule solana_instruction solana_program_runtime solana_pubkey
solana_runtime solana_sdk_ids solana_signer solana_svm_transaction solana_transaction
solana_vote_program""".split()
loader = """agave_feature_set solana_account solana_bpf_loader_program solana_clock
solana_instruction solana_loader_v3_interface solana_program_runtime solana_pubkey
solana_sdk_ids""".split()
link("after", "commission/rewards_tests.rs", "rewards-tests", bank, test=True)
link("after", "commission/vote_tests.rs", "vote-tests", vote, test=True)
link("after", "extend/loader_tests.rs", "loader-tests", loader, test=True)
```

Keep separate unfiltered transcripts. Check nine reward tests, eight Vote
tests and six loader tests. Use the earlier overlay for the older
percentage-only reward fixtures.

```bash
export RUST_MIN_STACK=67108864
for suite in rewards vote loader; do
  "$BUILD/$suite-tests" --test-threads=1 > "$BUILD/$suite.log"
done
```

These tests use synthetic accounts. A release still needs a separately
verified producer, [provenance](../../../tools/compare-tip/PROVENANCE.md),
versioned snapshot and coordinator approval.
