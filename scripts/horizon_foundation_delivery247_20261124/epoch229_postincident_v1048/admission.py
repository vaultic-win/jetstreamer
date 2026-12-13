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
BASE='0b895fb944f9c517e9774e39d1cb76a4093b6e81'
BRIDGE='100c7f16c3eb9da7a634edb6650ccdc5d321f26462a999c8dc598f0cb06c98e4'
LINEAGE=C['PACKAGE'].with_name('epoch229_99001853_parent_worker')
OWN=('contract.py','history.py','history.json','donors.json','admission.py','actor.py','qualify.py',
     'receipts.py','pricing.py','mount_namespace.py','prepare.py')
HASH=H['digest']
DONOR=C['PACKAGE'].with_name('epoch227_98265248_startup_v7_aftereof5_postguardfailure')


def source_set(root):
    own=root/C['PACKAGE']
    raw=(own/'donors.json').read_bytes()
    assert HASH(raw)==C['SOURCE']
    donors=json.loads(raw)
    assert len(donors)==25 and {k for k in donors if k in OWN}=={'pricing.py','mount_namespace.py'}
    for name,info in donors.items():
        original=(root/info['file']).read_bytes()
        assert HASH(original)==info['sha256']
        if name in OWN:
            old,new=(b'CPUS={38,44}',b'CPUS={0,6}') if name=='pricing.py' else (
                b'retained-disk-v1-worker-eof',b'retained-disk-v1')
            assert original.count(old)==1
            assert original.replace(old,new)==(own/name).read_bytes()
    files={k:root/v['file'] for k,v in donors.items() if k not in OWN} | {k:own/k for k in OWN}
    assert len(files)==34
    return files | {'current256.py':own.with_name('epoch229_after256_v1049')/'current256.py'}


def bridge(git,tip):
    """Authenticate private E229 executable sources and every restored canonical alias."""
    doc=git('show',tip+':'+str(LINEAGE/'bridge.json'))
    assert HASH(doc)==BRIDGE
    m=json.loads(doc)
    assert m['core']==H['PARENT_REV'] and len(m['paths'])==13
    expected={}
    for role in ('worker','parent'):
        content=git('show',tip+':'+str(LINEAGE/(role+'-sources.json')))
        group=m['source_groups'][role]
        assert HASH(content)==group['sha256']
        rows=json.loads(content)
        if role=='parent':
            assert rows['source_revision']==H['PARENT_REV']
            rows=rows['parent_sources']
        assert len(rows)==group['files'] and sum(r['bytes'] for r in rows)==group['bytes']
        for row in rows:
            assert expected.setdefault(row['file'],row['sha256'])==row['sha256']
    moved=m['paths']
    assert len(expected)==1014 and moved.keys()<=expected.keys()
    shared={moved[k]['published'] if k in moved else k:v for k,v in expected.items()}
    assert len(shared)==1014 and all(moved[k]['compiled']==expected[k] for k in moved)
    prior={k:x['original'] for k,x in moved.items()}
    # Published presence support changed after this compiler. The exact compiled
    # bytes were retained beside the candidate-specific aliases.
    presence='jetstreamer-node/src/epoch212_presence.rs'
    alias=str(LINEAGE/'core-bytes'/str(presence+'.blob'))
    assert shared[alias]==moved[presence]['compiled']=='ea32e4574fa1af3a7e055d2d62336d1c94f3f81344e4cb09a33969d254846d5a'
    original=str(LINEAGE.with_name('epoch227_98265248_namespace_v4_after212')/'epoch212_presence.rs.blob')
    assert prior[presence]=='2b00ee306ca232cd6a30fdfb55a5e82e9738511be7374d93bf274cedf061f530'
    assert prior.keys().isdisjoint(shared.keys())
    current=shared|prior|{presence:'ee384fb738878ae4299a4d9141039b331b40845ce2ad9b743efe8ad7cc63b455',
                          original:prior[presence]}
    for revision,table in ((m['base'],prior),(m['core'],expected),(tip,current)):
        for first in range(0,len(table),32):
            files=sorted(table)[first:first+32]
            assert all(not Path(k).is_absolute() and '..' not in Path(k).parts and not set('\n\r:\0').intersection(k) for k in files)
            buf=BytesIO(git('cat-file','--batch',request=''.join(revision+':'+k+'\n' for k in files).encode()))
            for k in files:
                _,kind,count=buf.readline().split()
                assert kind==b'blob' and HASH(buf.read(int(count)))==table[k],k
                assert buf.read(1)==b'\n'
            assert not buf.read(1)
    return dict(source=m['core'],manifest=BRIDGE,verified_files=len(expected),restored_paths=len(moved),additional_presence_alias=alias)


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


def binding(j,read,completion253=None,recovery256=None,shipment256=None):
    activation=read(read(j['HISTORY'])['configuration'])['joint_91692166']['activation']
    args=[activation[k]['sha256'] for k in j['A']['KEYS']]
    previous=dict(schema='foundation-227-eof5-joint-controls-binding-v2',
                  activation=j['A']['arguments'](*args,completion253),release=j['G']['PRIOR_RELEASE'])
    if recovery256 is not None:
        assert len(recovery256)==3 and 'RELEASE_PATH' in j
        return j['checked'](j['binding'](previous,*recovery256,shipment256))
    assert shipment256 is None and 'RELEASE_PATH' not in j
    return j['checked'](j['binding'](previous))


def window(pair,now):
    assert pair['version']>=1048 and pair['publication_authorized'] is False
    end=datetime.fromisoformat(pair['deadline'].replace('Z','+00:00')).timestamp()
    assert end-1800<=now<end-C['WALL']-C['RESERVE'],'stale report or insufficient headroom'
    return end


def report_lineage(pair,report,read):
    historical=H['pins']()
    assert pair['report']==report
    x=pair['scope_bindings']
    release=x['roster_release']
    assert pair['version']>=1048 and pair['publication_authorized'] is False
    top=read(report)['controls']
    original=read(historical['report'])['controls']
    if release==C['RELEASE']:
        assert top==original
    else:
        shared=helpers(True)
        assert shared['scope'](pair['activation'],read)==x and top==pair['sampled_controls']
        assert top in (original,{role:x[role] for role in original})
    assert pair['roster']==read(release)['roster']
    fleet=read(read(report)['fleet'])
    H['observed_units'](fleet['unit_census'])
    assert [x['state'] for x in fleet['epochs'] if x['epoch']==229]==['failed-needs-repair']
    for _ in range(pair['version']-1048):
        report=read(read(report)['configuration'])['previous_completion']
    assert report==historical['report']


def helpers(after256=False):
    # The 22 roster helpers are staged from the same accepted source. The
    # only pricing change selects CPUs 0 and 6. All original stages remain.
    path=HERE.parents[2]/DONOR if C['CHECKOUT'] else HERE
    if after256:
        adapter=HERE.with_name('epoch229_after256_v1049') if C['CHECKOUT'] else HERE
        j=runpy.run_path(str(adapter/'current256.py'))
        prior=j['K']
    else:
        j=prior=runpy.run_path(str(path/'current266.py'))
    assert prior['RELEASE']==C['RELEASE'] and prior['BUILDS']==H['read'](H['pins']()['report'])['controls']
    if not C['CHECKOUT']:
        assert j['P']['CPUS']==C['CPUS']
    return j


def selected(request,read):
    b=request['control_activation']
    j=helpers(b['schema']=='foundation-current256-after266-controls-binding-v1')
    j['checked'](b)
    if 'RELEASE_PATH' in j:
        assert request['release']==j['scope'](b,read)['roster_release']
    else:
        assert request['release']==C['RELEASE']==b['release']
    return j


def review(j,report,root,activation):
    if 'RELEASE_PATH' not in j:
        helpers(True)['recorded'](None,activation['activation']['staged'])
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
    if 'RELEASE_PATH' in j:
        assert x==j['scope'](pair['activation'],I['read'])
        private=j['PRIVATE']
    else:
        assert x['roster_release']==C['RELEASE'] and x['native']==j['BUILDS']['native']
        private=j['G']['PRIVATE']
    b=I['read'](release['build'])
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['source_revision']==b['source_revision']==private
    assert release['roster']==pair['roster']==b['artifact']==trusted(b['artifact']['path'])
    launch=I['read'](b['launch'])
    assert b['invocation_id']==launch['owner']['InvocationID']
    success(I['read'](launch['admission'])['unit'],b['invocation_id'],b['pid1_success'],H['BOOT'])
    folder=C['V']/('horizon262-foundation-roster-229-postincident-view-'+str(time.time_ns()))
    assert not os.path.lexists(folder)
    window(pair,time.time())
    raw=I['run'](release['roster']['path'],folder,'--active-census-ready-226',timeout=100)
    receipt=json.loads(raw)
    assert receipt==trusted(folder/'roster.json')
    return receipt,I['read'](receipt)


def unpinned(get=os.sched_getaffinity):
    assert get(0)==set(range(128)), 'full controller affinity required through complete fit'


def fit_fields(fit):
    assert fit['cpus']==[0,6] and fit['siblings']==[64,70]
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
