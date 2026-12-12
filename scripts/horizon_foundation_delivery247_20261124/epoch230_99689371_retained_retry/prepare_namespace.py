"""Seal the exact measured source, plan and workerless runner after source qualification."""
import argparse
import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = Path("/var/lib/jetstreamer")
KIT = V / "horizon230-99689371-retained-workerless-dec12-v2"
OLD = V / "horizon230-99681184-retained-workerless-dec11-v2"
BUILD = V / "horizon230-99689371-retained-source-build-dec12-v2"
FIT = V / "horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2-fixture-v1")
OLDROOT = ROOT.with_name("qualification-230-99681184-retained-v1-fixture-v2")
SEALER = V / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"


def ref(path):
    path = Path(path)
    assert path.resolve() == path and path.is_file()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read(item):
    assert ref(item["path"]) == item
    return json.loads(Path(item["path"]).read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def source(build, candidate, packet, binding):
    assert build["build_checkout_revision"] == "4ff9d75e4e691486fedec1b594c40f473f41527f"
    assert all(build[k] is True for k in ("cgroup_drained", "actual_source_validation_succeeded", "tests_passed"))
    assert build["normal_test_count"] == 6 and build["pid1_success"].startswith("s=")
    assert candidate["schema"] == "foundation-230-99689371-retained-source-candidate-v1"
    assert (candidate["full"], candidate["overlap"], candidate["new"]) == tuple(packet[k] for k in ("full","overlap","new"))
    assert [candidate[k]["positions"] for k in ("full","overlap","new")] == [23727,15540,8187]
    assert candidate["held_inputs"] == packet["input_bindings"] and len(candidate["held_inputs"]) == 4
    assert candidate["closed_predecessor"] == binding["receipts"]
    assert candidate["seam"] == binding["actual_predecessor_checkpoint"]
    assert candidate["cold"] == packet["cold"] and candidate["intermediate"] == packet["intermediate"]
    assert [candidate[k]["slot"] for k in ("cold","intermediate","seam")] == [99665644,99673304,99681184]
    assert not any(candidate[k] for k in ("fresh_gcs_metadata","replay_admitted","publication_authorized","raw_write_translation"))


def stage_plan(accept_sha, release_path, release_sha, stage):
    accept = {"path": str(BUILD / "accepted-build.json"), "sha256": accept_sha}
    assert accept_sha == "9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be"
    failure = runpy.run_path(str(HERE / "render_profile.py"))["resource_failure"]()
    build = read(accept)
    ir = build["proposal"]
    assert ir["path"] == str(BUILD / "output/source-candidate.json")
    c = read(ir)
    packet = read(c["source_inputs"])
    binder = runpy.run_path(str(HERE / "bind_closure.py"))
    assert c["source_inputs"]["sha256"] == binder["PLAN_SHA"]
    b = read(c["closure_binding"])
    source(build, c, packet, b)
    prior = read(packet["prior_prospect"])
    refs = c["closed_predecessor"]
    docs = {k: read(v) for k,v in refs.items()}
    assert binder["validate"](refs, docs, packet, prior) == c["seam"]
    p = read(packet["profile"])
    for key, suffix in (("archive",""), ("manifest",".segment.json")):
        assert c["verified_"+key] == docs["full_poh"][key]
        binder["output"](c["verified_"+key], p["archive"]+suffix)
    native_ref = dict(path=str(release_path),sha256=release_sha)
    assert native_ref == {"path": str(V/"horizon212-91671049-controls-dec12-v3-native/native-roster-release.json"), "sha256": "9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df"}
    native = read(native_ref)
    nb = read(native["build"])
    assert native["roster"] == nb["artifact"] and nb["pid1_success"].startswith("s=")
    oldref = ref(OLD / "namespace-plan.json")
    assert oldref["sha256"] == "76e07e3dce7ad45c8d13fcf024d118e68266fb8001dac087bb47e85b37a4bbfb"
    old = read(oldref)
    plan = dict(old)
    del plan["controller227"]
    cp = dict(path=str(KIT / "source-candidate.json"),sha256=ir["sha256"])
    names = dict(path=str(KIT / "epoch-hashes.txt"),sha256=ref(HERE / "epoch-hashes.txt")["sha256"])
    assert names["sha256"] == c["checkpoint_names"]["sha256"] == ref(c["checkpoint_names"]["path"])["sha256"]
    assert old["node"] == c["node"] and old["worker"] == c["worker"] and old["guard"] == p["guard"]
    def move(value):
        return value.replace(str(OLDROOT),str(ROOT)).replace("--qualification-end-slot=99681184","--qualification-end-slot=99689371").replace("slots-99665645-99681184.jet","slots-99665645-99689371.jet")
    rows = [dict(row,destination=move(row["destination"])) for row in old["bindings"]]
    assert all({k:v for k,v in row.items() if k!="destination"} == c["held_inputs"][row["kind"]] for row in rows)
    def event(launch, cursor):
        owner = read(launch)["owner"]
        return dict(unit=owner["ControlGroup"].split("/")[-1],invocation=owner["InvocationID"],cursor=cursor)
    plan.update(schema="foundation-230-99689371-retained-workerless-plan-v1",source_prospect=cp,source_candidate=ir,source_compiler_acceptance=accept,
        static_evidence=[*failure.values(),ir,accept,c["closure_binding"],c["source_inputs"],*refs.values(),oldref,native["build"],packet["bank"],packet["custody"]],
        closed_producer=dict(unit=docs["terminal"]["unit"],invocation=docs["terminal"]["invocation_id"]),
        pid1_drains=[old["pid1_drains"][0],event(refs["launch"],docs["drain"]["pid1_success_cursor"]),event(build["launch"],build["pid1_success"]),event(nb["launch"],nb["pid1_success"])],
        fit_helper=ref(FIT), native_release=native_ref, checkpoint_names=names, bindings=rows,
        argv=list(map(move,old["argv"])),environment={k:move(v) for k,v in old["environment"].items()},
        metadata_aliases=[dict(original=names,destination=str(ROOT/"metadata/epoch-hashes.txt"))])
    assert plan["fit_helper"]["sha256"] == "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8"
    assert (old["worker_cpu"], old["guard_cpu"]) == (20, 21)
    plan.update(worker_cpu=32, guard_cpu=46)
    stage.mkdir(mode=0o700, exist_ok=True)
    def write(path,data):
        if path.exists():
            assert path.read_bytes() == data and path.stat().st_uid == 0 and path.stat().st_mode & 0o222 == 0
        else:
            with path.open("xb") as f:
                os.fchmod(f.fileno(),0o400)
                f.write(data); f.flush(); os.fsync(f.fileno())
        return ref(path)
    plan_ref = write(stage/"namespace-plan.json",encode(plan))
    runner = (HERE/"fixture.py").read_text()
    assert runner.count("__SEALED_NAMESPACE_PLAN_SHA__") == 1
    write(stage/"fixture.py",runner.replace("__SEALED_NAMESPACE_PLAN_SHA__",plan_ref["sha256"]).encode())
    write(stage/"source-candidate.json",Path(ir["path"]).read_bytes())
    write(stage/"epoch-hashes.txt",(HERE/"epoch-hashes.txt").read_bytes())
    members = [dict(name=n,source=str(stage/n),sha256=ref(stage/n)["sha256"],mode=0o555 if n=="fixture.py" else 0o444) for n in ("fixture.py","source-candidate.json","namespace-plan.json","epoch-hashes.txt")]
    deployment=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(KIT),members=members)
    pref=write(stage/"deployment-plan.json",encode(deployment))
    return pref,deployment


if __name__ == "__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("accept_sha"); a.add_argument("native_release",type=Path);a.add_argument("release_sha");a.add_argument("stage",type=Path);a.add_argument("--seal",action="store_true")
    args=a.parse_args()
    assert os.geteuid()==0 and __debug__ and args.stage.resolve()==args.stage
    pref,deployment=stage_plan(args.accept_sha,args.native_release,args.release_sha,args.stage)
    if args.seal:
        digest="2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
        assert ref(SEALER)["sha256"]==digest
        if not KIT.exists():
            subprocess.run([str(SEALER),pref["path"],"--plan-sha256",pref["sha256"],"--self-sha256",digest],check=True)
        seal=json.loads((KIT/"deployment-seal-receipt.json").read_bytes())
        assert seal["plan_sha256"]==pref["sha256"] and seal["sealer_sha256"]==digest
        for row in deployment["members"]:
            path=KIT/row["name"]
            assert ref(path)["sha256"]==row["sha256"] and path.stat().st_mode&0o7777==row["mode"]
    print(json.dumps(pref))
