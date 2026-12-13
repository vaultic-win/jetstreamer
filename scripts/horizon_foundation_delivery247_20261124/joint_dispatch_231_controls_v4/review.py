"""Bind all three refusals and the two exact finalized RPC inputs."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy

W=Path('/home/ubuntu/.jetstreamer-private')
D='scripts/horizon_foundation_delivery247_20261124'
PRIOR=W/'foundation212-264-266-joint-dispatch-control-v3-dec13'/D/'joint_dispatch_231_controls_v3/review.py'
PRIOR_SHA='1257df89ee336cd561a2c6cff87daef289222202e6b940750ecc532c47d4b7e3'
assert __debug__ and PRIOR.resolve(strict=True)==PRIOR and PRIOR.lstat().st_nlink==1
src=PRIOR.read_bytes()
assert hashlib.sha256(src).hexdigest()==PRIOR_SHA
third=dict(__file__=str(PRIOR),__name__='frozen_collector')
exec(compile(src,str(PRIOR),'exec'),third)
second=third['second']
earlier=second['earlier']
for key in ('old','V','A','OLD','PREFLIGHT','ENV_KEY','FLEET_REGISTRY_SHA','PROJECT','E253',
            'REG','RELEASE','RELEASE_SHA','INPUTS','REHEARSAL','PRODUCTION','RECOVERY_READER',
            'read','pinned','sha','git','ref','encode','blobs','donor','kit_for','prior','leaves',
            'preflight_document','actor_preflight','preflight_proof'):
    globals()[key]=earlier[key]

TREE=W/'foundation212-264-266-joint-dispatch-private-v4-dec13'
OP_TREE=W/'foundation212-264-266-joint-dispatch-control-v4-dec13'
BASE=A/'231-99958116-controls-v1023-dec13-v4'
STEM='horizon'+BASE.name
SOURCE=D+'/joint_dispatch_212_264_266_v4'
KITS=D+'/joint_dispatch_231_controls_v4'
ACTOR=SOURCE+'/dispatch.py'
LEDGER=SOURCE+'/dispatch-relocations.json'
ACTOR_SHA='ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da'
LEDGER_SHA='c228a57c0ad9fb17b3f0e978656385b41eddc6cdfb3670f2fb56d91466c1e418'
REG_SHA='0834b9fb05941e0080ba20594f88e4fd88db5c1c0b059fe89f9aca198d3a613a'
ALIAS=REG[:-3]+'_retained231_99958116_v4.rs'
BUILD='cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
RESTORED='5cce23aff86ed5b86317be2e72e2ec9f7ad75a1f'
MERGED='dcdb7bfeab1b1b6637b8b591f60ca23f783e064b'
PREVIOUS_TIP='2cf51ab61a83a611d31bfd19ab99c71f54ec167a'
ACTUAL_PREFLIGHT='0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d'
FAILURE=ref(A/'231-99958116-joint-native-refusal-v1025-dec13-v1.json','e31a6635bed3665e0180bde2fa08994894c6b17ae3e615e914b53b76eaa62e03')
SECOND_FAILURE={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-joint-collector-refusal-v1026-dec13-v2.json', 'sha256': 'dcdcc67fa5b84107c7ce2b4c314f2c0c093d096ba21c729f3dfb56b7afd1bb07'}
THIRD_FAILURE={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-joint-collector-refusal-v1026-dec13-v3.json', 'sha256': 'e5ac2728d8f853bffa1e54f0ab24a308ddea8a384c13723b998b8f408bfd714a'}
CAPTURE_PLAN={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-finalized-evidence-plan-dec13-v1.json', 'sha256': 'f4c03b78968508d8068e7cdd662ff2a1f2f96f63097e9554871d5b9c67930186'}
CAPTURE_SEAL={'path': '/var/lib/jetstreamer/horizon231-99958116-finalized-evidence-dec13-v1/deployment-seal-receipt.json', 'sha256': 'aff41317c7d33dcb52267d1af96c2214606365b651b61020f10ef802bf3c613c'}
ORIGINAL=Path('/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12/finalized/finalized.json')
COPY=Path('/var/lib/jetstreamer/horizon231-99958116-finalized-evidence-dec13-v1/finalized.json')
FINALIZED_SHA='51c5c37fc6316bcf175b96c6552c062c741f0dd3117c070bc7841638eb25dd02'
MODULE='tools/horizon266-overlap-compare/src/terminal_retained230_next.rs'
PAYLOAD='tools/horizon266-overlap-compare/src/terminal/hourly231_retained_99958116_poh_v4.rs'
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

assert dispatch['THIRD']==third['BUILD'] and dispatch['THIRD_RESTORED']==third['RESTORED']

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

check_collector=third['check_collector']

def check_capture(f,cmd,stdout):
    assert f['schema']=='foundation-231-99958116-joint-collector-refusal-v3'
    assert f['previous_failure']==SECOND_FAILURE
    assert f['source_revision']==third['BUILD'] and f['physically_drained'] is True
    assert f['fleet_started'] is f['producer_admitted'] is f['acceptance_issued'] is f['publication_authorized'] is False
    iid='3cbc3107626049f884020b0e302ba5a4'
    assert f['invocation_id']==cmd['invocation_id']==f['manager']['InvocationID']==iid
    unit='qa-foundation-'+third['STEM'].removeprefix('horizon')+'-collector.service'
    assert f['unit']==f['manager']['Id']==unit
    assert all(m['UNIT']==unit and m['INVOCATION_ID']==iid and m['_PID']=='1' for m in f['pid1'])
    assert any(m.get('EXIT_STATUS')=='1' for m in f['pid1'])
    m=f['manager']
    assert m['ExecMainStatus']=='1' and m['ActiveState']=='failed' and m['Result']=='exit-code'
    assert not m['ControlGroup'] and not m['Job'] and m['MainPID']==m['ControlPID']=='0'
    assert f['command_count']==336 and f['passed']==369 and cmd['returncode']==101 and cmd['timed_out'] is False
    selected=third['dispatch']['required_tests'](call,third['BUILD'])['collector'][-1]
    assert selected['ignored'] and f['selector']==selected['name']
    assert cmd['argv']==['/tmp/overlap-tests','--exact',selected['name'],'--test-threads=1','--ignored']
    assert f['stdout']==cmd['stdout'] and f['stderr']==cmd['stderr']
    assert f['suite']==stdout.strip() and 'test result: FAILED. 0 passed; 1 failed;' in stdout
    assert f['original']==ref(ORIGINAL,FINALIZED_SHA) and 'unsealed root evidence: '+str(ORIGINAL) in stdout
    assert (f['original_device'],f['original_ino'],f['original_mode'],f['original_owner_uid'])==(66305,71040897,0o664,1000)
    assert f['native']['sha256']=='d75ac8f67a4f8bff3b8a530499c368b62a109bacf560d15546f69454682f65c7'
    assert f['native_drain']['sha256']=='3a86596872266384834491a52473225a98ae9722134fb72995704b1754b79422'

def stamp(path):
    m=path.lstat()
    assert path.resolve(strict=True)==path
    return (m.st_dev,m.st_ino,m.st_nlink,m.st_size,m.st_uid,m.st_gid,m.st_mode,m.st_mtime_ns,m.st_ctime_ns)

def check_pair(plan,seal,first,second_stamp,original,copy):
    assert first==(66305,71040897,1,114908,1000,1000,0o100664,1797079704217988251,1797079704217988251)
    assert second_stamp==(66305,87864531,1,114908,0,0,0o100444,1797129475729507563,1797129475729507563)
    assert original==copy and len(original)==114908 and sha(original)==FINALIZED_SHA
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['plan_sha256']==CAPTURE_PLAN['sha256']
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert seal['remote_mutations'] is seal['r2_mutations'] is seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert plan['schema']=='jetstreamer-sealed-deployment-plan-v1'
    assert seal['destination']==plan['destination']==str(COPY.parent)
    row=dict(source=str(ORIGINAL),name=COPY.name,sha256=FINALIZED_SHA)
    assert seal['members']==[dict(row,mode='0444',bytes=114908)] and plan['members']==[dict(row,mode=0o444)]

def capture_refusal():
    def load(ref):return pinned(Path(ref['path']),ref['sha256'])
    f=load(THIRD_FAILURE)
    check_capture(f,load(f['failed_command']),read(Path(f['stdout']['path']),f['stdout']['sha256']).decode())
    native,drain=load(f['native']),load(f['native_drain'])
    assert native['tests_passed'] is drain['physically_drained'] is True
    assert native['source_revision']==third['BUILD'] and native['invocation_id']==drain['invocation_id']=='bcd6b2f27f904818a361406890ad4940'
    assert native['launch']==drain['launch'] and native['pid1_success']==drain['pid1_success']
    a,b=stamp(ORIGINAL),stamp(COPY)
    check_pair(load(CAPTURE_PLAN),load(CAPTURE_SEAL),a,b,ORIGINAL.read_bytes(),COPY.read_bytes())
    assert (a,b)==(stamp(ORIGINAL),stamp(COPY))
    return dict(refusal=THIRD_FAILURE,seal_plan=CAPTURE_PLAN,sealed=CAPTURE_SEAL,copy=ref(COPY,FINALIZED_SHA),
                **{k:f[k] for k in ('original','invocation_id','launch','admission','seal','sealed_kits','native','native_drain','failed_command','stdout','selector')})

def check_selectors(previous,current,parent,child):
    right='terminal::retained231_99958116_poh::tests::'
    assert parent.count('#[path = "terminal/hourly231_retained_99958116_poh_v4.rs"]\npub(super) mod retained231_99958116_poh;')==1
    assert '#[cfg(test)]\nmod tests {' in child
    expected=json.loads(encode(previous))
    expected['collector'].insert(-1,dict(name=right+'retained231_finalized_pair_rejects_identity_digest_and_file_drift',ignored=False))
    assert current==expected
    selectors=current['collector'][1:]
    assert [s['ignored'] for s in selectors]==[False]*7+[True]
    declared=re.findall(r'    #\[test\]\n(    #\[ignore[^\n]*\]\n)?    fn (\w+)\(\) \{',child)
    assert len(declared)==8
    assert [dict(name=right+name,ignored=bool(ignore)) for ignore,name in declared]==selectors
    assert str(ORIGINAL) in child and str(COPY) in child and FINALIZED_SHA in child
    assert 'let finalized=finalized_pair(&s)?;' in child
    assert 'let reference = &s["metadata_refs"][FINALIZED];' in child
    for name,root in [('FINALIZED','false'),('FINALIZED_SEALED','true')]:
        assert f'bound_bytes(Path::new({name}), FINALIZED_SHA, JSON_LIMIT, {root})?' in child
    assert child.count('finalized_pair_policy(')>=3

def scope():
    before,restored=third['BUILD'],third['RESTORED']
    assert call('rev-parse','HEAD').decode().strip()==BUILD and not call('status','--porcelain')
    assert call('show','-s','--format=%P',BUILD).decode().strip()==before
    assert call('show','-s','--format=%P',RESTORED).decode().strip()==BUILD
    assert call('show','-s','--format=%P',MERGED).decode().split()==[RESTORED,PREVIOUS_TIP]
    changed={REG,MODULE}
    additions={ACTOR,PAYLOAD,dispatch['ALIASES'],dispatch['CHECKS'],dispatch['ROOT_V4']+'verify_private.py'}
    assert changes(before,BUILD)==changed|additions
    paths=aliases()
    assert set(paths)==set(third['aliases']())
    assert all(paths[name]==row for name,row in third['aliases']().items() if name not in changed)
    assert blob(before,REG).replace(b'joint_dispatch_212_264_266_v3/',b'joint_dispatch_212_264_266_v4/').replace(b'epoch231_99958116_enrollment_v3/',b'epoch231_99958116_enrollment_v4/').replace(b'after231-dispatch-v3',b'after231-dispatch-v4')==blob(BUILD,REG)
    assert blob(before,MODULE).replace(b'hourly231_retained_99958116_poh.rs',b'hourly231_retained_99958116_poh_v4.rs')==blob(BUILD,MODULE)
    assert all(paths[name]['retained'][third['aliases']()[name]['compiled_copy']]==third['aliases']()[name]['compiled_sha256'] for name in changed)
    assert paths[REG]['compiled_copy']==ALIAS and paths[REG]['compiled_sha256']==REG_SHA
    records=additions|{LEDGER}|{paths[name]['compiled_copy'] for name in changed}
    assert len(records)==8
    for left,right in ((restored,RESTORED),(PREVIOUS_TIP,MERGED)):
        assert changes(left,right)==records
        assert call('diff','--no-renames','--name-only','--diff-filter=A',left,right).decode().splitlines()==sorted(records)
    added=blobs(TREE,RESTORED,records)
    assert blobs(OP_TREE,MERGED,records,True)==added
    assert added[ACTOR]==ACTOR_SHA and added[LEDGER]==LEDGER_SHA
    doc=json.loads(blob(RESTORED,LEDGER))
    assert doc['private']==BUILD and doc['third_attempt']==before and doc['third_restoration']==restored
    assert doc['second_refusal']==SECOND_FAILURE and doc['third_refusal']==THIRD_FAILURE
    assert doc['capture_seal']==CAPTURE_SEAL and doc['capture_plan']==CAPTURE_PLAN
    assert doc['collector_module']==paths[MODULE] and doc['collector_payload']==ref(PAYLOAD,added[PAYLOAD])
    assert doc['first_refusal']==FAILURE and doc['prior_release']==RELEASE_SHA
    assert doc['registry']==paths[REG] and doc['corrected_tests']=={name:paths[name] for name in MODULES.values()}
    assert doc['dispatch']==dict(source=ACTOR,sha256=ACTOR_SHA,epochs=['212','264','266'])
    assert doc['prior_accepted']==dispatch['PRIOR_ACCEPTED']
    assert doc['actor_v4']['sha256']==added[dispatch['ROOT_V4']+'verify_private.py']
    for name,row in paths.items():
        assert sha(blob(BUILD,name))==row['compiled_sha256']==sha(blob(RESTORED,row['compiled_copy']))
        assert sha(blob(RESTORED,name))==row['original_sha256']
        assert sha(blob(old['BUILD'],name))==row['donor_sha256']
        assert all(sha(blob(RESTORED,k))==h for k,h in row['retained'].items())
    return doc,paths,added

def review(online=False):
    # Run the complete prior review, including every retained source and the E227 seed transitions.
    previous=third['review'](online)
    assert previous['published_paths']==983 and previous['active_inputs']==878
    assert previous['build']==third['BUILD'] and previous['restored']==third['RESTORED']
    failure=capture_refusal()
    change,paths,added=scope()
    selectors=dispatch['required_tests'](call,BUILD)
    assert selectors==change['selectors']
    rust='tools/horizon266-overlap-compare/src/'
    check_selectors(previous['selectors'],selectors,blob(BUILD,rust+'terminal_retained230_next.rs').decode(),
                    blob(BUILD,PAYLOAD).decode())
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
        operators=git(OP_TREE,'ls-files','--',KITS,SOURCE,dispatch['ROOT_V4']).decode().splitlines()
        assert operators and blobs(OP_TREE,tip,operators,True)==blobs(OP_TREE,'HEAD',operators)
    return dict(previous,schema='foundation-231-99958116-joint-build-scope-v4',build=BUILD,restored=RESTORED,
                aliases=paths,relocation=change,merge=MERGED,previous_merge=previous['merge'],
                refused_finalized_capture=failure,selectors=selectors,retained=previous['published_paths'],new_public_inputs=added,
                published_paths=previous['published_paths']+len(added),third_controls=sha(encode(previous)))

if __name__=='__main__':
    raise SystemExit('Use prepare.py to review the operator.')
