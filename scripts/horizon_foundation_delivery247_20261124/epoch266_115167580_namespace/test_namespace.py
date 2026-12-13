"""Offline tests only: no service, live census, payload, staging, or worker execution."""
import ast,copy,hashlib,json,os,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));I=P['I'];N=P['N'];C=N['CONTRACT']
M=runpy.run_path(str(HERE/'mount_namespace.py'));W=runpy.run_path(str(HERE/'worker_exec_probe.py'));R=runpy.run_path(str(HERE/'render_fixtures.py'))
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1018/completion.json',sha256='a'*64)
class NamespaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The report is a parser-only reference. It is not read or staged, and
        # the runtime authenticator requires genuine current completion bytes.
        cls.args=[None,C['acceptance'],C['candidate']]
        with patch('subprocess.run',side_effect=AssertionError('offline only')),patch('subprocess.check_output',side_effect=AssertionError('offline only')):
            cls.kits=P['render'](REPORT,C['source_revision'],P['TREE'])
        cls.files=cls.kits['eof'][1];cls.binding=json.loads(cls.files['source-binding.json']);cls.plan=json.loads(cls.files['namespace-plan.json'])
        cls.profile=I['phase_profile'](cls.plan,'eof',dict(path=str(I['POSITIVE']/'worker_exec_probe.py'),sha256=P['sha'](cls.files['worker_exec_probe.py'])))
    def test_actual_five_phase_source_and_counts(self):
        prospect,closed,candidate=N['validate_source'](I['bound'])
        self.assertEqual(candidate['positions'],33847);self.assertEqual(candidate['new_segment']['positions'],5857)
        self.assertEqual(candidate['overlap']['positions'],27990)
        self.assertEqual((self.plan['raw_overlap_start'],self.plan['raw_overlap_end_exclusive']),(188195934302,188292340613))
        self.assertFalse(closed['output_custody_rechecked']);self.assertFalse(self.plan['namespace_qualified'])
        self.assertFalse(self.plan['production_admitted']);self.assertFalse(self.plan['publication_authorized'])
        self.assertNotEqual(self.plan['profile']['node']['path'],self.plan['source_runtime_provenance']['parent']['path'])
        self.assertEqual(self.plan['profile']['node']['sha256'],self.plan['source_runtime_provenance']['parent']['sha256'])
    def test_source_acceptance_candidate_and_closure_mutations(self):
        cases=[('acceptance',('cgroup_drained',),False),('acceptance',('normal_test_count',),6),('build',('actual_metadata_test_succeeded',),False),('build',('invocation_id',),'a'*32),('build',('source_revision',),'a'*40),('build',('build_checkout_revision',),'a'*40),('build',('command_results',2,'exit_code'),1),('build',('command_results',2,'phase'),'tests'),('build',('actual_metadata_test_output',),'not run'),('candidate',('positions',),33846),('candidate',('overlap','positions'),27989),('candidate',('new_segment','skips'),658),('candidate',('checkpoint_chain',5,'write_count'),1559),('candidate',('cursor_policy','normalize'),True),('candidate',('cursor_policy','seam','next_write_version'),188292340612),('candidate',('target_snapshot','row','metadata','generation'),'1641767233993757'),('candidate',('runtime_provenance','worker','sha256'),'a'*64),('candidate',('new_snapshot_payload_bytes',),1),('candidate',('replay_admitted',),True),('closure',('raw_write_end_exclusive',),188292340612),('closure',('output_custody_rechecked',),True)]
        for role,path,value in cases:
            def reader(r):
                d=copy.deepcopy(I['bound'](r))
                if r==C[role]:
                    t=d
                    for k in path[:-1]:t=t[k]
                    t[path[-1]]=value
                return d
            with self.subTest(role=role,path=path),self.assertRaises((AssertionError,ValueError)):N['build_plan'](reader)
    def test_historical_failure_and_successors_not_relabelled(self):
        history=N['prior_history'](I['bound'])
        self.assertEqual(history['historical_failure'],C['historical_failure'])
        self.assertEqual(history['negative'],C['prior_negative_drain'])
        self.assertIn('115161723',history['eof']['path'])
        self.assertNotEqual(history['negative']['path'],str(I['NEGATIVE']/'verified-drain.json'))
        for role,key,value in [('prior_negative_drain','worker_started',True),('prior_eof_drain','worker_started',False),('prior_eof_drain','namespace_preflight_passed',False),('prior_negative_drain','publication_authorized',True),('prior_eof_drain','negative_fixture',None)]:
            def reader(r):
                d=copy.deepcopy(I['bound'](r))
                if r==C[role]:d[key]=value
                return d
            with self.subTest(role=role,key=key),self.assertRaises(ValueError):N['prior_history'](reader)
    def test_actual_controls_and_no_old_fallback(self):
        controls=I['control_metadata'](self.binding)
        self.assertFalse(controls['live_authenticated'])
        self.assertEqual(controls['native']['sha256'],'95490918cdd2fc6b94ac9e9db46def67815c0f2e67e38d467a1bc6c306b1dae7')
        for key,value in [('release',dict(path='/old/native.json',sha256='a'*64)),('fleet',dict(path='/old/fleet.json',sha256='a'*64)),('report',dict(REPORT,path=REPORT['path'].replace('v1018','v1017')))]:
            b=copy.deepcopy(self.binding);b['controls'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):I['control_metadata'](b)
        self.assertIn("assert 'upload_controls253' in spec",(HERE/'current_controls.py').read_text())
    def test_helpers_are_exact_scope_only_derivatives(self):
        old=HERE.with_name('epoch266_115161723_namespace_v2')
        for name,h in C['donor_helpers'].items():
            b=(old/name).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),h)
            for a,z in C['helper_scope_substitutions']:b=b.replace(a.encode(),z.encode())
            self.assertEqual((HERE/name).read_bytes(),b)
            self.assertEqual(hashlib.sha256(b).hexdigest(),C['adapted_helpers'][name])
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
            self.assertEqual([c['slot'] for c in profile['checkpoint_chain']],[115133733,115139016,115143762,115150480,115155416,115161723])
            self.assertEqual(profile['argv'][6],'--qualification-end-slot=115167580')
            self.assertEqual(profile['source'],self.args[2]);self.assertEqual(profile['source_acceptance'],self.args[1])
            self.assertEqual(len(profile['readonly_bindings']),5)
            rows=[*profile['readonly_bindings'],profile['worker_binding']];M['validate_bindings'](rows,profile['run_root'])
            for row in rows:I['validate_mount'](row,{k:row[k] for k in I['FIELDS']},I['FLAGS'])
            self.assertEqual(len(files['epoch-hashes.txt'].splitlines()),7)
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
        scope=dict(schema='foundation-266-115167580-workerless-namespace-v1',profile=profile,historical_failure=I['FAILURE'])
        drain=dict(schema='foundation-266-115167580-workerless-namespace-drain-v1',fixture_drained=True,namespace_preflight_passed=True,privileges_dropped=True,worker_started=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2],fixture_scope=dict(path=str(I['NEGATIVE']/'scope.json'),sha256='c'*64),producer=dict(InvocationID='d'*32),pid1_success_cursor='s=offline-parser-only',negative_fixture=None,remount_proof=remount,historical_failure=I['FAILURE'])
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
        return dict(schema='foundation-266-115167580-guarded-worker-copy-exec-v1',unit=profile['unit'],producer_invocation='d'*32,producer_pid=123,runner_plan_sha256='a'*64,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),sha256=W['WORKER_SHA'],identity=meta),child_executable_identity=meta,child_parent_pid=123,child_pid=124,child_start_ticks=10,child_cgroup='0::/system.slice/'+profile['unit'],child_mount_namespace=dict(device=4,inode=12),producer_mount_namespace=dict(device=4,inode=12),child_capabilities={k:0 for k in M['CAP_FIELDS']},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount_flags=['rw'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=0.1,guard_release=dict(path='/guard/sample.json',sha256='b'*64),publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2])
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
if __name__=='__main__':unittest.main()
