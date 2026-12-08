#!/usr/bin/bash
set -euo pipefail
umask 077
[[ ${INVOCATION_ID-} =~ ^[0-9a-f]{32}$ ]]
kit="/var/lib/jetstreamer/horizon231-99934488-retained-worker-preparation-v1"
src="/home/ubuntu/.jetstreamer-private/epoch231-99934488-worker-source-v1"
rev="faa1e94ad5753ad39eb5ad5aa7d2ea9acc06b4ad"
pkg=jetstreamer-historical-worker-v1-6-20
feature="epoch231-retained-99934488"
tc=/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin
scratch=/tmp/worker
result="$kit/output"
cache=/home/ubuntu/.cargo
/usr/bin/python3 -IB "$kit/preflight.py"
test "$(sha256sum "$kit/source.SHA256SUMS" | cut -d ' ' -f1)" = "d3ee20deeb507092a098de72b14b07d05b8a68a88612aeadec2fb138e733f049"
( cd "$src"; sha256sum --strict --status -c "$kit/source.SHA256SUMS" )
test -z "$(ls -A "$result")"
mkdir -m 0700 "$scratch"
mkdir "$scratch"/{target,tmp,cargo-home}
ln -s "$cache/git" "$cache/registry" "$scratch/cargo-home/"
cd "$src/historical-runtime/v1_6_20"
export PATH="$tc:/usr/bin:/bin" RUSTC="$tc/rustc" RUSTDOC="$tc/rustdoc" RUST_MIN_STACK=67108864
export CARGO_HOME="$scratch/cargo-home" CARGO_TARGET_DIR="$scratch/target" TMPDIR="$scratch/tmp" LIBCLANG_PATH=/usr/lib/llvm-21/lib
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=2 CARGO_TERM_COLOR=never LANG=C LC_ALL=C
export SOLANA_RAYON_THREADS=2 RAYON_NUM_THREADS=2 GIT_OPTIONAL_LOCKS=0
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
args=(--offline --locked --release --no-default-features --jobs 2 --features "$feature" -p "$pkg")
"$tc/cargo" build "${args[@]}" --bin "$pkg" >"$scratch/compile.stdout" 2>"$scratch/compile.stderr" || { tail -c 16384 "$scratch/compile.stderr" >&2; exit 1; }
test_native() {
    local kind=$1 target=$2 name=$3
    local output="$scratch/$name.stdout"
    "$tc/cargo" test "${args[@]}" "$kind" "$target" "$name" -- --exact --test-threads=1 >"$output" 2>"$scratch/test.stderr" || { tail -c 16384 "$scratch/test.stderr" >&2; cat "$output"; return 1; }
    grep -Fqx "test $name ... ok" "$output"
    grep -Fq 'test result: ok. 1 passed; 0 failed' "$output"
    test "$(stat -c %s "$output")" -le 65536
    cat "$output" >> "$scratch/native-tests.txt"
}
test_native --bin "$pkg" runtime::tests::prefix_shrink_caps_debt_without_changing_consensus_state_or_write_cursor
test_native --bin "$pkg" runtime::tests::candidate_range_is_closed_at_both_ends
test_native --test stdio worker_remains_alive_across_framed_requests
worker="$scratch/target/release/$pkg"
test "$(stat -c %s "$worker")" -gt 0
test "$(stat -c %s "$worker")" -le 33554432
( cd "$src"; sha256sum --strict --status -c "$kit/source.SHA256SUMS" )
install -m 0500 "$worker" "$result/$pkg"
install -m 0400 "$scratch/native-tests.txt" "$result/native-tests.txt"
python3 - "$rev" "$feature" "$result/$pkg" <<'PY'
from pathlib import Path
import hashlib,json,os,subprocess,sys
revision,feature,path=sys.argv[1:];p=Path(path)
def digest(f):
    with f.open("rb") as s: return hashlib.file_digest(s,"sha256").hexdigest()
with (p.parent/"worker.json").open("x") as f:
    json.dump(dict(schema="foundation-epoch231-99934488-retained-worker-build-v1",source=revision,features=feature.split(","),toolchain=subprocess.check_output(["rustc","--version"],text=True).strip(),invocation_id=os.environ["INVOCATION_ID"],admission_sha256=digest(Path(os.environ["CREDENTIALS_DIRECTORY"])/"admission.json"),backend="solana-v1.6.20-epoch231-checkpoint-continuation-candidate",worker_bytes=p.stat().st_size,worker_sha256=digest(p),native_tests_passed=3,native_tests_sha256=digest(p.parent/"native-tests.txt"),publication_authorized=False),f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
PY
