# Historical E1000 sBPF v3 producer

At slot 431984064, entry 45 starts at transaction 91 and contains four
transactions. The last one (block index 94) succeeded on mainnet. The
third replay attempt returned `InstructionError(3, UnsupportedProgramId)`
for the fourth instruction, which invokes
`B1x53qgNmAdZMfPVZvu89qDmNn3RpdKajRFXqCzE7UPU`.

The original 3.1.12 feature registry misses the mainnet sBPF v3 activation.
Even with that gate enabled in a test, its VM rejects the deployed program's
ELF header. This build uses the mainnet feature key and solana-sbpf 0.14.4,
the version in Agave 4.0.0. It keeps the [rooted restore](../README.md)
and all ordinary verification. The restored Bank must itself report
`5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC` active from slot 428976000.
The node never inserts the feature. Its CLI accepts only the verified
E1000 job and the offline header and replay trace probes.

This change covers loading and verifying this program. It does not establish
full Agave 4 compatibility. In particular, the separate SIMD-0459 checks on
syscall addresses and CPI account translation are outside this change.
Keep exact transaction outcomes and all Bank checks mandatory. Stop and
preserve evidence on any divergence.

## Build separately

Use a clean, reviewed checkout, Rust 1.98.0 and a private build volume. Use
a **new** absolute path with no spaces for `BUILD`, directly under an existing
canonical directory with mode 0700, outside the checkout. Use `CACHE` for
the directory containing the approved registry archives. `VM` is the path
to the registry file `solana-sbpf-0.14.4.crate` with SHA-256
`733b3657a0fab205102b799dbe17f85d3972cf984232c1b0b108fa6ba438e382`.
Populate a private cache with reviewed dependencies before going offline.
Reserve resources for the build, run tests serially and retain exact logs.

```bash
set -euo pipefail
umask 077
test -z "$(git status --porcelain)"
unset JETSTREAMER_ROOTED_SNAPSHOT JETSTREAMER_ROOTED_SBPF
src="$PWD/jetstreamer-node/snapshot-compat/sbpf"
mkdir -m 700 "$BUILD" "$BUILD/tmp"
export TMPDIR="$BUILD/tmp" CARGO_TARGET_DIR="$BUILD/target"
rustc +1.98.0 --edition 2024 -D warnings "$src/prepare.rs" -o "$BUILD/prepare"
"$BUILD/prepare" "$BUILD/inputs" "$CACHE" "$VM"
cfg="$BUILD/inputs/overlay.toml"
selection=(-p jetstreamer-node --bin jetstreamer-node)
cargo +1.98.0 test --locked --offline "${selection[@]}" --test snapshot_archive_fields \
  --message-format=json -- --test-threads=1 > "$BUILD/before.log"
cargo +1.98.0 --config "$cfg" test --locked --offline "${selection[@]}" \
  --test snapshot_archive_fields --message-format=json -- --test-threads=1 > "$BUILD/after.log"
cargo +1.98.0 --config "$cfg" build --release --locked --offline "${selection[@]}"
test -z "$(git status --porcelain)"
```

[prepare.rs](prepare.rs) checks three Git tree IDs, six package checksums,
the original and generated lockfiles, exact edit counts and the original
rooted patch. It writes the private Cargo configuration last. Never reuse a
partially prepared directory. Record the private file hashes, dependency
graph, build environment, compiler, flags and exact finished executable.
Check that the reviewed VM is the only version linked in the replacement.
The default manifest, lock and vendored sources remain unchanged. Do not
pass the overlay to the supervisor, reader, uploader or a live service.

## Independent loader qualification

Reconstruct the public inputs independently from finalized mainnet history.
Verify the program and ProgramData link, loader authority and last upgrade
through the failing slot. Check the successful signed buffer creation,
initialization, 977 nonoverlapping writes with complete coverage after the
37-byte header and upgrade at slot 431362169, index 1732.

Check the signed deployment and extension of ProgramData account
`CUdR5HqS5nquEfX7wqQ9kSoJQLtGa9YAFmQNymFhzWtR` as well. At slot
431088662, index 1168, the loader reserved 927408 bytes of program space.
At slot 431361688, index 1178, it added 10240 bytes. The upgrade copied
937560 bytes from the buffer and zeroed the last 88. A cold load reads
all 937648 bytes after the 45-byte header. The two accounts together
occupy 937729 bytes including the 36-byte Program account. Confirm the
account history through slot 431984064 before using those lengths.

Verify both
signatures of transaction 94, the wire, its instruction and its successful
metadata against the full block. Bind the feature activations at the target
slot. Keep evidence as private data outside the checkout.

| Exact input | Bytes | SHA-256 |
| --- | ---: | --- |
| Upgrade buffer ELF | 937560 | `2afa21c90a56259c37b7991feb796a6921ac5487d3e16ec24180c22cf083aea8` |
| Cold-load image with padding | 937648 | `9c5825895e924c1395b1b6f90d12fd298c13131a9d814beb77f4e7ddf996f2d1` |
| Signed v0 transaction | 887 | `2b74315697f47ba286af42a139b86c0e60f41f66abecfd381bbe129a518fc689` |

Build [probe.rs](probe.rs) twice. Use the two dependency graphs from the
test commands above. Check the Cargo compiler-artifact records for the exact
rlibs of each build including solana-sbpf 0.13.1 before and 0.14.4 after.
For each mode, set the five variables to the matching absolute target rlibs.
Use sha2 0.10.9 and solana-sdk-ids 3.1.0. Keep the target and host artifacts
distinct. Run the following once per mode in the same private build context.

```bash
rustc +1.98.0 --edition 2024 -D warnings -L "dependency=$CARGO_TARGET_DIR/debug/deps" \
  --extern agave_feature_set="$FEATURES" --extern agave_syscalls="$SYSCALLS" \
  --extern solana_program_runtime="$PROGRAM_RUNTIME" --extern solana_sdk_ids="$IDS" \
  --extern sha2="$SHA2" "$src/probe.rs" -o "$BUILD/probe-$mode"
"$BUILD/probe-$mode" "$mode" "$ELF" "$WIRE" > "$BUILD/$mode.json"
cmp "$BUILD/$mode.json" "generation-supervisor/src/engine/diagnostic/approval/sbpf/$mode.json"
```

Pass the unpadded buffer as `ELF`. Each probe also derives the padded
image, checks its digest and requires both loads to give identical results
before emitting a `jetstreamer-sbpf-loader-v2` receipt.
`before` must reproduce both the version and header errors. `after` must
cold-load, verify and JIT the v3 executable at entry 37242, map read-only
data at zero, and resolve all 238 external calls to 15 names. The probe
never invokes the program. Keep the actual outputs and independent checks.
The checked-in comparison files are regression fixtures only.

Use the [E1000-only provenance recipe](../../../tools/compare-tip/PROVENANCE.md)
and [stopped inspection](../../../generation-supervisor/E1000-restore.md#review-the-third-attempt-warmup-mismatch)
before considering a replacement. Neither probe grants a retry or verifies
production execution.
