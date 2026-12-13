"""Bind the complete current delivery and replay roster before a single private fixture."""
from datetime import datetime
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I,H,KIT=C['I'],C['H'],C['KIT']

BASE='80806157abdc070eb0f4eb73958a1e9f116cf25f'
DONOR=C['PACKAGE'].with_name('epoch229_postincident_v1050_v4')
OWN=('contract.py','admission.py','actor.py','qualify.py','evidence.py','lifecycle.py',
     'pricing.py','prepare.py')
HASH=H['digest']
LIFECYCLE='bde235e3cf6ab2d4cd06cc30ff66fc7f6d374438aeedce1e994c541dffc06247'
SWITCHES=('3052c7210904fe97269ca3de6faaa3789ff2b23ffa7c0f46adf7316f51b3d66a',
          '38477df3e0dc38758887bdd09aa44c6be3a348a844ffa35ba9482d1ad06a374f',
          'd2d89cc09443a9c0d5e3e93694d89c98d61de21123dba467d37b70eaa44c3021')
REJECTION_FILES={
    'jetstreamer-node/src/main.rs':'2e45873cef7f3f040d02d1fa617e2dc80328611cf64d7ee10bef3c936402cafb',
    'jetstreamer-node/src/called_program_demotion.rs':'0b85106b80f2ce215709316d4a5e0fa4c16bd42472de9b3cceff83926f8576ab',
    'jetstreamer-node/build.rs':'3a5d1fa4a605df58cff1949d777343f58e3a455910fb143c99c3d9323953b6ba',
    'jetstreamer-node/Cargo.toml':'280b124c9d7eedccfd9d86453411b522b6dd05d05721c1d3c65a15381aa4ba8f'}


def previous(read):
    # Authenticate the entire V4 operator before importing its independent
    # evidence checker. Never use its launch or fixture entrypoints.
    d=read(C['V4_DRAIN'])
    assert d['owner']['InvocationID']=='ebfd724c146546129e14b9ada4d3e957'
    assert d['request']==C['at'](C['PRIOR']/'request.json','7852fa2d973c626d7d23fad1626c356e45ad6f481af3e4d345a2247b73f52f77')
    assert d['seal']==C['at'](C['PRIOR']/'deployment-seal-receipt.json','1bc5673287d7c9b0d502e6f33ce1e6d95515abb1de588356664159ba90f122ae')
    prior=read(d['request'])
    paths=prior['operator_hashes']
    assert len(paths)==35
    if C['CHECKOUT']:
        donor=HERE.parents[2]/DONOR
        for leaf in ('admission.py','contract.py','qualify.py','receipts.py','history.py','history.json','mount_namespace.py','donors.json'):
            assert HASH((donor/leaf).read_bytes())==paths[leaf]
    else:
        donor=C['PRIOR']
        for leaf,digest in paths.items():
            assert Path(leaf).name==leaf and leaf.endswith(('.json','.py'))
            assert trusted(donor/leaf)==C['at'](donor/leaf,digest)
    v=runpy.run_path(str(donor/'receipts.py'))
    assert v['verify'](d,read)==d
    assert H['pins']()['profile']==C['OLD_PROFILE']
    return d,prior,runpy.run_path(str(donor/'admission.py'))


def source_set(root):
    own=root/C['PACKAGE']
    v4=root/DONOR
    raw=(v4/'donors.json').read_bytes()
    assert HASH(raw)==C['SOURCE']
    donors=json.loads(raw)
    assert len(donors)==25 and set(donors).intersection(OWN)=={'pricing.py'}
    files={}
    for name,info in donors.items():
        src=root/info['file']
        original=src.read_bytes()
        assert HASH(original)==info['sha256']
        if name=='pricing.py':
            assert original.count(b'CPUS={38,44}')==1
            assert original.replace(b'CPUS={38,44}',b'CPUS={0,1,2,3,4,5,6,7}')==(own/name).read_bytes()
            continue
        if name=='mount_namespace.py':
            assert original.count(b'retained-disk-v1-worker-eof')==1
            assert original.replace(b'retained-disk-v1-worker-eof',b'retained-disk-v1')==(v4/name).read_bytes()
            src=v4/name
        files[name]=src
    files.update({name:v4/name for name in ('history.py','history.json')})
    files['current256.py']=own.with_name('epoch229_after256_v1049')/'current256.py'
    files['lifecycle256.py']=own.with_name('epoch256_peer_lifecycle_v1')/'lifecycle256.py'
    assert HASH(files['lifecycle256.py'].read_bytes())==LIFECYCLE
    assert set(files).isdisjoint(OWN) and len(files)==28
    return files|{name:own/name for name in OWN}


def bridge(git,tip):
    _,_,previous_operator=previous(I['read'])
    detail=previous_operator['bridge'](git,tip)
    inputs={p:HASH(git('show',H['PARENT_REV']+':'+p)) for p in REJECTION_FILES}
    assert inputs==REJECTION_FILES
    return dict(detail,rejection_files=inputs,rejection=C['rejection']())


def published(root,revision):
    assert root.is_absolute() and root.resolve(strict=True)==root
    def git(*args,request=None):
        return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args],
                                       input=request,timeout=60,env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})
    C['exact'](revision,40)
    tip=C['exact'](git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip(),40)
    assert git('rev-parse','HEAD').decode().strip()==revision and not git('status','--porcelain','--untracked-files=all')
    for ancestor,descendant in ((BASE,revision),(H['PARENT_REV'],revision),(revision,tip)):
        git('merge-base','--is-ancestor',ancestor,descendant)
    files=source_set(root)
    hashes={}
    for name,path in files.items():
        assert path.resolve(strict=True)==path
        rel=str(path.relative_to(root))
        data=path.read_bytes()
        assert data==git('show',revision+':'+rel)==git('show',tip+':'+rel),rel
        hashes[name]=HASH(data)
    assert hashes['history.json']==H['PIN_SHA']
    return hashes,bridge(git,tip),tip


def trusted(path):
    row=I['identity'](path)
    assert row['uid']==0 and not row['mode']&0o222 and 0<row['size']<=512<<20
    return I['ref'](path)


def success(unit,iid,cursor,boot):
    assert boot.replace('-','')==H['BOOT'].replace('-','')
    assert I['closed'](unit) and I['props'](unit,['ActiveState'])==dict(ActiveState='inactive')
    event=json.loads(I['run']('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
    assert event['__CURSOR']==cursor and event['UNIT']==unit and event['INVOCATION_ID']==iid
    assert event['_BOOT_ID']==boot.replace('-','') and event['_PID']=='1' and event['_UID']=='0'
    assert event['MESSAGE'].endswith('Deactivated successfully.')
    return event



def binding(j,read,completion253=None,shipment256=None):
    assert shipment256 is None or completion253 is not None
    activation=read(read(j['HISTORY'])['configuration'])['joint_91692166']['activation']
    args=[activation[k]['sha256'] for k in j['A']['KEYS']]
    old=dict(schema='foundation-227-eof5-joint-controls-binding-v2',
             activation=j['A']['arguments'](*args,completion253),release=j['G']['PRIOR_RELEASE'])
    return j['checked'](j['binding'](old,*SWITCHES,shipment256))


def window(pair,now):
    assert pair['version']>=1050 and pair['publication_authorized'] is False
    end=datetime.fromisoformat(pair['deadline'].replace('Z','+00:00')).timestamp()
    assert end-1800<=now<end-C['WALL']-C['RESERVE'],'stale report or insufficient headroom'
    return end


def report_lineage(pair,report,read):
    historical=H['pins']()
    assert pair['report']==report
    x=pair['scope_bindings']
    release=x['roster_release']
    assert pair['version']>=1050 and pair['publication_authorized'] is False
    top=read(report)['controls']
    original=read(historical['report'])['controls']
    if release==C['RELEASE']:
        assert top==original
    else:
        shared=helpers()
        assert shared['scope'](pair['activation'],read)==x and top==pair['sampled_controls']
        assert top in (original,{role:x[role] for role in original})
    assert pair['roster']==read(release)['roster']
    fleet=read(read(report)['fleet'])
    H['observed_units'](fleet['unit_census'])
    assert [x['state'] for x in fleet['epochs'] if x['epoch']==229]==['failed-needs-repair']
    for _ in range(pair['version']-1048):
        report=read(read(report)['configuration'])['previous_completion']
    assert report==historical['report']



def helpers():
    path=HERE.with_name('epoch256_peer_lifecycle_v1') if C['CHECKOUT'] else HERE
    src=path/'lifecycle256.py'
    assert HASH(src.read_bytes())==LIFECYCLE
    j=runpy.run_path(str(src))
    assert j['K']['RELEASE']==C['RELEASE'] and j['K']['BUILDS']==H['read'](H['pins']()['report'])['controls']
    assert j['RELEASE']['sha256']=='3148ea00c5136e2cd087b56334929d608428b77d4a4a44eb6684030bd51a1793'
    if not C['CHECKOUT']:
        assert j['P']['CPUS']==C['CPUS']
    return j


def selected(request,read):
    b=request['control_activation']
    j=helpers()
    assert j['checked'](b)==b and all(b['switches'][e]['sha256']==v for e,v in zip(('212','266'),SWITCHES[1:],strict=True))
    assert request['release']==j['scope'](b,read)['roster_release']==j['RELEASE']
    return j


def review(j,report,root,activation):
    pair=j['validate'](activation,report,root,I['read'],trusted,success)
    assert pair['activation']==activation
    report_lineage(pair,report,I['read'])
    assert pair['peer264']['closed']==j['CLOSURE264']
    window(pair,time.time())
    return pair


def census(j,pair):
    x=pair['scope_bindings']
    release=I['read'](x['roster_release'])
    assert release['build']==x['native']
    assert x==j['scope'](pair['activation'],I['read'])
    private=j['PRIVATE']
    b=I['read'](release['build'])
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['source_revision']==b['source_revision']==private
    assert release['roster']==pair['roster']==b['artifact']==trusted(b['artifact']['path'])
    launch=I['read'](b['launch'])
    assert b['invocation_id']==launch['owner']['InvocationID']
    success(I['read'](launch['admission'])['unit'],b['invocation_id'],b['pid1_success'],H['BOOT'])
    folder=C['V']/('horizon262-foundation-roster-229-parent-rehearsal-'+str(time.time_ns()))
    assert not os.path.lexists(folder)
    window(pair,time.time())
    raw=I['run'](release['roster']['path'],folder,'--active-census-ready-226',timeout=100)
    receipt=json.loads(raw)
    assert receipt==trusted(folder/'roster.json')
    return receipt,I['read'](receipt)


def unpinned(get=os.sched_getaffinity):
    assert get(0)==set(range(128)), 'full controller affinity required through complete fit'


def fit_fields(fit):
    assert fit['cpus']==list(range(8)) and fit['siblings']==list(range(64,72))
    assert fit['ram_bytes']==C['RAM'] and fit['persistent_bytes']==C['DISK']
    assert fit['registered_controller_227'] is None
    assert all(fit['margins'][k]>=0 for k in ('available_ram','hard_ram','disk'))
    assert min(fit['margins'].values())>=0


def fit_then_pin(price,get=os.sched_getaffinity,set_mask=os.sched_setaffinity):
    unpinned(get)
    result=price()
    unpinned(get)
    fit_fields(result)
    set_mask(0,C['CPUS'])
    assert get(0)==C['CPUS']
    return result


def price(j,pair,basis):
    assert HERE==KIT and os.geteuid()==0
    window(pair,time.time())
    j['J']['fresh'](basis,time.time())
    fitter=runpy.run_path(str(HERE/'fit.py'))
    assert fitter['FITTER_SHA']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    args=(C['CPUS'],C['RAM'],C['DISK'])
    fit=fitter['live'](basis,KIT,*args)
    j['check_fit'](basis,fit,pair['report'],I['read'],*args,pair,I['props'])
    window(pair,time.time())
    return fit
