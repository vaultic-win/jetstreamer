"""Pure finalizer gate tests. The fixture objects below are synthetic, not receipts."""
import copy,json,runpy,unittest
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('prepare-posthelper-request.py')))
Q=json.loads(Path(__file__).with_name('qualification-plan.json').read_text())
class FinalizerTests(unittest.TestCase):
    def pair(self):
        parent={'path':str(M['PARENT']),'sha256':'c'*64}
        m=dict(revision='b'*40,source_inputs=[],dependencies=Q['dependencies'],commands=Q['commands'],source=Q['source'],
            source_packet=Q['source_packet'],recovery_fixture=Q['recovery_fixture'],normal_selectors=Q['normal_selectors'],
            ignored_selectors=Q['ignored_selectors'],tests=Q['tests'],parent_verified_drain=parent)
        a=dict(cgroup_drained=True,tests_passed=True,normal_tests_passed=13,ignored_tests_passed=2,
            actual_retained_input_tests_passed=True,parent_or_worker_rebuilt=False,namespace_executed=False,
            source_revision=m['revision'],source_inputs=[],dependencies=m['dependencies'],commands=m['commands'],parent_verified_drain=parent,
            pid1_success='s=synthetic;b=synthetic',invocation_id='1'*32,test_environment={'EPOCH212_PARENT_DRAIN_SHA256':parent['sha256']},
            artifact={'path':str(M['KIT']/'output/runtime-consumer'),'sha256':'d'*64})
        return a,m,parent
    def test_positive_metadata_contract(self):
        a,m,p=self.pair();M['acceptance_fields'](a,m,Q,p)
    def test_missing_actual_parent_and_missing_test_environment(self):
        a,m,p=self.pair()
        for change in [None,{'path':str(M['PARENT']),'sha256':None},{'path':'/old/verified-drain.json','sha256':'c'*64}]:
            b=copy.deepcopy(a);b['parent_verified_drain']=change
            with self.assertRaises((AssertionError,KeyError,TypeError)):M['acceptance_fields'](b,m,Q,p)
        b=copy.deepcopy(a);b['test_environment']={}
        with self.assertRaises((AssertionError,KeyError)):M['acceptance_fields'](b,m,Q,p)
    def test_false_or_missing_acceptance_fields(self):
        a,m,p=self.pair()
        for key in ['cgroup_drained','tests_passed','normal_tests_passed','ignored_tests_passed','actual_retained_input_tests_passed',
                'parent_or_worker_rebuilt','namespace_executed','source_revision','source_inputs','dependencies','commands','parent_verified_drain',
                'pid1_success','invocation_id','artifact']:
            b=copy.deepcopy(a);b[key]=None
            with self.assertRaises((AssertionError,KeyError,TypeError,AttributeError),msg=key):M['acceptance_fields'](b,m,Q,p)
    def test_compiled_source_and_embedded_fixture_cannot_drift(self):
        a,m,p=self.pair()
        for key in ['source','source_packet','recovery_fixture','normal_selectors','ignored_selectors','tests']:
            b=copy.deepcopy(m);b[key]=None
            with self.assertRaises((AssertionError,KeyError,TypeError)):M['acceptance_fields'](a,b,Q,p)
    def test_rejects_old_artifact_and_zero_invocation(self):
        a,m,p=self.pair()
        for key,val in [('artifact',{'path':'/old/runtime-consumer','sha256':'d'*64}),('invocation_id','0'*32)]:
            b=copy.deepcopy(a);b[key]=val
            with self.assertRaises(AssertionError):M['acceptance_fields'](b,m,Q,p)
if __name__=='__main__':unittest.main()
