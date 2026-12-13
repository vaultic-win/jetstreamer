"""Pure dispatcher source checks. Do not consult a running service or runtime."""
import ast
import copy
import hashlib
import runpy
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/'render.py'))
A = runpy.run_path(str(HERE/'dispatch.py'))
DONOR = HERE.parent/'epoch264_114156709_after212_dispatch_v1'
MODULE = HERE.parents[2]/R['MODULE'].replace('.rs', '_retained212_91692166_dec13_v1.rs')
OLD = runpy.run_path(str(DONOR/'dispatch.py'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def functions(path):
    return {n.name:n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}


class TestOverlay(unittest.TestCase):
    def test_private_overlay_additive_and_fail_closed(self):
        old = MODULE.read_text()
        compiled = R['apply'](old)
        self.assertEqual(compiled.count(A['SOURCE']), 1)
        self.assertEqual(compiled.count(A['PREVIOUS_SOURCE']), 1)
        self.assertIn('return self.selected_after253(stage, target);', compiled)
        for row in R['SELECTORS']:
            self.assertIn('fn '+row['selector'].split('::')[-1]+'()', compiled)
        for bad in [old.replace('after212_replacement','other'), old.replace(R['PAST'],'wrong'), compiled]:
            with self.assertRaises(AssertionError):
                R['apply'](bad)

    def test_original_dispatch_logic(self):
        original = functions(DONOR/'dispatch.py')
        new = functions(HERE/'dispatch.py')
        for fn in original.keys()-{'validate_pair', 'qualify', 'dispatch', 'checked_unit_link'}:
            self.assertEqual(ast.dump(original[fn]),ast.dump(new[fn]))
        def opts(f):
            return next(ast.dump(n) for n in ast.walk(f) if isinstance(n,ast.Assign)
                        and any(isinstance(k,ast.Name) and k.id=='opts' for k in n.targets))
        self.assertEqual(opts(original['dispatch']),opts(new['dispatch']))
        body = (HERE/'dispatch.py').read_text()
        self.assertIn('old["actor"]["path"],"verify",a["sha256"]',body)
        self.assertIn('scope=scope["worker_scope"]',body)
        self.assertIn('prior_release["native_builds"]["collector"]',body)
        self.assertEqual(A['RETAINED_ACTOR'],digest(DONOR/'dispatch.py'))
        self.assertEqual(A['RETAINED_SOURCE'],OLD['SOURCE'])
        self.assertEqual(A['SELECTOR'],R['SELECTORS'][0]['selector'])
        for field in ('V1','RELEASE','WATCHER_IID','COLLECTOR','PRODUCER_IID','REGISTRATION','WATCH','STATE','RUNTIME'):
            self.assertEqual(A[field],OLD[field])
        self.assertNotEqual(A['NEW'],OLD['NEW'])

    def test_separate_builds_and_worker(self):
        ref = A['ref']
        scope = dict(schema='foundation-epoch264-114156709-after212-dispatch-v2',
                     publication_authorized=False, admission_issued=False, handback_unit=A['DISPATCH'],
                     collection_unit=A['COLLECTION'], worker_scope=ref(A['STATE']/'dispatch-scope.json',A['V1']['dispatch-scope.json']),
                     registration=ref(A['RUNTIME']/'cadence-registration.json',A['REGISTRATION']),
                     watcher=ref(A['RUNTIME']/'terminal-watcher.json',A['WATCH']),
                     actor=ref(A['NEW']/'verify-private.py',R['ACTOR']),verifier_unit=A['UNIT'],verifier_cpus=[28,29],
                     worker_actor=ref(A['STATE']/'verify-private.py',A['V1']['verify-private.py']),
                     previous_dispatch=ref(A['PREVIOUS']/'verified-installation.json','fec98ababc3740d399396835f76faaef3efc69303a42e43190bee699fc7e98e6'),
                     controller_projection=ref(A['NEW']/'account_controller.py',A['PROJECTOR_SHA']),
                     native=ref('/unused/native','a'*64),private='a'*40)
        builds = {k:dict(source_revision=scope['private'],tests_passed=True,publication_authorized=False,
                        source_hashes={A['SOURCE']:R['ACTOR'],A['PREVIOUS_SOURCE']:A['PREVIOUS_ACTOR'],
                                      A['RETAINED_SOURCE']:A['RETAINED_ACTOR'],A['ORIGINAL']:A['V1']['verify-private.py']},
                        invocation_id='a'*32,pid1_success='s=event',
                        artifact=ref('/unused/'+k,'b'*64),
                        per_depfile_source_hashes={'libhorizon_singleton211_launch.d':{'lib':'c'*64}})
                  for k in ('native','fleet')}
        builds['collector'] = {}
        builds['native']['additional_exact_tests'] = {A['SELECTOR']:'test '+A['SELECTOR']+' ... ok\n1 passed; 0 failed; 0 ignored'}
        release = dict(schema='foundation-private-verification-roster-release-v1',producer_admitted=False,
                       publication_authorized=False,build=scope['native'],roster=builds['native']['artifact'],
                       source_revision=scope['private'])
        A['validate_pair'](scope,builds,release)
        bad = copy.deepcopy(builds)
        bad.pop('collector')
        with self.assertRaises(AssertionError):
            A['validate_pair'](scope,bad,release)
        for k in ('native','fleet'):
            for name in (A['SOURCE'],A['ORIGINAL'],A['PREVIOUS_SOURCE'],A['RETAINED_SOURCE']):
                bad = copy.deepcopy(builds)
                bad[k]['source_hashes'][name]='e'*64
                with self.assertRaises(AssertionError):
                    A['validate_pair'](scope,bad,release)


if __name__=='__main__':
    unittest.main()
