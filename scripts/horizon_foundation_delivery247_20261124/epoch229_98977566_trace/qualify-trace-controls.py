"""Check the two linked controls at the same standing Foundation cutoff."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile
import time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon229-98977566-trace-fleet-v1'
BUILD=BASE/'horizon229-98977566-trace-linked-controls-v2'
STATE=BASE/'horizon229-98977566-trace-runtime-v1'
OPS=runpy.run_path(str(BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
REF,BOUND,RUN,SHOW,SEAL=(OPS[k] for k in ('ref','bound','run','show','seal'))
UNIT='qa-foundation-229-98977566-trace-same-cutoff-v2.service'
SCOPE=BASE/'horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json'
SHADOW=BASE/'horizon266-keeper-retirement-linked-build-v1/qualify-close-aware/qualify.py'
COMMON=BASE/'horizon224-231-retained-overlap-actors-v1/overlap-v16.py'
FLAG='--demotion229-window-98978468-bank98977566-trace-quote'
SOURCES=Path('scripts/horizon_foundation_delivery247_20261124/epoch229_98977566_trace')


def upstream_sources(build, scope):
    recipe=BOUND(build['recipe'])
    tree=Path(recipe['tree'])
    revision=build['revision']; assert recipe['revision']==revision
    command=['/usr/bin/git','-c',f'safe.directory={tree}','-C',str(tree)]
    upstream=RUN(*command,'rev-parse','origin/account-updates')
    subprocess.run([*command,'merge-base','--is-ancestor',revision,upstream],check=True,timeout=15)
    sealed_scope=BOUND(scope)
    worker=BOUND(sealed_scope['worker_acceptance'])['source']
    node=BOUND(sealed_scope['parent_acceptance'])['source']
    for source_revision in (worker,node):
        subprocess.run([*command,'merge-base','--is-ancestor',source_revision,revision],check=True,timeout=15)
    files={
        'trace-disk-startup.py': KIT/'tools/trace-disk-startup.py',
        'epoch227_split_startup.py': KIT/'tools/epoch227_split_startup.py',
        'epoch229_demotion_startup.py': KIT/'tools/epoch229_demotion_startup.py',
        'compiler-control.py': BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py',
    }
    for name in ('launch-trace.py','dispatch-trace.py','install-trace-cadence.py','qualify-trace-controls.py',
                 'qualification-runner.py','epoch229_98977566_trace_cadence.py','epoch229_98977566_registration.py'):
        files[name]=KIT/name
    for name,path in files.items():
        committed=subprocess.check_output([*command,'show',f'{upstream}:{SOURCES/name}'],timeout=15)
        assert hashlib.sha256(committed).hexdigest()==REF(path)['sha256'],path
    return dict(branch='account-updates',upstream=upstream,revision=revision,control_revision=upstream,worker_source=worker,node_source=node,
                deployed={name:REF(path) for name,path in files.items()})


def census(image, flag, label):
    assert REF(image['path'])==image
    folder=BASE/f'horizon262-foundation-roster-229-98977566-{label}-{time.time_ns()}'
    reference=json.loads(RUN(image['path'],folder,flag,timeout=75))
    assert reference==REF(folder/'roster.json')
    return reference,BOUND(reference)


def qualifying_child(stage, request):
    keys={'HORIZON_S3_ENDPOINT','HORIZON_ACCESS_KEY_ID','HORIZON_SECRET_ACCESS_KEY'}
    env={key:value for key,_,value in (word.partition('=') for word in shlex.split(
          RUN('systemctl','show',OPS['CADENCE'],'--value','-p','Environment'))) if key in keys}
    assert env.keys()==keys and all(env.values())
    opts=['AllowedCPUs=24-25','CPUAffinity=24-25','MemoryMax=4G','MemorySwapMax=0','RuntimeMaxSec=220',
          'ProtectSystem=strict','ProtectHome=read-only','NoNewPrivileges=yes','UMask=0077',f'ReadWritePaths={stage}']
    return subprocess.Popen(['/usr/bin/systemd-run','--wait','--quiet','--service-type=exec','--unit='+UNIT,
        *(f'--property={prop}' for prop in opts),*('--setenv='+key for key in sorted(keys)), '--',
        '/usr/bin/python3','-IB',str(KIT/'qualification-runner.py'),request['path'],request['sha256']],env=os.environ|env)


def main():
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==3
    os.umask(0o077)
    release_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);prior=BOUND(release_ref)
    OPS['checked_observer_release'](prior)
    assert prior['publication_authorized'] is False
    scope=REF(SCOPE);profile=REF(STATE/'profile.json')
    assert BOUND(profile)['source']==scope
    drain=REF(BUILD/'verified-drain.json');build=BOUND(BOUND(drain)['build']);items=build['artifacts']
    assert build['qualified_profile']==scope
    predecessor=BOUND(build['recipe'])['successor_to_266']
    assert all(prior[role]==predecessor[role] for role in ('roster','fleet')), 'install the qualified epoch 266 predecessor first'
    built_predecessor=BOUND(BOUND(predecessor['build_drain'])['build'])
    collector=built_predecessor['artifacts']['horizon266-overlap-compare']
    assert collector==prior['collector'] and REF(collector['path'])==collector
    assert prior['file_cache']==REF(prior['file_cache']['path'])
    provenance=upstream_sources(build,scope)
    roster_image=items['horizon-native262-foundation-roster'];fleet_image=items['jetstreamer-r2']
    before=OPS['window'](prior,220)
    old,first=census(prior['roster'],'--active-census','baseline-shadow')
    new,second=census(roster_image,'--active-census','candidate-shadow')
    quote,quote_doc=census(roster_image,FLAG,'disk-native-price')
    assert quote_doc['epoch229_hourly_demotion_quote']['inputs']['scope']==scope
    assert quote_doc['capacity']['fits'] and quote_doc['capacity']['candidate_disk_bytes']==(146<<30)+(256<<20)
    assert quote_doc['capacity']['candidate_total_memory_bytes']==(131<<30)+(512<<20)
    assert all(first[key]==second[key] for key in ('completion','observer','fleet','filesystem_device'))
    assert first['owners'].keys()==second['owners'].keys()
    assert all(row['systemd']==second['owners'][name]['systemd'] for name,row in first['owners'].items())
    for (_,left),(_,right) in zip(sorted(first['periodic_guards'].items()),sorted(second['periodic_guards'].items()),strict=True):
        for key in ('unit','timer','timer_invocation_id','plan','producer','minimum_free_bytes','maximum_root_physical_bytes'):
            assert left[key]==right[key],key
    for key in ('required_hard_memory_bytes','guard_floor_bytes','live_guard_floor_bytes','inherited_non_guard_disk_bytes'):
        assert first['capacity'][key]==second['capacity'][key],key
    fleet_ref=first['fleet'];assert REF(fleet_ref['path'])==fleet_ref
    snapshot=json.loads(Path(fleet_ref['path']).read_bytes())
    source=dict(path=snapshot['plan'],sha256=snapshot['plan_sha256']);plan=BOUND(source)
    assert (plan['first_epoch'],plan['last_epoch'])==(201,300)
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert OPS['window'](prior,220)==before and 0<=time.time()-second['recorded_unix_seconds']<90
        owners,guards,support=OPS['current_owners'](second)
        OPS['check_cpu'](owners,guards,support)
        stage=Path(tempfile.mkdtemp(dir=KIT,prefix='qualify-'))
        terms=OPS['fit'](second,dict(handback=str(stage),admission=dict(handback_bytes=64<<20,memory_bytes=4<<30)),owners,support,'parent')
        assert min(terms['margins'].values())>=0,terms
        request=SEAL(stage/'admission.json',dict(build_drain=drain,previous_release=release_ref,source_plan=source,
             censuses=dict(baseline=old,candidate=new),support=support,margins=terms['margins'],cpus=[24,25],
             home_bytes=64<<20,memory_bytes=4<<30,publication_authorized=False))
        paths={'plan':Path(source['path'])}
        for label in ('baseline','candidate'):
            paths[label]=stage/(label+'.json')
            SEAL(stage/(label+'-plan.json'),plan|{'output':str(paths[label])})
        child=qualifying_child(stage,request)
        for _ in range(80):
            owner=SHOW(UNIT)
            if owner['ActiveState']=='active':
                assert owner['AllowedCPUs']=='24-25' and owner['MemoryMax']==str(4<<30) and owner['MemorySwapMax']=='0'
                break
            assert child.poll() is None,owner
            time.sleep(0.1)
        else:
            raise TimeoutError('the qualification unit has no bound live invocation')
    assert child.wait(timeout=230)==0
    common=runpy.run_path(str(COMMON));_,cursor=common['closed'](UNIT,owner['InvocationID'])
    assert OPS['window'](prior,120)==before
    shadow=runpy.run_path(str(SHADOW));result=shadow['note'](common,paths,release_ref)
    proof=SEAL(KIT/'same-cutoff-qualification.json',result|dict(schema='foundation-epoch229-98977566-trace-same-cutoff-v1',
          build_drain=drain,scope=scope,profile=profile,roster=roster_image,fleet=fleet_image,native_candidate=quote,
          source_provenance=provenance,protected_predecessor=predecessor|dict(collector=collector,file_cache=prior['file_cache']),
          admission=request,qualification_invocation_id=owner['InvocationID'],pid1_success_cursor=cursor))
    print(json.dumps(proof,sort_keys=True))


if __name__=='__main__':
    main()
