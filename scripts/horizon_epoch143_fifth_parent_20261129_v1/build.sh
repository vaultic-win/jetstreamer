#!/bin/bash
set -Eeuo pipefail
umask 077
descriptor=$1
attempt_dir=${descriptor%/*}
stage=${attempt_dir%/*}
work=$stage/work
image=$stage/compiler.ext4
out=$attempt_dir/output
script=$(readlink -f "$0")
revision=$(jq -er .revision "$descriptor")
unit=$(jq -er .unit "$descriptor")
source=$(jq -er .source "$descriptor")

[[ "$unit" =~ ^horizon-143-fifth-parent-[0-9]+\.service$ ]]
[[ "$revision" == f102442c36d16d8b828aacf0544bf391bb678acd ]]
cg="/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)"
[[ "$cg" == "/sys/fs/cgroup/system.slice/$unit" ]]
[[ $(cat "$cg/cpu.max") == '100000 100000' && $(cat "$cg/memory.max") == 6442450944 ]]
[[ $(cat "$cg/memory.swap.max") == 0 && $(cat "$cg/pids.max") == 256 ]]
[[ $(readlink /proc/self/ns/mnt) != "$(readlink /proc/1/ns/mnt)" ]]
[[ $(readlink /proc/self/ns/net) != "$(readlink /proc/1/ns/net)" ]]
exec 8</run/lock/horizon-epoch140-suffix-compiler.lock
flock -nx 8

for ((attempt=0;attempt<350;attempt++)); do
    [[ -e "$attempt_dir/NATIVE_BOUND.json" ]] && break
    sleep 0.1
done
jq -e --arg iid "$INVOCATION_ID" --arg pid "$$" --arg unit "$unit" --arg script "$script" \
    '.native.InvocationID==$iid and .native.MainPID==$pid and .native.Id==$unit and .script.path==$script and .pidfd_bound and .unit_reference_held' \
    "$attempt_dir/NATIVE_BOUND.json" >/dev/null
operator=${script%/*}/deployment-seal-receipt.json
boot=$(cat /proc/sys/kernel/random/boot_id)
start_ticks=$(awk '{print $22}' "/proc/$$/stat")
jq -e --arg boot "$boot" --argjson start "$start_ticks" --arg operator "$operator" --slurpfile booking "$descriptor" \
    '.boot_id==$boot and .start_ticks==$start and .operator_seal==$booking[0].operator_seal and .operator_seal.path==$operator' \
    "$attempt_dir/NATIVE_BOUND.json" >/dev/null
[[ $(sha256sum "$operator" | cut -d' ' -f1) == "$(jq -er .operator_seal.sha256 "$descriptor")" ]]
[[ $(sha256sum "$descriptor" | cut -d' ' -f1) == "$(jq -er .booking.sha256 "$attempt_dir/NATIVE_BOUND.json")" ]]
[[ $(sha256sum "$script" | cut -d' ' -f1) == "$(jq -er .script.sha256 "$attempt_dir/NATIVE_BOUND.json")" ]]
[[ $(stat -c '%d:%i:%s:%u:%a:%h' "$image") == "$(jq -er .image_identity "$descriptor")" ]]
[[ -z $(losetup -j "$image") ]]

toolchain=/home/sol/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu
checkout=$work/src
export PATH="$toolchain/bin:/usr/sbin:/usr/bin:/bin" HOME=/home/sol GIT_OPTIONAL_LOCKS=0
export GIT_CONFIG_COUNT=3 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$source"
export GIT_CONFIG_KEY_1=safe.directory GIT_CONFIG_VALUE_1="$checkout"
export GIT_CONFIG_KEY_2=core.worktree GIT_CONFIG_VALUE_2="$checkout"
git -C "$source" merge-base --is-ancestor "$revision" origin/account-updates
[[ $(git -C "$source" rev-parse HEAD) == "$revision" ]]

mount --make-rprivate /
mount -o loop,nodev,nosuid,nodiscard,noatime "$image" "$work"
mkdir -pm700 "$work"/{cargo-upper,cargo-work,target,tmp}
paths=(.cargo Cargo.toml Cargo.lock rust-toolchain.toml src jetstreamer-node jetstreamer-firehose jetstreamer-horizon jetstreamer-horizon-observe jetstreamer-plugin jetstreamer-r2 jetstreamer-r2-progressive jetstreamer-utils historical-runtime vendor tools/singleton211-launch)
if [[ ! -e "$checkout" ]]; then
    partial=$work/source-extraction
    if [[ -e "$partial" ]]; then rm -rf -- "$partial"; fi
    mkdir -m700 "$partial"
    git -C "$source" archive "$revision" "${paths[@]}" | tar -x --no-same-owner -C "$partial"
    cp -- "$source/.git" "$partial/.git"
    mv -T -- "$partial" "$checkout"
fi
mount --bind "$checkout" "$checkout"
mount -o remount,bind,ro "$checkout"
mount -t overlay overlay -o "lowerdir=/home/sol/.cargo,upperdir=$work/cargo-upper,workdir=$work/cargo-work" /home/sol/.cargo
[[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]]
git -C "$checkout" diff --quiet "$revision" -- "${paths[@]}"

export CARGO_HOME=/home/sol/.cargo CARGO_TARGET_DIR="$work/target" TMPDIR="$work/tmp"
export CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_PROFILE_RELEASE_LTO=thin CARGO_PROFILE_RELEASE_CODEGEN_UNITS=8
export RUSTC="$toolchain/bin/rustc" RUSTDOC="$toolchain/bin/rustdoc" RUST_MIN_STACK=67108864
export RAYON_NUM_THREADS=1 TOKIO_WORKER_THREADS=1 MALLOC_ARENA_MAX=2 LC_ALL=C.UTF-8
cd "$checkout"
evidence=$work/out
mkdir -pm700 "$evidence"
rustc --version --verbose > "$evidence/RUSTC.txt"
printf '%s\n' "$revision" > "$evidence/REVISION"
printf '%s\n' "$INVOCATION_ID" > "$evidence/INVOCATION_ID"
base=(--release --offline --locked -j1 -p jetstreamer-node --bin jetstreamer-node)
candidate=("${base[@]}" --features epoch143-hourly-continuation-diagnostic)
node=$CARGO_TARGET_DIR/release/jetstreamer-node
check_artifact() {
    jq -es --arg x "$node" --argjson features "$2" \
        '[.[]|select(.reason=="compiler-artifact" and .target.name=="jetstreamer-node" and .target.kind==["bin"] and .executable!=null)] | length==1 and .[0].executable==$x and .[0].features==$features and .[0].profile.opt_level=="3" and .[0].profile.test==false' \
        "$1" >/dev/null
}
cargo build "${candidate[@]}" --message-format=json-render-diagnostics > "$evidence/BUILD.jsonl" 2> "$evidence/release.log"
check_artifact "$evidence/BUILD.jsonl" '["default","epoch143-hourly-continuation-diagnostic"]'
cp -- "$node" "$evidence/jetstreamer-node"
cp -- "$node.d" "$evidence/jetstreamer-node.d"
cargo test "${candidate[@]}" epoch143_hourly_continuation::tests -- --test-threads=1 > "$evidence/route-tests.log" 2> "$evidence/test-build.log"
rg -q '^test result: ok\. 4 passed; 0 failed;' "$evidence/route-tests.log"
rg -q 'fifth_interval_binds_its_own_plan_and_the_fourth_terminal \.\.\. ok' "$evidence/route-tests.log"
cargo test "${candidate[@]}" epoch141_original_entry::tests::cli_is_exact_and_never_enables_a_normal_build -- --test-threads=1 > "$evidence/epoch141-normal-test.log" 2>> "$evidence/test-build.log"
rg -q '^test result: ok\. 1 passed; 0 failed;' "$evidence/epoch141-normal-test.log"

fifth=/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1
digest=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
absent_plan=$work/plan-does-not-exist.json
[[ ! -e $absent_plan && ! -L $absent_plan ]]
probe=(143 "$fifth" --verify "--epoch143-fifth-hourly-plan=$absent_plan" "--epoch143-fifth-hourly-plan-sha256=$digest")
if "$node" 144 > "$evidence/FEATURE_REJECTION.log" 2>&1; then exit 1; fi
rg -q 'expected 143 PRIVATE_ROOT --verify and the exact hourly plan and digest flags' "$evidence/FEATURE_REJECTION.log"
if "$node" "${probe[@]}" > "$evidence/FIFTH_RECOGNIZED.log" 2>&1; then exit 1; fi
rg -q 'continuation unit is not this exact zero-restart, non-restarting process|cannot authenticate the continuation service' "$evidence/FIFTH_RECOGNIZED.log"

cargo build "${base[@]}" --message-format=json-render-diagnostics > "$evidence/ORDINARY_BUILD.jsonl" 2> "$evidence/ordinary-release.log"
check_artifact "$evidence/ORDINARY_BUILD.jsonl" '["default"]'
if "$node" "${probe[@]}" > "$evidence/ORDINARY_REJECTION.log" 2>&1; then exit 1; fi
rg -q "unknown option '--epoch143-fifth-hourly-plan=" "$evidence/ORDINARY_REJECTION.log"

git -C "$checkout" diff --quiet "$revision" -- "${paths[@]}"
[[ $(du -sb "$evidence" | cut -f1) -le 201326592 ]]
cp -- "$evidence"/* "$out/"
(cd "$evidence" && sha256sum -- *) > "$out/SHA256SUMS"
