"""Metadata-only negatives; no process, census, fit, fixture or payload actions."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/'launch.py'))
P=runpy.run_path(str(HERE/'prepare_launch.py'))


class LauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=Path(L['PROFILE']['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==L['PROFILE']['sha256']
        cls.profile=json.loads(raw)

    def test_actual_profile_and_immutable_startup_receipt(self):
        L['profile_fields'](self.profile)
        raw=Path(L['STARTUP']['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),L['STARTUP']['sha256'])
        proof=json.loads(raw)
        self.assertTrue(proof['fixture_drained'])
        self.assertFalse(proof['actual_historical_worker_started'])
        self.assertEqual(proof['readonly_input_count'],7)

    def test_profile_rejects_foreign_artifacts_envelope_and_raw_semantics(self):
        mutations=[lambda p:p['worker'].update(sha256='0'*64),lambda p:p['node'].update(sha256='0'*64),
            lambda p:p.update(terminal_slot=98249569),lambda p:p.update(producer_cpus=[24,25]),
            lambda p:p.update(guard_cpus=[10]),lambda p:p.update(controller_cpus=[8]),
            lambda p:p.update(tmpfs_bytes=112<<30),lambda p:p.update(producer_memory_bytes=148<<30),
            lambda p:p['inputs'].pop(),lambda p:p['semantic_contract']['cursor_lineage'].update(retained_cold=112106315547),
            lambda p:p['semantic_contract']['required_strict_overlap'].update(normalization_authorized=True),
            lambda p:p['semantic_contract']['observed_retained_checkpoints']['98217355'].pop('write_count'),
            lambda p:p.update(startup_fixture={'path':'/tmp/foreign','sha256':'0'*64}),lambda p:p.update(publication_authorized=True)]
        for mutate in mutations:
            value=copy.deepcopy(self.profile);mutate(value)
            with self.assertRaises((AssertionError,KeyError)):L['profile_fields'](value)

    def test_real_donor_settings_keep_sandbox_and_exact_new_budget(self):
        # Importing these donors defines functions only; never call their admission.
        self.assertEqual(L['ref'](L['LEGACY']['path']),L['LEGACY'])
        legacy=runpy.run_path(L['LEGACY']['path'])
        legacy['settings'].__globals__.update(ROOT=L['ROOT'],STATE=L['STATE'],UNIT=L['PRODUCER'],END=L['END'],
            DURATION=L['DURATION'],MEMORY=L['MEMORY'],HOME=L['HOME'],SCRATCH=L['SCRATCH'],LOG=L['LOG'])
        settings=L['settings'](legacy,self.profile)
        self.assertIn('--property=AllowedCPUs=16-19,28-31',settings)
        self.assertIn('--property=MemorySwapMax=0',settings)
        self.assertIn('--property=NoNewPrivileges=yes',settings)
        self.assertIn('--property=CapabilityBoundingSet=',settings)
        self.assertIn('--property=LimitFSIZE='+str(128<<30),settings)
        self.assertIn('--setenv=JETSTREAMER_HISTORICAL_WORKER_V1_6_25='+self.profile['worker']['path'],settings)
        self.assertEqual([x for x in settings if x.startswith('--property=BindReadOnlyPaths=')],
            ['--property=BindReadOnlyPaths='+r['source']+':'+r['target'] for r in self.profile['inputs']])
        self.assertEqual([x for x in settings if x.startswith('--property=NoExecPaths=')],
            ['--property=NoExecPaths='+r['target'] for r in self.profile['inputs']])
        self.assertNotIn('--property=AllowedCPUs=24-31',settings)
        self.assertTrue(all(len(x.encode())<60000 for x in settings))

    def test_controller_identity_rejects_foreign_iid_pid_cap_and_cpu(self):
        row=dict(ActiveState='active',MainPID='123',InvocationID='a'*32,AllowedCPUs='27',MemoryMax=str(512<<20),MemorySwapMax='0',ControlGroup='/system.slice/'+L['CONTROLLER'])
        L['controller_identity'](row,123,'a'*32)
        for key,value in [('InvocationID','b'*32),('MainPID','124'),('AllowedCPUs','8'),('MemoryMax','max'),('MemorySwapMax','1'),('ActiveState','inactive'),('ControlGroup','/foreign')]:
            changed=row|{key:value}
            with self.assertRaises(AssertionError):L['controller_identity'](changed,123,'a'*32)

    def test_focused_quote_keeps_full_candidate_and_raw_profile_binding(self):
        q=dict(schema=L['SCHEMA']+'-roster-v1',admission_issued=False,publication_authorized=False,candidate_held=False,
            capacity=dict(fits=True,candidate_total_memory_bytes=L['TOTAL_RAM'],candidate_disk_bytes=L['DISK'],cpus='16-19,26-31',checkpoint_227_worker_guard_floor_bytes=123456),
            epoch227_checkpoint_quote=dict(unit=L['PRODUCER'],terminal_slot=L['END'],first_replay_slot=L['FIRST'],minimum_free_bytes=123456,inputs=dict(profile=L['PROFILE'])))
        L['quote_fields'](q,L['PROFILE'])
        for key,value in [('candidate_total_memory_bytes',L['MEMORY']),('candidate_disk_bytes',L['HOME']),('cpus','16-19,26,28-31'),('fits',False),('checkpoint_227_worker_guard_floor_bytes',1)]:
            bad=copy.deepcopy(q);bad['capacity'][key]=value
            with self.assertRaises(AssertionError):L['quote_fields'](bad,L['PROFILE'])
        bad=copy.deepcopy(q);bad['epoch227_checkpoint_quote']['inputs']['profile']={'path':'/old','sha256':'0'*64}
        with self.assertRaises(AssertionError):L['quote_fields'](bad,L['PROFILE'])

    def test_acceptance_requires_actual_new_exact_test_and_success(self):
        selector=P['NATIVE_TEST'];a=dict(tests_passed=True,publication_authorized=False,invocation_id='a'*32,pid1_success='real-cursor',source_revision='b'*40,
            artifact=dict(path='/some/artifact',sha256='c'*64),source_hashes={'source.rs':'d'*64},additional_exact_tests={selector:'running 1 test\ntest '+selector+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;'})
        P['accepted_fields'](a,selector)
        for mutate in [lambda x:x.update(tests_passed=False),lambda x:x.update(pid1_success=''),lambda x:x.update(invocation_id=''),
            lambda x:x['additional_exact_tests'].clear(),lambda x:x['additional_exact_tests'].update({selector:'test '+selector+' ... ignored'}),lambda x:x.update(source_hashes={})]:
            bad=copy.deepcopy(a);mutate(bad)
            with self.assertRaises((AssertionError,KeyError)):P['accepted_fields'](bad,selector)

    def test_real_compiler_launch_schema_and_foreign_identity_rejections(self):
        base=Path('/var/lib/jetstreamer/horizon264-114128536-consumer-native-build-dec10-v1')
        accepted=json.loads((base/'accepted-build.json').read_bytes())
        launch=L['bound'](accepted['launch']);admission=L['bound'](launch['admission'])
        unit,iid=P['compiler_identity'](accepted,launch,admission)
        self.assertEqual(iid,accepted['invocation_id'])
        self.assertEqual(unit,admission['unit'])
        for mutate in [lambda a,l,d:l['owner'].update(InvocationID='b'*32),
                       lambda a,l,d:l['owner'].update(MainPID='0'),
                       lambda a,l,d:l['owner'].update(ControlGroup='/foreign'),
                       lambda a,l,d:a.update(admission={'path':'/foreign','sha256':'0'*64}),
                       lambda a,l,d:d.update(publication_authorized=True)]:
            a,l,d=copy.deepcopy((accepted,launch,admission));mutate(a,l,d)
            with self.assertRaises(AssertionError):P['compiler_identity'](a,l,d)

    def test_paired_snapshots_allow_only_measurement_and_latest_guard_progress(self):
        census=dict(filesystem_device=123,owners={'worker':dict(systemd={'InvocationID':'a'*32},process_start_ticks=100,memory_current_bytes=200)},
                    periodic_guards={'worker':dict(unit='guard.service',timer_invocation_id='b'*32,plan={'sha256':'c'*64},latest_guard_sample={'sha256':'d'*64})})
        quote=copy.deepcopy(census);quote['owners']['worker']['memory_current_bytes']=201
        quote['periodic_guards']['worker']['latest_guard_sample']={'sha256':'e'*64}
        L['same_roster_identities'](census,quote)
        for mutate in [lambda q:q['owners']['worker']['systemd'].update(InvocationID='f'*32),
                       lambda q:q['owners']['worker'].update(process_start_ticks=101),
                       lambda q:q['owners'].clear(),lambda q:q['periodic_guards'].clear(),
                       lambda q:q['periodic_guards']['worker'].update(plan={'sha256':'f'*64}),
                       lambda q:q['periodic_guards']['worker'].update(timer_invocation_id='f'*32)]:
            bad=copy.deepcopy(quote);mutate(bad)
            with self.assertRaises(AssertionError):L['same_roster_identities'](census,bad)

    def test_controller_projection_preserves_all_charges_and_existing_owners(self):
        row=dict(ActiveState='active',MainPID='123',InvocationID='a'*32,AllowedCPUs='27',MemoryMax=str(512<<20),MemorySwapMax='0',ControlGroup='/system.slice/'+L['CONTROLLER'])
        census=dict(owners={'peer':{'systemd':{'InvocationID':'b'*32}}},periodic_guards={'peer':{'minimum_free_bytes':1000}},
                    capacity=dict(candidate_total_memory_bytes=0,combined_host_and_periodic_memory_reserve_bytes=(30<<30)+L['CONTROLLER_RAM'],required_hard_memory_bytes=100<<30))
        quote=dict(owners=copy.deepcopy(census['owners']),capacity=dict(combined_host_and_periodic_memory_reserve_bytes=30<<30,required_hard_memory_bytes=(100<<30)+L['TOTAL_RAM']-L['CONTROLLER_RAM']))
        before=copy.deepcopy(census)
        projected=L['controller_census'](census,quote,row,123,'a'*32,456)
        self.assertEqual(census,before)
        self.assertEqual(projected['capacity'],census['capacity'])
        self.assertEqual(projected['periodic_guards'],census['periodic_guards'])
        self.assertEqual(projected['owners']['peer'],census['owners']['peer'])
        self.assertEqual(set(projected['owners']),{'peer',L['CONTROLLER']})
        for mutate in [lambda c,q:c['owners'].update({L['CONTROLLER']:{}}),
                       lambda c,q:q['owners'].update({L['CONTROLLER']:{}}),
                       lambda c,q:c['capacity'].update(candidate_total_memory_bytes=1),
                       lambda c,q:c['capacity'].update(combined_host_and_periodic_memory_reserve_bytes=30<<30),
                       lambda c,q:q['capacity'].update(required_hard_memory_bytes=100<<30)]:
            c,q=copy.deepcopy((census,quote));mutate(c,q)
            with self.assertRaises(AssertionError):L['controller_census'](c,q,row,123,'a'*32,456)

    def test_worker_identity_checks_ticks_not_guard_vma_count(self):
        proc=Path('/proc/789');g=L['worker_identity'].__globals__
        fake_exe=L['ROOT']/'scratch/.historical-runtime/test/historical-worker'
        with patch.dict(g,{'startticks':lambda p:5802127,'ref':lambda p:{'sha256':'a'*64}}),patch.object(Path,'readlink',return_value=fake_exe),patch.object(Path,'read_text',return_value='0::/system.slice/'+L['PRODUCER']):
            self.assertEqual(L['worker_identity'](proc,'a'*64),5802127)
        ticks=iter([5802127,5802128])
        with patch.dict(g,{'startticks':lambda p:next(ticks),'ref':lambda p:{'sha256':'a'*64}}),patch.object(Path,'readlink',return_value=fake_exe),patch.object(Path,'read_text',return_value='0::/system.slice/'+L['PRODUCER']):
            with self.assertRaises(AssertionError):L['worker_identity'](proc,'a'*64)
        with patch.dict(g,{'startticks':lambda p:5802127,'ref':lambda p:{'sha256':'a'*64}}),patch.object(Path,'readlink',return_value=fake_exe),patch.object(Path,'read_text',return_value='0::/foreign'):
            with self.assertRaises(AssertionError):L['worker_identity'](proc,'a'*64)

    def test_no_clobber_receipt_keeps_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'receipt.json';first=L['document'](path,{'actual':1})
            with self.assertRaises(FileExistsError):L['document'](path,{'actual':2})
            self.assertEqual(L['ref'](path),first)
            self.assertEqual(json.loads(path.read_text()),{'actual':1})

    def test_unmodified_full_fitter_identity_and_no_legacy_admission_calls(self):
        self.assertEqual(L['ref'](L['FIT']['path']),L['FIT'])
        tree=ast.parse((HERE/'launch.py').read_text())
        self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Subscript) and isinstance(n.func.slice,ast.Constant) and n.func.slice.value in {'standing_sample','protect_226','date_window','live_support'} for n in ast.walk(tree)))
        self.assertNotIn('controller_retry',(HERE/'launch.py').read_text())


if __name__=='__main__':unittest.main()
