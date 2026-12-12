"""Accept only actual PID1 success/drain and all twenty-one exact test executions."""
from pathlib import Path
import json,runpy,sys
KIT=Path('/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1')
UNIT='qa-foundation-212-91677935-runtime-build-dec12-v1.service'
def main():
 assert len(sys.argv)==1 and Path(__file__).resolve()==KIT/'verify-drain.py'
 h=runpy.run_path('/var/lib/jetstreamer/horizon230-99665644-stock-disk-v1/launch.py')['common']()
 ref,bound,save=h['reference'],h['bound'],h['publish']
 gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate'];m,ids=gate(KIT)
 validate_depinfo=runpy.run_path(str(KIT/'depinfo.py'))['validate_depinfo']
 lref=ref(KIT/'launch.json');l=bound(lref);iid=l['owner']['InvocationID']
 assert len(iid)==32 and all(c in '0123456789abcdef' for c in iid) and int(iid,16)>0
 h['drained'](UNIT)
 cursor=h['clean_success'](UNIT,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
 proof=ref(KIT/'output/build.json');b=bound(proof);ad=bound(l['admission'])
 assert b['admission']==l['admission'] and b['invocation_id']==iid
 assert ad['actor']==ref(KIT/'build.py') and ad['source']==ref(KIT/'sources.json') and ad['unit']==UNIT
 assert b['source_manifest']==ref(KIT/'sources.json')
 assert b['native_route']==m['native_route'] and ad['roster_release']==m['current_native_release']
 assert b['source']==m['source'] and b['source_revision']==m['revision']
 assert b['source_inputs']==m['source_inputs'] and b['source_identities']==ids
 assert b['artifact']==ref(m['artifact_path']) and b['rustc']==m['rustc'] and b['dependencies']==m['dependencies'] and b['commands']==m['commands']
 assert len(b['dep_info'])==2
 for index,r in enumerate(b['dep_info']):
  d=bound(r);assert d['command']==m['commands'][index]
  normalized=validate_depinfo(d['text'],d['command'][-1],m['command_source_inputs'][index],m['tree'])
  assert all(d[k]==v for k,v in normalized.items()),'dep-info normalized proof differs'
  import hashlib
  assert hashlib.sha256(d['text'].encode()).hexdigest()==d['sha256']
 assert b['tests_passed'] is True and b['normal_tests_passed']==18 and b['ignored_tests_passed']==3
 assert b['normal_selectors']==m['normal_selectors'] and b['ignored_selectors']==m['ignored_selectors']
 nr=bound(b['normal_test_receipt']);assert nr['argv']==m['tests'][0] and nr['returncode']==0 and nr['stdout']==b['test_output']
 assert '18 passed; 0 failed; 3 ignored;' in nr['stdout']
 for name in m['normal_selectors']:assert nr['stdout'].splitlines().count('test '+name+' ... ok')==1
 assert set(b['actual_test_receipts'])==set(m['ignored_selectors'])==set(b['actual_test_outputs'])
 for name,argv in zip(m['ignored_selectors'],m['tests'][1:]):
  t=bound(b['actual_test_receipts'][name]);assert t['argv']==argv and t['returncode']==0 and t['stdout']==b['actual_test_outputs'][name]
  assert '1 passed; 0 failed; 0 ignored;' in t['stdout'] and t['stdout'].splitlines().count('test '+name+' ... ok')==1
 assert b['test_environment']==m['test_environment']=={'EPOCH212_PARENT_DRAIN_SHA256':m['parent_verified_drain']['sha256']}
 assert nr['test_environment']==m['test_environment']
 for r in b['actual_test_receipts'].values():assert bound(r)['test_environment']==m['test_environment']
 assert b['publication_authorized'] is False and b['parent_or_worker_rebuilt'] is False and b['namespace_executed'] is False
 assert gate(KIT)==(m,ids)
 out=dict(b,build=proof,launch=lref,pid1_success=cursor,cgroup_drained=True,independent_validator=ref(__file__),parent_verified_drain=m['parent_verified_drain'],actual_retained_input_tests_passed=True)
 print(json.dumps(save(KIT/'accepted-build.json',out)),flush=True)
if __name__=='__main__':main()
