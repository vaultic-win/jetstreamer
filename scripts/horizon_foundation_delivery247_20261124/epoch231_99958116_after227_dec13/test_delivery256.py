"""Source-only E256 command and owner comparisons. No interaction with PID 1."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import unittest

C=runpy.run_path(str(Path(__file__).resolve().with_name('current227.py')))
U,Y,P=C['DELIVERY256_UNIT'],C['Y'],C['PRIOR256']


def synthetic():
    record=dict(Id=U,MainPID='3236557',InvocationID='9090da0046434fa5892be998b79f78f6',
        ControlGroup='/system.slice/'+U,ActiveState='active',SubState='running',NRestarts='0',
        LoadState='loaded',Result='success',AllowedCPUs='52-55',MemoryMax=str(32<<30),
        MemorySwapMax='0',RuntimeMaxUSec='1d',ExecStart=C['RECORDED256'])
    d=dict(deepcopy(C['DELIVERY256_REFS']),owner=record,ticks=31200480)
    census=dict(owners={U:dict(systemd=dict(record,ExecStart=C['RELOADED256']),process_start_ticks=d['ticks'],
                               memory_current_bytes=6<<30)},
                active_delivery_256_launch=deepcopy(d['launch']),
                capacity=dict(active_delivery_256_evidence_bytes=1<<30,guard_floor_bytes=3,
                    remaining_guard_growth_bytes=7,verification_handoff_disk_bytes=1,required_hard_memory_bytes=32<<30,
                    required_disk_bytes=(1<<30)+11,protected_existing_disk_bytes=(1<<30)+11,
                    disk_margin_bytes=20,available_disk_bytes=(1<<30)+31))
    return census,d


def sampled(census,d):
    owner=census['owners'][U]['systemd']
    row=dict(epoch=256,unit=owner,phase='upload-readback',expected_invocation_id=owner['InvocationID'],
        evidence=[d['admission'],d['launch']],live=True,ordinary_replay_claim=False,
        sampled_at_utc='2026-12-13T17:16:00Z',grants_launch_or_publication_authority=False)
    return dict(active=[row],pipelines=[row],unit_census={U:owner},sampled_at_utc=row['sampled_at_utc'])


def approved():
    def read(pin):
        path=Path(pin['path'])
        assert path.resolve(strict=True)==path
        st=path.lstat()
        assert st.st_nlink==1 and st.st_uid==0 and st.st_mode&0o777==0o400 and 0<st.st_size<20000
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==pin['sha256']
        return json.loads(raw)
    census=read(dict(path='/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-first-launch-1797182158197136231/roster.json',
                     sha256='3f63ee5aee5ba5b5e44e14a7544c2a16bb61c413e0837f513bfc917595957249'))
    refs=C['DELIVERY256_REFS']
    x=read(refs['claim'])
    launch=read(refs['launch'])
    d=dict(refs,owner=launch['owner'],ticks=launch['process_start_ticks'])
    assert x==dict(epoch=256,unit=U,phase='upload-readback',invocation_id=d['owner']['InvocationID'],
                   expected_exec_start=d['owner']['ExecStart'],evidence=[d['admission'],d['launch']])
    assert launch['admission']==d['admission']
    return census,d


class Compare(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):
            f(*args)

    def matches(self,c,d):
        fleet=sampled(c,d)
        snapshot=deepcopy((c,d,fleet))
        self.reject(P['charged256'],c,d)
        self.reject(P['sampled256'],fleet,d)
        self.assertIsNone(Y['charged256'](c,d))
        self.assertIs(Y['sampled256'](fleet,d),fleet['active'][0])
        self.assertEqual((c,d,fleet),snapshot)

    @unittest.skipUnless(os.environ.get('METADATA_E256_V1055')=='1','requires three approved small receipts')
    def test_recorded_launch_and_native_census(self):
        self.matches(*approved())

    def test_exact_and_cleared_history(self):
        c,d=synthetic()
        self.matches(c,d)
        c['owners'][U]['systemd']['ExecStart']=d['owner']['ExecStart']
        P['charged256'](c,d)
        Y['charged256'](c,d)
        self.assertIs(Y['report_fields'].__globals__['sampled256'],C['sampled256'])
        self.assertIs(P['report_fields'].__globals__['sampled256'],P['sampled256'])
        self.assertIs(Y['ORIGINAL'],P['ORIGINAL'])

    def test_inexact_commands(self):
        c,d=synthetic()
        m=c['owners'][U]['systemd']
        def reject(s):
            m['ExecStart']=s
            self.reject(Y['charged256'],c,d)
            self.reject(Y['sampled256'],sampled(c,d),d)
        original=m['ExecStart']
        for old,new in [('pid=0','pid=3236557'),('pid=0','pid=9'),('ignore_errors=no','ignore_errors=yes'),
              ('start_time=[n/a]','start_time=[Sun 2026-12-13 17:03:10 UTC]'),('stop_time=[n/a]','stop_time=[stopped]'),
              ('code=(null)','code=exited'),('status=0/0','status=1/1'),('argv[]=','argv[]=x ; argv[]='),
              ('--delivery256-recovery-exec','--delivery256-other'),(d['admission']['sha256'],'7'*64),
              ('path=/var/','path=/tmp/'),('argv[]=/var/','argv[]=/home/')]:
            self.assertIn(old,original)
            reject(original.replace(old,new))
        reject(original+' ')
        d['owner']['ExecStart']=original
        reject(original)

    def test_foreign_or_changed_identity(self):
        for key in ('claim','admission','launch'):
            for field in ('sha256','path'):
                c,d=synthetic()
                d[key][field]='0'*64
                self.reject(Y['charged256'],c,d)
                self.reject(Y['sampled256'],sampled(c,d),d)
        for key,val in [('Id','fake'),('InvocationID','e'*32),('MainPID','99'),('LoadState','not-found'),
                        ('SubState','failed'),('NRestarts','1'),('ControlGroup','/tmp'),('Result','exit-code')]:
            c,d=synthetic()
            c['owners'][U]['systemd'][key]=val
            self.reject(Y['charged256'],c,d)
            self.reject(Y['sampled256'],sampled(c,d),d)
        for key,val in [('InvocationID','e'*32),('MainPID','99')]:
            c,d=synthetic()
            c['owners'][U]['systemd'][key]=d['owner'][key]=val
            self.reject(Y['charged256'],c,d)
        c,d=synthetic()
        c['owners'][U]['process_start_ticks']+=1
        self.reject(Y['charged256'],c,d)
        d['ticks']+=1
        self.reject(Y['charged256'],c,d)

    def test_capacity_and_owner_gates(self):
        c,d=synthetic()
        m=c['owners'][U]
        for obj,key,val in [(c,'active_delivery_256_launch',None),(m,'memory_current_bytes',33<<30),
            (c['capacity'],'required_hard_memory_bytes',31<<30),(c['capacity'],'active_delivery_256_evidence_bytes',0),
            (c['capacity'],'protected_existing_disk_bytes',1<<30),(c['capacity'],'disk_margin_bytes',0),
            (m['systemd'],'AllowedCPUs','1-4'),(m['systemd'],'MemoryMax','1'),(m['systemd'],'MemorySwapMax','1')]:
            prev=obj[key];obj[key]=val
            self.reject(Y['charged256'],c,d)
            obj[key]=prev
        self.reject(Y['charged256'],c,None)
        Y['charged256'](dict(owners={},capacity={}),None)
        self.assertIsNone(Y['sampled256'](dict(active=[],pipelines=[]),None))


if __name__=='__main__':
    unittest.main()
