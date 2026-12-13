"""Authenticate the adjacent rehearsal and fresh terminal observation before rendering any controls."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import runpy
import stat

if not __debug__:
    raise RuntimeError('assertions required')
HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
ADJ = HERE.with_name('epoch231_99958116_adjacent_actor_v3')
E = runpy.run_path(str(ADJ/'evidence.py'))
C, X, M, N, P = (E[k] for k in ('C','X','M','N','P'))
STATE = C['STATE']
PHASE = C['PHASES'][1]
FRESH = C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-next-99958116-gcs-v1020.json',
                 'ef8362ca30698df516f5a365e4bbb74601a1d19928a251e522f6a8276f2d97dd')
AUTHORITY = ('parent_confirmation','workerless_fixture','zero_frame_eof_fixture','namespace_scope',
             'predecessor_terminal','predecessor_composite')
NAMES = ('preflight.json','fresh-terminal-metadata.json')
PARENT = 'bbd939ecddec755f606503f4a9c299fa0924cd8c'
ACTOR = C['ref'](C['ACTORS']/'startup.py','658e0fcb8cc4c7c922b14c4fad3092e11056c47099e1c7fd888615eeea803483')
ACCEPTED = '3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42'
CLOSURE = C['ref'](C['REHEARSAL']/'physical-closure.json','a6e5e4799d9797a3d2e75cf84ac77aa931ceaced751fa4635fa655863248ae7f')
PREFLIGHT = '65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f'
SOURCE = 'foundation-231-99958116-production-preflight-retry-v3'


def receipt(path, body):
    return C['ref'](path,C['sha'](C['encode'](body)))


def terminal(p, read=M['bound']):
    observed = read(FRESH)
    assert observed['matched'] is observed['metadata_only'] is True
    assert observed['prior']==p['source'] and observed['observed']==observed['expected']
    row=p['terminal_metadata_authority']['row']
    assert observed['url']==row['url']
    obj=observed['observed']
    assert all(obj[k]==row['metadata'][k] for k in ('generation','bucket','name','etag','crc32c'))
    assert obj['md5']==row['metadata']['md5Hash']
    assert obj['generation']=='1633715442173132' and obj['size']==int(row['metadata']['size'])==10297474046
    for key in AUTHORITY: read(p[key])
    return observed


def inputs(accepted_sha, read=M['bound']):
    p,layout,node,original,view,actor,route=X['historical'](TREE,read)
    assert (HERE/'profile-contract.json').read_bytes()==C['encode'](p)
    assert sha256(C['encode'](p)).hexdigest()==C['PROFILE']['sha256']
    pin=C['ref'](C['REHEARSAL']/'accepted-actor.json',accepted_sha)
    assert accepted_sha not in (C['VIEW_VERIFIED']['sha256'],C['ORIGINAL_ACCEPTED']['sha256'])
    assert accepted_sha==ACCEPTED
    current=read(pin)
    assert current['physical_closure']==CLOSURE
    request=read(C['exact'](current['request'],C['REHEARSAL']/'request.json'))
    E['check'](pin,PHASE,request,p,node,read)
    assert current['parent_route']==route and current['actor']==ACTOR
    rows = X['paths'](TREE)
    hashes = {name:C['sha'](path.read_bytes()) for name,path in rows.items()}
    assert request['operator_hashes']==hashes
    for name,path in rows.items():
        relative=str(path.relative_to(TREE))
        assert X['git'](TREE,'show',PARENT+':'+relative)==path.read_bytes()
        assert X['git'](TREE,'show',request['revision']+':'+relative)==path.read_bytes()
    assert current['previous_actor']==C['ORIGINAL_ACCEPTED'] and current['parent_view']==C['VIEW_VERIFIED']
    assert len({item['invocation_id'] for item in (view,actor,current)})==3
    for key in ('image_seal','scope_confirmation','producer_absence','node_exec_binding','rejection_source'):
        assert current[key]==view[key]==actor[key]
    assert current['runtime_seals']['metadata']==actor['runtime_seals']['metadata']
    assert current['runtime_seals']['production']!=actor['runtime_seals']['production']
    assert current['guarded_profile']==p['lifecycle']
    terminal(p,read)
    out=dict(schema=SOURCE,profile=C['PROFILE'],parent_view=C['VIEW_VERIFIED'],previous_actor=C['ORIGINAL_ACCEPTED'],
             production_namespace_qualification=pin,production_actor=ACTOR,
             production_sources=current['production_sources'],compiled_parent_route=route,
             terminal_metadata=C['ref'](STATE/NAMES[1],FRESH['sha256']),
             scope_confirmation=C['EVIDENCE'],replay_admitted=False,publication_authorized=False,
             **{key:p[key] for key in AUTHORITY})
    assert receipt(STATE/NAMES[0],out)['sha256']==PREFLIGHT
    return out,current,request,p,node,layout


def verify_live_assets(accepted_sha):
    # Explicit root admission hook. Only this hook touches installed binaries and PID1.
    pre,current,request,p,node,layout=inputs(accepted_sha)
    assert M['bound'](receipt(STATE/NAMES[0],pre))==pre
    assert M['bound'](pre['terminal_metadata'])==M['bound'](FRESH)
    assert P['runtime'](request,p,M['bound'](C['PARSER']))==current['runtime_seals']
    assert P['check_node'](request,p)==(node,current['image_seal'])
    for name in C['ACTOR_FILES']:
        assert M['ref'](C['ACTORS']/name)['sha256']==current['production_sources'][name]
    assert M['bound_views'](layout)==layout
    X['closed'](M['bound'](C['VIEW_VERIFIED']),M['bound'](C['ORIGINAL_ACCEPTED']),
                M['bound'](C['ORIGINAL_REQUEST']),p,node)
    for unit,iid,cursor in [(current['unit'],current['invocation_id'],current['producer_pid1']['__CURSOR']),
                            (current['guard_unit'],current['guard_invocation'],current['initial_guard_pid1']['__CURSOR'])]:
        M['closed'](unit,iid,cursor,C['BOOT'])
    for name in [P['controller'](PHASE),current['guard_unit'].removesuffix('.service')+'.timer']:
        assert M['props'](name,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
        assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/name)
    root=current['retained_root']
    X['Q']['empty'](Path(root['path']),[root['device'],root['inode']])
    return pre,current,request,p,node,layout


def prepare(stage,digest):
    assert os.geteuid()==0 and stage.is_absolute() and not os.path.lexists(stage)
    assert stage.parent.resolve(strict=True)==stage.parent and not stage.is_relative_to(STATE)
    pre,*_=inputs(digest)
    for name in (*NAMES,'cadence-registration.json','admitted'):
        assert not os.path.lexists(STATE/name)
    stage.mkdir(mode=0o700)
    fresh=M['stable'](FRESH['path'])
    assert C['sha'](fresh)==FRESH['sha256']
    files={NAMES[0]:M['save'](stage/NAMES[0],pre,0o400),NAMES[1]:M['save'](stage/NAMES[1],fresh,0o400)}
    return dict(canonical=receipt(STATE/NAMES[0],pre),staged=files,authority_issued=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--accepted-actor',required=True)
    ap.add_argument('--stage',type=Path,required=True)
    args=ap.parse_args()
    print(json.dumps(prepare(args.stage,args.accepted_actor)))
