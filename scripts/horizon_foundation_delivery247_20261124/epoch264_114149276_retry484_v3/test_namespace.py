"""Offline parser/source tests only. Synthetic worker metadata is never a receipt."""
import ast,copy,hashlib,json,os,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));I=P['I'];S=P['P']
M=runpy.run_path(str(HERE/'mount_namespace.py'));W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1008/completion.json',sha256='559be8be51cd539d83bd51b67be297a71042f859e54864f4a2bad351fa27bb8b')
REV='38f43f505'+'0'*31
class NamespaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=S['data']('original-plan.json',S['ORIGINAL_SHA'])
        cls.worker=dict(cls.original['worker'],kind='worker',device=66305,inode=111,size=6511712,mtime_ns=1,ctime_ns=2,uid=0,gid=0,mode=0o555)
        cls.render_args=[REPORT,REV,P['TREE'],cls.worker]
        with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
            cls.kits=P['render'](*cls.render_args)
        cls.files=cls.kits['eof'][1];cls.binding=json.loads(cls.files['source-binding.json']);cls.plan=json.loads(cls.files['namespace-plan.json'])
        cls.profile=cls.plan['profile'];cls.args=[None,cls.original['source_acceptance'],cls.original['source']]
    def test_actual_metadata(self):
        source,guard=S['validate_source'](self.original,I['bound'])
        self.assertEqual(source['last_slot'],114149276)
        self.assertEqual(I['control_metadata'](self.binding),REPORT)
        S['parent_metadata'](self.original,I['bound'])
        self.assertFalse(self.plan['production_admitted'])
    def test_source_mutations(self):
        for kind in ['drain','tests','checkpoint','cursor','extent','authority','terminal','bank']:
            def reader(r):
                obj=copy.deepcopy(I['bound'](r))
                if r==self.original['source_acceptance']:
                    if kind=='drain':obj['cgroup_drained']=False
                    if kind=='tests':obj['tests_passed']=False
                if r==self.original['source']:
                    if kind=='checkpoint':obj['intermediate']['next_write_version']+=1
                    if kind=='cursor':obj['raw_write_translation']=True
                    if kind=='extent':obj['full']['positions']-=1
                    if kind=='authority':obj['replay_admitted']=True
                    if kind=='terminal':obj['terminal_generation']=123
                if r==self.original['bootstrap_bank_witness'] and kind=='bank':obj['result']['comparison']['consensus_match']=False
                return obj
            with self.subTest(kind=kind),self.assertRaises(AssertionError):S['validate_source'](self.original,reader)
    def test_report_mutations(self):
        for kind in ['old','controls','time','scope','test']:
            b=copy.deepcopy(self.binding)
            if kind=='old':b['controls']['report']['path']=REPORT['path'].replace('v1008','v1006')
            def reader(r):
                obj=copy.deepcopy(I['bound'](r))
                if kind=='controls' and r==REPORT:obj['controls']['native']['sha256']='1'*64
                if kind=='time' and 'cadence' in obj:obj['cadence']['minimum_interval_seconds']=60
                if kind=='scope' and 'first_epoch' in obj:obj['first_epoch']=101
                if kind=='test' and 'additional_exact_tests' in obj:obj['additional_exact_tests'].pop(next(iter(obj['additional_exact_tests'])))
                return obj
            with self.subTest(kind=kind),self.assertRaises(AssertionError):I['control_metadata'](b,reader)
    def test_budget_has_stress_and_no_reservation(self):
        budget=S['data']('budget484.json');S['validate_budget'](budget)
        for key in ['tree_cap_bytes','initial_linear_projection_bytes','new_transfer_bytes','old_scratch_release_authorized','placement_home_bytes']:
            other=copy.deepcopy(budget);other[key]+=1
            with self.subTest(key=key),self.assertRaises(AssertionError):S['validate_budget'](other)
    def test_two_phases_and_assignment(self):
        for phase,(kit,files) in self.kits.items():
            plan=json.loads(files['namespace-plan.json']);profile=I['phase_profile'](plan,phase,dict(path=str(kit/'worker_exec_probe.py'),sha256=P['sha'](files['worker_exec_probe.py'])))
            self.assertEqual(profile['argv'][6],'--qualification-end-slot=114149276')
            self.assertEqual([c['slot'] for c in profile['checkpoint_chain']],[114128536,114135306,114141852])
            self.assertEqual(len(files['epoch-hashes.txt'].splitlines()),4)
            rows=[*profile['readonly_bindings'],profile['worker_binding']];M['validate_bindings'](rows,profile['run_root'])
            for row in rows:I['validate_mount'](row,{k:row[k] for k in I['FIELDS']},I['FLAGS'])
            self.assertEqual(plan['production_assignment']['producer_cpus'],list(range(28,34)))
            manifest=json.loads(files['slot-ranges.json'])
            self.assertEqual(profile['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256'],P['sha'](files['slot-ranges.json']))
            for row in manifest['entries']:self.assertTrue(Path(row['path']).is_relative_to(profile['run_root']))
        self.assertNotEqual(self.plan['profile']['run_root'],self.plan['production_assignment']['run_root'])
        W['policy'](self.profile)
    def test_exact_seven_source_identities_and_modes(self):
        rows=self.profile['readonly_bindings'];self.assertEqual([r['uid'] for r in rows],[0,0,0,0,1000,1000,1000])
        for row in rows:
            actual={k:row[k] for k in I['FIELDS']};I['validate_identity'](row,actual)
            for field in [*I['FIELDS'],'sha256','path']:
                altered=copy.deepcopy(row)
                altered[field]=('1'*64 if field=='sha256' else '/wrong' if field=='path' else row[field]+1)
                # Updating both sides must still reject drift from the original provenance.
                with self.subTest(path=row['path'],field=field),self.assertRaises(AssertionError):I['validate_identity'](altered,{k:altered[k] for k in I['FIELDS']})
    def test_cli_owner_and_filesystem_policy_rejects_real_230_failure(self):
        run=Path(self.profile['run_root']);paths=[run,*[run/n for n in ('ledger','state','scratch','output','observer')]]
        good={str(p):dict(directory=True,symlink=False,uid=1000,gid=1000,mode=0o700,device=66305,inode=i+1) for i,p in enumerate(paths)}
        I['validate_cli_layout'](self.profile,good)
        for kind in ['real230','groupwrite','worldwrite','state_mode','state_owner','different_device','symlink','notdir','missing']:
            changed=copy.deepcopy(good)
            if kind=='real230':changed[str(run)].update(uid=0,mode=0o750)
            if kind=='groupwrite':changed[str(run)]['mode']=0o720
            if kind=='worldwrite':changed[str(run)]['mode']=0o702
            if kind=='state_mode':changed[str(run/'state')]['mode']=0o750
            if kind=='state_owner':changed[str(run/'state')]['uid']=0
            if kind=='different_device':changed[str(run/'ledger')]['device']+=1
            if kind=='symlink':changed[str(run/'scratch')]['symlink']=True
            if kind=='notdir':changed[str(run/'ledger')]['directory']=False
            if kind=='missing':changed.pop(str(run/'state'))
            with self.subTest(kind=kind),self.assertRaises(AssertionError):I['validate_cli_layout'](self.profile,changed)
        for phase in ('workerless','eof'):
            raw=(HERE/('fixture_'+phase+'.py')).read_text()
            self.assertIn('mkdir(RUN,0o700,1000,1000)',raw)
            self.assertIn("f'ReadWritePaths={RUN} {RUN}/ledger {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer",raw)
            self.assertIn("f'NoExecPaths={RUN} {RUN}/ledger {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer",raw)
            self.assertIn("cli_layout=check['cli_layout'](d)",raw)
    def test_failed_attempt_policy_preserved(self):
        policy=runpy.run_path(str(HERE/'retry_policy.py'));docs={k:policy['read'](v) for k,v in policy['FAILED'].items()};policy['validate'](docs)
        for kind in ['cap','iid','intent','drain','output']:
            d=copy.deepcopy(docs)
            if kind=='cap':d['intent']['sample']['maximum_root_physical_bytes']+=1
            if kind=='iid':d['terminal']['invocation_id']='1'*32
            if kind=='intent':d['intent']['reason']='other'
            if kind=='drain':d['terminal']['guard_drained']=False
            if kind=='output':d['terminal']['private_output']={}
            with self.subTest(kind=kind),self.assertRaises(AssertionError):policy['validate'](d)
    def test_imports_inert_and_sandbox_commands(self):
        for phase in ['workerless','eof']:
            file=HERE/('fixture_'+phase+'.py');raw=file.read_bytes()
            with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):runpy.run_path(str(file))
            tree=ast.parse(raw);literals={x.value for x in ast.walk(tree) if isinstance(x,ast.Constant) and isinstance(x.value,str)}
            self.assertTrue({'MemoryMax=2G','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=90','PrivateNetwork=yes','PrivateMounts=yes','NoNewPrivileges=yes'}<=literals)
            self.assertIn(b'CPU=28; GUARD_CPU=34',raw)
            self.assertEqual(raw.count(b"f'ExecPaths="),0)
            self.assertIn(b"check['authenticate_controls'](binding)==controls",raw)
            self.assertNotIn(b'IMAGES',raw)
        self.assertNotIn('strace',(HERE/'fixture_eof.py').read_text())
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
    def test_exact_eight_mounts_and_private_propagation(self):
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
        profile=I['phase_profile'](json.loads(self.kits['workerless'][1]['namespace-plan.json']),'workerless',dict(path=str(I['NEGATIVE']/'worker_exec_probe.py'),sha256=P['sha'](self.files['worker_exec_probe.py'])))
        remount=dict(path=str(I['NEGATIVE']/'bootstrap-proof/remount.json'),sha256='b'*64)
        scope=dict(schema='foundation-264-114149276-workerless-namespace-v1',profile=profile)
        drain=dict(schema='foundation-264-114149276-workerless-namespace-drain-v1',fixture_drained=True,namespace_preflight_passed=True,privileges_dropped=True,worker_started=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2],fixture_scope=dict(path=str(I['NEGATIVE']/'scope.json'),sha256='c'*64),producer=dict(InvocationID='d'*32),pid1_success_cursor='s=offline-parser-only',negative_fixture=None,remount_proof=remount)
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
        profile=self.profile;source,route=W['policy'](profile);meta={k:source[k] for k in W['FIELDS']};meta.update(uid=1000,gid=1000,inode=source['inode']+1,mode=0o555)
        return dict(schema='foundation-264-114149276-guarded-worker-copy-exec-v1',unit=profile['unit'],producer_invocation='d'*32,producer_pid=123,runner_plan_sha256='a'*64,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),sha256=W['WORKER_SHA'],identity=meta),child_executable_identity=meta,child_parent_pid=123,child_pid=124,child_start_ticks=10,child_cgroup='0::/system.slice/'+profile['unit'],child_mount_namespace=dict(device=4,inode=12),producer_mount_namespace=dict(device=4,inode=12),child_capabilities={k:0 for k in M['CAP_FIELDS']},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount=dict(target=route['probe_directory'],flags=['rw','nosuid','nodev'],filesystem='ext4',mount_id=10),copy_mount_flags=['rw','nosuid','nodev'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=0.1,guard_release=dict(path='/guard/sample.json',sha256='b'*64),publication_authorized=False,source_acceptance=self.args[1],source_candidate=self.args[2])
    def test_positive_eof_receipt_and_rejected_mutations(self):
        W['validate_receipt'](self.proof(),self.profile,'a'*64,'d'*32,123)
        for kind in ['copy_hash','same_inode','mode','frames','initialize','replay','exit','stdout','stderr','reaped','timeout','namespace','parent','cgroup','uid','group','cap','no_new_privs','pid','source','inheritedmount','execflags']:
            p=copy.deepcopy(self.proof())
            if kind=='inheritedmount':p['copy_mount']['target']=str(Path(self.profile['run_root'])/'scratch')
            if kind=='execflags':p['copy_mount']['flags'].append('noexec')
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

if __name__=='__main__':unittest.main()
