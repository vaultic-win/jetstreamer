"""Read-only exact Git and dependency binding; no census, compiler or deployment."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess

def ref(path):
 p=Path(path)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def parent_gate(parent,binding):
 path=Path(parent['path'])
 assert path==Path('/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json')
 assert parent['sha256']=="fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784"
 d=binding['bound'](parent)
 assert d['invocation']=="9d0f55b3fa68404fa74c79f81e2d3e9b" and d['parent']['sha256']=="6ad456d944620b57367734fa55d74cea85e0ca78411e849f2eb9e38573f9a0dc"
 assert d['schema']=='foundation-212-91677935-parent-verified-drain-v1' and d['source_revision']=='48c3adb152c438cc11cdc23e61fcade1022d22c9'
 assert d['tests_passed'] is d['cgroup_drained'] is d['mount_drained'] is True
 assert d['replay_admitted'] is d['publication_authorized'] is False
 assert d['image_filesystem_uuid']=='bfeb0591-954e-5648-943a-fca31df0a30b'
 assert d['source_packet']=={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91677935-source-dec12-v1/source.json', 'sha256': 'ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34'}
 assert d['verified_prefix']=={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91677935-prefix-dec12-v1.json', 'sha256': 'db09c41a2245fe07aaf6debdf0c3e1f6f58fdfaa1b587eb0cbd178f14602043d'}
 assert d['cache_donor']=={'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json', 'sha256': 'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07'} and d['compiler_donor']=={'path': '/var/lib/jetstreamer/horizon212-91671049-parent-build-dec12-v1/verified-drain.json', 'sha256': '51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44'}
 assert d['source_manifest']==dict(path=str(path.parent/'controls/parent-sources.json'),sha256='5b5db1bbc74c95f68db1302591f2a53e670cf80fb376e047b06a3f71a9dfcf6a')
 recipe=binding['bound'](dict(path=str(path.parent/'controls/recipe.json'),sha256='7d03d3d3c786dff191d1141a5aab40043940c3eca02316ee96215b1b2a69f906'))
 assert set(d['tests'])==set(recipe['tests']) and len(d['tests'])==len(d['test_transcripts'])==19 and len(recipe['ignored_tests'])==5
 assert d['pid1_success_cursor'].startswith('s=') and ';b=' in d['pid1_success_cursor']
 b=binding['bound'](d['build']);l=binding['bound'](d['launch'])
 assert b['invocation']==d['invocation']==l['owner']['InvocationID'] and b['tests']==d['tests']
 assert b['parent']==d['parent'] and b['verified_prefix']==d['verified_prefix'] and l['admission']==d['admission']
 for index,name in enumerate(recipe['tests']):
  reference=d['test_transcripts'][index]
  assert reference['path']==str(path.parent/'output'/('test-'+str(index)+'.json'))
  record=binding['bound'](reference)
  assert record['invocation']==d['invocation'] and record['exit_code']==0
  assert record['argv']==['/work/'+b['test_harness']['image_relative_path'],name,'--exact','--test-threads=1']+(['--ignored'] if name in recipe['ignored_tests'] else [])
  body=record['stdout']+record['stderr'];assert body==d['tests'][name]
  lines=body.splitlines();assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1
  results=[line for line in lines if line.startswith('test result:')]
  assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
 assert d['parent']==binding['reference'](path.parent/'output/jetstreamer-node',96<<20)
 return d

def source_gate(kit):
 os.environ['GIT_OPTIONAL_LOCKS']='0'
 kit=Path(kit);m=json.loads((kit/'sources.json').read_bytes())
 h=runpy.run_path(str(kit/'checkout_source.py'))['source_reference']
 tree=Path(m['tree']);revision=m['revision']
 g=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 subprocess.run([*g,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
 assert len(m['source_inputs'])==2
 assert [row['reference'] for row in m['source_inputs']]==[m['source'],m['source_packet']]
 assert m['command_source_inputs']==[m['source_inputs'],m['source_inputs']]
 identities={}
 for row in m['source_inputs']:
  r,i=h(row['reference']['path'],tree,revision,row['reference'],row['identity']);identities[r['path']]=i
  rel=Path(r['path']).relative_to(tree).as_posix()
  assert subprocess.check_output([*g,'show','origin/account-updates:'+rel])==Path(r['path']).read_bytes()
 for row in [m['rustc'],*({'path':p,'sha256':s} for p,s in m['dependencies'].items())]:
  assert ref(row['path'])==row,row['path']
 operator_tree=Path(m['operator_tree'])
 og=['git','-c','safe.directory='+str(operator_tree),'-C',str(operator_tree)]
 assert subprocess.check_output([*og,'rev-parse','HEAD'],text=True).strip()==m['operator_revision']
 assert not subprocess.check_output([*og,'status','--porcelain','--untracked-files=all'])
 subprocess.run([*og,'merge-base','--is-ancestor',m['operator_revision'],'origin/account-updates'],check=True)
 for name,row in m['operators'].items():
  p=operator_tree/row['repository_path'];body=p.read_bytes()
  assert hashlib.sha256(body).hexdigest()==row['sha256']
  assert subprocess.check_output([*og,'show',m['operator_revision']+':'+row['repository_path']])==body
  assert subprocess.check_output([*og,'show','origin/account-updates:'+row['repository_path']])==body
  assert (kit/name).read_bytes()==body,name
 for name,r in m['copied_donor_members'].items():assert ref(kit/name)['sha256']==r['sha256']
 parent=m['parent_verified_drain']
 binding=runpy.run_path(str(kit/'native_binding.py'))
 parent_gate(parent,binding)
 assert m['test_environment']=={'EPOCH212_PARENT_DRAIN_SHA256':parent['sha256']}
 assert m['current_native_release']==m['native_route']['release']
 binding['verify_native'](m['native_route'],tree)
 return m,identities
