"""Read-only exact Git and dependency binding; no census, compiler or deployment."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess

def ref(path):
 p=Path(path)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def source_gate(kit):
 os.environ['GIT_OPTIONAL_LOCKS']='0'
 kit=Path(kit);m=json.loads((kit/'sources.json').read_bytes())
 h=runpy.run_path(str(kit/'checkout_source.py'))['source_reference']
 tree=Path(m['tree']);revision=m['revision']
 g=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 subprocess.run([*g,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
 assert len(m['source_inputs'])==3
 assert [row['reference'] for row in m['source_inputs']]==[m['source'],m['source_packet'],m['recovery_fixture']]
 assert m['command_source_inputs']==[m['source_inputs'],m['source_inputs'][:2]]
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
 parent=m['parent_verified_drain'];path=Path(parent['path']);st=path.lstat()
 assert path==Path('/var/lib/jetstreamer/horizon212-91664048-parent-build-dec11-v1/verified-drain.json')
 assert parent['sha256']=='75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4'
 assert st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222 and ref(path)==parent
 actual=json.loads(path.read_bytes())
 assert actual['schema']=='foundation-212-91664048-parent-verified-drain-v1' and actual['source_revision']=='7565e19c1229b0b041908e88a739e737066adf14'
 assert actual['tests_passed'] is True and actual['cgroup_drained'] is True and actual['mount_drained'] is True
 assert len(actual['tests'])==15 and actual['parent']['sha256']=='08b8c8e59bb680158640fdb6b9a5009b3452a769f12ca85d70b1343e550aa044'
 assert m['test_environment']=={'EPOCH212_PARENT_DRAIN_SHA256':parent['sha256']}
 return m,identities
