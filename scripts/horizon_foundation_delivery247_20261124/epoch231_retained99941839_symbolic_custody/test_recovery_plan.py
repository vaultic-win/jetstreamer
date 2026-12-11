"""Recovery-plan gates only; never execute the artifact validator or read its image."""
import copy,hashlib,os,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'verify-drain.py'))
class Recovery(unittest.TestCase):
    def setUp(self):
        self.g=M['recovery_plan'].__globals__;self.v=M['VERIFIER'];self.c=M['CONTROLS'];self.k=M['KIT']
        self.rev='65f91139ce849329d3c931431378c6dd073f5289';self.iid='bb23c056115c44d1be0167e4d3db6aa5'
        root=Path('/home/ubuntu/.jetstreamer-private/foundation231-parent-single-harness-dec11');common=Path('/home/ubuntu/workspace/jetstreamer/.git');gd=common/'worktrees/foundation231-parent-single-harness-dec11'
        def ref(path,sha='a'*64):return {'path':str(path),'sha256':sha}
        def snap(path):return {'reference':ref(path),'identity':dict(st_dev=1,st_ino=2,st_size=3,st_mtime_ns=4,st_ctime_ns=5)}
        head=dict(root=str(root),revision=self.rev,gitdir=str(gd),common_dir=str(common),symbolic_ref='refs/heads/foundation231-parent-single-harness-dec11',head=snap(gd/'HEAD'),commondir=snap(gd/'commondir'),backpointer=snap(gd/'gitdir'),target=snap(common/'refs/heads/foundation231-parent-single-harness-dec11'))
        self.plan=dict(schema='foundation-231-symbolic-head-custody-recovery-v1',original_binding=ref(self.c/'roster-binding.json',M['ORIGINAL_BINDING_SHA']),original_validator=ref(self.c/'verify-drain.py',M['ORIGINAL_VALIDATOR_SHA']),original_watch_helper=ref(self.c/'source_watches.py',M['ORIGINAL_WATCH_HELPER_SHA']),replacement_validator=ref(self.v/'verify-drain.py'),replacement_watch_helper=ref(self.v/'source_watches.py'),build=ref(self.k/'output/build.json','4e4822f66a36c80bf98c9eac4487ef37e0a868f4c768875c5e778f68f407c9c7'),compiled_revision=self.rev,compiler_invocation=self.iid,symbolic_head=head,checkout_metadata=[snap(root/'.git'),snap(gd/'index')]+[head[key] for key in ('head','commondir','backpointer','target')],failed_validator_evidence=ref('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-parent-symbolic-head-dec11-v1/capture.json','6a30a99c900b54c81f4c2a83b31ade74ec8df10f56428b1e94535415a63690ec'))
        self.binding={'controls':{'verify-drain.py':self.plan['original_validator'],'source_watches.py':self.plan['original_watch_helper']}}
        self.failure=dict(build=self.plan['build'],invocation=self.iid,source_revision=self.rev,validator=self.plan['original_validator'],source_watch=self.plan['original_watch_helper'],compiler_succeeded=True,independent_qualification_accepted=False,raw_head_ref=head['head']['reference'],index=self.plan['checkout_metadata'][1]['reference'])
        self.refs={r['path']:r for r in [*self.binding['controls'].values(),self.plan['original_binding'],self.plan['replacement_validator'],self.plan['replacement_watch_helper'],self.plan['build'],self.plan['failed_validator_evidence'],ref(self.v/'recovery-plan.json','b'*64)]}
    def checked(self,ref):
        assert self.refs[ref['path']]==ref
        return Path(ref['path'])
    def read(self,path):
        return {str(self.v/'recovery-plan.json'):self.plan,str(self.c/'roster-binding.json'):self.binding,self.plan['failed_validator_evidence']['path']:self.failure}[str(path)]
    def validate(self):
        with patch.dict(self.g,checked_reference=self.checked,read=self.read,ref=lambda p:self.refs[str(p)],__file__=str(self.v/'verify-drain.py')):
            return M['recovery_plan']('b'*64)
    def test_positive_separately_binds_old_and_new_validators(self):
        reference,plan=self.validate();self.assertEqual(reference,self.refs[str(self.v/'recovery-plan.json')]);self.assertEqual(plan,self.plan)
    def test_foreign_original_or_replacement_reference_rejected(self):
        for key in ('original_binding','original_validator','original_watch_helper','replacement_validator','replacement_watch_helper','build','failed_validator_evidence'):
            for field,value in [('path','/foreign'),('sha256','c'*64)]:
                original=copy.deepcopy(self.plan);self.plan[key][field]=value
                with self.subTest(key=key,field=field),self.assertRaises((AssertionError,KeyError)):self.validate()
                self.plan=original
    def test_original_roster_membership_cannot_be_reassigned(self):
        for key in ('verify-drain.py','source_watches.py'):
            original=copy.deepcopy(self.binding);self.binding['controls'][key]=self.plan['replacement_validator']
            with self.subTest(key=key),self.assertRaises(AssertionError):self.validate()
            self.binding=original
    def test_exact_revision_invocation_and_symbolic_scope_required(self):
        for key in ('compiled_revision','compiler_invocation','schema'):
            original=copy.deepcopy(self.plan);self.plan[key]='foreign'
            with self.subTest(key=key),self.assertRaises(AssertionError):self.validate()
            self.plan=original
        for key in ('root','revision','gitdir','common_dir','symbolic_ref'):
            original=copy.deepcopy(self.plan);self.plan['symbolic_head'][key]='foreign'
            with self.subTest(key=key),self.assertRaises(AssertionError):self.validate()
            self.plan=original
    def test_checkout_metadata_is_complete_unique_and_bound_to_symbolic_scope(self):
        original=copy.deepcopy(self.plan)
        for index in range(6):
            self.plan=copy.deepcopy(original);self.plan['checkout_metadata'].pop(index)
            with self.subTest(index=index),self.assertRaises(AssertionError):self.validate()
        self.plan=copy.deepcopy(original);self.plan['checkout_metadata'][0]=self.plan['checkout_metadata'][1]
        with self.assertRaises(AssertionError):self.validate()
        self.plan=copy.deepcopy(original);self.plan['checkout_metadata'][2]=copy.deepcopy(self.plan['checkout_metadata'][2]);self.plan['checkout_metadata'][2]['identity']['st_ino']+=1
        with self.assertRaises(AssertionError):self.validate()
    def test_preserved_failure_must_match_actual_build_and_metadata(self):
        for key in ('build','invocation','source_revision','validator','source_watch','compiler_succeeded','independent_qualification_accepted','raw_head_ref','index'):
            original=copy.deepcopy(self.failure);self.failure[key]='foreign'
            with self.subTest(key=key),self.assertRaises(AssertionError):self.validate()
            self.failure=original
    def test_production_snapshot_gate_rejects_each_identity_and_content_drift(self):
        rows=self.plan['checkout_metadata'];lookup={r['reference']['path']:r for r in rows}
        def snapshot(path):
            row=lookup[str(path)];return b'',row['reference'],row['identity']
        M['check_checkout_metadata'](self.plan,{'snapshot':snapshot})
        for index in range(6):
            for field in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','sha256'):
                def changed(path):
                    _,reference,identity=snapshot(path)
                    if str(path)==rows[index]['reference']['path']:
                        if field=='sha256':reference=reference|{'sha256':'c'*64}
                        else:identity=identity|{field:identity[field]+1}
                    return b'',reference,identity
                with self.subTest(index=index,field=field),self.assertRaises(AssertionError):M['check_checkout_metadata'](self.plan,{'snapshot':changed})
    def test_actual_checked_reference_requires_immutable_canonical_bytes(self):
        self.assertEqual(os.geteuid(),0,'run metadata tests as the root reader')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'metadata';path.write_bytes(b'metadata');path.chmod(0o400)
            reference={'path':str(path),'sha256':hashlib.sha256(b'metadata').hexdigest()}
            self.assertEqual(M['checked_reference'](reference),path)
            with self.assertRaises(AssertionError):M['checked_reference'](reference|{'sha256':'0'*64})
            path.chmod(0o600)
            with self.assertRaises(AssertionError):M['checked_reference'](reference)
            path.chmod(0o400);link=Path(tmp)/'link';link.symlink_to(path)
            with self.assertRaises(AssertionError):M['checked_reference'](reference|{'path':str(link)})

if __name__=='__main__':unittest.main()
