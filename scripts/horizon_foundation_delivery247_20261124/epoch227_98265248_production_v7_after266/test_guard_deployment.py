"""In-memory seal models only. These are never native qualification receipts."""
from pathlib import Path
import copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'guard_deployment.py'))
ROOT=HERE.parents[2]

def model(acceptance,docs):
 accepted=docs[acceptance['path']];recipe=docs[accepted['recipe']['path']]
 O=runpy.run_path(str(HERE.with_name('epoch227_98265248_guard_operator_v7_after266')/'test_operator.py'))
 a,_=O['admission']();C=O['C'];ref=lambda name,letter:dict(path=str(D['KIT']/name),sha256=letter*64)
 pubref=ref('source-publication.json','4');recipe['publication']=pubref
 hashes={name:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for name,path in C['source_paths']().items()}
 pub=dict(schema='foundation-227-98265248-guard-operator-publication-v7',revision=accepted['source_revision'],remote_contained=True,publication_authorized=False,
  operator_sources=C['source_paths'](),operator_hashes=hashes,source_hashes={path:hashes[name] for name,path in C['source_paths']().items()})
 docs[pubref['path']]=pub
 controls=ref('controls-binding.json','5');docs[controls['path']]=a['controls']['controls']
 hashes=dict(hashes,**{name:r['sha256'] for name,r in recipe['sources'].items()},**{'compiler-recipe.json':accepted['recipe']['sha256'],'source-publication.json':pubref['sha256'],'controls-binding.json':controls['sha256']})
 rows=[dict(name=name,source=str(D['STAGE']/name),sha256=h,mode=0o444) for name,h in sorted(hashes.items())]
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(D['KIT']),members=rows)
 digest=hashlib.sha256((json.dumps(plan,sort_keys=True,indent=2)+'\n').encode()).hexdigest()
 sealed=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(D['KIT']),sealer_sha256=D['SEALER'],plan_sha256=digest,
  members=[dict(r,mode='0444',bytes=1) for r in rows],remote_mutations=False,r2_mutations=False,publication_authorized=False,replay_launch_authorized=False)
 sealref=ref('deployment-seal-receipt.json','6');docs[sealref['path']]=sealed
 launch=docs[accepted['launch']['path']];a['recipe']=accepted['recipe'];a['source_publication']=pubref;a['actor']=dict(path=str(D['KIT']/'build.py'),sha256=hashes['build.py'])
 docs[launch['admission']['path']]=a
 return D['validate'](sealref,acceptance,lambda r:docs[r['path']])

class Tests(unittest.TestCase):
 def sample(self):
  G=runpy.run_path(str(HERE.with_name('epoch227_98265248_guard_v7_after266')/'test_guard.py'))
  ref,docs=G['model']();deployment=model(ref,docs);return ref,docs,deployment
 def test_actual_source_shape_all38members_and_separate_guard_evidence(self):
  ref,docs,proof=self.sample();self.assertEqual(proof['acceptance'],ref)
  self.assertEqual(len(docs[proof['seal']['path']]['members']),38)
  startup=(HERE.with_name('epoch227_98265248_startup_v7_aftereof5_postguardfailure')/'guard_deployment.py').read_bytes()
  self.assertEqual(startup,(HERE/'guard_deployment.py').read_bytes())
 def test_missing_member_wrong_plan_unsealed_operator_and_foreign_admission_rejected(self):
  ref,docs,proof=self.sample()
  changes=[(proof['seal']['path'],'destination','/foreign'),(proof['seal']['path'],'plan_sha256','0'*64),(proof['seal']['path'],'members',[]),
   (proof['seal']['path'],'remote_mutations',True),(proof['publication']['path'],'operator_hashes',{}),(proof['publication']['path'],'remote_contained',False),
   (proof['admission']['path'],'control_pair',{}),(proof['admission']['path'],'recipe',{}),(proof['recipe']['path'],'source_revision','0'*40)]
  for path,key,value in changes:
   changed=copy.deepcopy(docs);changed[path][key]=value
   with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):D['validate'](proof['seal'],ref,lambda r:changed[r['path']])
  for key,value in [('mode','0644'),('bytes',0),('sha256','0'*64),('source','/foreign')]:
   changed=copy.deepcopy(docs);changed[proof['seal']['path']]['members'][0][key]=value
   with self.subTest(member=key),self.assertRaises(AssertionError):D['validate'](proof['seal'],ref,lambda r:changed[r['path']])
if __name__=='__main__':unittest.main()
