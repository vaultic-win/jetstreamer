"""Offline recovery policy tests. Imported actors never execute their launch entrypoints."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'prepare.py'))
I=runpy.run_path(str(HERE/'install.py'))
A=B['A'];P=B['P']
AC=runpy.run_path(str(HERE/'accept.py'))
TEMPLATE={'path':'/sealed/input.json','sha256':'a'*64}


def sample_scope():
    return B['scope_for'](TEMPLATE,dict(actor_sha256=A['file_sha'](HERE/'verify_private.py'),
        accepted_controls=dict(native=TEMPLATE),producer_boot_id=A['BOOT_ID']))


class Tests(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):f(*args)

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
                for tree in ('OLD','PRODUCTION','PRIOR_STATE'):self.assertIn(str(A[tree]),text)
        self.reject(B['render'],'truncated')

    def test_installed_handlers_reject_root_and_argument_drift(self):
        for unit,body in B['render']('d'*64).items():
            lines=[line.split('=',1) for line in body.splitlines() if '=' in line]
            config=dict(lines)
            reference=dict(path=str(P['state']/unit),sha256=hashlib.sha256(body.encode()).hexdigest())
            row=dict(LoadState='loaded',FragmentPath=reference['path'],ActiveState='inactive',MainPID='0',ControlPID='0',
                ControlGroup='',Job='',AllowedCPUs='44',CPUAffinity='44',MemoryMax=str(1<<30),MemorySwapMax='0',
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
        for unit in [A['OLD_UNIT'],A['PRODUCER'],A['WATCHER'],P['unit'],P['dispatch'],P['collect']]:
            self.reject(I['check_owner_set'],healthy|dict(owners={unit:{}}))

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


    def test_new_selector_is_nonignored_and_native_only(self):
        manifest=json.loads((HERE/'recovery-selectors.json').read_bytes())
        self.assertEqual(manifest,dict(native=[dict(selector=A['NATIVE_TEST'],ignored=False)],collector=[],fleet=[]))

    def test_strict_only_command_and_envelope(self):
        self.assertNotEqual(A['OLD'],P['state'])
        self.assertNotEqual(A['OLD_UNIT'],P['unit'])
        self.assertEqual(A['comparison_command'](),[A['COMPARATOR']['path'],'compare-retained231-99950049-strict-overlap',
                                                 A['FINAL']['sha256'],A['FULL']['sha256']])
        plan=A['comparison_plan'](TEMPLATE)
        self.assertEqual(plan['timeout_seconds'],4110)
        self.assertEqual((P['timeout'],A['RAM'],A['CPUS'],A['EVIDENCE']),(4200,16<<30,{38,39,40,41},128<<20))
        self.assertIs(plan['full_poh_repeated'],False)
        self.assertIs(plan['normalization_authorized'],False)
        self.assertIs(plan['publication_authorized'],False)
        self.reject(A['phase'],'poh')
        src=(HERE/'verify_private.py').read_text()
        for word in ['pass_fds=',"'--full'",'reset-failed','compare-227-','check-retained231-99950049-full-overlap-completion']:
            self.assertNotIn(word,src)
        self.assertEqual(src.count('subprocess.check_output(comparison_command(),timeout=TIMEOUT-90)'),1)
        self.assertIn("assert original['drained_inputs']()==closed",src)
        self.assertIn("original['transcript']",src)
        self.assertIn('OnSuccess=',src)

    def test_preserved_227_qualified_helpers(self):
        def functions(path):
            return {node.name:ast.dump(node) for node in ast.parse(path.read_text()).body if isinstance(node,ast.FunctionDef)}
        old=functions(HERE.parent/'epoch227_strict_recovery/verify_private.py')
        new=functions(HERE/'verify_private.py')
        for key in ('ref','helper','fitter','file_sha','identity','same_identity','immutable_bytes',
                    'pid1_success','pid1_fields','exact_sources','checkpoint','test_passed','protected_members'):
            self.assertEqual(old[key],new[key],key)
        self.assertEqual(functions(HERE.parent/'epoch227_strict_recovery/prepare.py')['compiler_chain'],
                         functions(HERE/'prepare.py')['compiler_chain'])

    def test_scope_requires_isolated_state_and_distinct_origin(self):
        scope=sample_scope();A['scope_fields'](scope,P)
        for k,v in [('reader',A['READER']),('publication_authorized',True),('normalization_authorized',True),
                    ('original_launch',TEMPLATE),('original_unit_succeeded',True),('full_poh_invocation','0'*32),
                    ('phase','poh'),('timeout_seconds',1800),('comparison_timeout_seconds',800),('admin_cpu',27),
                    ('worker_unit',A['OLD_UNIT']),('verifier_cpus',[38,39]),('memory_bytes',5<<30),
                    ('actor_source',A['OLD_SOURCE']),('failed_invocation','a'*32),('repeat_full_poh',True),
                    ('full_poh',TEMPLATE),('terminal',TEMPLATE),('producer_launch',TEMPLATE),('failure',TEMPLATE),
                    ('evidence_bytes',0),('producer_boot_id','f'*32),('replay_authorized',True)]:
            self.reject(A['scope_fields'],scope|{k:v},P)

    def test_previous_failure_must_stay_failed(self):
        row=dict(Id=A['OLD_UNIT'],InvocationID=A['FAILED_IID'],ActiveState='failed',LoadState='loaded',Job='',
                 ControlGroup='',MainPID='0',ControlPID='0',Result='exit-code',ExecMainStatus='1')
        A['failed_drained'](row)
        for key,value in [('InvocationID','0'*32),('ActiveState','inactive'),('MainPID','1'),('ControlPID','2'),
                          ('ControlGroup','/cgroup'),('Job','42'),('LoadState','not-found'),('ExecMainStatus','0'),
                          ('Result','success')]:
            self.reject(A['failed_drained'],row|{key:value})

    def test_controller_absence_cannot_remove_a_strict_owner(self):
        active='qa-foundation-227-98257605-strict-recovery-v1.service'
        rows={active:{'ram':16<<30},'replay':{'ram':120<<30}}
        census=dict(owners=rows,checkpoint_227_controllers=[],capacity=dict(checkpoint_227_controller_memory_bytes=0))
        adapter=dict(CONTROLLER='controller',projected=lambda item:(item,None))
        self.assertIs(A['no_controller'](census,adapter),census)
        self.assertEqual(census['owners'],rows)
        self.reject(A['no_controller'],census|dict(owners=rows|dict(controller={})),adapter)
        self.reject(A['no_controller'],census|dict(checkpoint_227_controllers=[{}]),adapter)
        self.reject(A['no_controller'],census,adapter|dict(projected=lambda item:({},None)))
        self.reject(A['no_controller'],census,adapter|dict(projected=lambda item:(item,{'stale':'pid'})))

    def test_distinct_pid1_collection_required(self):
        owner=dict(Id=P['collect'],ControlGroup='/system.slice/'+P['collect'],InvocationID='c'*32,MainPID='7',
                   ActiveState='active',AllowedCPUs='44',MemoryMax=str(1<<30),MemorySwapMax='0')
        args=(TEMPLATE,TEMPLATE,'d'*32,TEMPLATE)
        doc=dict(schema='foundation-epoch231-99950049-recovered-verification-drain-v1',collector_owner=owner,
                 completion=TEMPLATE,launch=TEMPLATE,recovery_launch=TEMPLATE,recovery_unit=P['unit'],
                 boot_id=A['BOOT_ID'],full_poh_invocation=A['FAILED_IID'],full_poh=A['FULL'],failure=A['FAILURE'],
                 strict_overlap=TEMPLATE,overlap_invocation='d'*32,verifier_invocation='d'*32,original_unit_succeeded=False,
                 publication_authorized=False,normalization_authorized=False,overlap_unit_succeeded=True,
                 recovery_cgroup_gone=True,verifier_drained=True,guarded_producer_closed=True)
        self.assertEqual(AC['checked_drain'](doc,*args),'c'*32)
        for field in doc:
            copy=deepcopy(doc);del copy[field]
            self.reject(AC['checked_drain'],copy,*args)
        for field,v in [('InvocationID',A['FAILED_IID']),('InvocationID','d'*32),('AllowedCPUs','38-41'),
                        ('MemorySwapMax','1'),('Id',P['unit']),('MainPID','0')]:
            self.reject(AC['checked_drain'],doc|dict(collector_owner=owner|{field:v}),*args)


@unittest.skipUnless(__import__('os').geteuid()==0,'small retained control receipts require privileged read')
class RealMetadata(unittest.TestCase):
    """Only fixed control JSONs, captured logs, source files and Git objects."""

    @classmethod
    def setUpClass(cls):
        for name in ('FINAL','PRIOR','FULL','FAILURE','ORIGINAL','SOURCE_PACKET'):
            setattr(cls,name,A['bound'](A[name]))
        cls.terminal=cls.FINAL

    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):f(*args)

    def test_genuine_metadata_and_distinct_poh(self):
        closed=A['history']()
        self.assertEqual(closed['terminal'],A['FINAL'])
        self.assertEqual(self.FULL['verifier_invocation'],self.FAILURE['attempt']['InvocationID'])
        self.assertEqual(self.FAILURE['attempt']['MemoryPeak'],'7874248704')
        self.assertEqual(len(A['prior_chain'](self.terminal)),4)
        self.assertEqual(self.FULL['archive']['identity']['inode'],65533516)
        for key in ('HELPER','FIT','PROJECTOR'):
            self.assertEqual(A['ref'](A[key]['path']),A[key])

    def test_exact_timeout_and_capture(self):
        doc=self.FAILURE
        for field,value in [('strict_verified',True),('no_cgroup',False),('timed_out_seconds',1710),('full_poh',TEMPLATE),
                            ('terminal',{}),('launch',{}),('scope',{}),('publication_authorized',True)]:
            self.reject(A['failed_attempt'],doc|{field:value})
        for key,val in [('InvocationID','f'*32),('ActiveState','inactive'),('MemorySwapPeak','1'),
                        ('ExecMainStatus','0'),('ControlGroup','/old'),('Job','other'),('ControlPID','1')]:
            self.reject(A['failed_attempt'],doc|dict(attempt=doc['attempt']|{key:val}))
        journal,pid1=([json.loads(line) for line in Path(doc[k]['path']).read_bytes().splitlines()] for k in ('journal','pid1'))
        A['failure_journals'](doc,self.ORIGINAL,journal,pid1)
        for field in ('_SYSTEMD_INVOCATION_ID','_SYSTEMD_UNIT','_BOOT_ID','_PID','_CMDLINE','MESSAGE'):
            copy=deepcopy(journal);copy[-1][field]='foreign'
            self.reject(A['failure_journals'],doc,self.ORIGINAL,copy,pid1)
        self.reject(A['failure_journals'],doc,self.ORIGINAL,journal,pid1[:-1])
        for field in ('UNIT','INVOCATION_ID','_BOOT_ID','_PID','_UID','MESSAGE_ID'):
            copy=deepcopy(pid1);copy[2][field]='wrong'
            self.reject(A['failure_journals'],doc,self.ORIGINAL,journal,copy)

    def test_exact_poh_and_terminal(self):
        for field in self.FULL:
            old=deepcopy(self.FULL);del old[field]
            self.reject(A['validate_full_completion'],old,self.terminal)
        for key in ('archive','manifest'):
            for field in ('path','sha256','identity'):
                old=deepcopy(self.FULL);old[key][field]=None
                self.reject(A['validate_full_completion'],old,self.terminal)
        for k,v in [('guard_drained',False),('producer_drained',False),('failure','diagnostic'),
                    ('recorded_positions',22465),('invocation_id','c'*32),('last_slot',99941839)]:
            self.reject(A['validate_terminal'],self.terminal|{k:v})

    def test_all_ten_fields_and_native_seams(self):
        expected=A['retained_checkpoints'](self.terminal,self.PRIOR,self.SOURCE_PACKET)
        self.assertEqual([row['slot'] for row in expected],[99926737,99934488,99941839,99950049])
        for index in range(3):
            for field in A['FIELDS']:
                altered=deepcopy(self.terminal)
                cp=altered['private_output']['intermediate_checkpoints'][index]['checkpoint']
                cp[field]=False if isinstance(cp[field],bool) else ('f'*32 if isinstance(cp[field],str) else cp[field]+1)
                self.reject(A['retained_checkpoints'],altered,self.PRIOR,self.SOURCE_PACKET)
        for field in A['FIELDS']:
            altered=deepcopy(self.terminal)
            cp=altered['private_output']['terminal_checkpoint']
            cp[field]=False if isinstance(cp[field],bool) else ('f'*32 if isinstance(cp[field],str) else cp[field]+1)
            self.reject(A['validate_terminal'],altered)
            del altered['private_output']['terminal_checkpoint'][field]
            self.reject(A['validate_terminal'],altered)
        for field in ('next_write_version','slot','accounts_hash'):
            prior=deepcopy(self.PRIOR);del prior['private_output']['terminal_checkpoint'][field]
            self.reject(A['retained_checkpoints'],self.terminal,prior,self.SOURCE_PACKET)
        for field in ('raw_write_start','raw_write_end_exclusive'):
            copy=deepcopy(self.SOURCE_PACKET);copy['strict_overlap'][field]+=1
            self.reject(A['retained_checkpoints'],self.terminal,self.PRIOR,copy)

    def test_rust_result_shape_only_with_fixture_digest(self):
        # No observed strict result exists. This synthetic row exercises the
        # schema against the actual terminal references, never a file path.
        doc=dict(schema='foundation-epoch231-99950049-strict-retained-overlap-v1',epoch=231,
            predecessor=A['PRIOR'],predecessor_full_poh=A['PRIOR_FULL'],predecessor_verified_drain=A['PRIOR_DRAIN'],
            successor=A['FINAL'],successor_full_poh=A['FULL'],successor_invocation=A['INVOCATION'],
            predecessor_archive=self.PRIOR['private_output']['archive'],successor_archive=self.FULL['archive'],
            first_slot=99919375,last_slot=99941839,positions=22465,blocks=20700,skipped_slots=1765,
            raw_write_start=118278697028,raw_write_end_exclusive=118351150055,
            normalized_sha256='b'*64,strict_overlap_accepted=True,publication_authorized=False)
        args=(self.PRIOR,self.terminal)
        A['strict_result'](doc,*args)
        for name in doc:
            altered=deepcopy(doc);del altered[name]
            self.reject(A['strict_result'],altered,*args)
        for name in ('raw_write_start','raw_write_end_exclusive','blocks','first_slot','positions','last_slot'):
            self.reject(A['strict_result'],doc|{name:doc[name]+1},*args)
        for key in ('predecessor_archive','successor_archive'):
            for field in doc[key]['identity']:
                copy=deepcopy(doc);copy[key]['identity'][field]+=1
                self.reject(A['strict_result'],copy,*args)
        self.reject(A['strict_result'],doc|dict(normalization_authorized=True),*args)

    def test_failed_invocation_cannot_claim_recovery(self):
        for iid in (A['INVOCATION'],A['FAILED_IID'],'',None,'0'*32,'a'*31,'F'*32):
            self.reject(A['completion'],TEMPLATE,iid,TEMPLATE,TEMPLATE,self.FULL,self.terminal)
        doc=A['completion'](TEMPLATE,'e'*32,TEMPLATE,TEMPLATE,self.FULL,self.terminal)
        self.assertFalse(doc['original_unit_succeeded'])
        self.assertFalse(doc['full_poh_repeated'])
        self.assertNotEqual(doc['full_poh_invocation'],doc['overlap_invocation'])
        self.assertEqual(doc['raw_write_end_exclusive'],118351150055)

    def test_no_projection_can_hide_227_or_stale_pid(self):
        adapter=runpy.run_path(A['PROJECTOR']['path'])
        owners={'qa-foundation-227-98257605-strict-recovery-v1.service':{'active':True},'other':{}}
        census=dict(owners=owners,checkpoint_227_controllers=[],capacity=dict(checkpoint_227_controller_memory_bytes=0))
        self.assertIs(A['no_controller'](census,adapter),census)
        self.reject(A['no_controller'],census|dict(owners=owners|{adapter['CONTROLLER']:{}}),adapter)
        self.assertEqual(len(owners),2)

    def test_native_prerequisite_union(self):
        accepted=A['bound'](A['BASE_ACCEPTED']['native'])
        baseline=A['bound'](A['bound'](A['BASE_ACCEPTED']['fleet'])['native_registry_test_prerequisite'])
        gate=deepcopy(baseline);gate['selectors'].append(A['NATIVE_TEST'])
        revision=A['CURRENT_BASE']
        self.reject(B['registry_prerequisites'],gate,baseline,accepted,revision)
        # Synthetic output exercises the future gate without emitting receipts.
        previous=gate['selectors'][0]
        accepted['additional_exact_tests'][A['NATIVE_TEST']]=accepted['additional_exact_tests'][previous].replace(previous,A['NATIVE_TEST'])
        B['registry_prerequisites'](gate,baseline,accepted,revision)
        for k,v in [('selectors',gate['selectors'][:-1]),('selectors',gate['selectors'][1:]),
                    ('selectors',gate['selectors']+[previous]),('fleet_test_execution_claimed',True),
                    ('source_revision','0'*40),('compiled_input_count',0)]:
            self.reject(B['registry_prerequisites'],gate|{k:v},baseline,accepted,revision)

    def test_reader_receipts_bind_the_original_build(self):
        drain=A['bound'](A['READER_DRAIN'])
        args=[A['bound'](A['READER_BUILD']),drain,A['bound'](drain['launch'])['owner'],
              A['bound'](A['READER_SOURCE']),A['bound'](A['READER_SCOPE'],sealed=False)]
        A['reader_provenance'](*args)
        for i,key,value in [(0,'compiled_sources',{}),(0,'revision','c'*40),(1,'pid1_success_cursor',''),
                            (1,'synthetic_full_and_plugin_verification_passed',False),(1,'publication_authorized',True),
                            (2,'InvocationID',A['FAILED_IID']),(2,'Id',P['unit']),(3,'reader',TEMPLATE),
                            (3,'build_drain',TEMPLATE),(3,'build',TEMPLATE),(3,'hash_and_resolution_match',False),
                            (3,'fixture_evidence',[]),(3,'resolution_scope',[]),(4,'changed_paths',['Cargo.toml'])]:
            altered=deepcopy(args);altered[i][key]=value
            self.reject(A['reader_provenance'],*altered)

    def test_git_blobs_and_selector_union(self):
        keep,tests=A['retained_sources']('9b5740132eb057943716d5c22baefaf058a20b70')
        self.assertEqual(len(keep),872)
        self.assertNotIn(A['REGISTRY'],keep)
        self.assertEqual({k:len(v) for k,v in tests.items()},dict(native=111,fleet=49,collector=8))
        self.assertEqual(keep[A['OLD_SOURCE']],A['OLD_ACTOR']['sha256'])


if __name__=='__main__':unittest.main()
