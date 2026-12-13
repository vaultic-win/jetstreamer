"""Offline operator tests. The optional integration test reads only immutable V1059 records."""
from copy import deepcopy
from pathlib import Path
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
N=HERE.with_name('epoch230_99695961_native_review')
D=runpy.run_path(str(HERE/'diagnostic.py'))
A,C,R=D['A'],D['C'],D['R']
I,P=A['I'],A['P']
H=runpy.run_path(str(N/'native_review.py'))
Q=runpy.run_path(str(HERE/'prepare.py'))
PEER=runpy.run_path(str(HERE.with_name('epoch231_99958116_after227_dec13')/'peer231.py'))
G=1<<30
roles=C['ROLES']
def h(data):return C['digest'](C['encode'](data))
def pin(path):return C['pin'](path,h(str(path)))
def sample(role):
    a,b,c=[H['T']['b58'](bytes([i])*32) for i in (1,2,3)]
    flag=role==roles[2]
    if flag:a,b=b,a
    rows=['test '+name+' ... ok' for name in R['TESTS']]
    rows.append(f"synthetic store activation=true candidate={str(flag).lower()} writes={9 if flag else 10} delta={a} inverse={b} nominal={c}")
    rows.append("test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.23s")
    return '\n'.join(rows).encode()


def fake_manager(role):
    return dict(Id=C['unit'](role),MainPID='101',ControlPID='0',ControlGroup='/system.slice/'+C['unit'](role),
        ActiveState='active',SubState='running',Result='success',NRestarts='0',NoNewPrivileges='yes',
        MemoryMax=str(24*G),MemorySwapMax='0',TasksMax='160',AllowedCPUs='12-15',InvocationID='a'*32,
        Restart='no',KillMode='control-group',LoadState='loaded',Job='')


class TestMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe=(N/'recipe.json').read_bytes()
        cls.blobs={r:C['sources'](r) for r in set(C['REVS'].values())}
        cls.cat=C['catalog'](cls.recipe,(Q['W']/'recipe-template.json').read_bytes(),
                            (N/'epoch230_99695961.rs').read_bytes(),cls.blobs)
        cls.material=R['materials']()

    def test_catalog(self):
        self.assertEqual(h(self.cat),C['EXPECTED_CATALOG'])
        self.assertEqual([len(self.blobs[C['REVS'][r]]) for r in roles],[173,291,291])
        for i,role in enumerate(roles):
            item=self.cat['roles'][role]
            self.assertEqual(item['expected_synthetic_writes'],[10,10,9][i])
            self.assertEqual(item['tests'],R['TESTS'])
            self.assertEqual('--features' in item['argv'],i==2)
            self.assertFalse({'build','--bin','--all-features'} & set(item['argv']))
            self.assertTrue({'test','--locked','--release','--offline','--no-default-features'}<=set(item['argv']))
        self.assertFalse(any(C['POLICY'].values()))
        self.assertEqual(C['PHYSICAL'],{12,13,14,15,76,77,78,79})

    def test_catalog_mutations(self):
        parts=[self.recipe,(Q['W']/'recipe-template.json').read_bytes(),(N/'epoch230_99695961.rs').read_bytes()]
        for i in range(3):
            mutated=list(parts)
            mutated[i]+=b' '
            with self.assertRaises(AssertionError):C['catalog'](*mutated,self.blobs)

    def test_report_window(self):
        cut={'deadline':2800,'sample':1000}
        P['fresh']({'recorded_unix_seconds':1400},cut,1419)
        for ts,t in [(1400,1420),(1200,1290),(1002,1001),(999,1000),(990,999),(2800,2801)]:
            with self.assertRaises(AssertionError):P['fresh']({'recorded_unix_seconds':ts},cut,t)

    def test_session(self):
        for role in roles:
            owner=fake_manager(role)
            self.assertEqual(A['manager'](role,owner),owner)
            ref=pin(C['state'](role)/'admission.json')
            argv=A['command'](role,ref)
            self.assertIn('--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+ref['sha256'],argv)
            self.assertIn('--property=RuntimeMaxSec=1200',argv)
            self.assertIn('--property=TemporaryFileSystem=/work:size=21474836480,noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',argv)
            self.assertEqual(argv[-3:],['-IB',str(C['CONTROL']/'build.py'),role])
            for k in owner:
                x=dict(owner)
                x[k]='0' if x[k]!='0' else '1'
                with self.assertRaises(AssertionError):A['manager'](role,x)
            with self.assertRaises(AssertionError):A['command'](role,pin('/tmp/admission.json'))

    def test_result(self):
        for role in roles:
            item=self.cat['roles'][role]
            files=self.blobs[item['revision']]
            tree=h({f['file']:f['sha256'] for f in files}|item['overlay'])
            owner=fake_manager(role)
            admission,permit=pin('/admission'),pin('/start')
            raw=sample(role)
            doc=dict(schema='foundation-e230-test-result-v1',policy=C['POLICY'],role_contract=item,role=role,
                     unit=owner['Id'],invocation_id=owner['InvocationID'],pid=101,admission=admission,authorization=permit,
                     rustc=C['RUST'],toolchain=self.cat['toolchain'],materialized_files=len(files),materialized_tree=tree,
                     test_executable_sha256=h('bin'),stderr_sha256=h('stderr'),exit_code=0,elapsed_ns=50,
                     stdout=raw.decode(),stdout_sha256=C['digest'](raw),synthetic=list(H['values'](raw,role==roles[2])))
            def check(x):return A['check_result'](role,self.cat,files,x,admission,permit,owner,H['values'])
            self.assertEqual(check(doc),raw)
            for key in doc:
                with self.assertRaises((AssertionError,AttributeError)):check(dict(doc,**{key:False}))
            for token in (b'5 passed',b'activation=true',b' ... ok',b'candidate=',b'test result:'):
                bad=raw.replace(token,b'tampered')
                with self.assertRaises(ValueError):check(dict(doc,stdout=bad.decode(),stdout_sha256=C['digest'](bad)))

    def test_diagnostic(self):
        summary=dict(schema='foundation-e230-matrix-comparison-v1',policy=C['POLICY'],catalog=C['EXPECTED_CATALOG'],
            acceptances={r:pin(C['state'](r)/'accepted.json') for r in roles},
            comparison=H['compare']({r:sample(r) for r in roles}))
        def plan(data):
            ref=C['pin'](C['ROOT']/'comparison.json',h(data))
            return D['proposed'](self.material,self.recipe,data,ref)
        d=plan(summary)
        self.assertEqual([len(d[k]) for k in ('worker','parent','checkpoint_chain')],[7,2,4])
        self.assertEqual(d['full'],[32784,31100,1684])
        self.assertEqual(d['strict'],[23727,22500,1227])
        for k in ('admission_authorized','publication_authorized','historical_cause_proven'):
            bad=deepcopy(summary)
            bad['comparison'][k]=True
            with self.assertRaises(AssertionError):plan(bad)
        for r in roles:
            bad=deepcopy(summary)
            bad['acceptances'][r]=pin('/foreign')
            with self.assertRaises(AssertionError):plan(bad)

    def test_accounting(self):
        controller=dict(Id=P['CTRL'],InvocationID='1'*32,AllowedCPUs='45')
        arb='horizon-upload-256.service'
        entry=dict(memory_current_bytes=5*G,process_start_ticks=99,systemd=dict(
            MainPID='42',InvocationID='a'*32,Id=arb,AllowedCPUs='22-23',MemoryMax=str(32*G),MemorySwapMax='0'))
        report=dict(pinned={arb:dict(pid='42',iid='a'*32,ticks=99)},completion=pin('/done'),fleet=pin('/f'),observer=pin('/o'))
        census=dict(schema='foundation-active-capacity-census-v1',owners={arb:entry},checkpoint_227_controllers=[controller],
            active_delivery_256_launch=P['HAND'],completion=report['completion'],fleet=report['fleet'],observer=report['observer'],
            periodic_guards={k:dict(unit='guard'+k) for k in P['REGS']},publication_authorized=False,
            admission_issued=False,remote_mutations=False,r2_mutations=False,candidate_held=False,verification_handoffs={})
        cap=census['capacity']=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,
            protected_226_suffix_state='verified-closed',checkpoint_227_controller_memory_bytes=G//2,
            active_delivery_256_evidence_bytes=G,combined_host_and_periodic_memory_reserve_bytes=130*G,
            required_hard_memory_bytes=162*G,required_remaining_memory_bytes=157*G,host_total_memory_bytes=1000*G,
            available_memory_bytes=900*G,available_disk_bytes=1500*G,required_disk_bytes=1000*G)
        witness=dict(invocations=['1'*32],cpus=[45],process_start_ticks=77,end_start_ticks=77,boot_id=P['BOOT'],uids=['0']*4)
        holds={'closed':dict(active=False,application_ram_bytes=26*G)}
        fit=dict(auxiliary={},registered_controller_227=witness,held_mounts=holds,held_and_auxiliary_ram_bytes=26*G,
            owners=sorted([arb,P['CTRL']]),guards=['guard227','guard229','guard231'],cpus=C['CPUS'],siblings=[76,77,78,79],
            ram_bytes=24*G,persistent_bytes=128<<20,extra_266_disk=0,
            margins=dict(hard_ram=788*G,available_ram=693*G,disk=500*G-(128<<20)))
        self.assertEqual(P['reconcile'](census,fit,report),fit)
        for record,changes in [(fit,dict(owners=[arb],siblings=[76],held_and_auxiliary_ram_bytes=0,registered_controller_227=None)),
              (witness,dict(invocations=['2'*32],end_start_ticks=76)), (entry['systemd'],dict(AllowedCPUs='79',MemorySwapMax='1')),
              (cap,dict(required_hard_memory_bytes=161*G,required_remaining_memory_bytes=156*G,
                        active_delivery_256_evidence_bytes=0,checkpoint_227_controller_memory_bytes=0,candidate_disk_bytes=1)),
              (fit['margins'],dict(hard_ram=789*G,available_ram=694*G,disk=500*G))]:
            for k,value in changes.items():
                old=record[k]
                record[k]=value
                with self.assertRaises((AssertionError,TypeError)):P['reconcile'](census,fit,report)
                record[k]=old

    @unittest.skipUnless(os.getenv('APPROVED_V1059')=='1','explicit immutable control review only')
    def test_genuine_report_and_owner(self):
        memory={}
        def read(ref):
            if ref['path'] not in memory:memory[ref['path']]=I['read'](ref)
            return memory[ref['path']]
        report=P['report'](P['HISTORY'],read)
        self.assertEqual(len(report['pinned']),4)
        self.assertEqual(report['deadline']-report['sample'],1800)
        fleet=read(report['fleet'])
        for row in fleet['active']:
            key='phase' if row['epoch']!=256 else 'live'
            old=row[key]
            row[key]=False
            with self.assertRaises(AssertionError):P['report'](P['HISTORY'],read)
            row[key]=old
        assert P['report'](P['HISTORY'],read)==report
        row=read(P['REGS']['229'])
        row=dict(row,dispatch_release=row['release'],qualified_controls=P['Q'])
        peer=P['PEER']
        w=read(P['WATCH']['229'])
        unit=peer['UNIT']
        producer=next(x['producer'] for x in fleet['active'] if x['epoch']==229)
        s=producer|dict(Job='',LoadState='loaded',SubState='running',Result='success',AllowedCPUs='0-5',
                        ControlGroup='/system.slice/'+unit,MemoryMax=str(192*G),MemorySwapMax='0')
        watch=w['watcher']|dict(Job='',LoadState='loaded',Result='success')
        owners={unit:dict(systemd=s,process_start_ticks=row['process_start_ticks']),
                peer['WATCHER']:dict(systemd=watch,process_start_ticks=5)}
        floor=read(row['admission'])['minimum_free_bytes']
        guard=dict(producer=s,plan=row['guard_plan'],unit=peer['GUARD'],timer=peer['TIMER'],
            timer_invocation_id=row['evidence']['first_guarded_worker']['timer']['InvocationID'],
            minimum_free_bytes=floor,maximum_root_physical_bytes=384*G,retained_guard_sample=row['active_guard'],
            latest_guard_sample=row['active_guard'],executable=PEER['GUARD_BINARY'],guard_command=(
            '{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB '+str(peer['STATE']/'actor.py')+
            ' guard '+row['runner_plan']['sha256']+' '+row['guard_plan']['sha256']+' ; ignore_errors=no'))
        snapshot=dict(active_diagnostic_229_registration=P['REGS']['229'],owners=owners,
                      periodic_guards={'229':guard},capacity=dict(debits='all'))
        before=deepcopy(snapshot)
        fn=lambda:P['membership'](snapshot,row,w,floor,PEER['owner_fields'])
        self.assertEqual(fn()['capacity'],snapshot['capacity'])
        self.assertEqual(before,snapshot)
        for k in guard:
            old=guard[k]
            guard[k]=None
            with self.assertRaises((AssertionError,TypeError,KeyError)):fn()
            guard[k]=old

if __name__=='__main__':unittest.main()
