"""Source-only production controls checks; no unit, fit, network or payload actions."""
from pathlib import Path
import ast,copy,hashlib,runpy,types,unittest
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
LAUNCH=runpy.run_path(str(HERE/'launch.py'))
RENDER=runpy.run_path(str(HERE/'render_profile.py'))
DEPLOY=runpy.run_path(str(HERE/'prepare_deployment.py'))
VERIFY=runpy.run_path(str(HERE/'prepare_verification.py'))
DISPATCH=runpy.run_path(str(HERE/'seal_dispatch.py'))


def startup_namespace():
    source=ast.parse((HERE/'disk_startup.py').read_bytes())
    blocked={'native','record','disk_layout','mount_namespace','worker_exec_probe'}
    source.body=[n for n in source.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or isinstance(n,ast.Assign) and not any(isinstance(t,ast.Name) and t.id in blocked for t in n.targets)]
    space={'__file__':str(HERE/'disk_startup.py')}
    exec(compile(source,'static-startup','exec'),space)
    return space

class Controls(unittest.TestCase):
    def test_actual_metadata_hashes_bind_deployment_launcher_and_startup(self):
        self.assertEqual(DEPLOY['EXPECTED_METADATA']['profile.json'],LAUNCH['PROFILE']['sha256'])
        self.assertEqual(DEPLOY['EXPECTED_METADATA']['preflight.json'],LAUNCH['PREFLIGHT']['sha256'])
        start=startup_namespace()
        self.assertEqual(start['PROFILE_SHA'],LAUNCH['PROFILE']['sha256'])
        self.assertEqual(LAUNCH['STARTUP']['sha256'],hashlib.sha256((HERE/'disk_startup.py').read_bytes()).hexdigest())
        self.assertEqual(start['ROOT'],LAUNCH['ROOT'])
        self.assertTrue(str(start['ROOT']).endswith('115155416-retained-v2'))
        native=(TREE/'tools/singleton211-launch/src/native262/foundation_roster/retained266_115155416.rs').read_text()
        fleet=(TREE/'jetstreamer-r2/src/fleet/focused_foundation.rs').read_text()
        collector=(TREE/'tools/horizon266-overlap-compare/src/terminal/hourly266_115155416.rs').read_text()
        for sha in DEPLOY['EXPECTED_METADATA'].values():self.assertEqual(len(sha),64)
        for text in (native,fleet,collector):self.assertIn(LAUNCH['PROFILE']['sha256'],text)
        for text in (native,fleet):self.assertIn(LAUNCH['PREFLIGHT']['sha256'],text)

    def test_guarded_startup_scope_and_negative_mutations(self):
        m=startup_namespace();unit=m['UNIT'];root=m['ROOT']
        profile=dict(schema='foundation-epoch266-115155416-retained-disk-runtime-profile-v1',unit=unit,run_root=str(root),node=dict(path=str(m['NODE']),sha256='a'*64),slots=[115133734,115155416],argv=[str(m['NODE'])],tmpfs_bytes=0,disk_bytes_whole_tree=192<<30,publication_authorized=False)
        m['native']=types.SimpleNamespace(read_document=lambda path,uid:(dict(path=str(m['PROFILE']),sha256=m['PROFILE_SHA']),profile,b''))
        p=dict(schema='foundation-epoch266-115155416-retained-disk-startup-v1',unit=unit,profile=dict(path=str(m['PROFILE']),sha256=m['PROFILE_SHA']),run_root=str(root),node_sha256='a'*64,argv=profile['argv'],guard_plan_path=str(m['STATE']/'guard-plan.json'),release_root=str(m['STATE']/'startup'),guard=dict(path=m['GUARD'],sha256=m['GUARD_SHA']),maximum_root_physical_bytes=192<<30,minimum_free_bytes=1)
        m['scope'](p)
        for field,value in [('unit',LAUNCH['PREDECESSOR_UNIT']),('profile',LAUNCH['PREFLIGHT']),('minimum_free_bytes',0),('maximum_root_physical_bytes',191<<30),('argv',['/foreign']),('node_sha256','b'*64),('run_root','/foreign')]:
            changed=copy.deepcopy(p);changed[field]=value
            with self.assertRaises(AssertionError):m['scope'](changed)

    def test_assets_include_byte_identical_qualified_mount_helper(self):
        runtime,assets=DEPLOY['deployment_rows'](Path('/synthetic/profile'),lambda path:path)
        asset={name:(source,mode) for name,source,mode in assets}
        self.assertEqual(asset['mount_namespace.py'],(HERE.parent/'epoch266_115155416_namespace_v2/mount_namespace.py',0o444))
        self.assertEqual(asset['disk_startup.py'],(HERE/'disk_startup.py',0o555))
        self.assertEqual(len(asset),len(assets))
        self.assertEqual({n for n,_,_ in runtime},set(DEPLOY['EXPECTED_METADATA'])|{'launch.py','render_profile.py','prepare_verification.py','account_controller.py'})

    def test_full_and_strict_selector_transcripts_cannot_be_missing_or_ignored(self):
        for role,selectors in DISPATCH['REQUIRED_TESTS'].items():
            lines=['test '+s+' ... ok' for s in selectors]
            DISPATCH['require_tests'](role,dict(test_output='\n'.join(lines)))
            for i in range(len(lines)):
                with self.assertRaises(AssertionError):DISPATCH['require_tests'](role,dict(test_output='\n'.join(lines[:i]+lines[i+1:])))
                changed=list(lines);changed[i]=changed[i].replace(' ... ok',' ... ignored')
                with self.assertRaises(AssertionError):DISPATCH['require_tests'](role,dict(test_output='\n'.join(changed)))

    def test_automatic_verifier_units_are_bounded_and_digest_bound(self):
        units=VERIFY['render']('a'*64)
        self.assertEqual(set(units),{LAUNCH['VERIFIER'],LAUNCH['VERIFIER_COLLECT']})
        for text in units.values():
            for required in ('MemorySwapMax=0','AllowedCPUs=63','RuntimeMaxSec=180','Restart=no'):
                self.assertIn(required,text)
        self.assertIn(' dispatch '+'a'*64,units[LAUNCH['VERIFIER']])
        with self.assertRaises(ValueError):VERIFY['render']('0'*63)
        native=(TREE/'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs').read_text()
        self.assertIn('epoch266_115155416_retained/verify_private.py',native)
        self.assertIn(LAUNCH['VERIFIER'],native)
        self.assertIn(LAUNCH['VERIFIER_COLLECT'],native)
        actor=(HERE/'verify_private.py').read_text()
        self.assertIn('compare-retained266-115155416-strict-overlap',actor)
        self.assertIn('strict_overlap_verified=True,overlap_positions=16747',actor)
        self.assertIn('positions=21683,blocks=17200,skipped_slots=4483',actor)

    def test_guarded_execution_requires_root_acceptance_before_node_exec(self):
        tree=ast.parse((HERE/'disk_startup.py').read_bytes())
        run=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run')
        source=ast.unparse(run)
        calls=['worker_exec_probe.execute(',"record(proof_path, proof)","native.read_document(approval_path, 0)",'os.execv(executable, command)']
        offsets=[source.index(c) for c in calls]
        self.assertEqual(offsets,sorted(offsets))
        launch=(HERE/'launch.py').read_text()
        self.assertIn("ref(execution['copy']['path'],False)",launch)
        self.assertLess(launch.index("validate_receipt(execution"),launch.index("publish_sample(startup_root/'worker-execution-approved.json'"))
        self.assertIn("held['verified_ready']=publish",launch)
        self.assertIn("held['verified_remount']=publish",launch)

    def test_mount_scope_preserves_all_six_without_payload_copy(self):
        m=startup_namespace();rows=[dict(kind=str(i),destination='/held/'+str(i)) for i in range(6)]
        profile=dict(readonly_bindings=rows,run_root=str(m['ROOT']))
        p=dict(host_mount_namespace=dict(device=4,inode=8),boot_id='synthetic-only')
        before=copy.deepcopy(profile);scope=m['mount_scope'](p,profile)
        self.assertEqual(profile,before)
        self.assertEqual(scope['profile']['readonly_bindings'],rows[:5])
        self.assertEqual(scope['profile']['worker_binding'],rows[5])
        self.assertEqual(scope['host_mount_namespace'],p['host_mount_namespace'])

if __name__=='__main__':unittest.main()
