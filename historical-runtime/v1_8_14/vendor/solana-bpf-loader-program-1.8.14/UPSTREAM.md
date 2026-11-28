# Solana BPF loader v1.8.14

This crate imports `programs/bpf_loader/` from Solana commit
`9c01d90c709cc2208dbbfedb12705bbaee320c91` at tag `v1.8.14`. Its upstream
Git tree is `66031373f378e840a33f4b1c2016c27a199b36e5`. `LICENSE-APACHE`
is upstream's `LICENSE`, blob `285adee28490f5a79e92b3e860e1af2f9b865f07`.
[Solana v1.8.14](https://github.com/solana-labs/solana/tree/9c01d90c709cc2208dbbfedb12705bbaee320c91/programs/bpf_loader)

`Cargo.toml` redirects the monorepo dependencies to the vendored v1.8.14
runtime and the pinned upstream Git revision. Program source, ELF fixtures
and loader entrypoints match the upstream tree byte for byte. The worker
builds the deprecated, standard and upgradeable entrypoints with the historical
rustc 1.52.1 compiler for `x86_64-unknown-linux-gnu`.
