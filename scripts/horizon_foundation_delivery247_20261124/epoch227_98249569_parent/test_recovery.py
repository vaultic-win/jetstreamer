"""Failure provenance and synthetic custody mutations; no runtime or image access."""
import copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));R=runpy.run_path(str(HERE/'recovery.py'))
def load(r):return json.loads(Path(r['path']).read_bytes())
def mutation(obj,key,value):
    x=copy.deepcopy(obj);x[key]=value;return x
class FailedCache(unittest.TestCase):
 def setUp(self):
    self.f=load(R['FAILURE']);self.a=load(self.f['admission']);self.l=load(self.f['launch']);self.s=load(R['FAILED_SOURCE']);self.b=load(R['FAILED_BINDING']);self.c=load(self.a['target_custody'])
    self.j=[json.loads(x) for x in Path(self.f['pid1_journal']['path']).read_text().splitlines()];self.log=Path(self.f['log']['path']).read_text()
 def check(self,f=None,a=None,l=None,s=None,b=None,c=None,j=None,log=None):
    return R['fields'](self.f if f is None else f,self.a if a is None else a,self.l if l is None else l,self.s if s is None else s,self.b if b is None else b,self.c if c is None else c,self.j if j is None else j,self.log if log is None else log)
 def test_exact_actual_failure_metadata(self):
    expected=self.check();proof,previous=R['binding'](M,live=False)
    self.assertEqual(expected,proof);self.assertEqual(previous,self.c);self.assertFalse(proof['cache_artifacts_trusted'])
 def test_success_or_foreign_failure_rejected(self):
    for key,value in [('invocation_id','1'*32),('source_revision','2'*40),('compiler_drained',False),('changed_cache_requires_new_custody',False),('parent_accepted',True),('replay_started',True)]:
      with self.subTest(key=key),self.assertRaises(AssertionError):self.check(f=mutation(self.f,key,value))
    for key,value in [('source_manifest',{}),('features',[]),('target_custody',{}),('invocation','2'*32)]:
      with self.subTest(key=key),self.assertRaises(AssertionError):self.check(s=mutation(self.s,key,value))
 def test_pid1_failure_and_log_required(self):
    with self.assertRaises(AssertionError):self.check(j=self.j[:-2])
    with self.assertRaises(AssertionError):self.check(log='foreign error')
    bad=copy.deepcopy(self.j);bad[-1]['_PID']='2'
    with self.assertRaises(AssertionError):self.check(j=bad)
    bad=copy.deepcopy(self.j);bad[-1]['MESSAGE']='Deactivated successfully.'
    with self.assertRaises(AssertionError):self.check(j=bad)
 def synthetic(self):
    donor=load(M['DONOR_CONTRACT']['donor']);proof=self.check();c=copy.deepcopy(self.c)
    c.update(schema='foundation-227-parent-failed-cache-release-custody-v2',recovery=proof,cache_artifacts_trusted=False,requires_complete_cargo_readback=True,capture_recovery={'path':'/synthetic/recovery.py','sha256':'1'*64})
    c['image']['allocated_bytes']+=4096;c['image']['ctime_ns']+=1;c['image']['mtime_ns']+=1
    return c,donor,proof
 def test_changed_cache_capture_requires_new_contract(self):
    c,d,r=self.synthetic();R['custody_fields'](c,M['DONOR_CONTRACT']['donor'],d,r,self.c)
    with self.assertRaises(AssertionError):R['custody_fields'](self.c,M['DONOR_CONTRACT']['donor'],d,r,self.c)
 def test_recovery_custody_rejects_identity_consumers_and_trust(self):
    c,d,r=self.synthetic()
    for key,value in [('recovery',{}),('cache_artifacts_trusted',True),('requires_complete_cargo_readback',False),('direct_consumers',1),('current_loop_devices',1)]:
      with self.subTest(key=key),self.assertRaises(AssertionError):R['custody_fields'](mutation(c,key,value),M['DONOR_CONTRACT']['donor'],d,r,self.c)
    for key,value in [('inode',1),('filesystem_uuid','foreign'),('allocated_bytes',M['IMAGE_BYTES']+1),('mtime_ns',1),('ctime_ns',1)]:
      bad=copy.deepcopy(c);bad['image'][key]=value
      with self.subTest(key=key),self.assertRaises(AssertionError):R['custody_fields'](bad,M['DONOR_CONTRACT']['donor'],d,r,self.c)
if __name__=='__main__':unittest.main()
