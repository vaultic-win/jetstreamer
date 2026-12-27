# Offline historical repair checks

An operator prepares dependencies from a reviewed checkout before enabling historical proposals. The sandbox cannot access the operator's Git cache. From the repository root, as the unprivileged coordinator account, use a populated offline Cargo cache and both pinned x86_64 Linux Rust toolchains.

```sh
prepare=generation-supervisor/src/recovery/agent/merge_tests/prepare-vendor.sh
bash "$prepare" --prepare v1_6_20
bash "$prepare" --prepare v1_8_11
```

Use `--check` in place of `--prepare` to verify an existing copy. Preparation refuses to overwrite an existing destination. An interrupted copy requires operator review. Keep each directory private and unchanged while checks are running.

Each worker has a separate dependency directory under `/home/ubuntu/.cargo/gs-repair-vendors/<version>/<Cargo.lock SHA-256>/vendor`. The supervisor checks the lockfile and every vendored path and file digest inside the isolated job before compiling. Changes to a lockfile, dependency or compiler require a matching source review of the pins in `historical.rs` and the preparation script. The catalog uses Rust 1.51.0 for 1.6.20 and 1.52.1 for 1.8.11.

The sandbox runs the worker package's default build, tests and stdio handshake with its own compiler, Cargo home and target directory. For v1.8.11 it also runs the isolated turbine observer stdio suite and checks that the ordinary image rejects every diagnostic role. The current compiler then runs the ordinary archive tests and sample playback. A passing merge check alone cannot qualify the binary or authorize a replay.
