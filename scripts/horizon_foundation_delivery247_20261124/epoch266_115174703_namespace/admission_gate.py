"""Use the V3 admitted joint release and its full fitter separately for both namespace phases."""
import datetime,json,re,runpy,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
C=json.loads((HERE/'contract.json').read_bytes())
CPUS={60,61}
RAM=3<<30
DISK=144<<20
DURATION=90
HEADROOM=90

def operator_members(files):
    # All support modules except the CPU pair come from the exact V3 admission.
    expected={k:C['source_members'][k] for k in C['control_sources']}
    expected['pricing.py']=C['adapted_pricing']
    assert len(expected)==16
    for name,digest in expected.items():
        assert files[name]['sha256']==digest,name
        if name!='pricing.py':
            assert files[name]['source_path']==C['control_sources'][name]
        else:
            assert files[name]['source_path']=='scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_namespace/pricing.py'
    assert expected['staged253.py']=='a35a87fc72babe5e44bbd9d4ea5acad194d77fae8ca5fc9539e292b2870cd045'
    assert expected['account_controller.py']=='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'

def request(report,completion253=None):
    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([1-9][0-9]*)/completion\.json',report['path'])
    assert match and int(match[1])>=1040 and set(report)=={'path','sha256'}
    assert re.fullmatch('[0-9a-f]{64}',report['sha256']) and int(report['sha256'],16)
    if int(match[1])==1040:assert report==C['source_report']
    if completion253 is not None:assert re.fullmatch('[0-9a-f]{64}',completion253) and int(completion253,16)
    return dict(report=report,release=C['release'],native=C['native'],fleet=C['fleet'],completion253=completion253,**C['controls'])

def deadline(pair,now):
    value=datetime.datetime.fromisoformat(pair['deadline'].replace('Z','+00:00'))
    assert value.utcoffset()==datetime.timedelta(0)
    assert now+DURATION+HEADROOM<value.timestamp(),'defer to the next accepted observation'
    return value.timestamp()

def ops():
    # A flat sealed package provides the authenticated sources for all imports.
    assert HERE.name in ('horizon266-115174703-retained-workerless-dec13-v1','horizon266-115174703-retained-worker-eof-dec13-v1')
    a=runpy.run_path(str(HERE/'admit.py'))
    assert a['controls'].P['CPUS']==CPUS and a['FIT']['FITTER_SHA']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    return a

def authenticate(binding):
    selected=binding['controls']
    report=selected['report']
    assert selected==request(report,selected['completion253'])
    a=ops()
    j=a['controls']
    refs=j.arguments(*j.ACTUAL,completion253=selected['completion253'])
    assert all(refs[k]==selected[k] for k in j.KEYS)
    # Recheck the original twenty sealed compiler members, published source
    # manifests and original compiler closure without running the compiler.
    _,manifest=a['source_check'](C['source_plan'])
    read,ref,success=a['bound'],a['trusted'],a['success']
    assert manifest==read(C['source_manifest'])
    accepted=read(C['acceptance'])
    success(a['UNIT'],C['invocation'],accepted['pid1_success'],j.I['BOOT'])
    pair=j.validate(refs,report,Path(binding['namespace_worktree']),read,ref,success)
    assert pair['scope_bindings']['roster_release']==selected['release']
    assert pair['scope_bindings']['native']==selected['native'] and pair['scope_bindings']['fleet']==selected['fleet']
    assert pair['roster']==read(selected['release'])['roster']==ref(pair['roster']['path'])
    assert pair['activation']==refs and pair['report']==report
    deadline(pair,time.time())
    return pair

def native_quote(pair):
    a=ops()
    image=pair['roster']
    assert a['trusted'](image['path'])==image
    path=Path('/var/lib/jetstreamer')/('horizon262-foundation-roster-266-retained-115174703-namespace-'+str(time.time_ns()))
    proof=json.loads(a['run']([image['path'],str(path),'--active-census-ready-226']))
    basis=a['bound'](a['controls'].exact(proof,path/'roster.json'))
    return proof,basis

def fit(pair,proof,basis):
    a=ops()
    j=a['controls']
    assert a['bound'](proof)==basis
    j.fresh(basis,time.time())
    result=a['FIT']['live'](basis,HERE,CPUS,RAM,DISK)
    j.check_fit(basis,result,pair['report'],a['bound'],CPUS,RAM,DISK,pair,a['props'])
    deadline(pair,time.time())
    return dict(census=proof,release=C['release'],margins=result['margins'],held_ram_fit=result,
                minimum_free_bytes=basis['capacity']['required_disk_bytes'],memory=RAM,disk=DISK,
                qualified_controls=pair,publication_authorized=False)

def prestart(pair,basis):
    a=ops()
    deadline(pair,time.time())
    a['controls'].fresh(basis,time.time())
