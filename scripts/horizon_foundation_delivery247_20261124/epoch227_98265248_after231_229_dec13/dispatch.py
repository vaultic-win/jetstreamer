"""Joint E227 dispatch only. Full and strict use their unchanged V7 worker receipts."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import runpy
import stat
import time

if not __debug__:raise RuntimeError('assertions required')
OLD_SHA='ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b'
V=Path('/var/lib/jetstreamer')
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
PACKAGE=SOURCE+'epoch227_98265248_after231_229_dec13/'
ACTOR=PACKAGE+'dispatch.py'
GATE=SOURCE+'epoch229_99001853_postincident_enrollment_v5/source_gate.py'
CACHE=SOURCE+'epoch231_99958116_production_dec13/source_cache.py'
OLD_GATE='0cfa38d87f256ed0a0889f3cb7d423a162d0a47cea2234e21c3d58dd763a890a'
OLD_RELEASE='d9fb7e81f4565dbafccb27e9e5d6e25b6ff7a4f765f82fbf05892cf05bb1202c'
ORIGINAL={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-joint-controls-after256-dec13-v1/qualified-controls.json','sha256':'e3baf50458624ce00e8838360167de9850d8b00cf88c8d9492088515436dd01d'}
TEST='native262::foundation_roster::verification_handoff::tests::retained227_after231_229_preserves_both_original_workers_and_collectors'
SCHEMA='foundation-epoch227-98265248-dispatch-after231-229-dec13-v1'
INSTALLED='foundation-epoch227-98265248-dispatch-installed-after231-229-dec13-v1'
PHASES={'poh':'verification','strict':'overlap'}


def folders(name):
    prefix='horizon227-98265248-private-'+PHASES[name]
    return V/(prefix+'-v7'),V/(prefix+'-after231-229-dec13-v1')


def stage(path):
    assert Path(path).is_absolute() and str(Path(path))==str(path)
    [name]=[key for key in PHASES if path==str(folders(key)[1]/'verify-private.py')]
    return name


def prior(name):
    path=folders(name)[0]/'verify-private.py'
    s=path.lstat()
    assert path.resolve()==path and stat.S_ISREG(s.st_mode) and not s.st_mode&0o222
    assert s.st_uid==s.st_gid==0 and s.st_nlink==1 and hashlib.sha256(path.read_bytes()).hexdigest()==OLD_SHA
    a=runpy.run_path(str(path))
    assert a['ref'](path)==dict(path=str(path),sha256=OLD_SHA)
    assert a['phase'](name)['state']==path.parent
    return a


def old_scope(a,p,installation,reader):
    installed=reader(installation)
    assert installation['path']==str(a['POH']/'installation.json')
    assert installed['schema']=='foundation-epoch227-98265248-verification-installed-v1'
    assert installed['automatic_handoff_armed'] is installed['producer_release_unchanged'] is True
    assert installed['controller_restart'] is installed['verifier_admitted'] is installed['publication_authorized'] is False
    assert installed['controller_after']['OnSuccess']==a['phase']('poh')['dispatch']
    path=installed['scopes'][p['name']]
    reference,scope,release=a['load_scope'](p,path['sha256'])
    assert reference==path and release['native_release']['sha256']==OLD_RELEASE
    assert scope['actor']['sha256']==OLD_SHA and scope['actor_source']==a['SOURCE']
    plan=reader(reader(scope['producer_launch'])['launch_plan'])
    assert plan['joint_source_gate']['sha256']==OLD_GATE
    assert plan['scope_bindings']==reader(ORIGINAL)['scope_bindings']
    assert scope['verification_release']==installed['verification_release']
    for unit in ('dispatch','collect'):
        assert a['ref'](p['state']/p[unit])==installed['units'][p[unit]]
    return reference,scope,release


def checked_controls(a,scope,state):
    tip=a['git']('rev-parse','origin/account-updates').decode().strip()
    a['git']('merge-base','--is-ancestor',scope['operator_revision'],tip)
    for name,key,source in [('verify-private.py','actor',ACTOR),('source_gate.py','gate',GATE),('source_cache.py','cache',CACHE)]:
        assert a['ref'](state/name)==scope[key]
        for rev in (scope['operator_revision'],tip):
            assert hashlib.sha256(a['git']('show',rev+':'+source)).hexdigest()==scope[key]['sha256']
    cache=runpy.run_path(str(state/'source_cache.py'))
    gate=runpy.run_path(str(state/'source_gate.py'))
    read=a['bound']
    controls=scope['qualified_controls']
    bindings=read(controls)['scope_bindings']
    assert bindings['retained227_controls']==ORIGINAL
    fast=cache['batched'](cache['corpus'](bindings,read,tip))
    data=gate['qualified'](controls,read,fast,tip)
    builds=data['builds']
    release=data['release']
    assert release['build']==bindings['native'] and release['roster']==builds['native']['artifact']
    assert bindings['roster_release']==scope['native_release']
    assert read(bindings['roster_release'])==release
    for role in ('native','fleet'):
        hashes=builds[role]['source_hashes']
        assert hashes[ACTOR]==scope['actor']['sha256'] and hashes[a['SOURCE']]==OLD_SHA
        assert a['ref'](builds[role]['artifact']['path'])==builds[role]['artifact']
    assert builds['native']['additional_exact_tests'][TEST].splitlines().count('test '+TEST+' ... ok')==1
    assert cache['tip']()==tip
    return tip,release


def checked_scope(a,p,state,reference):
    read=a['bound'];scope=read(reference)
    assert reference['path']==str(state/'dispatch-scope.json')
    assert scope['schema']==SCHEMA and scope['phase']==p['name']
    assert scope['publication_authorized'] is scope['normalization_authorized'] is False
    assert (scope['handback_unit'],scope['worker_unit'],scope['collection_unit'])==(p['dispatch'],p['unit'],p['collect'])
    old_ref,worker,old=old_scope(a,p,scope['installation'],read)
    assert scope['worker_scope']==old_ref and scope['worker_actor']==worker['actor']
    assert scope['producer_launch']==worker['producer_launch']
    assert scope['old_members']==[a['ref'](path) for path in a['protected_members'](p)]
    tip,release=checked_controls(a,scope,state)
    return scope,worker,tip,release


def deployment(a,p,state,scope_ref):
    installation=a['ref'](folders('poh')[1]/'installation.json')
    record=a['bound'](installation)
    assert record['schema']==INSTALLED and record['scopes'][p['name']]==scope_ref
    assert record['old_installation']==a['ref'](a['POH']/'installation.json')
    assert record['worker_unchanged'] is record['collector_unchanged'] is True
    assert record['admission_issued'] is record['publication_authorized'] is False
    for handler,folder in [('dispatch',state),('collect',p['state'])]:
        unit=p[handler]
        path=Path('/run/systemd/system')/unit
        assert os.readlink(path)==str(folder/unit) and path.resolve(strict=True)==folder/unit
        assert a['ref'](folder/unit)==record['units'][unit]
    assert a['ref'](state/'deployment-seal-receipt.json')==record['seals'][p['name']]
    return installation


def worker_command(a,p,worker,admitted):
    opts=['AllowedCPUs=38-39','CPUAffinity=38-39',f"MemoryMax={a['RAM']}",'MemorySwapMax=0','TasksMax=64',
        f"RuntimeMaxSec={p['timeout']}",'KillMode=control-group','OOMPolicy=kill','ProtectSystem=strict',
        'ProtectHome=read-only','PrivateNetwork=yes','NoNewPrivileges=yes','UMask=0077','LimitFSIZE=64M','Restart=no',
        f"OnSuccess={p['collect']}",f"ReadWritePaths={p['state']}"+(f" {a['COMPLETION'].parent}" if p['name']=='poh' else ''),
        'ReadOnlyPaths='+' '.join(a['protected_members'](p)),
        'CapabilityBoundingSet=CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_OVERRIDE']
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+p['unit'],*('--property='+v for v in opts),
        '--','/usr/bin/python3','-IB',worker['actor']['path'],'verify',admitted['sha256']]


def dispatch(name,sha):
    assert re.fullmatch('[0-9a-f]{64}',sha) and int(sha,16)
    state=folders(name)[1]
    a=prior(name);p=a['phase'](name);h=a['helper']()
    scope_ref=dict(path=str(state/'dispatch-scope.json'),sha256=sha)
    scope,worker,tip,release=checked_scope(a,p,state,scope_ref)
    installation=deployment(a,p,state,scope_ref)
    owner=h['verify_owner'](p['dispatch'],'45',a['ADMIN_RAM'])
    closed=a['closed_output'](worker)
    full=a['full_poh_closed'](worker,closed) if name=='strict' else None
    assert not any(os.path.lexists(p['state']/f) for f in ('admission.json','launch.json','completion.json','verified-drain.json'))
    dispatch_ref=a['immutable'](state/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,
        actor=scope['actor'],scope=scope_ref,installation=installation,publication_authorized=False))
    with a['admission_census'](release) as (census_ref,census):
        assert census['verification_handoffs'][p['dispatch']]==dispatch_ref
        assert {a['PRODUCER'],a['CONTROLLER'],a['GUARD'],p['unit']}.isdisjoint(census['owners'])
        if name=='strict':assert a['full_poh_closed'](worker,closed)==full
        h['drained'](p['unit'])
        assert not census['checkpoint_227_controllers'] and census['capacity']['checkpoint_227_controller_memory_bytes']==0
        fit=a['fitter']()['live'](census,p['state'],a['CPUS'],a['RAM'],a['EVIDENCE'])
        fit.update(census=census_ref,memory_bytes=a['RAM'],evidence_bytes=a['EVIDENCE'])
        assert a['closed_output'](worker)==closed
        assert a['load_scope'](p,scope['worker_scope']['sha256'])[:2]==(scope['worker_scope'],worker)
        assert a['bound'](scope_ref)==scope and deployment(a,p,state,scope_ref)==installation
        assert a['git']('rev-parse','origin/account-updates').decode().strip()==tip
        assert a['ref'](release['roster']['path'])==release['roster']
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        admitted=a['immutable'](p['state']/'admission.json',dict(scope=scope['worker_scope'],actor=worker['actor'],
            terminal=closed['terminal'],verifier=worker['reader'],closure=closed,full_poh=full,dispatch=dispatch_ref,
            fit=fit,publication_authorized=False))
        a['run'](*worker_command(a,p,worker,admitted),timeout=30)
    return dict(admission=admitted,collection=p['collect'],publication_authorized=False)


if __name__=='__main__':
    assert not os.geteuid() and Path(__file__).resolve()==Path(__file__)
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['dispatch'])
    parser.add_argument('sha')
    print(json.dumps(dispatch(stage(__file__),parser.parse_args().sha),sort_keys=True))
