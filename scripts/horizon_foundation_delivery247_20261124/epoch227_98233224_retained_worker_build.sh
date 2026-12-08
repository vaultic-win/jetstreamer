#!/usr/bin/bash
set -euo pipefail
stage=$1
umask 077
source="$(dirname -- "$(realpath -- "$0")")/source.tar"
tree=/tmp/exact-source
test "$(sha256sum "$source" | cut -d' ' -f1)" = 415f5da3dd5db80f3e452e71a6292e956ab2b6ec72925b8c192e906d4ead8e94
mkdir -p "$tree" /tmp/{cargo-home,worker-target}
tar --extract --file "$source" --directory "$tree" --no-same-owner
tc=/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin
package=jetstreamer-historical-worker-v1-6-25
feature=epoch227-v1-6-25-retained-98233224
checkout=/home/ubuntu/.cargo/git/checkouts/solana-7a5d8113b7344779/7de8a55
test "$(git -c "safe.directory=$checkout" -C "$checkout" rev-parse HEAD)" = 7de8a55b54d3e11058b82f9483bb405d143b455c
test -z "$(git -c "safe.directory=$checkout" -C "$checkout" status --porcelain --untracked-files=no)"
test -f "$checkout/.cargo-ok"
mkdir -p /tmp/cargo-home/git/checkouts/solana-58d818797bb1766e
ln -s "$checkout" /tmp/cargo-home/git/checkouts/solana-58d818797bb1766e/7de8a55
ln -s /home/ubuntu/.cargo/git/db /tmp/cargo-home/git/db
ln -s /home/ubuntu/.cargo/registry /tmp/cargo-home/registry
cd "$tree/historical-runtime/v1_6_25"
export PATH="$tc:/usr/bin:/bin" RUSTC="$tc/rustc" RUSTDOC="$tc/rustdoc"
export CARGO_HOME=/tmp/cargo-home CARGO_TARGET_DIR=/tmp/worker-target TMPDIR=/tmp
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 RUST_MIN_STACK=67108864 LIBCLANG_PATH=/usr/lib/llvm-21/lib
options=(--offline --locked --release --no-default-features --jobs 4 --features "$feature" -p "$package")
"$tc/cargo" build "${options[@]}" --bin "$package"
"$tc/cargo" test "${options[@]}" --bin "$package" runtime::tests::candidate_range_is_closed_at_both_ends -- --exact
"$tc/cargo" test "${options[@]}" --bin "$package" runtime::tests::boundary_snapshot_test_anchor_matches_the_strict_build_profile -- --exact
"$tc/cargo" test "${options[@]}" --bin "$package" runtime::tests::epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation -- --exact
grep -c "^test result: ok. 1 passed;" "$stage/build.log" | grep -Fx 3
install -m 0500 "/tmp/worker-target/release/$package" "$stage/$package"
sha256sum "$stage/$package"
