"""Offline source and protocol checks. Optional immutable E230 metadata test only."""
from pathlib import Path
from copy import deepcopy
import ast
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
E,C,P,I=(A[k] for k in ('E','C','P','I'))
N=Q['R']
H=runpy.run_path(str(N/'native_review.py'))
G=1<<30
roles=C['ROLES']
def pin(path):return C['pin'](path,C['digest'](str(path).encode()))
def h(obj):return C['digest'](C['encode'](obj))
def sample():
    a,b,c=E['SYNT']
    rows=['test '+name+' ... ok' for name in H['R']['TESTS']]
    rows.append(f"synthetic store activation=true candidate=false writes=10 delta={a} inverse={b} nominal={c}")
    rows.append("test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.23s")
    return '\n'.join(rows)


def fake_manager(role):
    return dict(Id=C['unit'](role),MainPID='101',ControlPID='0',ControlGroup='/system.slice/'+C['unit'](role),
        ActiveState='active',SubState='running',Result='success',NRestarts='0',NoNewPrivileges='yes',
        MemoryMax=str(24*G),MemorySwapMax='0',TasksMax='160',AllowedCPUs='12-15',InvocationID='a'*32,
        Restart='no',KillMode='control-group',LoadState='loaded',Job='')


class Worker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files=C['sources'](C['BUILD'])
        cls.probe=C['stdio'](C['git']('show',C['BUILD']+':'+C['CARGO_DIR']+'/worker/tests/stdio.rs'))
        cls.catalog=C['catalog']((N/'recipe.json').read_bytes(),(Q['W']/'recipe-template.json').read_bytes(),
            (N/'epoch230_99695961.rs').read_bytes(),cls.probe,cls.files)

    def test_canonical_and_aliases(self):
        g=C['git']
        expected=C['bridge'](C['RESTORED'],g)
        self.assertEqual(len(expected),9)
        for name in expected:
            def altered(*args):
                data=g(*args)
                return data+b' ' if args==('show',C['BUILD']+':'+name) else data
            with self.assertRaises(AssertionError): C['bridge'](C['RESTORED'],altered)
        self.assertEqual([r['file'] for r in self.files if r['file'] in expected],
                         sorted(p for p in expected if p.startswith(C['CARGO_DIR']+'/')))

    def test_command_contract(self):
        self.assertEqual(h(self.catalog),C['EXPECTED_CATALOG'])
        rec=self.catalog['roles']['worker']
        self.assertEqual((len(rec['argv']),len(rec['tests'])),(16,19))
        self.assertTrue(all(set(['--release','--no-default-features','--locked','--offline'])<=set(v)
                            and '--features' not in v for v in rec['argv']))
        self.assertEqual(self.probe.count(C['BACKEND'].encode()),1)
        self.assertIn(b'/work/retained/jetstreamer-historical-worker-v1-6-20',self.probe)
        self.assertIn(b'assert!(child.wait()?.success())',self.probe)
        for verb in ('Hello','Ping','Shutdown'):self.assertEqual(self.probe.count(('RequestBody::'+verb).encode()),1)
        self.assertNotIn(b'Initialize',self.probe)
        for t in C['UNIT_TESTS']:
            file='runtime' if t.startswith('runtime::') else 'main'
            src=(HERE/'compiled'/C['CARGO_DIR']/'worker/src'/(file+'.rs')).read_text()
            self.assertEqual(src.count('#[test]\n    fn '+t.split('::')[-1]+'('),1)
        self.assertFalse(any(C['POLICY'].values()))

    def test_quota_and_clock(self):
        self.assertEqual(C['PHYSICAL'],{12,13,14,15,76,77,78,79})
        self.assertEqual(C['RAM'],24*G+(256<<20))
        self.assertEqual(C['WORK'],20*G)
        self.assertEqual(C['DISK'],128<<20)
        cut={'deadline':2800,'sample':1000}
        P['fresh']({'recorded_unix_seconds':1100},cut,1179)
        for ts,t in [(1100,1180),(1000,1090),(1002,1001),(999,1000),(990,999),(2800,2801)]:
            with self.assertRaises(AssertionError):P['fresh']({'recorded_unix_seconds':ts},cut,t)

    def test_trace_contract(self):
        r=runpy.run_path(str(N/'trace_review.py'))
        self.assertEqual(r['NAMES'],E['TRACE'].keys())
        self.assertEqual(sum(E['TRACE'].values()),r['MAX_TRACE'])
        self.assertEqual(len(E['TRACE']),13)
        self.assertEqual(list(r['PRIOR']),E['SLOTS'])
        self.assertIn(E['TRACE_ROOT'],(N/'epoch230_observe.rs').read_text())
        self.assertEqual(r['FAILURE'],'Some(InstructionError { instruction_index: 0, error: Custom(2) })')

    def test_immutable_compiler(self):
        expected=(HERE.with_name('epoch230_99695961_matrix_v1059')/'pricing.py').read_bytes()
        self.assertEqual((HERE/'pricing.py').read_bytes(),expected)
        src=(HERE/'build.py').read_text()
        self.assertLess(src.index('with kept.open'),src.index('for rel,h'))
        self.assertLess(src.index('for rel,h'),src.index('data==kept.read_bytes()'))
        for p in HERE.glob('*.py'):ast.parse(p.read_bytes())

    def test_transcript(self):
        rec=self.catalog['roles']['worker']
        owner=fake_manager('worker')
        material={r['file']:r['sha256'] for r in self.files}
        records=[]
        for i,cmd in enumerate(rec['argv']):
            if i==0:log=''
            elif i==14:log=sample()
            else:log='test '+cmd[cmd.index('--')-1]+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 4 filtered out'
            records.append(dict(argv=cmd,exit_code=0,stdout=log,stdout_sha256=C['digest'](log.encode()),stderr_sha256='a'*64))
        admission,permit=pin('/admission'),pin('/start')
        data=b'\x7fELF'+C['BACKEND'].encode()
        record=dict(schema='foundation-e230-stock-worker-result-v1',policy=C['POLICY'],role_contract=rec,role='worker',
            unit=owner['Id'],invocation_id=owner['InvocationID'],pid=101,admission=admission,authorization=permit,
            rustc=C['RUST'],toolchain=self.catalog['toolchain'],materialized_files=175,materialized_tree=h(material),
            test_tree=h(material|rec['test_only']),elapsed_ns=5,commands=records,retained=C['pin']('/work/retained/'+C['WORKER'],
            C['digest'](data)),retained_identity=dict(size=len(data),uid=1000,gid=1000,mode=0o500,device=1,inode=2,mtime_ns=3,ctime_ns=4))
        check=lambda x:A['check_result']('worker',self.catalog,self.files,x,admission,permit,owner,H['values'],data)
        self.assertEqual(check(record),C['digest'](data))
        for key in record:
            with self.assertRaises((AssertionError,TypeError,KeyError)):
                check(record|{key:None})
        for i in range(1,16):
            bad=deepcopy(record)
            row=bad['commands'][i]
            row['stdout']=row['stdout'].replace(' ... ok',' ... ignored')
            row['stdout_sha256']=C['digest'](row['stdout'].encode())
            with self.assertRaises((AssertionError,ValueError)):check(bad)
        header=json.dumps(record,sort_keys=True).encode()
        frame=header+b'\n'+data
        self.assertEqual(A['split'](frame),(header,data))
        for bad in (frame+b'x',frame[:-1],header,b' '+frame):
            with self.assertRaises(AssertionError):A['split'](bad)

    @unittest.skipUnless(os.getenv('CLOSED_E230')=='1','requires approved historical receipts')
    def test_matrix_and_real_failure(self):
        self.assertEqual(E['actual'](I['read']),E['CONTEXT'])
        def read(r):return I['read'](r)
        for ref in [*E['CLOSED'].values(),E['SUMMARY'],E['OBS']]:
            doc=read(ref)
            for key in ('tests_passed','policy','historical_cause_proven','matrix','trace_members','checkpoint_chain',
                        'backend','parent','worker','comparison','acceptances','drain','signature','pending'):
                if key not in doc:continue
                def wrong(v):return (doc|{key:None}) if v==ref else read(v)
                with self.assertRaises((AssertionError,TypeError,KeyError)):E['actual'](wrong)

    def test_session(self):
        for role in roles:
            owner=fake_manager(role)
            self.assertEqual(A['manager'](role,owner),owner)
            ref=pin(C['state'](role)/'admission.json')
            argv=A['command'](role,ref)
            self.assertIn('--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+ref['sha256'],argv)
            self.assertIn('--property=RuntimeMaxSec=1440',argv)
            self.assertIn('--property=TemporaryFileSystem=/work:size=21474836480,noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',argv)
            self.assertEqual(argv[-3:],['-IB',str(C['CONTROL']/'build.py'),role])
            for k in owner:
                x=dict(owner)
                x[k]='0' if x[k]!='0' else '1'
                with self.assertRaises(AssertionError):A['manager'](role,x)
            with self.assertRaises(AssertionError):A['command'](role,pin('/tmp/admission.json'))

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
            ram_bytes=C["RAM"],persistent_bytes=128<<20,extra_266_disk=0,
            margins=dict(hard_ram=788*G-(256<<20),available_ram=693*G-(256<<20),disk=500*G-(128<<20)))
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


if __name__=="__main__":unittest.main(verbosity=2)
