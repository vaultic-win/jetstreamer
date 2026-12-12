"""Validate the actual recipe and changed fitter call contract without taking a host census."""
from pathlib import Path
import ast
import hashlib
import json
import re
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
Q=json.loads((HERE.parent/'epoch212_91671049_retained/qualification-plan.json').read_text())

class Recipe(unittest.TestCase):
    def test_actual_compiler_vectors(self):
        donor=R['DONOR']
        self.assertEqual(R['ref'](donor/'accepted-build.json'),Q['donor_accepted_build'])
        inputs=json.loads((donor/'sources.json').read_text())
        for key in ('rustc','dependencies'):
            self.assertEqual(inputs[key],Q[key])
        self.assertEqual(len(Q['commands']),2)
        for old,new in zip(inputs['commands'],Q['commands']):
            self.assertEqual(R['normalize'](old,inputs['source']['path'],donor),
                             R['normalize'](new,Q['source']['path'],R['KIT']))

    def test_all_embedded_source_dependencies(self):
        self.assertEqual(Q['source'],R['ref'](Q['source']['path']))
        self.assertEqual(Q['source_packet'],R['ref'](Q['source_packet']['path']))
        self.assertEqual(Q['source_packet']['sha256'],'43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa')
        source=Path(Q['source']['path'])
        include,=re.findall(r'include_bytes!\(\s*"([^"]+)"',source.read_text())
        self.assertEqual((source.parent/include).resolve(),Path(Q['source_packet']['path']))
        selectors=re.findall(r'#\[test\]\s*(#\[ignore[^\n]*\]\s*)?fn (\w+)\(',source.read_text())
        self.assertEqual(Q['normal_selectors'],['tests::'+n for i,n in selectors if not i])
        self.assertEqual(Q['ignored_selectors'],['tests::'+n for i,n in selectors if i])
        self.assertEqual(len(Q['normal_selectors']),14)
        self.assertEqual(len(Q['ignored_selectors']),2)

    def test_canonical_kit_bindings(self):
        for file in ('admit.py','build.py','verify-drain.py'):
            actor=runpy.run_path(str(HERE/file))
            self.assertEqual(actor['KIT'],R['KIT'])
            self.assertEqual(actor['UNIT'],'qa-foundation-212-91671049-runtime-build-dec12-v2.service')
        for n,key in [('FIT','fit_helper'),('SUPPLEMENT','controller227'),('BINDING','controller227_binding')]:
            self.assertEqual(A[n],Path(Q[key]['path']))
            self.assertEqual(A[n+'_SHA'],Q[key]['sha256'])
            self.assertEqual(R['ref'](A[n]),Q[key])
        self.assertEqual(A['CPUS'],{20,21})
        self.assertEqual(A['CPUS'],set(Q['proposed_envelope']['cpus']))
        self.assertEqual((A['RAM'],A['DISK'],A['DURATION']),(1<<30,128<<20,120))

    def test_fit_preserves_capacity_and_rechecks_controller(self):
        live=A['live'];g=live.__globals__;old=g['dependencies'];events=[]
        census={'capacity':{'controller':512<<20}}
        def project(c):events.append('project');return dict(c,owners=['registered']),{'iid':'fixture'}
        def fit(c,k,cpu,ram,disk):events.append('fit');self.assertEqual(c['capacity'],census['capacity']);return {'ram_bytes':ram}
        g['dependencies']=lambda:({'live':fit},{'projected':project})
        try:
            self.assertEqual(live(census,Path('/unused'),{20,21},1<<30,128<<20)['supplemental_controller227'],{'iid':'fixture'})
            self.assertEqual(events,['project','fit','project'])
            g['dependencies']=lambda:({'live':fit},{'projected':lambda c:({'capacity':{}},None)})
            with self.assertRaises(AssertionError):
                live(census,Path('/unused'),{20,21},1<<30,128<<20)
        finally:g['dependencies']=old

if __name__=='__main__':unittest.main()
