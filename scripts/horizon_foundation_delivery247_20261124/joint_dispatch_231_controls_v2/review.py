"""Bind the four regression repairs to the original replay controls and observed refusal."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy

W=Path('/home/ubuntu/.jetstreamer-private')
D='scripts/horizon_foundation_delivery247_20261124'
PRIOR=W/'foundation212-264-266-joint-dispatch-recovery-v3-dec13'/D/'joint_dispatch_231_controls/review.py'
PRIOR_SHA='5b8a835be565c2bc0b2f417c8b056178dedbf6b0747ddfced6b530491333383e'
assert __debug__ and PRIOR.resolve(strict=True)==PRIOR and PRIOR.lstat().st_nlink==1
src=PRIOR.read_bytes()
assert hashlib.sha256(src).hexdigest()==PRIOR_SHA
earlier=dict(__file__=str(PRIOR),__name__='frozen_rehearsal')
exec(compile(src,str(PRIOR),'exec'),earlier)
for key in ('old','V','A','OLD','PREFLIGHT','ENV_KEY','FLEET_REGISTRY_SHA','PROJECT','E253',
            'REG','RELEASE','RELEASE_SHA','INPUTS','REHEARSAL','PRODUCTION','RECOVERY_READER',
            'read','pinned','sha','git','ref','encode','blobs','donor','kit_for','prior','leaves',
            'preflight_document','actor_preflight','preflight_proof'):
    globals()[key]=earlier[key]

TREE=W/'foundation212-264-266-joint-dispatch-private-v2-dec13'
OP_TREE=W/'foundation212-264-266-joint-dispatch-control-v2-dec13'
BASE=A/'231-99958116-controls-v1023-dec13-v2'
STEM='horizon'+BASE.name
SOURCE=D+'/joint_dispatch_212_264_266_v2'
KITS=D+'/joint_dispatch_231_controls_v2'
ACTOR=SOURCE+'/dispatch.py'
LEDGER=SOURCE+'/dispatch-relocations.json'
ACTOR_SHA='35df57e9a91fbecc4d15f082f42b760a4170e0686f77511b0427d09c0e8975d4'
LEDGER_SHA='6b00cfe3d066d29a5290ddbec5a94cc71428cc89bb4e717ac1a499373eb1b64f'
REG_SHA='c451ee08776848d9a2128dc323b62bc42d4a88f8e1eb780393474c462dd4cefb'
ALIAS=REG[:-3]+'_retained231_99958116_v2.rs'
BUILD='bd1a8366c2c4bbc78d172bd4662f8e9686ff271b'
RESTORED='8bf64896e887054824df687f3133f0570cce3940'
MERGED='d766c34523b8444b0d178b0d8aaf2ea2ad8d4bcb'
PREVIOUS_TIP='efe0a61079483be61b9e0109b10319396274bdca'
ACTUAL_PREFLIGHT='0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d'
FAILURE=ref(A/'231-99958116-joint-native-refusal-v1025-dec13-v1.json','e31a6635bed3665e0180bde2fa08994894c6b17ae3e615e914b53b76eaa62e03')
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

def aliases():
    return dispatch['alias_rows'](call,BUILD)

def translated(before,fixtures=False):
    assert {ACTOR,ALIAS}.isdisjoint(before)
    assert set(dispatch['ADDED']).isdisjoint(before)
    return dispatch['translated'](before,aliases(),ACTOR_SHA,fixtures)

def compare_compiled(k,donor,result,revision):
    assert result['source_revision']==revision==BUILD and donor['source_revision']==prior(k)
    dispatch['check_compiled'](k,result,donor,aliases(),ACTOR_SHA)

def check_failure(failed,launch,admission,sealed,seal):
    """The first native service exited after its test failures. No acceptance or output resulted."""
    assert failed['schema']=='foundation-231-99958116-joint-native-refusal-v1'
    v1=earlier['STEM']+'-native'
    kit=V/v1
    unit='qa-foundation-'+v1.removeprefix('horizon')+'.service'
    iid='0545b890d2c940b1a4ac7fa1bd258523'
    assert failed['source_revision']==earlier['BUILD']
    assert failed['empty_output'] is failed['physically_drained'] is True
    assert failed['producer_admitted'] is failed['acceptance_issued'] is failed['publication_authorized'] is False
    manager=failed['manager']
    assert unit==failed['unit']==admission['unit']==manager['Id']
    assert iid==failed['invocation_id']==manager['InvocationID']==launch['owner']['InvocationID']
    assert launch['owner']['MainPID']==manager['ExecMainPID'] and int(manager['ExecMainPID'])>1
    assert manager['ActiveState']=='failed' and manager['Result']=='exit-code' and manager['ExecMainStatus']=='1'
    assert manager['MainPID']==manager['ControlPID']=='0' and not manager['ControlGroup'] and not manager['Job']
    assert failed['pid1'] and all(row['INVOCATION_ID']==iid and row['UNIT']==unit for row in failed['pid1'])
    assert any("Failed with result 'exit-code'" in row['MESSAGE'] for row in failed['pid1'])
    assert failed['suite'].startswith('test result: FAILED. 470 passed; 4 failed; 110 ignored; 0 measured; 0 filtered out;')
    assert len(failed['failed_tests'])==4 and {t['name'] for t in failed['failed_tests']}==TESTS
    for t in failed['failed_tests']:
        assert t['name'] in t['diagnostic'][0] and t['cursor'].startswith('s=')
        assert t['diagnostic'][-2:]==['  left: 102',' right: 101']
    assert failed['admission']==launch['admission'] and admission['roster_release']==ref(RELEASE,RELEASE_SHA)
    assert set(sealed)==set(INPUTS) and sealed['native']['seal']==failed['seal']
    assert seal['destination']==sealed['native']['kit']==str(kit)
    assert seal['plan_sha256']==sealed['native']['plan']['sha256']
    assert all(r['sealed'] and r['source_revision']==earlier['BUILD'] and r['published_revision']==earlier['RESTORED']
               and r['preflight']==ref(PREFLIGHT,ACTUAL_PREFLIGHT) for r in sealed.values())
    files={r['name']:ref(kit/r['name'],r['sha256']) for r in seal['members']}
    assert len(files)==len(seal['members'])==4
    assert admission['source']==files['sources.json'] and admission['actor']==files['build.py']
    assert files['account_controller.py']['sha256']==PROJECT and admission['publication_authorized'] is False

def refusal():
    f=pinned(Path(FAILURE['path']),FAILURE['sha256'])
    keys=('launch','admission','sealed_kits','seal')
    check_failure(f,*(pinned(Path(f[k]['path']),f[k]['sha256']) for k in keys))
    return dict(refusal=FAILURE,invocation_id=f['invocation_id'],selectors=sorted(TESTS),**{k:f[k] for k in keys})

def repaired_test(slot,before,after):
    name=f'    fn retained_212_{slot}_preserves_terminal_control_union_and_envelope()'
    assert before.count(name)==after.count(name)==1
    def isolate(s):
        first,body=s.split(name)
        inner,last=body.split('\n    }',1)
        return first,inner,last
    start,old_test,end=isolate(before)
    new_start,test,new_end=isolate(after)
    assert (start,end)==(new_start,new_end) and start.endswith('    #[test]\n')
    assert 'assert_eq!(controls.len(), FIRST_HOURLY.len() + 2);' in old_test
    assert 'assert_eq!(controls.len(), FIRST_HOURLY.len() + 3);' in test
    preserved=iter(test.splitlines())
    for line in old_test.replace('FIRST_HOURLY.len() + 2','FIRST_HOURLY.len() + 3').splitlines():
        assert line in preserved
    for stop in (99941839,99950049,99958116):
        assert test.count(f'focused::RETAINED_{stop}_231_WATCHER.terminal_unit')==2
        assert f'focused::RETAINED_{stop}_231.unit' in test
    for token in ['assert_eq!(extra.iter().copied().collect::<BTreeSet<_>>().len(), 3);',
                  'assert!(!FIRST_HOURLY.iter().any(|s| s.terminal_unit == unit));',
                  'assert_eq!(controls.iter().filter(|s| s.terminal_unit == unit).count(), 1);',
                  'assert_eq!(latest.guard_cpu, 26);','assert_eq!(latest.terminal_cpu, 27);',
                  'assert_eq!(latest.terminal_cores, "27,91");']:
        assert token in test

def scope():
    before,restored=earlier['BUILD'],earlier['RESTORED']
    assert call('rev-parse','HEAD').decode().strip()==BUILD and not call('status','--porcelain')
    assert call('show','-s','--format=%P',BUILD).decode().strip()==before
    assert call('show','-s','--format=%P',RESTORED).decode().strip()==BUILD
    assert call('show','-s','--format=%P',MERGED).decode().split()==[RESTORED,PREVIOUS_TIP]
    changed=set(MODULES.values()) | {REG}
    additions={ACTOR,dispatch['ALIASES'],dispatch['ROOT_V2']+'verify_private.py'}
    assert changes(before,BUILD)==changed|additions
    for slot,name in MODULES.items():
        repaired_test(slot,blob(before,name).decode(),blob(BUILD,name).decode())
    paths=aliases()
    assert set(paths)==set(earlier['aliases']())|set(MODULES.values())
    assert paths[REG]['compiled_copy']==ALIAS and paths[REG]['compiled_sha256']==REG_SHA
    records=additions|{LEDGER}|{paths[name]['compiled_copy'] for name in changed}
    assert len(records)==9
    for left,right in ((restored,RESTORED),(PREVIOUS_TIP,MERGED)):
        assert changes(left,right)==records
        assert call('diff','--no-renames','--name-only','--diff-filter=A',left,right).decode().splitlines()==sorted(records)
    added=blobs(TREE,RESTORED,records)
    assert blobs(OP_TREE,MERGED,records,True)==added
    assert added[ACTOR]==ACTOR_SHA and added[LEDGER]==LEDGER_SHA
    doc=json.loads(blob(RESTORED,LEDGER))
    assert doc['private']==BUILD and doc['first_attempt']==before and doc['first_restoration']==restored
    assert doc['first_refusal']==FAILURE and doc['prior_release']==RELEASE_SHA
    assert doc['registry']==paths[REG] and doc['corrected_tests']=={name:paths[name] for name in MODULES.values()}
    assert doc['dispatch']==dict(source=ACTOR,sha256=ACTOR_SHA,epochs=['212','264','266'])
    assert doc['prior_accepted']==dispatch['PRIOR_ACCEPTED']
    assert doc['actor_v2']['sha256']==added[dispatch['ROOT_V2']+'verify_private.py']
    for name,row in paths.items():
        assert sha(blob(BUILD,name))==row['compiled_sha256']==sha(blob(RESTORED,row['compiled_copy']))
        assert sha(blob(RESTORED,name))==row['original_sha256']
        assert sha(blob(old['BUILD'],name))==row['donor_sha256']
        assert all(sha(blob(RESTORED,k))==h for k,h in row['retained'].items())
    return doc,paths,added

def review(online=False):
    # Run the complete prior review, including every retained source and the E227 seed transitions.
    previous=earlier['review'](online)
    assert previous['published_paths']==968 and previous['active_inputs']==878
    assert previous['build']==earlier['BUILD'] and previous['restored']==earlier['RESTORED']
    failure=refusal()
    change,paths,added=scope()
    selectors=dispatch['required_tests'](call,BUILD)
    assert selectors==previous['selectors']==change['selectors']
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
        operators=git(OP_TREE,'ls-files','--',KITS,SOURCE,dispatch['ROOT_V2']).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,'HEAD',operators)
    return dict(previous,schema='foundation-231-99958116-joint-build-scope-v2',build=BUILD,restored=RESTORED,
                aliases=paths,relocation=change,merge=MERGED,previous_merge=previous['merge'],
                refused_native=failure,retained=previous['published_paths'],new_public_inputs=added,
                published_paths=previous['published_paths']+len(added),first_controls=sha(encode(previous)))

if __name__=='__main__':
    raise SystemExit('Use prepare.py to review the operator.')
