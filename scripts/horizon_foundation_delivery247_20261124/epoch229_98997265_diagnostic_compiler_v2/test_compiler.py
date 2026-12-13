"""Synthetic controller tests only. No host observation or compiler invocation."""
import ast
from copy import deepcopy
from pathlib import Path
import runpy
import unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'prepare.py'))
C=M['C'];H=M['H'];A=runpy.run_path(str(HERE/'actor.py'))
Q=runpy.run_path(str(HERE/'qualify.py'))
T=HERE.parents[2]

class Compiler(unittest.TestCase):
    def spec(self):return M['spec_for'](T,'build',dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1065/completion.json',sha256='a'*64),'b'*40,None,{})
    def output(self,step):
        return '\n'.join('test '+n+' ... ok' for n in step['required_selectors'])+'\ntest result: ok. '+str(step['required_passed'])+' passed; 0 failed; '+str(step['required_ignored'])+' ignored; 0 measured; 0 filtered out; finished in 0.00s\n'
    def accepted(self):
        spec=self.spec();cmd=spec['recipes']['build']['commands'];rows=[dict(phase=x['phase'],argv=x['argv'],environment=x.get('environment',{}),exit_code=0,stdout=self.output(x) if 'required_passed'in x else '') for x in cmd]
        return spec,dict(mode='build',unit=C['UNITS']['build'],schema='foundation-229-98997265-ab-source-bounded-v1',source_sha256=C['SOURCE_SHA'],rpc=C['CAPTURES'],tests_passed=True,physically_drained=True,authenticated_gcs_checked=False,original_index_comparison=False,proposal=None,compiler_acceptance=None,source_qualified=False,publication_authorized=False,replay_admitted=False,normalization_authorized=False,artifact=dict(path=str(C['BUILD']/'output/diagnostic-ab'),sha256='d'*64),commands=cmd,pid1_success='s=synthetic-only',invocation_id='c'*32,depfiles={x:{} for x in ('diagnostic-ab.d','diagnostic-ab-tests.d')},normal_test_count=14,ignored_selected_count=1,command_results=rows)
    def test_synthetic_acceptance(self):
        s,a=self.accepted();C['accepted_build'](a,s)
    def test_missing_backend_rejected(self):
        s,a=self.accepted();a['command_results'].pop(2)
        with self.assertRaises((AssertionError,ValueError)):C['accepted_build'](a,s)
    def test_wrong_backend_pin_rejected(self):
        s,a=self.accepted();a['command_results'][2]['environment']={'E229_DIAGNOSTIC_OPENSSL_SHA256':'e'*64}
        with self.assertRaises(AssertionError):C['accepted_build'](a,s)
    def test_missing_normal_selector_rejected(self):
        s,a=self.accepted();a['command_results'][1]['stdout']=a['command_results'][1]['stdout'].replace('test '+C['SELECTORS'][0]+' ... ok\n','')
        with self.assertRaises(AssertionError):C['accepted_build'](a,s)
    def test_wrong_source_rejected(self):
        s,a=self.accepted();a['source_sha256']='e'*64
        with self.assertRaises(AssertionError):C['accepted_build'](a,s)
    def test_undrained_rejected(self):
        s,a=self.accepted();a['physically_drained']=False
        with self.assertRaises(AssertionError):C['accepted_build'](a,s)
    def test_exact_prior_recipe(self):
        prior=runpy.run_path(str(HERE.with_name('epoch229_98997265_diagnostic_ab')/'prepare.py'))
        expected=prior['build_recipe'](C['TOOLS']['openssl']['sha256'])
        actual=C['recipes'](T)['build']['commands']
        normalized=[[a.replace('epoch229_98997265_diagnostic_ab_v2.rs','epoch229_98997265_diagnostic_ab.rs').replace('horizon229-98997265-diagnostic-ab-build-dec13-v2','horizon229-98997265-diagnostic-ab-build-dec13-v1') for a in x['argv']] for x in actual]
        self.assertEqual(normalized,expected['commands'])
        self.assertEqual(actual[2]['environment'],expected['command_environment']['2'])
    def test_render_without_staging(self):
        stage=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/synthetic-e229-compiler')
        files,r=M['render'](self.spec(),stage)
        self.assertEqual(r['unit'],C['UNITS']['build'])
        for n,b in files.items():
            if n.endswith('.py'):ast.parse(b)
        self.assertFalse(r['compiler_started'])
    def test_only_build_mode(self):
        with self.assertRaises(AssertionError):M['spec_for'](T,'capture',{},'b'*40,None,{})
        self.assertEqual(set(C['KITS']),{'build'})
    def test_exact_unchanged_fit(self):
        old=HERE.with_name('epoch264266_alternate_native')
        for n in ('fit.py','role229.py'):self.assertEqual((HERE/n).read_bytes(),(old/n).read_bytes())
        self.assertEqual(C['digest'](H['pricing_source']((HERE.with_name('epoch230_99695961_matrix_v1059')/'pricing.py').read_bytes())),C['digest']((HERE/'fit.py').read_bytes()))
    def test_exact_resource_contract(self):
        self.assertEqual((Q['C']['CPUS'],Q['C']['PHYSICAL']),([0,1],{0,1,64,65}))
        self.assertEqual((Q['C']['RAM'],Q['C']['WORK'],Q['C']['DISK'],Q['C']['LIMIT'],Q['C']['CUSTODY']),(1<<30,128<<20,128<<20,120,90))
        self.assertIn('PrivateNetwork=yes',Q['properties']())
    def test_depfile_scope(self):
        good='out: '+str(T/C['RUST'])+' '+str(T/C['REVIEW_PATH'])+'\n\n'
        A['require_depfile'](good,T)
        with self.assertRaises(AssertionError):A['require_depfile'](good.replace('\n\n',' /tmp/foreign.rs\n\n'),T)
    def test_current_role_checks_retained(self):
        s=(HERE/'qualify.py').read_text()
        self.assertIn("P['confirm'](I,census,report,fit)",s)
        self.assertIn("P['confirm'](I,census,report,a['fit'],saved=True)",s)
        self.assertIn("I['no_consumers']",s)
    def test_window(self):
        Q['C']['window'](2000,1789)
        with self.assertRaises(AssertionError):Q['C']['window'](2000,1790)

if __name__=='__main__':unittest.main()
