"""Offline regression against actual retained metadata and private source bytes."""
import ast,copy,json,re,runpy,subprocess,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
F=R['F']

class StartupRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recovery=F['verify']()
        cls.base={n:R['git']('show',R['MEMORY']+':'+n).decode() for n in R['A']['SLICES']}
        cls.output=R['compose'](R['MEMORY'],cls.base,cls.recovery)
        cls.manifest=json.loads(cls.output[R['MANIFEST']])

    def test_actual_failure_is_inert_and_old_verification_unchanged(self):
        self.assertFalse(self.recovery['original_replay_started'])
        self.assertTrue(self.recovery['old_state_preserved'])
        self.assertEqual(self.recovery['unused_verification_installation'],F['INSTALL'])
        self.assertEqual(self.recovery['unused_verification_scope'],F['SCOPE'])

    def test_failure_rejects_released_active_foreign_or_changed_evidence(self):
        original=F['bound'](F['FAILURE'])
        for key in ('guard_release','worker_started','replay_started','production_admitted','publication_authorized','producer_drained','guard_drained'):
            value=copy.deepcopy(original);value[key]=not value[key]
            with self.subTest(key=key),self.assertRaises(AssertionError):F['validate'](value,F['bound'])
        value=copy.deepcopy(original);value['invocation']='0'*32
        with self.assertRaises(AssertionError):F['validate'](value,F['bound'])
        value=copy.deepcopy(original);next(iter(value['manager'].values()))['ActiveState']='active'
        with self.assertRaises(AssertionError):F['validate'](value,F['bound'])

    def test_all_nine_rust_units_parse_without_compilation(self):
        count=0
        for name,text in self.output.items():
            if name.endswith('.rs'):
                proc=subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=text,text=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                self.assertEqual(proc.returncode,0,(name,proc.stderr));count+=1
        self.assertEqual(count,9)

    def test_additions_preserve_all_seven_original_sources(self):
        self.assertEqual(self.manifest['modified'],{n:R['sha'](s) for n,s in self.base.items()})
        self.assertEqual(len(self.base),7)
        # compose independently inverse-removes each inserted byte range.
        self.assertEqual(self.output,R['compose'](R['MEMORY'],self.base,self.recovery))
        self.assertEqual(self.manifest['preserved_v2_failure'],F['FAILURE'])
        self.assertFalse(self.manifest['builds_performed'] or self.manifest['production_admitted'])

    def test_new_runtime_paths_preserve_old_payload_and_fixture_identities(self):
        old=json.loads((R['OLD']/'prepared/profile.json').read_text())
        new=json.loads(self.output[R['OP']+'prepared/profile.json'])
        self.assertNotEqual(old['unit'],new['unit']);self.assertNotEqual(old['run_root'],new['run_root'])
        for key in ('source','bootstrap_custody','node','worker','guard','bootstrap_bank_witness','exact_disk_namespace_fixture','copied_worker_eof_drain','retry_after','producer_ram_bytes'):
            self.assertEqual(old[key],new[key],key)
        for before,after in zip(old['readonly_bindings'],new['readonly_bindings'],strict=True):
            self.assertEqual({k:v for k,v in before.items() if k!='destination'},{k:v for k,v in after.items() if k!='destination'})
            self.assertEqual(after['destination'],R['move'](before['destination']))
        self.assertEqual(new['producer_ram_bytes']+(3<<30)+(512<<20),(147<<30)+(512<<20))
        old_pre=json.loads((R['OLD']/'prepared/preflight.json').read_text())
        new_pre=json.loads(self.output[R['OP']+'prepared/preflight.json'])
        for key in ('fixture_inputs','fixture_scope','fixture_slot_ranges','qualified_namespace_stdout','exact_disk_namespace_fixture','fixture_pid1_drain','copied_worker_eof_drain'):
            self.assertEqual(new_pre[key],old_pre[key],key)

    def test_full_generated_properties_cover_actual_checkpoint_names(self):
        profile=json.loads(self.output[R['OP']+'prepared/profile.json'])
        text=self.output[R['OP']+'launch.py'];tree=ast.parse(text)
        start=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='start')
        assignments=[n for n in start.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('properties','settings') for t in n.targets)]
        self.assertEqual(len(assignments),2)
        class FakeRunpy:
            @staticmethod
            def run_path(path):
                self.assertEqual(path,str(R['STATE']/'mount_policy.py'));return R['M']
        scope=dict(profile=profile,ROOT=R['ROOT'],STATE=R['STATE'],runpy=FakeRunpy)
        exec(compile(ast.Module(body=assignments,type_ignores=[]),'properties','exec'),scope)
        observed=R['M']['validate'](profile,scope['settings'])
        names=profile['checkpoint_names']['path']
        self.assertIn(names+':'+names,observed['BindReadOnlyPaths'].split())
        self.assertIn(names,observed['NoExecPaths'].split())
        self.assertNotIn('ReadWritePaths='+str(R['STATE']),scope['settings'])

    def test_new_current_source_mapping_retains_older_live_supplements(self):
        text=self.output[R['OP']+'source_gate.py'];scope={}
        exec(compile(text,'source_gate.py','exec'),scope)
        self.assertEqual(len(scope['SUPPLEMENTS']),8)
        self.assertTrue(all(v.endswith('_startup264_v3.rs') for v in scope['SUPPLEMENTS'].values()))
        self.assertNotIn('_retained230_99698428.rs',text)
        digest=R['sha'](text)
        for name in ('launch.py','seal_dispatch.py','verify_private.py'):self.assertIn(digest,self.output[R['OP']+name])
        restore=runpy.run_path(str(HERE/'restore.py'))
        def read(rev,name):
            if name.endswith(('_retained230_99698428.rs','_joint_memory_v1011.rs')):return ('retained '+name).encode()
            return (rev+':'+name).encode()
        out,ledger=restore['plan']('1'*40,read)
        self.assertEqual(len(out),16);self.assertEqual(len(ledger),8)
        self.assertFalse(any(name.endswith('_retained230_99698428.rs') for name in out))

    def test_compiled_verifier_pins_the_generated_gate(self):
        gate=self.output[R['OP']+'source_gate.py'];digest=R['sha'](gate)
        actor=self.output[R['OP']+'verify_private.py']
        body=ast.parse(actor)
        method=next(n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='source_gate')
        pins=[n.value for n in ast.walk(method) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value)==64]
        self.assertEqual(pins,[digest])
        self.assertNotIn(R['A']['SOURCE_GATE_SHA'],actor)

    def test_current_source_mapping_checks_actual_restored_new_and_old_bytes(self):
        gate={};exec(self.output[R['OP']+'source_gate.py'],gate)
        baseline=R['A']['G'].BASE
        for path in gate['CANONICAL']:
            self.assertEqual(R['git']('show',R['PUBLISHED']+':'+path),R['git']('show',baseline+':'+path))

    def test_sealed_inert_failure_retains_the_exact_original(self):
        sealed=Path('/var/lib/jetstreamer/horizon264-114149276-startup-v2-drain-evidence-v1/failed-264-startup-v2.json')
        original=Path(F['FAILURE']['path'])
        self.assertEqual(R['sha'](sealed.read_bytes()),F['FAILURE']['sha256'])
        self.assertEqual(sealed.read_bytes(),original.read_bytes())
        self.assertEqual(original.stat().st_mode&0o777,0o400)
        self.assertEqual(original.stat().st_uid,0)
        for p in [sealed,*sealed.parents]:
            self.assertEqual(p.lstat().st_uid,0)
            self.assertEqual(p.lstat().st_mode&0o022,0)
            self.assertEqual(p.resolve(),p)
        native=self.output[R['NATIVE']]
        self.assertIn('let inert_failure = inert_sealed.sealed()?;',native)
        self.assertIn('inert_original.bytes(true)? == inert_sealed.bytes(true)?',native)
        self.assertNotIn('binding(&profile["startup_recovery"]["failed_startup"])?.sealed()',native)
        self.assertIn('inert_failure_binding_policy(&sealed, &original).is_err()',native)

    def test_selectors_include_the_new_failure_matrix(self):
        tests=json.loads(self.output[R['OP']+'prepared/control-selectors.json'])
        self.assertEqual({k:len(v) for k,v in tests.items()},dict(native=6,collector=4,fleet=1))
        self.assertEqual({k:sum(r['ignored'] for r in v) for k,v in tests.items()},dict(native=2,collector=1,fleet=1))
        for rows in tests.values():
            for row in rows:
                self.assertTrue(any('fn '+row['selector'].split('::')[-1]+'(' in text for text in self.output.values()),row)
        self.assertIn('refuses_released_foreign_or_undrained_inert_startup',self.output[R['OP']+'seal_dispatch.py'])

    def test_native_and_collector_agree_on_the_new_terminal_schema(self):
        focused=self.output[R['A']['N']+'/focused.rs']
        marker='scope.unit == retained264_114149276_startup3::UNIT'
        branches=[x[:250] for x in focused.split(marker)[1:]]
        self.assertTrue(any('retained-disk-terminal-v3' in s for s in branches))
        hourly=self.output[R['A']['C']+'terminal/hourly_retained230_next.rs']
        self.assertIn('terminal_schema: "foundation-epoch264-114149276-retained-disk-terminal-v3"',hourly)
        self.assertIn('terminal_schema: "foundation-epoch264-114149276-retained-disk-terminal-v2"',hourly)
        self.assertIn('t["schema"] == scope.terminal_schema',self.output[R['SEMANTIC']])

    def test_collector_startup3_monitor_is_distinct_and_dispatches_exactly(self):
        terminal=self.output[R['A']['C']+'terminal_retained230_next.rs']
        names=re.findall(r'^pub\(crate\) fn (\w+)\(',terminal,re.M)
        self.assertEqual(len(names),len(set(names)))
        main=self.output[R['A']['C']+'main_retained230_next.rs']
        for generation,scope in [('retry','RETRY'),('startup3','STARTUP3')]:
            function='monitor_hourly264_114149276_'+generation+'_retained_disk_terminal'
            self.assertEqual(names.count(function),1)
            self.assertIn('pub(crate) fn '+function+'(launch_sha: &str) -> Result<Value> {\n    hourly::monitor(&hourly::EPOCH264_114149276_'+scope+'_RETAINED_DISK, launch_sha)\n}',terminal)
            cli='monitor-hourly264-114149276-'+generation+'-retained-disk-terminal'
            self.assertIn('[command, digest] if command == "'+cli+'" => terminal::'+function+'(digest)?,',main)
        all_commands=re.findall(r'if command == "([^"\n]+)"',main)
        prior_commands=re.findall(r'if command == "([^"\n]+)"',self.base[R['A']['C']+'main_retained230_next.rs'])
        self.assertEqual({x:all_commands.count(x) for x in all_commands if all_commands.count(x)>1},{x:prior_commands.count(x) for x in prior_commands if prior_commands.count(x)>1})
        self.assertEqual(all_commands.count('monitor-hourly264-114149276-startup3-retained-disk-terminal'),1)
        native=self.output[R['NATIVE']]
        self.assertIn('MONITOR: &str = "monitor-hourly264-114149276-startup3-retained-disk-terminal"',native)
        launch=self.output[R['OP']+'launch.py']
        self.assertIn('monitor-hourly264-114149276-startup3-retained-disk-terminal',launch)

    def test_foreign_source_fragment_is_rejected(self):
        base=dict(self.base);base[next(iter(base))]='foreign source'
        with self.assertRaises(AssertionError):R['compose'](R['MEMORY'],base,self.recovery)

if __name__=='__main__':unittest.main()
