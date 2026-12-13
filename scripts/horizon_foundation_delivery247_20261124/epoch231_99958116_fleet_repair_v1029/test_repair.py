"""Immutable receipts and synthetic metadata only. No build actor or admission executed."""
from pathlib import Path
import ast,copy,json,runpy,unittest
P=runpy.run_path(str(Path(__file__).with_name('prepare.py')))
R=P['R']

class Repair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pre=R['preflight_document'](R['ACTUAL_PREFLIGHT'])
        cls.data,cls.report=P['generated'](cls.pre)
        cls.old=R['donor']('fleet')[0]

    def test_report(self):
        row=R['authenticated']()
        self.assertEqual(row['diagnostic_231']['launch_receipt'],R['REG'])
        self.assertFalse(row['new_report_accepted'])
        self.assertEqual(self.report['roles'],{'fleet':dict(sources=4049,vectors=3,dependencies=34)})
        self.assertFalse(self.report['compiler_started'])

    def test_projection(self):
        key=R['leaves']('fleet')
        target=R['translated'](self.old['source_hashes'])
        self.assertEqual({n for n,h in target.items() if h!=self.old['source_hashes'][n]},set(R['ALIASES']))
        value=dict(source_revision=R['BUILD'],source_hashes=target,
                   additional_exact_tests=dict(self.old['additional_exact_tests'],**{R['TEST']:'required'}))
        value[key]={p:R['translated'](m) for p,m in self.old[key].items()}
        def check(v):R['compare_compiled']('fleet',self.old,v,R['BUILD'])
        check(value)
        for field in [key,'source_hashes','source_revision','additional_exact_tests']:
            with self.assertRaises(AssertionError):check({**value,field:self.old[field]})
        for f in R['ALIASES']:
            with self.assertRaises(AssertionError):R['translated']({f:'0'*64})

    def test_exact_donor_and_single_extra(self):
        d=json.loads(self.data['fleet/sources.json'])
        donor=R['pinned'](R['kit_for']('fleet')/'sources.json',P['DIGESTS']['fleet'][2])
        self.assertEqual(d['sources'],R['translated'](donor['sources']))
        d['sources']=donor['sources'];d['source_revision']=R['ORIGINAL']
        d['commands']=[[arg.replace(str(R['TREE']),str(R['OLD_TREE'])) for arg in v] for v in d['commands']]
        self.assertEqual(d,donor)
        actor=self.data['fleet/build.py'].decode()
        self.assertIn(repr(['--ignored','--exact',R['TEST'],'--test-threads=1']),actor)
        donor_actor=R['read'](R['kit_for']('fleet')/'build.py',P['DIGESTS']['fleet'][1]).decode()
        self.assertEqual(P['exact_tests'](actor),P['exact_tests'](donor_actor)|{R['TEST']})
        for name in self.old['additional_exact_tests']:self.assertIn(name,actor)
        self.assertIn('assert len(native[',actor)
        self.assertIn('expected_joint=',actor)

    def test_sealed_bindings(self):
        src=self.data['fleet/admit.py'].decode()
        self.assertIn("fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)",src)
        self.assertIn("functions['reconcile'](basis,fit,report)",src)
        self.assertIn("DURATION+90<end",src)
        for name in ("seal-kits.py","qualify.py","fleet/admit.py","fleet/build.py"):
            ast.parse(self.data[name])
        check=self.data['qualify.py'].decode()
        self.assertIn("order=['fleet']",check)
        self.assertIn("len(selectors)==168",check)
        self.assertIn("registry=dict(old_registry,source_revision=revision)",check)
        self.assertIn("native['source_revision']=='"+R['ORIGINAL']+"'",check)
        self.assertNotIn("prepared['native']",check)
        self.assertNotIn("prepared['collector']",check)
        self.assertIn("h['clean_success']",check)
        self.assertIn("physical",check)
if __name__=='__main__':unittest.main()
