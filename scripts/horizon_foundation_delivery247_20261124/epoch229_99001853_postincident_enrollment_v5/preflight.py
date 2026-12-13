"""Validate the V4 EOF and V5 rejected-parent chain before pricing the real V5 replay.

No scope, placement or runtime file is created here. The parent and guard
continue to see their compiled paths in separate private namespaces.
"""
import hashlib
import json
from pathlib import Path
import runpy
import stat

if not __debug__:
    raise SystemExit('assertion checks required')

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
REHEARSAL = HERE.with_name('epoch229_production_rehearsal_v1051')
V1 = HERE.with_name('epoch229_99001853_retained')/'prepared'
C = runpy.run_path(str(REHEARSAL/'contract.py'))
S, KIT, P, R, HOST, VISIBLE, TRACE = (C[k] for k in
        ('STATE','KIT','PRODUCTION','REHEARSAL','HOST','VISIBLE','TRACE'))
V5 = C['at'](KIT/'verified-drain.json','72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9')
V5_IID = '4c57f55841d04f699c640c781c5849d8'
V5_GUARD = '7e5f5941ede04508a87fcbc0c8628e1b'
V1_PROOF = '768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671'
V1_PROFILE = C['OLD_PROFILE']['sha256']
ACTOR_PATHS = {name:(C['V4'] if name in ('history.py','mount_namespace.py') else
                     C['IO'] if name=='operator_io.py' else REHEARSAL)/name
               for name in C['ACTOR_FILES']}
SHA = lambda data: hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()


def read(ref):
    path = Path(ref['path'])
    assert ref == C['at'](path,ref['sha256'])
    assert path.is_relative_to(KIT) or path==Path(C['V4_DRAIN']['path'])
    assert path.resolve(strict=True)==path
    s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and 0<s.st_size<2<<20
    assert (s.st_gid,stat.S_IMODE(s.st_mode)) in ((0,0o400),(1000,0o440),(0,0o444))
    raw=path.read_bytes()
    assert SHA(raw)==ref['sha256'] and path.lstat().st_ino==s.st_ino
    return json.loads(raw)


def validate(d,assets,load):
    C['parent_evidence'](d,assets)
    assert d['owner']['InvocationID']==V5_IID and d['guard_invocation']==V5_GUARD
    assert d['production_authorized'] is d['initialize_sent'] is False
    assert d['protocol_frames']==d['reclaimed_bytes']==d['capacity_credit_bytes']==0
    assert d['guard_count']==1 and d['terminal']['ExecMainCode']=='1'
    old=load(C['V4_DRAIN'])
    assert old['schema']=='foundation-229-postincident-view-verified-drain-v4'
    assert old['producer_drained'] is old['guard_drained'] is old['fixture_drained'] is True
    assert len(old['guards'])==2 and old['publication_authorized'] is old['replay_admitted'] is False
    def item(key,member):
        return load(C['token_ref'](d[key],KIT/member))
    s=item('scope','scope.json')
    C['authorize'](s,R,load)
    assert s['actor_hashes']==assets and s['phase']==R
    ready=item('ready','ready-attested.json')
    guard=item('release','guard-admission.json')
    deadline=C['validate_release'](s,d['scope']['sha256'],ready,guard,load)
    assert guard['plan']==d['plan'] and guard['sample']['sha256']==d['initial_sample']['sha256']
    assert guard['alias']['sha256']==d['alias']['sha256']
    assert ready['dropped'] is ready['private_network'] is True
    view=ready['view']
    assert view['host_identity']==s['host_identity']==d['retained_root']['identity']
    assert s['placeholder']==d['retained_trace']['identity']
    keys=('root','trace','index','backing')
    rows=[view[k] for k in keys]+view['files']
    assert C['mount_view'](rows,s['host_identity'],'actor')=={k:v for k,v in view.items() if k!='files'}
    assert C['M']['file_mounts'](C['bindings'](s['profile']),rows,True)==view['files']
    a=item('attempt','attempt-attested.json')
    assert a['argv']==s['argv']==[s['profile']['node']['path'],C['REJECT']]
    assert a['node']==s['profile']['node'] and a['release']==d['release']
    assert a['invocation']==ready['invocation']==V5_IID and a['pid']==int(d['owner']['MainPID'])
    for key in ('scope_sha256','ticks','namespace','pid'):
        assert ready[key]==a[key]
    assert a['deadline_usec']==deadline and 0<a['recorded_usec']<deadline
    closed=item('closure_ref','physical-closure.json')
    assert d['closure']==closed and closed['held_terminal']==d['terminal']
    assert a['recorded_usec']<closed['stop_started_usec']<=closed['producer_drained_usec']<=closed['timer_retired_usec']
    clean=dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
    assert closed['consumers_before_stop']==clean and closed['after']==[clean]*3
    assert d['idle'] and all(i==clean for i in d['idle'])
    return s


def profiles(load=read):
    assets={name:SHA(src.read_bytes()) for name,src in ACTOR_PATHS.items()}
    d=load(V5)
    s=validate(d,assets,load)
    old=(V1/'profile.json').read_bytes()
    prior=(V1/'preflight.json').read_bytes()
    assert SHA(old)==V1_PROFILE and SHA(prior)==V1_PROOF
    base=json.loads(old)
    assert base==s['original_profile']
    x=C['layout'](base,P)
    assert x['argv']==base['argv'] and C['bindings'](x)==base['readonly_bindings']
    assert C['execution_argv'](x,P)==base['argv']
    assert x['environment']==s['profile']['environment']
    guard=C['GUARDS'][P].removesuffix('.service')
    check=dict(parent_rehearsal=V5,previous_verified_drain=C['V4_DRAIN'],
        previous_runtime=C['OLD_PROFILE'],compiled_run_root=str(VISIBLE),actor_hashes=assets,
        guard_alias_required=True,identity_translation_allowed=False)
    profile=dict(base,**check,schema='foundation-epoch229-99001853-retained-disk-runtime-profile-v5',
        run_root=str(HOST),state_root=str(S),unit=x['unit'],guard_unit=guard,guard_timer=guard+'.timer',
        terminal_unit=base['terminal_unit'].replace('-v1.service','-v5.service'),
        trace_directory=str(TRACE),trace_backing=str(HOST/'trace'),
        environment=x['environment'],archive=str(HOST/Path(base['archive']).relative_to(VISIBLE)),
        ext4_layout_helper=C['at'](S/'contract.py',assets['contract.py']))
    proof=dict(json.loads(prior),**check,schema='foundation-epoch229-99001853-retained-disk-preflight-v5',
        profile=C['at'](S/'profile.json',SHA(encoded(profile))),
        previous_preflight=C['at'](C['H']['OLD_STATE']/'preflight.json',V1_PROOF),
        rehearsal_ready=d['ready'],rehearsal_attempt=d['attempt'],rehearsal_guard=d['release'],
        rehearsal_closure=d['closure_ref'],rehearsal_invocation=V5_IID,rehearsal_guard_invocation=V5_GUARD,
        rejection=d['rejection'],argv_production_only=True,policy=C['policy'](P),replay_admitted=False)
    return profile,proof
