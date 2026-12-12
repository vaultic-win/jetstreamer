"""Offline source/synthetic checks. No host, payload, native execution or admission."""
import ast
import copy
import hashlib
from pathlib import Path
import runpy
import subprocess
import unittest

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/'render.py'))
P = runpy.run_path(str(HERE/'prepare.py'))
D = runpy.run_path(str(HERE/'placement.py'))


def compiler_fixture():
    unit=D['COMPILER_UNIT']; kit=D['COMPILER']; iid='1'*32
    reference=dict(path=str(kit/'verified-drain.json'),sha256=D['COMPILER_DRAIN_SHA'])
    row=dict(schema=D['COMPILER_SCHEMA'],unit=unit,boot_id='synthetic-boot',invocation=iid,
        tests_passed=True,cgroup_drained=True,mount_drained=True,publication_authorized=False,replay_admitted=False,
        launch=dict(path=str(kit/'launch.json'),sha256='3'*64),admission=dict(path=str(kit/'admission.json'),sha256='4'*64),
        build=dict(path=str(kit/'output/build.json'),sha256='5'*64),source_revision='6'*40,
        pid1_success_cursor='synthetic-cursor',clean_ext4_check='synthetic-clean',
        cargo_artifact_readback=dict(all_declared_files_verified=True),tests={str(i):'pass' for i in range(19)},test_transcripts=list(range(19)))
    launch=dict(admission=row['admission'],owner=dict(InvocationID=iid,AllowedCPUs='20-21',ControlGroup='/system.slice/'+unit,MemoryMax=str(28<<30),MemorySwapMax='0'))
    admission=dict(unit=unit,boot_id=row['boot_id'],cpus=[20,21],schema='foundation-212-91677935-parent-compiler-admission-v1',
        replay_admitted=False,publication_authorized=False,revision=row['source_revision'])
    return reference,row,launch,admission


class Source(unittest.TestCase):
    def test_historical_harness_matches_exact_owner_only_mode_and_original_receipt(self):
        path = P['OLD']/'output/build/native-tests'
        ref = dict(path=str(path), sha256='53536c34806c6424b329907a18f42ed526b2f4cd1d7361cbecc562d89d4e102e')
        result = dict(native_tests=ref)
        P['custody'](path, 0o100700, 0, ref, result)
        changed = dict(ref, sha256='0'*64)
        for values in [(path,0o755,0,ref,result),(path,0o700,1000,ref,result),
                       (path,0o4700,0,ref,result),(path,0o700,0,changed,result),
                       (path,0o700,0,ref,dict(native_tests=changed)),
                       (path.with_name('other'),0o700,0,ref,result)]:
            with self.assertRaises(AssertionError):
                P['custody'](*values)

    @classmethod
    def setUpClass(cls):
        cls.old=R['original']();cls.out=R['render']()

    def test_native_changes_only_new_kit_and_own_unit(self):
        for name in ('main.rs','evidence.rs','kernel_view.rs','reproduction.rs','inputs.py'):
            self.assertEqual(self.out[name],self.old[name],name)
        self.assertEqual(self.out['driver.rs'].replace(str(R['KIT']),str(R['OLD'])).replace(R['UNIT_NEW'],R['UNIT_OLD']),self.old['driver.rs'])
        self.assertEqual(self.out['scan.rs'].replace(R['UNIT_NEW'],R['UNIT_OLD']),self.old['scan.rs'])
        native=''.join(self.out[n] for n in R['R']['NATIVE'])
        for token in ('libc::rename','libc::unlink','fs::remove','fs::copy','File::create'):
            self.assertNotIn(token,native)
        self.assertIn('ORIGINAL_UNITS: [&str; 7]',native)
        self.assertIn('26961723602u64',native)
        self.assertNotIn('unpacked/accounts',self.out['driver.rs'])
        self.assertEqual(hashlib.sha256(self.out['kernel_view.rs'].encode()).hexdigest(),R['R']['KERNEL_SHA'])

    def test_unchanged_actor_checks_and_added_turnover_binding(self):
        actor=self.out['actor.py'].replace("    assert C['runpy'].run_path(str(kit/'placement.py'))['turnover'](C,ad['compiler_release'])==ad['compiler_release']\n",'')
        actor=actor.replace("evidence=dict(compiler_release=ad['compiler_release'],sandbox_role=","evidence=dict(sandbox_role=")
        self.assertEqual(actor,self.old['actor.py'])
        finish=self.out['finish.py'].replace("\n    assert result['compiler_release']==ad['compiler_release']",'').replace("accepted=dict(compiler_release=result['compiler_release'],result=","accepted=dict(result=")
        self.assertEqual(finish,self.old['finish.py'])
        self.assertIn("ad['actor']==C['ref'](__file__)",actor)
        self.assertIn("os.sched_getaffinity(0)==C['CPUS']",actor)
        self.assertIn("'--compiler-release',nargs=2,required=True",self.out['admit.py'])
        self.assertEqual(self.out['admit.py'].count("placement['turnover']("),3)
        self.assertLess(self.out['admit.py'].index("placement['turnover']("),self.out['admit.py'].index("'--active-census-ready-226'"))
        self.assertIn("'RuntimeMaxSec={duration}'",self.out['admit.py'])
        self.assertIn("duration=240 if phase=='build' else 780",self.out['admit.py'])
        self.assertIn("'PrivateNetwork=yes'",self.out['admit.py'])
        self.assertNotIn('CAP_SYS_ADMIN',self.out['admit.py'])

    def test_exact_recipe_and_current_fit(self):
        co={};exec(self.out['common.py'],co)
        self.assertEqual(co['CPUS'],{20,21});self.assertEqual(co['KIT'],R['KIT'])
        self.assertEqual(co['unit']('proof'),R['UNIT_NEW'])
        self.assertEqual(co['TESTS'],R['R']['NATIVE_TESTS'])
        donor=dict(dependency_hashes={str(co['PUBLISHED']/'target/release/deps'/('lib'+n+'-synthetic.rlib')):'s' for n in ('anyhow','libc','serde','serde_json','sha2','tempfile')},compiler=dict(path='/synthetic-rustc',sha256='x'))
        recipe=co['compiler_vectors'](donor)
        self.assertEqual((len(recipe['tests']),len(recipe['commands'])),(19,21))
        self.assertEqual([cmd[2] for cmd in recipe['commands'] if '--ignored' in cmd],list(R['R']['IGNORED']))
        for name in ('fit.py','qualified_release.py'):
            self.assertEqual(self.out[name],(R['PARENT']/name).read_text())
        self.assertIn("fit['registered_controller_227'] is None",self.out['admit.py'])
        self.assertIn("'held_and_auxiliary_ram_bytes' in fit",self.out['admit.py'])
        self.assertIn("fit['cpus']==[20,21] and fit['siblings']==[84,85]",self.out['admit.py'])

    def test_no_stale_controller_projection(self):
        fit=runpy.run_path(str(R['PARENT']/'fit.py'))
        controller='qa-227-checkpoint-98257605-retained-controller-v1.service'
        adapter=dict(CONTROLLER=controller,projected=lambda census:(census,None))
        census=dict(checkpoint_227_controllers=[],owners={'live-strict-227':{'iid':'current'}},capacity={'bytes':12})
        before=copy.deepcopy(census)
        self.assertIs(fit['no_controller'](census,adapter),census);self.assertEqual(census,before)
        for bad in [dict(census,checkpoint_227_controllers=[{}]),dict(census,owners={controller:{}})]:
            with self.assertRaises(AssertionError):fit['no_controller'](bad,adapter)
        with self.assertRaises(AssertionError):
            fit['no_controller'](census,dict(adapter,projected=lambda row:(copy.deepcopy(row),None)))

    def test_compiler_turnover_rejects_foreign_unfinished_or_replaced(self):
        reference,row,launch,admission=compiler_fixture()
        D['compiler_fields'](reference,row,launch,admission,'synthetic-boot')
        for target,key,bad in [(reference,'path','/foreign'),(reference,'sha256','pending'),(row,'schema','foreign'),(row,'unit','foreign'),
            (row,'invocation','0'*32),(row,'boot_id','foreign'),(row,'tests_passed',False),(row,'cgroup_drained',False),(row,'mount_drained',False),
            (row,'publication_authorized',True),(row,'replay_admitted',True),(row,'pid1_success_cursor',''),(row,'clean_ext4_check',''),
            (row,'tests',{}),(row,'test_transcripts',[]),(row['cargo_artifact_readback'],'all_declared_files_verified',False),
            (launch['owner'],'InvocationID','3'*32),(launch['owner'],'AllowedCPUs','32-33'),(launch['owner'],'MemoryMax','0'),
            (launch['owner'],'MemorySwapMax','1'),(launch['owner'],'ControlGroup','foreign'),(admission,'cpus',[32,33]),
            (admission,'revision','foreign'),(admission,'replay_admitted',True)]:
            good=copy.deepcopy(target[key]);target[key]=bad
            with self.subTest(key=key),self.assertRaises(AssertionError):D['compiler_fields'](reference,row,launch,admission,'synthetic-boot')
            target[key]=good

    def test_parse_only_generated_source(self):
        self.assertEqual((sum(n.endswith('.rs') for n in self.out),sum(n.endswith('.py') for n in self.out)),(6,8))
        for name,body in self.out.items():
            if name.endswith('.py'):ast.parse(body,filename=name)
            else:subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=body.encode(),capture_output=True,check=True)
        for name in P['FILES']:
            if name.endswith('.py'):ast.parse((HERE/name).read_text(),filename=name)
        self.assertNotIn('OBSERVATION_FIXTURE',self.out['placement.py'])
        self.assertIn('int(match[1]) == 997',self.out['placement.py'])
        self.assertIn('int(match[1]) >= 998',self.out['placement.py'])


if __name__=='__main__':unittest.main()
