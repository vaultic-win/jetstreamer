"""Read-only source, immutable receipt and guard-envelope tests. No process probes."""
import ast
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'common.py'))
E=C['E']
M=runpy.run_path(str(HERE/'capacity.py'))
D=C['METHOD']
pin,bound=C['pin'],C['bound']
HISTORICAL=pin(M['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1028/completion.json',
    '7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')


class TestGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={name:(ROOT/name).read_bytes() for name in D['source_hashes']}
        cls.five=E['render'](cls.raw,D['source_hashes'])
        cls.prereq=bound(C['PREREQS'])
        accepted=bound(M['W_ACCEPT'])
        cls.sample=bound(bound(accepted['launch'])['admission'])
        cls.census=bound(cls.sample['census'])

    def test_guard_provenance(self):
        C['prior'](check_binaries=False)
        self.assertEqual(D['rendered_sha256'],{name:C['sha'](body) for name,body in self.five.items()})
        self.assertEqual({n for n,b in self.raw.items() if self.five[Path(n).name]!=b},
            {str(E['SOURCE']/n) for n in (E['SPLIT'],E['ENTRY'])})
        for name in C['TESTS']:
            self.assertIn('fn '+name.rsplit('::',1)[-1]+'()',self.five[E['SPLIT']].decode())

    def test_drift_rejected(self):
        for name in self.raw:
            with self.subTest(name=name), self.assertRaises(AssertionError):
                E['render']({**self.raw,name:self.raw[name]+b'\n'},D['source_hashes'])
        with self.assertRaises(AssertionError):
            E['render']({**self.raw,'other.rs':b'altered'},D['source_hashes'])

    def test_envelope(self):
        C['envelope'](C['BUDGET'],self.prereq)
        for key in ('producer_cpus','guard_cpus','controller_cpus','excluded_siblings'):
            current=C['BUDGET'][key]
            with self.subTest(key=key),self.assertRaises(AssertionError):
                C['envelope']({**C['BUDGET'],key:current+[42]},self.prereq)
        for key in ('archive_cap_bytes','home_cap_bytes','bootstrap_bytes','guard_memory_bytes','scratch_bytes',
                    'scratch_inodes','scratch_trip_bytes','producer_memory_bytes','controller_memory_bytes'):
            with self.subTest(key=key),self.assertRaises(AssertionError):
                C['envelope']({**C['BUDGET'],key:C['BUDGET'][key]+1},self.prereq)

    def test_compiler(self):
        build=runpy.run_path(str(HERE/'build.py'))
        runner=runpy.run_path(str(HERE/'qualify.py'))
        self.assertEqual(build['UNIT'],runner['UNIT'])
        self.assertEqual(build['KIT'],runner['KIT'])
        self.assertEqual(build['CPUS'],runner['CPUS'])
        self.assertEqual((runner['CPUS'],runner['RAM'],runner['DISK'],runner['TMP'],runner['DURATION']),
                         ({38,39},4<<30,128<<20,512<<20,180))
        self.assertEqual(len(D['dependencies']),6)
        self.assertEqual(set(C['commands']()),{'test','production'})
        for cmd in C['commands']().values():
            self.assertEqual(cmd[0],D['compiler']['path'])
            self.assertIn(str(C['KIT']/E['ENTRY']),cmd)
        for p in HERE.glob('*.py'):
            ast.parse(p.read_bytes())

    def test_test_identity(self):
        old=bound(D['acceptance'])['full_test_output']
        C['suite'](old,False)
        with self.assertRaises(AssertionError): C['suite'](old,True)
        # Exercise the parser only, never produce a result receipt.
        simulated=old.replace('85 passed','87 passed')+'\n'+''.join('test '+n+' ... ok\n' for n in E['NEW_TESTS'])
        C['suite'](simulated,True)
        for name in C['TESTS']:
            with self.subTest(name=name),self.assertRaises(AssertionError):
                C['suite'](simulated.replace(name,name+'_other'),True)

    def test_historical_fit(self):
        # Reconcile an actual historical width compilation using its own original pricing.
        s=self.census
        def check(value,fit):
            return M['reconcile'](value,fit,s['completion'],bound,{8,9,10,11},6<<30,128<<20)
        sample=self.sample['fit']
        self.assertEqual(check(s,sample),sample)
        for key in ('cpus','siblings','guards','owners','held_and_auxiliary_ram_bytes'):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                check(s,{**sample,key:None})
        for key in sample['margins']:
            altered=copy.deepcopy(sample)
            altered['margins'][key]=-1
            with self.assertRaises(AssertionError): check(s,altered)
        owner=next(iter(s['owners']))
        for key,value in [('MemorySwapMax','1'),('AllowedCPUs','73'),('ControlGroup','/foreign')]:
            altered=copy.deepcopy(s)
            altered['owners'][owner]['systemd'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError): check(altered,sample)

    def test_completion(self):
        at=M['datetime'].fromisoformat(bound(bound(HISTORICAL)['observer'])['recorded_at_utc']).timestamp()
        self.assertEqual(M['report'](HISTORICAL,bound,180,at+10),at+1800)
        for ts in (at-1,at+1530,at+1801):
            with self.assertRaises(AssertionError):
                M['report'](HISTORICAL,bound,180,ts)

    def test_completion253(self):
        data=copy.deepcopy(self.census)
        owner=M['UPLOAD']
        self.assertIn(owner,data['owners'])
        data['owners'].pop(owner)
        data.pop('active_delivery_253_launch')
        data['capacity'].pop('active_delivery_253_evidence_bytes')
        check=M['admitted_owners']
        doc=dict(schema='foundation-epoch253-delivery-completion-v1',epoch=253,launch=M['LAUNCH'],
                 invocation_id=M['UPLOAD_IID'],physically_drained=True,pid1_success='test',readback={'test':True},
                 publication_authorized=False,local_retirement_authorized=False)
        proof=check(data,{},lambda r:doc,'3'*64)
        self.assertEqual(proof['sha256'],'3'*64)
        self.assertEqual(check(data,{'completion':proof},lambda r:doc),proof)
        with self.assertRaises(AssertionError): check(data,{},lambda r:doc)
        with self.assertRaises(AssertionError): check(self.census,{},lambda r:doc,'3'*64)
        for key in doc:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                check(data,{},lambda r:{**doc,key:None},'3'*64)

    def test_postcut(self):
        reg=pin(Path('/history/231/registration.json'),'1'*64)
        lookup=M['registered231']
        empty={'after231_dispatches':{'registrations':{}}}
        active={'after231_dispatches':{'registrations':{'231':reg}},'live_diagnostics':{'231':reg}}
        lookup(None,empty,None)
        lookup(reg,empty,reg['sha256'])
        lookup(reg,active,None)
        lookup(reg,active,reg['sha256'])
        for args in [(None,empty,reg['sha256']),(reg,empty,None),(reg,empty,'2'*64),(reg,active,'2'*64)]:
            with self.assertRaises(AssertionError): lookup(*args)

if __name__=='__main__':
    unittest.main()
