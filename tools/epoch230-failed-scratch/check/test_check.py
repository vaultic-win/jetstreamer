"""Source and immutable-control tests only. No read of original replay data or live state."""
import ast
import runpy
import subprocess
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
C,A=P['C'],P['A']

class TestCheckedGeneration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest,cls.paths,cls.out=P['donor_sources']()
        cls.dry=A['prior'](C)['dry_review']

    def test_actual_four_shards_and_real_owner_basis(self):
        scopes=self.dry['classification_results']
        self.assertEqual(sorted(scopes),['0','1','2','3'])
        self.assertEqual(sum(s['candidate_files'] for s in scopes.values()),423253)
        self.assertEqual(sum(s['leaf_allocated_bytes'] for s in scopes.values()),198044381184)
        staging=self.dry['independent_staging']
        stage=C['bound'](staging);refs=stage['inventory']['native_owner_guard_auxiliary_and_retained_mounts']['sources']
        owner=next(v['source_census'] for ref in refs if 'source_census' in (v:=C['bound'](ref)))
        A['reviewed_owner'](C,staging,owner)
        with self.assertRaises(AssertionError):
            A['reviewed_owner'](C,staging,self.dry['census'])

    def test_compiler_vectors_and_sealed_source_closure(self):
        recipe=P['compiler_recipe'](self.out,self.manifest)
        self.assertEqual(len(recipe['tests']),19)
        for name,body in self.out.items():
            with self.subTest(name=name):
                if name.endswith('.py'):
                    ast.parse(body);continue
                subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],
                               input=body.encode(),capture_output=True,check=True)
        for name in ('src/consumers.rs','src/retire.rs'):
            self.assertIn('tools/epoch230-failed-scratch/'+name,self.paths)
        self.assertEqual(self.out['evidence.rs'],(A['OLD']/'evidence.rs').read_text())

    def test_only_check_cli_and_two_explicit_metadata_writes(self):
        for n in ('checked.rs','driver.rs','main.rs'):
            for command in ('libc::renameat','libc::unlink','mod retire;', 'libc::mkdirat','fn apply(', 'fn quarantine('):
                self.assertNotIn(command,self.out[n])
        d=self.out['driver.rs']
        self.assertIn('args[0] == "check"',d)
        self.assertIn('control/check/check-plan.json',d)
        self.assertIn('let _cycle = lock(CYCLE)?;',d)
        self.assertIn('let _local = lock(LOCAL)?;',d)
        self.assertEqual(d.count('evidence::retained()?;'),1)
        self.assertEqual(d.count('checked_classification(i,'),2)
        self.assertLess(d.index('scan::gates(ids,'),d.index('pending.persist('))
        self.assertIn('s.put("ledger.json", &bytes)?;',self.out['checked.rs'])
        self.assertIn('s.json(&check_name, &result)?;',self.out['checked.rs'])
        self.assertIn('scope-{i}-{check_name}',self.out['checked.rs'])
        self.assertIn('authority(plan, *i,',self.out['checked.rs'])
        self.assertIn('fn operator_review(',self.out['checked.rs'])
        self.assertEqual(self.out['checked.rs'].count('libc::linkat('),1)

    def test_budget_roles_paths_and_receipt_compatibility(self):
        env={};exec(self.out['common.py'],env)
        self.assertEqual((env['PHASES'],env['CPUS'],env['RAM'],env['DISK']),(('build','check'),{32,33},2<<30,512<<20))
        a=self.out['admit.py']
        for marker in ("else 780",'time.time()+duration+90',"fit['siblings']==[96,97]",'ProtectSystem=strict','ProtectHome=read-only',
                       "writable+' '+'"+str(A['OUT'])+"'",'CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','--check-authorities'):
            self.assertIn(marker,a)
        actor=self.out['actor.py'];self.assertIn("cwd=directory",actor)
        self.assertIn("row=capture([str(artifact),'check',plan['path'],plan['sha256']]",actor)
        self.assertIn('verify_ledger(&l,',self.out['driver.rs'])
        self.assertIn('stamp == Stamp::of(&pinned)?',self.out['checked.rs'])
        for k in ('ledger_device','ledger_inode','ledger_bytes','ledger_mtime_ns','ledger_ctime_ns','check_review'):
            self.assertIn(k,self.out['checked.rs']);self.assertIn(k,self.out['finish.py'])

    def test_authority_fields_reject_mutations(self):
        now=1800000000
        ledger=self.dry['classification_results']['0']['ledger_sha256']
        stage=self.dry['independent_staging'];roster={'path':'fixture','sha256':'a'*64};exe='b'*64;boot=self.dry['boot_id']
        r=dict(schema='foundation-230-original-failed-scratch-review-v1',scope='accounts-state/0',run_root=A['RUN'],
               original_iid=A['IID'],run_inode=57709206,work_inode=57709242,target_inode=A['TARGETS'][0],boot_id=boot,
               scope_ledger_sha256=ledger,qualified_binary_sha256=exe,recorded_unix_seconds=now-10,
               check_only=True,disposition_authorized=False,publication_authorized=False,reproduction_review=A['DRY'],
               accepted_owner_roster=roster,staged_launch_review=stage,**dict.fromkeys(A['FLAGS'],True))
        def validate(value):A['facts'](value,0,boot,exe,stage,roster,ledger,now)
        validate(r)
        bad=dict(original_iid='wrong',boot_id='wrong',target_inode=0,scope='unpacked/accounts',scope_ledger_sha256='bad',
                 qualified_binary_sha256='bad',recorded_unix_seconds=now-1800,disposition_authorized=True,publication_authorized=True,
                 checked_review_sha256='h',retirement_authorized_ledger_sha256=ledger,check_only=False,
                 accepted_owner_roster=A['DRY'],staged_launch_review=A['DRY'],reproduction_review=stage,**dict.fromkeys(A['FLAGS'],False))
        for key,invalid in bad.items():
            with self.subTest(key=key),self.assertRaises(AssertionError):
                validate(dict(r,**{key:invalid}))
        with self.assertRaises(AssertionError):validate(dict(r,recorded_unix_seconds=now+1))

if __name__=='__main__':
    unittest.main()
