# E1000 historical proof program

Attempt 5 stopped at **6:13:56 AM EST on December 27, 2026** at slot
431998931, entry 1082, transaction 1021. The last applied entry was 1081.
The finalized transaction succeeded. Its first instruction configured a
Token-2022 account. Its second invoked the proof program with no accounts
and a 97-byte VerifyPubkeyValidity instruction. The replay returned
InvalidInstructionData for instruction 1.

The 3.1.12 builtin checks both the disable and reenable flags before
decoding instructions. The 3.1.12 feature registry used the obsolete
reenable address zkesAyFB19sTkX8i9ReoKaMNDA4YNTPYJpZKPDt7FMW.
This optional overlay uses the mainnet address from Agave 4.0 and 4.1.
The [Bank check](active.rs) requires the restored feature slots and runtime
flags. It cannot activate either feature.

| Feature | Mainnet account | Activation |
| --- | --- | ---: |
| Disable | zkdoVwnSFnSLtGJG7irJPEYUpmb4i7sGMGcnN6T9rnC | 347760000 |
| Reenable | zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN | 424224000 |

Use the original full archive at 431981560 and all existing
[Vote, boundary and prefunding checks](../vote/README.md). The overlay
keeps the processor source intact and links the official solana-zk-sdk
5.0.1 verifier used by both Agave 4 releases. It leaves unrelated SPL
consumers on their existing lock entries. Private path dependencies for
the SDK keep its instruction, signer and signature types together without
changing the shared graph. The ordinary node, uploader and reader builds
must omit this overlay.

## Reproduce the comparison

Use the pinned Vote build inputs and compiler from the Vote instructions.
Set SDK to the absolute directory containing the official crates
solana-zk-sdk-5.0.1.crate, solana-instruction-3.1.0.crate and
solana-signature-3.2.0.crate. The original registry cache supplies the
builtin and signer. The [preparer](prepare.rs) checks every archive SHA
before extraction and the private lockfile after patching. Use a new
private directory outside the checkout for BUILD.

Obtain WIRE from finalized mainnet getTransaction with base64 encoding,
and compare with finalized getBlock at slot 431998931, transaction 1021.
Use the signed transaction bytes only. The 448-byte SHA-256 is
`b6a3047e88e71fc23c9f617460a02fa617c43a2884a3e8a9a061401f99577426`.
Signature
`2zCRkLM1vDLYabXSxSMxXkCiX7NCcuMGjHkHqBQCBNDA4VJ3J8hR3RPyciNU3Me9sKZNHubJxRrkJeoAmxuXuEJM`.

```bash
src=jetstreamer-node/snapshot-compat
rustc +1.98.0 --edition 2024 -D warnings "$src/sbpf/prepare.rs" -o "$BUILD/prepare"
"$BUILD/prepare" "$BUILD/before" "$CACHE" "$VM" --vote "$BLS"
"$BUILD/prepare" "$BUILD/after" "$CACHE" "$VM" --vote "$BLS" --proof "$SDK"
for mode in before after; do
  export CARGO_TARGET_DIR="$BUILD/target-$mode"
  cargo +1.98.0 --config "$BUILD/$mode/overlay.toml" test --locked --offline \
    -p jetstreamer-node --bin jetstreamer-node --test snapshot_archive_fields \
    --message-format=json -- --test-threads=1 > "$BUILD/$mode.log"
done
```

In the Vote probe linking script, use this directory as the probe source.
Select the following libraries for [probe.rs](probe.rs) from each matching
test build. Keep the sha2 selection at 0.10.9 and select solana_instruction
**3.0.0** for this program interface and for the older Vote and prefunding
tests. The SDK has its own private 3.1.0 library. Run the other Bank tests
from the Vote directory with the new overlay.

```
agave_feature_set sha2 solana_instruction solana_program_runtime
solana_sdk_ids solana_transaction solana_zk_elgamal_proof_program bincode
```

Run each linked probe as `"$BUILD/probe-$mode" "$mode" "$WIRE"`.
It checks the signature, round trip, instruction order, IDs and both
data digests, then calls the compiled processor on the second instruction.
The original build returns InvalidInstructionData before charging CU.
The corrected build consumes 2600 CU and succeeds, consistent with the
finalized 5116 total minus 2516 for Token-2022. The test also requires
rejection of missing and truncated data and rejection while disabled.

| Probe | SHA-256 of stdout including LF |
| --- | --- |
| before | a9dba1e925b26525548ca716064b3ae575a2adce2a4377b1ca2eb6709e80123c |
| after | 3d3f64267677be18890ea4a940575bc2552c74fab459c9d7c8862e2126cb594c |

This test models the two finalized feature accounts. It does not reconstruct
the entire Bank or execute Token-2022. Only a full replay can verify the
remaining transactions and epoch boundary. For a separately reviewed
producer use the after overlay with private lockfile SHA-256
`c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3`
and the [provenance recipe](../../../tools/compare-tip/PROVENANCE.md)
origin `car-rooted-sbpf-vote-proof`. Qualification confers no permission
to retry, remove data or publish an archive.
