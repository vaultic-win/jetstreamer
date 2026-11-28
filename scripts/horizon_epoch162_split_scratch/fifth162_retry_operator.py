"""Prepare a distinct private fifth-interval attempt from the sealed checkpoint and unreleased gate."""
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth_interval as first
from second_interval import bind, digest, reference, seal
from fifth_interval import exact, need
from projection_seed import repair_layout

OLD, NEW = first.BASE, first.BASE.with_name("epoch162-fifth-replay-20261128-v2")
PKG = NEW/"operator-54-v1"
UNIT = first.UNIT.replace("-v1.", "-v2.")
FIELD = "current_private162_fifth_retry"
OLD_IF = dict(path=str(OLD/"INTERFACE_54.json"), sha256="6966f8cecd99d9724ea9f4bfa882aa1e3cb9113475f50b154b8f8e8961ad0dcc")
OLD_IID = "01b0845871f3451e9e1fbda6bd9c16a3"
def previous(name, sha):
    return dict(path=str(OLD/"split-v1"/(name+".json")), sha256=sha)
CLOSED = previous("TERMINAL","850687910c2a8a4e401aca03a9e6693e63bd87569f5a46b226db405bbaeb1b10")
HELD = previous("HELD_OWNER","6750597545fe133763f862b13407a5c7ccce0ba437e286e1133b10a3327d855c")
PRESTART = previous("PRESTART","68d5808b50550a7b1c55d039f96d4bc75e99f7437740d1726293b1b8e223ebe6")
LEASE = previous("LEASE","4ff708cca9272911d074744d4fa2e79e5c4042960929ee3b71908b1223f2106c")
PLAN = previous("GUARD_PLAN","9ee3dd5c832da1d40e8790df17a9ea1a08d23ed58b892e4033bcfc5d453a448f")
SAMPLES = ("6bc138cf49cc24a2ae6089ba60c1dfd9dbbd8d4537422dbe41299f7391a68d59",
           "15668e17d0b95b4560222110eaa77161bc3f9672301a958042c4b05b4b0f91d1",
           "8a13dde69273aa67f4ee7e13a5fd9cf24208c56c534f7f0780146966da62460b",
           "87984beb7f9763cb552f559a4e038b7889fbfa134a6b715df38a43ae6fb6a345",
           "1b858554cb27f57a1b7d92cfd0887c642adfa0190cc644106404224a1fa28b59",
           "fd9b420152ea488b5b5aa8b8819d803682776468b5e7a9c1ccf90f30b1b87aef")


def relocate(text):
    return text.replace("162-fifth-replay-20261128-v1","162-fifth-replay-20261128-v2").replace(first.ALIAS,first.ALIAS.replace("-v1","-v2"))


def closure():
    info = bind(OLD_IF)
    module = runpy.run_path(info["reader"]["path"])
    l = module["api"]()
    held, term, lease, pre, plan = map(bind,(HELD,CLOSED,LEASE,PRESTART,PLAN))
    intent = bind(held["intent"])
    need(term["disposition"] == "closed-before-release" and term["held"] == HELD
         and not any(term[k] for k in ("private_checkpoint_matched","complete_epoch","canonical_writes","resource_credit_bytes"))
         and intent["lease"] == LEASE and intent["prestart"] == lease["prestart"] == PRESTART
         and plan["invocation_id"] == held["producer_invocation_id"] == OLD_IID and held["guard_plan"] == PLAN
         and held["producer_unit"] == plan["unit"] == first.UNIT and plan["receipt_directory"] == str(l.GUARDS)
         and term["pid1"] == module["native_end"](l,held) and pre["fits"] and pre["home_margin"] == 0
         and pre["guard_floor"] == plan["minimum_free_bytes"] and pre["donor"] == lease["donor"]
         and pre["startup_drawdown_bytes"] == 20_011_974_656
         and pre["drawdown_evidence"]["sha256"] == "cb92e5a9b96960d0e2a98a7f2d9ce75d5ad221b84c4549955eea4ce05a0b87ab",
         "different failed fifth producer or prestart")
    for unit in (l.UNIT,l.TIMER,l.TIMER.replace(".timer",".service")):
        props = l.manager(unit)
        need(props["ActiveState"] in ("failed","inactive") and props.get("MainPID","0") == props.get("ControlPID","0") == "0"
             and not props.get("Job") and not props.get("ControlGroup"), "old fifth still booked")
    need(not any(os.path.lexists(p) for p in (l.ALLOW,l.CGROUP,l.DATA/"GRANT.json",l.DATA/"POST_GUARD.json",l.DATA/"POST_GUARD_OBSERVED.json"))
         and not subprocess.check_output(["/usr/sbin/losetup","-j",str(l.IMAGE)]), "unreleased fifth was reused")
    image = l.IMAGE.lstat()
    need(l.IMAGE.resolve(strict=True) == l.IMAGE and term["image_path"] == str(l.IMAGE) and stat.S_ISREG(image.st_mode)
         and image.st_uid == 0 and image.st_nlink == 1 and not image.st_mode&0o222
         and term["image"] == held["mounts"]["image"] == [image.st_dev,image.st_ino,image.st_size]
         and image.st_size == 3<<30 and image.st_blocks*512 == 1_761_280, "changed closed fifth image")
    refs = sorted((reference(p) for p in l.GUARDS.glob("sample-*.json")),key=lambda r:bind(r)["recorded_unix_seconds"])
    need(tuple(r["sha256"] for r in refs) == SAMPLES and refs[0] == held["first_guard"],"changed six original guard samples")
    for ref in refs:
        r = bind(ref)
        need(r["plan"] == PLAN["path"] and r["plan_sha256"] == PLAN["sha256"] and r["guard_sha256"] == info["guard"]["sha256"]
             and r["minimum_free_bytes"] == pre["guard_floor"] <= r["available_bytes"] and r["producer_invocation_id"] == OLD_IID
             and r["producer"]["pid"] == held["producer_pid"] and r["root_physical_observation"]["conservative_physical_bytes"] >= image.st_blocks*512
             and not any(r[k] for k in ("workers","trip_reason","worker_observation_error","root_physical_observation_error")),
             "different failed fifth guard")
    joint = pre["whole_roster"]["fifth162_simultaneous_runways"]
    bound_mass = pre["guard_floor"] + joint["total"] + pre["startup_drawdown_bytes"] - image.st_blocks*512
    miss = bound_mass-bind(refs[-1])["available_bytes"]
    need(miss == 1_622_654_976, "different last-sample bound")
    return dict(terminal=CLOSED,held=HELD,lease=LEASE,plan=PLAN,prestart=PRESTART,samples=refs,
                previous=info["previous"],prior_interface=OLD_IF,invocation=OLD_IID,image=term["image"],image_path=str(l.IMAGE),
                physically_allocated=image.st_blocks*512,last_sample_counterfactual_shortfall=miss,
                negative_postguard_quote_retained=False,resource_credit_bytes=0)


def change_launcher(text):
    # Preserve every returned quote, including the actual negative margins, before validation.
    text = exact(text, '    validate_quote(q, phase, held, ref)', '''    if phase == "postguard":
        l.save(l.DATA / "POST_GUARD_OBSERVED.json", q)
    validate_quote(q, phase, held, ref)''')
    return exact(text,'        l.save(l.DATA / "POST_GUARD_OBSERVED.json", post)\n','')


def make_members(info, scope, native):
    pkg = bind(info["provider"])
    need(pkg["destination"] == str(first.PACKAGE), "different fifth operator")
    out = {}
    for member in pkg["members"]:
        name=member["name"]
        if not name.endswith(".py"):
            continue
        path = first.PACKAGE/name
        need(path.resolve(strict=True) == path and digest(path) == member["sha256"], "changed fifth member")
        text = relocate(path.read_text())
        if name == "layout.py":
            text = repair_layout(text)
            text = exact(exact(text,info["scope"]["sha256"],scope["sha256"]),info["guard"]["sha256"],native["guard"]["sha256"])
        if name in ("launch.py","status162.py"):
            text = text.replace("fifth162_","fifth162_retry_")
        if name == "launch.py":
            text = change_launcher(text)
        if name == "status162.py":
            text = exact(text,'FIELD = "current_private162_fifth_hourly"','FIELD = "'+FIELD+'"')
            anchor = '    l.bound(l.scope()["previous"])'
            text = exact(text,anchor,anchor+'''
    closed = l.bound(l.scope()["failed_fifth_terminal"])
    previous_fifth = fleet.get("current_private162_fifth_hourly")
    l.need(previous_fifth and previous_fifth["phase"] == "terminal"
           and previous_fifth["producer_invocation_id"] == "01b0845871f3451e9e1fbda6bd9c16a3"
           and previous_fifth["held_owner"] == closed["held"] and previous_fifth["terminal"] == closed["pid1"]
           and closed["disposition"] == "closed-before-release", "unclosed fifth predecessor")''')
        compile(text,name,"exec");out[name]=text.encode()
    need(set(out) == {"layout.py","launch.py","status162.py","terminal_bank.py","close.py"}, "missing operator")
    return out


def prepare(proof,revision):
    old=bind(OLD_IF)
    original=bind(old["scope"])
    history=closure()
    validated=bind(proof)
    need(proof["path"] == str(NEW/"static-proof-v1/NATIVE_GUARD_VALIDATED.json") and not validated["production_started"]
         and [c["exit"] for c in validated["cases"]] == [0,1,1,1,1,1]
         and validated["seal"] == reference(NEW/"static-v1/deployment-seal-receipt.json"), "unqualified retry native executables")
    git = ["/usr/bin/git","-c","safe.directory="+str(HERE.parents[1]),"-C",str(HERE.parents[1])]
    subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"],check=True)
    for name in ("fifth162_retry_operator.py","projection_seed.py","layout.py","fifth_interval.py"):
        path=HERE/name
        need(subprocess.check_output([*git,"show",revision+":"+str(path.relative_to(HERE.parents[1]))]) == path.read_bytes(),
             "unpublished retry source "+name)
    first.checked_inputs(original["preparation"]["sha256"])
    members = json.loads(relocate(json.dumps(original["profile"])))
    old_rows=original["profile"]["readonly_projections"]
    for row,old_row in zip(members["readonly_projections"],old_rows,strict=True):
        if old_row["source"] == old["gate"]["path"]:
            row.update(source=validated["hold"]["path"],sha256=validated["hold"]["sha256"])
        elif old_row["source"] != str(OLD/"barrier"):
            row["source"] = old_row["source"]
    scope = dict(original, schema="horizon-private-162-fifth-retry-v1",source_commit=revision,profile=members,
                 failed_fifth_terminal=CLOSED,first_hourly_gate=validated["hold"],first_hourly_guard=validated["guard"],
                 gate_deployment=validated["seal"],guard_deployment=validated["seal"],native_guard_validation=proof)
    l = runpy.run_path(str(first.PACKAGE/"layout.py"));save=l["save"]
    history_ref=save(NEW/"FAILED_FIFTH_CLOSURE.json",history,0o400); scope["failed_fifth"]=history_ref
    sr=save(NEW/"SCOPE_54.json",scope,0o400)
    folder=NEW/"operator-source"; folder.mkdir(mode=0o700,exist_ok=True)
    need(folder.resolve(strict=True)==folder and folder.stat().st_uid==0 and not folder.stat().st_mode&0o077,"untrusted operator stage")
    blobs = make_members(old,sr,validated)
    staged = {"__name__":"retry_layout"}
    exec(compile(blobs["layout.py"],"layout.py","exec"),staged)
    retry_plan = staged["guard_plan"]("1"*32,l["MIN_FLOOR"])
    native_plan = json.loads((NEW/"static-proof-v1/exact.json").read_bytes())
    need(staged["UNIT"] == retry_plan["unit"] == native_plan["unit"] == UNIT
         and staged["TIMER"] == UNIT.replace("horizon-qualify-","horizon-guard-").replace(".service",".timer")
         and staged["GROUP"] == "/system.slice/"+UNIT and staged["CGROUP"] == Path("/sys/fs/cgroup"+staged["GROUP"])
         and staged["RUN"] == Path(retry_plan["worker_root"]) == first.PRIVATE/NEW.name
         and staged["GUARDS"] == Path(retry_plan["receipt_directory"]) == NEW/"guard-receipts"
         and staged["GATE"] == Path(validated["hold"]["path"]) and staged["GUARD"] == Path(validated["guard"]["path"])
         and retry_plan == native_plan and "--unit="+UNIT in staged["producer_argv"](36,scope,members["readonly_projections"]),
         "derived unit, timer, charged image, native plan or systemd invocation belongs to another attempt")
    blobs["ORIGIN.json"] = (json.dumps(dict(source=revision,scope=sr,native=proof,predecessor=OLD_IF,closure=history_ref),
                                       sort_keys=True,indent=2)+'\n').encode()
    for name,body in blobs.items():save(folder/name,body)
    operator = seal({name:(folder/name,0o444) for name in blobs},PKG,save,plan_root=NEW)
    layout = runpy.run_path(str(PKG/"layout.py"))
    need(layout["UNIT"] == UNIT and layout["BASE"] == NEW and layout["profile"](36) == l["profile"](36)
         and layout["sources"]() == members["readonly_projections"],"unqualified retry geometry or sources")
    return save(NEW/"INTERFACE_54.json",dict(old,scope=sr,reader=reference(PKG/"status162.py"),provider=operator,
                unit=UNIT,field=FIELD,failed_fifth_terminal=CLOSED,failed_fifth=history_ref,old_interface=OLD_IF,
                gate=validated["hold"],guard=validated["guard"],guard_validation=proof),0o400)
