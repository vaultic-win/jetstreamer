"""Require exact published source, immutable kit and the qualified admission donor."""
from pathlib import Path
import hashlib,json,runpy,subprocess

def source_gate(kit):
 kit=Path(kit);c=runpy.run_path(str(kit/'contract.py'))
 assert kit==c['KIT'] and kit.resolve()==kit
 m=c['bound'](c['ref'](kit/'sources.json'));tree=Path(m['tree']);rev=m['revision']
 assert m['schema']=='foundation-227-98257605-worker-kit-v1' and tree.is_absolute()
 assert m['candidate_budget']==dict(cpus=sorted(c['CPUS']),siblings=sorted(i+64 for i in c['CPUS']),ram=c['RAM'],swap=0,tmpfs_within_ram=c['TMPFS'],persistent=c['DISK'],seconds=c['DURATION'])
 subprocess.run(['git','-c','safe.directory='+str(tree),'-C',str(tree),'merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
 for name,row in m['operators'].items():
  raw=c['git'](tree,'show',rev+':'+row['repository_path'])
  assert hashlib.sha256(raw).hexdigest()==row['sha256'] and (kit/name).read_bytes()==raw
  assert c['git'](tree,'show','origin/account-updates:'+row['repository_path'])==raw
  c['bound'](c['ref'](kit/name)) if name.endswith('.json') else immutable(kit/name)
 scope=m['source_manifest'];assert c['ref'](kit/'worker-sources.json')=={k:scope[k] for k in ('path','sha256')}
 rows=c['bound']({k:scope[k] for k in ('path','sha256')})
 assert len(rows)==scope['files'] and sum(r['bytes'] for r in rows)==scope['bytes']
 for r in rows:
  raw=c['git'](tree,'show',rev+':'+r['file'])
  assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
  assert c['git'](tree,'show','origin/account-updates:'+r['file'])==raw
 plan=c['bound'](dict(path=str(kit/'qualification-plan.json'),sha256=c['PLAN_SHA']));c['validate_plan'](plan)
 assert m['commands']==c['vectors']() and m['toolchain']==plan['worker']['toolchain'] and m['solana']==plan['worker']['solana']
 refs=c['bound'](c['ref'](kit/'donor-references.json'))
 previous=c['bound'](refs['worker_acceptance'])
 assert previous['cgroup_drained'] and previous['private_mount_namespace_drained'] and previous['pid1_success']
 assert previous['artifact']==c['ref'](previous['artifact']['path'])
 assert previous['dependencies']==refs['dependencies']
 old_vectors=[[arg.replace('98257605','98249569') for arg in c['vectors']()[0]], *c['vectors']()[1+len(c['CURRENT_SELECTORS']):]]
 assert previous['commands']==old_vectors and previous['tests_passed']==5 and len(previous['runs'])==6
 for i,r in enumerate(previous['runs']):
  row=c['bound'](r);assert row['argv']==old_vectors[i] and row['returncode']==0
  assert c['ref'](row['log']['path'])==row['log']
  if i:c['exact_test'](row['stdout'],old_vectors[i][-3])
 assert c['ref'](refs['fitter']['path'])==refs['fitter']
 release=c['bound'](refs['native_release']);native=c['bound'](release['build'])
 assert native['tests_passed'] and native['pid1_success'] and native['source_revision']==release['source_revision']
 assert native['artifact']==release['roster']==c['ref'](release['roster']['path'])
 for path,digest in native['source_hashes'].items():
  assert hashlib.sha256(c['git'](tree,'show','origin/account-updates:'+path)).hexdigest()==digest,path
 for r in m['toolchain'].values():assert c['ref'](r['path'])==r
 for name,digest in [('source-preparation.json',c['PACKET_SHA']),('checkpoint-names.txt',c['NAMES_SHA']),('qualification-plan.json',c['PLAN_SHA'])]:
  path=c['PACKET']+'/'+name
  assert hashlib.sha256(c['git'](tree,'show',rev+':'+path)).hexdigest()==digest
  assert c['git'](tree,'show','origin/account-updates:'+path)==c['git'](tree,'show',rev+':'+path)
 return m

def immutable(p):
 import stat
 s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
