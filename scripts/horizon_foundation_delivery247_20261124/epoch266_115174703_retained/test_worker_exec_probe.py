"""Pure policy/receipt and bounded file-copy tests. Never execute a worker."""
from pathlib import Path
import copy
import hashlib
import runpy
import tempfile
import unittest

M=runpy.run_path(str(Path(__file__).with_name('worker_exec_probe.py')))


def fixture():
    root='/home/ubuntu/.jetstreamer-private/qualification-266-115174703-retained-v1'
    source=dict(kind='worker',path='/sealed/worker',destination=root+'/ledger/historical-worker',sha256=M['WORKER_SHA'],device=1,inode=2,size=6491264,ctime_ns=3,mtime_ns=3,uid=0,gid=1000,mode=0o550)
    route=dict(schema='foundation-266-private-copied-worker-route-v1',parent_revision=M['PARENT_REVISION'],parent_historical_source_sha256=M['HISTORICAL_SHA'],parent_source_manifest=M['MANIFEST'],method='hash-copy-then-exec',source_mount_noexec=True,runtime_copy_mode=0o550,guarded_probe_required=True,probe_protocol_frames=0,probe_maximum_seconds=5,probe_maximum_copy_bytes=8<<20,probe_directory=root+'/scratch/worker-execution-proof')
    bindings=dict(source_acceptance=dict(path='acceptance',sha256='1'*64),source=dict(path='source',sha256='2'*64))
    profile=dict(**bindings,last_slot=115174703,production_admitted=False,unit='horizon-qualify-266-115174703-retained-disk-v1.service',run_root=root,readonly_bindings=[{}]*5+[source],environment={'JETSTREAMER_HISTORICAL_WORKER_V1_8_11':source['destination']},worker={'sha256':M['WORKER_SHA']},node={'sha256':M['NODE_SHA']},source_revision=M['PARENT_REVISION'],worker_execution_route=route)
    ident=dict(source);ident={k:ident[k] for k in M['FIELDS']};ident.update(inode=4,uid=1000)
    copied=dict(path=route['probe_directory']+'/bound-worker/historical-worker',sha256=M['WORKER_SHA'],identity=ident)
    proof=dict(source_candidate=bindings['source'],source_acceptance=bindings['source_acceptance'],child_pid=20,child_start_ticks=11,schema='foundation-266-115174703-guarded-worker-copy-exec-v1',unit=profile['unit'],producer_invocation='iid',producer_pid=10,runner_plan_sha256='plan',worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=copied,child_executable_identity=copy.deepcopy(ident),child_parent_pid=10,child_cgroup='0::/system.slice/horizon-qualify-266-115174703-retained-disk-v1.service',child_mount_namespace=dict(device=1,inode=7),producer_mount_namespace=dict(device=1,inode=7),child_capabilities={k:0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount_flags=['rw','relatime'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=0.2,guard_release=dict(path='/root/release',sha256='a'*64),publication_authorized=False)
    return profile,proof


class WorkerExecProof(unittest.TestCase):
    def test_policy_keeps_noexec_input_and_exact_compiled_copy_route(self):
        profile,_=fixture();M['policy'](profile)
        changes=[(['readonly_bindings',5,'mode'],0o440),(['readonly_bindings',5,'sha256'],'b'*64),(['environment','JETSTREAMER_HISTORICAL_WORKER_V1_8_11'],'/other'),(['worker_execution_route','source_mount_noexec'],False),(['worker_execution_route','method'],'direct-exec'),(['worker_execution_route','parent_historical_source_sha256'],'b'*64),(['worker_execution_route','probe_protocol_frames'],1),(['worker_execution_route','probe_maximum_seconds'],6),(['worker_execution_route','probe_maximum_copy_bytes'],9<<20),(['worker_execution_route','probe_directory'],'/tmp'),(['node','sha256'],'b'*64)]
        for path,value in changes:
            p=copy.deepcopy(profile);obj=p
            for key in path[:-1]:obj=obj[key]
            obj[path[-1]]=value
            with self.assertRaises(AssertionError,msg=str(path)):M['policy'](p)

    def test_receipt_rejects_failed_ungated_or_foreign_execution(self):
        p,proof=fixture();M['validate_receipt'](proof,p,'plan','iid',10)
        for key,value in [('producer_invocation','foreign'),('producer_pid',11),('runner_plan_sha256','foreign'),('stdin_bytes_sent',1),('initialize_request_sent',True),('replay_requested',True),('returncode',1),('stdout_bytes',1),('stderr_bytes',1),('child_reaped',False),('elapsed_seconds',6),('child_groups',[1000]),('child_no_new_privileges',0),('child_cgroup','other'),('copy_mount_flags',['rw','noexec']),('publication_authorized',True)]:
            changed=copy.deepcopy(proof);changed[key]=value
            with self.assertRaises(AssertionError,msg=key):M['validate_receipt'](changed,p,'plan','iid',10)
        for cap in proof['child_capabilities']:
            changed=copy.deepcopy(proof);changed['child_capabilities'][cap]=1
            with self.assertRaises(AssertionError):M['validate_receipt'](changed,p,'plan','iid',10)
        for kind in ('child_uids','child_gids'):
            changed=copy.deepcopy(proof);changed[kind]=[0]*4
            with self.assertRaises(AssertionError):M['validate_receipt'](changed,p,'plan','iid',10)

    def test_source_inode_cannot_substitute_for_copied_executable(self):
        p,proof=fixture()
        for path,value in [(['copy','path'],p['readonly_bindings'][5]['destination']),(['copy','identity','inode'],2),(['copy','sha256'],'b'*64),(['copy','identity','mode'],0o750),(['child_executable_identity','inode'],99),(['child_mount_namespace','inode'],8)]:
            changed=copy.deepcopy(proof);obj=changed
            for key in path[:-1]:obj=obj[key]
            obj[path[-1]]=value
            with self.assertRaises(AssertionError,msg=str(path)):M['validate_receipt'](changed,p,'plan','iid',10)

    def test_bounded_copy_preserves_exec_bits_without_spawning(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source';source.write_bytes(b'not an executable; source-only copy test');source.chmod(0o550)
            row=dict(kind='worker',path=str(source),destination=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),**M['identity'](source))
            original=M['copied_file'].__globals__['WORKER_SHA'];M['copied_file'].__globals__['WORKER_SHA']=row['sha256']
            try:
                result=M['copied_file'](row,Path(tmp)/'copied')
                self.assertEqual(Path(result['path']).read_bytes(),source.read_bytes())
                self.assertEqual(result['identity']['mode'],0o550)
                self.assertNotEqual(result['identity']['inode'],row['inode'])
                wrong=dict(row,sha256='f'*64)
                with self.assertRaises(AssertionError):M['copied_file'](wrong,Path(tmp)/'rejected')
            finally:M['copied_file'].__globals__['WORKER_SHA']=original

if __name__=='__main__':unittest.main()
