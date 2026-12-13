"""Authenticate the combined E264 and E266 controls and both earlier control generations."""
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
REPO = Path("/home/ubuntu/.jetstreamer-private/foundation229-parent-worker-v1021-dec12")
REL = "scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_parent_worker"
V1 = REL
WORK = REPO / V1
REL = V1+"_v2"
CURRENT = REPO / REL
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
    paths.update({"bridge.json":V1+"/bridge.json", "recipe.json":REL+"/"+kind+"-recipe.json",
                  kind+"-sources.json":V1+"/"+kind+"-sources.json",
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
        paths["epoch-hashes.txt"]=V1+"/epoch-hashes.txt"
    return paths


def operator_files():
    files = {str(p.relative_to(REPO)) for root in (CURRENT, WORK) for p in root.rglob("*") if p.is_file()}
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
    git("merge-base","--is-ancestor","5e7a5cb3fdb31dc5f29d7ba030f1db427c20fd8d",operator_revision)
    for role in ("worker","parent"):
        recipe_changes(role)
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
        assert acceptance in (ACCEPTED["collector"],PRIOR_ACCEPTED["collector"])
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
PRIOR_ACCEPTED={k:pin(V/(A["DONOR"]+k)/"accepted-build.json",digest) for k,(digest,_) in INPUTS.items()}
PRIOR_RELEASE=pin(V/(A["DONOR"]+"native")/"native-roster-release.json",A["PRIOR_RELEASE"])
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


def prior_records():
    table={}
    for name,r in {**PRIOR_ACCEPTED,**{"dispatch_"+k:v for k,v in AFTER.items()}}.items():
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
    selected=bound(PRIOR_RELEASE)
    assert table["fleet"]["native_registry_test_prerequisite"]==PAIR_REF
    assert release_fields(selected,PRIOR_RELEASE,table["native"],table["fleet"],bound(PAIR_REF))==A["PRIOR_BUILD"]
    assert selected["roster"]["sha256"]=="236f73c5cf500df5afd62dc46fac219a80993f04fffb0a8f2e3aefd6c4f664aa"
    install,scope,seal=map(bound,(INSTALL,SCOPE,SEAL))
    assert install["scope"]==SCOPE and install["seal"]==SEAL
    assert install["original_files_unchanged"] is install["original_link_retained"] is install["switched"] is True
    assert install["admission_issued"] is install["publication_authorized"] is install["unit_started_by_operator"] is False
    assert install["previous_dispatch"]==scope["previous_dispatch"]==A["joint_ref"]("verified-installation.json")
    assert scope["actor"]==pin(SEPARATE/"verify-private.py",DISPATCH)
    assert scope["private"]==BUILD230 and scope["published"]==PUBLIC230
    assert scope["roster_release"]==DISPATCH_ONLY and scope["previous_release"]==PRIOR_RELEASE
    assert {k:scope[k] for k in AFTER}==AFTER
    assert seal["destination"]==str(SEPARATE)
    members={m["name"]:m["sha256"] for m in seal["members"]}
    assert members["dispatch-scope.json"]==SCOPE["sha256"] and members["verify-private.py"]==DISPATCH
    A["validate_pair"](scope,{k:table["dispatch_"+k] for k in AFTER},bound(DISPATCH_ONLY))
    return table


def prior_maps(table,tip):
    before=A["PRIOR_BUILD"]
    published=A["PRIOR_RESTORED"]
    aliases=A["alias_rows"](git)
    rows={}
    for k in PRIOR_ACCEPTED:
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
    return out


CURRENT_PINS={
 "fleet":("4566edd27d3221c53938c8ce63a6fed67e218ea99182ddceea59d2b503ee7f5d",
          "3c2d1163320ad999b0b2ca77a53aca607f7268656476a1451d78829f96487da7",
          "6bae77567e8a7bc841a6b4c48df3a0acb682c76b525cde0024b083329fb1720d"),
 "native":("91df41ffff0ef85aa0fb0db06c8b88d8f9a8588ebbd8dc9714b50580845fd3a8",
           "43af9f9e75ffcb36826c7a43ce3034ab3db27b83a918de69cd1b97f4c5e1c934",
           "d8a72dc28ea8bb39248000ca6f50da58ab98e8e9c7494a5c1b3038df5940e965"),
 "collector":("1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b",
              "fa596a06286d1aeb34adfc00d9d47ea319a383325326a9dc92f8bc196ac98ba3",
              "9e94ac98b379a196040cb85199be01c158825c9fb0087b35f59f314796dfd7e9"),
}
CURRENT_REGISTRY=pin(V/"horizon266-115167580-controls-v1020-dec12-v1-fleet/native-registry-tests.json",
    "e7f729e8367457bd9f054d48740f3728b030260eb1a508abf60401e02bf5a25b")

BUILD266="6b498d6dec992c7fe0cb22d18623f52b16ede9c9"
PUBLIC266="15f3aacc2f1022335a732a1538c0599f41465183"
RESTORE266="a18a2777f5e8502c8355e842f3967673a6979ab7"
ROOT266="horizon266-115167580-controls-v1020-dec12-v1-"
DIRECTORY=str(Path(REL).parent)
MAPPING266=DIRECTORY+"/epoch266_115167580_retained"
ACTOR264=DIRECTORY+"/epoch264_114149276_after212/dispatch.py"
ACTOR264_SHA="1a4b2c2937f60a9dfd80d8024961ac323a0187c709a95ce82756a60073b306af"
REGISTRY="tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs"
NATIVE=REGISTRY.rsplit("/",1)[0]
COLLECTOR="tools/horizon266-overlap-compare/src/terminal"
FOCUSED="jetstreamer-r2/src/fleet/focused_foundation.rs"
DEPS=dict(native="per_depfile_source_hashes",fleet="per_depfile_source_hashes",collector="compiled_depfiles")
ACCEPTED={k:pin(V/(ROOT266+k)/"accepted-build.json",v[0]) for k,v in CURRENT_PINS.items()}
RELEASE=pin(V/(ROOT266+"native")/"native-roster-release.json",
            "894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e")


def recipe_changes(kind):
    # The two prior builders both used all four cores with two independent Cargo jobs.
    file=kind+"-recipe.json"
    old=json.loads((WORK/file).read_bytes())
    new=json.loads((CURRENT/file).read_bytes())
    donor=json.loads((WORK.parent/("epoch229_98989675_"+kind)/"recipe.json").read_bytes())
    fields=("logical_cpu_ids","logical_cpus","physical_siblings","cargo_jobs")
    target=dict(logical_cpu_ids=[0,1,2,3],logical_cpus=4,physical_siblings=[64,65,66,67],cargo_jobs=2)
    assert {key:donor["proposal"][key] for key in fields}==target
    assert new==old|dict(proposal=old["proposal"]|target)
    assert new["environment"]["CARGO_BUILD_JOBS"]=="2"
    assert len(new["argv"])==dict(worker=27,parent=6)[kind]
    for row in new["argv"]:
        if kind=="worker":
            assert row.count("--jobs")==1 and row[row.index("--jobs")+1]=="2"
        else:
            assert row.count("-j2")==1
    return new


def retained_source(path,digest):
    source=REPO/path
    data=source.read_bytes()
    assert ref(source)==pin(source,digest) and sha(data)==digest
    return json.loads(data)


def selector_union(role,old,new):
    selection=retained_source(MAPPING266+"/selectors.json",
        "fa6de4ad4bf3690d51d1e371f2c72d672e04bab6d366e0a878abdc686f52ff49")[role]
    expected={t["name"] for t in selection}
    assert len(expected)==len(selection)==dict(native=11,collector=5,fleet=3)[role]
    assert sum(t["ignored"] for t in selection)==dict(native=2,collector=1,fleet=1)[role]
    before=set(old["additional_exact_tests"])
    assert before.isdisjoint(expected)
    assert set(new["additional_exact_tests"])==before|expected
    selector_outputs(new)


def records():
    table=prior_records()
    assert set(CURRENT_PINS)==set(DEPS)
    for k,r in ACCEPTED.items():
        path=Path(r["path"]).parent
        b=bound(r)
        d=bound(pin(path/"verified-drain.json",CURRENT_PINS[k][1]))
        l=bound(pin(path/"launch.json",CURRENT_PINS[k][2]))
        assert b["source_revision"]==BUILD266 and b["tests_passed"] is True
        assert b["publication_authorized"] is d["publication_authorized"] is False
        assert d["physically_drained"] is True and d["unit"]=="qa-foundation-"+path.name.removeprefix("horizon")+".service"
        assert d["launch"]==b["launch"]==pin(path/"launch.json",CURRENT_PINS[k][2]) and d["build"]==b["native_build"]
        assert d["invocation_id"]==b["invocation_id"]==l["owner"]["InvocationID"]
        assert re.fullmatch("[a-f0-9]{32}",b["invocation_id"]) and int(b["invocation_id"],16)
        assert d["pid1_success"]==b["pid1_success"] and b["pid1_success"]
        assert l["owner"]["ControlGroup"]=="/system.slice/"+d["unit"] and int(l["owner"]["MainPID"])>1
        assert len(b["source_hashes"])==dict(native=335,collector=149,fleet=708)[k]
        assert len(b["additional_exact_tests"])==dict(native=197,collector=322,fleet=67)[k]
        donor=table["collector" if k=="collector" else "dispatch_"+k]
        selector_union(k,donor,b)
        table["current_"+k]=b
    native=table["current_native"]
    fleet=table["current_fleet"]
    assert len({v["invocation_id"] for v in table.values()})==8
    assert fleet["native_registry_test_prerequisite"]==CURRENT_REGISTRY
    assert release_fields(bound(RELEASE),RELEASE,native,fleet,bound(CURRENT_REGISTRY))==BUILD266
    assert native["artifact"]["sha256"]=="f5e531da9961e4e9cdf66b150adef03940636953925c6239a33552100ba05488"
    return table


def mapping(rows):
    ledger=retained_source(MAPPING266+"/aliases.json",
        "393a84cd9cd7577f9496da14debb4a8ef39d99d6c6af1c4ea91566804e761dc7")
    assert ledger["schema"]=="foundation-266-115167580-retained-source-mapping-v1"
    assert ledger["publication_authorized"] is ledger["compiled"] is False
    assert ledger["base_revision"]==BASE and ledger["private_donor"]==BUILD230
    assert ledger["controls212_private"]==A["PRIOR_BUILD"] and ledger["controls212_restored"]==A["PRIOR_RESTORED"]
    assert ledger["controls212_release"]==PRIOR_RELEASE["sha256"] and ledger["controls230_release"]==DISPATCH_ONLY["sha256"]
    assert ledger["controls230_restored"]==PUBLIC230 and ledger["delivery_revision"]==A["DELIVERY"]
    paths=ledger["paths"]
    assert paths.keys()==rows.keys() and len(paths)==8
    for name,r in paths.items():
        old=rows[name]
        expected={old[k+"_copy"]:old[k+"_sha256"] for k in ("compiled","donor")}
        donor=old["compiled_copy"]
        if name==REGISTRY:
            donor=A["ALIAS"]
            expected[donor]="87a7c0f46ed4d901d8be23b744f13de04a6f19ce779e90ef60b2f3b5f274ffa9"
        assert r["retained"]==expected and r["donor_copy"]==donor
        assert r["donor_sha256"]==expected[donor] and r["original_sha256"]==old["original_sha256"]
        assert r["compiled_copy"]==name[:-3]+("_retained264_after212_v1.rs" if name==REGISTRY else "_retained266_115167580.rs")
        assert r["compiled_sha256"]!=r["donor_sha256"]
    return paths


def translated(before,moved,extras):
    result=dict(before)
    for name,row in moved.items():
        if name in result:
            assert result[name]==row["donor_sha256"]
            result[name]=row["compiled_sha256"]
    add=set()
    if REGISTRY in before:
        assert NATIVE+".rs" in before
        add.update([ACTOR264,MAPPING266+"/verify_private.py",NATIVE+"/retained266_115167580.rs"])
    if COLLECTOR+"/hourly_retained230_next.rs" in before:
        add.update([COLLECTOR+"/hourly266_115167580.rs",MAPPING266+"/epoch-hashes.txt"])
    if add or FOCUSED in before:
        add.update([MAPPING266+"/contract.rs",MAPPING266+"/production-contract.json"])
    assert not set(before).intersection(add)
    return result|{n:extras[n] for n in add}


def mapped_build(role,old,new,moved,extras):
    leaf=DEPS[role]
    assert old["source_revision"]==(A["PRIOR_BUILD"] if role=="collector" else BUILD230)
    assert new["source_revision"]==BUILD266 and new["tests_passed"] is True and new["publication_authorized"] is False
    assert new["source_hashes"]==translated(old["source_hashes"],moved,extras)
    groups={key:translated(values,moved,extras) for key,values in old[leaf].items()}
    assert new[leaf]==groups and set().union(*groups.values())==set(new["source_hashes"])
    assert all(values.items()<=new["source_hashes"].items() for values in groups.values())
    if role!="collector":
        lib=groups["libhorizon_singleton211_launch.d"]
        assert {ACTOR264:ACTOR264_SHA,A["SOURCE"]:DISPATCH}.items()<=lib.items()
        assert {MAPPING266+"/verify_private.py",NATIVE+"/retained212_91685157.rs",NATIVE+"/publication253.rs",
                DIRECTORY+"/epoch264_114149276_startup3/verify_private.py"}<=lib.keys()


def source_maps(table,tip):
    history=prior_maps(table,tip)
    assert len(history)==893
    assert git("show","-s","--format=%P",BUILD266).decode().strip()==BUILD230
    assert git("show","-s","--format=%P",RESTORE266).decode().strip()==BUILD266
    assert git("show","-s","--format=%P",PUBLIC266).decode().split()==[BASE,RESTORE266]
    git("merge-base","--is-ancestor",PUBLIC266,tip)
    moved=mapping(A["alias_rows"](git))
    lines=git("diff","--name-status","--no-renames",PUBLIC230,RESTORE266).decode().splitlines()
    assert len(lines)==35 and all(row.startswith("A	") for row in lines)
    novel={row[2:] for row in lines}
    aliases={r["compiled_copy"]:r["compiled_sha256"] for r in moved.values()}
    assert len(aliases)==8 and aliases.keys()<=novel and not novel.intersection(history)
    inserted=novel-aliases.keys()
    assert set(git("diff","--name-only","--no-renames",BUILD230,BUILD266).decode().splitlines())==inserted|moved.keys()
    extras={name:sha(git("show",BUILD266+":"+name)) for name in sorted(inserted)}
    compiled={}
    for role in DEPS:
        before=table["collector" if role=="collector" else "dispatch_"+role]
        new=table["current_"+role]
        mapped_build(role,before,new,moved,extras)
        for name,digest in new["source_hashes"].items():
            assert compiled.setdefault(name,digest)==digest
    lib="libhorizon_singleton211_launch.d"
    assert table["current_native"][DEPS["native"]][lib]==table["current_fleet"][DEPS["fleet"]][lib]
    assert len(compiled)==871
    blobs(BUILD266,compiled)
    complete=history|extras|aliases
    assert len(complete)==928
    assert all(complete[moved[name]["compiled_copy"] if name in moved else name]==digest for name,digest in compiled.items())
    for rev in (RESTORE266,PUBLIC266,tip):
        blobs(rev,complete)
    return len(compiled),len(complete)


def controls(tip,selection=None):
    assert selection is None, "the E230 release is dispatch-only"
    table=records()
    sources={**PRIOR_ACCEPTED,**{"dispatch_"+r:d for r,d in AFTER.items()},**{"current_"+r:d for r,d in ACCEPTED.items()}}
    for k,reference in sources.items():
        assert build_proof(k.removeprefix("dispatch_").removeprefix("current_"),reference,physical_success)==table[k]
    count,total=source_maps(table,tip)
    return dict(accepted=ACCEPTED,release=RELEASE,published_tip=tip,source_revision=BUILD266,
                checked_prior_inputs=count,checked_published_inputs=total,dispatch_only=DISPATCH_ONLY,
                current_issuers=issuers(),after212_installation=INSTALL,previous_controls=PRIOR_ACCEPTED,previous_release=PRIOR_RELEASE),bound(RELEASE)

RUNTIME264=V/"horizon264-114149276-retained-disk-v3"
VERIFY264=V/"horizon264-114149276-retained-private-verification-v3"
NEW264=V/"horizon264-114149276-retained-after212-dispatch-v1"
ISSUER264=V/"horizon264-114149276-after212-producer-v1"
REG264=pin(RUNTIME264/"cadence-registration.json",
           "e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e")
IID264="b89da0d1590444719e8a5f9fd574f6a4"
INSTALLED264=pin(NEW264/"verified-installation.json",
           "7a2a48e9632df95e806579a4172363348eb289b1e28dbf99b949da182e68c63d")
DISPATCH264=pin(NEW264/"dispatch-scope.json",
           "7325da4a1aa643694c7dd2681f869ee5c47b96a1a75e697fc061b9ca255df037")
PRODUCER264="841bad0824755675d11e23a151fc20a4f07c3c2463802b57d62fba4859aa5467"
PACKET264=pin(ISSUER264/("producer-release-"+PRODUCER264+".json"),PRODUCER264)
SCOPE264=pin(VERIFY264/"dispatch-scope.json",
           "8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71")
COLLECTOR264=pin(V/"horizon-joint-264-229-v1012-dec12-v3-collector/accepted-build.json",
           "1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33")
WATCHER264=pin(RUNTIME264/"terminal-watcher.json",
           "70a94033ce6294b192ad238f03fb515a153a990d5a513936c9818a71ab885407")
RUNTIME266=V/"horizon266-115167580-retained-disk-dec12-v1"
VERIFY266=V/"horizon266-115167580-retained-private-verification-v1"
HANDOFF266=pin(RUNTIME266/"qualified-controls-handoff.json",
           "ec059f72d201a59792c8de49031a0f0ffb9b0545bb778b3c03842d715a4c2373")
INSTALLED266=pin(VERIFY266/"installation.json",
           "020702ce8165bc056ceb57863b3f1add16e3556250e9a1758c60b1bc4a570f74")
SCOPE266=pin(VERIFY266/"dispatch-scope.json",
           "161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73")
PRODUCER266="6376cd9fdc4e571117c470614692523e8ddc400693f2eb4e427090536b37fdcc"
PACKET266=pin(RUNTIME266/("dispatch-release-"+PRODUCER266+".json"),PRODUCER266)
REG266=pin(RUNTIME266/"cadence-registration.json",
           "1d905246e4d3ff5a8b6c70d006aae2d20811ef13dcb0ba78a27e99bb4670673e")
IID266="b2a851cce4094015bf98df5d67debdb2"
WATCHER266=pin(RUNTIME266/"terminal-watcher.json",
           "fd44bebf9b347d844027f394b0f94658d282561022b0f75cf91b788284ce67a5")
RUNTIME230=V/"horizon230-99698428-retained-disk-dec12-v2"
REG230=pin(RUNTIME230/"cadence-registration.json",
           "bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5")
FAILED230=pin(RUNTIME230/"terminal.json",
           "627aa03cd6bb0d75645f614b74e21939c4f88e530f6421c174a534e372d012c2")
EXIT230=pin(RUNTIME230/"exit/pid1-exit.json",
           "f4e1464fc8bf9c850bae4c889ac25bf679118ee88e6c0cc9ea9f7b58de3ccd4b")


MISMATCH230=pin(Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g")/
    "230-execution-mismatch-99695961-v1021-dec12-v1.json",
    "ed457b36d441c7493b9ab7213feb862df0dd8b870a10d0bcb4b1f8c1178ec7a4")


def refusal(body):
    assert body["terminal"]==FAILED230 and body["registration"]==REG230 and body["verified_installation"]==INSTALL
    assert body["pid1_exit"]==EXIT230 and body["mismatch_slot"]==99695961
    assert body["entry"]==body["transaction"]==383
    assert body["dispatch_admitted"] is body["verification_started"] is body["publication_authorized"] is False
    assert body["physically_drained"] is body["original_guard_drained"] is True
    assert "Custom(2)" in body["producer_failure"]["MESSAGE"] and body["signature"] in body["producer_failure"]["MESSAGE"]
    unit="foundation-230-99698428-retained-verification-dispatch-v2.service"
    failure=body["refusal"]
    assert failure["_SYSTEMD_UNIT"]==unit and failure["_SYSTEMD_INVOCATION_ID"]=="79a3d74a4b44417a881ee99261b76138"
    assert FAILED230["sha256"] in failure["MESSAGE"] and "check-retained230-99698428-poh-terminal" in failure["MESSAGE"]
    owners=body["exit_evidence"]
    assert len(owners)==6 and owners[unit]["InvocationID"]==failure["_SYSTEMD_INVOCATION_ID"]
    assert owners[unit]["ActiveState"]=="failed" and owners[unit]["Result"]=="exit-code"
    for row in owners.values():
        assert row["MainPID"]==row["ControlPID"]=="0" and row["ControlGroup"]==row["Job"]==""
    return MISMATCH230


def failed230():
    t=bound(FAILED230)
    e=bound(EXIT230)
    assert t["pid1_exit"]==EXIT230 and t["launch"]==e["launch"]==REG230
    assert t["state"]=="failed-needs-repair" and t["private_output"] is None
    assert t["producer_drained"] is t["guard_drained"] is True and t["publication_authorized"] is False
    p=e["properties"]
    assert p["ActiveState"]=="failed" and p["Result"]=="exit-code" and p["ExecMainStatus"]=="1"
    assert p["MainPID"]==p["ControlPID"]=="0" and p["ControlGroup"]==p["Job"]==""
    assert p["InvocationID"]==e["producer_invocation"]==t["invocation_id"]=="3f780e3592e74c52b5a00d43f6e3ca02"
    assert str(t["producer_pid"])==p["ExecMainPID"]=="3677546"
    assert p["Id"]==t["unit"]=="horizon-qualify-230-99698428-retained-disk-v2.service"
    refusal(bound(MISMATCH230))
    return FAILED230


def capacity_source():
    p=HERE/"current_capacity.py"
    assert HERE==CURRENT/"compiler" or HERE.parent.parent==V and HERE.name=="controls"
    return runpy.run_path(str(p))


def issuers():
    r=capacity_source()["registration"]("264",REG264,bound(REG264))
    assert (r["invocation_id"],r["main_pid"],r["process_start_ticks"])==(IID264,252497,24994286)
    w=bound(WATCHER264)
    assert w["registration"]==REG264 and w["private_verification_installed"]==pin(VERIFY264/"installation.json",
        "fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5")
    v=bound(INSTALLED264)
    assert v["switched"] is v["original_files_unchanged"] is v["original_link_retained"] is True
    assert v["publication_authorized"] is v["admission_issued"] is v["unit_started_by_operator"] is False
    assert v["scope"]==DISPATCH264
    s=bound(DISPATCH264)
    assert s["private"]==BUILD266 and s["published"]==PUBLIC266 and s["roster_release"]==RELEASE
    assert s["native"]==ACCEPTED["native"] and s["fleet"]==ACCEPTED["fleet"]
    assert s["worker_scope"]==SCOPE264 and s["guarded_replay_profile"]==r["profile"]
    assert s["actor"]==pin(NEW264/"verify-private.py",ACTOR264_SHA)
    p=bound(PACKET264)
    roles=dict(roster=ACCEPTED["native"],fleet=ACCEPTED["fleet"],collector=ACCEPTED["collector"])
    assert p["native_builds"]==roles|dict(collector=COLLECTOR264)
    assert p["dispatcher_scope"]==DISPATCH264 and p["verified_installation"]==INSTALLED264
    assert p["dispatcher_installation"]==v["installation"] and p["dispatcher_actor"]==s["actor"]
    assert p["retained264_114149276_startup3"]["collector"]==w["artifact"]
    assert p["admission_issued"] is p["publication_authorized"] is False
    assert (p["candidate_memory_bytes"],p["candidate_home_bytes"])==(158376919040,530562678784)
    h=bound(HANDOFF266)
    x=bound(PACKET266)
    assert h["release"]==PACKET266 and h["source_revision"]==x["operator_revision"]==BUILD266
    assert h["installation"]==INSTALLED266 and h["scope"]==SCOPE266
    assert h["native_builds"]==x["native_builds"]==roles
    assert h["producer_admitted"] is h["publication_authorized"] is False
    assert h["check"]["worker_started"] is h["check"]["admission_issued"] is False
    assert x["admission_issued"] is x["publication_authorized"] is False
    assert h["check"]["startup_scope_verified"] is True
    assert p["roster"]==x["roster"]==bound(RELEASE)["roster"]
    assert p["fleet"]==x["fleet"]==bound(ACCEPTED["fleet"])["artifact"]
    m=bound(INSTALLED266)
    sc=bound(SCOPE266)
    assert m["scope"]==SCOPE266 and m["actor"]==sc["actor"] and sc["roster_release"]==PACKET266
    assert m["source_revision"]==sc["actor_revision"]==BUILD266 and sc["verification_roster"]==ACCEPTED["native"]
    assert sc["guarded_replay_profile"]==x["retained266_115167580"]["profile"]
    doc=capacity_source()["registration"]("266",REG266,bound(REG266))
    assert (doc["invocation_id"],doc["main_pid"],doc["process_start_ticks"])==(IID266,270433,25021013)
    assert doc["dispatch_release"]==PACKET266 and doc["private_verification_installed"]==SCOPE266
    watcher=bound(WATCHER266)
    assert watcher["registration"]==REG266 and watcher["private_verification_installed"]==SCOPE266
    assert watcher["artifact"]==x["retained266_115167580"]["collector"]
    assert watcher["watcher"]["InvocationID"]=="e342232fb7784a81a360ae5025121463"
    assert w["watcher"]["InvocationID"]=="3ed60fd6a26d45868fa73bcfb0dfacec"
    return dict(failed230=failed230(),registration266=REG266,dispatch264=INSTALLED264,producer264=PACKET264,registration264=REG264,retained_collector264=COLLECTOR264,
                handoff266=HANDOFF266,producer266=PACKET266,installation266=INSTALLED266)


def report_fields(reference,c,obs,fleet,accepted,now):
    assert accepted==ACCEPTED
    path=Path(reference['path'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert path.parent.parent==DIAGNOSTICS and path.name=='completion.json' and match and int(match[1])>=1022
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


REGISTRATIONS={"264":REG264,"266":REG266}
VERIFY_PATHS={"264":str(VERIFY264),"266":str(VERIFY266)}
ACTIVATION=dict(builds=ACCEPTED,registrations=REGISTRATIONS,verified_installation=INSTALLED264,producer_release=PACKET264)
CURRENT_EVIDENCE={
    "264":[REG264,WATCHER264,INSTALLED264,PACKET264,DISPATCH264,SCOPE264],
    "266":[REG266,WATCHER266,HANDOFF266,PACKET266,INSTALLED266,SCOPE266]}
CURRENT_ROUTES={
    "264":dict(registration=REG264,dispatcher_scope=DISPATCH264,dispatcher_actor=pin(NEW264/"verify-private.py",ACTOR264_SHA),
        verified_installation=INSTALLED264,producer_release=PACKET264,worker_scope=SCOPE264,retained_collector=COLLECTOR264),
    "266":dict(registration=REG266,watcher=WATCHER266,handoff=HANDOFF266,release=PACKET266,
        installation=INSTALLED266,scope=SCOPE266)}
CURRENT_CONTROL_FIELDS=dict(builds=ACCEPTED,release=RELEASE,registry=CURRENT_REGISTRY,
    drains={k:pin(V/(ROOT266+k)/"verified-drain.json",v[1]) for k,v in CURRENT_PINS.items()},
    launches={k:pin(V/(ROOT266+k)/"launch.json",v[2]) for k,v in CURRENT_PINS.items()},
    build=BUILD266,restored=RESTORE266,published=PUBLIC266,compiled_paths=871,published_paths=928,
    all_native_inputs_match_fleet_revision=True,all_compiled_inputs_match_current_tip=True,
    all_compiled_inputs_at_same_paths=False)


def current_fields(cfg):
    p=cfg["retained266"]
    assert p["activation"]==ACTIVATION and p["registrations"]==REGISTRATIONS and p["builds"]==ACCEPTED
    assert set(p["receipts"])==REGISTRATIONS.keys()
    assert cfg["retained212"]["builds"]==PRIOR_ACCEPTED and cfg["live_diagnostics"]["230"]==REG230
    review=p["review"]
    assert review["tip"]==cfg["retained212"]["review"]["tip"] and re.fullmatch("[0-9a-f]{40}",review["tip"])
    assert all(review[k]==v for k,v in CURRENT_CONTROL_FIELDS.items())
    for e,item in CURRENT_ROUTES.items():
        actual=p["receipts"][e]
        assert cfg["verification_states"][e]==VERIFY_PATHS[e] and cfg["live_diagnostics"][e]==REGISTRATIONS[e]
        assert all(actual[k]==v for k,v in item.items())
        assert all(r in actual["evidence"] for r in CURRENT_EVIDENCE[e])
        assert all(r in cfg["evidence_additions"][e] for r in [
            *ACCEPTED.values(),*review["drains"].values(),*review["launches"].values(),RELEASE,CURRENT_REGISTRY,
            *actual["evidence"]])
    return p


def current_plan(plan,packet):
    for epoch,ref in REGISTRATIONS.items():
        row,=[d for d in plan["diagnostics"] if d["epoch"]==int(epoch)]
        assert row["launch_receipt"]==ref and row["unit"]==bound(ref)["unit"]
        evidence=plan["gates"][epoch]["evidence"]
        assert all(r in evidence for r in [ref,*ACCEPTED.values(),*packet["receipts"][epoch]["evidence"]])


def configuration(cfg):
    assert {k:cfg[k+"_acceptance"] for k in ACCEPTED}==ACCEPTED
    assert cfg["after212_dispatch230"]==dict(AFTER,verified_installation=INSTALL)
    assert cfg["retained212"]["registration"]==cfg["live_diagnostics"]["212"]==REG212
    assert cfg["retained212"]["review"]["release"]==PRIOR_RELEASE
    dispatch=cfg["joint_review"]["combined"]["dispatch230"]["after212"]
    assert dispatch["verified_installation"]==INSTALL and dispatch["dispatcher_scope"]==SCOPE
    assert dispatch["dispatcher_actor"]==pin(SEPARATE/"verify-private.py",DISPATCH)
    assert cfg["delivery253"]["claim"]==CLAIM
    assert cfg["joint_review"]["upload_controls253"]["private"]==A["DELIVERY"]
    return current_fields(cfg)


def report(reference,accepted,now):
    c=bound(reference)
    obs=bound(c["observer"])
    fleet=bound(c["fleet"])
    deadline=report_fields(reference,c,obs,fleet,accepted,now)
    assert Path(c["configuration"]["path"])==Path(reference["path"]).with_name("reporting-config.json")
    packet=configuration(bound(c["configuration"]))
    assert Path(fleet["plan"])==Path(reference["path"]).with_name("fleet-plan.json")
    plan=bound(pin(fleet["plan"],fleet["plan_sha256"]))
    assert plan["observer"]==c["observer"] and plan["output"]==c["fleet"]["path"]
    current_plan(plan,packet)
    assert CLAIM in plan["gates"]["253"]["evidence"]
    assert pin(V/"horizon253-current-reader-delivery-v1/launch.json",
               "900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c") in plan["gates"]["253"]["evidence"]
    assert CLOSED229 in plan["gates"]["229"]["evidence"]
    assert bound(CLOSED229)["strict_overlap_verified"] is True
    return deadline
