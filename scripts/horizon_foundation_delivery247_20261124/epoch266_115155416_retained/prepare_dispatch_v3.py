"""Build one inert deployment plan or install its sealed V3 dispatch unit, never start it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

HERE = Path(__file__).resolve().parent
AUDIT = runpy.run_path(str(HERE / "review_dispatch_v3.py"))
A = runpy.run_path(str(HERE / "repair_dispatch_v3.py"))
COPIER = runpy.run_path(str(HERE / "prepare_verification.py"))
TESTS = runpy.run_path(str(HERE / "seal_dispatch.py"))
OLD, NEW = A["STATE"], A["REPAIR"]
UNIT, ARTIFACT = A["DISPATCH"], NEW / "verify-private.py"
PLAN = "jetstreamer-sealed-deployment-plan-v1"
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"


def digest(body):
    return hashlib.sha256(body).hexdigest()


def render(scope):
    # Start from the exact installed admin envelope rather than reconstructing
    # it from defaults. Only the actor directory and scope digest change.
    old = A["OLD"]
    assert re.fullmatch("[a-f0-9]{64}", scope)
    return COPIER["render"](scope)[old].replace(str(OLD), str(NEW)).encode()


def deployment(scope, actor, stage):
    encoded = COPIER["encoded"](scope)
    rows = {
        "verify-private.py": (actor, 0o400),
        "dispatch-scope.json": (encoded, 0o400),
        UNIT: (render(digest(encoded)), 0o444),
    }
    plan = dict(schema=PLAN, destination=str(NEW), members=[
        dict(name=name, source=str(stage / name), sha256=digest(body), mode=mode)
        for name, (body, mode) in rows.items()
    ])
    return rows, COPIER["encoded"](plan)


def verify_seal(rows, plan, seal):
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == str(NEW) and seal["plan_sha256"] == digest(plan)
    assert seal["sealer_sha256"] == SEALER
    for field in ("remote_mutations", "r2_mutations", "publication_authorized", "replay_launch_authorized"):
        assert seal[field] is False
    members = {row["name"]: row for row in seal["members"]}
    assert len(members) == len(seal["members"]) and members.keys() == rows.keys()
    for member in json.loads(plan)["members"]:
        name = member["name"]
        body, mode = rows[name]
        assert members[name] == dict(member, mode=f"{mode:04o}", bytes=len(body))


def compiler_receipts(v, h, scope, old, tip):
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    source_map = {}
    refs = {key: scope[key] for key in ("native", "fleet")}
    refs["collector"] = h["bound"](old["roster_release"])["native_builds"]["collector"]
    for label, proof in refs.items():
        build = h["bound"](proof)
        assert build["tests_passed"] is True and build["publication_authorized"] is False
        TESTS["require_tests"]("roster" if label == "native" else label, build)
        assert h["reference"](build["artifact"]["path"]) == build["artifact"]
        launch = h["bound"](build["launch"])
        unit = h["bound"](launch["admission"])["unit"]
        assert launch["owner"]["ControlGroup"] == "/system.slice/" + unit
        invocation = launch["owner"]["InvocationID"]
        assert re.fullmatch("[0-9a-f]{32}", invocation)
        if label != "collector":
            assert invocation == build["invocation_id"]
        h["drained"](unit)
        assert h["clean_success"](unit, invocation, boot) == build["pid1_success"]
        revision = build["source_revision"]
        v["git"]("merge-base", "--is-ancestor", revision, tip)
        assert build["source_hashes"]
        for path, expected in build["source_hashes"].items():
            assert source_map.setdefault(path, expected) == expected, path
    # Independently compare the old and private depfile maps, real build Git
    # blobs and the final published bytes. Only this one module may relocate.
    revision = h["bound"](refs["native"])["source_revision"]
    review = AUDIT["review"](Path(v["REPO"]), revision, tip, refs)
    assert review["private"]["relocated"] == A["MODULE"]
    assert review["private"]["published"] == A["PRIVATE_MODULE"]
    assert review["private"]["sha256"] == A["QUALIFIED_SHA"]
    return {"builds": refs, "compiled_paths": len(source_map), "tip": tip, "review": review}


def preparation(v, h, args):
    A["unused"](h)
    A["drained"](h)
    git = v["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    actor = git("show", f"{tip}:{A['SOURCE']}")
    for name in ("prepare_dispatch_v3.py", "repair_dispatch_v3.py", "review_dispatch_v3.py", "prepare_verification.py", "seal_dispatch.py"):
        path = str(Path(A["SOURCE"]).with_name(name))
        assert (HERE / name).read_bytes() == git("show", f"{tip}:{path}"), path
    scope = dict(schema="foundation-epoch266-115155416-dispatch-repair-v3",
                 actor=A["ref"](ARTIFACT, digest(actor)),
                 worker_scope=h["reference"](OLD / "dispatch-scope.json"),
                 failed_invocation=A["FAILED"], handback_unit=UNIT, collection_unit=A["COLLECTION"],
                 verifier_unit=A["UNIT"], verifier_cpus=[56, 57], publication_authorized=False,
                 terminal=h["reference"](A["RUNTIME"] / "terminal.json"),
                 native=A["ref"](*args.native), fleet=A["ref"](*args.fleet))
    for label in ("native", "fleet"):
        path = Path(scope[label]["path"])
        assert path.is_absolute() and path.name == "accepted-build.json"
        assert re.fullmatch("[a-f0-9]{64}", scope[label]["sha256"])
    revision = h["bound"](scope["native"])["source_revision"]
    assert re.fullmatch("[a-f0-9]{40}", revision)
    scope["registry"] = A["registry_at"](git, revision, tip)
    _, old, closed = A["qualify"](v, h, scope)
    proof = compiler_receipts(v, h, scope, old, tip)
    assert v["drained_inputs"]() == closed
    assert v["plan"]()["reader"] == old["reader"]
    assert git("rev-parse", "origin/account-updates").decode().strip() == tip
    return *deployment(scope, actor, args.stage), proof


def manager(h, scope_sha):
    fields = ("LoadState,FragmentPath,ActiveState,Job,MainPID,ControlPID,ControlGroup,ExecStart,"
              "Type,User,TasksMax,KillMode,Restart,PrivateNetwork,NoNewPrivileges,"
              "AllowedCPUs,MemoryMax,MemorySwapMax,RuntimeMaxUSec,UMask,DropInPaths")
    props = h["props"](UNIT, fields)
    A["checked_unit_link"](UNIT, NEW, props["FragmentPath"], h["reference"](NEW / UNIT)["sha256"])
    validate_properties(props, scope_sha, h["EMPTY"])
    return props


def validate_properties(props, scope_sha, empty):
    expected = dict(empty, LoadState="loaded", Type="exec", TasksMax="64", KillMode="control-group",
                    Restart="no", PrivateNetwork="yes", NoNewPrivileges="yes", AllowedCPUs="63",
                    MemoryMax=str(1 << 30), MemorySwapMax="0", UMask="0077",
                    DropInPaths="")
    assert all(props[k] == val for k, val in expected.items()), props
    assert props["RuntimeMaxUSec"] in ("3min", "180s", "180000000")
    assert props["User"] in ("", "0", "root")
    wanted = f"argv[]=/usr/bin/python3 -IB {ARTIFACT} dispatch {scope_sha} ;"
    assert props["ExecStart"].count("argv[]=") == 1
    assert props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + wanted)


def install(v, h, stage, rows, plan, proof):
    info = NEW.lstat()
    assert NEW.resolve() == NEW and stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o222 and info.st_uid == 0
    assert set(p.name for p in NEW.iterdir()) == set(rows) | {"SHA256SUMS", "deployment-seal-receipt.json"}
    seal = h["reference"](NEW / "deployment-seal-receipt.json")
    verify_seal(rows, plan, h["bound"](seal))
    assert h["reference"](stage / "deployment-plan.json")["sha256"] == digest(plan)
    for name, (body, mode) in rows.items():
        assert h["reference"](NEW / name)["sha256"] == digest(body)
        assert stat.S_IMODE((NEW / name).stat().st_mode) == mode
    scope = h["reference"](NEW / "dispatch-scope.json")
    with h["cycle_lock"]():
        A["unused"](h)
        A["drained"](h)
        assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == proof["tip"]
        h["drained"](UNIT)
        target = Path("/run/systemd/system", UNIT)
        # This operation only adds a separate V3 unit. It never replaces a file,
        # restarts the V1 dispatcher, resets its failed state, or starts a service.
        if target.is_symlink():
            A["checked_unit_link"](UNIT, NEW, str(target), digest(rows[UNIT][0]))
        else:
            assert not target.exists()
            assert h["props"](UNIT, "LoadState")["LoadState"] == "not-found"
            target.symlink_to(NEW / UNIT)
        A["checked_unit_link"](UNIT, NEW, str(target), digest(rows[UNIT][0]))
        subprocess.run(["systemctl", "daemon-reload"], timeout=60, check=True)
        properties = manager(h, scope["sha256"])
        A["drained"](h)
        A["unused"](h)
        installation = h["publish"](NEW / "installation.json", dict(
            unit=h["reference"](NEW / UNIT), scope=scope, seal=seal,
            properties=properties, provenance=proof, failure=h["reference"](OLD / f"dispatch-{A['FAILED']}.json"),
            admission_issued=False, publication_authorized=False))
    return {"installation": installation, "dispatch_started": False,
            "command": ["sudo", "-n", "systemctl", "start", UNIT]}


def main():
    if not __debug__ or os.geteuid():
        raise SystemExit("root and Python assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "install"))
    for flag in ("native", "fleet"):
        parser.add_argument("--" + flag, nargs=2, required=True, metavar=("ACCEPTANCE", "SHA256"))
    parser.add_argument("--stage", type=Path, required=True)
    args = parser.parse_args()
    assert args.stage.is_absolute() and args.stage.resolve() == args.stage
    v = A["original"]()
    h = v["helper"]()
    rows, plan, proof = preparation(v, h, args)
    if args.action == "prepare":
        assert not NEW.exists() and not NEW.is_symlink()
        args.stage.mkdir(mode=0o700)
        for name, (body, mode) in rows.items():
            COPIER["create"](args.stage / name, body, mode)
        subprocess.run(["systemd-analyze", "verify", str(args.stage / UNIT)], check=True,
                       timeout=30, env=dict(os.environ, SYSTEMD_UNIT_PATH=f"{args.stage}:/usr/lib/systemd/system"))
        path = args.stage / "deployment-plan.json"
        COPIER["create"](path, plan, 0o400)
        result = dict(plan=h["reference"](path), deployments=0, started=False, provenance=proof)
    else:
        result = install(v, h, args.stage, rows, plan, proof)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
