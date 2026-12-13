"""Bind the only admitted E212 controls and the separate dispatch-only transition."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess

if not __debug__:
    raise RuntimeError("This operator requires assertions")
V = Path("/var/lib/jetstreamer")
HERE = Path(__file__).resolve().parent
REPO = Path("/home/ubuntu/.jetstreamer-private/foundation229-parent-worker-v1019-dec12")
REL = "scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_parent_worker"
WORK = REPO / REL
BASE = "6ec447441da7b8a0d20d8ff641db7ce555ff25b3"
SOURCE = "020072ed000f238993ace34744ea21f4d6ef6195"
RESTORED = "7041b944ad5eda8ad8904bb01e6d0f8ba90aa7c6"
PREVIOUS = "2c41352a89e42f26d0ee0a344e36763aa760de70"
BRIDGE = "100c7f16c3eb9da7a634edb6650ccdc5d321f26462a999c8dc598f0cb06c98e4"
DIAGNOSTICS = Path("/home/ubuntu/.codex/diagnostics")
DISPATCH = "deae99761127193653b3affb0a901e6dd972dab7e2bcd535092a909275270cf5"
SHARED = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
SHARED_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ref(path):
    p = Path(path)
    before = p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(before.st_mode), p
    with p.open('rb') as f:
        assert os.path.samestat(before,os.fstat(f.fileno()))
        value = hashlib.file_digest(f,'sha256').hexdigest()
        for name in ('st_dev','st_ino','st_size','st_mode','st_uid','st_gid','st_nlink','st_ctime_ns','st_mtime_ns'):
            assert getattr(before,name)==getattr(os.fstat(f.fileno()),name)==getattr(p.lstat(),name),p
    return dict(path=str(p),sha256=value)


def file(binding):
    p = Path(binding['path'])
    s = p.lstat()
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222,p
    assert ref(p)==binding,p
    return p


def bound(binding):
    data = file(binding).read_bytes()
    assert sha(data)==binding['sha256']
    return json.loads(data)


def git(*args, request=None):
    prefix = ["/usr/sbin/runuser","-u","ubuntu","--"] if os.geteuid()==0 else []
    return subprocess.check_output([*prefix,"/usr/bin/git",'--no-replace-objects' ,'-c','safe.directory='+str(REPO),
                                  '-C',str(REPO),*args],input=request,timeout=120)


def origin():
    tip = git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',tip)
    remote = subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C',
        '/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates'],timeout=90)
    assert remote.split()==[tip.encode(),b'refs/heads/account-updates']
    return tip


def blobs(revision,mapping):
    assert re.fullmatch('[0-9a-f]{40}',revision) and mapping
    assert all(not Path(p).is_absolute() and '..' not in Path(p).parts and '\n' not in p for p in mapping)
    request = ''.join(revision+':'+p+'\n' for p in mapping).encode()
    f = BytesIO(git('cat-file','--batch',request=request))
    for p,digest in mapping.items():
        oid,kind,n = f.readline().split()
        assert kind==b'blob' and sha(f.read(int(n)))==digest,p
        assert f.read(1)==b'\n'
    assert f.read()==b''


def expected_files(kind):
    assert kind in {"worker","parent"}
    shared = REL + "/compiler/"
    own = shared + kind + "/"
    paths = {k:shared+k for k in ("qualification.py","artifact_custody.py","current_capacity.py","fit.py")}
    paths.update({k:own+k for k in ("launch.py","build.py")})
    paths.update({"bridge.json":REL+"/bridge.json", "recipe.json":REL+"/"+kind+"-recipe.json",
                  kind+"-sources.json":REL+"/"+kind+"-sources.json",
                  "account_controller.py":str(Path(REL).with_name("epoch229_99001853_source_qualification")/"account_controller.py"),
                  "dispatch230.py":str(Path(REL).with_name("epoch230_99698428_after212")/"dispatch.py")})
    if kind=="worker":
        paths.update({n:own+n for n in ("test_contract.py","source.py","finish.py")})
        paths.update({n:str(Path(REL).with_name("epoch229_98989675_worker")/n)
                      for n in ("runtime-test-workspace.toml","runtime-test.Cargo.lock")})
    else:
        paths.update({n:own+n for n in ("common.py","confirm.py","retained_protocol.py","cache_writer.py","verify-drain.py")})
        paths.update({n:str(Path(REL).with_name("epoch229_98989675_parent")/n)
                      for n in ("source_watches.py","custody.py","parent-link.py")})
        paths["worker-recipe.json"]=REL+"/worker-recipe.json"
        paths["epoch-hashes.txt"]=REL+"/epoch-hashes.txt"
    return paths


def operator_files():
    files = {str(p.relative_to(REPO)) for p in WORK.rglob("*") if p.is_file()}
    files.add("tools/horizon257-source-profile/src/bin/epoch229_99001853_retained_source.rs")
    files.update(expected_files("worker").values())
    files.update(expected_files("parent").values())
    for kind in ("worker","parent"):
        files.add(str(Path(REL).with_name("epoch229_98989675_"+kind)/"recipe.json"))
    files.update(str(Path(REL).with_name("epoch229_99001853_retained_source")/n)
                 for n in ("closure-binding.json","source-prospect.json"))
    files.update(str(Path(REL).with_name(d)/n) for d,n in (
        ("epoch229_98989414_candidate","fifth-source-fixture.json"),
        ("epoch229_98989676_candidate","sixth-source-fixture.json")))
    return {name: ref(REPO/name)["sha256"] for name in sorted(files)}


def checkout_proof(tip,operator_revision,operator_sources,rows):
    assert re.fullmatch("[a-f0-9]{40}",operator_revision)
    for rev in (BASE, SOURCE, PREVIOUS, RESTORED, operator_revision):
        git("merge-base","--is-ancestor",rev,tip)
    git("merge-base","--is-ancestor",RESTORED,operator_revision)
    assert git("rev-parse","HEAD").decode().strip()==operator_revision
    assert not git("status","--porcelain","--untracked-files=all")
    assert operator_sources==operator_files()
    blobs(operator_revision,operator_sources)
    blobs(tip,operator_sources)
    assert ref(WORK/"bridge.json")["sha256"]==BRIDGE
    bridge=json.loads((WORK/"bridge.json").read_bytes())
    assert (bridge["base"],bridge["core"],bridge["donor"])==(BASE,SOURCE,PREVIOUS)
    moved=bridge["paths"]
    assert len(moved)==13 and len(bridge["changed"])==7
    assert set(git("diff","--name-only",PREVIOUS,SOURCE).decode().splitlines())==set(bridge["changed"])
    expected={}
    for name in ("worker","parent"):
        path=WORK/(name+"-sources.json")
        group=bridge["source_groups"][name]
        assert ref(path)["sha256"]==group["sha256"]
        entries=json.loads(path.read_bytes())
        if name=="parent":
            assert entries["source_revision"]==SOURCE
            entries=entries["parent_sources"]
        if len(rows)==len(entries):
            assert rows==entries
        assert len(entries)==group["files"] and sum(r["bytes"] for r in entries)==group["bytes"]
        for row in entries:
            assert expected.setdefault(row["file"],row["sha256"])==row["sha256"]
    assert len(rows) in (291,765) and len(expected)==1014 and set(moved)<=expected.keys()
    relocated={moved[k]["published"] if k in moved else k:h for k,h in expected.items()}
    assert len(relocated)==1014
    assert all(expected[k]==v["compiled"] for k,v in moved.items())
    original={k:v["original"] for k,v in moved.items()}
    blobs(BASE,original)
    blobs(SOURCE,expected)
    for rev in (RESTORED,tip):
        blobs(rev,original|relocated)
    return len(expected),len(moved)


def provenance(tip,operator_revision,operator_sources,rows):
    assert checkout_proof(tip,operator_revision,operator_sources,rows)==(1014,13)
    # The hash-bound local checker opens only the 27 named closed metadata documents.
    checker=runpy.run_path(str(WORK/"check_closed.py"))
    closed=checker["closed"]()
    for key in ("source_gate","compiler_gate","evidence_gate"):
        checker[key](closed)
    assert operator_sources==operator_files()
    return closed


def selector_outputs(build):
    checks=build['additional_exact_tests']
    assert checks
    for name,output in checks.items():
        lines=output.splitlines()
        assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1,name
        results=[s for s in lines if s.startswith('test result:')]
        assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;'),name


def physical_success(unit,iid,cursor):
    assert ref(SHARED)['sha256']==SHARED_SHA
    helper=runpy.run_path(str(SHARED))
    helper['drained'](unit)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert cursor==helper['clean_success'](unit,iid,boot)


def build_proof(kind,acceptance,success):
    directory=Path(acceptance['path']).parent
    assert directory.parent==V and acceptance['path']==str(directory/'accepted-build.json')
    b=bound(acceptance)
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    selector_outputs(b)
    binaries={'native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2','collector':'horizon266-overlap-compare'}
    assert file(b['artifact'])==directory/'output'/binaries[kind]
    assert b['launch']==ref(directory/'launch.json') and b['native_build']==ref(directory/'output/build.json')
    launch=bound(b['launch'])
    assert launch['admission']==ref(directory/'admission.json')
    admission=bound(launch['admission'])
    build=bound(b['native_build'])
    drain=bound(ref(directory/'verified-drain.json'))
    unit=admission['unit']
    assert unit=='qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    own=launch['owner']
    assert own['ControlGroup']=='/system.slice/'+unit and int(own['MainPID'])>1
    iid=b['invocation_id']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert iid==drain['invocation_id']==own['InvocationID']==build['invocation_id'] and drain['unit']==unit
    assert drain['pid1_success']==b['pid1_success'] and b['pid1_success']
    assert build['artifact']==b['artifact'] and build['admission']==launch['admission']
    if kind!='collector':
        assert b['admission']==launch['admission'] and b['inputs']==ref(directory/'sources.json')
        assert bound(b['inputs'])['source_revision']==b['source_revision']
        assert all(b[k]==build[k] for k in ('artifact','invocation_id','admission','additional_exact_tests',
            'source_revision','source_hashes','per_depfile_source_hashes','publication_authorized','tests_passed'))
    else:
        assert acceptance==ACCEPTED['collector']
    success(unit,iid,b['pid1_success'])
    return b


def release_fields(release,proof,native,fleet,registry):
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['roster']==native['artifact'] and release['build']==registry['native_acceptance']
    assert registry['native_release']==proof and registry['native_launch']==native['launch']
    rev=release['source_revision']
    assert native['source_revision']==fleet['source_revision']==registry['native_source_revision']==rev
    assert re.fullmatch('[0-9a-f]{40}',rev)
    return rev


def seal(plan,plan_ref):
    assert file(dict(path=str(SEALER),sha256=SEALER_SHA))==SEALER
    assert bound(plan_ref)==plan
    destination=Path(plan['destination'])
    assert not os.path.lexists(destination)
    subprocess.run([str(SEALER),plan_ref['path'],'--plan-sha256',plan_ref['sha256'],
                    '--self-sha256',SEALER_SHA],check=True,timeout=120)
    return sealed(destination,plan_ref,plan)


def sealed(destination,plan_ref=None,plan=None):
    proof=ref(destination/'deployment-seal-receipt.json')
    receipt=bound(proof)
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination']==str(destination) and receipt['sealer_sha256']==SEALER_SHA
    assert all(receipt[k] is False for k in ('publication_authorized','r2_mutations','remote_mutations','replay_launch_authorized'))
    rows=receipt['members']
    assert len({r['name'] for r in rows})==len(rows)
    if plan is not None:
        assert receipt['plan_sha256']==plan_ref['sha256']
        assert len(plan['members'])==len(rows)
        declared_members={r['name']:r for r in plan['members']}
        assert len(declared_members)==len(rows)
        for item in rows:
            declared=declared_members[item['name']]
            assert item==dict(declared,mode=f"{declared['mode']:04o}",bytes=item['bytes'])
    for row in rows:
        path=destination/row['name']
        assert path.parent==destination and path.name==row['name'] and ref(path)['sha256']==row['sha256']
        st=file(ref(path)).stat()
        assert st.st_size==row['bytes'] and stat.S_IMODE(st.st_mode)==int(row['mode'],8)
    return proof


INPUTS={
 "native":("75935ce41f4ed5febc06f7e3e82f2140d57598abf60bcef55e84d641890bb260",
           "fae870128488f97bd02ba44cbe7ca1a81e3c686345acdcd80a23a9c703515c90"),
 "fleet":("6d0df277a72b996c33fc9809eec5b4eed424aed980335a3e27de9ccae51db3c8",
          "9c90c3ec044c97f68e49fa935a7be59c6b777fba53fc039c8bbb68e61508cc99"),
 "collector":("4650db702b13e7ee67781b5d16b03dec1f259e251a39c6a8856f00ff4cb47725",
              "68431813804639a011b3d533816dc3c17bfe14da721d2b917b7d02f4d4cee977")}

def pin(path,digest):
    assert re.fullmatch("[a-f0-9]{64}",digest)
    return dict(path=str(path),sha256=digest)


def controller():
    p=HERE/"dispatch230.py" if HERE.name=="controls" else REPO/expected_files("worker")["dispatch230.py"]
    assert ref(p)["sha256"]==DISPATCH
    return runpy.run_path(str(p))


A=controller()
ACCEPTED={k:pin(V/(A["DONOR"]+k)/"accepted-build.json",digest) for k,(digest,_) in INPUTS.items()}
RELEASE=pin(V/(A["DONOR"]+"native")/"native-roster-release.json",A["PRIOR_RELEASE"])
SEPARATE=A["NEW"]
INSTALL=pin(SEPARATE/"verified-installation.json","ee81a856a0c9e415ae644bb9490896bbe5dae2eb3716a01ca6af79e2f06302de")
SCOPE=pin(SEPARATE/"dispatch-scope.json","ac4f3070a86417f165ef8c7cea5ebab4c65a102e7481043177d8324452f3ff88")
SEAL=pin(SEPARATE/"deployment-seal-receipt.json","5d2f0d87dff25c12c2a50f849b368a21886f9d649c7156b4e5edea865744ea3e")
AFTER212="horizon230-99698428-after212-controls-v1019-dec12-v1-"
AFTER={k:pin(V/(AFTER212+k)/"accepted-build.json",digest) for k,digest in {
    "native":"468229e903fbd0c1f47ca147013be1cc78f8dfce04b176e0b6570299dd826db3",
    "fleet":"197ce60f582fa1f821dc58d8db69370c18ccfd33a5d9720fcb4f9b655963b922"}.items()}
DISPATCH_ONLY=pin(V/(AFTER212+"native")/"native-roster-release.json",
                  "161eb81bcd79f631641cb71e43a0a2efd5795a31d007c90d78b8fa07fef358f8")
REFERENCE_DRAINS={**{k:v[1] for k,v in INPUTS.items()},
    "dispatch_native":"f0fca7877cf8ec37ce9ca8a78043a2676b5724d12a3c20d50af5dd9ab063b637",
    "dispatch_fleet":"662a9daae0a53be21cc1d54cbdb329a2692fec5620be98392dc9874bbca353f2"}
PAIR_REF=pin(V/(A["DONOR"]+"fleet")/"native-registry-tests.json",
             "a364cad6e08662b4fb14051670ac9836ddad5a9cbc18917c068e0bf40f6005a3")
REG212=pin(V/"horizon212-91685157-retained-disk-dec12-v1/cadence-registration.json",
           "b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce")
CLAIM=pin(V/"horizon253-current-reader-delivery-v1/pipeline-claim.json",
          "6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa")
CLOSED229=pin(V/"horizon229-98994104-bank98989675-disk-v1/strict-overlap-verified-drain.json",
              "ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e")
BASE212="64b6d94f0b15373eed1b1920aa10c31605290aab"
BUILD230="2673bd68dc1cfee20e3746b69d92e83c748755e4"
PUBLIC230="02bef22951c00085f2106286f0b4a2aecb2d6da5"


def records():
    table={}
    for name,r in {**ACCEPTED,**{"dispatch_"+k:v for k,v in AFTER.items()}}.items():
        role=name.removeprefix("dispatch_")
        directory=Path(r["path"]).parent
        d=bound(pin(directory/"verified-drain.json",REFERENCE_DRAINS[name]))
        b=bound(r)
        selector_outputs(b)
        assert len(b["additional_exact_tests"])=={"native":185,"collector":317,"fleet":64,
            "dispatch_native":186,"dispatch_fleet":64}[name]
        assert len(b["source_hashes"])=={"native":329,"collector":145,"fleet":702,
            "dispatch_native":330,"dispatch_fleet":703}[name]
        assert b["tests_passed"] and not b["publication_authorized"]
        assert b["source_revision"]==(A["PRIOR_BUILD"] if name==role else BUILD230)
        assert d["physically_drained"] and not d["publication_authorized"]
        assert d["unit"]=="qa-foundation-"+directory.name.removeprefix("horizon")+".service"
        assert d["invocation_id"]==b["invocation_id"] and d["pid1_success"]==b["pid1_success"] and b["pid1_success"]
        assert d["launch"]==b["launch"]==ref(directory/"launch.json") and d["build"]==b["native_build"]
        launch=bound(b["launch"])
        assert launch["owner"]["InvocationID"]==d["invocation_id"]
        assert launch["owner"]["ControlGroup"]=="/system.slice/"+d["unit"]
        table[name]=b
    selected=bound(RELEASE)
    assert table["fleet"]["native_registry_test_prerequisite"]==PAIR_REF
    assert release_fields(selected,RELEASE,table["native"],table["fleet"],bound(PAIR_REF))==A["PRIOR_BUILD"]
    assert selected["roster"]["sha256"]=="236f73c5cf500df5afd62dc46fac219a80993f04fffb0a8f2e3aefd6c4f664aa"
    install,scope,seal=map(bound,(INSTALL,SCOPE,SEAL))
    assert install["scope"]==SCOPE and install["seal"]==SEAL
    assert install["original_files_unchanged"] is install["original_link_retained"] is install["switched"] is True
    assert install["admission_issued"] is install["publication_authorized"] is install["unit_started_by_operator"] is False
    assert install["previous_dispatch"]==scope["previous_dispatch"]==A["joint_ref"]("verified-installation.json")
    assert scope["actor"]==pin(SEPARATE/"verify-private.py",DISPATCH)
    assert scope["private"]==BUILD230 and scope["published"]==PUBLIC230
    assert scope["roster_release"]==DISPATCH_ONLY and scope["previous_release"]==RELEASE
    assert {k:scope[k] for k in AFTER}==AFTER
    assert seal["destination"]==str(SEPARATE)
    members={m["name"]:m["sha256"] for m in seal["members"]}
    assert members["dispatch-scope.json"]==SCOPE["sha256"] and members["verify-private.py"]==DISPATCH
    A["validate_pair"](scope,{k:table["dispatch_"+k] for k in AFTER},bound(DISPATCH_ONLY))
    return table


def source_maps(table,tip):
    before=A["PRIOR_BUILD"]
    published=A["PRIOR_RESTORED"]
    aliases=A["alias_rows"](git)
    rows={}
    for k in ACCEPTED:
        for path,value in table[k]["source_hashes"].items():
            assert rows.setdefault(path,value)==value
    assert len(rows)==863
    blobs(before,rows)
    out={k:v for k,v in rows.items() if k not in aliases}
    for key,row in aliases.items():
        assert rows[key]==row["compiled_sha256"]
        out[key]=row["original_sha256"]
        for name in ("compiled","donor"):
            digest=row[name+"_sha256"]
            assert out.setdefault(row[name+"_copy"],digest)==digest
    for key in git("diff","--name-only",BASE212,published).decode().splitlines():
        digest=sha(git("show",published+":"+key))
        assert out.setdefault(key,digest)==digest
    assert len(out)==890
    blobs(published,out)
    gate=dict(git=git,verify_rows=lambda rows,revision:blobs(revision,rows))
    for k in AFTER:
        assert A["verify_pair_source"](gate,k,table["dispatch_"+k],table[k],PUBLIC230,tip)==BUILD230
    ledger=str(Path(A["SOURCE"]).with_name("dispatch-relocations.json"))
    out.update({A["SOURCE"]:DISPATCH,A["ALIAS"]:"87a7c0f46ed4d901d8be23b744f13de04a6f19ce779e90ef60b2f3b5f274ffa9",
                ledger:"c63954af85f106042c7ac99168c778d8568daff166daedc43be1ec09abac06f6"})
    assert len(out)==893
    blobs(PUBLIC230,out)
    blobs(tip,out)
    return len(rows),len(out)


def controls(tip,selection=None):
    assert selection is None, "the E230 release is dispatch-only"
    table=records()
    for k,reference in {**ACCEPTED,**{"dispatch_"+r:d for r,d in AFTER.items()}}.items():
        assert build_proof(k.removeprefix("dispatch_"),reference,physical_success)==table[k]
    count,total=source_maps(table,tip)
    return dict(accepted=ACCEPTED,release=RELEASE,published_tip=tip,source_revision=A["PRIOR_BUILD"],
                checked_prior_inputs=count,checked_published_inputs=total,dispatch_only=DISPATCH_ONLY,
                after212_installation=INSTALL),bound(RELEASE)


def report_fields(reference,c,obs,fleet,accepted,now):
    assert accepted==ACCEPTED
    path=Path(reference['path'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert path.parent.parent==DIAGNOSTICS and path.name=='completion.json' and match and int(match[1])>=1020
    assert c['controls']==accepted
    assert c['observer']['path']==str(DIAGNOSTICS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert c['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(c['observer']['path'],c['observer']['sha256'])
    assert fleet['first_epoch']==201 and fleet['last_epoch']==300 and fleet['sampled_at_utc']==obs['recorded_at_utc']
    cad=obs['cadence']
    assert cad['observation_reason']=='routine' and cad['routine_minimum_interval_enforced'] is True
    assert cad['minimum_interval_seconds']==1800
    ts=lambda v:datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    assert ts(cad['next_routine_observation_not_before_utc'])==ts(obs['recorded_at_utc'])+1800
    assert ts(obs['recorded_at_utc'])<=now<ts(cad['next_routine_observation_not_before_utc'])
    return cad['next_routine_observation_not_before_utc']


def configuration(cfg):
    assert {k:cfg[k+"_acceptance"] for k in ACCEPTED}==ACCEPTED
    assert cfg["after212_dispatch230"]==dict(AFTER,verified_installation=INSTALL)
    assert cfg["retained212"]["registration"]==cfg["live_diagnostics"]["212"]==REG212
    assert cfg["retained212"]["review"]["release"]==RELEASE
    dispatch=cfg["joint_review"]["combined"]["dispatch230"]["after212"]
    assert dispatch["verified_installation"]==INSTALL and dispatch["dispatcher_scope"]==SCOPE
    assert dispatch["dispatcher_actor"]==pin(SEPARATE/"verify-private.py",DISPATCH)
    assert cfg["delivery253"]["claim"]==CLAIM
    assert cfg["joint_review"]["upload_controls253"]["private"]==A["DELIVERY"]


def report(reference,accepted,now):
    c=bound(reference)
    obs=bound(c["observer"])
    fleet=bound(c["fleet"])
    deadline=report_fields(reference,c,obs,fleet,accepted,now)
    assert Path(c["configuration"]["path"])==Path(reference["path"]).with_name("reporting-config.json")
    configuration(bound(c["configuration"]))
    assert Path(fleet["plan"])==Path(reference["path"]).with_name("fleet-plan.json")
    plan=bound(pin(fleet["plan"],fleet["plan_sha256"]))
    assert plan["observer"]==c["observer"] and plan["output"]==c["fleet"]["path"]
    assert CLAIM in plan["gates"]["253"]["evidence"]
    assert pin(V/"horizon253-current-reader-delivery-v1/launch.json",
               "900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c") in plan["gates"]["253"]["evidence"]
    assert CLOSED229 in plan["gates"]["229"]["evidence"]
    assert bound(CLOSED229)["strict_overlap_verified"] is True
    return deadline
