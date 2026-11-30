"""Prepare the sealed gate and guard build for the interval ending at 73,300,335."""
import argparse
import ast
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tomllib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff169_after_73293577 as h
from following_prepare import git, need, read, reference, seal

REV = "9fea8009ed81c3d93202c35964702d8c51332999"
SOURCE = h.INPUT/"source-native"
OLD_REV = "d8cdf86fb41240819a66fe0e1b8efe3c0205a839"
OLD_SETTINGS = "3cacfd3b295c5a7373368a72361e72b314244249c02706e6b5b9b5efddf79740"
OLD_OPERATOR = h.PREV/"native-build-operator-v2"
OLD_BUILD = h.PREV/"native-build-v2/COMPLETED.json"
OLD_SEAL = "2d2435fb1a8096eae21c73007c885743320e52ae3406d0fae3dc3232e04e6ad4"
INPUT_SEAL = "3268727c59cd9ed0344b460a1d947cede6c4a310ef1baaf5b4af10409dedb4e9"
PAIR = "e0830f65b3277a895ffa630c6ec8b486e7b0677fa187f397e3df9b11a7d02213"
CUSTODY = "bcd20c83b88116a9c69df80a2910e103014fc3792043a9a5b49b2d40fba69fde"
NEXT = "epoch169_from_73293577"
PRIOR = "epoch169_from_73286733"
GATE = "scripts/horizon_epoch166_bounded_reproduction/gate.rs"
INDEXES = "scripts/horizon_epoch166_bounded_reproduction/held_indexes.rs"
GUARD = "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs"
WORK = h.ROOT/"native-build-v1"
OP = h.ROOT/"native-build-operator-v1"
SETTINGS = h.INPUT/"NATIVE_SOURCE_FIXTURE.json"


def enabled(expr, flags):
    def evaluate(node):
        if isinstance(node, ast.Name):
            return node.id in flags
        values = [evaluate(i) for i in node.args]
        return {"any":any, "all":all, "neg":lambda value:len(value)==1 and not value[0]}[node.func.id](values)
    return evaluate(ast.parse(expr.replace("not(","neg(").strip(),mode="eval").body)


def check_routes(gate, old, pair):
    def routes(source):
        expr = r"#\[cfg\(([^]]+?)\)\]\s*mod route \{(.*?)^\}"
        return [(cfg,body) for cfg,body in re.findall(expr,source,re.M|re.S) if "const EPOCH: u64 = 169;" in body]
    old_routes = routes(old)
    new_routes = routes(gate)
    flags = ["epoch169_following_hourly", *["epoch169_from_"+str(n) for n in (73252243,73259077,73265924,73272879,73279774,73286733)], NEXT]
    error, = re.findall(r'#\[cfg\(([^]]+?)\)\]\s*compile_error!\("select the epoch 169 route from 73293577 only with its base hourly route"\)',gate,re.S)
    counts = {"retained":0, "new":0, "conflicts":0}
    archive = Path(pair["bootstrap"]["name"]).name
    for mask in itertools.product((False, True),repeat=len(flags)):
        chosen = {flag for flag, on in zip(flags, mask) if on}
        valid = [body for cfg,body in new_routes if enabled(cfg,chosen)]
        if NEXT not in chosen:
            need(valid == [body for cfg,body in old_routes if enabled(cfg,chosen)] and not enabled(error,chosen), "existing gate changed")
            counts["retained"] += 1
        elif chosen == {flags[0],NEXT}:
            need(len(valid)==1 and archive in valid[0] and "73_300_335" in valid[0] and not enabled(error,chosen), "wrong next gate")
            counts["new"] += 1
        else:
            need(enabled(error,chosen), "accepted conflicting cfgs")
            counts["conflicts"] += 1
    need(counts == dict(retained=128,new=1,conflicts=127), "incomplete configuration check")
    return counts


def source_plan():
    old_evidence = read(reference(OLD_BUILD))
    need(old_evidence["settings"]["sha256"] == OLD_SETTINGS, "different qualified predecessor build")
    old = read(old_evidence["settings"])
    build = read(old_evidence["build"])
    previous = old["next_native_build"]
    need(build["plan"]==old_evidence["settings"] and build["compiled_inputs"]==previous["source_hashes"]
         and build["commands"]==previous["command_argv"] and build["source_revision"]==old["source_revision"]==OLD_REV,
         "previous build lacks the actual flag, test and dependency record")
    git(SOURCE,"merge-base","--is-ancestor",REV,"origin/account-updates")
    changed = {GATE,INDEXES,GUARD}
    hashes = {}
    for name, old_digest in previous["source_hashes"].items():
        content = (SOURCE/name).read_bytes()
        need(content==git(SOURCE,"show",REV+":"+name),"different checked out "+name)
        hashes[name]=sha256(content).hexdigest()
        need((hashes[name]!=old_digest)==(name in changed),"unexpected compiled change "+name)
    pair = read(dict(path=str(h.INPUT/"CHECKPOINT_PAIR.json"),sha256=PAIR))
    need((pair["first"],pair["last"])==(h.FIRST,h.LAST) and pair["positions"]==6758,"different interval")
    static = check_routes((SOURCE/GATE).read_text(),git(SOURCE,"show",OLD_REV+":"+GATE).decode(),pair)
    index = (SOURCE/INDEXES).read_text()
    guard = (SOURCE/GUARD).read_text()
    feature = "epoch169-from-73293577"
    unit = "horizon-qualify-169-from-73293577-20261129-v1.service"
    need(f'#[cfg({NEXT})]\nconst FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-from-73293577-held-index-fixture.service";' in index
         and all(NEXT in cfg for cfg in re.findall(r'#\[cfg\(([^]]+)\)\]\s*(?:mod held_indexes|let _indexes = held_indexes::open|if env::args_os\(\).len\(\) == 2)',(SOURCE/GATE).read_text()))
         and f'if plan.unit == "{unit}" {{\n        return cfg!(feature = "{feature}");' in guard
         and f'"/home/sol/.jetstreamer-private/{h.ROOT.name}",\n            "{h.ROOT}/guard-receipts",\n            9_605_558_988_436,\n            (4u64 << 30) + (64u64 << 20),' in guard
         and tomllib.loads((SOURCE/GUARD).with_name("Cargo.toml").read_text())["features"][feature] == ["root-budget-fd"],
         "different held indexes or scoped native guard")
    commands = [[arg.replace(old["source_checkout"],str(SOURCE)).replace(PRIOR,NEXT).replace("epoch169-from-73286733",feature)
                 for arg in row] for row in previous["command_argv"]]
    need(len(commands)==6 and sum(NEXT in cmd for cmd in commands)==2 and sum(f'feature="{feature}"' in cmd for cmd in commands)==2,
         "expected gate and guard in test and release configurations")
    return dict(source_revision=REV, source_checkout=str(SOURCE), prior_completion=reference(OLD_BUILD),
                input_operator=dict(path=str(h.OP/"deployment-seal-receipt.json"),sha256=INPUT_SEAL),
                checkpoint_pair=dict(path=str(h.INPUT/"CHECKPOINT_PAIR.json"),sha256=PAIR),
                configuration_cases=static,next_native_build=dict(previous,source_hashes=hashes,command_argv=commands),
                native_build_started=False)


def construct():
    plan=source_plan()
    stage=runpy.run_path(str(h.OP/"stage.py"))
    pair,custody,witness,_=stage["inputs"]()
    need(stage["package"](h.OP)==plan["input_operator"] and reference(h.INPUT/"PREDECESSOR_CUSTODY.json")["sha256"]==CUSTODY,
         "different input package or custody")
    phases={}
    for name in ("fixture","terminal","bootstrap"):
        pin=reference(h.INPUT/(name.upper()+"_READ_COMPLETE.json"))
        need(stage["confirm"](name,read(pin)["intent"],pair,witness)==pin,"different completed "+name)
        phases[name]=pin["sha256"]
    old_seal=h.package(dict(path=str(OLD_OPERATOR/"deployment-seal-receipt.json"),sha256=OLD_SEAL))
    need(len(old_seal["members"])==1 and old_seal["members"][0]["name"]=="native.py","wrong previous build operator")
    original=Path(OLD_OPERATOR/"native.py").read_text()
    body=h.json_bytes(plan)
    setting=dict(path=str(SETTINGS),sha256=sha256(body).hexdigest())
    # Replace only the route-specific assignments in the accepted operator.
    values={"BASE":f"Path({str(h.ROOT)!r})","OP":"BASE/'native-build-operator-v1'","WORK":"BASE/'native-build-v1'",
            "PRIVATE":f"Path({str(h.INPUT)!r})","SOURCE":f"Path({str(SOURCE)!r})","PLAN":repr(setting),
            "INPUT_SHA":repr(INPUT_SEAL),"NATIVE_REV":repr(REV),"UNIT_PREFIX":repr("horizon-169-from-73293577-native-"),
            "PHASES":repr(phases)}
    code = operator_source(original, values).replace("73,286,733.","73,293,577.")
    return plan,body,setting,code


def operator_source(original, values):
    values = dict(values)
    lines=original.splitlines(keepends=True)
    for node in reversed(ast.parse(original).body):
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in values:
            key=node.targets[0].id
            lines[node.lineno-1:node.end_lineno]=[key+" = "+values.pop(key)+"\n"]
    need(not values,"missing native build assignments")
    code="".join(lines)
    compile(code,"native.py","exec")
    return code


def install():
    plan,body,setting,code=construct()
    return install_native(h.ROOT, WORK, OP, SETTINGS, plan, body, setting, code)


def install_native(base, work, operator, settings, plan, body, setting, code, *, version=1):
    h.persist(settings,body,0o400)
    need(reference(settings)==setting,"different native build settings")
    stage=base/f"native-build-source-v{version}"
    for directory in (stage,work,work/"out"):
        directory.mkdir(mode=0o700,exist_ok=True)
        st=directory.lstat()
        need(directory.resolve(strict=True)==directory and st.st_uid==0 and not st.st_mode & 0o077,"unsafe build directory")
    src=stage/"native.py"
    h.persist(src,code.encode(),0o400)
    package=seal(operator,{"native.py":(src,0o444)},base/f"NATIVE_BUILD_OPERATOR_V{version}_PLAN.json")
    check=json.loads(subprocess.check_output([sys.executable,"-IB",str(operator/"native.py"),"check"],text=True))
    need(check["source_plan"]==setting and check["source_revision"]==plan["source_revision"] and check["operator"]==package,"wrong sealed native operator")
    return dict(operator=package,settings=setting,profile=plan["next_native_build"]["charge"],next=[sys.executable,"-IB",str(operator/"native.py"),"run"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("check","inputs","seal"))
    mode=p.parse_args().command
    need(os.geteuid()==0 and __debug__,"use the privileged receipt reader")
    os.umask(0o077)
    data=source_plan() if mode=="check" else install() if mode=="seal" else construct()[0]
    print(json.dumps(data,sort_keys=True))

