"""Read-only E264 metadata tests for the E231 release."""
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/'after_trigger.py'))
D = runpy.run_path(str(HERE.parent/'joint_dispatch_212_264_266_v4/dispatch.py'),init_globals={'EPOCH':'264'})

def fixture():
    refs={k:D['checked'](D[root]/name,digest) for k,(root,name,digest) in A['PINS'].items()}
    values={k:json.loads(Path(ref['path']).read_bytes()) for k,ref in refs.items()}
    ref=D['checked'](D['NEW']/'dispatch-scope.json','78af6f3549767509ee9f7eae890e420144094fa450805edae89c1d2dbd5fc772')
    inst=D['checked'](D['NEW']/'installation.json','af972032efed044682cdfc871951aeb508dac3b20e6d7347a50072aa1dada404')
    return json.loads(Path(ref['path']).read_bytes()),ref,inst,refs,values

class Trigger(unittest.TestCase):
    def test_consume_only_exact_evidence(self):
        A['evidence'](*fixture())

    def test_wiring(self):
        a=fixture()
        for idx in (1,2):
            variant=copy.deepcopy(a)
            variant[idx]['sha256']='0'*64
            with self.assertRaises(AssertionError):
                A['evidence'](*variant)
        for name in ('dispatch','exit','terminal','launch','admission'):
            variant=copy.deepcopy(a)
            variant[3][name]['sha256']='0'*64
            with self.assertRaises(AssertionError):
                A['evidence'](*variant)

    def test_mutations(self):
        a=fixture()
        for path in ('installed.switched','installed.original_files_unchanged','installed.unit_started_by_operator',
                     'installed.admission_issued','installed.publication_authorized','installed.scope',
                     'dispatch.actor','dispatch.owner.InvocationID','dispatch.owner.AllowedCPUs','dispatch.owner.Id',
                     'dispatch.owner.MainPID','dispatch.owner.MemoryMax','dispatch.closure.registration',
                     'admission.fit.fleet','admission.fit.verification_roster','admission.fit.roster_release',
                     'admission.fit.memory_bytes','admission.fit.cpus','admission.scope','admission.verifier',
                     'admission.joint_scope','admission.dispatch','admission.publication_authorized',
                     'launch.terminal','launch.owner.InvocationID','launch.owner.MainPID','launch.owner.ControlGroup',
                     'launch.owner.MemorySwapMax','launch.owner.ActiveState','launch.owner.MemoryMax',
                     'poh.reader','poh.blocks','poh.skipped_slots','poh.positions','poh.full_poh_verified',
                     'poh.archive','poh.manifest','poh.verifier_invocation','poh.producer_invocation',
                     'terminal.guard_drained','terminal.producer_drained','terminal.last_slot','terminal.state',
                     'terminal.epoch','terminal.launch','exit.boot_id','exit.producer_invocation','exit.producer_pid'):
            with self.subTest(path=path):
                variant=copy.deepcopy(a)
                d=variant[4]
                keys=path.split('.')
                for key in keys[:-1]:
                    d=d[key]
                orig=d[keys[-1]]
                d[keys[-1]]=not orig if type(orig)==bool else None
                with self.assertRaises(AssertionError):
                    A['evidence'](*variant)

    def test_original_runtime(self):
        prior=HERE.with_name('epoch231_99958116_producer_width_v1')
        for name in ('launch.py','fit.py','lifecycle.py','operator_io.py','preflight.py','projection.py',
                     'projection_v3.py','token.py','width-alias.json','seal_release.py'):
            self.assertEqual((prior/name).read_bytes(),(HERE/name).read_bytes())

if __name__=='__main__':
    unittest.main()
