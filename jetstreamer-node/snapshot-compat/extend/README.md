# E1002 historical producer

This build starts from the final E1001 checkpoint at slot 432832020.
Check the generation `1784222594075132`, size 108,524,744,355 bytes and
accounts hash `8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui` against
the previous manifest and independently obtained object metadata.

[SIMD-0431](loader.patch) changes the upgradeable loader at slot 432864000.
The E1002 Bank must activate feature account
`YbbRLkvenrocjGPGyoQE4wjnvYzTgfsk38NFmcYK7a5` on that slot. The
[Bank checks](../../src/live_rooted/manifest/successor.rs) require it
inactive at restore and pending on the frozen parent at 432863999.
They check the stored activation and execution flag on the first Bank
and the flag on subsequent Banks. The separate ExtendProgramChecked
feature must stay inactive. All prior proof, vote, sBPF and SIMD-0406
checks still apply.

After activation, ExtendProgram requires at least 10,240 additional bytes.
A smaller extension must fill all remaining space up to the 10 MiB
account limit, including metadata. The loader checks program ownership,
links, zero length and overflow before the minimum, then checks the clock
and authority. Before activation it uses the previous size rules.

## Build and test offline

Use the [Proof overlay inputs](../proof/README.md) with the pinned Vote
archives. Start in a clean reviewed checkout with a new absolute private
`BUILD` directory outside it. Reserve resources for compilation and tests.

```bash
set -euo pipefail
umask 077
unset JETSTREAMER_ROOTED_E1001 JETSTREAMER_ROOTED_E1002
src="$PWD/jetstreamer-node/snapshot-compat"
rustc +1.98.0 --edition 2024 -D warnings "$src/sbpf/prepare.rs" -o "$BUILD/prepare"
"$BUILD/prepare" "$BUILD/after" "$CACHE" "$VM" --vote "$BLS" --proof "$SDK" --e1002
export CARGO_TARGET_DIR="$BUILD/target-after"
node=(cargo +1.98.0 --config "$BUILD/after/overlay.toml" test --locked --offline
      -p jetstreamer-node --features tikv-jemallocator/stats --bin jetstreamer-node)
"${node[@]}" --test snapshot_archive_fields --message-format=json \
  -- --test-threads=1 > "$BUILD/after.log"
"${node[@]}" -- --test-threads=1 > "$BUILD/node.log"
```

The preparer sets `JETSTREAMER_ROOTED_E1002=1` in the private overlay.
Verify that only the feature registry, SVM feature flags and BPF loader
sources differ from the Proof graph. The private lockfile SHA-256 remains
`c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3`.
Use the same overlay for the separately reviewed release build.

Link [loader_tests.rs](loader_tests.rs) against the exact test artifacts.
Use the [Vote linking helper](../vote/README.md#link-the-offline-probes-and-bank-tests)
through the definition of `link`, passing `$src/extend` as its source
directory. Replace its calls with the following Python and keep the
resulting compiler arguments.

```python
versions = {"solana_instruction": "@3.0.0", "solana_pubkey": "@3.0.0"}
loader = """agave_feature_set solana_account solana_bpf_loader_program
solana_clock solana_instruction solana_loader_v3_interface
solana_program_runtime solana_pubkey solana_sdk_ids""".split()
link("after", "loader_tests.rs", "loader-tests", loader, test=True)
```

Run `"$BUILD/loader-tests" --test-threads=1 > "$BUILD/loader.log"`.
Check all six tests. The fixtures exercise the compiled loader up to
its original authority or rent checks. They do not verify a snapshot or
authorize a replay. Retain both unfiltered test logs for the
[coordinator review](../../../generation-supervisor/TIP-replay.md#qualify-the-e1002-producer).
