"""Qualify an independent read-only Cargo lower directory for epoch 143."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import tomllib

PRIVATE = Path("/home/sol/.jetstreamer-private")
SOURCE = PRIVATE / "anza-epoch143-eighteenth-compiled-source-20261203-v1"
SHARED = Path("/home/sol/.cargo")
TOOLS = Path("/home/sol/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin")
REVISION = "f9a5ef7f3c6691918d0b6d479b0b301b52f634d4"
LOCK_SHA = "3ea6eaa2020b2f1962a77ca77eb10f96772f66e5a15923fbda095eb75d9516b0"
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
SPARSE = "index.crates.io-1949cf8c6b5b557f"
FEATURE = "epoch143-hourly-continuation-diagnostic"
CAP = 1 << 30


def need(value, reason):
    if not value:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def sparse_path(name):
    name = name.lower()
    if len(name) <= 2:
        return Path(str(len(name))) / name
    if len(name) == 3:
        return Path("3") / name[0] / name
    return Path(name[:2]) / name[2:4] / name


def registry_inputs():
    git = ["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/git", "-C", str(SOURCE)]
    need(SOURCE.resolve(strict=True) == SOURCE
         and subprocess.check_output([*git, "rev-parse", "HEAD"], text=True, timeout=15).strip() == REVISION
         and not subprocess.check_output([*git, "status", "--porcelain"], timeout=20),
         "different or dirty epoch 143 compiler source")
    subprocess.run([*git, "merge-base", "--is-ancestor", REVISION, "origin/account-updates"],
                   check=True, timeout=15)
    lock = (SOURCE / "Cargo.lock").read_bytes()
    need(sha256(lock).hexdigest() == LOCK_SHA, "different epoch 143 Cargo.lock")
    packages = {}
    for package in tomllib.loads(lock.decode())["package"]:
        source = package.get("source")
        if source is None:
            continue
        name, version, checksum = (package[key] for key in ("name", "version", "checksum"))
        need(source == REGISTRY and re.fullmatch(r"[A-Za-z0-9_-]+", name)
             and re.fullmatch(r"[A-Za-z0-9.+-]+", version) and re.fullmatch(r"[0-9a-f]{64}", checksum)
             and (name, version) not in packages, "unexpected Cargo registry package")
        packages[name, version] = checksum
    return packages


def registry_copy(root, packages):
    index = Path("registry/index") / SPARSE
    cache = Path("registry/cache") / SPARSE
    files = {cache / f"{name}-{version}.crate": checksum for (name, version), checksum in packages.items()}
    files.update({index / ".cache" / sparse_path(name): None for name, _ in packages})
    files[index / "config.json"] = None
    for member, expected in sorted(files.items()):
        path, target = SHARED / member, root / member
        need(path.resolve(strict=True) == path, "indirect Cargo input")
        with path.open("rb") as source:
            before = os.fstat(source.fileno())
            need(stat.S_ISREG(before.st_mode) and before.st_size <= 32 << 20, "invalid Cargo input")
            body = source.read()
            after = path.lstat()
        need(os.path.samestat(before, after) and before.st_ctime_ns == after.st_ctime_ns
             and len(body) == before.st_size and (expected is None or sha256(body).hexdigest() == expected),
             "Cargo input changed or differs from Cargo.lock")
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(body)
    return len(files)


def resolve(home, packages, target):
    env = dict(HOME="/home/sol", PATH="/usr/sbin:/usr/bin:/bin", LC_ALL="C.UTF-8",
               CARGO_HOME=str(home), CARGO_TARGET_DIR=str(target), CARGO_NET_OFFLINE="true",
               RUSTC=str(TOOLS / "rustc"), RUSTDOC=str(TOOLS / "rustdoc"))
    cargo = [str(TOOLS / "cargo"), "metadata", "--frozen", "--offline", "--locked", "--format-version=1",
             "--filter-platform=x86_64-unknown-linux-gnu", "--manifest-path", str(SOURCE / "jetstreamer-node/Cargo.toml")]
    result = {}
    for name, opts in (("ordinary", []), ("candidate", ["--features", FEATURE])):
        report = json.loads(subprocess.check_output(cargo + opts, text=True, cwd=SOURCE, env=env, timeout=160))
        registry = []
        for row in report["packages"]:
            if row["source"] is None:
                continue
            identity = (row["name"], row["version"])
            need(row["source"] == REGISTRY and identity in packages
                 and Path(row["manifest_path"]).is_relative_to(home / "registry/src"),
                 "metadata read from an unpinned Cargo tree")
            registry.append((*identity, packages[identity]))
        node, = (row for row in report["packages"] if row["name"] == "jetstreamer-node")
        resolved, = (row for row in report["resolve"]["nodes"] if row["id"] == node["id"])
        need((FEATURE in resolved["features"]) == bool(opts), "different epoch 143 Cargo feature graph")
        result[name] = dict(packages=len(registry), features=resolved["features"],
                            locked_packages_sha256=sha256(json.dumps(sorted(registry)).encode()).hexdigest())
    return result


def catalog(root, *, freeze=False):
    entries = []
    for path in sorted([root, *root.rglob("*")], reverse=True):
        attrs = path.lstat()
        need(attrs.st_uid == attrs.st_gid == 0 and attrs.st_dev == root.stat().st_dev,
             "foreign Cargo seed member")
        mode = stat.S_IMODE(attrs.st_mode)
        if stat.S_ISDIR(attrs.st_mode):
            expected, content = 0o555, None
        else:
            need(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1, "indirect Cargo seed member")
            expected, content = 0o444 | (mode & 0o111), digest(path)
        if freeze:
            path.chmod(expected)
        else:
            need(mode == expected, "mutable Cargo seed member")
        entries.append((str(path.relative_to(root)), expected, attrs.st_size, attrs.st_blocks, content))
    physical = sum(row[3] for row in entries) * 512
    need(physical <= CAP, "independent Cargo seed exceeds its physical reservation")
    return dict(physical_bytes=physical, entries=len(entries),
                tree_sha256=sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest())


def mount(*args):
    subprocess.run(["/usr/bin/mount", *map(str, args)], check=True, timeout=15)


def private_namespaces():
    need(os.geteuid() == 0 and __debug__ and all(
        not os.path.samefile(f"/proc/self/ns/{ns}", f"/proc/1/ns/{ns}") for ns in ("mnt", "net")),
        "use private mount and network namespaces for the independent seed")


def lock_identity(path):
    attrs = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(attrs.st_mode)
         and attrs.st_uid == attrs.st_gid == 0 and attrs.st_nlink == 1
         and stat.S_IMODE(attrs.st_mode) == 0o600, "foreign independent compiler lock")
    return [attrs.st_dev, attrs.st_ino]


def prepare(root):
    private_namespaces()
    attrs = root.lstat()
    need(root.resolve(strict=True) == root and stat.S_ISDIR(attrs.st_mode) and attrs.st_dev == PRIVATE.stat().st_dev
         and attrs.st_uid == attrs.st_gid == 0 and stat.S_IMODE(attrs.st_mode) == 0o700
         and not any(root.iterdir()), "foreign or occupied Cargo seed root")
    packages = registry_inputs()
    seed, target = root / "cargo", root / "metadata-target"
    seed.mkdir(mode=0o700)
    fd = os.open(root / "compiler.lock", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    count = registry_copy(seed, packages)
    original = resolve(seed, packages, target)
    receipt = dict(seed=catalog(seed, freeze=True), compressed_members=count, lock_sha256=LOCK_SHA,
                   revision=REVISION, cargo_sha256=digest(TOOLS / "cargo"), rustc_sha256=digest(TOOLS / "rustc"),
                   graph=original, directory=str(seed), lock_identity=lock_identity(root / "compiler.lock"))
    path = root / "CARGO_SEED.json"
    with path.open("xb") as out:
        out.write((json.dumps(receipt, sort_keys=True) + "\n").encode())
        os.fchmod(out.fileno(), 0o400)
        os.fsync(out.fileno())
    fd = os.open(root, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return dict(path=str(path), sha256=digest(path))


def verify(pin):
    private_namespaces()
    path = Path(pin["path"])
    attrs = path.lstat()
    need(path.resolve(strict=True) == path and path.name == "CARGO_SEED.json" and stat.S_ISREG(attrs.st_mode)
         and attrs.st_uid == attrs.st_gid == 0 and attrs.st_nlink == 1
         and stat.S_IMODE(attrs.st_mode) == 0o400 and attrs.st_size <= 8192, "foreign Cargo seed receipt")
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin["sha256"], "changed Cargo seed receipt")
    receipt = json.loads(raw)
    seed = path.parent / "cargo"
    need(receipt["revision"] == REVISION and receipt["lock_sha256"] == LOCK_SHA
         and receipt["directory"] == str(seed) and receipt["lock_identity"] == lock_identity(path.parent / "compiler.lock")
         and receipt["cargo_sha256"] == digest(TOOLS / "cargo") and receipt["rustc_sha256"] == digest(TOOLS / "rustc")
         and receipt["seed"] == catalog(seed), "changed independent Cargo seed or toolchain")
    return receipt


def fixture():
    with tempfile.TemporaryDirectory(prefix="anza143-cargo-seed-fixture-", dir=PRIVATE) as name:
        parent = Path(name)
        pin = prepare(parent)
        receipt = verify(pin)
        seed = Path(receipt["directory"])
        upper, work, view, target = (parent / child for child in ("upper", "work", "view", "target"))
        for path in (upper, work, view, target):
            path.mkdir(mode=0o700)
        mount("--bind", seed, seed)
        try:
            mount("-o", "remount,bind,ro", seed)
            mount("-t", "overlay", "overlay", "-o", f"lowerdir={seed},upperdir={upper},workdir={work}", view)
            try:
                for row in Path("/proc/self/mountinfo").read_text().splitlines():
                    fields = row.split()
                    if fields[4] == str(seed):
                        need("ro" in fields[5].split(","), "Cargo seed bind is writable")
                        break
                else:
                    raise ValueError("missing read-only Cargo seed bind")
                need(resolve(view, registry_inputs(), target) == receipt["graph"] and verify(pin) == receipt,
                     "isolated Cargo overlay changed its source or feature graph")
                need(digest(SOURCE / "Cargo.lock") == LOCK_SHA, "Cargo modified the compiler checkout")
            finally:
                subprocess.run(["/usr/bin/umount", str(view)], check=True, timeout=15)
        finally:
            subprocess.run(["/usr/bin/umount", str(seed)], check=True, timeout=15)
    return dict(receipt, read_only_projection=True, production_changed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("fixture")
    check = modes.add_parser("verify")
    check.add_argument("receipt")
    check.add_argument("sha256")
    args = parser.parse_args()
    os.umask(0o077)
    report = fixture() if args.mode == "fixture" else verify(dict(path=args.receipt, sha256=args.sha256))
    print(json.dumps(report, sort_keys=True), flush=True)
