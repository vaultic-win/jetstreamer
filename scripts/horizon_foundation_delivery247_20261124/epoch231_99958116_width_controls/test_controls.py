"""Offline metadata tests for the exact V4 donor and corrected E231 pair."""
import ast
import copy
import json
from pathlib import Path
import runpy
import unittest

P=runpy.run_path(str(Path(__file__).with_name('prepare.py')))
R=P['R']
kinds=('native','fleet')

class Width(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.report=P['generated'](R['preflight_document'](R['ACTUAL_PREFLIGHT']))
        cls.review=json.loads(cls.data['joint-review.json'])
        cls.rows=json.loads(cls.data['prepared-kits.json'])

    def test_only_two_roles(self):
        self.assertEqual(14,len(self.data))
        self.assertEqual(set(kinds),set(self.rows))
        self.assertEqual(self.review['history']['retained_collector']['sha256'],R['INPUTS']['collector'][0])
        self.assertEqual(self.review['selectors'],dict(native=[dict(name=R['TEST'],ignored=False)],fleet=[]))
        self.assertEqual(self.review['active_inputs'],878)
        self.assertEqual(self.review['published_paths'],993)
        self.assertFalse(self.report['compiler_started'])
        with self.assertRaises(AssertionError): R['preflight_document']('0'*64)

    def test_alias(self):
        ledger=self.review['alias']
        R['width_alias'](ledger)
        for key in ('alias','selector','sha256','original_sha256','private','published_parent',
                    'candidate_cpus','exclusive_cpus','refusal','ignored','publication_authorized'):
            with self.subTest(key=key),self.assertRaises(AssertionError):
                R['width_alias']({**ledger,key:None})

    def test_compiled_maps(self):
        for k in kinds:
            old=R['donor'](k)[0]
            dep=R['leaves'](k)
            result=dict(source_revision=R['BUILD'],source_hashes=R['translated'](old['source_hashes']))
            result[dep]={name:R['translated'](m) for name,m in old[dep].items()}
            def check(value): R['compare_compiled'](k,old,value,R['BUILD'])
            check(result)
            for field in ('source_revision','source_hashes',dep):
                with self.subTest(k=k,field=field),self.assertRaises(AssertionError):
                    check({**result,field:old[field]})
            bad=copy.deepcopy(result)
            bad[dep]['libhorizon_singleton211_launch.d']['extraneous.rs']='0'*64
            with self.assertRaises(AssertionError): check(bad)
            with self.assertRaises(AssertionError): R['translated'](result['source_hashes'])

    def test_source_descriptor(self):
        for k in kinds:
            target=json.loads(self.data[k+'/sources.json'])
            source=R['pinned'](R['kit_for'](k)/'sources.json',P['DIGESTS'][k][2])
            self.assertEqual(target['sources'].keys(),source['sources'].keys())
            self.assertEqual([(n,h) for n,h in target['sources'].items() if h!=source['sources'][n]],
                             [(R['ROSTER'],R['ROSTER_SHA'])])
            target['sources'][R['ROSTER']]=R['ORIGINAL_SHA']
            target['source_revision']=R['ORIGINAL']
            target['commands']=[[v.replace(str(R['TREE']),str(R['OLD_TREE'])) for v in cmd] for cmd in target['commands']]
            self.assertEqual(source,target)

    def test_admission_and_build(self):
        for k in kinds:
            row=self.rows[k]
            src=self.data[k+'/admit.py']
            context={'__name__':'static_metadata_only'}
            exec(compile(src,'admit.py','exec'),context)
            self.assertEqual((str(context['KIT']),context['UNIT']), (row['kit'],row['unit']))
            self.assertEqual((context['CPUS'],context['RAM'],context['DISK']),({8,9,10,11},6<<30,128<<20))
            self.assertEqual(context['DURATION'],180 if k=='native' else 240)
            self.assertEqual(context['RELEASE'],R['RELEASE'])
            self.assertIn(R['RELEASE_SHA'].encode(),src)
            body=self.data[k+'/build.py'].decode()
            donor=R['read'](R['kit_for'](k)/'build.py',P['DIGESTS'][k][1]).decode()
            self.assertEqual(P['exact_tests'](body)-P['exact_tests'](donor),
                             {R['TEST']} if k=='native' else set())
            for old,new in [(R['BUILD'],R['ORIGINAL']),(str(R['TREE']),str(R['OLD_TREE'])),
                            (row['kit'],str(R['kit_for'](k))),
                            (row['unit'],'qa-foundation-'+R['kit_for'](k).name.removeprefix('horizon')+'.service')]:
                body=P['once'](body,old,new)
            if k=='native':
                selector=R['TEST']
                args=['--exact',selector,'--test-threads=1']
                start=body.index('output=run(tests,*'+repr(args)+')')
                end=body.index('\ncompiled={}',start)
                self.assertIn('additional_tests['+repr(selector)+']=output',body[start:end])
                body=body[:start]+body[end+1:]
            self.assertEqual(body,donor)

    def test_qualifier_handles_empty_fleet_additions(self):
        source=self.data['qualify.py'].decode()
        self.assertIn("order=['native','fleet']",source)
        self.assertNotIn("'collector'",source)
        self.assertIn("len(selectors)==169==168+",source)
        main=next(t for t in ast.parse(source).body if isinstance(t,ast.FunctionDef) and t.name=='main')
        loop=next(t for t in main.body if isinstance(t,ast.For) and ast.unparse(t.target)=='kind')
        assignments=[ast.unparse(t.targets[0]) for t in loop.body if isinstance(t,ast.Assign)]
        self.assertIn('result',assignments)
        self.assertTrue(any(isinstance(t,ast.Assert) and "b['inputs']" in ast.unparse(t) for t in loop.body))
        for name in ('qualify.py','seal-kits.py'):
            self.assertIn(R['BUILD'].encode(),self.data[name])
            self.assertIn(R['RESTORED'].encode(),self.data[name])
            self.assertIn(self.report['joint_review'].encode(),self.data[name])
            self.assertIn(self.report['prepared'].encode(),self.data[name])

if __name__=='__main__':unittest.main()
