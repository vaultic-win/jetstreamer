"""Pure production predicates against genuine metadata; no donor_binding or payload reads."""
import copy,hashlib,json,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
CONTRACT=M['DONOR_CONTRACT']
def metadata(reference):
    p=Path(reference['path']);data=p.read_bytes()
    assert hashlib.sha256(data).hexdigest()==reference['sha256']
    return json.loads(data)
class RecoveryDonor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual=metadata(CONTRACT['donor'])
        r=cls.actual['validator_recovery']
        cls.actual_plan=metadata(r['plan']);cls.actual_roster=metadata(r['original_binding']);cls.actual_failure=metadata(r['failed_validator_evidence'])
        cls.actual_launch=metadata(cls.actual['launch']);cls.actual_admission=metadata(cls.actual['admission']);cls.actual_build=metadata(cls.actual['build'])
    def setUp(self):
        self.d=copy.deepcopy(self.actual);self.plan=copy.deepcopy(self.actual_plan);self.roster=copy.deepcopy(self.actual_roster);self.failure=copy.deepcopy(self.actual_failure)
    def check(self):M['donor_recovery_fields'](self.d,self.plan,self.roster,self.failure)
    def rejects(self):
        with self.assertRaises((AssertionError,KeyError,TypeError)):self.check()
    def test_genuine_recovered_parent_preserves_all_existing_donor_and_test_gates(self):
        self.check();M['donor_fields'](self.d,self.actual_launch,self.actual_admission,self.actual_build)
        for name,reference in self.actual_build['test_runs'].items():M['donor_test_run_fields'](name,metadata(reference),self.actual_build)
        self.assertEqual(len(self.actual_build['test_runs']),12)
    def test_foreign_donor_reference_rejected_before_any_read(self):
        g=M['donor_binding'].__globals__
        def forbidden(*args):raise RuntimeError('must reject before reading any donor')
        with patch.dict(g,bound=forbidden):
            for field,value in [('path','/foreign/drain.json'),('sha256','0'*64)]:
                with self.subTest(field=field),self.assertRaises(AssertionError):M['donor_binding'](CONTRACT['donor']|{field:value})
    def test_foreign_missing_or_relabelled_recovery_refs_rejected(self):
        for key in ('plan','original_binding','original_validator','original_watch_helper','failed_validator_evidence','replacement_validator','replacement_watch_helper'):
            for field,value in [('path','/foreign'),('sha256','0'*64)]:
                self.setUp();self.d['validator_recovery'][key][field]=value
                with self.subTest(key=key,field=field):self.rejects()
            self.setUp();del self.d['validator_recovery'][key];self.rejects()
        for key in ('independent_verifier','source_watch_helper','validator_recovery','native_symbolic_head_custody'):
            self.setUp();del self.d[key]
            with self.subTest(missing=key):self.rejects()
    def test_recovery_flags_and_original_membership_cannot_be_changed(self):
        for key in ('original_controls_unchanged','compiler_rerun'):
            self.setUp();self.d['validator_recovery'][key]=not self.d['validator_recovery'][key];self.rejects()
        for key in ('verify-drain.py','source_watches.py'):
            self.setUp();self.roster['controls'][key]=self.d['independent_verifier'];self.rejects()
    def test_plan_must_bind_exact_receipt_build_revision_invocation_and_refs(self):
        for key in ('schema','build','compiled_revision','compiler_invocation','original_binding','original_validator','original_watch_helper','replacement_validator','replacement_watch_helper','failed_validator_evidence'):
            self.setUp();self.plan[key]='foreign'
            with self.subTest(key=key):self.rejects()
        for key in ('build','source_revision','invocation'):
            self.setUp();self.d[key]='foreign';self.rejects()
    def test_all_symbolic_custody_fields_are_required_and_exact(self):
        for key in ('root','revision','gitdir','common_dir','symbolic_ref','head','commondir','backpointer','target'):
            self.setUp();self.d['native_symbolic_head_custody'][key]='foreign'
            with self.subTest(key=key):self.rejects()
            self.setUp();del self.d['native_symbolic_head_custody'][key];self.rejects()
        for key in ('head','commondir','backpointer','target'):
            for field in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):
                self.setUp();self.d['native_symbolic_head_custody'][key]['identity'][field]+=1
                with self.subTest(key=key,identity=field):self.rejects()
    def test_raw_watches_pointer_and_each_plan_metadata_entry_required(self):
        for key in ('native_git_watches','native_git_watch_identities','native_worktree_git_pointer'):
            self.setUp();self.d[key]={}
            with self.subTest(key=key):self.rejects()
        for index in range(6):
            self.setUp();self.plan['checkout_metadata'].pop(index)
            with self.subTest(index=index):self.rejects()
        self.setUp();self.plan['checkout_metadata'][0]=self.plan['checkout_metadata'][1];self.rejects()
    def test_preserved_failure_must_match_original_actual_attempt(self):
        for key in ('build','invocation','source_revision','validator','source_watch','compiler_succeeded','independent_qualification_accepted','raw_head_ref','index'):
            self.setUp();self.failure[key]='foreign'
            with self.subTest(key=key):self.rejects()
    def test_operational_metadata_binding_rechecks_every_file_and_git_snapshot(self):
        # Simulate only filesystem reads; exercise the production binding's call graph.
        # The real donor_binding (which hashes the parent and queries PID1) is never called.
        g=M['donor_recovery_binding'].__globals__;r=self.d['validator_recovery'];called=[]
        documents={r['plan']['path']:self.plan,r['original_binding']['path']:self.roster,r['failed_validator_evidence']['path']:self.failure}
        def bound(reference):return documents[reference['path']]
        def file(reference):called.append(reference);return Path(reference['path'])
        rows={row['reference']['path']:row for row in self.plan['checkout_metadata']}
        def snapshot(path):
            row=rows[str(path)];return b'',row['reference'],row['identity']
        symbolic_calls=[]
        def symbolic(root,gitdir,revision,body,reference,identity,head):
            symbolic_calls.append((root,gitdir,revision));assert head==self.plan['symbolic_head'];return head
        class Loader:
            @staticmethod
            def run_path(path):
                self.assertEqual(path,self.d['source_watch_helper']['path']);return dict(snapshot=snapshot,symbolic_head=symbolic)
        with patch.dict(g,bound=bound,file=file,runpy=Loader):M['donor_recovery_binding'](self.d)
        self.assertEqual(symbolic_calls,[(Path(self.plan['symbolic_head']['root']),Path(self.plan['symbolic_head']['gitdir']),self.d['source_revision'])])
        for reference in self.roster['controls'].values():self.assertIn(reference,called)
        for key in ('original_validator','original_watch_helper','replacement_validator','replacement_watch_helper'):self.assertIn(r[key],called)
        def changed(path):
            body,reference,identity=snapshot(path);return body,reference,identity|{'st_ino':identity['st_ino']+1}
        class ChangedLoader:
            @staticmethod
            def run_path(path):return dict(snapshot=changed,symbolic_head=symbolic)
        with patch.dict(g,bound=bound,file=file,runpy=ChangedLoader),self.assertRaises(AssertionError):M['donor_recovery_binding'](self.d)

if __name__=='__main__':unittest.main()
