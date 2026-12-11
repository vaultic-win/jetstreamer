"""Synthetic rejection tests for the production sandbox receipt acceptance predicate."""
import copy, importlib.util, unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location('strict_runtime',Path(__file__).with_name('runtime.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class SandboxReceiptPolicy(unittest.TestCase):
    def fixture(self):
        pr=dict(path=str(r.STATE/'plan.json'),sha256='a'*64)
        p=dict(actor=dict(path=str(r.STATE/'recover'),sha256='b'*64),source_sha256='c'*64,policy_sha256='d'*64)
        q=dict(schema='foundation-strict212-sandbox-qualification-v1',plan=pr,services_drained=True,
               admission_not_created=True,full_poh_repeated=False,publication_authorized=False,phases={})
        receipts={}
        protected=[str(r.STATE/n) for n in ('recover','plan.json','deployment-seal-receipt.json','SHA256SUMS')]
        for phase,cpu,ram in [('run','40-41',5<<30),('collect','45',1<<30)]:
            unit=r.FIXTURE+phase+'-v1.service';iid=('e' if phase=='run' else 'f')*32
            q['phases'][phase]=dict(unit=unit,cgroup_gone=True,pid1_success='s=synthetic',receipt=dict(path=str(r.STATE/('sandbox-'+phase+'.json')),sha256='a'*64))
            owner=dict(Id=unit,MainPID='123',InvocationID=iid,AllowedCPUs=cpu,MemoryMax=str(ram),MemorySwapMax='0',ProtectSystem='strict',ProtectHome='read-only',PrivateNetwork='yes',NoNewPrivileges='yes',ReadWritePaths=str(r.STATE),ReadOnlyPaths=' '.join(protected))
            opened=[dict(path=path,readonly_open=True,write_rejected_errno=30,payload_bytes_read=0) for path in protected+[f'/synthetic/input-{i}' for i in range(10)]]
            receipts[phase]=dict(schema='foundation-strict212-sandbox-proof-v1',phase=phase,unit=unit,invocation=iid,boot_id='1'*32,
              plan=pr,**p,capabilities=6,effective_uids=['0']*4,effective_gids=['0']*4,archive_payload_bytes_read=0,admission_absent=True,
              receipt_create_fsync_readback=True,publication_authorized=False,owner=owner,opened=opened)
        return q,pr,p,receipts

    def test_complete_two_phase_metadata_is_accepted(self):
        r.sandbox_policy(*self.fixture())

    def test_missing_or_foreign_phase_rejected(self):
        for field in ('run','collect'):
            with self.subTest(field=field):
                x=self.fixture();del x[0]['phases'][field]
                with self.assertRaises(AssertionError):r.sandbox_policy(*x)
        x=self.fixture();x[3]['run']['phase']='collect'
        with self.assertRaises(AssertionError):r.sandbox_policy(*x)

    def test_identity_plan_permissions_and_proof_mutations_rejected(self):
        changes=[('invocation','wrong'),('plan',{'path':'/foreign','sha256':'a'*64}),('actor',{'path':'/foreign','sha256':'b'*64}),
          ('source_sha256','0'*64),('policy_sha256','0'*64),('capabilities',4),('effective_uids',['1000']*4),
          ('archive_payload_bytes_read',1),('receipt_create_fsync_readback',False),('admission_absent',False),('publication_authorized',True)]
        for key,value in changes:
            with self.subTest(key=key):
                x=self.fixture();x[3]['run'][key]=value
                with self.assertRaises(AssertionError):r.sandbox_policy(*x)
        for key,value in [('Id','foreign.service'),('InvocationID','0'*32),('AllowedCPUs','40-42'),('MemoryMax','0'),('MemorySwapMax','1'),('PrivateNetwork','no'),('ReadOnlyPaths','')]:
            with self.subTest(owner=key):
                x=self.fixture();x[3]['collect']['owner'][key]=value
                with self.assertRaises(AssertionError):r.sandbox_policy(*x)
        for key,value in [('cgroup_gone',False),('pid1_success',''),('unit','foreign.service')]:
            with self.subTest(row=key):
                x=self.fixture();x[0]['phases']['collect'][key]=value
                with self.assertRaises(AssertionError):r.sandbox_policy(*x)
        x=self.fixture();x[3]['run']['opened'][0]['write_rejected_errno']=13
        with self.assertRaises(AssertionError):r.sandbox_policy(*x)

if __name__=='__main__':unittest.main()
