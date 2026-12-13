"""Select the reviewed E256 release. Keep each real peer phase in the live census."""
from pathlib import Path
import json
import os
import runpy
import time

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'inputs.py'))
C,M,I,A,X2=(X[k] for k in ('C','M','I','A','X2'))
PHASE=C['PHASES'][1]
HELPERS={'current256.py':('epoch229_after256_v1049','d21d619cfce23c37d3fa233b66f5290164aeae4f60591d6fcadb53e8e3bc18bb'),
         'lifecycle256.py':('epoch256_peer_lifecycle_v1','bde235e3cf6ab2d4cd06cc30ff66fc7f6d374438aeedce1e994c541dffc06247')}
V1050=C['ref']('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1050/completion.json',
               '0c0f9b06344c7a62c66d0bdf2913785c1009077dbc059118957789a643d51378')
SWITCHES={'212':'38477df3e0dc38758887bdd09aa44c6be3a348a844ffa35ba9482d1ad06a374f',
          '266':'d2d89cc09443a9c0d5e3e93694d89c98d61de21123dba467d37b70eaa44c3021'}


def module():
    for name,(package,digest) in HELPERS.items():
        path=(HERE.with_name(package) if X['CHECKOUT'] else HERE)/name
        assert path.resolve(strict=True)==path and M['sha'](path.read_bytes())==digest
    j=runpy.run_path(str(path))
    assert j['RELEASE']['sha256']=='3148ea00c5136e2cd087b56334929d608428b77d4a4a44eb6684030bd51a1793'
    if not X['CHECKOUT']:
        assert HERE==C['REHEARSAL'] and j['P']['CPUS']==set(C['EXCLUSIVE_CPUS'])
    return j


def helpers(tree,context,original,revision,tip):
    paths=X2['helper_paths'](tree,context)
    assert set(paths)==set(original['helpers']) and len(paths)==22
    for name,path in paths.items():
        assert M['sha'](path.read_bytes())==original['helpers'][name]
    for name,(package,digest) in HELPERS.items():
        relative=str(X['REL'].with_name(package)/name)
        path=tree/relative
        raw=path.read_bytes()
        assert name not in paths and path.resolve(strict=True)==path and M['sha'](raw)==digest
        assert raw==X['git'](tree,'show',revision+':'+relative)==X['git'](tree,'show',tip+':'+relative)
        paths[name]=path
    assert len(paths)==24
    return paths


def binding(j,completion253=None,shipment256=None,read=M['bound']):
    baseline=read(V1050)
    assert baseline['controls']==j['BUILDS']
    cfg=read(baseline['configuration'])
    generation=cfg['recovery_delivery256']['activation']
    assert generation==dict(qualified=j['QUAL'],shipment=None,
                           switches={e:C['ref'](j['SWITCH_PATHS'][e],v) for e,v in SWITCHES.items()})
    activation=cfg['joint_91692166']['activation']
    args=[activation[k]['sha256'] for k in j['A']['KEYS']]
    previous=dict(schema='foundation-227-eof5-joint-controls-binding-v2',
                  activation=j['A']['arguments'](*args,completion253),release=j['G']['PRIOR_RELEASE'])
    return j['checked'](j['binding'](previous,j['QUAL']['sha256'],SWITCHES['212'],SWITCHES['266'],shipment256))


def trusted(path):
    row=M['identity'](path)
    assert row['uid']==0 and not row['mode']&0o222 and 0<row['size']<=512<<20
    return I['ref'](path)


def success(unit,iid,cursor,boot):
    assert boot.replace('-','')==C['BOOT'].replace('-','')
    result=M['closed'](unit,iid,cursor,C['BOOT'])
    assert result['_UID']=='0'
    return result


def fields(j,report,pair,activation,tip,read=M['bound']):
    assert pair['report']==report and pair['activation']==activation and pair['publication_authorized'] is False
    assert pair['original']['checked_source']==tip and pair['peer264']['closed']==j['CLOSURE264']
    assert pair['version']>=1050 and pair['sampled_controls']==read(report)['controls']==j['BUILDS']
    assert pair['scope_bindings']==j['scope'](activation,read)
    assert pair['roster']==read(j['RELEASE'])['roster']
    assert set(pair['peer_states'])=={'212','266'}
    for _ in range(pair['version']-1050):
        report=read(read(report)['configuration'])['previous_completion']
    assert report==V1050


def review(j,report,tree,tip,activation):
    pair=j['validate'](activation,report,tree,M['bound'],trusted,success)
    fields(j,report,pair,activation,tip)
    controller=runpy.run_path(str(A['TOOLS']/'parent_source.py'))
    scope=controller['validate_published'](tree,tip,A['TOOLS']/'parent-sources.json',A['TOOLS']/'parent-source-lineage.json')
    assert scope['compiled_files']==3549 and scope['private_build']==C['PARENT_REVISION']
    assert controller['git'](tree,'rev-parse','origin/account-updates').decode().strip()==tip
    A['window'](pair,time.time())
    return pair


def census(j,pair):
    x=pair['scope_bindings']
    assert x==j['scope'](pair['activation'],M['bound'])
    release=M['bound'](x['roster_release'])
    b=M['bound'](x['native'])
    assert release['build']==x['native'] and b['tests_passed'] is True
    assert release['producer_admitted'] is release['publication_authorized'] is b['publication_authorized'] is False
    assert release['source_revision']==b['source_revision']==j['PRIVATE']
    assert release['roster']==pair['roster']==b['artifact']==trusted(b['artifact']['path'])
    launch=M['bound'](b['launch'])
    assert b['invocation_id']==launch['owner']['InvocationID']
    success(M['bound'](launch['admission'])['unit'],b['invocation_id'],b['pid1_success'],C['BOOT'])
    folder=C['V']/('horizon262-foundation-roster-231-99958116-actor-adjacent-v3-'+str(time.time_ns()))
    assert not os.path.lexists(folder)
    A['window'](pair,time.time())
    raw=I['run'](release['roster']['path'],folder,'--active-census-ready-226',timeout=100)
    receipt=json.loads(raw)
    assert receipt==trusted(folder/'roster.json')
    return receipt,M['bound'](receipt)


def check_fit(j,r,basis,pair):
    assert HERE==C['REHEARSAL'] and r['phase']==PHASE and os.geteuid()==0
    assert j['RELEASE']==r['release'] and j['BUILDS']==r['active_controls']
    assert pair['report']==r['report'] and pair['activation']==r['activation']
    for name,digest in r['helpers'].items():
        assert M['ref'](HERE/name)['sha256']==digest
    budget=C['budget'](PHASE)
    args=set(budget['cpus']),budget['ram_bytes'],budget['home_bytes']
    A['window'](pair,time.time())
    j['J']['fresh'](basis,time.time())
    fitter=runpy.run_path(str(HERE/'fit.py'))
    assert fitter['FITTER_SHA']==A['REPAIR']['FITTER']['sha256']
    fit=fitter['live'](basis,HERE,*args)
    j['check_fit'](basis,fit,r['report'],M['bound'],*args,pair,I['props'])
    A['window'](pair,time.time())
    return fit
