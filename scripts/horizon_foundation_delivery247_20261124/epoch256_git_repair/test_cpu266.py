"""Only immutable historical receipts and in-memory synthetic candidates."""
import hashlib,json,runpy,unittest
from pathlib import Path
from copy import deepcopy
m=runpy.run_path(str(Path(__file__).with_name('cpu266.py')))
def ref(p):return {'path':str(p),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()}
def bound(x):
    assert ref(x['path'])==x
    return json.loads(Path(x['path']).read_bytes())


class TestCPU(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=m['bundle']('1'*64,'2'*64)
        cls.d={};exec(cls.t['helper'],cls.d)

    def test_both(self):
        for t in (self.t,m['bundle']('3'*64,'4'*64,'5'*64)):
            for k in ('accept','config','publisher','root'):
                assert m['sha'](t['helper']) in t[k]
            assert '115161723' in t['phases']

    def test_uploader(self):
        d=self.d
        cfg={k+'_acceptance':v for k,v in d['CPU_PAIR'].items()}
        cfg['delivery256']={'claim':ref(d['STATE']/'pipeline-claim.json')}
        assert d['checked'](cfg,bound)['claim']['invocation_id']=='aa101df9e40c4467a671fe4e113de5f6'
        cfg['native_acceptance']=d['CPU_OLD']['native']
        with self.assertRaises(AssertionError):d['checked'](cfg,bound)

    def test_maps(self):
        d=self.d
        for k,it in d['CPU_OLD'].items():
            a=bound(it);dr=bound(ref(Path(it['path']).with_name('verified-drain.json')))
            n=deepcopy(a);n['source_revision']=d['CPU_BUILD']
            for row in [n['source_hashes'],*n['per_depfile_source_hashes'].values()]:
                for p,h in d['CPU_DELTA'].items():
                    if p in row:row[p]=h
            if k=='native':
                for sel in d['CPU_TESTS']:n['additional_exact_tests'][sel]='test '+sel+' ... ok\n1 passed; 0 failed; 0 ignored'
            d['cpu_checks'](a,n,dr,k)
            for key in ('source_revision','tests_passed','invocation_id','pid1_success','source_hashes','per_depfile_source_hashes','additional_exact_tests'):
                with self.assertRaises(AssertionError):d['cpu_checks'](a,{**n,key:{}},dr,k)
            with self.assertRaises(AssertionError):d['cpu_checks'](a,n,dict(dr,physically_drained=False),k)

    def test_claim(self):
        d=self.d;i='a'*32;u='horizon-qualify-266-115161723-retained-disk-v1.service'
        c=dict(profile=d['CPU_PROFILE'],epoch=266,launched=True,bootstrap_slot=115133733,first_replay_slot=115133734,
               target_slot=115161723,terminal_slot=115161723,unit=u,main_pid=200,process_start_ticks=888,invocation_id=i,
               run_root='/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2',entry_replay_requested=True,
               canonical_epoch_publication_authorized=False,evidence=dict(units=[dict(unit=u,main_pid=200,invocation_id=i)]))
        d['cpu_claim'](c)
        for key in ('unit','profile','target_slot','run_root','main_pid','process_start_ticks','invocation_id'):
            with self.assertRaises(AssertionError):d['cpu_claim']({**c,key:0})
        with self.assertRaises(AssertionError):d['cpu_claim'](dict(c,invocation_id='029ab32f15624c3ebaf9ef61d508ee45'))


if __name__=='__main__':unittest.main()
