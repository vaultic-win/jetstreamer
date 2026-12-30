# Included in the sandbox job. Do not invoke separately.
# Each git replacement lacks an upstream package checksum. Pin every
# vendored path and byte before running any candidate code.
check_worker_sources() (
    export LC_ALL=C
    printf '%s  %s\n' "$WORKER_LOCK" "$1" | sha256sum -c --status -
    cd "$2"
    find . ! -type d ! -type f -print -quit >"$3/extra"
    test ! -s "$3/extra"
    find . -type f -print0 >"$3/files"
    sort -z "$3/files" >"$3/sorted"
    xargs -0 -r sha256sum -z -- <"$3/sorted" >"$3/deps"
    printf '%s  %s/deps\n' "$WORKER_DEPS" "$3" | sha256sum -c --status -
)

setup_worker() {
    test "$#" = 4 && test "$1" = --manifest-path && test "$3" = -p || exit 40
    test ! -w /worker-rust
    test ! -w /worker-deps
    check_worker_sources "${2%/*}/Cargo.lock" /worker-deps /tmp
    export CARGO_HOME=/tmp/worker-cargo CARGO_TARGET_DIR=/tmp/worker-build
    export PATH=/worker-rust/bin:/bin:/usr/bin RUSTC=/worker-rust/bin/rustc
    # A quota does not necessarily reduce the CPU count seen by old Rayon.
    export SOLANA_RAYON_THREADS=8 RAYON_NUM_THREADS=8
    mkdir -m700 "$CARGO_HOME"
    cat >"$CARGO_HOME/config" <<EOF
[source.crates-io]
replace-with = "vendored-sources"
[source."https://github.com/solana-labs/solana.git"]
git = "https://github.com/solana-labs/solana.git"
rev = "$WORKER_REV"
replace-with = "vendored-sources"
[source.vendored-sources]
directory = "/worker-deps"
EOF
    # Each worker build.rs also checks the exact rustc commit and target.
    rustc --version | grep -Fq "rustc $WORKER_VERSION ("
}

historical_worker() (
    setup_worker "$@"
    build_and_test "$@"
    grep -qx 'test runtime::tests::poh_thread_override_is_positive_and_bounded \.\.\. ok' /tmp/test-log
    grep -qx 'test worker_remains_alive_across_framed_requests \.\.\. ok' /tmp/test-log
    if [ "$WORKER_VERSION" = 1.52.1 ]; then
        grep -Fxq 'test ordinary_worker_rejects_every_diagnostic_probe ... ok' /tmp/test-log
        grep -Fxq 'test mainnet_probe_identifies_only_the_ordinary_worker ... ok' /tmp/test-log
        cargo test --offline --frozen -j8 --manifest-path "${2%/*}/worker/Cargo.toml" --features turbine-only-observer --test stdio -- --test-threads=1 >/tmp/observer-log 2>&1 || failure /tmp/observer-log
        grep -Fxq 'test mainnet_probe_identifies_only_the_ordinary_worker ... ok' /tmp/observer-log
        grep -Fxq 'test probe_requires_an_exact_invocation_and_emits_one_private_datagram ... ok' /tmp/observer-log
        grep -Fxq 'test turbine_probe_reuses_the_freeze_packet ... ok' /tmp/observer-log
        grep -Fxq 'test elf_probe_keeps_dump_positions_separate_from_execution_pc ... ok' /tmp/observer-log
    fi
)
