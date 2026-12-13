"""Source-only checks of actual E264 route membership and preserved donor bytes."""
from pathlib import Path
import re
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.overlay=R['render']()

    def test_complete_seventeen_aliases_preserve_fifteen_and_all_history(self):
        self.assertEqual(len(self.files),18)
        self.assertEqual(len(self.overlay['retained_aliases']),17)
        actual=[n for n,b in self.files.items() if b!=R['blob'](R['OLD'],n)]
        self.assertEqual(set(actual),set(R['CHANGED'])|{R['ACTOR']})
        self.assertTrue(self.overlay['original_collector_unchanged'])

    def test_each_actual_production_membership_replaced_once(self):
        roster,focused=[self.files[n] for n in R['CHANGED']]
        for name in ['controller_for_command','focused_for_command']:
            start=roster.index('fn '+name+'(')
            end=roster.index('\n}',start)
            self.assertIn('retained264_114156709::FLAG',roster[start:end])
            self.assertNotRegex(roster[start:end],r'(retained264_114149276_retry::FLAG)\s*\|\s*\1')
        for name in ['disk_terminal_producer_drained','control_memory']:
            start=focused.index('fn '+name+'(')
            end=focused.index('\n    }' if name=='control_memory' else '\n}',start)
            self.assertIn('retained264_114156709::UNIT',focused[start:end])
        self.assertIn('=> retained264_114156709_quote_resources(spec)?,',roster)

    def test_exact_production_tests_registered_and_no_claim_of_compile(self):
        self.assertEqual(len(R['SELECTORS']),4)
        for selector in R['SELECTORS']:
            self.assertEqual(sum(text.count('fn '+selector.split('::')[-1]+'(') for text in self.files.values()),1)
        self.assertFalse(self.overlay['compiled'])
        self.assertFalse(self.overlay['admission_issued'])
        self.assertEqual(self.overlay['corrected_registry'],199)
        self.assertEqual(self.overlay['exact_counts'],dict(native=238,collector=381,fleet=75))

    def test_actor_changes_only_the_gate_and_preserves_its_compiled_identity_check(self):
        import ast
        old=ast.parse(R['blob'](R['OLD'],R['ACTOR']))
        new=ast.parse(self.files[R['ACTOR']])
        functions=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
        a,b=functions(old),functions(new)
        self.assertEqual(set(a),set(b))
        self.assertEqual([name for name in a if a[name]!=b[name]],['source_gate','dispatch'])
        self.assertIn('build["source_hashes"][ACTOR_SOURCE] == actor["sha256"]',self.files[R['ACTOR']])
        self.assertIn("ref(expected['path'])==expected",self.files[R['ACTOR']])
        self.assertIn("assert expected_path=="+repr(R['ACTOR_ALIAS']),self.files[R['ACTOR']])
        self.assertIn('git("show",f"{tip}:{expected_path}")',self.files[R['ACTOR']])

    def test_transform_refuses_a_different_donor(self):
        before={n:R['blob'](R['OLD'],n) for n in R['CHANGED']}
        for name in R['CHANGED']:
            bad=before.copy();bad[name]=bad[name].replace('retained264_114149276_retry::','foreign::')
            with self.assertRaises(AssertionError):R['correction'](bad)


if __name__=='__main__':unittest.main()
