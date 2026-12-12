"""Offline DAC test using small representative metadata, never an epoch worker.

Run with sudo. Fixtures stay in the supplied private staging root; no cleanup,
existing metadata, credentials, units, namespace or payloads are touched.
"""
import argparse,copy,hashlib,json,os,runpy,stat,subprocess,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'guard_proof.py'))
STAGE=None
SAMPLE=Path('/var/lib/jetstreamer/horizon266-115161723-retained-workerless-dec12-v1/guard/sample-8db79012064548eebc606ea0856d6873.json')
SAMPLE_SHA='a03cfaee5eeb44ba121bf526c776488e56065542574529798824a0d5dd6de35d'
def write(path,raw,mode,uid=0,gid=0):
    with path.open('xb') as f:os.fchown(f.fileno(),uid,gid);os.fchmod(f.fileno(),mode);f.write(raw);f.flush();os.fsync(f.fileno())
def mkdir(path,mode,uid=0,gid=0):path.mkdir();os.chown(path,uid,gid);os.chmod(path,mode)
class PermissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.geteuid()==0 and STAGE is not None and not STAGE.exists() and STAGE.parent.resolve()==STAGE.parent
        mkdir(STAGE,0o750,0,1000);cls.kit=STAGE/'kit';mkdir(cls.kit,0o555)
        for name in ['bootstrap-proof','guard-proof-readable']:mkdir(cls.kit/name,0o2750,0,1000)
        mkdir(cls.kit/'guard',0o700)
        raw=SAMPLE.read_bytes();assert hashlib.sha256(raw).hexdigest()==SAMPLE_SHA
        cls.original=cls.kit/'guard/sample-8db79012064548eebc606ea0856d6873.json';write(cls.original,raw,0o600)
        cls.readable=cls.kit/'guard-proof-readable/sample.json'
        cls.transport=G['copy_bytes'](cls.original,cls.readable)
        # Representative sealed scripts contain data only; none is executable.
        for name in ['fixture.py','namespace_inputs.py','mount_namespace.py','guard_proof.py','worker_exec_probe.py','epoch-hashes.txt']:write(cls.kit/name,b'offline representative metadata\n',0o444)
        for name in ['scope.json','release.json','bootstrap-proof/remount.json']:write(cls.kit/name,b'{"offline":true}\n',0o440,0,1000)
        mkdir(STAGE/'run',0o700,1000,1000)
        for name in ['ledger','input','scratch','output','state','observer']:mkdir(STAGE/'run'/name,0o700,1000,1000)
        for n,mode,uid,gid in [('input/snapshot',0o440,0,1000),('ledger/index',0o444,0,0),('ledger/genesis',0o444,0,0),('ledger/worker',0o550,0,1000)]:write(STAGE/'run'/n,b'not executable; offline metadata\n',mode,uid,gid)
        mkdir(STAGE/'run/scratch/worker-execution-proof',0o700,1000,1000)
    def test_uid1000_can_open_every_representative_inside_path(self):
        script=r'''
import hashlib,json,os,stat,sys
from pathlib import Path
p=Path(sys.argv[1]);k=p/'kit';r=p/'run'
assert os.geteuid()==os.getegid()==1000 and os.getgroups()==[]
status=dict(x.split(':',1) for x in Path('/proc/self/status').read_text().splitlines() if ':' in x)
assert status['NoNewPrivs'].strip()=='1'
assert all(int(status[f],16)==0 for f in ['CapInh','CapPrm','CapEff','CapBnd','CapAmb'])
opened=[]
for name in ['fixture.py','namespace_inputs.py','mount_namespace.py','guard_proof.py','worker_exec_probe.py','epoch-hashes.txt','scope.json','release.json','bootstrap-proof/remount.json','guard-proof-readable/sample.json']:
    (k/name).read_bytes();opened.append(name)
for name in ['input/snapshot','ledger/index','ledger/genesis','ledger/worker']:
    (r/name).read_bytes();opened.append(name)
for name in ['scratch','output','state','observer','scratch/worker-execution-proof']:
    target=r/name/'metadata-write-proof'
    with target.open('xb') as f:f.write(b'no worker execution\n');f.flush();os.fsync(f.fileno())
    assert target.read_bytes()==b'no worker execution\n'
    assert target.stat().st_uid==1000
blocked=[]
for name in ['guard/sample-8db79012064548eebc606ea0856d6873.json']:
    try:(k/name).read_bytes()
    except PermissionError:blocked.append(name)
    else:raise AssertionError('original private guard was readable')
try:(k/'guard-proof-readable/sample.json').open('wb')
except PermissionError:blocked.append('copy write')
else:raise AssertionError('guard copy was writable')
print(json.dumps(dict(uid=os.geteuid(),gid=os.getegid(),groups=os.getgroups(),opened=opened,blocked=blocked,worker_executed=False)))
'''
        argv=['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB','-c',script,str(STAGE)]
        result=subprocess.run(argv,check=True,text=True,capture_output=True,timeout=10)
        proof=json.loads(result.stdout);self.assertEqual(len(proof['opened']),14);self.assertEqual(len(proof['blocked']),2);self.assertFalse(proof['worker_executed'])
        write(STAGE/'uid-access-result.json',result.stdout.encode(),0o440,0,1000)
    def test_original_frozen_identity_and_equal_distinct_copy(self):
        d=self.transport
        self.assertEqual(G['identity'](self.original),d['original_identity']);self.assertEqual(G['identity'](self.readable),d['readable_identity'])
        self.assertEqual(d['original']['sha256'],d['readable']['sha256']);self.assertNotEqual(d['original_identity']['inode'],d['readable_identity']['inode'])
        self.assertEqual(d['original_identity']['mode'],0o400);self.assertEqual(d['readable_identity']['mode'],0o440)
        self.assertEqual(stat.S_IMODE((self.kit/'guard').stat().st_mode),0o700)
        with self.assertRaises(AssertionError):G['copy_bytes'](self.original,self.readable)
    def test_root_recheck_reads_original_and_copy(self):
        sample=json.loads(SAMPLE.read_bytes());ready=dict(invocation=sample['producer_invocation_id'],pid=sample['producer']['pid'],scope_sha256='a'*64)
        unit=sample['producer']['cgroup'].removeprefix('/system.slice/');plan=dict(path=sample['plan'],sha256=sample['plan_sha256']);guard=dict(sha256=sample['guard_sha256'])
        proof=dict(self.transport,schema='foundation-266-115161723-readable-guard-proof-v2',scope_sha256='a'*64,producer_invocation=ready['invocation'],producer_pid=ready['pid'],original_directory_unchanged=True,publication_authorized=False)
        self.assertTrue(G['recheck'](proof,self.kit,ready,'a'*64,unit,plan,guard))
        proof=copy.deepcopy(proof);proof['original_identity']['inode']+=1;proof['original_before_freeze']['inode']+=1
        with self.assertRaises(AssertionError):G['recheck'](proof,self.kit,ready,'a'*64,unit,plan,guard)
    def test_guard_transport_mutations(self):
        kit=Path('/var/lib/jetstreamer/horizon266-115161723-retained-workerless-dec12-v2')
        ready=dict(invocation='37e8a93e80c94e75885c7a2f0949bf1c',pid=3146820,scope_sha256='a'*64)
        d=copy.deepcopy(self.transport);d['original']['path']=str(kit/'guard'/self.original.name);d['readable']['path']=str(kit/'guard-proof-readable/sample.json')
        proof=dict(d,schema='foundation-266-115161723-readable-guard-proof-v2',scope_sha256='a'*64,producer_invocation=ready['invocation'],producer_pid=ready['pid'],original_directory_unchanged=True,publication_authorized=False)
        G['validate_transport'](proof,kit,ready,'a'*64)
        for kind in ['digest','original_path','copy_path','original_mode','copy_mode','copy_owner','same_inode','iid','scope','pid','authority']:
            p=copy.deepcopy(proof)
            if kind=='digest':p['readable']['sha256']='b'*64
            if kind=='original_path':p['original']['path']+='/other'
            if kind=='copy_path':p['readable']['path']+='/other'
            if kind=='original_mode':p['original_identity']['mode']=0o600
            if kind=='copy_mode':p['readable_identity']['mode']=0o640
            if kind=='copy_owner':p['readable_identity']['uid']=1000
            if kind=='same_inode':p['readable_identity']['inode']=p['original_identity']['inode']
            if kind=='iid':p['producer_invocation']='b'*32
            if kind=='scope':p['scope_sha256']='b'*64
            if kind=='pid':p['producer_pid']+=1
            if kind=='authority':p['publication_authorized']=True
            with self.subTest(kind=kind),self.assertRaises(AssertionError):G['validate_transport'](p,kit,ready,'a'*64)
    def test_actual_guard_sample_scope_mutations(self):
        sample=json.loads(SAMPLE.read_bytes());ready=dict(invocation=sample['producer_invocation_id'],pid=sample['producer']['pid'])
        unit=sample['producer']['cgroup'].removeprefix('/system.slice/');plan=dict(path=sample['plan'],sha256=sample['plan_sha256']);guard=dict(sha256=sample['guard_sha256'])
        G['validate_sample'](sample,ready,unit,plan,guard)
        for kind in ['iid','pid','cgroup','plan','guard','stop','trip','budget','workers']:
            s=copy.deepcopy(sample)
            if kind=='iid':s['producer_invocation_id']='b'*32
            if kind=='pid':s['producer']['pid']+=1
            if kind=='cgroup':s['producer']['cgroup']+='/other'
            if kind=='plan':s['plan_sha256']='b'*64
            if kind=='guard':s['guard_sha256']='b'*64
            if kind=='stop':s['producer_stop_enabled']=False
            if kind=='trip':s['trip_reason']='test'
            if kind=='budget':s['root_physical_observation']['exceeds_budget']=True
            if kind=='workers':s['workers']=[{}]
            with self.subTest(kind=kind),self.assertRaises(AssertionError):G['validate_sample'](s,ready,unit,plan,guard)
if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--stage',type=Path,required=True);args,remaining=parser.parse_known_args();STAGE=args.stage
    unittest.main(argv=[sys.argv[0],*remaining])
