"""Offline recovery policy tests. Imported actors never execute their launch entrypoints."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'prepare.py'))
I=runpy.run_path(str(HERE/'install.py'))
A=B['A'];P=B['P']
CHECKPOINTS=B['REPO']/'jetstreamer-node/src/epoch227_checkpoint/retained_98257605-checkpoints.json'
TEMPLATE={'path':'/sealed/input.json','sha256':'a'*64}


def sample_scope():
    return B['scope_for'](TEMPLATE,dict(actor_sha256=A['file_sha'](HERE/'verify_private.py'),
        accepted_controls=dict(native=TEMPLATE),producer_boot_id=A['PRIOR_BOOT']))


def comparison():
    rows=json.loads(CHECKPOINTS.read_bytes())
    end=rows['98249569']|dict(slot=A['LAST'],accounts_hash=A['ACCOUNTS'],last_blockhash=A['LAST_HASH'],
                              next_write_version=A['RAW_NEXT']+100)
    d=dict(schema='foundation-epoch227-98257605-retained-overlap-v1',epoch=227,successor_invocation=A['INVOCATION'],
           first_slot=A['FIRST'],last_slot=A['PRIOR_LAST'],positions=32214,blocks=30300,skips=1914,
           full_positions=40250,full_blocks=37800,full_skips=2450,successor_terminal=A['FINAL'],
           successor_verification=A['FULL']['completion'],predecessor_verification=A['PRIOR'],
           predecessor_drain=A['PRIOR_DRAIN'],successor_drain=A['FULL']['drain'],plan=TEMPLATE,
           retained_checkpoints=rows|{str(A['LAST']):end},raw_write_versions=dict(start=112109474228,end=112208418753),
           terminal_overlap_blockhash=rows['98249569']['last_blockhash'],normalized_sha256='b'*64,
           strict_overlap_accepted=True,normalization_authorized=False,publication_authorized=False)
    return d,dict(terminal=A['FINAL']),TEMPLATE,rows,end


class Tests(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):f(*args)

    def test_identical_comparator_plan_distinct_receipt(self):
        plan=A['comparison_plan'](dict(terminal=A['FINAL'],boot_id=A['PRIOR_BOOT']),A['FULL'])
        data=(json.dumps(plan,sort_keys=True,indent=2)+'\n').encode()
        self.assertEqual(hashlib.sha256(data).hexdigest(),A['OLD_PLAN_SHA'])
        self.assertNotEqual(A['OLD'],P['state'])
        self.assertNotEqual(A['OLD_UNIT'],P['unit'])
        self.assertEqual(P['timeout'],4200)
        self.assertEqual((A['RAM'],A['CPUS'],A['EVIDENCE']),(16<<30,{28,29},128<<20))

    def test_original_verifier_gates_unchanged(self):
        def methods(path):
            return {node.name:ast.dump(node) for node in ast.parse(path.read_text()).body if isinstance(node,ast.FunctionDef)}
        old=methods(HERE.parent/'epoch227_98257605_retained/verify_private.py')
        new=methods(HERE/'verify_private.py')
        for name in ('launch_inputs','validate_terminal','validate_manifest','checkpoint','closed_output',
                     'exact_poh','validate_full_completion','full_poh_closed','comparison_plan','validate_comparison',
                     'output_custody','pid1_fields','pid1_success','ref','bound','immutable_bytes','fitter'):
            self.assertEqual(old[name],new[name],name)
        self.assertNotIn('reader_plan',new)
        self.assertNotIn("pass_fds=",(HERE/'verify_private.py').read_text())
        self.assertIn("timeout=TIMEOUT-90",(HERE/'verify_private.py').read_text())

    def test_scope_cannot_fall_back_or_claim_publication(self):
        good=sample_scope();A['scope_fields'](good,P)
        for k,v in (('reader',TEMPLATE),('normalization_authorized',True),('publication_authorized',True),
                    ('full_poh',{}),('phase','poh'),('worker_unit',A['OLD_UNIT']),('timeout_seconds',1800),
                    ('comparison_timeout_seconds',1710),('worker_unit',A['PRODUCER']),('verifier_cpus',[27,28]),
                    ('admin_cpu',28),('memory_bytes',15<<30),('terminal',{}),('replay_authorized',True),
                    ('failure',{}),('failed_invocation',A['POH_IID']),('actor_source','old')):
            self.reject(A['scope_fields'],good|{k:v},P)

    def test_original_timeout_must_be_exact_and_physically_drained(self):
        a=dict(Id=A['OLD_UNIT'],InvocationID=A['FAILED_IID'],ActiveState='failed',Result='exit-code',
               MainPID='0',ControlPID='0',ControlGroup='',Job='',ExecMainStatus='1',LoadState='loaded')
        doc=dict(schema='foundation-epoch227-98257605-strict-timeout-v1',attempt=a,epoch=227,no_cgroup=True,
                 strict_verified=False,publication_authorized=False,timed_out_seconds=1710,full_drain=A['FULL']['drain'],
                 full_poh=A['FULL']['completion']|dict(path=str(A['POH']/'completion.json')))
        A['failed_attempt'](doc);A['failed_drained'](a)
        for k,v in [('InvocationID','0'*32),('MainPID','1'),('ControlGroup','/old'),('Result','success'),
                    ('ControlPID','2'),('ActiveState','active')]:
            self.reject(A['failed_attempt'],doc|dict(attempt=a|{k:v}))
            self.reject(A['failed_drained'],a|{k:v})
        for k,v in [('no_cgroup',False),('strict_verified',True),('full_drain',{}),('timed_out_seconds',4200)]:
            self.reject(A['failed_attempt'],doc|{k:v})
        unloaded=a|dict(LoadState='not-found',ActiveState='inactive',InvocationID='')
        A['failed_drained'](unloaded)
        self.reject(A['failed_drained'],unloaded|dict(Job='waiting'))

    def test_ten_fields_all_six_observations(self):
        d,*args=comparison();A['strict_result'](d,*args)
        for k,row in d['retained_checkpoints'].items():
            self.assertEqual(len(row),10)
            copy=deepcopy(d);del copy['retained_checkpoints'][k]
            self.reject(A['strict_result'],copy,*args)
            for field,v in row.items():
                copy=deepcopy(d)
                copy['retained_checkpoints'][k][field]=(False if isinstance(v,bool) else ('1'*32 if isinstance(v,str) else v+1))
                self.reject(A['strict_result'],copy,*args)

    def test_every_raw_boundary_and_closure_reference(self):
        d,*args=comparison()
        for field in ('raw_write_versions','positions','blocks','skips','full_blocks','full_skips','full_positions',
                      'first_slot','last_slot','successor_invocation','predecessor_verification','successor_verification',
                      'successor_terminal','predecessor_drain','successor_drain','plan','normalized_sha256',
                      'strict_overlap_accepted','normalization_authorized','publication_authorized'):
            altered=deepcopy(d);del altered[field];self.reject(A['strict_result'],altered,*args)
        for field in ('start','end'):
            altered=deepcopy(d);altered['raw_write_versions'][field]+=1
            self.reject(A['strict_result'],altered,*args)
        altered=deepcopy(d);altered['raw_write_versions']['start']+=1;altered['raw_write_versions']['end']+=1
        self.reject(A['strict_result'],altered,*args)

    def test_declared_unit_sandbox_preserves_all_old_trees(self):
        rendered=B['render']('0'*64)
        self.assertEqual(set(rendered),{P['dispatch'],P['collect']})
        for unit,text in rendered.items():
            self.assertIn('Type=exec\n',text);self.assertIn('RuntimeMaxSec=240\n',text)
            self.assertIn('MemorySwapMax=0\n',text)
            self.assertNotIn('OnSuccess=',text)
            self.assertIn('ExecStart=/usr/bin/python3 -IB '+str(P['state'])+'/verify-private.py ',text)
            for pathname in A['protected_members'](P):self.assertIn(pathname,text)
            if unit==P['dispatch']:
                for tree in ('OLD','POH','PRODUCTION'):self.assertIn(str(A[tree]),text)
        self.reject(B['render'],'truncated')

    def test_installed_handlers_reject_root_and_argument_drift(self):
        for unit,body in B['render']('d'*64).items():
            lines=[line.split('=',1) for line in body.splitlines() if '=' in line]
            config=dict(lines)
            reference=dict(path=str(P['state']/unit),sha256=hashlib.sha256(body.encode()).hexdigest())
            row=dict(LoadState='loaded',FragmentPath=reference['path'],ActiveState='inactive',MainPID='0',ControlPID='0',
                ControlGroup='',Job='',AllowedCPUs='27',CPUAffinity='27',MemoryMax=str(1<<30),MemorySwapMax='0',
                CapabilityBoundingSet='cap_dac_override',AmbientCapabilities='cap_dac_override',
                ProtectSystem='strict',ProtectHome='read-only',PrivateNetwork='yes',NoNewPrivileges='yes',
                Type='exec',RuntimeMaxUSec='4min',TasksMax='64',KillMode='control-group',Restart='no',
                ReadOnlyPaths=' '.join(v for k,v in lines if k=='ReadOnlyPaths'),ReadWritePaths=config['ReadWritePaths'],
                ExecStart='argv[]='+config['ExecStart']+' ;',OnSuccess='')
            check=I['validate_effective']
            check(unit,reference,'d'*64,row)
            for key,val in [('AllowedCPUs','28'),('ReadOnlyPaths',''),('ReadWritePaths','/'),
                            ('ProtectHome','no'),('MemorySwapMax','1'),('TasksMax','65'),('MainPID','99'),
                            ('ActiveState','active'),('OnSuccess','another.service'),('ExecStart','/old')]:
                self.reject(check,unit,reference,'d'*64,row|{key:val})

    def test_installer_refuses_stale_projection(self):
        healthy=dict(capacity=dict(checkpoint_227_controller_memory_bytes=0),checkpoint_227_controllers=[],owners={})
        I['check_owner_set'](healthy)
        self.reject(I['check_owner_set'],healthy|dict(checkpoint_227_controllers=[{}]))
        self.reject(I['check_owner_set'],healthy|dict(capacity=dict(checkpoint_227_controller_memory_bytes=512<<20)))
        for unit in [A['OLD_UNIT'],A['PRODUCER'],A['CONTROLLER'],P['unit'],P['dispatch'],P['collect']]:
            self.reject(I['check_owner_set'],healthy|dict(owners={unit:{}}))

    def test_exact_control_source_union_and_comparator(self):
        # Synthetic receipts model an unchanged comparator with superseded
        # native/fleet sources and a newly compiled actor.
        ref=lambda tag:dict(path='/tmp/'+tag,sha256='c'*64)
        old=dict(source_revision='a'*40,comparator=A['COMPARATOR'],accepted_controls={},required_tests={})
        new=dict(source_revision='b'*40,roster=ref('n'),fleet=ref('f'),collector=ref('c'),actor_sha256='f'*64,accepted_controls={})
        docs={A['OLD_RELEASE']['path']:old}
        for kind in ('native','collector','fleet'):
            old['required_tests'][kind]=[]
            for owner in (old,new):
                label=('old-' if owner==old else 'new-')+kind
                accepted=ref(label);owner['accepted_controls'][kind]=accepted
                artifact=A['COMPARATOR'] if owner==old and kind=='collector' else new['roster' if kind=='native' else kind]
                files=({f'old{n}':'0'*64 for n in range(801)}|{kind:'a'*64}) if owner==old else {kind:'b'*64,A['SOURCE']:new['actor_sha256']}
                if kind=='collector':files={'collector':'a'*64}
                docs[accepted['path']]=dict(source_revision=owner['source_revision'],artifact=artifact,source_hashes=files,
                    tests_passed=True,publication_authorized=False,pid1_success='ok')
        calls=[]
        with patch.dict(A['verify_sources'].__globals__,{
            'bound':lambda r:docs[r['path']], 'git':lambda *args:b'', 'test_passed':lambda *args:None,
            'ref':lambda path:next(v['artifact'] for v in docs.values() if 'artifact' in v and v['artifact']['path']==path),
            'exact_sources':lambda rev,m:calls.append((rev,m))}):
            proof=A['verify_sources'](new,'c'*40)
            self.assertEqual(proof['historical_paths'],804)
            self.assertEqual([p[0] for p in calls],['a'*40,'b'*40,'c'*40])
            self.assertEqual(calls[0][1]['native'],'a'*64)
            self.assertEqual(calls[2][1]['native'],'b'*64)
            docs['/tmp/new-collector']['source_hashes']['collector']='d'*64
            self.reject(A['verify_sources'],new,'c'*40)

    def test_compiler_proof_needs_exact_drained_invocation(self):
        directory='/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2-native'
        unit='qa-foundation-229-98989414-controls-fifth-v995-dec12-v2-native.service'
        iid='b'*32;rev='c'*40;pid1='s=1;b='+'d'*32+';i=2'
        packet=dict(kit=directory,unit=unit,source_revision=rev,additional_tests=[])
        r=lambda name:dict(path=directory+'/'+name,sha256='e'*64)
        doc=dict(source_revision=rev,tests_passed=True,publication_authorized=False,artifact=r('output/roster'),
                 launch=r('launch.json'),native_build=r('output/build.json'),pid1_success=pid1)
        launch=dict(owner=dict(ControlGroup='/system.slice/'+unit,MainPID='4',InvocationID=iid),admission=r('admission.json'))
        admission=dict(unit=unit,publication_authorized=False)
        drain=dict(unit=unit,invocation_id=iid,physically_drained=True,publication_authorized=False,
                   launch=doc['launch'],build=doc['native_build'],pid1_success=pid1)
        args=['native',packet,r('accepted-build.json'),doc,launch,admission,drain,rev]
        B['compiler_chain'](*args)
        for i,k,v in [(1,'unit','other'),(1,'kit',directory+'2'),(3,'source_revision','a'*40),(3,'tests_passed',False),
                      (3,'native_build',r('wrong.json')),(5,'publication_authorized',True),(6,'launch',{}),
                      (6,'physically_drained',False),(6,'invocation_id','0'*32),(6,'pid1_success','stale')]:
            bad=deepcopy(args);bad[i][k]=v
            self.reject(B['compiler_chain'],*bad)


if __name__=='__main__':unittest.main()
