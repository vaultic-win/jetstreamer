"""Prepare epoch 162's fifth hourly replay using the fourth interval's 54 GiB operator."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from second_interval import bind, digest, exact, load, need, reference, seal
from third_inputs import PRIVATE, RT, local_bootstrap, validate_previous, validate_source
from third_interval import successor_profile

OLD = RT / "epoch162-fourth-replay-20261128-v1"
OLD_PACKAGE = OLD / "operator-54-v1"
OLD_INTERFACE = OLD / "INTERFACE_54.json"
OLD_INTERFACE_SHA = "d0aeddbde2ebef0a6a015dfd06e8917c0842cd7701f1b559fdb3887acd88d396"
OLD_IID = "51a6bb9ffc6940d691d01dfce97aff7a"
BASE = RT / "epoch162-fifth-replay-20261128-v1"
PACKAGE = BASE / "operator-54-v1"
UNIT = "horizon-qualify-162-fifth-replay-20261128-v1.service"
ALIAS = "/run/horizon-162-fifth-replay-v1"
FIELD = "current_private162_fifth_hourly"
INPUT = PRIVATE / "epoch162-fifth-local-20261128.kTUr9j9t"
PAIR = INPUT / "CHECKPOINT_PAIR.json"
PAIR_SHA = "d8ef4cffae3242e43f5046e38d8d05c11e948a5fcafbcca2d7c7c2dc7e75b1e8"
RESIDENT_SHA = "5c6c3149323c3521fd23014822c94c9d3d1141a1fc3a1b605682baad9086cb2b"
WITNESS = INPUT / "bank/TERMINAL_BANK_WITNESS.json"
PREPARATION = BASE / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
NAMES = BASE / "checkpoints.txt"
SLOTS = (70_011_988, 70_019_040)
GENERATIONS = (1634787215818603, 1634787217054710)
SIZES = (1_796_040_910, 1_800_139_250)


def checked_inputs(preparation_sha):
    prep = load(PREPARATION, preparation_sha)
    pair = load(PAIR, PAIR_SHA)
    info = load(OLD_INTERFACE, OLD_INTERFACE_SHA)
    old = bind(info["scope"])
    initial = bind(pair["prior_native_bank"])
    end = bind(prep["terminal_bank"])
    pins = [pair["bootstrap"], pair["terminal"]]
    names = [Path(pin["name"]).name for pin in pins]
    need(prep["source_pair"] == reference(PAIR) and prep["predecessor_interface"] == reference(OLD_INTERFACE)
         and info["provider"] == reference(OLD_PACKAGE/"deployment-seal-receipt.json")
         and (pair["first"], pair["last"], pair["positions"]) == (SLOTS[0]+1, SLOTS[1], SLOTS[1]-SLOTS[0])
         and pair["previous_scope"] == info["scope"] and pair["prior_native_bank"] == old["terminal"]["terminal_witness"]
         and prep["terminal_bank"] == reference(WITNESS) and prep["predecessor_invocation"] == pair["fourth_iid"] == OLD_IID
         and prep["checkpoint_names"] == reference(NAMES) and NAMES.read_bytes() == ("\n".join(names)+"\n").encode()
         and prep["production_admitted"] is False, "different checkpoint preparation")
    for values in zip(pins, [initial, end], SLOTS, GENERATIONS, SIZES, names):
        validate_source(*values)
    snap, custody = local_bootstrap(pins[0], initial, inputs=INPUT, slot=SLOTS[0], generation=GENERATIONS[0], size=SIZES[0])
    need(custody == prep["bootstrap"] and end["schema"] == "horizon-162-fifth-independent-v156-bank-v1"
         and end["version"] == "1.2.0" and not end["payload_stored"] and end["reader_sha256"] == initial["reader_sha256"],
         "different local bootstrap or streamed Bank")
    for stage, path, receipt in (("bootstrap", snap, custody), ("terminal", WITNESS, prep["terminal_bank"])):
        read = bind(prep[stage+"_read"])
        native = read["pid1"]
        need(read["exit"] == 0 and read["receipt"] == receipt and read["source"] == pair[stage]
             and native["_PID"] == "1" and native["_UID"] == "0" and native["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
             and native["UNIT"].startswith("horizon-162-fifth-"+stage+"-") and bind(read["booking"])["fits"]
             and path.is_file(), "unqualified input phase "+stage)
        if stage == "terminal":
            need(native["INVOCATION_ID"] == end["invocation_id"], "different terminal reader")
    verified = load(INPUT/"RESIDENT_ORIGINALS.json", RESIDENT_SHA)
    need(verified["scope"] == info["scope"] and len(verified["originals"]) == 10, "different reusable original set")
    cover = load(INPUT/"ORIGINAL_SLOT_COVERAGE.json", "519fadde981347b9f216c3f5e8e351ccea39afd33f6524bb36461f0dedcec3f3")
    need(prep["original_slot_coverage"] == reference(INPUT/"ORIGINAL_SLOT_COVERAGE.json")
         and cover["range"] == [SLOTS[0]+1,SLOTS[1]] and cover["encoded_positions"]+cover["skip_positions"] == 7052,
         "changed per-position original index")
    for row in verified["originals"]:
        p = Path(row["source"])
        st = p.lstat()
        need(p.resolve(strict=True) == p and stat.S_ISREG(st.st_mode)
             and row["identity"] == [st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns], "changed original "+str(p))
    proof = bind(prep["guard_validation"])
    static = BASE/"static-v1"
    need(proof["seal"] == prep["native"] == reference(static/"deployment-seal-receipt.json")
         and all(proof[n] == reference(static/n) for n in ("hold","guard"))
         and bind(proof["seal"])["destination"] == str(static) and not proof["production_started"]
         and [(r["name"],r["exit"]) for r in proof["cases"]] ==
             [("exact",0),("foreign-unit",1),("previous-unit",1),("other-root",1),("oversize",1),("low-floor",1)]
         and json.loads((static/"SOURCE.json").read_bytes())["source_commit"] == prep["native_source"],
         "different native gate or guard")
    return prep, pair, info, old, initial, end, names, snap, proof


def relocate(text):
    return text.replace("162-fourth-replay-", "162-fifth-replay-").replace("hold-162-fourth", "hold-162-fifth")


def members(scope_hash, info, proof, witness):
    package = bind(info["provider"])
    need(package["destination"] == str(OLD_PACKAGE), "different fourth operator")
    files = {}
    for entry in package["members"]:
        p = OLD_PACKAGE/entry["name"]
        st = p.lstat()
        need(p.resolve(strict=True) == p and p.parent == OLD_PACKAGE and stat.S_ISREG(st.st_mode) and st.st_uid == 0
             and st.st_nlink == 1 and not st.st_mode & 0o222 and digest(p) == entry["sha256"], "changed fourth member "+p.name)
        if p.suffix != ".py":
            continue
        body = relocate(p.read_text())
        if p.name == "layout.py":
            body = exact(exact(body, info["scope"]["sha256"], scope_hash), info["guard"]["sha256"], proof["guard"]["sha256"])
        elif p.name == "launch.py":
            body = body.replace("fourth162_", "fifth162_")
            body = exact(body, 'q["fourth_162_predecessor"]', 'q["fifth_162_predecessor"]')
            body = exact(body, "different third interval custody", "different fourth interval custody")
        elif p.name == "status162.py":
            body = exact(body, "fourth162_provider.json", "fifth162_provider.json")
            body = exact(body, 'FIELD = "current_private162_fourth_hourly"', 'FIELD = "'+FIELD+'"')
            body = exact(body, 'preceding = fleet.get("current_private162_third_hourly")',
                         'preceding = fleet.get("current_private162_fourth_hourly")')
            body = exact(exact(body, "fbac5918bc594780b255eeb22ce87187", OLD_IID), "third 162 replay", "fourth 162 replay")
        elif p.name == "terminal_bank.py":
            old_bank = bind(info["scope"])["terminal"]["terminal_witness"]
            body = exact(exact(body, old_bank["path"], str(WITNESS)), old_bank["sha256"], witness["sha256"])
            body = exact(body, "TARGET = 70011988", "TARGET = 70019040")
            body = exact(body, '"--grep=historical checkpoint slot=70004937 "', 'f"--grep=historical checkpoint slot={TARGET} "')
        else:
            need(p.name == "close.py", "unknown operator "+p.name)
            body = exact(body, "(70004938,7051)", "(70011989,7052)")
            body = exact(body, 'manifest["bootstrap"]["slot"] == 70004937', 'manifest["bootstrap"]["slot"] == 70011988')
            body = exact(body, 'manifest["terminal"]["slot"] == 70011988', 'manifest["terminal"]["slot"] == 70019040')
            body = exact(body, "checkpoint slot=70011988 ", "checkpoint slot=70019040 ")
            body = body.replace("fourth interval", "fifth interval").replace("fourth manifest", "fifth manifest")
        compile(body, p.name, "exec")
        files[p.name] = body.encode()
    need(set(files) == {"layout.py","launch.py","status162.py","close.py","terminal_bank.py"}, "incomplete operator")
    return files


def predecessor(end_sha, prep, pair, info, old, initial):
    need(re.fullmatch("[a-f0-9]{64}", end_sha), "expected fourth terminal SHA-256")
    path = OLD/"split-v1/TERMINAL.json"
    end = load(path, end_sha)
    held, grant, lease = map(bind,(pair["fourth_held"], pair["fourth_grant"], prep["predecessor_lease"]))
    reader = Path(info["reader"]["path"])
    need(reader == OLD_PACKAGE/"status162.py" and reference(reader) == info["reader"], "changed fourth terminal reader")
    status = runpy.run_path(str(reader))
    native = status["native_end"](status["api"](), held)
    need(end["pid1"] == native and end["held"] == grant["held"] == pair["fourth_held"] and end["grant"] == pair["fourth_grant"]
         and held["producer_invocation_id"] == grant["iid"] == OLD_IID
         and held["producer_unit"] == info["unit"] and not end["canonical_writes"]
         and end["complete_epoch"] is False and end["resource_credit_bytes"] == 0
         and old["last_slot"] == SLOTS[0] and old["first_slot"] == 70_004_938
         and grant["profile"] == lease["profile"] == prep["profile"], "different fourth owner or allocation")
    validate_previous(end, initial, SLOTS[0])
    image = Path(end["image_path"])
    st = image.lstat()
    manifest = end["archive"]["typed_manifest"]
    need(image == PRIVATE/OLD.name/"mutable.ext4" and image.resolve(strict=True) == image and stat.S_ISREG(st.st_mode)
         and st.st_uid == 0 and not st.st_mode & 0o222 and st.st_nlink == 1
         and end["image"] == held["mounts"]["image"] == [st.st_dev,st.st_ino,st.st_size]
         and st.st_size == grant["profile"]["home_image"] == 3 << 30 and 0 < end["archive"]["bytes"] < st.st_size
         and manifest["output_slot_start"] == old["first_slot"] and manifest["output_slot_count"] == old["position_count"]
         and manifest["worker_executable_sha256"] == old["capped_worker"]["sha256"], "changed retained fourth image")
    return reference(path)


def prepare(preparation_sha, revision=None, end_sha=None):
    prep, pair, info, old, initial, end, names, snap, proof = checked_inputs(preparation_sha)
    programs = members("0"*64, info, proof, prep["terminal_bank"])
    layout = {"__name__":"fixture"}
    bank = {"__name__":"fixture"}
    exec(compile(programs["layout.py"], "layout.py", "exec"),layout)
    exec(compile(programs["terminal_bank.py"], "terminal_bank.py", "exec"),bank)
    fixture = bank["fixture"]()
    need(layout["profile"](36) == prep["profile"] and layout["PKG"] == PACKAGE and layout["HANDOFF"] == BASE/"SCOPE_54.json"
         and layout["UNIT"] == bank["UNIT"] == UNIT and bank["TARGET"] == SLOTS[-1] and fixture["negative"] == 7,
         "different compact geometry or terminal fixture")
    result = dict(first_slot=SLOTS[0]+1,last_slot=SLOTS[1],positions=SLOTS[1]-SLOTS[0],members=sorted(programs),
                  terminal_fixture=fixture,preparation=reference(PREPARATION),predecessor_invocation=OLD_IID)
    if revision is None:
        return result
    previous_ref = predecessor(end_sha, prep, pair, info, old, initial)
    checkout = HERE.parents[1]
    git = ["/usr/bin/git","-c","safe.directory="+str(checkout),"-C",str(checkout)]
    for commit in (revision, prep["native_source"]):
        need(re.fullmatch("[a-f0-9]{40}",commit), "expected full commit")
        subprocess.run([*git,"merge-base","--is-ancestor",commit,"origin/account-updates"],check=True)
    sources = {}
    for filename in ("fifth_interval.py","third_inputs.py","third_interval.py","second_interval.py"):
        path = HERE/filename
        relative = str(path.relative_to(checkout))
        need(subprocess.check_output([*git,"show",revision+":"+relative]) == path.read_bytes(), "unpublished "+relative)
        sources[relative] = digest(path)
    need(os.geteuid()==0 and BASE.resolve(strict=True)==BASE and BASE.stat().st_uid==0
         and BASE.stat().st_dev==PRIVATE.stat().st_dev and not BASE.stat().st_mode & 0o077, "unsafe control root")
    profile = successor_profile(old,names,snap,proof,SLOTS,OLD,BASE,ALIAS,NAMES,"hold-162-fifth",relocate)
    keep = ("capped_worker","node","producer_ram","guard_ram","producer_cpu_micros","guard_cpu_micros","tmpfs_bytes",
            "control_bytes","mutable_image_bytes","unreleased_predecessor","postguard_predecessor","kernel_qualification")
    packet = dict({k:old[k] for k in keep},schema="horizon-private-162-fifth-native-contract-v1",source_commit=revision,
        first_slot=SLOTS[0]+1,last_slot=SLOTS[1],position_count=SLOTS[1]-SLOTS[0],profile=profile,
        bootstrap=dict(verified_local_custody=prep["bootstrap"],witness=pair["prior_native_bank"],bank_hash=initial["bank"]["bank_hash"],
                       account_hash=initial["accounts_hash"],archive_sha256=initial["raw_archive_readback"]["sha256"],generation=GENERATIONS[0]),
        terminal=dict(terminal_witness=prep["terminal_bank"],bank_hash=end["bank"]["bank_hash"],accounts_hash=end["accounts_hash"],generation=GENERATIONS[1]),
        previous=previous_ref,previous_interface=reference(OLD_INTERFACE),checkpoint_names=reference(NAMES),
        first_hourly_gate=proof["hold"],first_hourly_guard=proof["guard"],gate_deployment=proof["seal"],guard_deployment=proof["seal"],
        native_guard_validation=prep["guard_validation"],input_pair=reference(PAIR),input_verifications=[prep["bootstrap_read"],prep["terminal_read"]],
        preparation=reference(PREPARATION),canonical_publication_authorized=False)
    save = runpy.run_path(str(OLD_PACKAGE/"layout.py"))["save"]
    scope = save(BASE/"SCOPE_54.json",packet,0o400)
    staging = BASE/"operator-54-source"
    staging.mkdir(mode=0o700,exist_ok=True)
    need(staging.resolve(strict=True)==staging and staging.stat().st_uid==0 and not staging.stat().st_mode & 0o077, "unsafe staging")
    files = {}
    for name, contents in members(scope["sha256"],info,proof,prep["terminal_bank"]).items():
        save(staging/name,contents)
        files[name] = (staging/name, 0o444)
    origin = staging/"ORIGIN.json"
    save(origin,dict(revision=revision,sources=sources,scope=scope,previous=previous_ref,previous_operator=info["provider"],
                     preparation=reference(PREPARATION),native=proof["seal"]))
    files[origin.name] = (origin,0o444)
    package = seal(files,PACKAGE,save,plan_root=BASE)
    sealed = runpy.run_path(str(PACKAGE/"layout.py"))
    need(sealed["scope"]()==packet and sealed["sources"]()==profile["readonly_projections"], "different sealed route")
    result["interface"] = save(BASE/"INTERFACE_54.json",dict(provider=package,scope=scope,reader=reference(PACKAGE/"status162.py"),
        unit=UNIT,field=FIELD,first_slot=SLOTS[0]+1,last_slot=SLOTS[1],previous=previous_ref,kernel_qualification=old["kernel_qualification"],
        gate=proof["hold"],guard=proof["guard"],guard_validation=prep["guard_validation"],bootstrap=packet["bootstrap"],terminal=packet["terminal"]),0o400)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preparation_sha256")
    parser.add_argument("--prepare",metavar="PUBLISHED_COMMIT")
    parser.add_argument("--previous-terminal-sha256")
    args = parser.parse_args()
    if bool(args.prepare) != bool(args.previous_terminal_sha256):
        parser.error("--prepare requires --previous-terminal-sha256")
    print(json.dumps(prepare(args.preparation_sha256,args.prepare,args.previous_terminal_sha256),sort_keys=True))
