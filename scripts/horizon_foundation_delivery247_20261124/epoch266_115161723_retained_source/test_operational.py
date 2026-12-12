"""Offline parser/renderer checks. Synthetic native output is never an acceptance."""
import ast
import copy
import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

import namespace_plan as n
import prepare_operational as p

REV='fccde3ba30a05d9c42a89c3e769a9b017139bcd8'

def source_fixture():
    return p.get(p.D/'source-prospect.json'),p.get(p.D/'profile.json'),p.get(p.DONORS/'namespace_scope.json')

class OperationalTests(unittest.TestCase):
    def test_render_is_inert_and_recipe_exact(self):
        with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
            files=p.render(REV)
            actor={'__name__':'offline_parser_fixture'}
            exec(compile(files['build.py'],'draft-build.py','exec'),actor)
            recipe=json.loads(files['recipe.json'])
            self.assertEqual(actor['validate_recipe'](recipe),recipe['commands'])
            for name in ['control_pair.py','admit_source.py','finish_source.py','namespace_plan.py','prepare_operational.py']:
                runpy.run_path(str(p.HERE/name))
        self.assertFalse(json.loads(files['published-source.json'])['source_bytes_published'])
        manifest=json.loads(files['sources.json'])
        self.assertEqual(manifest['dependencies'],p.get(p.D/'source-build-recipe-final.json')['dependencies'])
        self.assertEqual(len(manifest['dependencies']),3)
        self.assertEqual(manifest['rustc']['sha256'],'3690cc576ede140504698405d5d8fa3826aaadbe71699c6c4ed0a565d6f493e2')
        self.assertEqual(recipe['hard_ram'],1<<30)
        self.assertEqual(recipe['persistent_disk_bytes'],128<<20)
        self.assertEqual(recipe['maximum_seconds'],120)
        self.assertEqual(recipe['swap'],0)
        self.assertEqual(manifest['members'],{k:p.sha(v) for k,v in files.items() if k!='sources.json'})

    def test_recipe_mutations_and_native_selector_parser(self):
        files=p.render(REV);actor={'__name__':'offline_parser_fixture'}
        exec(compile(files['build.py'],'draft-build.py','exec'),actor)
        recipe=json.loads(files['recipe.json'])
        for mutation in ['revision','closure','argv','selector','destination']:
            r=copy.deepcopy(recipe)
            if mutation=='revision':r['revision']='0'*40
            if mutation=='closure':r['commands'][3]['argv'][3]='1'*64
            if mutation=='argv':r['commands'][0]['argv'].append('--cfg=bad')
            if mutation=='selector':r['commands'][1]['required_selectors'].pop()
            if mutation=='destination':r['output_directory']+='/other'
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):actor['validate_recipe'](r)
        synthetic='\n'.join(['running 6 tests',*['test '+x+' ... ok' for x in actor['SELECTORS']],'test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;'])
        actor['validate_tests'](synthetic)
        for text in [synthetic.replace(actor['SELECTORS'][0],'unrelated'),synthetic+'\ntest '+actor['SELECTORS'][0]+' ... ok',synthetic.replace('0 failed','1 failed')]:
            with self.assertRaises(AssertionError):actor['validate_tests'](text)

    def test_admission_caps_and_deployment_binding(self):
        source=(p.HERE/'admit_source.py').read_text();tree=ast.parse(source)
        literals={x.value for x in ast.walk(tree) if isinstance(x,ast.Constant) and isinstance(x.value,str)}
        self.assertTrue({'AllowedCPUs=56-57','CPUAffinity=56-57','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=120','TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777','LimitFSIZE=134217728'}<=literals)
        self.assertIn("source_check(plan_ref)",source)
        self.assertIn("['plan_sha256']==plan_ref['sha256']",source)
        self.assertIn("source_bytes_published'] is True",source)
        self.assertIn("checked()==pair",source)
        self.assertIn("fitter['live']",source)

    def test_new_namespace_plan_uses_real_held_metadata(self):
        plan=p.namespace();profile=plan['profile']
        self.assertEqual((profile['first_slot'],profile['last_slot']),(115133734,115161723))
        self.assertIsNone(profile['source']);self.assertTrue(plan['source_acceptance_pending'])
        self.assertEqual(len(profile['readonly_bindings']),5)
        self.assertEqual([x['slot'] for x in profile['checkpoint_chain']],[115133733,115139016,115143762,115150480,115155416])
        self.assertEqual(profile['argv'][6],'--qualification-end-slot=115161723')
        self.assertEqual(plan['proposed_cpus'],[60,61])
        self.assertEqual(plan['required_readonly_flags'],['ro','nosuid','nodev','noexec'])
        self.assertFalse(plan['host_mount_namespace_copied']);self.assertFalse(plan['boot_id_copied'])
        self.assertFalse(plan['namespace_qualified']);self.assertFalse(plan['copied_worker_eof_qualified'])
        self.assertEqual(plan['worker_execution_route']['probe_directory'],n.ROOT+'/scratch/worker-execution-proof')
        self.assertIn('empty stdin',' '.join(plan['guarded_eof_sequence']))
        self.assertNotEqual(profile['node']['path'],plan['source_runtime_provenance']['parent']['path'])
        self.assertEqual(profile['node']['sha256'],plan['source_runtime_provenance']['parent']['sha256'])

    def test_namespace_rejects_wrong_held_checkpoint_and_argv(self):
        original,prior,scope=source_fixture();plan=p.namespace()
        refs=dict(prospect=plan['source_prospect'],closure=plan['closure_binding'],terminal=plan['profile']['predecessor_terminal'],drain=plan['profile']['predecessor_poh'],namespace_drain=plan['previous_namespace_receipt'],old_scope=plan['old_scope_reference'])
        for mutation in ['held','checkpoint','argv','root','node']:
            q,s=copy.deepcopy(original),copy.deepcopy(scope)
            if mutation=='held':q['held_input_custody'][0]['inode']+=1
            if mutation=='checkpoint':q['checkpoint_chain'][1]['write_count']+=1
            if mutation=='argv':s['profile']['argv'].append('--skip-verify')
            if mutation=='root':s['profile']['run_root']+='/other'
            if mutation=='node':q['node']['sha256']='1'*64
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):n.build_plan(q,prior,s,refs)

    def test_source_binding_parser_with_synthetic_receipts(self):
        # This isolated in-memory fixture tests linkage only; no receipt is saved.
        plan=p.namespace();source_sha='1'*64
        r=lambda name:dict(path=n.COMPILER+'/'+name,sha256='2'*64)
        candidate_ref=r('output/source-candidate.json');build_ref=r('output/build.json');acceptance_ref=r('accepted-build.json')
        candidate=dict(schema='foundation-266-115161723-retained-source-candidate-v1',epoch=266,bootstrap_slot=115133733,first_slot=115133734,recorded_first_slot=115133734,last_slot=115161723,positions=27990,blocks=22400,skips=5590,source_inputs=plan['source_prospect'],closure_binding=plan['closure_binding'],checkpoint_chain=plan['profile']['checkpoint_chain'],checkpoint_names=plan['profile']['checkpoint_names'],runtime_provenance=plan['source_runtime_provenance'],overlap=dict(positions=21683,checkpoint=plan['profile']['overlap']['checkpoint'],all_ten_checkpoint_fields_required=True,strict_comparison_required=True),cursor_policy=dict(normalize=False,historical_delta_may_be_applied=False),**{k:False for k in ['current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized']})
        output='\n'.join([*['test tests::'+x+' ... ok' for x in n.SELECTORS],'test result: ok. 6 passed; 0 failed; 0 ignored;'])
        build=dict(schema='foundation-266-115161723-retained-source-build-v1',proposal=candidate_ref,tests_passed=True,normal_test_count=6,invocation_id='3'*32,build_checkout_revision=REV,source_hashes={n.SOURCE:source_sha},actual_source_validation_succeeded=True,actual_source_validation_output=candidate_ref['sha256']+' '+candidate_ref['path']+'\n',command_results=[dict(phase=x,exit_code=0) for x in ['test-compile','tests','source-compile','actual-source-validation']],test_output=output,admission=r('admission.json'),publication_authorized=False)
        acceptance=dict(build,build=build_ref,launch=r('launch.json'),cgroup_drained=True,pid1_success='s=synthetic-parser-fixture')
        launch=dict(owner=dict(InvocationID='3'*32),admission=r('admission.json'))
        def check(a,b,c,l):return n.bind_source(plan,acceptance_ref,a,build_ref,b,l,candidate_ref,c,source_sha,REV)
        result=check(acceptance,build,candidate,launch)
        self.assertFalse(result['source_acceptance_pending']);self.assertFalse(result['namespace_qualified'])
        for mutation in ['iid','selector','source','checkpoint','cursor','authority','admission','parent']:
            a,b,c,l=map(copy.deepcopy,[acceptance,build,candidate,launch])
            if mutation=='iid':l['owner']['InvocationID']='4'*32
            if mutation=='selector':a['test_output']=b['test_output']=output.replace(n.SELECTORS[0],'unrelated')
            if mutation=='source':a['source_hashes']=b['source_hashes']={n.SOURCE:'4'*64}
            if mutation=='checkpoint':c['checkpoint_chain'][1]['tick_height']+=1
            if mutation=='cursor':c['cursor_policy']['normalize']=True
            if mutation=='authority':c['replay_admitted']=True
            if mutation=='admission':l['admission']['sha256']='4'*64
            if mutation=='parent':c['runtime_provenance']['parent']['path']+='/wrong'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):check(a,b,c,l)

if __name__=='__main__':unittest.main()
