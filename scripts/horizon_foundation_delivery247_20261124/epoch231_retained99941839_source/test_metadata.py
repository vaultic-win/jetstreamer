"""Pure contracts only: never call prepare, check, fit, compiler, or systemd."""
import ast
import copy
import datetime
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/'common.py'))
RECIPE = json.loads((HERE/'recipe.json').read_bytes())

class Contracts(unittest.TestCase):
    def test_qualified_fitter_is_unchanged(self):
        def function(path):
            tree = ast.parse(path.read_text())
            return ast.dump(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'live'), include_attributes=False)
        donor = Path('/var/lib/jetstreamer/horizon264-114135306-source-build-dec10-v1/admit.py')
        self.assertEqual(function(HERE/'fit.py'), function(donor))

    def test_actual_imported_paths_match(self):
        fitter = runpy.run_path(str(HERE/'fit.py'))
        self.assertEqual(fitter['KIT'], C['KIT'])
        self.assertEqual(fitter['UNIT'], C['UNIT'])
        self.assertEqual(str(fitter['RELEASE']), C['RELEASE']['path'])
        self.assertEqual(fitter['CPUS'], {30, 31})
        self.assertEqual((fitter['RAM'], fitter['DISK'], fitter['DURATION']), (1 << 30, 128 << 20, 120))

    def test_recipe_rejects_stale_output_feature_and_missing_actual_fixture(self):
        C['validate_recipe'](RECIPE)
        mutations = []
        for i in range(2):
            r = copy.deepcopy(RECIPE); r['commands'][i][-1] = '/tmp/stale-artifact'; mutations.append(r)
        r = copy.deepcopy(RECIPE); r['commands'][0].remove('--test'); mutations.append(r)
        r = copy.deepcopy(RECIPE); r['tests'][1].remove('--ignored'); mutations.append(r)
        r = copy.deepcopy(RECIPE); r['normal_selectors'][0] = 'unrelated'; mutations.append(r)
        r = copy.deepcopy(RECIPE); r['source_sha256'] = '0'*64; mutations.append(r)
        for r in mutations:
            with self.assertRaises(AssertionError): C['validate_recipe'](r)

    def test_test_results_require_each_executed_selector(self):
        normal = '\n'.join('test '+s+' ... ok' for s in RECIPE['normal_selectors'])+'\ntest result: ok. 2 passed; 0 failed; 1 ignored;'
        actual = 'test '+RECIPE['actual_selector']+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
        out = dict(normal=normal, actual=actual)
        C['validate_tests'](out, RECIPE)
        bads = [dict(normal=normal, actual=actual.replace(' ... ok', ' ... ignored')),
                dict(normal=normal+ '\ntest '+RECIPE['normal_selectors'][0]+' ... ok', actual=actual),
                dict(normal=normal.replace('2 passed', '1 passed'), actual=actual),
                dict(normal=normal, actual='')]
        for bad in bads:
            with self.assertRaises(AssertionError): C['validate_tests'](bad, RECIPE)

    def test_reporting_window_is_rechecked_with_full_allowance(self):
        b = dict(next_routine_not_before_utc='2026-12-11T08:54:02Z')
        deadline = datetime.datetime.fromisoformat(b['next_routine_not_before_utc'].replace('Z', '+00:00')).timestamp()
        C['check_window'](b, deadline-181)
        for now in (deadline-180, deadline, deadline+1):
            with self.assertRaises(AssertionError): C['check_window'](b, now)

if __name__ == '__main__': unittest.main()
