"""Synthetic future-pair gates only. No production receipt or activation is produced."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'activation.py'));R=runpy.run_path(str(HERE/'render.py'))


def synthetic():
    unit=A['UNION']
    value=dict(schema='foundation-264-e231-controls-activation-v1',revision=A['REVISION'],packet=A['PACKET'],
        union=unit,release=A['RELEASE'],acceptances=A['ACCEPTED'],inputs=A['INPUTS'],drains=A['DRAINS'],
        selectors=dict(native=(112,'8'*64),fleet=(49,'9'*64)),source_counts=A['COUNTS'],minimum_report_version=998,
        registry=A['REGISTRY'],
        registry_selectors=[A['NATIVE_TEST']]+['synthetic'+str(i) for i in range(72)],accepted_report=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v998/completion.json',sha256='b'*64),
        complete_actual_builds=True,publication_authorized=False)
    return value


class Activation(unittest.TestCase):
    def test_no_real_future_digest_default_and_exact_generated_policy(self):
        value=synthetic();A['validate'](value)
        original=(R['PARENT']/'qualified_release.py').read_text()
        generated=A['qualified_source'](original,value);context={};exec(generated,context)
        self.assertEqual(context['RELEASE'],value['release']);self.assertEqual(context['ACCEPTED'],value['acceptances'])
        self.assertEqual(context['SELECTORS'],value['selectors']);self.assertEqual(context['REVISION'],A['REVISION'])
        self.assertIn("len(build['source_hashes']) == {'native': 301, 'fleet': 674}[kind]",generated)
        self.assertIn('int(match[1]) >= 998',generated)
        self.assertIn("assert sorted(registry['selectors']) ==",generated)
        self.assertIn("registry['compiled_input_count'] == 301",generated)
        self.assertIn("registry['fleet_test_execution_claimed'] is False",generated)
        self.assertNotIn('1'*64,(HERE/'activation.py').read_text())
        self.assertIn("assert all(pair is None for pair in pairs) or all(pair is not None for pair in pairs)",(HERE/'prepare.py').read_text())

    def test_rejects_incomplete_unknown_or_old_activation(self):
        value=synthetic()
        for key,bad in [('schema','foreign'),('revision','48e3ba8738abc5c39997f20d71fbb4e1d33263cf'),('source_counts',dict(native=300,fleet=673)),
            ('minimum_report_version',997),('complete_actual_builds',False),('publication_authorized',True),('registry_selectors',[]),
            ('selectors',dict(native=(111,'8'*64),fleet=(49,'9'*64))),('release',dict(value['release'],path='/foreign')),
            ('accepted_report',dict(value['accepted_report'],path=value['accepted_report']['path'].replace('v998','v997'))),
            ('packet',dict(value['packet'],sha256='f'*64)),('union','../other')]:
            wrong=copy.deepcopy(value);wrong[key]=bad
            with self.subTest(key=key),self.assertRaises(AssertionError):A['validate'](wrong)

    def test_preserves_both_native_sources_and_the_current_projector(self):
        legacy=R['render']();new=R['render'](synthetic())
        for name in R['R']['NATIVE']:
            self.assertEqual(legacy[name],new[name],name)
        for name in ('actor.py','admit.py','finish.py','inputs.py','placement.py'):
            self.assertEqual(legacy[name],new[name],name)
        restored=new['fit.py'].replace("ACTOR = Path("+repr(A['PROJECTOR'])+")","ACTOR = Path(RELEASE['path']).parent/'account_controller.py'")
        self.assertEqual(restored,legacy['fit.py'])
        self.assertIn('2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994',new['fit.py'])
        self.assertIn('e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8',new['fit.py'])
        for name,body in new.items():
            if name.endswith('.py'):ast.parse(body,filename=name)

    def test_all_old_and_new_selector_results_required(self):
        names=['synthetic'+str(i) for i in range(111)]
        fleet=['fleet'+str(i) for i in range(49)]
        def build(names):return dict(additional_exact_tests={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;' for n in names})
        prior=dict(native=build(names),fleet=build(fleet));new=dict(native=build(names+[A['NATIVE_TEST']]),fleet=build(fleet))
        old=dict(selectors=names[:72]);registry=dict(selectors=names[:72]+[A['NATIVE_TEST']],fleet_test_execution_claimed=False,compiled_input_count=301)
        A['selector_sets'](new,prior,registry,old)
        for kind in ('native','fleet'):
            key=next(iter(new[kind]['additional_exact_tests']));saved=new[kind]['additional_exact_tests'][key]
            for bad in ('','running 0 tests','running 1 test\ntest '+key+' ... ok\ntest result: FAILED'):
                new[kind]['additional_exact_tests'][key]=bad
                with self.assertRaises(AssertionError):A['selector_sets'](new,prior,registry,old)
            new[kind]['additional_exact_tests'][key]=saved
        for key,bad in [('selectors',names[:72]),('fleet_test_execution_claimed',True),('compiled_input_count',300)]:
            wrong=registry|{key:bad}
            with self.assertRaises(AssertionError):A['selector_sets'](new,prior,wrong,old)


if __name__=='__main__':unittest.main()
