"""Prepare a reviewable source overlay from the preceding accepted stage."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy

N=runpy.run_path(str(Path(__file__).with_name("namespace.py")))
P=N["P"]; ROOT=N["ROOT"]; HERE=P["HERE"]; V=P["BASE"]
SCRIPTS=HERE.parent.relative_to(ROOT)
OLD=SCRIPTS/"epoch227_98249569_retained"; NEW=SCRIPTS/"epoch227_98257605_retained"
NATIVE=Path("tools/singleton211-launch/src/native262/foundation_roster")
COLLECTOR=Path("tools/horizon266-overlap-compare/src")
FLEET=Path("jetstreamer-r2/src/fleet/checkpoint227.rs")
GUARD=V/"horizon227-checkpoint-98257605-retained-guard-build-dec12-v1"
STATE=V/"horizon227-checkpoint-98257605-retained-production-v1"
FIXTURE=V/"horizon227-checkpoint-98257605-retained-startup-fixture-v1"
RAW_FIT=V/"horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py"
RAW_SHA="e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8"
read,ref=P["checked"],P["reference"]

def once(text,original,new):
    assert text.count(original)==1,original
    return text.replace(original,new)

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def translate(text,pins):
    """Replace simultaneously, so predecessor evidence never turns into successor evidence."""
    tokens = [re.escape(item) for item in sorted(pins,key=len,reverse=True)]
    # Skip whole opaque IDs and hash strings unless they are explicitly rebound.
    pattern = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{32,}(?![A-Za-z0-9])|" + "|".join(tokens))
    return pattern.sub(lambda match:pins.get(match.group(),match.group()),text)

def collect_inputs(args):
    checked=lambda path,sha: read(dict(path=str(path),sha256=sha),path)
    d=checked(P["KIT"]/"verified-drain.json",args.namespace);s=read(d["scope"],P["KIT"]/"scope.json")
    preceding=P["semantics"]()
    assert d["schema"]=="foundation-227-98257605-retained-namespace-drain-v1"
    assert re.fullmatch("[0-9a-f]{32}",d["invocation"]) and d["pid1_success_cursor"]
    assert d["producer_drained"] is d["guard_drained"] is d["compiled_root_absent"] is d["bootstrap_copy_completed_before_denial"] is True
    assert d["worker_started"] is d["bank_witness"] is d["production_admitted"] is d["publication_authorized"] is False
    assert d["kernel_worker_execve_errno"]=="EACCES"
    assert d["parent_verified_drain"]==s["source"]["parent_verified_drain"]
    parent=read(d["parent_verified_drain"],P["PARENT"]/"verified-drain.json")
    assert d["worker"]==s["worker"] and d["node"]==s["node"]
    assert d["node"]["sha256"]==parent["parent"]["sha256"] and d["worker"]["sha256"]==parent["worker"]["sha256"]
    assert ref(d["node"]["path"])==d["node"] and ref(d["worker"]["path"])==d["worker"]
    assert s["semantic_contract"]=={k:preceding[k] for k in ("range","required_strict_overlap","observed_retained_checkpoints","cursor_lineage")}
    gr=checked(GUARD/"accepted-build.json",args.guard)
    assert gr["schema"]=="foundation-227-98257605-guard-build-accepted-v1" and gr["guard"]==ref(GUARD/"output/guard")
    assert gr["cgroup_drained"] is gr["tests_passed"] is True and gr["pid1_success_cursor"]
    assert read(gr["verified_drain"],GUARD/"verified-drain.json")["pid1_success"]==gr["pid1_success_cursor"]
    assert ref(RAW_FIT)["sha256"]==RAW_SHA
    return d,s,gr,preceding

def bindings(d,s,gr,src,ns_sha,guard_sha):
    p=src["evidence"]
    old=json.loads((ROOT/OLD/"source-preparation.json").read_bytes())
    e=dict(checkpoint_names=s["checkpoint_names"],held_bootstrap_custody=old["evidence"]["held_bootstrap_custody"],
        predecessor_manifest=p["manifest"],predecessor_profile=p["profile"],predecessor_launch=p["launch"],predecessor_terminal=p["terminal"],
        predecessor_full_poh_completion=p["poh"],predecessor_full_poh_drain=p["poh_drain"],earlier_strict24300_result=p["strict_result"],
        earlier_strict24300_completion=p["strict"],earlier_strict24300_drain=p["strict_drain"])
    source=src|dict(schema="foundation-epoch227-98257605-retained-source-preparation-v1",evidence=e)
    prior_poh=read(p["poh_drain"],p["poh_drain"]["path"])
    previous=read(p["terminal"],p["terminal"]["path"])
    transformation={
        "98249569":"98257605","98241655":"98249569","98_249_569":"98_257_605","98_241_655":"98_249_569",
        "32214":"40250","30300":"37800","1914":"2450","24300":"32214","22800":"30300","1500":"1914","15869":"24300",
        "32,214":"40,250","30,300":"37,800","24,300":"32,214","22,800":"30,300",
        "32_214":"40_250","30_300":"37_800","1_914":"2_450","24_300":"32_214","22_800":"30_300","1_500":"1_914","15_869":"24_300",
        "112_184_207_586":"112_208_418_753","112184207586":"112208418753",
        "retained-workerless-dec11-v2":"retained-workerless-dec12-v1","retained-guard-build-dec11-v2":"retained-guard-build-dec12-v1",
        "horizon227-98249569-parent-build-dec11-v2/controls/fit.py":str(RAW_FIT.relative_to(V)),
        "66f0a62c3313def70084243f61e61f14c4992291e48d97edaa3a31a714734b4e":RAW_SHA,
        "horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json":str(Path(s["source"]["native_release"]["path"]).relative_to(V)),
        "009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386":s["source"]["native_release"]["sha256"],
        "b81ac07c4dfe1f2821c5b392b618fbf43aaee452409a9778e643172f4b5d6b3d":hashlib.sha256(encode(source)).hexdigest(),
        "e29f929a19b0c7e8724839e67914fc0b41375c0389a22d50bbb4d51cff1e8ab7":ns_sha,
        "c7f5cdddd4e549a3a91cff8107e0308f80f1fb5039934ed2cf007c8f8b6f23ed":d["scope"]["sha256"],
        "8fd6da78672141909e86622883e32f0f":d["invocation"],
        "74e1f776264fcb0d08ffd928b44d14e1eb0c5c1d454fb097751093be3aba37e4":d["node"]["sha256"],
        "a546add6fc856fa1c5a17da4a58330c379833b2222327bb42fa3b3d7c6a675e7":d["worker"]["sha256"],
        "7e210577cd12a762937039ca3c8a4915a28b4d97479b98d52a7b4b7b25453665":guard_sha,
        "49f0e24418a2da9663f721de5e3cee779dd10ea0daf1c32a5e3cbc1868266382":gr["guard"]["sha256"],
        "8823bfac02e0f53682310b55fceaebf2ad125d13f1d74d16424f514410d7bba8":p["poh"]["sha256"],
        "0a00ff16c4c93f35ec5d249fc787ff6791709e2fcfdf755618947acfe9dd39ef":p["poh_drain"]["sha256"],
        "a399d73cc64ab5b2f4f89d5719e3ed5ec64a48131178b608fba5f11f233bf71e":p["launch"]["sha256"],
        "3b17d0055c3a4a0e8841da097e0957b5":prior_poh["boot_id"],
        "a4071d4c9d0a4058909efd97c773ad4c":previous["invocation_id"],
        "14ea65bf4c382d0358f27a07ee6a3311201543ba39153beebd2144275b41ab39":p["terminal"]["sha256"],
        "d04ad8697da95f00ed928f72ee185d807e5414806b78c6beccd019577c2db831":previous["private_output"]["sha256"],
        "782c62721edd9ef5deba039a6e1a4078b3dac15a309f014a4c144ef4ae695ac4":p["manifest"]["sha256"],
        "a173037bc4d846d488482ee6b8318e48":prior_poh["verifier_invocation"],
        "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7":previous["terminal_blockhash"],
        "3BPcKjXbmZPqUN7F9kd8htd27XwxYZJmGena9mFU2nPT":"AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW",
        "BGVNXimwHteg8gfuhQmLK3nDcx3364kpkEV2tTKYDnds":"F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs",
        "'98233224','98241655'":"'98233224','98241655','98249569'",
        '"98233224", "98241655"':'"98233224", "98241655", "98249569"',
        "98_233_224, 98_241_655]":"98_233_224, 98_241_655, 98_249_569]",
    }
    return source,transformation

def startup_source(d,s,source,mapping):
    files={}
    for name in ("contract.py","startup-controller.py","fixture_support.py","prepare_startup.py","epoch227_split_startup.py","epoch227_checkpoint_startup.py"):
        text=(ROOT/OLD/name).read_text()
        if name in ("epoch227_checkpoint_startup.py","epoch227_split_startup.py"):
            # Shared helper includes historical paths; add this route without remapping historical keys.
            text=text.replace('"retained-98249569": 16 << 30,','"retained-98249569": 16 << 30,\n    "retained-98257605": 16 << 30,')
            text=text.replace('"retained-98249569"):','"retained-98249569", "retained-98257605"):')
            pattern="            'horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service',"
            text=text.replace(pattern,pattern+"\n"+pattern.replace("98249569","98257605"))
        else:
            text=translate(text,mapping)
        if name=="contract.py":
            text=once(text,"producer_cpus=list(range(28,36)),guard_cpus=[36],controller_cpus=[37]",
                      "producer_cpus=[16,17,18,19,28,29,30,31],guard_cpus=[26],controller_cpus=[27]")
        if name=="startup-controller.py":
            text=once(text,"FIXTURE_CPUS = {28, 36}","FIXTURE_CPUS = {28, 26}")
            text=text.replace("AllowedCPUs=36","AllowedCPUs=26").replace("CPUAffinity=36","CPUAffinity=26")
        if name=="prepare_startup.py":
            text=once(text,"=={28,36}","=={28,26}")
            # These dependencies live beside the accepted raw fitter.
            assert "helpers={'auxiliary.py'" in text
        files[NEW/name]=text.encode()
    files[NEW/"method-donor.json"]=(ROOT/OLD/"method-donor.json").read_bytes()
    files[NEW/"source-preparation.json"]=encode(source)
    for n,doc in (("namespace-drain.json",d),("namespace-scope.json",s)):
        files[NEW/n]=encode(doc)
    return files

def receipt(digest,path):
    return read(dict(path=str(path),sha256=digest),path)

def production_inputs(profile_sha,fixture_sha,d,gr):
    profile=receipt(profile_sha,STATE/"profile.json")
    fixture=receipt(fixture_sha,FIXTURE/"startup-fixture.json")
    assert profile["startup_fixture"]["sha256"]==fixture_sha
    assert profile["node"]==d["node"] and profile["worker"]==d["worker"] and profile["guard"]==gr["guard"]
    assert fixture["guard"]==gr["guard"] and fixture["fixture_drained"] is fixture["original_run_root_reusable"] is True
    assert fixture["actual_historical_worker_started"] is False and fixture["readonly_input_count"]==7 and fixture["producer_pid1_success_cursor"]
    assert (profile["terminal_slot"],profile["output_positions"],profile["finalized_blocks"],profile["skips"])==(98257605,40250,37800,2450)
    assert profile["publication_authorized"] is False and profile["predecessor_poh_drain"]==P["semantics"]()["evidence"]["poh_drain"]
    assert profile["producer_cpus"]==[16,17,18,19,28,29,30,31] and profile["guard_cpus"]==[26] and profile["controller_cpus"]==[27]
    return profile

def duplicate(text,begin,end,transform):
    start=text.index(begin)
    stop=text.index(end,start)+len(end)
    section=text[start:stop]
    return text[:stop]+transform(section)+text[stop:]

def python_placement(text):
    # Only emitted new-epoch operators consume this map. The original source and
    # every old native route keep their previous CPU ownership.
    return translate(text, {
        "set(range(28,38))": "set(range(16,20))|set(range(26,32))",
        "list(range(28,36))": "[16,17,18,19,28,29,30,31]",
        "28-37": "16-19,26-31", "28-35": "16-19,28-31",
        "28-36": "16-19,26,28-31",
        "[36]": "[26]", "[37]":"[27]", "{37}":"{27}", "{28,29,37}":"{28,29,27}",
        "AllowedCPUs=36":"AllowedCPUs=26", "CPUAffinity=36":"CPUAffinity=26",
        "AllowedCPUs=37":"AllowedCPUs=27", "CPUAffinity=37":"CPUAffinity=27",
        "'37'":"'27'", "'36'":"'26'", "'101'":"'91'", "{28,29}, 37":"{28,29}, 27",
        "admin_cpu=37":"admin_cpu=27", "['admin_cpu']==37":"['admin_cpu']==27",
    })

def native_placement(text):
    # Split only the CPU-specific arms shared by the old and new release.
    shared="[RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&self.unit)"
    for before,after in [
        ('"28-35"','"16-19,28-31"'),
        ('("28-37", "28-37,92-101")','("16-19,26-31", "16-19,26-31,80-83,90-95")'),
        ('36','26'),('("37", "37,101")','("27", "27,91")'),
    ]:
        old=re.compile(r"if "+re.escape(shared)+r"(\s*\{\s*)"+re.escape(before)+r"(\s*\})")
        text,n=old.subn(lambda m:"if self.unit == RETAINED_98257605.unit { "+after+" } else if self.unit == RETAINED_98249569.unit"+m[1]+before+m[2],text)
        assert n==1,before
    return text

def native_module_placement(text):
    text=translate(text,{
        "(28..36).collect::<Vec<u64>>()":"[16,17,18,19,28,29,30,31]",
        '"guard_cpus"] == json!([36])':'"guard_cpus"] == json!([26])',
        '"controller_cpus"] == json!([37])':'"controller_cpus"] == json!([27])',
        '"guard_cpus":[36]':'"guard_cpus":[26]', '"controller_cpus":[37]':'"controller_cpus":[27]',
        'route.producer_cpus(), "28-35"':'route.producer_cpus(), "16-19,28-31"',
        'route.guard_cpu(), 36':'route.guard_cpu(), 26',
        'route.controller_cpu(), ("37", "37,101")':'route.controller_cpu(), ("27", "27,91")',
        'route.cpu_group(), ("28-37", "28-37,92-101")':'route.cpu_group(), ("16-19,26-31", "16-19,26-31,80-83,90-95")',
    })
    return text

def replay_sources(mapping):
    files={}
    for name in ("launch.py","prepare_launch.py","test_launch.py"):
        files[NEW/name]=python_placement(translate((ROOT/OLD/name).read_text(),mapping)).encode()
    rel=NATIVE/"checkpoint227.rs";t=(ROOT/rel).read_text()
    t=once(t,"pub(super) mod retained98249569;","pub(super) mod retained98249569;\npub(super) mod retained98257605;")
    t=duplicate(t,"pub const RETAINED_98249569: Scope","\n};",lambda part:"\n\n"+translate(part,mapping))
    t=t.replace("self.unit == RETAINED_98249569.unit","[RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&self.unit)")
    t=t.replace("RETAINED_98249569.unit].contains","RETAINED_98249569.unit, RETAINED_98257605.unit].contains")
    t=once(t,"    &RETAINED_98249569,\n","    &RETAINED_98249569,\n    &RETAINED_98257605,\n")
    begin=t.index("let profile_sha = if route.unit == RETAINED_98249569.unit")
    end=t.index("} else if ",begin)
    old=t[begin:end];t=t[:begin]+translate(old,mapping)+"} else "+old.removeprefix("let profile_sha = ")+t[end:]
    old="let predecessor = if route.unit == RETAINED_98249569.unit {\n        retained98249569::check_profile(&profile, &capability, &fixture, &launch)?"
    t=once(t,old,translate(old,mapping)+"\n    } else "+old.removeprefix("let predecessor = "))
    files[rel]=native_placement(t).encode()
    rel=NATIVE.with_suffix(".rs");t=(ROOT/rel).read_text()
    begin="if route.unit == checkpoint227::RETAINED_98249569.unit {\n                        checkpoint227::retained98249569::require_predecessor(&mut native, &inputs)?;"
    t=once(t,begin,translate(begin,mapping)+"\n                    } else "+begin)
    files[rel]=t.encode()
    rel=NATIVE/"checkpoint227/retained98249569.rs";t=translate((ROOT/rel).read_text(),mapping)
    # Previous placement is 28–37, independently of the candidate.
    for a,b in [("RETAINED_98249569.guard_cpu(), 10","RETAINED_98249569.guard_cpu(), 36"),('RETAINED_98249569.controller_cpu(), ("8", "8,72")','RETAINED_98249569.controller_cpu(), ("37", "37,101")'),("RETAINED_98249569.tmpfs_bytes(), 112 << 30","RETAINED_98249569.tmpfs_bytes(), 128 << 30"),("RETAINED_98249569.producer_memory(), 148 << 30","RETAINED_98249569.producer_memory(), 176 << 30")]:
        t=once(t,a,b)
    files[rel.with_name("retained98257605.rs")]=native_module_placement(t).encode()
    t=(ROOT/FLEET).read_text();t=duplicate(t,"    #[test]\n    fn retained_98249569_progress","\n    }",lambda part:"\n"+translate(part,mapping))
    files[FLEET]=t.encode()
    return files

def verify_sources(mapping,source):
    files={}
    files[NEW/"compiler_fit.py"]=once((HERE/"compiler_fit.py").read_text(),"ACTUAL_227_LAUNCH_DIGEST_BOUND_BY_RENDERER",mapping["961eb5bc2d92e4a3dde3d320447e37aa249ee2102882b4b3d7b8aaff77cd9b58"]).encode()
    for name in ("verify_private.py","prepare_verification.py","install_verification.py","test_verification.py"):
        files[NEW/name]=python_placement(translate((ROOT/OLD/name).read_text(),mapping)).encode()
    rel=COLLECTOR/"checkpoint227_overlap/retained98249569.rs"
    t=translate((ROOT/rel).read_text(),mapping)
    t=t.replace("RETAINED_98249569.launch_sha",'"'+source["evidence"]["predecessor_launch"]["sha256"]+'"')
    t=t.replace("RETAINED_98249569.accounts_hash",'"'+source["observed_retained_checkpoints"]["98249569"]["accounts_hash"]+'"')
    t=once(t,"observed.len() == 5","observed.len() == expected.len() + 1")
    t=t.replace("all_four_prior_checkpoints","all_five_prior_checkpoints")
    t=t.replace(".len(),\n            5",".len(),\n            6")
    files[rel.with_name("retained98257605.rs")]=t.encode()
    files[NEW/"prepare_verification.py"]=files[NEW/"prepare_verification.py"].replace(b"all_four_prior_checkpoints",b"all_five_prior_checkpoints")
    rel=Path("jetstreamer-node/src/epoch227_checkpoint/retained_98257605-checkpoints.json")
    files[rel]=encode(source["observed_retained_checkpoints"])
    rel=COLLECTOR/"checkpoint227_overlap.rs";t=(ROOT/rel).read_text()
    old="mod retained98249569;\npub(super) use retained98249569::compare as compare_98249569;"
    files[rel]=once(t,old,old+"\n"+translate(old,mapping)).encode()
    rel=COLLECTOR/"main.rs";t=(ROOT/rel).read_text()
    t=duplicate(t,'        [command, plan, digest] if command == "compare-227-98249569-retained-overlap"', "\n        }",lambda part:"\n"+translate(part,mapping))
    files[rel]=t.encode()
    rel=NATIVE/"verification_handoff.rs";t=(ROOT/rel).read_text()
    start=t.index("    Scope {");end=t.index('    Scope {\n        state: "horizon231-',start)
    assert t[start:end].count("    Scope {")==2
    t=t[:end]+translate(t[start:end],mapping).replace('("37", "37,101")', '("27", "27,91")')+t[end:]
    t=once(t,'"horizon227-checkpoint-98249569-retained-production-v1"].contains','"horizon227-checkpoint-98249569-retained-production-v1", "horizon227-checkpoint-98257605-retained-production-v1"].contains')
    t=once(t,'self.state != "horizon227-98249569-private-overlap-v1"','!["horizon227-98249569-private-overlap-v1","horizon227-98257605-private-overlap-v1"].contains(&self.state)')
    t=duplicate(t,"    #[test]\n    fn retained227_98249569_verification","\n    }",lambda part:"\n"+translate(part,mapping).replace('("37", "37,101")','("27", "27,91")').replace('replace("98257605", "98249569")','replace("98257605", "98257604")'))
    files[rel]=t.encode()
    return files

def launch_inputs(launch_sha,profile_sha):
    lr=dict(path=str(STATE/"launch.json"),sha256=launch_sha);l=read(lr,lr["path"])
    assert l["schema"]=="foundation-epoch227-checkpoint-98257605-launch-v1" and l["unit"]=="horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service"
    assert l["profile"]==dict(path=str(STATE/"profile.json"),sha256=profile_sha) and l["publication_authorized"] is False
    profile=read(l["profile"],STATE/"profile.json")
    assert l["executable"]==profile["node"] and l["argv"]==profile["argv"]
    gp=read(l["guard_plan"],STATE/"guard-plan.json")
    sample=read(l["active_guard"],STATE/"active-guard.json")
    assert gp["unit"]==l["unit"] and gp["invocation_id"]==l["invocation_id"]
    assert sample["producer_invocation_id"]==l["invocation_id"] and sample["producer"]["pid"]==l["main_pid"]
    assert sample["plan_sha256"]==l["guard_plan"]["sha256"] and sample["guard_sha256"]==profile["guard"]["sha256"]
    assert sample["workers"] and sample["trip_reason"] is None and sample["producer_stop_enabled"] is True
    ctrl=read(l["controller_launch"],STATE/"controller-launch.json")["owner"]
    assert ctrl["ControlGroup"]=="/system.slice/qa-227-checkpoint-98257605-retained-controller-v1.service"
    assert ctrl["AllowedCPUs"]=="27" and ctrl["MemorySwapMax"]=="0" and int(ctrl["MemoryMax"])==512<<20
    for iid in (l["invocation_id"],ctrl["InvocationID"]):assert re.fullmatch("[a-f0-9]{32}",iid)
    return {"d5adf5a7ad5343d680a435057bb8096a":l["invocation_id"],"2580f48d7bcd40d19d21a33a72d6f8dc":ctrl["InvocationID"],
            "961eb5bc2d92e4a3dde3d320447e37aa249ee2102882b4b3d7b8aaff77cd9b58":launch_sha}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["startup","replay","verification"])
    for key in ("revision","namespace","guard"):parser.add_argument("--"+key,required=True)
    for key in ("profile","fixture","launch"):parser.add_argument("--"+key)
    parser.add_argument("--stage",required=True,type=Path)
    a=parser.parse_args();assert __debug__
    N["check_revision"](a.revision)
    d,s,g,src=collect_inputs(a)
    source,mapping=bindings(d,s,g,src,a.namespace,a.guard)
    if a.phase=="startup":
        files=startup_source(d,s,source,mapping)
    else:
        assert a.profile and a.fixture
        production_inputs(a.profile,a.fixture,d,g)
        mapping.update({"578c09181694c727a0de1064c09f7f30a504046b34f26984ce3f81e021c2ed63":a.profile,
                        "49cc01a5c06422a22e788e5b1adba3afd8dc7e8904a22082d9c34662d30af2b8":a.fixture})
        if a.phase=="replay":files=replay_sources(mapping)
        else:
            assert a.launch;mapping.update(launch_inputs(a.launch,a.profile));files=verify_sources(mapping,source)
    assert a.stage.is_absolute() and not a.stage.exists() and not a.stage.is_relative_to(ROOT)
    a.stage.mkdir(mode=0o700)
    members={}
    for name,raw in files.items():
        assert not name.is_absolute() and ".." not in name.parts
        if name.suffix==".py":compile(raw,str(name),"exec")
        p=a.stage/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        members[str(name)]=N["put"](p,raw)
    print(json.dumps(N["data"](a.stage/"overlay.json",dict(phase=a.phase,base=a.revision,namespace=a.namespace,guard=a.guard,profile=a.profile,startup_fixture=a.fixture,
            producer_launch=a.launch,members=members,publication_authorized=False))))
if __name__=="__main__":main()
