"""Expose the already priced E227 supervisor to the common fit, without changing any charge."""
import copy
import hashlib
import re
import runpy
import stat
from pathlib import Path

BASE=Path("/var/lib/jetstreamer")
STATE=BASE/"horizon227-checkpoint-98265248-retained-production-v7"
TOOLS=BASE/"horizon227-checkpoint-98265248-retained-launch-tools-v7"
PRODUCER="horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service"
CONTROLLER="qa-227-checkpoint-98265248-retained-controller-v7.service"
HERE=Path(__file__).resolve().parent
ORIGINAL_SHA='714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a'
CAPTURE=BASE/"horizon231-99941839-strict-controls-native-build-dec11-v1/controller227.py"
CAPTURE_SHA="4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf"
SCHEMA="foundation-epoch227-checkpoint-98265248"
ROOT="tools/singleton211-launch/src/native262/foundation_roster"
ROLE="native262::foundation_roster::checkpoint227::retained98265248_v7::tests::retained_98265248_v7_revalidates_real_profile_and_both_namespace_paths"


def pin(r,path):
    assert r==dict(path=str(path),sha256=r["sha256"])
    assert re.fullmatch("[a-f0-9]{64}",r["sha256"]) and int(r["sha256"],16)
    return r


OPERATOR=BASE/'horizon227-checkpoint-98265248-retained-controller-owner-v1'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_owner_v1/'
PLAN_DIGEST='c104bda3b3226351f7d5a387ef5d759ec4194e79134be42ca5e63eeee1f4cd63'
SEALER_DIGEST='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
GATE_DIGEST='98aedc6ab4360e68e4e05f718efa3430d2291299dd23901f5c7de6eabdd3e86b'
FILES=('account_controller.py','account_controller_previous.py','account_controller_v1.py','launch.py')


def operator_refs(reference,bound):
    assert reference==dict(path=str(TOOLS/'launch-plan.json'),sha256=PLAN_DIGEST)
    plan=bound(reference)
    def frozen(p):
        s=p.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1
        assert p.resolve(strict=True)==p and not s.st_mode&0o222
        raw=p.read_bytes()
        z=p.lstat()
        assert (s.st_dev,s.st_ino,s.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_ctime_ns)
        return dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())
    gate=TOOLS/'source_proof.py'
    assert frozen(gate)==plan['source_gate']==dict(path=str(gate),sha256=GATE_DIGEST)
    assert frozen(TOOLS/'launch.py')==plan['launcher']
    assert frozen(TOOLS/'account_controller.py')==plan['projector']
    git=runpy.run_path(str(gate))['git']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    receipt=frozen(OPERATOR/'deployment-seal-receipt.json')
    seal=bound(receipt)
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(OPERATOR) and seal['sealer_sha256']==SEALER_DIGEST
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert seal['remote_mutations'] is seal['r2_mutations'] is False
    members=seal['members']
    assert [m['name'] for m in members]==list(FILES)
    refs={}
    for m in members:
        path=OPERATOR/m['name']
        rec=frozen(path)
        assert m['mode']=='0444' and stat.S_IMODE(path.stat().st_mode)==0o444
        assert m['bytes']==path.stat().st_size and rec['sha256']==m['sha256']
        assert git('show',tip+':'+PACKAGE+m['name'])==path.read_bytes()
        refs[m['name']]=rec
    sums=OPERATOR/'SHA256SUMS'
    frozen(sums)
    index={**refs,'deployment-seal-receipt.json':receipt}
    assert sums.read_text()==''.join(index[k]['sha256']+'  '+k+'\n' for k in sorted(index))
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    return dict(operator=refs['launch.py'],projector=refs['account_controller.py'],operator_seal=receipt)


def config(census,bound,boot):
    lr=pin(census["active_diagnostic_227_registration"],STATE/"launch.json")
    launch=bound(lr)
    assert launch["unit"]==PRODUCER and launch["schema"]==SCHEMA+"-launch-v7"
    profile=pin(launch["profile"],STATE/"profile.json")
    assert launch["publication_authorized"] is False
    assert re.fullmatch("[a-f0-9]{32}",launch["invocation_id"]) and int(launch["invocation_id"],16)
    ctl=bound(pin(launch["controller_launch"],STATE/"controller-launch.json"))
    assert ctl["unit"]==CONTROLLER and ctl["plan"]==launch["launch_plan"] and ctl["publication_authorized"] is False
    plan=bound(pin(launch["launch_plan"],TOOLS/"launch-plan.json"))
    assert plan["schema"]==SCHEMA+"-first-launch-plan-v7" and plan["profile"]==profile
    assert plan["runtime_seconds"]==64800 and plan["publication_authorized"] is False
    pin(plan["launcher"],TOOLS/"launch.py")
    extra=operator_refs(launch['launch_plan'],bound)
    assert all(ctl[k]==v for k,v in extra.items())
    native=Path(plan["native_release"]["path"]).parent
    assert native.is_relative_to(BASE) and native.name.endswith('-native')
    gate=pin(plan['source_gate'],TOOLS/'source_proof.py')
    info=Path(gate['path']).lstat()
    assert info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
    assert hashlib.sha256(Path(gate['path']).read_bytes()).hexdigest()==gate['sha256']
    ref=lambda p:dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
    assert runpy.run_path(gate['path'])['controls'](launch['launch_plan'],bound,ref)==plan
    release=bound(pin(plan["native_release"],native/"native-roster-release.json"))
    accepted=bound(pin(release["build"],native/"accepted-build.json"))
    assert plan["accepted_controls"]["native"]==release["build"]
    assert plan["source_revision"]==release["source_revision"]==accepted["source_revision"]
    assert plan["roster"]==release["roster"]==accepted["artifact"]
    assert accepted["tests_passed"] is True and accepted["pid1_success"] and accepted["publication_authorized"] is False
    assert "test "+ROLE+" ... ok" in accepted["additional_exact_tests"][ROLE].splitlines()
    assert plan["control_drains"]["native"]["invocation_id"]==accepted["invocation_id"]
    overlay=plan["source_overlay"]
    hashes={k:v["compiled_sha256"] for k,v in overlay["paths"].items() if k in (ROOT+".rs",ROOT+"/checkpoint227.rs")}
    module=ROOT+"/checkpoint227/retained98265248_v7.rs"
    hashes[module]=overlay['paths'][module]['compiled_sha256']
    assert len(hashes)==3 and hashes.items()<=accepted["source_hashes"].items()
    assert all(re.fullmatch("[0-9a-f]{64}",v) for v in hashes.values())
    delivery=census["capacity"]["delivery_booking"]
    return dict(controller_unit=CONTROLLER,controller_owner=ctl["owner"],controller_start_ticks=ctl["process_start_ticks"],controller_launch=launch["controller_launch"],
        producer_unit=PRODUCER,producer_invocation=launch["invocation_id"],producer_pid=launch["main_pid"],producer_start_ticks=launch["process_start_ticks"],
        producer_launch=lr,launch_plan=launch["launch_plan"],launcher=plan["launcher"],native_release=plan["native_release"],native_acceptance=release["build"],
        roster=release["roster"],compiled_source_hashes=hashes,controller_memory_bytes=512<<20,delivery_booking=delivery,delivery_guard_memory_bytes=bound(delivery)["guard_memory_allowance"],
        argv=["/usr/bin/python3","-IB",ctl["operator"]["path"],"run",launch["launch_plan"]["sha256"]],boot_id=boot,
        interpreter=dict(path="/usr/bin/python3.14",sha256="be9a2a5eada8c89c1c399fdfb8397179e877c20d8db0739c802f726d4d0e69fd"))


def project(census,c,identity):
    row,=census["checkpoint_227_controllers"]
    assert c["controller_unit"]==row["Id"]==CONTROLLER and c["producer_unit"]==PRODUCER
    assert row["ActiveState"]=="active" and row["Job"]=="" and int(row["MainPID"])>1
    assert row["ControlGroup"]=="/system.slice/"+CONTROLLER
    assert c["controller_owner"]==identity["owner"]
    assert all(row[k]==v for k,v in identity["owner"].items())
    assert identity["process_start_ticks"]==identity["end_start_ticks"]==c["controller_start_ticks"]>0
    assert identity["cpus"]==[45] and identity["uids"]==["0"]*4
    assert identity["argv"]==c["argv"] and identity["boot_id"]==c["boot_id"]
    assert identity["interpreter"]==c["interpreter"] and identity["invocations"]==[row["InvocationID"]]
    assert identity["cgroup"]=="0::/system.slice/"+CONTROLLER+"\n"
    assert row["MemorySwapMax"]=="0" and row["AllowedCPUs"]=="45"
    assert int(row["MemoryMax"])==census["capacity"]["checkpoint_227_controller_memory_bytes"]==512<<20
    assert census["active_diagnostic_227_registration"]==c["producer_launch"]
    producer=census["owners"][PRODUCER]
    assert producer["systemd"]["InvocationID"]==c["producer_invocation"]
    assert producer["systemd"]["MainPID"]==str(c["producer_pid"])
    assert producer["systemd"]["AllowedCPUs"]=="38-41" and producer["systemd"]["MemoryMax"]==str(208<<30)
    assert producer["process_start_ticks"]==c["producer_start_ticks"] and CONTROLLER not in census["owners"]
    result=copy.deepcopy(census)
    result["owners"][CONTROLLER]=dict(systemd=copy.deepcopy(row),process_start_ticks=identity["process_start_ticks"])
    return result


def projected(census):
    assert __debug__
    rows=census['checkpoint_227_controllers']
    assert len(rows)<=1
    if rows and rows[0]['Id']!='qa-227-checkpoint-98265248-retained-controller-v7.service':
        original=HERE/'account_controller_previous.py'
        info=original.lstat()
        assert original.resolve()==original and stat.S_ISREG(info.st_mode)
        assert info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
        assert hashlib.sha256(original.read_bytes()).hexdigest()==ORIGINAL_SHA
        return runpy.run_path(str(original))['projected'](census)
    if not census["checkpoint_227_controllers"]:
        assert not census.get("active_diagnostic_227_registration")
        assert census["capacity"]["checkpoint_227_controller_memory_bytes"]==0
        assert PRODUCER not in census["owners"] and CONTROLLER not in census["owners"]
        return census,None
    info=CAPTURE.lstat()
    assert CAPTURE.resolve()==CAPTURE and stat.S_ISREG(info.st_mode)
    assert info.st_uid==0 and info.st_nlink==1 and not info.st_mode&0o222
    assert hashlib.sha256(CAPTURE.read_bytes()).hexdigest()==CAPTURE_SHA
    helper=runpy.run_path(str(CAPTURE))
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    c=config(census,helper["bound"],boot)
    identity=helper["capture"](c)
    result=project(census,c,identity)
    assert result["capacity"]==census["capacity"] and result["periodic_guards"]==census["periodic_guards"]
    assert {k:v for k,v in result.items() if k!="owners"}=={k:v for k,v in census.items() if k!="owners"}
    assert {k:v for k,v in result["owners"].items() if k!=CONTROLLER}==census["owners"]
    assert helper["capture"](c)==identity
    return result,identity
