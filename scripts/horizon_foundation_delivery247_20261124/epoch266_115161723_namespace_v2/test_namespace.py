"""Offline metadata and parser tests; no services, mounts or worker execution."""
import ast,copy,hashlib,json,os,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));I=P['I']
M=runpy.run_path(str(HERE/'mount_namespace.py'))
W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
R=runpy.run_path(str(HERE/'render_fixtures.py'))
COMPILER=Path('/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1')
BASE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115161723/source-v1001-dec12-v1/namespace-plan.json')
REPORT=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1002/completion.json')
REV='b2353ceadf0cd73526db8d8ccde0f33674b5a64b'
SOURCE_SHA='64b74b92243ea55e80936885a65196d73d57360d391e98f32d84aa456ec40880'
def reference(p):return I['reference'](p)[0]
def report_fixture():
    if REPORT.is_file():return reference(REPORT),I['bound'],False
    # Parser-only future-generation fixture in memory. It is never written or
    # used to admit work; production preparation still requires a genuine report.
    prior=reference(Path(str(REPORT).replace('v1002','v1001')));c=copy.deepcopy(I['bound'](prior))
    o=copy.deepcopy(I['bound'](c['observer']));f=copy.deepcopy(I['bound'](c['fleet']));docs={}
    def add(path,value):
        raw=P['encoded'](value);r=dict(path=path,sha256=P['sha'](raw));docs[(path,r['sha256'])]=value;return r
    c['observer']=add(c['observer']['path'].replace('v1001','v1002'),o)
    f['observer_receipt']=c['observer']['path'];f['observer_sha256']=c['observer']['sha256']
    c['fleet']=add(c['fleet']['path'].replace('v1001','v1002'),f)
    r=add(str(REPORT),c)
    def reader(ref):
        key=(ref['path'],ref['sha256'])
        return copy.deepcopy(docs[key]) if key in docs else I['bound'](ref)
    return r,reader,True
def rejected(test,fn,mutations):
    for name,mutate in mutations:
        with test.subTest(mutation=name),test.assertRaises((AssertionError,ValueError,KeyError)):fn(mutate())

class NamespaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        report,reader,cls.synthetic_report_parser_only=report_fixture();cls.reader=staticmethod(reader)
        cls.args=[reference(BASE),reference(COMPILER/'accepted-build.json'),reference(COMPILER/'output/source-candidate.json'),SOURCE_SHA,REV,report,REV,P['TREE']]
        with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
            cls.kits=P['render'](*cls.args,reader=cls.reader)
        cls.files=cls.kits['eof'][1];cls.binding=json.loads(cls.files['source-binding.json']);cls.plan=json.loads(cls.files['namespace-plan.json'])
        cls.profile=I['phase_profile'](cls.plan,'eof',dict(path=str(I['POSITIVE']/'worker_exec_probe.py'),sha256=P['sha'](cls.files['worker_exec_probe.py'])))
    def test_actual_source_and_completed_control_pair(self):
        self.assertEqual(self.args[1]['sha256'],'0dfbb8b93ddcb9cdab7ea10e1aba66f10129f31bf97cc5f6bd69e44516c504b8')
        self.assertEqual(self.args[2]['sha256'],'9590d1d308d75c7eeec5fcfaf76ac7ccb6eeb14901be16dd997452845f9cbc58')
        self.assertEqual(self.args[5]['path'],str(REPORT))
        refs,docs,timing=I['control_metadata'](self.binding,reader=self.reader,dependencies=P['SUPPORT'])
        self.assertEqual(refs['release'],I['RELEASE']);self.assertEqual(refs['fleet'],I['FLEET'])
        self.assertEqual(timing['deadline_unix_seconds']-timing['start_unix_seconds'],1800)
        self.assertFalse(self.plan['source_acceptance_pending']);self.assertFalse(self.plan['namespace_qualified'])
        self.assertFalse(self.plan['production_admitted'])
    def test_actual_source_mutations_rejected(self):
        def try_change(kind):
            def reader(r):
                d=copy.deepcopy(self.reader(r))
                if r==self.args[1] and kind=='drain':d['cgroup_drained']=False
                if r==self.args[1] and kind=='tests':d['tests_passed']=False
                if r==self.args[2]:
                    if kind=='checkpoint':d['checkpoint_chain'][2]['write_count']+=1
                    if kind=='cursor':d['cursor_policy']['normalize']=True
                    if kind=='production':d['replay_admitted']=True
                    if kind=='extent':d['positions']-=1
                return d
            return P['render'](*self.args,reader=reader)
        for kind in ['drain','tests','checkpoint','cursor','production','extent']:
            with self.subTest(kind=kind),self.assertRaises((ValueError,AssertionError)):try_change(kind)
    def test_report_must_be_completed_exact_controls_and_generation(self):
        for kind in ['old','controls','time','scope']:
            b=copy.deepcopy(self.binding)
            if kind=='old':b['controls']['report']['path']=str(REPORT).replace('v1002','v1001')
            def reader(r):
                d=copy.deepcopy(self.reader(r))
                if kind=='controls' and r==b['controls']['report']:d['controls']['native']['sha256']='1'*64
                if kind=='time' and 'cadence' in d:d['cadence']['minimum_interval_seconds']=60
                if kind=='scope' and 'first_epoch' in d:d['first_epoch']=101
                return d
            with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):I['control_metadata'](b,reader,P['SUPPORT'])
    def test_metadata_originals_and_sealed_copies_match(self):
        candidate=I['bound'](self.args[2])
        for key in ['source_inputs','closure_binding']:
            original=candidate[key];doc=I['sealed_source_metadata'](original)
            self.assertEqual(doc,json.loads(Path(original['path']).read_bytes()))
            wrong=dict(original,sha256='1'*64)
            with self.assertRaises(AssertionError):I['sealed_source_metadata'](wrong)
    def test_actual_v1_failure_is_preserved_and_not_qualified(self):
        self.assertEqual(I['failure_metadata'](self.binding),I['FAILURE'])
        for kind in ['success','guard','worker','drain','iid','authority']:
            def reader(r):
                d=copy.deepcopy(I['bound'](r))
                if r==I['FAILURE']:
                    if kind=='success':d['namespace_qualified']=True
                    if kind=='guard':d['guard']['properties']['ControlGroup']='/not-drained'
                    if kind=='worker':d['worker_started']=True
                    if kind=='drain':d['producer']['drained']=False
                    if kind=='iid':d['producer']['invocation_id']='b'*32
                    if kind=='authority':d['publication_authorized']=True
                return d
            with self.subTest(kind=kind),self.assertRaises(AssertionError):I['failure_metadata'](self.binding,reader)
    def test_complete_actor_permission_plan(self):
        access=json.loads(self.files['actor-access-plan.json'])
        self.assertEqual(access['uid'],1000);self.assertEqual(access['gid'],1000);self.assertEqual(access['supplementary_groups'],[])
        self.assertTrue(access['root_only_original_guard']['inside_must_not_open'])
        self.assertEqual(len(access['bound_input_read']),6)
        self.assertEqual(access['group_read'][-1]['path'],str(I['POSITIVE']/'guard-proof-readable/sample.json'))
        for row in access['public_read']+access['group_read']+access['bound_input_read']:
            self.assertTrue(runpy.run_path(str(HERE/'permission_plan.py'))['can_read'](row['mode'],row['uid'],row['gid']))
        self.assertEqual(access['eof_copy']['exec_exception'],'exact proof child only')
    def test_phase_profiles_preserve_scope_and_noexec_bindings(self):
        for phase,(kit,files) in self.kits.items():
            profile=I['phase_profile'](self.plan,phase,dict(path=str(kit/'worker_exec_probe.py'),sha256=P['sha'](files['worker_exec_probe.py'])))
            self.assertEqual([c['slot'] for c in profile['checkpoint_chain']],[115133733,115139016,115143762,115150480,115155416])
            self.assertEqual(profile['argv'][6],'--qualification-end-slot=115161723')
            self.assertEqual(profile['source'],self.args[2]);self.assertEqual(profile['source_acceptance'],self.args[1])
            self.assertEqual(len(profile['readonly_bindings']),5)
            rows=[*profile['readonly_bindings'],profile['worker_binding']];M['validate_bindings'](rows,profile['run_root'])
            for row in rows:I['validate_mount'](row,{k:row[k] for k in I['FIELDS']},I['FLAGS'])
            self.assertEqual(len(files['epoch-hashes.txt'].splitlines()),6)
        self.assertEqual(self.profile['worker_execution_route']['source_mount_noexec'],True)
        W['policy'](self.profile)
    def test_each_mount_flag_and_held_identity_is_required(self):
        row=self.profile['worker_binding'];actual={k:row[k] for k in I['FIELDS']}
        for name in I['FIELDS']:
            changed=dict(actual);changed[name]+=1
            with self.subTest(field=name),self.assertRaises(AssertionError):I['validate_mount'](row,changed,I['FLAGS'])
        for flag in I['FLAGS']:
            with self.subTest(flag=flag),self.assertRaises(AssertionError):I['validate_mount'](row,actual,I['FLAGS']-{flag})
    def test_private_namespace_and_privilege_drop(self):
        host={'device':4,'inode':100};private={'device':4,'inode':101};boot='12345678-1234-1234-1234-123456789abc'
        M['assert_private_namespace'](host,private,boot,boot)
        with self.assertRaises(AssertionError):M['assert_private_namespace'](host,host,boot,boot)
        with self.assertRaises(AssertionError):M['assert_private_namespace'](host,private,boot,'22345678-1234-1234-1234-123456789abc')
        status=dict(Uid='1000 1000 1000 1000',Gid='1000 1000 1000 1000',Groups='',NoNewPrivs='1',**{k:'0' for k in M['CAP_FIELDS']})
        M['assert_dropped_credentials'](status)
        for key in M['CAP_FIELDS']:
            with self.subTest(key=key),self.assertRaises(AssertionError):M['assert_dropped_credentials'](dict(status,**{key:'1'}))
        for key,value in [('Uid','0 0 0 0'),('Gid','0 0 0 0'),('Groups','1000'),('NoNewPrivs','0')]:
            with self.subTest(key=key),self.assertRaises(AssertionError):M['assert_dropped_credentials'](dict(status,**{key:value}))
    def test_exact_six_mounts_and_private_propagation(self):
        rows=[*self.profile['readonly_bindings'],self.profile['worker_binding']]
        mounts=[dict(mount_id=100+i,parent_id=1,device=f"{os.major(r['device'])}:{os.minor(r['device'])}",root=r['path'],target=r['destination'],flags=['ro','nosuid','nodev','noexec'],optional=[],filesystem='ext4',source='/dev/example') for i,r in enumerate(rows)]
        M['file_mounts'](rows,mounts,True);M['assert_private_propagation'](mounts);M['validate_remounts'](mounts,mounts)
        for kind in ['missing','duplicate','noexec','shared','changed_inode_root']:
            m=copy.deepcopy(mounts)
            if kind=='missing':m.pop()
            if kind=='duplicate':m.append(m[0])
            if kind=='noexec':m[0]['flags'].remove('noexec')
            if kind=='shared':m[0]['optional']=['shared:4']
            if kind=='changed_inode_root':m[0]['root']+='/other'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                M['file_mounts'](rows,m,True);M['assert_private_propagation'](m);M['validate_remounts'](mounts,m)
    def negative(self):
        ref=dict(path=str(I['NEGATIVE']/'verified-drain.json'),sha256='a'*64)
        profile=I['phase_profile'](self.plan,'workerless',dict(path=str(I['NEGATIVE']/'worker_exec_probe.py'),sha256=P['sha'](self.files['worker_exec_probe.py'])))
        remount=dict(path=str(I['NEGATIVE']/'bootstrap-proof/remount.json'),sha256='b'*64)
        scope=dict(schema='foundation-266-115161723-workerless-namespace-v2',profile=profile,prior_failure=I['FAILURE'])
        drain=dict(schema='foundation-266-115161723-workerless-namespace-drain-v2',fixture_drained=True,namespace_preflight_passed=True,privileges_dropped=True,worker_started=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2],fixture_scope=dict(path=str(I['NEGATIVE']/'scope.json'),sha256='c'*64),producer=dict(InvocationID='d'*32),pid1_success_cursor='s=offline-parser-only',negative_fixture=None,remount_proof=remount,prior_failure=I['FAILURE'])
        result=dict(scope='c'*64,invocation='d'*32,exit=1,worker_started=False,kernel_worker_execve_errno='EACCES',privileges_dropped=True,worker_exec_mount_noexec=True,remount_proof=remount,bound_worker_source_sha256=W['WORKER_SHA'])
        return drain,scope,result,ref
    def test_positive_requires_exact_negative_receipt(self):
        d,s,r,ref=self.negative();I['validate_negative'](d,s,r,self.binding,ref)
        for kind in ['exit','errno','worker','source','scope','iid','privilege','drain','authority']:
            d,s,r,ref=self.negative()
            if kind=='exit':r['exit']=0
            if kind=='errno':r['kernel_worker_execve_errno']='ENOENT'
            if kind=='worker':r['worker_started']=True
            if kind=='source':d['source_candidate']=dict(self.args[2],sha256='1'*64)
            if kind=='scope':s['profile']['run_root']+='/other'
            if kind=='iid':r['invocation']='e'*32
            if kind=='privilege':r['privileges_dropped']=False
            if kind=='drain':d['fixture_drained']=False
            if kind=='authority':d['publication_authorized']=True
            with self.subTest(kind=kind),self.assertRaises(AssertionError):I['validate_negative'](d,s,r,self.binding,ref)
    def proof(self):
        profile=self.profile;source,route=W['policy'](profile);meta={k:source[k] for k in W['FIELDS']};meta.update(uid=1000,gid=1000,inode=source['inode']+1)
        return dict(schema='foundation-266-115161723-guarded-worker-copy-exec-v2',unit=profile['unit'],producer_invocation='d'*32,producer_pid=123,runner_plan_sha256='a'*64,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),sha256=W['WORKER_SHA'],identity=meta),child_executable_identity=meta,child_parent_pid=123,child_pid=124,child_start_ticks=10,child_cgroup='0::/system.slice/'+profile['unit'],child_mount_namespace=dict(device=4,inode=12),producer_mount_namespace=dict(device=4,inode=12),child_capabilities={k:0 for k in M['CAP_FIELDS']},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount_flags=['rw'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=0.1,guard_release=dict(path='/guard/sample.json',sha256='b'*64),publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2])
    def test_positive_eof_receipt_and_rejected_mutations(self):
        W['validate_receipt'](self.proof(),self.profile,'a'*64,'d'*32,123)
        for kind in ['copy_hash','same_inode','mode','frames','initialize','replay','exit','stdout','stderr','reaped','timeout','namespace','parent','cgroup','uid','group','cap','no_new_privs','pid','source']:
            p=copy.deepcopy(self.proof())
            if kind=='copy_hash':p['copy']['sha256']='1'*64
            if kind=='same_inode':p['copy']['identity']['inode']=p['source_binding']['inode']
            if kind=='mode':p['copy']['identity']['mode']=0o750
            if kind=='frames':p['stdin_bytes_sent']=1
            if kind=='initialize':p['initialize_request_sent']=True
            if kind=='replay':p['replay_requested']=True
            if kind=='exit':p['returncode']=1
            if kind=='stdout':p['stdout_bytes']=1
            if kind=='stderr':p['stderr_bytes']=1
            if kind=='reaped':p['child_reaped']=False
            if kind=='timeout':p['elapsed_seconds']=6
            if kind=='namespace':p['child_mount_namespace']['inode']+=1
            if kind=='parent':p['child_parent_pid']+=1
            if kind=='cgroup':p['child_cgroup']+='/other'
            if kind=='uid':p['child_uids'][0]=0
            if kind=='group':p['child_groups']=[1000]
            if kind=='cap':p['child_capabilities']['CapEff']=1
            if kind=='no_new_privs':p['child_no_new_privileges']=0
            if kind=='pid':p['child_pid']=123
            if kind=='source':p['source_candidate']=dict(self.args[2],sha256='1'*64)
            with self.subTest(kind=kind),self.assertRaises(AssertionError):W['validate_receipt'](p,self.profile,'a'*64,'d'*32,123)
    def test_exact_package_member_set_and_digest(self):
        manifest=json.loads(self.files['package.json']);kit=I['POSITIVE']
        seal=dict(members=[dict(name=n,sha256=P['sha'](b),mode='0444',bytes=len(b)) for n,b in self.files.items()])
        I['validate_seal'](manifest,seal,kit,'eof')
        for kind in ['missing','extra','duplicate','digest','mode','phase']:
            m,s=copy.deepcopy(manifest),copy.deepcopy(seal)
            if kind=='missing':s['members'].pop()
            if kind=='extra':s['members'].append(dict(s['members'][0],name='other.py'))
            if kind=='duplicate':s['members'].append(s['members'][0])
            if kind=='digest':s['members'][0]['sha256']='1'*64
            if kind=='mode':s['members'][0]['mode']='0644'
            if kind=='phase':m['phase']='workerless'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):I['validate_seal'](m,s,kit,'eof')
    def test_rendered_fixtures_exact_and_import_inert(self):
        for phase in ['workerless','eof']:
            expected=R['render'](phase);self.assertEqual((HERE/('fixture_'+phase+'.py')).read_bytes(),expected)
            with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
                runpy.run_path(str(HERE/('fixture_'+phase+'.py')))
            tree=ast.parse(expected);literals={x.value for x in ast.walk(tree) if isinstance(x,ast.Constant) and isinstance(x.value,str)}
            self.assertTrue({'MemoryMax=2G','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=90','PrivateNetwork=yes','PrivateMounts=yes','NoNewPrivileges=yes'}<=literals)
            self.assertEqual(expected.count(b"f'ExecPaths="),0 if phase=='workerless' else 1)
            self.assertIn(b"check['authenticate_controls'](binding)==controls",expected)
            self.assertIn(b"quote=fit(*quote_args)",expected)
        eof=(HERE/'fixture_eof.py').read_text()
        self.assertIn("f'ExecPaths={RUN}/scratch/worker-execution-proof'",eof)
        self.assertIn("observed['worker_exec_proof']['guard_release']==ref(file)",eof)
        self.assertIn("transport['readable'](release['guard_copy']",eof)
        self.assertNotIn("bound(release['guard_sample'])",eof)
        self.assertNotIn('strace',eof)
    def test_mount_helper_changes_schema_only(self):
        donor=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12/operational-source/mount_namespace.py').read_bytes()
        self.assertEqual(hashlib.sha256(donor).hexdigest(),'d0c0f50c729ef49b8a20df6e19e4058241e00d52b8630a5f6170b532315d465f')
        expected=donor.replace(b'foundation-266-115155416-private-bind-remount-v2',b'foundation-266-115161723-private-bind-remount-v2')
        self.assertEqual((HERE/'mount_namespace.py').read_bytes(),expected)

if __name__=='__main__':unittest.main()
