"""Prepare a reviewable source-only five-phase compiler deployment; never runs it."""
import argparse,ast,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
KIT=Path('/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1')
SOURCE_TREE=Path('/home/ubuntu/.jetstreamer-private/foundation229-successor-v1018-dec12')
SOURCE_REV='aab4bc25fc7f754c16168bc69e7f18ed66a31428'
SOURCE='tools/horizon257-source-profile/src/bin/epoch229_99001853_retained_source.rs'
SOURCE_SHA='ef8b7ab7b71b15336a1551f0ac3a55dee891fc33ff4dd5f679c6cdc6ecec599e'
RECIPE_SHA='eebab256e27c6acd4f6a408a74bda41650513f1ebc68171d5946896724cecdb9'
MEMBERS=('build.py', 'admit.py', 'finish.py', 'accepted-controls.json', 'account_controller.py', 'current_capacity.py', 'current_controls.py', 'current_delivery253.py', 'current_joint.py', 'current_post253.py', 'fit.py', 'metadata.py', 'qualified_release.py', 'recipe.json')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def ref(path):return dict(path=str(path),sha256=sha(Path(path).read_bytes()))
def git(tree,*args):return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),*args])
def sources():
 return {p.relative_to(TREE).as_posix():sha(p.read_bytes()) for p in HERE.iterdir() if p.is_file()}
def render(operator_revision,tip):
 assert re.fullmatch('[0-9a-f]{40}',operator_revision) and re.fullmatch('[0-9a-f]{40}',tip)
 texts={name:(HERE/name).read_bytes() for name in MEMBERS}
 assert sha(texts['recipe.json'])==RECIPE_SHA
 r=json.loads(texts['recipe.json']);actor=runpy.run_path(str(HERE/'build.py'))
 commands=actor['validate_recipe'](r)
 assert len(commands)==5 and r['revision']==SOURCE_REV and r['worktree']==str(SOURCE_TREE)
 assert all(v==ref(HERE/k) for k,v in r['control_sources'].items())
 paths={SOURCE:SOURCE_SHA}
 publication=dict(schema='foundation-229-99001853-source-publication-v1',build_checkout_revision=SOURCE_REV,published_revision=tip,operator_revision=operator_revision,source_hashes=paths,source_bytes_published=True,publication_authorized=False)
 texts['published-source.json']=encode(publication)
 manifest=dict(schema='foundation-229-99001853-source-build-sources-v1',worktree=str(SOURCE_TREE),revision=SOURCE_REV,operator_worktree=str(TREE),operator_revision=operator_revision,source_hashes=paths,operator_source_hashes=sources(),members={k:sha(v) for k,v in texts.items()},recipe=dict(path=str(KIT/'recipe.json'),sha256=RECIPE_SHA),commands=commands,input_packet=r['prospect'],closure_binding=r['closure_binding'],normal_test_count=11,metadata_test_count=1,compiler_required=True,compiler_started=False,publication_authorized=False)
 texts['sources.json']=encode(manifest)
 for name,raw in texts.items():
  if name.endswith('.py'):ast.parse(raw,filename=name)
 return texts,manifest

def save(path,raw):
 with path.open('xb') as f:os.fchmod(f.fileno(),0o444);f.write(raw);f.flush();os.fsync(f.fileno())
 return ref(path)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--revision',required=True);ap.add_argument('--stage',required=True,type=Path);a=ap.parse_args()
 assert __debug__ and os.geteuid()==0
 assert git(TREE,'rev-parse','HEAD').decode().strip()==a.revision and not git(TREE,'status','--porcelain')
 assert git(SOURCE_TREE,'rev-parse','HEAD').decode().strip()==SOURCE_REV and not git(SOURCE_TREE,'status','--porcelain')
 tip=git(TREE,'rev-parse','origin/account-updates').decode().strip()
 for rev in (SOURCE_REV,a.revision):subprocess.run(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),'merge-base','--is-ancestor',rev,tip],check=True)
 texts,m=render(a.revision,tip)
 for tree,revision,rows in ((SOURCE_TREE,SOURCE_REV,m['source_hashes']),(TREE,a.revision,m['operator_source_hashes'])):
  for name,digest in rows.items():
   assert ref(tree/name)['sha256']==sha(git(tree,'show',revision+':'+name))==sha(git(tree,'show',tip+':'+name))==digest
 for row in (m['input_packet'],m['closure_binding']):
  assert ref(row['path'])==row
  name=str(Path(row['path']).relative_to(SOURCE_TREE))
  assert sha(git(SOURCE_TREE,'show',SOURCE_REV+':'+name))==sha(git(SOURCE_TREE,'show',tip+':'+name))==row['sha256']
 assert a.stage.is_absolute() and not a.stage.exists() and not KIT.exists()
 a.stage.mkdir(mode=0o700)
 members=[]
 for name,raw in texts.items():
  r=save(a.stage/name,raw);members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
 plan=save(a.stage/'deployment-plan.json',encode(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)))
 print(json.dumps(dict(deployment_plan=plan,member_count=len(members),compiler_started=False,sealed=False)))
if __name__=='__main__':main()
