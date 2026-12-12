"""Read-only route, stop evidence, and generation-pin regression checks."""
import ast
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
render = runpy.run_path(str(HERE/'render_profile.py'))
namespace = runpy.run_path(str(HERE/'prepare_namespace.py'))
launcher = runpy.run_path(str(HERE/'launch.py'))
pins = runpy.run_path(str(HERE/'pin_controls.py'))
RELEASE = namespace['V'] / 'horizon212-91671049-controls-dec12-v3-native/native-roster-release.json'


class ResourceRetry(unittest.TestCase):
    def test_actual_stop_and_foreign_attempt(self):
        receipts = render['resource_failure']()
        fn = render['resource_failure']
        for label, key, value in [('terminal','state','checkpoint-verified'),('terminal','producer_drained',False),
                                  ('intent','producer_invocation_id','0'*32),('intent','reason','free-space'),
                                  ('drain','scratch_deleted',True),('drain','plan_sha256','0'*64)]:
            def changed(ref):
                body = render['read'](ref)
                if ref == receipts[label]:
                    body[key] = value
                return body
            with self.subTest(label=label, key=key), mock.patch.dict(fn.__globals__, read=changed):
                with self.assertRaises(AssertionError):
                    fn()

    def test_render_new_held_namespace_metadata_only(self):
        accept = '9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be'
        release_sha = '9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df'
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)/'stage'
            namespace['stage_plan'](accept, RELEASE, release_sha, stage)
            plan = json.loads((stage/'namespace-plan.json').read_bytes())
            self.assertEqual(plan['source_compiler_acceptance']['sha256'], accept)
            self.assertEqual(plan['native_release']['sha256'], release_sha)
            self.assertEqual(len(plan['bindings']), 4)
            fixture = Path(str(render['ROOT'])+'-fixture-v1')
            self.assertTrue(all(Path(r['destination']).is_relative_to(fixture) for r in plan['bindings']))
            for ref in render['resource_failure']().values():
                self.assertIn(ref, plan['static_evidence'])
            self.assertFalse(any('99689371-retained-v1/' in arg for arg in plan['argv']))

    def test_current_failure_cannot_satisfy_second_attempt(self):
        old = runpy.run_path(str(HERE.with_name('epoch230_99689371_retained')/'launch.py'))
        for k in ('ROOT','STATE','UNIT','GUARD','TERMINAL','FLAG','MONITOR','STARTUP_SCOPE','VERIFIER','VERIFIER_INSTALL_PATH'):
            self.assertNotEqual(old[k], launcher[k], k)
        self.assertEqual(render['FIRST'],99_665_645)
        self.assertEqual(render['END'],99_689_371)
        self.assertEqual(launcher['ROOT'], render['ROOT'])
        self.assertEqual(launcher['STATE'], render['STATE'])
        self.assertIn('HOME_CAP = 288 << 30', ast.unparse(ast.parse((HERE/'disk_startup.py').read_text())))

    def test_native_selectors_and_pending_pins(self):
        sel = runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS']
        roster_src = pins['ROSTER'].read_text()
        fleet_src = pins['FLEET'].read_text()
        terminal_src = pins['HOURLY'].read_text()+pins['POH'].read_text()
        for group, src in [('roster',roster_src),('fleet',fleet_src),('collector',terminal_src)]:
            for name in sel[group]:
                self.assertIn('fn '+name.rsplit('::',1)[-1]+'(',src)
        self.assertIn('288 << 30',roster_src)
        self.assertIn('DISK_99689371_RETRY_230_CAP: u64 = 288 << 30',fleet_src)
        self.assertIn('"'+launcher['FLAG']+'"',roster_src)
        self.assertIn('"'+launcher['MONITOR']+'"',roster_src)
        p = HERE/'unwritten-example'; digest='d'*64
        helper = pins['substitutions']; token='E230_RETRY_PROFILE_SHA256'
        self.assertEqual(helper([(token,digest,[p])],{p:token}),{p:digest})
        self.assertEqual(helper([(token,digest,[p])],{p:digest}),{})
        with self.assertRaises(ValueError):
            helper([(token,digest,[p])],{p:'foreign value'})


if __name__ == '__main__':
    unittest.main()
