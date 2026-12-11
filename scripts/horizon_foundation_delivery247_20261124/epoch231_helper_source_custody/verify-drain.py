"""Verify one actual helper build after root-owned admission. Never launch a service."""
from pathlib import Path
import json,runpy,subprocess,sys,hashlib
KIT=Path('/var/lib/jetstreamer/horizon231-99941839-namespace-helper-build-dec11-v1')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation231-namespace-helper-qualification-dec11')
REVISION='3c2dcc73570375070af1f186e2230a91fff6815d'
UNIT='qa-foundation-231-99941839-namespace-helper-build-dec11-v1.service'
RECOVERY=Path('/var/lib/jetstreamer/horizon231-99941839-helper-source-custody-dec11-v2')
assert Path(__file__).resolve()==RECOVERY/'verify-drain.py' and len(sys.argv)==2
for sealed in (Path(__file__),RECOVERY/'checkout_source.py',RECOVERY/'recovery-plan.json'):
 assert sealed.resolve()==sealed and sealed.is_file() and sealed.stat().st_uid==0 and not sealed.stat().st_mode&0o222
assert hashlib.sha256((RECOVERY/'recovery-plan.json').read_bytes()).hexdigest()==sys.argv[1]
plan=json.loads((RECOVERY/'recovery-plan.json').read_bytes())
assert plan['original_validator']=={'path':str(KIT/'verify-drain.py'),'sha256':'a4f6b59326f26dcb5935bf4e82918f0b74b11d025782e715b358eeecfba8daff'}
assert hashlib.sha256((KIT/'verify-drain.py').read_bytes()).hexdigest()==plan['original_validator']['sha256']
assert plan['replacement_validator']['path']==str(Path(__file__)) and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==plan['replacement_validator']['sha256']
source_helper=RECOVERY/'checkout_source.py'
assert plan['source_helper']['path']==str(source_helper) and hashlib.sha256(source_helper.read_bytes()).hexdigest()==plan['source_helper']['sha256']
source_reference=runpy.run_path(str(source_helper))['source_reference']
h=runpy.run_path('/var/lib/jetstreamer/horizon230-99665644-stock-disk-v1/launch.py')['common']()
ref,bound,save=h['reference'],h['bound'],h['publish']
launch=ref(KIT/'launch.json');l=bound(launch);iid=l['owner']['InvocationID']
h['drained'](UNIT)
cursor=h['clean_success'](UNIT,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
proof=ref(KIT/'output/build.json');b=bound(proof)
inputs=bound(ref(KIT/'sources.json'));ad=bound(l['admission'])
assert b['admission']==l['admission'] and b['invocation_id']==iid
assert ad['actor']==ref(KIT/'build.py') and ad['source']==ref(KIT/'sources.json') and ad['unit']==UNIT
assert b['source']==inputs['source'] and b['source_revision']==inputs['revision']==REVISION
source_ref,source_identity=source_reference(inputs['source']['path'],TREE,REVISION,inputs['source'],plan['source_identity'])
assert b['artifact']==ref(KIT/'output/epoch231-runtime-helper')
assert b['rustc']==inputs['rustc'] and b['dependencies']==inputs['dependencies']
assert b['tests_passed'] is True and b['normal_tests_passed']==10 and b['exact_tests']==inputs['exact_tests']
assert '10 passed; 0 failed; 0 ignored;' in b['test_output']
for name in inputs['exact_tests']:assert 'test '+name+' ... ok' in b['test_output']
assert b['publication_authorized'] is False
git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==REVISION
subprocess.run([*git,'merge-base','--is-ancestor',REVISION,'origin/account-updates'],check=True)
assert source_reference(inputs['source']['path'],TREE,REVISION,inputs['source'],plan['source_identity'])==(source_ref,source_identity)
b.update(independent_validator=ref(__file__),source_custody_recovery=ref(RECOVERY/'recovery-plan.json'),source_identity=source_identity,original_validator=plan['original_validator'])
acceptance=save(KIT/'accepted-build.json',dict(b,build=proof,launch=launch,pid1_success=cursor,cgroup_drained=True))
print(json.dumps(acceptance),flush=True)
