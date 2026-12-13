"""Review and seal only a new EOF V5 operator package, never a worker or fixture."""
from pathlib import Path
import argparse,json,os,runpy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
R=runpy.run_path(str(HERE/'common.py'))
def render(revision,activation):
 assert __debug__ and os.geteuid()==0 and HERE==ROOT/R['SOURCE']
 old=R['old']();q=old['root_gate']();original=R['donor']()
 assert not os.path.lexists(R['CODE']) and not os.path.lexists(R['KIT']) and not os.path.lexists(R['RUN'])
 assert R['git'](ROOT,'rev-parse','HEAD').decode().strip()==revision
 assert not R['git'](ROOT,'status','--porcelain','--untracked-files=all')
 tip=q['origin']();q['git']('merge-base','--is-ancestor',revision,tip)
 files={n:(HERE/n).read_bytes() for n in R['FILES']};hashes={n:R['sha'](v) for n,v in files.items()}
 for rev in (revision,tip):q['blobs'](rev,{str(R['SOURCE']/n):h for n,h in hashes.items()})
 assert R['read'](R['NEGATIVE'])['guard_drained'] is True
 failure=R['failed']()
 binding=dict(schema='foundation-227-eof5-joint-controls-binding-v2',activation=activation,release=R['read'](activation['qualified'])['scope_bindings']['roster_release'])
 assert binding['release']['path']=='/var/lib/jetstreamer/horizon212-91692166-joint-controls-dec13-v2-native/native-roster-release.json'
 source=dict(schema='foundation-227-eof-retry-source-v5-after212v2',revision=revision,checkout=str(ROOT),files=hashes,
  negative_source=R['NEG_SOURCE'],negative=R['NEGATIVE'],negative_seal=R['SEAL'],failure=failure,
  guard_qualification=original['guard_qualification'],controls_binding=binding,publication_authorized=False)
 files['controls-binding.json']=R['encode'](binding)
 files['source.json']=R['encode'](source)
 return files,q

def summary(files):
 h={n:R['sha'](b) for n,b in files.items()}
 return dict(aggregate=R['sha'](R['encode'](h)),members=h,destination=str(R['CODE']),
  source=R['pin'](R['CODE']/'source.json',h['source.json']),fixture_started=False)
def seal(files,q,stage):
 assert stage==Path('/home/ubuntu/.jetstreamer-private/227-eof-retry-operator-stage-dec13-v5-after212v2') and not os.path.lexists(stage)
 stage.mkdir(mode=0o700)
 save=runpy.run_path(str(HERE/'fixture_eof.py'))['save']
 members=[]
 for n,b in files.items():
  p=stage/n
  with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(b);f.flush();os.fsync(f.fileno())
  members.append(dict(name=n,source=str(p),sha256=R['sha'](b),mode=0o444))
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(R['CODE']),members=members)
 pr=save(stage/'deployment-plan.json',plan,0o400);receipt=q['seal'](plan,pr)
 return save(stage/'prepared.json',dict(summary(files),seal=receipt),0o400)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['review','seal']);p.add_argument('--revision',required=True);p.add_argument('--aggregate');p.add_argument('--stage',type=Path);
 for key in ('qualified','dispatch','handoff','registration'):p.add_argument('--'+key,required=True)
 p.add_argument('--completion253');a=p.parse_args()
 assert (a.action=='seal')==bool(a.aggregate)==bool(a.stage)
 j=runpy.run_path(str(HERE/'active212.py'));activation=j['arguments'](a.qualified,a.dispatch,a.handoff,a.registration,a.completion253)
 files,q=render(a.revision,activation);v=summary(files)
 if a.action=='seal':assert v['aggregate']==a.aggregate;v['prepared']=seal(files,q,a.stage)
 print(json.dumps(v,sort_keys=True))
