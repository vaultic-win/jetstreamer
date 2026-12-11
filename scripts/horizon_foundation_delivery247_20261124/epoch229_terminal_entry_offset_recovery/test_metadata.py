"""Pure negative tests plus temporary-directory no-replace tests; no live state changes."""
from pathlib import Path
import copy
import json
import os
import runpy
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/'recover.py'))
T = runpy.run_path(str(HERE/'verifier_transition.py'))


class Gates(unittest.TestCase):
    @staticmethod
    def fixture():
        path=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-terminal-entry-offset-collector-preparation-dec11-v1/recovery-evidence.json')
        e=json.loads(path.read_bytes())
        return dict(schema='foundation-229-terminal-entry-offset-recovery-plan-v1',evidence=e,
            producer_invocation=M['IID'],registration_sha256=M['REGISTRATION'],
            failed_terminal=e['failed_terminal'],retained_terminal=str(M['RETAINED']),
            collector_acceptance=dict(path=str(M['BUILD']),sha256=M['BUILD_SHA']),
            native_release=dict(path=str(M['NATIVE']),sha256=M['NATIVE_SHA']),
            publication_authorized=False,full_poh_verified=False)

    def test_real_metadata_plan_and_each_binding_negative(self):
        p=self.fixture();M['evidence_policy'](p)
        for key,value in [('schema','foreign'),('producer_invocation','0'*32),('registration_sha256','0'*64),
                          ('retained_terminal','/foreign'),('collector_acceptance',{}),('native_release',{}),
                          ('publication_authorized',True),('full_poh_verified',True)]:
            bad=copy.deepcopy(p);bad[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):M['evidence_policy'](bad)
        bad=copy.deepcopy(p);bad['evidence']['retained_gate_files'].pop()
        with self.assertRaises(AssertionError):M['evidence_policy'](bad)
        bad=copy.deepcopy(p);bad['evidence']['retained_gate_files'][0]=bad['evidence']['retained_gate_files'][1]
        with self.assertRaises(AssertionError):M['evidence_policy'](bad)

    def test_production_unchanged_rejects_archive_and_gate_identity_and_content(self):
        p=self.fixture()
        rows={r['reference']['path']:r for r in p['evidence']['retained_gate_files']}
        archive=p['evidence']['archive']
        ids={path:copy.deepcopy(row['identity']) for path,row in rows.items()}
        ids[archive['path']]=copy.deepcopy(archive['identity'])
        refs={path:copy.deepcopy(row['reference']) for path,row in rows.items()}
        failed=dict(failure='changed causal signature, fee, status or vote entry',state='failed-needs-repair',
            invocation_id=M['IID'],launch=dict(path=str(M['STATE']/'cadence-registration.json'),sha256=M['REGISTRATION']),
            producer_drained=True,guard_drained=True,publication_authorized=False)
        substitutions=dict(identity=lambda path:ids[str(path)],ref=lambda path:refs[str(path)],bound=lambda binding:failed)
        with patch.dict(M['unchanged'].__globals__,substitutions):
            M['unchanged'](p)
            for path in (archive['path'],str(M['FAILED'])):
                for field in ('device','inode','bytes','uid','gid','mode','nlink','mtime_ns','ctime_ns'):
                    old=ids[path][field];ids[path][field]=old+1
                    with self.subTest(path=path,field=field),self.assertRaises(AssertionError):M['unchanged'](p)
                    ids[path][field]=old
            path=str(M['FAILED']);old=refs[path];refs[path]=dict(path=path,sha256='0'*64)
            with self.assertRaises(AssertionError):M['unchanged'](p)
            refs[path]=old
            for field,value in [('producer_drained',False),('guard_drained',False),('state','checkpoint-verified'),('invocation_id','0'*32)]:
                old=failed[field];failed[field]=value
                with self.subTest(field=field),self.assertRaises(AssertionError):M['unchanged'](p)
                failed[field]=old

    def test_closed_exact_owner_and_unloaded_owner(self):
        row = dict(LoadState='loaded', ActiveState='failed', MainPID='0', ControlPID='0',
                   ControlGroup='', Job='', InvocationID='1'*32)
        M['closed_policy']('unit', row, '1'*32)
        row.update(LoadState='not-found', ActiveState='inactive', InvocationID='')
        M['closed_policy']('unit', row, '1'*32)

    def test_closed_rejects_all_owner_and_activity_drift(self):
        row = dict(LoadState='loaded', ActiveState='inactive', MainPID='0', ControlPID='0',
                   ControlGroup='', Job='', InvocationID='1'*32)
        for key, value in [('LoadState','masked'), ('ActiveState','active'), ('MainPID','1'),
                           ('ControlPID','1'), ('ControlGroup','/other'), ('Job','1'), ('InvocationID','2'*32)]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                M['closed_policy']('unit', dict(row, **{key:value}), '1'*32)

    def test_never_invoked_owner_rejects_foreign_invocation(self):
        row = dict(LoadState='loaded', ActiveState='inactive', MainPID='0', ControlPID='0',
                   ControlGroup='', Job='', InvocationID='1'*32)
        with self.assertRaises(AssertionError):
            M['closed_policy']('unit', row, '')

    def test_no_consumer_prefix_boundary_and_deleted_paths(self):
        targets = ['/exact/root', '/exact/state']
        for p in ['/exact/root', '/exact/root/f', '/exact/state/receipt (deleted)']:
            self.assertTrue(M['consumer_path'](p, targets))
        for p in ['/exact/root-other', '/other/exact/root', '/exact/stately/f']:
            self.assertFalse(M['consumer_path'](p, targets))

    def test_rename_retains_inode_and_bytes_without_copy(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/'old', Path(d)/'retained'
            a.write_bytes(b'original failed receipt\n'); a.chmod(0o400)
            before = M['identity'](a)
            M['rename_noreplace'](a,b)
            after = M['identity'](b)
            self.assertFalse(a.exists())
            self.assertEqual({k:v for k,v in before.items() if k != 'ctime_ns'},
                             {k:v for k,v in after.items() if k != 'ctime_ns'})
            self.assertEqual(b.read_bytes(), b'original failed receipt\n')

    def test_rename_refuses_existing_destination_and_preserves_both(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/'old', Path(d)/'retained'
            a.write_bytes(b'old'); b.write_bytes(b'other')
            before = [M['identity'](p) for p in (a,b)]
            with self.assertRaises(FileExistsError):
                M['rename_noreplace'](a,b)
            self.assertEqual([M['identity'](p) for p in (a,b)],before)

    def test_metadata_symlink_substitution_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'file'; p.write_text('x')
            q=Path(d)/'alias'; q.symlink_to(p)
            with self.assertRaises(AssertionError):
                M['identity'](q)

    def test_publish_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'evidence.json'
            original=M['publish'](p,dict(original=True))
            with self.assertRaises(FileExistsError):
                M['publish'](p,dict(original=False))
            self.assertEqual(M['ref'](p),original)

    def test_verifier_transition_changes_only_qualified_collector(self):
        old=dict(collector={'path':'old','sha256':'1'*64}, native_builds=dict(collector='a',roster='b',fleet='c'),
                 registration='same',producer_release='same',producer_invocation='same',publication_authorized=False)
        new=copy.deepcopy(old); new.update(collector={'path':'new','sha256':'2'*64},collector_correction='real-drain')
        new['native_builds']['collector']='accepted'
        T['release_policy'](old,new,new['collector'],'accepted','real-drain')
        for path,value in [('registration','foreign'),('producer_release','foreign'),('producer_invocation','foreign'),('publication_authorized',True)]:
            bad=copy.deepcopy(new);bad[path]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):
                T['release_policy'](old,bad,new['collector'],'accepted','real-drain')
        for kind in ('roster','fleet'):
            bad=copy.deepcopy(new);bad['native_builds'][kind]='foreign'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                T['release_policy'](old,bad,new['collector'],'accepted','real-drain')

    def test_verifier_transition_rejects_unbound_artifact_build_and_recovery(self):
        old=dict(collector='old',native_builds=dict(collector='a',roster='b'),publication_authorized=False)
        new=dict(collector='new',native_builds=dict(collector='accepted',roster='b'),collector_correction='drain',publication_authorized=False)
        for collector,accepted,recovery in [('foreign','accepted','drain'),('new','foreign','drain'),('new','accepted','foreign')]:
            with self.assertRaises(AssertionError):T['release_policy'](old,new,collector,accepted,recovery)


if __name__ == '__main__':
    unittest.main()
