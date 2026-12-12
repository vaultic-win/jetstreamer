"""Historical metadata and synthetic future controls only. No observations."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,runpy,unittest
m=runpy.run_path(str(Path(__file__).with_name('cpu266_retained.py')))
def ref(path):
    return dict(path=str(path),sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
def bound(x):
    assert isinstance(x,dict)
    p=Path(x['path']);st=p.lstat()
    assert ref(p)==x and p.resolve()==p and st.st_uid==0 and not (st.st_mode&0o222)
    return json.loads(p.read_bytes())


class TestAlias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=m['bundle'](m['NATIVE'],'2'*64,'3'*64)
        cls.d={};exec(cls.t['helper'],cls.d)

    def test_alias(self):
        d=self.d
        original,release,scope,installation,collector=d['cpu_verifier'](bound)
        for src,field in [(original,'scope'),(scope,'roster_release'),(scope,'guarded_replay_profile'),
                          (scope,'verification_roster'),(installation,'scope'),(release,'native_builds'),(collector,'artifact')]:
            def changed(item):return {**bound(item),field:None} if item==src else bound(item)
            with self.assertRaises(AssertionError):d['cpu_verifier'](changed)

    def test_new_native(self):
        d=self.d;native=d['CPU_PAIR']['native'];a=bound(native);dr=bound(ref(Path(native['path']).with_name('verified-drain.json')))
        d['cpu_checks'](bound(d['CPU_OLD']['native']),a,dr,'native')
        assert len(a['source_hashes'])==311 and len(a['additional_exact_tests'])==138

    def test_previous_plan(self):
        d=self.d
        cfg={k+'_acceptance':v for k,v in d['CPU_PAIR'].items()}
        cfg['delivery256']={'claim':ref(d['STATE']/'pipeline-claim.json')}
        docs=d['checked'](cfg,bound)
        f=bound(dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1005/fleet.json',sha256='44d5769f79b1d6001186a8602027e2a78801f2dda46bc21c692f06230acc4823'))
        p=bound(dict(path=f['plan'],sha256=f['plan_sha256']));original=deepcopy(p)
        d['fleet_plan'](p,docs)
        assert p['pipeline_claims']==[docs['claim']]
        for k,v in p['gates'].items():
            if k!='256':assert original['gates'][k]==v
        for r in d['MOVED_REFS'].values():assert r in p['gates']['256']['evidence'] and ref(r['path'])==r

    def test_startup(self):
        d=self.d;state=d['CPU_STATE'];iid='b'*32
        alias=bound(d['CPU_ORIGINAL']);scope=alias['scope'];collector=bound(alias['native_builds']['collector'])['artifact']
        w=dict(artifact=collector,private_verification_installed=scope)
        def r(path):return dict(path=str(path),sha256='e'*64)
        a=dict(first_slot=115133734,last_slot=115161723,fit=dict(margins=dict(home=1,ram=2)),roster=r('quote'))
        c=dict(invocation_id=iid,main_pid=222,guard_plan=r('plan'),guard_release_fit=r(state/'guard-release-fit.json'),active_guard=r('guard'))
        guard=dict(producer_invocation_id=iid,producer=dict(pid=222),guard_sha256=bound(d['CPU_PROFILE'])['guard']['sha256'],
                   plan_sha256='e'*64,producer_stop_enabled=True,trip_reason=None,workers=[[333,59]])
        fit=dict(invocation_id=iid,roster=r('quote'),guard_plan=r('plan'),publication_authorized=False,startup_release=r(state/'startup-release.json'))
        proof=dict(producer_invocation=iid,child_reaped=True,returncode=0,initialize_request_sent=False)
        release=dict(worker_execution_proof=r(state/'worker-execution-proof.json'),verified_remount=r(state/'startup-remount-attested.json'),
                     verified_ready=r(state/'startup-ready-attested.json'))
        data={'guard':guard,str(state/'guard-release-fit.json'):fit,str(state/'startup-release.json'):release,
              str(state/'worker-execution-proof.json'):proof}
        def lookup(x):return data[x['path']] if x['path'] in data else bound(x)
        assert len(d['cpu_guarded_startup'](c,a,w,lookup,r))==4
        for row,k,value in [(guard,'trip_reason','stopped'),(proof,'initialize_request_sent',True),(proof,'returncode',1),
                            (proof,'child_reaped',False),(fit,'invocation_id','a'*32),(w,'private_verification_installed',{}),
                            (a,'last_slot',115155416),(c,'main_pid',333),(release,'verified_ready',None)]:
            old=row[k];row[k]=value
            with self.assertRaises(AssertionError):d['cpu_guarded_startup'](c,a,w,lookup,r)
            row[k]=old


if __name__=='__main__':unittest.main()
