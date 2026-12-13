"""Render the inert-only run package from a genuine accepted guard. No admission or quote."""
from pathlib import Path
import argparse
import ast
import json
import os
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
C = runpy.run_path(str(HERE/"contract.py"))
for name in ("TOOLS","ROOT","STATE","FIXTURE","INERT","PREREQS","GUARD_FILES","IMMUTABLE",
             "SEALER","SEALER_SHA","pin","bound","ref","sha","git","save","encode"):
    globals()[name] = C[name]


def confirmation(revision, ref_a):
    assert HERE == REPO/C["SOURCE"] and REPO.resolve()==REPO
    assert revision == git(REPO,"rev-parse","HEAD").decode().strip()
    assert not git(REPO,"status","--porcelain","--untracked-files=all")
    tip = git(REPO,"rev-parse","origin/account-updates").decode().strip()
    git(REPO,"merge-base","--is-ancestor",revision,tip)
    guard_revision = bound(ref_a)["source_revision"]
    git(REPO,"merge-base","--is-ancestor",guard_revision,tip)
    files = {}
    for folder,names in [(HERE,IMMUTABLE),(C["SRC"],GUARD_FILES)]:
        for name in names:
            path = folder/name
            rel = str(path.relative_to(REPO))
            raw = path.read_bytes()
            assert path.resolve()==path and raw==git(REPO,"show",revision+":"+rel)==git(REPO,"show",tip+":"+rel)
            if folder==C["SRC"]:
                assert raw==git(REPO,"show",guard_revision+":"+rel) and sha(raw)==GUARD_FILES[name]
            if name.endswith(".py"):
                ast.parse(raw)
            assert name not in files
            files[name]=raw
    confirmation = dict(schema="foundation-227-98265248-inert-publication-v1",source_revision=revision,tracked_tip=tip,
        operator_hashes={k:sha(files[k]) for k in IMMUTABLE},guard_inputs=GUARD_FILES,guard_revision=guard_revision,
        guard_acceptance=ref_a,prerequisites=PREREQS,remote_contained=True,publication_authorized=False)
    return files, confirmation


def render(revision, digest):
    assert all(not os.path.lexists(path) for path in (TOOLS,ROOT,STATE,FIXTURE))
    data=C["accepted_inputs"](digest)
    p,_,_,ref_a,guard=data
    files, publication=confirmation(revision,ref_a)
    draft=C["profile_draft"](*data)
    layout=dict(schema="foundation-epoch227-98265248-retained-layout-intent-v1",
        root=str(ROOT),inputs=draft["inputs"],initial_empty=C["INITIAL"])
    files["layout-intent.json"]=encode(layout)
    files["profile-inputs.json"]=encode(draft)
    files["capability.json"]=encode(p["expected_capability"])
    files["guard-link.json"]=encode(dict(acceptance=ref_a,guard=guard))
    files["source-publication.json"]=encode(publication)
    files["inert"]=Path(INERT["path"]).read_bytes()
    assert sha(files["inert"])==INERT["sha256"]
    files["asset-bindings.json"]=encode({k:sha(v) for k,v in files.items()})
    return files


def summary(files):
    members={k:sha(v) for k,v in files.items()}
    assert len(members)==len(GUARD_FILES)+len(IMMUTABLE)+7
    return dict(sha256=sha(encode(members)),files=members,guard=json.loads(files["guard-link.json"]),
        destination=str(TOOLS),fixture_started=False,profile_accepted=False,
        current_resource_fit_performed=False,replay_admitted=False,publication_authorized=False)


def seal(stage,files):
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not stage.is_relative_to(REPO) and not stage.is_relative_to(TOOLS)
    assert not any(os.path.lexists(path) for path in (TOOLS,ROOT,STATE,FIXTURE))
    assert ref(SEALER)==pin(SEALER,SEALER_SHA)
    stage.mkdir(mode=0o700)
    members=[]
    for name,raw in sorted(files.items()):
        assert name==Path(name).name
        item=save(stage/name,raw)
        assert item["sha256"]==sha(raw)
        members.append(dict(name=name,source=item["path"],sha256=item["sha256"],mode=0o555 if name=="inert" else 0o444))
    plan=save(stage/"deployment-plan.json",encode(dict(schema="jetstreamer-sealed-deployment-plan-v1",
              destination=str(TOOLS),members=members)))
    subprocess.run([str(SEALER),plan["path"],"--plan-sha256",plan["sha256"],"--self-sha256",SEALER_SHA],
                   check=True,timeout=120)
    receipt=ref(TOOLS/"deployment-seal-receipt.json")
    assert bound(receipt)["plan_sha256"]==plan["sha256"]
    assert {row["name"]:row["sha256"] for row in bound(receipt)["members"]}==summary(files)["files"]
    for name,raw in files.items():
        assert ref(TOOLS/name)==pin(TOOLS/name,sha(raw))
    ctl=runpy.run_path(str(TOOLS/"startup-controller.py"))
    support=runpy.run_path(str(TOOLS/"fixture_support.py"))
    assert ctl["KIT"]==ctl["DEPLOYED"]==support["ASSETS"]==TOOLS
    assert ctl["PROFILE"]==STATE and ctl["ROOT"]==support["ROOT"]==ROOT
    assert ctl["UNIT"]==support["UNIT"]==C["UNIT"] and ctl["FIXTURE_CPUS"]=={38,44}
    assert support["STATE"]==ctl["FIXTURE"]==FIXTURE
    assert support["GUARD"]+".timer"==ctl["TIMER"]
    assets,draft,_=ctl["checked_assets"](ctl["operations"](support),support)
    assert draft==json.loads(files["profile-inputs.json"])
    result=dict(summary(files),plan=plan,seal=receipt,assets=assets,controller=ref(TOOLS/"startup-controller.py"),
        report_required=True,separate_admission_required=True)
    return save(stage/"prepared.json",encode(result))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("review","seal"))
    parser.add_argument("--revision",required=True)
    parser.add_argument("--accepted-guard",required=True)
    parser.add_argument("--aggregate")
    parser.add_argument("--stage",type=Path)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0 and (args.action=="seal")==bool(args.aggregate)==bool(args.stage)
    files=render(args.revision,args.accepted_guard)
    result=summary(files)
    if args.action=="seal":
        assert args.aggregate==result["sha256"]
        result["sealed_controls"]=seal(args.stage,files)
    print(json.dumps(result,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
