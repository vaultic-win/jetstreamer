"""Review and prepare the exact E264 compiler kits; useful work belongs to qualify.py."""
import argparse,copy,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
K=runpy.run_path(str(HERE/'compiler_plan.py'));R=K['R'];X=K['X'];C=K['C']
BASE=K['NEW_AUDIT'];TREE=Path(K['TREE']);ROLES=K['ROLES']
encode=C['encode'];sha=X['sha'];pin=C['pin']
def git(*args,root=REPO,raw=None):return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args],input=raw,timeout=60)
def blobs(revision,paths):
 out={};paths=sorted(set(paths))
 for first in range(0,len(paths),64):
  names=paths[first:first+64];data=git('cat-file','--batch',raw=''.join(revision+':'+n+'\n' for n in names).encode());i=0
  for n in names:
   end=data.index(b'\n',i);oid,kind,size=data[i:end].split();assert kind==b'blob';i=end+1
   b=data[i:i+int(size)];assert data[i+len(b)]==10;i+=len(b)+1;out[n]=sha(b)
  assert i==len(data)
 return out

def source(base,private,restored,tip):
 files,overlay=R['render']()
 assert git('show','-s','--format=%P',private).decode().strip()==base
 assert git('show','-s','--format=%P',restored).decode().strip()==private
 prior,_,aliases=X['X']['overlay']();expected={n:files.get(n,b.decode()) for n,b in prior.items()}
 assert set(expected)==set(overlay['paths'])
 changed=dict(line.split('\t')[::-1] for line in git('diff','--name-status','--no-renames',base,private).decode().splitlines())
 assert changed==dict.fromkeys(expected,'M')
 for n,data in expected.items():assert git('show',private+':'+n).decode()==data
 additions={n[:-3]+'_after264_114156709.rs':'A' for n in overlay['changes']}
 assert dict(line.split('\t')[::-1] for line in git('diff','--name-status','--no-renames',base,restored).decode().splitlines())==additions
 git('merge-base','--is-ancestor',restored,tip)
 for n,row in overlay['paths'].items():assert sha(git('show',tip+':'+row['compiled_copy']))==row['compiled_sha256']
 assert blobs(tip,overlay['retained'])==overlay['retained']
 for n,b in files.items():
  if n not in overlay['changes']:assert git('show',base+':'+n).decode()==b and git('show',tip+':'+n).decode()==b
 assert git('rev-parse','HEAD',root=TREE).decode().strip()==private and not git('status','--porcelain','--untracked-files=all',root=TREE)
 return files,dict(overlay,base=base,private=private,restored=restored)

def generate(base,private,restored,tip):
 files,overlay=source(base,private,restored,tip);values={};prepared={};history={}
 all_paths=set(git('ls-tree','-r','--name-only',private,'--',*('tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src','jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124','tools/horizon266-overlap-compare','jetstreamer-node/src/epoch227_checkpoint')).decode().splitlines())
 current=blobs(private,all_paths)
 for role in ROLES:
  donor,old=K['donor_metadata'](role);spec=old['sources.json'];k='source_paths' if role=='collector' else 'sources'
  mapping=blobs(private,all_paths|spec[k].keys())
  expected=K['source_maps'](role,donor,files,overlay)
  for dep,m in expected.items():assert m.items()<=mapping.items()
  build,descriptor=K['build'](role,old['build.py'],spec,private,mapping,donor,files,overlay)
  admit=K['admission'](role,old['admit.py'],files[X['P']+'account_controller.py'])
  bundle={'build.py':build,'admit.py':admit,'sources.json':encode(descriptor),'account_controller.py':files[X['P']+'account_controller.py'].encode()}
  plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(K['kit'](role)),members=[dict(name=n,source=str(BASE/role/n),sha256=sha(b),mode=0o444) for n,b in bundle.items()])
  bundle['deployment-plan.json']=encode(plan)
  row=dict(kit=str(K['kit'](role)),unit=K['unit'](role),worktree=str(TREE),source_revision=private,published_revision=restored,admission_release=K['RELEASE'],donor_acceptance=R['DONORS'][K['key'](role)],
   additional_tests=K['tests'](role,overlay),maximum_seconds=240 if role=='fleet' else 180,cpus=[8,9,10,11],siblings=[72,73,74,75],memory_bytes=6<<30,evidence_bytes=128<<20,
   plan=pin(BASE/role/'deployment-plan.json',sha(bundle['deployment-plan.json'])),compiled_depfiles=expected)
  prepared[role]=row;values.update({role+'/'+n:b for n,b in bundle.items()})
  drainpath=K['kit'](role,True)/'verified-drain.json';drainref=pin(drainpath,sha(drainpath.read_bytes()));drain=C['bound'](drainref)
  assert drain['physically_drained'] is True and drain['invocation_id']==donor['invocation_id'] and drain['pid1_success']==donor['pid1_success']
  history[role]=dict(acceptance=row['donor_acceptance'],drain=drainref)
 contract=dict(schema='foundation-264-114156709-source-only-controls-contract-v1',base=base,private=private,restored=restored,tip=tip,source_overlay=overlay,history=history,profile=pin(C['STATE']/'profile.json',sha(files[X['P']+'prepared/profile.json'])),compiler_started=False,publication_authorized=False)
 values['prepared-kits.json']=encode(prepared);values['contract.json']=encode(contract)
 return values,dict(aggregate_sha256=sha(encode({n:sha(b) for n,b in values.items()})),prepared=pin(BASE/'prepared-kits.json',sha(values['prepared-kits.json'])),contract=pin(BASE/'contract.json',sha(values['contract.json'])),roles={k:dict(source_inputs=len({p:v for m in r['compiled_depfiles'].values() for p,v in m.items()}),additional_tests=len(r['additional_tests'])) for k,r in prepared.items()},compiler_started=False,publication_authorized=False)

def put(path,data):
 with path.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('review','prepare'))
 for n in ('base','private','restored'):p.add_argument('--'+n,required=True)
 p.add_argument('--aggregate-sha');a=p.parse_args();assert __debug__ and os.geteuid()==0
 tip=git('rev-parse','origin/account-updates').decode().strip();values,result=generate(a.base,a.private,a.restored,tip)
 if a.mode=='prepare':
  assert a.aggregate_sha==result['aggregate_sha256'] and not os.path.lexists(BASE)
  BASE.mkdir(mode=0o700)
  for role in ROLES:(BASE/role).mkdir(mode=0o700)
  for n,b in values.items():put(BASE/n,b)
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
