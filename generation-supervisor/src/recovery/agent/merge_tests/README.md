# Offline historical repair checks

An operator prepares dependencies from a reviewed checkout before enabling historical proposals. The sandbox cannot access the operator's Git cache. From the repository root, as the unprivileged coordinator account, use a populated offline Cargo cache and both pinned x86_64 Linux Rust toolchains.

```sh
prepare=generation-supervisor/src/recovery/agent/merge_tests/prepare-vendor.sh
bash "$prepare" --prepare v1_6_20
bash "$prepare" --prepare v1_8_11
```

Use `--check` in place of `--prepare` to verify an existing copy. Preparation refuses to overwrite an existing destination. An interrupted copy requires operator review. Keep each directory private and unchanged while checks are running.

Each worker has a separate dependency directory under `/home/ubuntu/.cargo/gs-repair-vendors/<version>/<Cargo.lock SHA-256>/vendor`. The supervisor checks the lockfile and every vendored path and file digest inside the isolated job before compiling. Changes to a lockfile, dependency or compiler require a matching source review of the pins in `historical.rs` and the preparation script. The catalog uses Rust 1.51.0 for 1.6.20 and 1.52.1 for 1.8.11.

## Mandatory merge checks

Install `cargo`, `rustc` and `rustfmt` under `/home/ubuntu/.rustup/toolchains/<version>-x86_64-unknown-linux-gnu/bin`. The isolated job uses a fresh Cargo home and target directory. It builds the worker offline with frozen dependencies and runs its default tests, including the PoH thread limit and framed stdio requests.

For v1.8.11 the default worker must identify its mainnet profile and reject every diagnostic probe. A separate `turbine-only-observer` stdio run checks profile separation, the private datagram, the freeze packet and ELF positions. The current compiler then runs the archive verification and reencoding examples and plays back the three sampled R2 buckets. Sharing requires the confirmed merge receipt and unchanged sample identities.

## Build an ordinary release worker

Only the [preapproved v1.8.11 policy](../../../../README-replay.md#preapprove-a-v1811-worker-repair) enables this step. After the mandatory checks, a separate systemd job builds the same export with Rust 1.52.1 and `cargo build --offline --frozen --release` using default features. Verify the host permits this second job. It mounts the export, compiler and vendor tree read-only, repeats the dependency checks and builds in fresh temporary storage. It runs no tests or worker executable. Both jobs share the proposal's 30-minute budget.

Only the executable bytes leave the build on stdout. The controller requires exit zero, an x86-64 Linux ELF of at most 128 MiB with the section table at EOF, and a matching SHA-256 on readback. It installs a single-link `0500` file at `$STATE/qualified-workers/<tree>/worker` under private `0700` directories. If qualification restarts after installation, it rebuilds separately and reuses the existing file only if its digest, identity, owner and permissions still match. A mismatch stops qualification and preserves the original. The build alone grants no replay.
