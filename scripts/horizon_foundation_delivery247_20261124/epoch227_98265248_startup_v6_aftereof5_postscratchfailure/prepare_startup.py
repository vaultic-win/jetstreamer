"""Prepare a separate inert-only package after actual V2 denial and EOF handoff."""
from pathlib import Path
import argparse,ast,json,os,runpy
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'))
P=runpy.run_path(str(HERE/'publication.py'))
encode,ref,save=C['encode'],C['ref'],C['save']


def render(revision,startup_sha):
 assert __debug__ and os.geteuid()==0 and HERE==REPO/C['SOURCE']
 assert C['git'](REPO,'rev-parse','HEAD').decode().strip()==revision
 assert C['git'](REPO,'rev-parse','--abbrev-ref','HEAD').strip()==b'HEAD'
 assert not C['git'](REPO,'status','--porcelain','--untracked-files=all')
 assert not any(os.path.lexists(p) for p in (C['TOOLS'],C['ROOT'],C['STATE'],C['FIXTURE']))
 prereq=C['prerequisite_ref'](startup_sha)
 p=C['namespace_recheck'](startup_sha)
 data=C['accepted_inputs'](C['acceptance']()['sha256'],startup_sha)
 assert data[0]==p
 q=C['S']['root_gate']();tip=q['origin']()
 q['git']('merge-base','--is-ancestor',revision,tip)
 files={n:(HERE/n).read_bytes() for n in C['IMMUTABLE']}
 for rev in (revision,tip):q['blobs'](rev,{str(C['SOURCE']/n):C['sha'](v) for n,v in files.items()})
 bridge,b=P['admission'](REPO)
 for rev in (revision,tip):q['blobs'](rev,{str(C['SOURCE']/n):C['sha'](v) for n,v in bridge.items()})
 assert not set(files)&set(bridge)
 source=dict(schema='foundation-227-98265248-inert-publication-v6',checkout=str(REPO),source_revision=revision,tracked_tip=tip,
  operator_hashes={k:C['sha'](v) for k,v in files.items()},admission_hashes={k:C['sha'](v) for k,v in bridge.items()},
  guard_inputs={},guard_acceptance=C['acceptance'](),guard=C['guard'](),prerequisites=prereq,remote_contained=True,publication_authorized=False)
 files.update(bridge)
 draft=C['profile_draft'](*data,prereq=prereq)
 files.update({'prerequisite-binding.json':encode(prereq),'profile-inputs.json':encode(draft),
  'layout-intent.json':encode(dict(schema='foundation-epoch227-98265248-retained-layout-intent-v6',root=str(C['ROOT']),visible_root=str(C['VISIBLE']),inputs=draft['inputs'],initial_empty=C['INITIAL'])),
  'capability.json':encode(p['expected_capability']),'guard-link.json':encode(dict(acceptance=C['acceptance'](),guard=C['guard']())),
  'source-publication.json':encode(source),'inert':Path(C['INERT']['path']).read_bytes(),
  'previous-controls-binding.json':Path(C['EOFCODE']/'controls-binding.json').read_bytes(),
  'controls-binding.json':encode(C['M']['J']['binding'](json.loads((C['EOFCODE']/'controls-binding.json').read_bytes())))})
 assert C['sha'](files['inert'])==C['INERT']['sha256']
 for name,raw in files.items():
  if name.endswith('.py'):ast.parse(raw,name)
 files['asset-bindings.json']=encode({n:C['sha'](v) for n,v in files.items()})
 return files,q

def summary(files):
 hashes={n:C['sha'](raw) for n,raw in files.items()}
 return dict(sha256=C['sha'](encode(hashes)),files=hashes,destination=str(C['TOOLS']),
  prerequisites=json.loads(files['prerequisite-binding.json']),guard=C['guard'](),fixture_started=False,
  profile_accepted=False,current_resource_fit_performed=False,replay_admitted=False,publication_authorized=False)

def seal(stage,files,q):
 assert stage.parent==Path('/home/ubuntu/.jetstreamer-private') and stage.name=='227-98265248-inert-startup-stage-dec13-v6-eof5-postscratchfailure'
 assert stage.resolve()==stage and not os.path.lexists(stage) and not os.path.lexists(C['TOOLS'])
 stage.mkdir(mode=0o700)
 members=[]
 for name,raw in sorted(files.items()):
  assert name==Path(name).name
  member=save(stage/name,raw)
  members.append(dict(name=name,source=member['path'],sha256=member['sha256'],mode=0o555 if name=='inert' else 0o444))
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['TOOLS']),members=members)
 reference=save(stage/'deployment-plan.json',encode(plan));receipt=q['seal'](plan,reference)
 assert C['bound'](receipt)['plan_sha256']==reference['sha256']
 controller=runpy.run_path(str(C['TOOLS']/'startup-controller.py'))
 support=runpy.run_path(str(C['TOOLS']/'fixture_support.py'))
 _,draft,_=controller['checked_assets'](controller['operations'](support),support)
 assert draft==json.loads(files['profile-inputs.json'])
 return save(stage/'prepared.json',encode(dict(summary(files),plan=reference,seal=receipt,report_required=True,separate_admission_required=True)))

if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('action',choices=['review','seal']);ap.add_argument('--revision',required=True)
 ap.add_argument('--startup-sha',required=True);ap.add_argument('--aggregate');ap.add_argument('--stage',type=Path)
 args=ap.parse_args();assert (args.action=='seal')==bool(args.aggregate)==bool(args.stage)
 files,q=render(args.revision,args.startup_sha);result=summary(files)
 if args.action=='seal':
  assert result['sha256']==args.aggregate;result['sealed_controls']=seal(args.stage,files,q)
 print(json.dumps(result,sort_keys=True))
