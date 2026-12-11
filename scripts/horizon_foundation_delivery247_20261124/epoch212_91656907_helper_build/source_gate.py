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
 return m,identities
