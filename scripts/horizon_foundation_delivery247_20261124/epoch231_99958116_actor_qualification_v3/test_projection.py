"""Offline V2 regression tests; no host controls or namespace actions run."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,subprocess,unittest
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'projection.py'));LOGICAL=P['LOGICAL'];PHYSICAL=P['PHYSICAL']
FAILURE=Path(P['FAILED']['path']).read_bytes()
PRIOR=Path(str(LOGICAL).replace('dec13-v1','dec13-v2')+'/admitted/startup.json').read_bytes()
assert hashlib.sha256(FAILURE).hexdigest()==P['FAILED']['sha256']
assert hashlib.sha256(PRIOR).hexdigest()=='4c25b172124a628ab8f1d6ebfc85b0a49f98da05154326410da2ab5f227622ee'

def mirrors():
    result=[]
    for i,original in enumerate(P['ORIGINALS']):
        a=dict(device=1,inode=i+1,size=10,mtime_ns=1,ctime_ns=1,uid=0,gid=0,mode=0o400)
        b=dict(a,inode=i+11,gid=1000,mode=0o440)
        result.append(dict(original=original,original_identity=a,mirror=dict(path=str(PHYSICAL/'private-metadata-mirrors'/Path(original['path']).name),sha256=original['sha256']),mirror_identity=b,destination=original['path']))
    return result

def fixture():
    iid='b'*32;docs={P['FAILED']['path']:FAILURE};rows=[]
    for name in P['names'](iid):
        raw=json.dumps({'offline_fixture_name':name}).encode();ref=dict(path=str(PHYSICAL/name),sha256=hashlib.sha256(raw).hexdigest())
        docs[ref['path']]=raw;rows.append(dict(logical=P['logical'](ref),physical=ref))
    m=mirrors();mount=dict(schema='foundation-231-actor-metadata-mount-observation-v3',invocation_id=iid,pid=42,private_mount_namespace={'device':1,'inode':99},original_host_paths_unchanged=True,publication_authorized=False,
        files=[dict(destination=r['destination'],identity=r['mirror_identity'],sha256=r['original']['sha256'],mount=dict(target=r['destination'],flags=['ro','nosuid','nodev','noexec'],optional=[])) for r in m])
    raw=json.dumps(mount).encode();mount_ref=dict(path=str(PHYSICAL/'projection-mount-observation.json'),sha256=hashlib.sha256(raw).hexdigest());docs[mount_ref['path']]=raw
    projection=dict(schema='foundation-231-actor-metadata-projection-v3',logical_root=str(LOGICAL),physical_root=str(PHYSICAL),invocation_id=iid,prior_failed_attempt=P['FAILED'],originals_unchanged=True,mirrors=m,mount_observation=mount_ref,files=rows)
    mapping={r['logical']['path']:r['logical'] for r in rows}
    accepted=dict(invocation_id=iid,metadata_projection=projection,prior_failed_attempt=P['FAILED'],execution_evidence={'scope':mapping[str(LOGICAL/'admitted/startup.json')]},admission=mapping[str(LOGICAL/'admitted/admission.json')],bootstrap_proof=mapping[str(LOGICAL/'bootstrap-proof'/(iid+'.json'))],guarded_token=mapping[str(LOGICAL/'tokens'/iid/'guard-admission.json')])
    attempt=dict(invocation_id=iid,pid=42,private_mount_namespace={'device':1,'inode':99})
    raw=json.dumps(attempt).encode();aref=dict(path=str(PHYSICAL/'stdout'),sha256=hashlib.sha256(raw).hexdigest());docs[aref['path']]=raw
    accepted['execution_evidence']['attempt']=aref
    scope=dict(metadata_mirrors=m,admission=accepted['admission'],node_plan=mapping[str(LOGICAL/'admitted/node_plan.json')])
    raw=json.dumps(scope).encode();row=rows[0];digest=hashlib.sha256(raw).hexdigest();row['logical']['sha256']=row['physical']['sha256']=digest;docs[row['physical']['path']]=raw
    held=dict(Id=P['UNIT'],LoadState='loaded',InvocationID=iid,ActiveState='active',SubState='exited',Result='success',MainPID='0',ControlPID='0',Job='',ExecMainPID='42',ExecMainCode='1',ExecMainStatus='2',NRestarts='0')
    closure=dict(final_stop_started_monotonic_usec=90,pre_stop_timer={'next_elapse_monotonic_usec':10_000_000,'typed_deadline_reply':'t 10000000'},deadline_satisfied=True,guard_cadence_usec=10_000_000,final_stop_margin_usec=2_000_000,producer_drained_monotonic_usec=100,protection_retired_monotonic_usec=101,actual_guard_deadline_usec=10_000_000,rows={'consumers':[]},retained_terminal=held,armed_at_producer_drain=dict(Id=P['GUARD'].removesuffix('.service')+'.timer',ActiveState='active',Unit=P['GUARD'],InvocationID='c'*32))
    raw=json.dumps(closure).encode();cref=dict(path=str(PHYSICAL/'physical-closure.json'),sha256=hashlib.sha256(raw).hexdigest());docs[cref['path']]=raw
    projection['guard_closure']=cref
    closure['pre_stop_timer'].update(closure['armed_at_producer_drain'])
    raw=json.dumps(closure).encode();cref['sha256']=hashlib.sha256(raw).hexdigest();docs[cref['path']]=raw
    token=dict(next_guard_monotonic_usec=10_000_000,guard_timer=dict(next_elapse_monotonic_usec=10_000_000,observed_monotonic_usec=100))
    raw=json.dumps(token).encode();row=rows[5];digest=hashlib.sha256(raw).hexdigest();row['logical']['sha256']=row['physical']['sha256']=digest;docs[row['physical']['path']]=raw
    def read(ref,binary=False):
        raw=docs[ref['path']];assert hashlib.sha256(raw).hexdigest()==ref['sha256']
        return raw if binary else json.loads(raw)
    return accepted,read,docs

class Projection(unittest.TestCase):
    def test_actual_refusal_is_not_acceptance(self):
        value=json.loads(FAILURE);P['failure'](value)
        for key,bad in [('physically_drained',False),('guard_drained',False),('startup_accepted',True),('replay_started',True),('invocation_id','a'*32),('publication_authorized',True)]:
            row=copy.deepcopy(value);row[key]=bad
            with self.assertRaises(AssertionError,msg=key):P['failure'](row)
    def test_same_actor_same_twenty_views_new_metadata_mounts(self):
        scope=json.loads(PRIOR);frozen=runpy.run_path(str(HERE.with_name('epoch231_99958116_production')/'test_rehearsal.py'));meta=frozen['metadata']();before=frozen['N']['properties'](meta[4],meta[0]['node_exec_binding'],scope['profile']['file_bindings'][18:],LOGICAL);after=P['properties'](before,mirrors())
        self.assertEqual(scope['profile']['file_bindings'],json.loads(PRIOR)['profile']['file_bindings'])
        self.assertEqual(len(scope['profile']['file_bindings']),20)
        allowed={'BindReadOnlyPaths','BindPaths','TemporaryFileSystem','NoExecPaths','MountFlags'}
        self.assertEqual({k: v for k,v in before.items() if k not in allowed},{k:v for k,v in after.items() if k not in allowed})
        self.assertEqual(after['MountFlags'],'private');self.assertEqual(after['MemoryMax'],str(192<<30));self.assertEqual(after['AllowedCPUs'],'16-19')
        self.assertEqual(after['BindPaths'],str(PHYSICAL/'bootstrap-proof')+':'+str(LOGICAL/'bootstrap-proof'))
        self.assertNotIn(str(LOGICAL/'guard-plan.json'),after['BindReadOnlyPaths'])
        self.assertIn(str(PHYSICAL/'guard-proof-readable')+':'+str(LOGICAL/'guard-proof-readable'),after['BindReadOnlyPaths'])
        for value in before['BindReadOnlyPaths'].split():
            if not value.startswith(str(LOGICAL)):self.assertIn(value,after['BindReadOnlyPaths'].split())
        for root in (LOGICAL,P['PARENT']):self.assertIn(str(root)+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0',after['TemporaryFileSystem'].split())
        for mirror in mirrors():self.assertIn(mirror['destination'],after['NoExecPaths'].split())
    def test_mirror_inodes_permissions_and_originals_are_exact(self):
        P['mirror_policy'](mirrors())
        for field,value in [('mode',0o444),('uid',1000),('gid',0),('inode',1),('size',11)]:
            bad=mirrors();bad[0]['mirror_identity'][field]=value
            with self.assertRaises(AssertionError,msg=field):P['mirror_policy'](bad)
        bad=mirrors();bad[0]['destination']='/foreign'
        with self.assertRaises(AssertionError):P['mirror_policy'](bad)
    def test_complete_seven_file_map_never_reads_old_alias(self):
        accepted,read,docs=fixture();mapped=P['mapped_reader'](accepted,read)
        for row in accepted['metadata_projection']['files']:
            self.assertEqual(mapped(row['logical'],binary=True),docs[row['physical']['path']])
        with self.assertRaises(KeyError):mapped(dict(path=str(LOGICAL/'request.json'),sha256='a'*64))
        bad=dict(accepted['admission'],sha256='a'*64)
        with self.assertRaises(AssertionError):mapped(bad)
    def test_map_mutations_and_old_iid_refuse(self):
        accepted,read,_=fixture()
        for key,value in [('logical_root','/foreign'),('physical_root',str(LOGICAL)),('invocation_id',P['FAILED_IID']),('originals_unchanged',False)]:
            bad=copy.deepcopy(accepted);bad['metadata_projection'][key]=value
            with self.assertRaises(AssertionError,msg=key):P['mapped_reader'](bad,read)
        for i in range(7):
            for key in ('logical','physical'):
                bad=copy.deepcopy(accepted);bad['metadata_projection']['files'][i][key]['sha256']='e'*64
                with self.assertRaises(AssertionError,msg=str((i,key))):P['mapped_reader'](bad,read)
        for count in (6,8):
            bad=copy.deepcopy(accepted);bad['metadata_projection']['files']=(bad['metadata_projection']['files']*2)[:count]
            with self.assertRaises(AssertionError):P['mapped_reader'](bad,read)
        with self.assertRaises(AssertionError):P['names'](P['FAILED_IID'])
    def test_mount_evidence_cannot_claim_writable_or_foreign_view(self):
        accepted,read,docs=fixture();ref=accepted['metadata_projection']['mount_observation'];base=json.loads(docs[ref['path']])
        for key,value in [('flags',['ro','nosuid','nodev']),('optional',['shared:4']),('target','/foreign')]:
            bad=copy.deepcopy(base);bad['files'][0]['mount'][key]=value
            raw=json.dumps(bad).encode();docs[ref['path']]=raw;ref['sha256']=hashlib.sha256(raw).hexdigest()
            with self.assertRaises(AssertionError,msg=key):P['mapped_reader'](accepted,read)
    def test_all_five_frozen_actor_files_identical(self):
        repo=HERE.parents[2];prod=HERE.with_name('epoch231_99958116_production')
        for name in ('contract.py','namespace.py','startup.py','rehearsal.py','render_rehearsal.py'):
            path=str((prod/name).relative_to(repo));raw=subprocess.check_output(['git','-c','safe.directory='+str(repo),'-C',str(repo),'show','1170b252196153ae2a96c48c34351769e29671ef:'+path])
            self.assertEqual(raw,(prod/name).read_bytes(),name)
        launcher=HERE.with_name('epoch231_99958116_launcher')
        self.assertEqual((HERE/'projection.py').read_bytes(),(launcher/'projection_v3.py').read_bytes())
    def test_controller_projection_and_guard_release_order(self):
        source=(HERE/'qualify.py').read_text()
        self.assertLess(source.index("P['observed_projection']"),source.index('guard_plan=dict'))
        self.assertIn("guard_plan_readable=P['logical'](readable_plan)",source)
        self.assertIn("P['logical'](I['ref'](dest/'guard-admission.json'))",source)
        self.assertIn("I['save'](KIT/'accepted-actor.json',result,0o440)",source)
        self.assertIn("invocations-=P['PRIOR_GUARDS']",source)
        for p in HERE.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
    def test_old_unit_retirement_refuses_any_running_identity(self):
        calls=[];row=dict(LoadState='loaded',InvocationID=P['FAILED_IID'],MainPID='1',ControlPID='0',ControlGroup='',ActiveState='failed',Job='')
        io=dict(read=lambda r:json.loads(FAILURE),props=lambda *a:row,closed=lambda *a:True,run=lambda *a:calls.append(a),absent_units=lambda *a:None)
        with self.assertRaises(AssertionError):P['retire_failed_units'](io)
        self.assertFalse(calls)
        row['MainPID']='0';row['InvocationID']='a'*32
        with self.assertRaises(AssertionError):P['retire_failed_units'](io)
        self.assertFalse(calls)
if __name__=='__main__':unittest.main()
