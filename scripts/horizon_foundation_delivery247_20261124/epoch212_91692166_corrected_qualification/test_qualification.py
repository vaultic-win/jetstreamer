"""Offline positive and negative checks against accepted evidence. No host probes."""
import ast
import copy
import hashlib
import json
import re
import runpy
import symtable
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / 'prepare.py'))
H = P['H']
C = H['C']
ACTOR = runpy.run_path(str(HERE / 'build.py'))
REGISTRATION = C['pin'](C['E231'] / 'cadence-registration.json', '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8')

def example():
    tree = HERE.parents[2]
    return dict(schema='foundation-212-91692166-source-qualification-inputs-v2',
        cohort='e227',mode='compile',source_tree=str(tree),published_revision=C['SOURCE_COMMIT'],
        cpus=[58,59],ram_bytes=1<<30,persistent_bytes=128<<20,duration_seconds=120,
        operator_hashes={name:H['sha'](HERE/name) for name in P['FILES']},
        publication_authorized=False,registration231=REGISTRATION,denial231=None,
        native_release=C['RELEASE227'],dispatch_release=C['RELEASE'],report=C['REPORT227'],
        source_request=C['REQUEST'],recipe=P['source_recipe'](tree,'compile',request=C['REQUEST']))

class Tests(unittest.TestCase):
    def test_positive(self):
        s=example()
        proof=H['gate'](s)
        self.assertEqual(proof['selected_cohort'],'e227')
        self.assertEqual(proof['report_deadline']-proof['report_start'],1800)
        entries,r=P['render'](s,C['A']/'212-91692166-corrected-compile-v1033-v2')
        self.assertEqual(len(entries),11)
        self.assertFalse(r['compiler_started'] or r['replay_admitted'] or r['publication_authorized'])
        self.assertEqual(r['kit'],str(C['KIT']))
        for name,b in entries.items():
            self.assertEqual(hashlib.sha256(b).hexdigest(),r['files'][name])
            if name.endswith('.py'):ast.parse(b)

    def test_source_recipe_and_exact_vectors(self):
        s=example()
        a=s['recipe']['commands']
        self.assertEqual(len(a),4)
        rust=Path(s['source_tree'])/C['SOURCE']
        self.assertEqual(H['sha'](rust),C['SOURCE_SHA'])
        selectors=['tests::'+x for x in re.findall(r'#\[test\]\s+fn (\w+)\(',rust.read_text())]
        self.assertEqual(a[1]['required_selectors'],selectors)
        self.assertEqual(len(set(selectors)),14)
        self.assertTrue(all(str(rust) in a[n]['argv'] for n in [0,2]))
        self.assertEqual(a[-1]['argv'],[str(C['KIT']/'output/source'),'prepare',C['REQUEST']['path'],C['REQUEST']['sha256'],str(C['KIT']/'output')])
        self.assertNotIn('retained-source-build-dec13-v1',str(a))

    def test_exact_limits(self):
        for k,bad in [('cpus',[58,58]),('cpus',[0,128]),('ram_bytes',123),('duration_seconds',800),
                ('persistent_bytes',0),('source_request',{}),('cohort','e229'),('publication_authorized',True),
                ('denial231',C['DENIAL']),('native_release',C['RELEASE229']),('report',C['HISTORICAL_REPORT'])]:
            with self.subTest(key=k),self.assertRaises((AssertionError,KeyError)):
                C['cohort'](dict(example(),**{k:bad}),H['bound'])

    def test_control_closure_adversaries(self):
        config=H['bound'](H['bound'](C['REPORT227'])['configuration'])
        for path in [('after227_evidence','review','compiled_paths'),('after227_evidence','review','published_paths'),
           ('after227_evidence','review','restored'),('after227_evidence','review','controls','native','invocation_id'),
           ('after227_evidence','review','controls','collector','unit'),('after227_evidence','review','controls','fleet','pid1_success'),
           ('after227_evidence','activation','installation','sha256'),('after227_dispatches','229','sha256'),
           ('after227_dispatches','231','sha256'),('after229_dispatches','registrations','229','sha256'),
           ('after227_controls','release','sha256'),('after227_controls','registration','sha256')]:
            x=copy.deepcopy(config)
            q=x
            for key in path[:-1]:q=q[key]
            q[path[-1]]=None
            with self.subTest(field=path), self.assertRaises((KeyError,AssertionError,TypeError)):
                C['chain227'](x,H['bound'])

    def test_previous_report_rejected_for_admission(self):
        with self.assertRaises(AssertionError):
            C['cohort'](dict(example(),report=C['HISTORICAL_REPORT']),H['bound'])

    def test_closed_physical_evidence(self):
        refs=H['bound'](C['FROZEN'])
        physical=H['bound'](refs['physical_closure'])
        late=H['bound'](refs['guard_late_event'])
        self.assertEqual(physical['absent_pids'],[113318,113374,968016])
        self.assertEqual(physical['guard']['InvocationID'],late['_SYSTEMD_INVOCATION_ID'])
        self.assertLess(int(physical['producer']['ExecMainExitTimestampMonotonic']),int(late['__MONOTONIC_TIMESTAMP']))
        for unit,event in physical['pid1_success'].items():
            self.assertEqual(event['cursor'],event['exit']['__CURSOR'])
            self.assertEqual(event['invocation_id'],event['start']['INVOCATION_ID'])
            self.assertEqual(event['invocation_id'],event['exit']['INVOCATION_ID'])
            self.assertEqual(physical['current_units'][unit]['LoadState'],'not-found')

    def test_test_count_no_partial_acceptance(self):
        names=example()['recipe']['commands'][1]['required_selectors']
        log='\n'.join('test '+n+' ... ok' for n in names)+'\ntest result: ok. 14 passed; 0 failed; 0 ignored;'
        ACTOR['validate_tests'](log,names)
        for n in names:
            with self.assertRaises(AssertionError):ACTOR['validate_tests'](log.replace(n,'wrong'),names)

    def test_candidate_cannot_replace_static_source(self):
        for value in [{'schema':'foundation-212-91692166-static-source-v1'},
                      {'schema':'foundation-212-91692166-compact-candidates-diagnostic-v1'},
                      {'schema':'foundation-212-91692166-retained-source-candidate-v2'}]:
            with self.assertRaises(AssertionError):ACTOR['validate_packet'](value,'compile')

if __name__=='__main__':unittest.main()
