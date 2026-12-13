"""Root-only E253 isolated fleet qualification. No publication or deletion entrypoint."""
import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE / "verify.py"))
P, S, C, K, Q, pin, KIT, BASE, UNIT = (V[k] for k in ("P", "S", "C", "K", "Q", "pin", "KIT", "BASE", "UNIT"))
TOP, git, sha = P["TOP"], P["git"], P["sha"]
private, restored = P["PRIVATE"], P["RESTORED"]
simple, publish, fresh_dir, sync = (Q[k] for k in ("simple", "publish", "fresh_dir", "sync"))
PREPARED = pin(BASE / "prepared-kits.json", "d33b9c0ddf4c28365d93f2bd767181e592709dd98204abf93abe2aa19a55d7f0")
POLICY = pin(BASE / "source-policy.json", "04f3ad30f048fea92a14011f3aa5b1088686114edf21aafb30422fbb04898ab2")
PLAN = pin(BASE / "fleet/deployment-plan.json", "310cc0ebf483e648b2f34aa02faff608ed13d3a4b5aa1ca3e06800c2744a4012")
SEALED = BASE / "sealed-kits.json"
ACCEPTANCE = KIT / "accepted-build.json"
DRAIN = KIT / "verified-drain.json"
FINAL = BASE / "qualified-fleet.json"


def origin():
    """Only restored public sources may head the operator's published checkout."""
    tip = git("rev-parse", "refs/remotes/origin/account-updates^{commit}").decode().strip()
    S["hex_id"](tip, 40)
    for revision in (P["PUBLIC"], restored):
        git("merge-base", "--is-ancestor", revision, tip)
    paths = sorted(HERE.iterdir()) + list(P["APPROVED"])
    for path in paths:
        assert path.is_file() and path.resolve(strict=True) == path
        assert path.read_bytes() == git("show", tip + ":" + path.relative_to(TOP).as_posix()), path
    # The builder intentionally uses a separate private worktree. No edits,
    # redirects or unpublished inputs can substitute for the declared parent.
    tree = P["TREE"]
    assert tree.resolve(strict=True) == tree
    cmd = ["/usr/bin/git", "--no-replace-objects", "--no-optional-locks", "-c", "safe.directory=" + str(tree),
           "-C", str(tree)]
    assert subprocess.check_output(cmd + ["rev-parse", "HEAD"], text=True).strip() == private
    assert not subprocess.check_output(cmd + ["status", "--porcelain", "--untracked-files=all"])
    assert subprocess.check_output(cmd + ["rev-parse", "refs/remotes/origin/account-updates^{commit}"],
                                   text=True).strip() == tip
    return tip


def reconstructed():
    tip = origin()
    rows, files, policy = P["review"](tip)
    assert set(rows) == {"fleet"} and len(files) == 33
    assert S["digest"](rows) == PREPARED["sha256"] == policy["static_rows_sha256"]
    assert S["digest"](policy) == POLICY["sha256"]
    assert rows["fleet"]["plan"] == PLAN
    assert origin() == tip
    return rows["fleet"], files


def staged(row, files):
    for name, data in files.items():
        path = BASE / name
        assert simple(path) == pin(path, sha(data))
        assert stat.S_IMODE(path.lstat().st_mode) == 0o400
    for ref in (PLAN, PREPARED, POLICY):
        assert simple(ref["path"]) == ref
    assert P["read"](PREPARED) == {"fleet": row}


def prepare():
    row, files = reconstructed()
    assert not os.path.lexists(KIT) and not os.path.lexists(BASE)
    fresh_dir(BASE)
    fresh_dir(BASE / "fleet")
    for filename, data in sorted(files.items()):
        with (BASE / filename).open("xb") as stream:
            os.fchmod(stream.fileno(), 0o400)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    sync(BASE / "fleet")
    sync(BASE)
    staged(row, files)
    return dict(prepared=PREPARED, policy=POLICY, plan=PLAN, admission_issued=False, publication_authorized=False)


def members(row, sealed):
    refs = V["seal"](row, sealed, P["read"])
    for name, binding in refs.items():
        path = KIT / name
        info = path.lstat()
        assert simple(path) == binding and stat.S_IMODE(info.st_mode) == 0o444 and info.st_gid == 0
        assert path.stat().st_size == (BASE / "fleet" / name).stat().st_size
    return refs


def output(empty):
    path = KIT / "output"
    assert path.resolve(strict=True) == path and path.is_dir()
    info = path.lstat()
    assert info.st_uid == info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0o700
    assert {x.name for x in path.iterdir()} == (set() if empty else {"jetstreamer-r2", "build.json"})


def seal():
    row, files = reconstructed()
    staged(row, files)
    assert not os.path.lexists(KIT) and not os.path.lexists(SEALED)
    assert simple(Q["SEALER"])["sha256"] == Q["SEALER_SHA"]
    subprocess.run([str(Q["SEALER"]), PLAN["path"], "--plan-sha256", PLAN["sha256"],
                    "--self-sha256", Q["SEALER_SHA"]], check=True, timeout=120)
    sealed = dict(row, sealed=True, seal=simple(KIT / "deployment-seal-receipt.json"))
    members(row, sealed)
    fresh_dir(KIT / "output")
    output(True)
    return dict(sealed=publish(SEALED, {"fleet": sealed}), plan=PLAN,
                admission_issued=False, publication_authorized=False)


def current():
    row, files = reconstructed()
    staged(row, files)
    record = P["read"](simple(SEALED))
    assert set(record) == {"fleet"}
    return row, members(row, record["fleet"])


def verified(h, row, refs):
    output(False)
    acceptance, drain = simple(ACCEPTANCE), simple(DRAIN)
    body = P["read"](acceptance)
    proof = V["receipt"](acceptance, body, drain, row, refs, P["read"])
    Q["pid1"](h, proof)
    artifact = KIT / "output/jetstreamer-r2"
    assert stat.S_IMODE(artifact.lstat().st_mode) == 0o500 and 0 < artifact.stat().st_size < 100 << 20
    assert simple(artifact) == body["artifact"]
    return dict(schema="foundation-253-periodic-ready-qualified-fleet-v1", private=private,
                restored=restored, fleet=acceptance, artifact=body["artifact"], plan=PLAN, drain=drain,
                donor=C["BUILDS"]["fleet"], roster_release=C["RELEASE"], controls=C["QUAL"],
                prepared=PREPARED, sealed=simple(SEALED), source_policy=POLICY, native_registry=refs[P["REGISTRY"]],
                actual_metadata_test=P["PREFIX"] + P["REAL"], status_checked=False,
                remote_mutations=False, publication_authorized=False, status_delete_authorized=False)


def options(report, completion):
    flags = ["--completed-report", report["path"], report["sha256"]]
    if completion:
        flags += ["--completion253", S["hex_id"](completion, 64)]
    for name, value in zip(C["A"]["KEYS"], Q["ACTIVE"], strict=True):
        flags += ["--" + name.replace("_", "-"), value]
    return ["/usr/bin/python3", "-IB", str(KIT / "admit.py"), *flags,
            "--deployment-plan", PLAN["path"], PLAN["sha256"]]


def fleet(h, report, completion):
    row, refs = current()
    assert simple(report["path"]) == report
    assert all(not os.path.lexists(p) for p in (ACCEPTANCE, DRAIN, FINAL, KIT / "admission.json", KIT / "launch.json"))
    output(True)
    binding = P["activation"](completion)
    # The sealed admitter independently enforces the report deadline, full
    # owner census, SMT exclusions and the cycle-lock recheck immediately.
    subprocess.run(options(report, completion), check=True)
    launch = simple(KIT / "launch.json")
    launched = P["read"](launch)
    iid = launched["owner"]["InvocationID"]
    V["owner"](launched, iid)
    cursor = Q["wait"](h, UNIT, iid, P["DURATION"])
    output(False)
    build = simple(KIT / "output/build.json")
    raw = P["read"](build)
    assert raw["invocation_id"] == iid and raw["admission"] == launched["admission"] == simple(KIT / "admission.json")
    doc = P["read"](raw["admission"])
    assert doc["completed_report"] == report and doc["control_pair"]["activation"] == binding
    assert raw["artifact"] == simple(KIT / "output/jetstreamer-r2")
    body = S["accept"]("fleet", raw, refs["sources.json"], launch, build, cursor)
    assert current() == (row, refs)
    V["admission"](doc, row, refs, P["read"])
    V["fields"](row, body, refs, P["read"])
    drain = publish(DRAIN, dict(unit=UNIT, invocation_id=iid, launch=launch, build=build, pid1_success=cursor,
                                physically_drained=True, publication_authorized=False))
    expected = pin(ACCEPTANCE, S["digest"](body))
    V["receipt"](expected, body, drain, row, refs, P["read"])
    assert publish(ACCEPTANCE, body) == expected
    return finish(h)


def finish(h):
    record = verified(h, *current())
    if not os.path.lexists(FINAL):
        publish(FINAL, record)
    ref = simple(FINAL)
    assert P["read"](ref) == record
    return dict(qualification=ref, **record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "seal", "fleet", "finish"))
    parser.add_argument("--completed-report", nargs=2, metavar=("REPORT", "SHA256"))
    parser.add_argument("--completion253", metavar="SHA256")
    args = parser.parse_args()
    assert __debug__ and os.geteuid() == 0
    if args.phase != "fleet":
        assert args.completion253 is args.completed_report is None
    if args.phase == "prepare":
        return prepare()
    if args.phase == "seal":
        return seal()
    assert simple(Q["COMMON"])["sha256"] == Q["COMMON_SHA"]
    h = runpy.run_path(str(Q["COMMON"]))
    if args.phase == "finish":
        return finish(h)
    assert args.completed_report
    return fleet(h, pin(*args.completed_report), args.completion253)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
