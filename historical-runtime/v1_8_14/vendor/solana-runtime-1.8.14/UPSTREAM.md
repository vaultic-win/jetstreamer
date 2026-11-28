# Solana runtime v1.8.14

This crate imports `runtime/` from Solana commit
`9c01d90c709cc2208dbbfedb12705bbaee320c91` at tag `v1.8.14`. Its upstream
Git tree is `30ecd1e7e70130e7f7217eb61ecb48f720f5219f`. `LICENSE-APACHE`
is upstream's `LICENSE`, blob `285adee28490f5a79e92b3e860e1af2f9b865f07`.
The release pins rustc 1.52.1 (`9bc8c42bb`) in `ci/rust-version.sh`. The
worker targets `x86_64-unknown-linux-gnu`. [Solana v1.8.14](https://github.com/solana-labs/solana/tree/9c01d90c709cc2208dbbfedb12705bbaee320c91/runtime)

The manifests redirect monorepo dependencies to that revision or the sibling
vendored runtime. `build.rs` contains the bytes of the upstream symlink target
`frozen-abi/build.rs`, SHA-256
`974c03023a0a15b75323d49df690875c9d1682cafd4754d001e9d7a49996ef0e`.

* `serde_snapshot.rs` exposes bounded snapshot reconstruction and checks that
  every unpacked AppendVec matches and is consumed by the serialized manifest.
* `accounts_db.rs` exposes an owned physical-account-write scan ordered by
  global write version and its cursor. It specializes scans of zero or one
  storage and limits eager AppendVec allocation to eight stores per slot.
  The historical worker restores with the accounts cache disabled.
* `bank.rs` observes the native SPL Token v3.3.0 replacement at slot
  117,072,004. It logs capitalization immediately before and after the native
  burn and both program accounts' lamports. The upstream feature-activation,
  token replacement, stake-cache, reward and Bank-hashing paths perform the
  transition.
