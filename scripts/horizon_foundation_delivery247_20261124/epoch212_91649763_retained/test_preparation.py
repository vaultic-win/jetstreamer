"""Source/metadata checks only. Never imports the runtime or executes its commands."""
import ast
import hashlib
import json
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
PARENT=TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91649763_parent'
OLD=HERE.parent/'epoch212_91642648_recovered_namespace.py'
NEW=HERE.parent/'epoch212_91649763_retained_namespace.py'
RUST=TREE/'tools/horizon257-source-profile/src/bin/epoch212_91649763_runtime.rs'
def funcs(text):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
def adapt(text):
    return text.replace('91642648-replay-preparation-dec11-v2','91649763-replay-preparation-dec11-v1').replace('91642648-workerless-dec11-v2','91649763-workerless-dec11-v1').replace('91642648-recovered-v1','91649763-retained-v1').replace('91642648-namespace-','91649763-namespace-').replace('"91635542..=91642648"','"91635542..=91649763"').replace('91635542..91642649','91635542..91649764').replace('snapshot verification: 2 snapshot hash(es)','snapshot verification: 3 snapshot hash(es)').replace('1 post-bootstrap checkpoint(s) in replay range','2 post-bootstrap checkpoint(s) in replay range').replace('foundation-212-91642648-recovered-namespace-drain-v1','foundation-212-91649763-retained-namespace-drain-v1')
class Preparation(unittest.TestCase):
 def test_qualified_lifecycle_is_preserved(self):
    a,b=funcs(adapt(OLD.read_text())),funcs(NEW.read_text())
    self.assertEqual(set(a),set(b))
    for name in a:
      if name!='scope':self.assertEqual(a[name],b[name],name)
 def test_new_scope_only_transports_rust_integrity_result(self):
    tree=ast.parse(NEW.read_text());scope=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='scope')
    body=ast.unparse(scope)
    self.assertIn("consumer['path'], 'namespace'",body)
    self.assertNotIn('parent_requalification',body)
    self.assertNotIn('cold_checkpoint',body)
    self.assertIn('Deactivated successfully.',body)
    self.assertIn("prepared['native_compiler_drain']",body)
    self.assertIn('parent_verified_drain',body)
    self.assertIn('check=True',body)
 def test_all_six_future_native_selectors_match_actual_recipe(self):
    recipe=json.loads((PARENT/'recipe.json').read_bytes());s=RUST.read_text()
    for name in recipe['tests']:self.assertEqual(s.count('"'+name+'"'),1,name)
    self.assertEqual(len(recipe['tests']),6)
    self.assertEqual(recipe['ignored_tests'],['epoch212_presence::tests::retained_following_actual_census_matches_every_corrected_index_entry'])
 def test_parent_schema_is_distinct_from_old_recovery(self):
    s=RUST.read_text();body=s[s.index('fn parent_fields'):s.index('fn source_fields')]
    self.assertIn('foundation-212-91649763-parent-verified-drain-v1',body)
    self.assertNotIn('original_compiler_result',body)
    self.assertNotIn('consumer_check',body)
    self.assertNotIn('qualification_invocation',body)
 def test_bound_old_bank_is_retained_not_renamed(self):
    s=RUST.read_text();self.assertIn('horizon212-91642648-frozen-bank-dec11-v1/verified-drain.json',s)
    self.assertIn('8c2f57b12c76e2880aed92f54f37412697c31ad7f133e73dd017e5c7565d03b7',s)
    self.assertIn('old_bank_parent_requalification',s)
    self.assertIn('92000597123',s);self.assertIn('92024232604',s)
 def test_exact_two_compact_corrections_only(self):
    s=RUST.read_text();self.assertIn('json!([91638123, 91647491])',s)
    self.assertIn('64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9',s)
    self.assertIn('12500',s);self.assertIn('14222',s)
 def test_no_payload_read_in_retained_identity_loop(self):
    s=RUST.read_text();body=s[s.index('let mut rows ='):s.index('let node =')]
    self.assertIn('metadata(p, true)',body)
    for forbidden in ['File::open','fs::read','artifact(']:self.assertNotIn(forbidden,body)
 def test_no_host_launch_or_network_in_integrity_consumer(self):
    s=RUST.read_text()
    for forbidden in ['std::process','Command::','reqwest','TcpStream','systemctl','journalctl']:self.assertNotIn(forbidden,s)
 def test_stage_has_no_production_mutation(self):
    s=RUST.read_text();body=s[s.index('fn stage('):s.index('fn main(')]
    self.assertIn('create(&dir)',body)
    self.assertNotIn('create_dir(ROOT)',body)
    self.assertNotIn('Command',body)
    self.assertIn('"namespace_started":false',body.replace(' ',''))
 def test_runtime_fixture_target_is_new_and_frozen_bank_old(self):
    tree=ast.parse(NEW.read_text());const={}
    for n in tree.body:
      if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):const[n.targets[0].id]=ast.unparse(n.value)
    for k in ['PREPARATION','KIT','PRODUCTION','UNIT']:self.assertIn('91649763',const[k])
    self.assertIn('91642648-frozen-bank',const['FREEZE'])
    cpu=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Tuple))
    self.assertEqual(ast.literal_eval(cpu.value),(40,44))
if __name__=='__main__':unittest.main()
