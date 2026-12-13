"""Only in-memory source and future metadata models; no installation or host action."""
from pathlib import Path
import ast,copy,runpy,unittest
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));R=runpy.run_path(str(HERE/'registry.py'))
C=runpy.run_path(str(HERE.with_name('epoch227_98265248_combined_source_v1')/'render.py'))
def prior(epoch):
 a=P['actor'](epoch);names={'verify-private.py','source-gate.py','dispatch-scope.json',a['DISPATCH'],'account_controller.py','account_controller_v1.py','deployment-seal-receipt.json','SHA256SUMS','installation.json','verified-installation.json'}
 members={n:format(i+1,'064x') for i,n in enumerate(sorted(names))}
 return dict(epoch=epoch,root=str(a['NEW']),members=members,receipt=dict(path=str(a['NEW']/'verified-installation.json'),sha256=members['verified-installation.json']),publication_authorized=False)
class Tests(unittest.TestCase):
 def test_successor_actor_preserves_original_worker_and_all_earlier_files(self):
  for epoch in (212,266):
   result=P['render'](epoch,prior(epoch));a=P['actor'](epoch);code=result['actor'].decode();tree=ast.parse(code)
   constants={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,(ast.Constant,ast.Dict))}
   self.assertEqual(constants['V1'],a['V1']);self.assertEqual(constants['PRIOR'],prior(epoch)['members'])
   self.assertEqual(constants['SOURCE'],result['source']);self.assertEqual(constants['PROJECTOR_SHA'],P['sha'](result['projectors']['account_controller.py']))
   self.assertIn('account_controller_previous.py',code)
   self.assertTrue(result['worker_unchanged'] and result['collector_unchanged'])
   if epoch==212:
    for name,h in a['PRIOR'].items():self.assertIn(str(a['PREVIOUS']/name),code);self.assertIn(h,code)
 def test_actor_rejects_foreign_or_incomplete_predecessor(self):
  for epoch in (212,266):
   for mutate in [lambda p:p.update(root='/foreign'),lambda p:p['members'].pop('installation.json'),lambda p:p['receipt'].update(sha256='0'*64),lambda p:p.update(publication_authorized=True)]:
    row=prior(epoch);mutate(row)
    with self.subTest(epoch=epoch),self.assertRaises((AssertionError,KeyError)):P['render'](epoch,row)
 def test_predecessor_chain_is_required_before_generation(self):
  for epoch in (212,266):
   r=prior(epoch)['receipt']
   with self.assertRaises((AssertionError,KeyError)):P['predecessor'](epoch,r,lambda r:{},lambda p:{},None,'a'*40)
 def test_successor_installer_preserves_atomic_exchange_and_all_compiler_drains(self):
  module=runpy.run_path(str(HERE/'transition_source.py'))
  generated={e:P['render'](e,prior(e)) for e in (212,266)};raw=module['render'](generated);tree=ast.parse(raw)
  original=ast.parse((P['OLD']/'transition.py').read_text())
  funcs=lambda t:{n.name:ast.dump(n,include_attributes=False) for n in t.body if isinstance(n,ast.FunctionDef)}
  before,after=funcs(original),funcs(tree)
  for name in ('exchange','switch_layout','layout','no_attempt','active','install','compare_prepared','checked_package'):
   self.assertEqual(after[name],before[name],name)
  self.assertIn(b"==21",raw);self.assertIn(b"OLD_GATE['compiler_drains']",raw)
  self.assertIn(b"new['joint_collector']=bindings['collector']",raw)
  self.assertIn(b"new['collector']=GATE['PEER_COLLECTOR']",raw)
  self.assertIn(b"account_controller_previous.py",raw)
 def test_registry_keeps_old_dispatchers_and_original_verify_collect_routes(self):
  values,_=C['render']();before=values[C['HANDOFF']];after=R['apply'](before)
  self.assertEqual(after.count('const AFTER256_DISPATCH:'),1);self.assertEqual(after.count('const AFTER227V7_DISPATCH:'),1)
  self.assertIn('let mut known = vec![original, &AFTER256_DISPATCH[i]];',after)
  for epoch in (212,266):
   for generation in ('after256','after227v7'):self.assertIn('fn retained'+str(epoch)+'_'+generation+'_preserves_worker_and_collect()',after)
  with self.assertRaises(AssertionError):R['apply'](after)
if __name__=='__main__':unittest.main()
