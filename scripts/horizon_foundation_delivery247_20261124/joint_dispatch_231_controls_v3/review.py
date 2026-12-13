"""Bind corrected collector selectors to the Rust test namespace and both earlier refusals."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy

W=Path('/home/ubuntu/.jetstreamer-private')
D='scripts/horizon_foundation_delivery247_20261124'
PRIOR=W/'foundation212-264-266-joint-dispatch-control-v2-dec13'/D/'joint_dispatch_231_controls_v2/review.py'
PRIOR_SHA='b0311bcb0705cd95ce95cec94f2774e17e0d5153848ba8d18ff7003f8b19ea5f'
assert __debug__ and PRIOR.resolve(strict=True)==PRIOR and PRIOR.lstat().st_nlink==1
src=PRIOR.read_bytes()
assert hashlib.sha256(src).hexdigest()==PRIOR_SHA
second=dict(__file__=str(PRIOR),__name__='frozen_rehearsal')
exec(compile(src,str(PRIOR),'exec'),second)
earlier=second['earlier']
for key in ('old','V','A','OLD','PREFLIGHT','ENV_KEY','FLEET_REGISTRY_SHA','PROJECT','E253',
            'REG','RELEASE','RELEASE_SHA','INPUTS','REHEARSAL','PRODUCTION','RECOVERY_READER',
            'read','pinned','sha','git','ref','encode','blobs','donor','kit_for','prior','leaves',
            'preflight_document','actor_preflight','preflight_proof'):
    globals()[key]=earlier[key]

TREE=W/'foundation212-264-266-joint-dispatch-private-v3-dec13'
OP_TREE=W/'foundation212-264-266-joint-dispatch-control-v3-dec13'
BASE=A/'231-99958116-controls-v1023-dec13-v3'
STEM='horizon'+BASE.name
SOURCE=D+'/joint_dispatch_212_264_266_v3'
KITS=D+'/joint_dispatch_231_controls_v3'
ACTOR=SOURCE+'/dispatch.py'
LEDGER=SOURCE+'/dispatch-relocations.json'
ACTOR_SHA='e635cbd4cf3e105d182a0b9fc7b6d723cc223ebccd1859d78fc45fb2f02deb95'
LEDGER_SHA='54865afc0d9955c38775b35c0ad39e0ecb2089295de0797a2807163bf96bc99c'
REG_SHA='ac7c6a70bbdba460b722667fcab6fb270a96b1c5a42c63c2fb54e873e43ac01f'
ALIAS=REG[:-3]+'_retained231_99958116_v3.rs'
BUILD='dbb238f61fafd106c26a2395ed9830b4fa351ebc'
RESTORED='e55a01aa8bf8156026dbfeb4bf183fc2530e3fb1'
MERGED='e5110126ccf9992fee79cb2e3923492ec4935dba'
PREVIOUS_TIP='8c3ebd0bac5c0c604147c6fa330478cceca146b2'
ACTUAL_PREFLIGHT='0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d'
FAILURE=ref(A/'231-99958116-joint-native-refusal-v1025-dec13-v1.json','e31a6635bed3665e0180bde2fa08994894c6b17ae3e615e914b53b76eaa62e03')
SECOND_FAILURE={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-joint-collector-refusal-v1026-dec13-v2.json', 'sha256': 'dcdcc67fa5b84107c7ce2b4c314f2c0c093d096ba21c729f3dfb56b7afd1bb07'}
SLOTS=(91656907,91664048,91671049,91677935)
MODULES={n:str(Path(REG).with_name(f'retained212_{n}.rs')) for n in SLOTS}
TESTS={f'native262::foundation_roster::retained212_{n}::tests::retained_212_{n}_preserves_terminal_control_union_and_envelope' for n in SLOTS}
def call(*args):return git(TREE,*args)
def blob(rev,name):return call('show',rev+':'+name)
def changes(left,right):return set(call('diff','--no-renames','--name-only',left,right).decode().splitlines())
actor=blob(BUILD,ACTOR)
assert sha(actor)==ACTOR_SHA and actor==(TREE/ACTOR).read_bytes()==(OP_TREE/ACTOR).read_bytes()
dispatch=dict(__name__='repaired_dispatch',__file__=str(TREE/ACTOR),EPOCH='212')
exec(compile(actor,ACTOR,'exec'),dispatch)
assert dispatch['KIT']==STEM+'-' and dispatch['PRIOR_BUILD']==old['BUILD']
assert dispatch['PRIOR_ACCEPTED']=={k:t[0] for k,t in INPUTS.items()}
assert dispatch['ATTEMPT']==earlier['BUILD'] and dispatch['ATTEMPT_RESTORED']==earlier['RESTORED']

assert dispatch['SECOND']==second['BUILD'] and dispatch['SECOND_RESTORED']==second['RESTORED']

def aliases():
    return dispatch['alias_rows'](call,BUILD)

def translated(before,fixtures=False):
    assert {ACTOR,ALIAS}.isdisjoint(before)
    assert set(dispatch['ADDED']).isdisjoint(before)
    return dispatch['translated'](before,aliases(),ACTOR_SHA,fixtures)

def compare_compiled(k,donor,result,revision):
    assert result['source_revision']==revision==BUILD and donor['source_revision']==prior(k)
    dispatch['check_compiled'](k,result,donor,aliases(),ACTOR_SHA)

check_failure=second['check_failure']
repaired_test=second['repaired_test']
refusal=second['refusal']

def check_collector(f,cmd,stdout):
    assert f['schema']=='foundation-231-99958116-joint-collector-refusal-v2'
    assert f['source_revision']==second['BUILD'] and f['physically_drained'] is True
    assert f['fleet_started'] is f['producer_admitted'] is f['acceptance_issued'] is f['publication_authorized'] is False
    iid='8d8ac107a85846d9819f203e55069287'
    assert f['invocation_id']==cmd['invocation_id']==f['manager']['InvocationID']==iid
    unit='qa-foundation-'+second['STEM'].removeprefix('horizon')+'-collector.service'
    assert f['unit']==f['manager']['Id']==unit
    assert all(m['UNIT']==unit and m['INVOCATION_ID']==iid and m['_PID']=='1' for m in f['pid1'])
    assert any(m.get('EXIT_STATUS')=='1' for m in f['pid1'])
    m=f['manager']
    assert m['ExecMainStatus']=='1' and m['ActiveState']=='failed' and m['Result']=='exit-code'
    assert not m['ControlGroup'] and not m['Job'] and m['MainPID']==m['ControlPID']=='0'
    assert f['command_count']==330 and cmd['returncode']==0 and cmd['timed_out'] is False
    expected=second['dispatch']['required_tests'](call,second['BUILD'])['collector'][1]['name']
    assert f['selector']==expected and cmd['argv']==['/tmp/overlap-tests','--exact',expected,'--test-threads=1']
    assert f['stdout']==cmd['stdout'] and f['stderr']==cmd['stderr']
    assert f['suite']==stdout.strip() and f['suite'].startswith('running 0 tests\n\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 443 filtered out;')
    assert f['native']['sha256']=='951d7718571b9bc15a625569134c4967a915baefc219da36fb4a351fd6c58d1f'

def collector_refusal():
    f=pinned(Path(SECOND_FAILURE['path']),SECOND_FAILURE['sha256'])
    cmd=pinned(Path(f['failed_command']['path']),f['failed_command']['sha256'])
    stdout=read(Path(f['stdout']['path']),f['stdout']['sha256']).decode()
    check_collector(f,cmd,stdout)
    return dict(refusal=SECOND_FAILURE,**{k:f[k] for k in ('invocation_id','launch','admission','seal','sealed_kits','native','native_drain','failed_command','stdout','selector')})

def check_selectors(previous,current,parent,child):
    wrong='terminal::hourly231_retained_99958116_poh::tests::'
    right='terminal::retained231_99958116_poh::tests::'
    assert parent.count('#[path = "terminal/hourly231_retained_99958116_poh.rs"]\npub(super) mod retained231_99958116_poh;')==1
    assert '#[cfg(test)]\nmod tests {' in child
    old=encode(previous).decode()
    assert old.count(wrong)==7 and right not in old
    assert current==json.loads(old.replace(wrong,right))
    selectors=current['collector'][1:]
    assert [s['ignored'] for s in selectors]==[False]*6+[True]
    declared=re.findall(r'    #\[test\]\n(    #\[ignore[^\n]*\]\n)?    fn (\w+)\(\) \{',child)
    assert len(declared)==7
    assert [dict(name=right+name,ignored=bool(ignore)) for ignore,name in declared]==selectors

def scope():
    before,restored=second['BUILD'],second['RESTORED']
    assert call('rev-parse','HEAD').decode().strip()==BUILD and not call('status','--porcelain')
    assert call('show','-s','--format=%P',BUILD).decode().strip()==before
    assert call('show','-s','--format=%P',RESTORED).decode().strip()==BUILD
    assert call('show','-s','--format=%P',MERGED).decode().split()==[RESTORED,PREVIOUS_TIP]
    changed={REG}
    additions={ACTOR,dispatch['ALIASES'],dispatch['CHECKS'],dispatch['ROOT_V3']+'verify_private.py'}
    assert changes(before,BUILD)==changed|additions
    paths=aliases()
    assert set(paths)==set(second['aliases']())
    assert all(paths[name]==row for name,row in second['aliases']().items() if name!=REG)
    assert blob(before,REG).replace(b'joint_dispatch_212_264_266_v2/',b'joint_dispatch_212_264_266_v3/').replace(b'epoch231_99958116_enrollment_v2/',b'epoch231_99958116_enrollment_v3/').replace(b'after231-dispatch-v2',b'after231-dispatch-v3')==blob(BUILD,REG)
    assert paths[REG]['compiled_copy']==ALIAS and paths[REG]['compiled_sha256']==REG_SHA
    records=additions|{LEDGER}|{paths[name]['compiled_copy'] for name in changed}
    assert len(records)==6
    for left,right in ((restored,RESTORED),(PREVIOUS_TIP,MERGED)):
        assert changes(left,right)==records
        assert call('diff','--no-renames','--name-only','--diff-filter=A',left,right).decode().splitlines()==sorted(records)
    added=blobs(TREE,RESTORED,records)
    assert blobs(OP_TREE,MERGED,records,True)==added
    assert added[ACTOR]==ACTOR_SHA and added[LEDGER]==LEDGER_SHA
    doc=json.loads(blob(RESTORED,LEDGER))
    assert doc['private']==BUILD and doc['second_attempt']==before and doc['second_restoration']==restored
    assert doc['second_refusal']==SECOND_FAILURE
    assert doc['first_refusal']==FAILURE and doc['prior_release']==RELEASE_SHA
    assert doc['registry']==paths[REG] and doc['corrected_tests']=={name:paths[name] for name in MODULES.values()}
    assert doc['dispatch']==dict(source=ACTOR,sha256=ACTOR_SHA,epochs=['212','264','266'])
    assert doc['prior_accepted']==dispatch['PRIOR_ACCEPTED']
    assert doc['actor_v3']['sha256']==added[dispatch['ROOT_V3']+'verify_private.py']
    for name,row in paths.items():
        assert sha(blob(BUILD,name))==row['compiled_sha256']==sha(blob(RESTORED,row['compiled_copy']))
        assert sha(blob(RESTORED,name))==row['original_sha256']
        assert sha(blob(old['BUILD'],name))==row['donor_sha256']
        assert all(sha(blob(RESTORED,k))==h for k,h in row['retained'].items())
    return doc,paths,added

def review(online=False):
    # Run the complete prior review, including every retained source and the E227 seed transitions.
    previous=second['review'](online)
    assert previous['published_paths']==977 and previous['active_inputs']==878
    assert previous['build']==second['BUILD'] and previous['restored']==second['RESTORED']
    failure=collector_refusal()
    change,paths,added=scope()
    selectors=dispatch['required_tests'](call,BUILD)
    assert selectors==change['selectors']
    rust='tools/horizon266-overlap-compare/src/'
    check_selectors(previous['selectors'],selectors,blob(BUILD,rust+'terminal_retained230_next.rs').decode(),
                    blob(BUILD,rust+'terminal/hourly231_retained_99958116_poh.rs').decode())
    before={};counts={};all_sources={}
    for role in INPUTS:
        prior_build,proof=donor(role)
        assert proof==previous['history']['donors'][role]
        if role=='native':assert TESTS<=prior_build['additional_exact_tests'].keys()
        field=leaves(role)
        dep={name:translated(m,name=='roster-tests.d') for name,m in prior_build[field].items()}
        new=translated(prior_build['source_hashes'],role=='native')
        compare_compiled(role,prior_build,{'source_revision':BUILD,'source_hashes':new,field:dep},BUILD)
        assert all(all_sources.setdefault(name,h)==h for name,h in new.items())
        assert all(before.setdefault(name,h)==h for name,h in prior_build['source_hashes'].items())
        counts[role]={name:len(m) for name,m in dep.items()}
    assert counts==previous['coverage'] and len(before)==871
    assert len(all_sources)==878 and translated(before,True)==all_sources
    assert blobs(TREE,BUILD,all_sources,True)==all_sources
    public=dispatch['public_rows'](paths,all_sources)
    assert blobs(TREE,RESTORED,public)==public
    assert blobs(OP_TREE,MERGED,public,True)==public
    if online:
        assert os.geteuid()==0 and not git(OP_TREE,'status','--porcelain')
        tip=call('rev-parse','origin/account-updates^{commit}').decode().strip()
        call('merge-base','--is-ancestor',MERGED,tip)
        assert blobs(TREE,tip,public)==public and blobs(TREE,tip,added)==added
        operators=git(OP_TREE,'ls-files','--',KITS,SOURCE,dispatch['ROOT_V3']).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,'HEAD',operators)
    return dict(previous,schema='foundation-231-99958116-joint-build-scope-v3',build=BUILD,restored=RESTORED,
                aliases=paths,relocation=change,merge=MERGED,previous_merge=previous['merge'],
                refused_collector=failure,selectors=selectors,retained=previous['published_paths'],new_public_inputs=added,
                published_paths=previous['published_paths']+len(added),second_controls=sha(encode(previous)))

if __name__=='__main__':
    raise SystemExit('Use prepare.py to review the operator.')
