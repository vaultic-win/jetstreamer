"""Offline verification using only retained source and small metadata."""
import ast,copy,hashlib,json,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
DONOR=HERE.with_name('epoch212_91692166_namespace')
PREVIOUS=HERE.with_name('epoch212_91692166_retained')
P=runpy.run_path(str(HERE/'prepare.py'))
M=P['M'];J=P['J'];G=M['G'];A=P['A']
O=runpy.run_path(str(HERE/'qualify.py'))
S=runpy.run_path(str(HERE/'finish.py'));R=S['R'];W=R['W'];H=R['H']
V=runpy.run_path(str(HERE/'vectors.py'));K=V['command']
DATA=json.loads((PREVIOUS/'basis.json').read_bytes())['documents']
PARENT=DATA['compiled-source.json']['parent']
BEFORE=DATA['profile.json']; PRE=DATA['preflight.json']
REPORT=J['pin'](J['DIAG']/'horizon-foundation-seven-lane-v1040/completion.json',
               'd97bd4b6bb2646dd17ea66e0535e3d5e4383ed7986d9905b1e578d8e2b5ac1f8')
REFS=J['arguments'](*J['ACTUAL'])
ROOT=M['ROOT']
EXCEPT=(AssertionError,KeyError,ValueError,TypeError)
def fields(phase):
    ids=PRE['fixture_inputs'][-1]
    d=M['layout'](phase,PARENT,{k:ids[k] for k in M['FIELDS']})
    [alias]=d['metadata_aliases']
    names=dict(PRE['fixture_inputs'][4],destination=alias['destination'],**alias['copy'])
    return dict(d,file_bindings=[*d['bindings'],names,ids],worker_binding=ids)


class Retry(unittest.TestCase):
    def test_preserve_accepted_worker_parent_and_inputs(self):
        for phase in M['KITS']:
            d=fields(phase)
            self.assertEqual(M['layout_fields'](d),d)
            H['validate_bindings'](d['file_bindings'],ROOT)
            self.assertEqual(d['parent'],PARENT)
            self.assertEqual(d['node']['sha256'],BEFORE['node']['sha256'])
            self.assertNotEqual(d['node']['path'],BEFORE['node']['path'])
            self.assertEqual(d['worker'],BEFORE['worker'])
            for i,row in enumerate(d['bindings']):
                old=BEFORE['readonly_bindings'][i]
                self.assertEqual(row,dict(old,destination=old['destination'].replace(BEFORE['run_root'],str(ROOT))))
            self.assertEqual(d['argv'][1:],[x.replace(BEFORE['run_root'],str(ROOT)) for x in BEFORE['argv'][1:]])
            self.assertEqual(d['environment'],{k:v.replace(BEFORE['run_root'],str(ROOT)) for k,v in BEFORE['environment'].items()})
            self.assertEqual(d['guard'],BEFORE['guard'])
            self.assertEqual(d['cpu'],20);self.assertEqual(d['guard_cpu'],21)
            for k,bad in [('root',BEFORE['run_root']),('unit',BEFORE['unit']),('run_root',BEFORE['run_root']),
                          ('node',BEFORE['node']),('argv',BEFORE['argv']),('bindings',BEFORE['readonly_bindings'])]:
                with self.assertRaises(EXCEPT):M['layout_fields'](dict(d,**{k:bad}))

    def test_isolated_bootstrap_and_positive_worker(self):
        for phase in M['KITS']:
            d=fields(phase);settings=O['settings'](d)
            for part in ('User=0','Group=0','AllowedCPUs=20','MemoryMax=2G','RuntimeMaxSec=90',
                     'PrivateMounts=yes','PrivateNetwork=yes','NoNewPrivileges=yes',
                     'CapabilityBoundingSet='+H['CAPABILITY_NAMES']):
                self.assertIn(part,settings)
            paths=next(x for x in settings if x.startswith('BindReadOnlyPaths='))
            self.assertEqual(len(paths.split()),6)
            noexec=next(x for x in settings if x.startswith('NoExecPaths=')).split('=',1)[1].split()
            self.assertEqual(str(ROOT) in noexec,phase=='workerless')
            for row in d['file_bindings']:
                self.assertIn(row['destination'],noexec)
            if phase=='worker-eof':W['policy'](d)
            else:
                with self.assertRaises(EXCEPT):W['policy'](d)
        for prop in ('shared:1','master:2','propagate_from:3'):
            with self.assertRaises(AssertionError):H['assert_private_propagation']([dict(optional=[prop])])

    def test_new_guard_scope(self):
        for phase in M['KITS']:
            d=fields(phase)
            guard=M['guard_plan'](phase,d['unit'],M['KITS'][phase],'a'*32,101)
            self.assertEqual(guard['worker_root'],str(ROOT))
            self.assertTrue(guard['receipt_directory'].endswith('-joint-dec13-v2/guard'))
            self.assertEqual(guard['maximum_root_physical_bytes'],64<<20)
            self.assertNotEqual(guard['unit'],BEFORE['unit'])
            with self.assertRaises(EXCEPT):M['guard_plan'](phase,d['unit'].replace('-v2','-v1'),M['KITS'][phase],'a'*32,101)
            with self.assertRaises(EXCEPT):M['guard_plan'](phase,d['unit'],M['KITS'][phase],'0'*32,101)

    def test_no_legacy_production_or_guard_path(self):
        self.assertEqual(ROOT.name,'qualification-212-91692166-retained-v2')
        self.assertEqual(S['STATE'].name,'horizon212-91692166-retained-disk-dec13-v2')
        self.assertTrue(M['UNIT'].endswith('-disk-v2.service'))
        self.assertEqual(S['BUDGET']['placement_home_bytes'],BEFORE['placement_home_bytes'])
        self.assertEqual(len(M['MEMBERS']),len(set(M['MEMBERS'])))
        self.assertEqual(len(M['MEMBERS']),28)
        for name in M['MEMBERS']:
            if name.endswith('.py'):ast.parse((HERE/name).read_text())
        self.assertEqual((HERE/'joint.py').read_bytes(),(HERE.with_name('epoch266_115174703_source_inhibited_v2')/'joint.py').read_bytes())
        self.assertEqual((HERE/'transition_runner.py').read_bytes(),(HERE.with_name('epoch264_114156709_after212_dispatch_v1')/'transition_runner.py').read_bytes())
        self.assertEqual(J['P']['CPUS'],{20,21})
        for name in ('fit.py','fixture.py','contract.py','account_controller.py','parent_gate.py','epoch-hashes.txt'):
            self.assertEqual((HERE/name).read_bytes(),(DONOR/name).read_bytes())
        self.assertEqual((HERE/'mount_namespace.py').read_text(),(DONOR/'mount_namespace.py').read_text().replace(BEFORE['run_root'],str(ROOT)))

    def test_vectors_and_admission(self):
        for phase in M['KITS']:
            argv=K(['prepare','--revision','1'*40,'--stage','/tmp/unused','--phase',phase,
                    '--report',REPORT['path'],REPORT['sha256']])
            args=P['parser']().parse_args(argv[5:])
            self.assertEqual(tuple(getattr(args,k) for k in J['KEYS']),J['ACTUAL'])
            self.assertNotIn('--registration',argv)
            self.assertEqual(args.parent_drain,G['DRAIN']['sha256'])
            self.assertEqual(args.parent_confirmation,G['CONFIRM']['sha256'])
            cmd=['qualify','--phase',phase,'--request-sha','3'*64]
            if phase=='worker-eof':
                with self.assertRaises(EXCEPT):K(cmd)
                cmd+=['--negative-drain','2'*64]
            final=K(cmd)
            self.assertTrue(any(x.endswith('controller-joint-dec13-v2.scope') for x in final))
            self.assertIn(str(M['KITS'][phase]/'qualify.py'),final)
            self.assertIn('--property=MemorySwapMax=0',final)

    def test_observed_failure_identity_and_actual_report(self):
        read=M['bound']
        self.assertEqual(len(J['historical_failure'](read)),4)
        self.assertEqual(A['request_fields'](REFS,REPORT,read)['sha256'],
            'af52b5eb955845a490b5da4caa568fcb69b987986f26c2e0eacea0ac579a96bd')
        for key,value in [('guard_released',True),('replay_credit',True),('worker_started',True),
                           ('unit',M['UNIT']),('main_pid',1),('invocation_id','8'*32),('physically_drained',False)]:
            with self.assertRaises(EXCEPT):
                J['historical_failure'](lambda r:dict(read(r),**{key:value}))
        with self.assertRaises(EXCEPT):A['request_fields'](dict(REFS,registration=J['PREV']),REPORT,read)

    def test_rendered_paths_both_phases_and_ownership(self):
        for phase in M['KITS']:
            with patch.dict(P['render'].__globals__['M'],{'parent':lambda *a:PARENT}):
                doc=P['render'](phase,G['CONFIRM'],G['DRAIN'],REFS,REPORT,'e'*40,HERE.parents[2],
                    fields(phase)['worker_source_identity'])
            self.assertEqual(doc['restart_evidence'],J['PROOF'])
            self.assertEqual(doc['layout']['unit'],M['UNITS'][phase])
            self.assertTrue(doc['layout']['kit'].endswith('-dec13-v2'))
            self.assertFalse(doc['replay_admitted'])
            self.assertEqual(set(doc['operator_hashes']),set(M['MEMBERS']))
            self.assertIn("mkdir(HERE/'bootstrap-proof',0,1000,0o2750)",(HERE/'qualify.py').read_text())
            self.assertIn("if (st.st_uid,st.st_gid)!=(0,1000)",(HERE/'common.py').read_text())


    def test_exact_253_reload(self):
        b=J['B'];read=M['bound']
        claim=read(REFS['staged']['claim'])
        launch=read(claim['evidence'][1])
        fleet=read(read(REPORT)['fleet'])
        observed=fleet['unit_census'][b['UNIT']]
        prior=launch['owner']
        self.assertEqual(launch['process_start_ticks'],28016816)
        self.assertEqual(claim['expected_exec_start'],prior['ExecStart'])
        self.assertNotEqual(prior['ExecStart'],observed['ExecStart'])
        b['owner'](prior,prior)
        b['owner'](observed,prior,sampled=True)
        b['owner'](dict(prior,ExecStart=observed['ExecStart']),prior)
        with patch.dict(b['sample'].__globals__,dict(delivery=lambda *args:launch)):
            self.assertEqual(b['sample'](fleet,REFS['staged'],read)['unit'],observed)
        for field in ('Id','MainPID','InvocationID','ControlGroup','NRestarts','ActiveState','SubState','LoadState','Result'):
            with self.assertRaises(EXCEPT):b['owner'](dict(observed,**{field:'other'}),prior,sampled=True)
        for field in ('AllowedCPUs','MemoryMax','MemorySwapMax'):
            with self.assertRaises(EXCEPT):b['owner'](dict(prior,**{field:'0x0'}),prior)
        for old,new in [(' ; pid=0 ;',' ; pid=1571588 ;'),('start_time=[n/a]','start_time=[other]'),
                        ('--delivery253','--delivery252'),('argv[]=','argv[]=foreign '),('path=/','path=/tmp/'),
                        ('ignore_errors=no','ignore_errors=yes'),('status=0/0','status=1/1'),(b['BOOKED'],'1'*64)]:
            cmd=observed['ExecStart'].replace(old,new)
            self.assertNotEqual(cmd,observed['ExecStart'])
            with self.assertRaises(EXCEPT):b['owner'](dict(observed,ExecStart=cmd),prior,sampled=True)
        with self.assertRaises(EXCEPT):b['owner'](observed,dict(prior,ExecStart=observed['ExecStart']),sampled=True)

if __name__=='__main__':unittest.main()
