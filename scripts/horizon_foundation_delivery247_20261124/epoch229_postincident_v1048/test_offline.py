"""Read-only metadata and source checks. No service, fitter, worker or namespace."""
import ast
from copy import deepcopy
from datetime import datetime,timezone
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
A=runpy.run_path(str(HERE/'admission.py'))
C,H=A['C'],A['H']
M=C['M']
P=runpy.run_path(str(HERE/'prepare.py'))
R=runpy.run_path(str(HERE/'receipts.py'))
Q=runpy.run_path(str(HERE/'qualify.py'))


def git(*args,request=None):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],
                                   input=request,timeout=60)


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins=H['pins']()
        cls.data={k:H['read'](r) for k,r in cls.pins.items()}
        cls.p=H['validate']()
        cls.layout=C['layout'](cls.p)
        cls.s=dict(profile=cls.layout,host_identity=dict(device=66305,inode=999),floor=200)

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,ValueError)):
            fn(*args)

    def test_history(self):
        self.assertEqual(len(self.pins),36)
        self.assertEqual(H['summary']()['held_bytes'],sum(x['size'] for x in self.p['readonly_bindings']))
        for k,key in [('predecessor_terminal','guard_drained'),('predecessor_poh','full_poh_verified'),
                      ('predecessor_strict_drain','strict_overlap_verified'),('copied_worker_eof_drain','guard_drained'),
                      ('incident','all_interrupted_drained'),('bootstrap_bank_witness','producer_drained')]:
            d=deepcopy(self.data)
            d[k][key]=False
            self.reject(H['validate'],lambda r:d[next(k for k,p in self.pins.items() if p==r)])

    def test_ledger(self):
        for k in H['CHECK']:
            d=deepcopy(self.data)
            d['profile']['retained_checkpoints'][1][k]=None
            self.reject(H['boot_chain'],d,self.pins)
        d=deepcopy(self.data)
        d['bootstrap_bank_witness']['result']['checkpoint']['next_write_version']=114805666667
        self.reject(H['boot_chain'],d,self.pins)
        d=deepcopy(self.data)
        d['profile']['required_signed_repair_count']=20
        self.reject(H['boot_chain'],d,self.pins)

    def test_preserved_sources(self):
        bridge=A['bridge'](git,git('rev-parse','HEAD').decode().strip())
        self.assertEqual((bridge['verified_files'],bridge['restored_paths']),(1014,13))
        self.assertEqual(len(A['source_set'](TREE)),34)
        for name,p in A['source_set'](TREE).items():
            if name.endswith('.py'):
                ast.parse(p.read_bytes())

    def test_controls(self):
        j=A['helpers']()
        self.assertEqual(j['BUILDS'],self.data['report']['controls'])
        rr=H['read'](j['RELEASE'])
        b=H['read'](rr['build'])
        self.assertEqual(rr['build'],j['BUILDS']['native'])
        self.assertEqual(rr['source_revision'],j['G']['PRIVATE'])
        self.assertEqual(rr['roster'],b['artifact'])
        self.assertEqual(b['invocation_id'],H['read'](b['launch'])['owner']['InvocationID'])
        self.assertIs(b['tests_passed'],True)
        pair=dict(version=1048,report=self.pins['report'],scope_bindings={'roster_release':j['RELEASE']},
                  publication_authorized=False,roster=rr['roster'])
        A['report_lineage'](pair,pair['report'],H['read'])
        self.reject(A['report_lineage'],dict(pair,version=1047),pair['report'],H['read'])

    def test_fit_then_pin(self):
        full=set(range(128))
        m=[full]
        good=dict(cpus=[0,6],siblings=[64,70],ram_bytes=C['RAM'],persistent_bytes=C['DISK'],
                  registered_controller_227=None,margins=dict(hard_ram=1,available_ram=2,disk=3))
        def fit(value,initial=full):
            m[:]=[initial]
            return A['fit_then_pin'](lambda:value,lambda _:m[-1],lambda _,v:m.append(v))
        fit(good)
        self.assertEqual(m,[full,{0,6}])
        self.reject(fit,good,{0,6})
        for change in [dict(cpus=[0,1]),dict(siblings=[64,71]),dict(ram_bytes=C['RAM']-1),
                       dict(persistent_bytes=0),dict(registered_controller_227={}),
                       dict(margins=dict(hard_ram=1,available_ram=2,disk=-1))]:
            self.reject(fit,good|change)
            self.assertEqual(m,[full])
        argv=P['command']('1'*64)
        self.assertFalse(any('CPU' in item for item in argv))
        self.assertIn('--property=MemoryMax=512M',argv)

    def test_headroom(self):
        pair=dict(version=1048,deadline='2026-12-13T14:21:26Z',publication_authorized=False)
        end=datetime(2026,12,13,14,21,26,tzinfo=timezone.utc).timestamp()
        A['window'](pair,end-181)
        for now in (end-1801,end-180,end+1):
            self.reject(A['window'],pair,now)

    def test_private_mounts(self):
        v,b,t=C['VISIBLE'],C['HOST'],C['TRACE']
        def row(target,base,mode):
            return dict(target=str(target),root=str(base),flags=[mode],device='259:1',source='/dev/disk',filesystem='ext4',optional=[])
        guard=[row(v,b,'ro')]
        ident=self.s['host_identity']
        C['mount_view'](guard,ident,'guard')
        self.reject(C['mount_view'],guard,H['OLD_ROOT'],'guard')
        rows=[row(v,b,'rw'),row(t,b/'trace','rw'),row(v/'ledger/compact-indexes',b/'ledger/compact-indexes','ro')]
        rows.append(dict(row(b,b,'ro'),flags=['ro','noexec']))
        rows.extend(row(v/k,path,'ro') for k,path in zip(M['DESTINATIONS'],M['PATHS'],strict=True))
        C['mount_view'](rows,ident,'actor')
        for idx,k,val in [(0,'root',str(v)),(0,'flags',['rw','noexec']),(2,'flags',['rw']),
                          (3,'flags',['ro']),(3,'flags',['rw','noexec']),(1,'root',str(H['OLD_TRACE'])),(1,'optional',['shared:1'])]:
            bad=deepcopy(rows)
            bad[idx][k]=val
            self.reject(C['mount_view'],bad,ident,'actor')
        self.reject(C['mount_view'],rows[:-1],ident,'actor')
        self.reject(C['mount_view'],rows+[row('/escape',b/'scratch','rw')],ident,'actor')

    def test_no_secondary_alias(self):
        v,b,t=C['VISIBLE'],C['HOST'],C['TRACE']
        p=Q['settings'](self.layout)
        self.assertIn(f'ReadOnlyPaths={b} {v}/ledger/compact-indexes /tmp /var/tmp',p)
        self.assertIn(f'ExecPaths={v}',p)
        self.assertIn(f'BindPaths={b}:{v}:norbind {b}/trace:{t}:norbind',p)
        self.assertIn('MountFlags=private',p)
        self.assertTrue(any(s.startswith('BindReadOnlyPaths='+str(b)+':'+str(b)+':norbind ') for s in p))
        self.assertFalse(any(s.startswith('ReadWritePaths=') and str(b) in s.split('=')[1].split() for s in p))

    def test_six(self):
        settings=Q['settings'](self.layout)
        self.assertIn('PrivateNetwork=yes',settings)
        self.assertIn('AllowedCPUs=0',settings)
        self.assertIn('AllowedCPUs=6',Q['guard_settings']())
        self.assertIn(f"BindReadOnlyPaths={C['HOST']}:{C['VISIBLE']}:norbind",Q['guard_settings']())
        for i,r in enumerate(C['bindings'](self.layout)):
            self.assertTrue(any('NoExecPaths=' in s and r['destination'] in s for s in settings))
            bad=deepcopy(self.p)
            bad['readonly_bindings'][i]['destination']+='/wrong'
            self.reject(C['layout'],bad)

    def test_copy(self):
        ready=dict(pid=99,namespace={'inode':20,'device':4},ticks=8000)
        m=dict(uid=1000,gid=1000,size=9129360,mode=0o555,device=66305,inode=999)
        copy=dict(path=str(C['PROBE']),sha256=H['WORKER_SHA'],identity=m)
        child=dict(copy=copy,pid=200,parent_pid=99,uid=1000,gid=1000,start_ticks=8333,allocated_bytes=10000,
                   namespace=ready['namespace'],groups=[],no_new_privileges=True,capabilities=0)
        result=dict(schema='foundation-229-postincident-view-result-v2',ready=ready,child=child,before='a',during='b',
                    parent_started=False,replay_started=False,publication_authorized=False,initialize_sent=False,
                    source_errno='EACCES',child_reaped=True,elapsed_seconds=1,protocol_frames=0,
                    stdin_bytes=0,stdout_bytes=0,stderr_bytes=0,returncode=0)
        def check(row):
            R['execution'](row,row['child'],ready,'a','b',self.s)
        check(result)
        for change in [dict(source_errno='EPERM'),dict(parent_started=True),dict(child_reaped=False),dict(allocated_bytes=0,elapsed_seconds=6),
                       dict(protocol_frames=1),dict(stdin_bytes=1),dict(returncode=1),dict(initialize_sent=True),dict(during='a')]:
            self.reject(check,result|change)
        for change in [dict(namespace={}),dict(start_ticks=1),dict(groups=[1000]),dict(parent_pid=1),dict(capabilities=4),
                       dict(copy=dict(copy,identity=dict(m,inode=self.layout['worker_binding']['inode'])))]:
            self.reject(check,result|dict(child=child|change))

    def test_guard(self):
        m=dict(InvocationID='1'*32,MainPID='2')
        plan=dict(path='plan',sha256='9'*64)
        p=dict(invocation_id=m['InvocationID'],pid=2,cgroup='/system.slice/'+C['UNIT'],
               active='active',sub='running',restarts=0,kill_mode='control-group',delegated=False,restart_policy='no')
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=m['InvocationID'],
                    guard_sha256=H['GUARD_SHA'],plan_sha256=plan['sha256'],plan='plan',producer=p,minimum_free_bytes=200,
                    available_bytes=201,producer_stop_enabled=True,maximum_worker_vmas=3500000,maximum_root_physical_bytes=C['TREE'],
                    worker_observation_error=None,root_physical_observation_error=None,trip_reason=None,
                    remote_mutations=False,r2_mutations=False,scratch_deleted=False,guard_invocation_id='3'*32,
                    root_physical_observation=dict(exceeds_budget=False,conservative_physical_bytes=15000),workers=[])
        C['guard_sample'](sample,self.s,m,plan)
        probe=dict(sample,workers=[[222,59]])
        def check(row):
            C['guard_sample'](row,self.s,m,plan,dict(pid=222,allocated_bytes=10000))
        check(probe)
        self.reject(check,sample)
        self.reject(C['guard_sample'],probe,self.s,m,plan)
        for change in [dict(workers=[[221,59]]),dict(workers=[[222,0]]),dict(trip_reason='budget'),
                       dict(available_bytes=199),dict(producer_stop_enabled=False),dict(plan_sha256='0'*64)]:
            self.reject(check,probe|change)


if __name__=='__main__':
    unittest.main()
