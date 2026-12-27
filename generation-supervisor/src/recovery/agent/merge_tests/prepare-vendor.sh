#!/bin/bash
# Operator-only preparation from a reviewed checkout, outside any proposed tree.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || ( $1 != --check && $1 != --prepare ) || $EUID = 0 ]]; then
    echo "usage: bash prepare-vendor.sh --check|--prepare v1_6_20|v1_8_11" >&2
    exit 2
fi
case "$2" in
    v1_6_20)
        version=1.51.0
        lock=d9038a43fe60e95b82fbf96535b15b23fb31dda6a7f04053fdbe514c5408843f
        digest=666414cedd5c6fc084eca3d48fce508a51f7b17da13a2a0bb5ef3d8ab83e2227
        ;;
    v1_8_11)
        version=1.52.1
        lock=8c403ee550575ffe9a1eea78d0a4c20906688c09e60e5224b0c81dcfbfbd55cf
        digest=d3b63ba5eeba586e011d8a4782dea0e7ca100dc19dc163cc5684243695cbf769
        ;;
    *) exit 2 ;;
esac
cd "historical-runtime/$2"
printf '%s  Cargo.lock\n' "$lock" | sha256sum -c --status -
[[ $(cat rust-toolchain) = "$version" ]]
tc=/home/ubuntu/.rustup/toolchains/$version-x86_64-unknown-linux-gnu/bin
export CARGO_HOME=/home/ubuntu/.cargo
root=$CARGO_HOME/gs-repair-vendors
base=$root/$2/$lock
if [[ $1 = --prepare ]]; then
    for dir in "$root" "$root/$2"; do
        if [[ ! -e "$dir" ]]; then mkdir -m700 "$dir"; fi
        [[ $(realpath -e "$dir") = "$dir" && -O "$dir" && $(stat -c %a "$dir") = 700 ]]
    done
    # Reserve this exact version once. Leave interrupted preparations in place.
    mkdir -m700 "$base"
    env -i HOME=/home/ubuntu CARGO_HOME="$CARGO_HOME" PATH="$tc:/usr/bin:/bin" \
        RUSTC="$tc/rustc" CARGO_NET_OFFLINE=true \
        "$tc/cargo" vendor --offline --frozen --versioned-dirs "$base/vendor" >/dev/null
fi
[[ $(realpath -e "$base/vendor") = "$base/vendor" && -O "$base/vendor" ]]
cd "$base/vendor"
[[ $(stat -c %a .) = 700 ]]
# Match worker.sh, including nonregular file rejection and NUL delimiters.
extra=$(find . ! -type d ! -type f -print -quit)
[[ -z $extra ]]
actual=$(find . -type f -print0 | sort -z | xargs -0 -r sha256sum -z -- | sha256sum)
[[ ${actual%% *} = "$digest" ]]
printf '%s %s\n' "$2" "$digest"
