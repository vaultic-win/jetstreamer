"""Accept only the actual successful source compiler after its PID 1 and cgroup drain."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess,sys
K=Path('/var/lib/jetstreamer/horizon266-115155416-retained-source-build-dec12-v1')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416/compiler-preparation-dec12-v2')
UNIT='qa-foundation-266-115155416-retained-source-build-dec12-v1.service'
PREPARED_SHA='988a1f6d1f90b63ca41c07eb771e5231c1ee54b7d950176695f9a2bed6e10ea3'
CLOSURE_SHA='9fc55935b93aa922e49b51413a39e203eaf9756ac0f15757edb2085996c89b10'
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def get(p):return json.loads(Path(p).read_bytes())
def bound(v):assert ref(v['path'])==v;return get(v['path'])
def main():
 assert __debug__ and os.geteuid()==0 and len(sys.argv)==2 and re.fullmatch('[0-9a-f]{64}',sys.argv[1])
 assert ref(A/'prepared-kit.json')['sha256']==PREPARED_SHA
 prepared=get(A/'prepared-kit.json')
 for n,r in prepared['files'].items():
  assert ref(r['path'])==r and ref(K/n)['sha256']==r['sha256']
  m=(K/n).lstat();assert m.st_uid==0 and not m.st_mode&0o222
 assert ref(K/'output/build.json')['sha256']==sys.argv[1]
 build=get(K/'output/build.json');launch=get(K/'launch.json');ad=bound(build['admission']);inputs=get(K/'sources.json')
 actor=runpy.run_path(str(K/'build.py'));recipe=bound(inputs['recipe']);commands=actor['validate_recipe'](recipe)
 assert build['schema']=='foundation-266-115155416-retained-source-build-v1' and build['tests_passed'] is True and build['normal_test_count']==6 and build['actual_source_validation_succeeded'] is True
 assert build['invocation_id']==launch['owner']['InvocationID'] and re.fullmatch('[0-9a-f]{32}',build['invocation_id'])
 assert ad['unit']==UNIT and ad['actor']==ref(K/'build.py') and ad['source']==ref(K/'sources.json') and launch['admission']==build['admission']
 assert ad['roster_release']==prepared['release'] and launch['owner']['AllowedCPUs']=='56-57' and launch['owner']['MemoryMax']==str(1<<30)
 assert build['commands']==commands and [v['argv'] for v in build['command_results']]==[v['argv'] for v in commands] and all(v['exit_code']==0 for v in build['command_results'])
 actor['validate_tests'](build['test_output'])
 assert build['source_hashes']==inputs['source_hashes'] and build['published_source']==ref(K/'published-source.json')
 assert build['build_checkout_revision']==inputs['revision']=='4cac80288c4577fe5dd362f9b67a058dc326c7cc'
 for proof in [build['artifact'],build['proposal'],inputs['input_packet'],inputs['closure_binding']]:assert ref(proof['path'])==proof
 assert inputs['closure_binding']['sha256']==CLOSURE_SHA
 for record in build['depfiles'].values():
  assert ref(record['file']['path'])==record['file'] and record['source_hashes']==inputs['source_hashes']
 candidate=bound(build['proposal'])
 assert (candidate['positions'],candidate['blocks'],candidate['skips'],candidate['last_slot'],candidate['overlap']['positions'])==(21683,17200,4483,115155416,16747)
 assert candidate['closure_binding']==inputs['closure_binding']
 for key in ('archive_payload_read','snapshot_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized'):assert candidate[key] is False
 cmd=['systemctl','show',UNIT,'-p','MainPID,ControlGroup,Job']
 status=dict(l.split('=',1) for l in subprocess.check_output(cmd,text=True).splitlines())
 assert status==dict(MainPID='0',ControlGroup='',Job='') and not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
 journal=subprocess.check_output(['journalctl','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+build['invocation_id'],'_BOOT_ID='+boot],text=True)
 events=[json.loads(l) for l in journal.splitlines() if l];success=[v for v in events if v.get('MESSAGE','').endswith('Deactivated successfully.')]
 assert len(success)==1
 assert not any(v.get('EXIT_STATUS') not in (None,'0') or 'Failed with result' in v.get('MESSAGE','') for v in events)
 accepted=dict(build,build=ref(K/'output/build.json'),launch=ref(K/'launch.json'),pid1_success=success[0]['__CURSOR'],cgroup_drained=True)
 path=K/'accepted-build.json';data=(json.dumps(accepted,indent=2,sort_keys=True)+'\n').encode()
 if path.exists():assert path.read_bytes()==data
 else:
  with path.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
  fd=os.open(K,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 print(json.dumps(ref(path)))
if __name__=='__main__':main()
