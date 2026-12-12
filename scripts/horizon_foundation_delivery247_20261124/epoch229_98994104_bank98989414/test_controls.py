"""Offline identity, deployment, overlap and owner-registration checks for the fifth epoch 229 replay."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import re
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREPARED = HERE / 'prepared'
TERMINAL = REPO / 'tools/horizon266-overlap-compare/src/terminal'
ROSTER = REPO / 'tools/singleton211-launch/src/native262/foundation_roster'
PROFILE = json.loads((PREPARED/'profile.json').read_bytes())
PREFLIGHT = json.loads((PREPARED/'preflight.json').read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(reference):
    data = Path(reference['path']).read_bytes()
    assert digest(data) == reference['sha256']
    return json.loads(data)


class Controls(unittest.TestCase):
    def test_measured_inputs_and_proposed_placement(self):
        candidate = read(PROFILE['namespace_candidate'])
        allowed = {'cpu_selection', 'exclusive_cpus', 'terminal_cpu', 'guard_cpu', 'properties',
                   'replay_placement_pending', 'namespace_candidate', 'placement_turnover', 'ext4_layout_helper'}
        for name, value in PROFILE.items():
            if name not in allowed:
                self.assertEqual(candidate[name], value, name)
        self.assertEqual(PROFILE['exclusive_cpus'], list(range(6))+list(range(64,70)))
        self.assertEqual(PROFILE['cpu_selection'], {'producer':[0,1,2,3]})
        self.assertEqual((PROFILE['guard_cpu'],PROFILE['terminal_cpu']), (4,5))
        self.assertEqual(read(PROFILE['placement_turnover'])['invocation_id'], '51bc42829c2a405aaee31939f6417dc9')
        self.assertFalse(PROFILE['production_admitted'] or PROFILE['publication_authorized'])
        self.assertEqual(PREFLIGHT['profile']['sha256'], digest((PREPARED/'profile.json').read_bytes()))

    def test_recorded_controller_projection_and_generation(self):
        adapter = runpy.run_path(str(HERE/'project_controller.py'))
        self.assertEqual(digest(adapter['HELPER'].read_bytes()), adapter['DIGEST'])
        project = runpy.run_path(str(adapter['HELPER']))['project']
        base = Path('/var/lib/jetstreamer')
        admission = read(dict(path=base/'horizon266-115155416-retained-disk-dec12-v1/admission.json',
                              sha256='dcf3a920950355d9472d49ef1f0b8f986201ef9edf5a5f81052f2d71113f7b9b'))
        self.assertEqual(admission['roster']['sha256'], '985d8ec0502696676bf58fa04cbf4e3014a7a480ee7cf03817163d50a55a2d63')
        census = read(admission['roster'])
        identity = admission['fit']['controller227']
        producer_ref = census['active_diagnostic_227_registration']
        producer = read(producer_ref)
        launch = read(producer['launch_plan'])
        controller = read(producer['controller_launch'])
        config = dict(controller_unit=controller['unit'], controller_owner=controller['owner'],
                      controller_start_ticks=controller['process_start_ticks'], producer_unit=producer['unit'],
                      producer_invocation=producer['invocation_id'], producer_pid=producer['main_pid'],
                      producer_start_ticks=producer['process_start_ticks'], producer_launch=producer_ref,
                      argv=['/usr/bin/python3','-IB',launch['launcher']['path'],'run',producer['launch_plan']['sha256']],
                      boot_id='6d947943ee2d44eaa0b5bf86f46c9f1f',
                      interpreter=dict(path='/usr/bin/python3.14',
                          sha256='be9a2a5eada8c89c1c399fdfb8397179e877c20d8db0739c802f726d4d0e69fd'))
        self.assertEqual((config['controller_owner']['MainPID'], config['controller_start_ticks'],
                          config['producer_pid'], config['producer_start_ticks']), ('2385053',17773476,2386273,17778870))
        def from_recorded(raw):
            return project(raw, config, identity), identity
        with patch.object(runpy, 'run_path', return_value={'projected': from_recorded}) as invoke:
            result, observed = adapter['projected'](census)
            self.assertEqual(observed, identity)
            self.assertEqual(result['owners'][controller['unit']],
                             dict(systemd=census['checkpoint_227_controllers'][0],process_start_ticks=17773476))
            self.assertEqual(result['capacity'], census['capacity'])
            self.assertNotIn(controller['unit'], census['owners'])
            invoke.assert_called_once_with(str(adapter['HELPER']))
            empty = dict(census,checkpoint_227_controllers=[])
            self.assertEqual(adapter['projected'](empty), (empty,None))
            for bad in (dict(empty,checkpoint_227_controllers=None),
                        dict(empty,owners={controller['unit']:identity['owner']})):
                with self.assertRaises(AssertionError):
                    adapter['projected'](bad)
            with self.assertRaises(AssertionError):
                adapter['projected'](dict(census,checkpoint_227_controllers=[{'Id':'unrelated.service'}]))
            invoke.assert_called_once()
        for key, value in [('owner',dict(identity['owner'],MainPID='1767571')),
                           ('cpus',[26]),('process_start_ticks',17773475)]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                project(census, config, dict(identity, **{key:value}))
        altered = copy.deepcopy(census)
        altered['owners'][producer['unit']]['process_start_ticks'] -= 1
        with self.assertRaises(AssertionError):
            project(altered,config,identity)
        for name in ('verify_private.py','launch.py'):
            self.assertIn(digest((HERE/'project_controller.py').read_bytes()), (HERE/name).read_text())

    def test_actual_drained_227_quote_preserves_every_owner_and_margin(self):
        admission=read(dict(path='/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v2/admission.json',
                            sha256='9dbb74de34c9d4dabcd96200ee5bee4ee22348666de30a48bcfe55a5a30acc81'))
        quote=read(admission['roster'])
        self.assertEqual(quote['checkpoint_227_controllers'], [])
        self.assertEqual(quote['capacity']['checkpoint_227_controller_memory_bytes'],0)
        adapter=runpy.run_path(str(HERE/'project_controller.py'))
        original=copy.deepcopy(quote)
        self.assertEqual(runpy.run_path(str(adapter['HELPER']))['projected'](quote), (quote,None))
        for module,key in [('launch.py','STATE'),('verify_private.py','RUNTIME')]:
            function=runpy.run_path(str(HERE/module))['project_registered_controller']
            with patch.dict(function.__globals__,{key:HERE}):
                self.assertEqual(function(quote),(original,None))
                with self.assertRaises(AssertionError):
                    function(dict(quote,owners={adapter['CONTROLLER']:{}}))
        self.assertEqual(quote,original)

    def test_compiler_admission_and_actual_affinity_move_together(self):
        kit = runpy.run_path(str(HERE/'prepare_compiler_kits.py'))
        for kind in ('native','collector','fleet'):
            donor = kit['V']/(kit['DONOR_STEM']+'-'+kind)
            build, admit = [(donor/name).read_text() for name in ('build.py','admit.py')]
            emitted, admission = kit['compiler_placement'](build,admit)
            self.assertEqual(emitted.replace('{0,1,2,3}','{32,33,34,35}'),build)
            self.assertIn('os.sched_getaffinity(0)=={0,1,2,3}',emitted)
            self.assertIn('CPUS={0,1,2,3}',admission)
            self.assertIn('"AllowedCPUs=0-3","CPUAffinity=0-3"',admission)
            self.assertIn('own["AllowedCPUs"]=="0-3"',admission)
            for bad in ('CPUS={','CPUAffinity=', 'AllowedCPUs=', 'own["AllowedCPUs"]=='):
                with self.subTest(kind=kind,token=bad),self.assertRaises(AssertionError):
                    kit['compiler_placement'](build,admit.replace(bad,'foreign'))
            with self.assertRaises(AssertionError):
                kit['compiler_placement'](build.replace('sched_getaffinity','foreign'),admit)

    def test_actual_264_drain(self):
        registered = PROFILE['placement_turnover']
        terminal_ref = dict(path=Path(registered['path']).with_name('terminal.json'),
                            sha256='47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26')
        terminal = read(terminal_ref)
        self.assertEqual(terminal['launch'], registered)
        self.assertEqual(terminal['invocation_id'], read(registered)['invocation_id'])
        self.assertEqual(terminal['state'], 'failed-needs-repair')
        self.assertTrue(terminal['guard_drained'] and terminal['producer_drained'])
        self.assertEqual(terminal['timer']['ActiveState'], 'inactive')
        self.assertIn(terminal_ref['sha256'], (HERE/'launch.py').read_text())

    def test_266_and_230_exact_donor_transcripts(self):
        kit = runpy.run_path(str(HERE/'prepare_compiler_kits.py'))
        predecessors = [runpy.run_path(str(HERE.parent/name/'seal_dispatch.py'))['REQUIRED_TESTS']
                        for name in ('epoch266_115155416_retained','epoch230_99689371_retained_retry')]
        all_sources = set()
        for kind,label,vectors,dependencies,additional in [
                ('native','roster',3,34,104),('collector','collector',5,56,214),('fleet','fleet',3,34,46)]:
            location = kit['V']/(kit['DONOR_STEM']+'-'+kind)
            acceptance = read(dict(path=location/'accepted-build.json',sha256=kit['ACCEPTED'][kind]))
            descriptor = json.loads((location/'sources.json').read_bytes())
            self.assertEqual(acceptance['source_revision'], '858a99b973d3084c4d18d2eef6c37423a328cae6')
            self.assertEqual(len(acceptance['additional_exact_tests']),additional)
            self.assertEqual(len(descriptor['commands']),vectors)
            self.assertEqual(len(descriptor['dependency_hashes']),dependencies)
            passed = kit['passed_names'](acceptance)
            for prior in predecessors:
                self.assertTrue(set(prior[label]) <= passed)
            all_sources.update(acceptance['source_hashes'])
        self.assertEqual(len(all_sources),804)

    def test_each_qualified_test_and_compiler_vector_uses_the_candidate_checkout(self):
        kit = runpy.run_path(str(HERE/'prepare_compiler_kits.py'))
        for kind in ('native','collector','fleet'):
            where = kit['V']/(kit['DONOR_STEM']+'-'+kind)
            previous = json.loads((where/'sources.json').read_bytes())
            source = (where/'build.py').read_text()
            key = 'CHECKOUT' if kind=='collector' else 'tree'
            original = kit['assigned'](source,key).args[0].value
            input_names = {str(Path(original,token).relative_to(original)) for cmd in previous['commands']
                           for token in cmd if token.endswith('.rs')}
            if kind=='collector':
                input_names.add(kit['PRIVATE_MAIN'])
            manifest = {name:digest((REPO/name).read_bytes()) for name in input_names}
            changed,scope = kit['qualified_vectors'](kind,previous,REPO,original,manifest)
            self.assertEqual(scope['cwd'],str(REPO))
            self.assertEqual(len(changed),len(scope['source_args']))
            self.assertNotIn(original,str(changed))
            wrong = copy.deepcopy(previous)
            wrong['commands'][0][-1] += '.stale-output'
            with self.assertRaises(AssertionError):
                kit['qualified_vectors'](kind,wrong,REPO,original,{})

    def test_installed_verifiers_accept_published_baseline(self):
        audit = runpy.run_path(str(HERE/'review_dispatch_compatibility.py'))
        report = audit['review'](audit['BASELINE'])
        self.assertFalse(report['changed_donor_sources'] or report['changed_reader_blobs']
                         or report['changed_reader_scope_paths'])
        self.assertEqual({k:v['control_tip_checks'] for k,v in report['incumbents'].items()},
                         {212:5,227:804,230:5,231:113,266:5})

    def test_collector_entry_only_changes_the_two_crate_roots(self):
        kit = runpy.run_path(str(HERE/'prepare_compiler_kits.py'))
        donor = kit['V']/(kit['DONOR_STEM']+'-collector')
        cmd = json.loads((donor/'sources.json').read_bytes())['commands']
        old = Path(kit['assigned']((donor/'build.py').read_text(),'CHECKOUT').args[0].value)
        changed = kit['collector_entry'](cmd,old)
        self.assertEqual(changed[:3],cmd[:3])
        for n in (3,4):
            self.assertEqual([(x,y) for x,y in zip(cmd[n],changed[n],strict=True) if x!=y],
                             [(str(old/kit['SHARED_MAIN']),str(old/kit['PRIVATE_MAIN']))])
            bad = copy.deepcopy(cmd)
            bad[n].append(str(old/kit['SHARED_MAIN']))
            with self.assertRaises(AssertionError):
                kit['collector_entry'](bad,old)
        self.assertEqual(kit['collector_entry'](changed,old,reverse=True),cmd)
        self.assertIn('--test',changed[4])

    def test_fifth_collector_matches_the_reviewed_source_and_preserves_all_donor_paths(self):
        audit = runpy.run_path(str(HERE/'review_dispatch_compatibility.py'))
        private = {'main.rs':'main_fifth229.rs', 'terminal.rs':'terminal_fifth229.rs',
                   'terminal/hourly.rs':'terminal/hourly_fifth229.rs'}
        for donor,filename in private.items():
            name='tools/horizon266-overlap-compare/src/'+donor
            self.assertEqual((REPO/name).read_bytes(),audit['git']('show',audit['BASELINE']+':'+name))
            checked=audit['git']('show','9609f44ae0be0842930f6e406f278928761938e8:'+name).decode()
            current=(TERMINAL.parent/filename).read_text()
            if donor=='main.rs':
                self.assertIn('#[path = "terminal_fifth229.rs"]\nmod terminal;',current)
                current=current.replace('#[path = "terminal_fifth229.rs"]\n','')
            if donor=='terminal.rs':
                children=re.findall(r'^#\[path = "([^"]+)"\]\n(?:pub\(super\) )?mod (\w+);',current,re.M)
                self.assertEqual(len(children),len(re.findall(r'^(?:pub\(super\) )?mod \w+;',current,re.M)))
                for source,key in children:
                    self.assertTrue((TERMINAL.parent/source).is_file(),source)
                    if key not in ('retained231_poh','retained231_99950049_poh'):
                        self.assertEqual(source,'terminal/'+('hourly_fifth229' if key=='hourly' else key)+'.rs')
                        current=current.replace('#[path = "'+source+'"]\n','')
            self.assertEqual(current,checked)

    def test_candidate_is_compatible_with_four_handoff_collectors(self):
        audit=runpy.run_path(str(HERE/'review_dispatch_compatibility.py'))
        report=audit['review'](audit['git']('rev-parse','HEAD').decode().strip())
        self.assertEqual(report['changed_reader_scope_paths'],[])
        self.assertEqual(report['changed_reader_blobs'],[])
        for epoch in (212,230,231,266):
            self.assertEqual(report['incumbents'][epoch]['incompatible'],[],epoch)
        # E227 rechecks all three controls. Its separate lifecycle must be
        # reconciled before publication, even after its own replay has drained.
        self.assertEqual(report['incumbents'][227]['incompatible'],[
            'jetstreamer-r2/src/fleet/focused_foundation.rs',
            'tools/singleton211-launch/src/native262/foundation_roster.rs',
            'tools/singleton211-launch/src/native262/foundation_roster/focused.rs',
            'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs',
        ])

    def test_measured_namespace_and_compiler_drains(self):
        plan, drain, retired, parent, worker = (read(PROFILE[k]) for k in (
            'fixture_plan','fixture_verified_drain','fixture_retirement','compiler_drain','worker_compiler_drain'))
        observation = read(PREFLIGHT['fixture_output'])
        self.assertEqual(plan['bindings'], PROFILE['readonly_bindings'])
        self.assertEqual(len(plan['bindings']), 6)
        self.assertEqual(plan['argv'], PROFILE['argv'])
        self.assertEqual(plan['environment'], PROFILE['environment'])
        self.assertEqual(drain['invocation'], observation['invocation'])
        self.assertEqual(observation['errno'],'EACCES')
        self.assertFalse(observation['worker_started'] or drain['worker_started'])
        self.assertTrue(all(drain[k] for k in ('guard_drained','producer_drained','mount_drained','shadow_absent')))
        self.assertEqual(retired['drain_sha256'], PROFILE['fixture_verified_drain']['sha256'])
        self.assertTrue(retired['image_absent'])
        self.assertEqual(parent['parent']['sha256'], PROFILE['node']['sha256'])
        self.assertEqual(parent['worker'], worker['worker'])
        self.assertEqual(worker['worker'], PROFILE['worker'])
        self.assertEqual(parent['invocation'], '2ce6c3f71b004f828120751cdba97ecd')

    def test_failed_run_and_exact_signed_wires(self):
        failed = read(PROFILE['failed_retained_attempt'])
        source = read(PROFILE['fifth_causal_discriminator'])
        self.assertEqual(failed['invocation_id'], source['invocation'])
        self.assertEqual(failed['state'],'failed-needs-repair')
        self.assertTrue(failed['producer_drained'] and failed['guard_drained'])
        for entry, name, ix, count in (
            (source['called_writable_candidates'][0], 'fifth_causal_wire',97,415),
            (source['failed_vote'], 'fifth_causal_vote_wire',342,330)):
            self.assertEqual(entry['index'], ix)
            raw = Path(PROFILE[name]['path']).read_bytes()
            self.assertEqual(len(raw),count)
            self.assertEqual(digest(raw), entry['wire']['sha256'])
            self.assertEqual(digest(raw), PROFILE[name]['sha256'])
        self.assertEqual(source['failed_vote']['voted_slot'],98989414)
        self.assertFalse(source['native_cause_proven'])

    def test_source_extents_and_retained_checkpoint(self):
        segments = [read(x) for x in PROFILE['finalized_census_segments']]
        self.assertEqual([(r['first'],r['last'],r['produced'],r['skipped']) for r in segments],
                         [(98978469,98986209,7200,541),(98986210,98994104,7300,595)])
        closed = read(PROFILE['closed_predecessor']['terminal'])
        seam = PROFILE['strict_overlap_required']['checkpoint']
        self.assertEqual(seam,closed['private_output']['terminal_checkpoint'])
        self.assertEqual(len(seam),10)
        self.assertEqual(PROFILE['expected_positions'],15636)
        self.assertEqual(PROFILE['expected_poh_blocks'],14500)
        self.assertEqual(PROFILE['expected_skips'],1136)
        self.assertEqual(PROFILE['strict_overlap_required']['positions'],7741)

    def test_all_deployment_members_and_route_identities(self):
        stager = runpy.run_path(str(HERE/'stage_deployment.py'))
        for kind in ('runtime','assets'):
            doc = json.loads((PREPARED/(kind+'-deployment-plan.json')).read_bytes())
            for row in doc['members']:
                path = Path(row['source'])
                if not path.is_absolute():
                    path = HERE/path
                stager['checked'](path,row['sha256'])
        actor = runpy.run_path(str(HERE/'launch.py'))
        self.assertEqual(actor['PROFILE'],PREFLIGHT['profile'])
        self.assertEqual(actor['PHYSICAL'],set(PROFILE['exclusive_cpus']))
        self.assertEqual(actor['STARTUP']['sha256'],digest((HERE/'disk_startup.py').read_bytes()))
        for script in ('seal_dispatch.py','prepare_verification.py'):
            self.assertIn(digest((HERE/'launch.py').read_bytes()), (HERE/script).read_text())
        self.assertIn(PROFILE['fixture_plan']['sha256'], (ROSTER/'fifth229_98994104.rs').read_text())
        self.assertIn(PREFLIGHT['profile']['sha256'],(TERMINAL/'causal229_fifth_poh.rs').read_text())
        self.assertIn(PROFILE['failed_retained_attempt']['sha256'],(HERE/'launch.py').read_text())

    def test_exact_selectors_and_all_five_consumers(self):
        kit = runpy.run_path(str(HERE/'prepare_compiler_kits.py'))
        requirements = runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS']
        selectors = json.loads((PREPARED/'control-selectors.json').read_bytes())
        for role, group in (('roster','native'),('collector','collector'),('fleet','fleet')):
            proposed = {r['selector'] for r in selectors[group]}
            self.assertEqual(set(requirements[role]), proposed)
            self.assertEqual(kit['selectors']('TESTS = '+repr(tuple(proposed))), proposed)
            self.assertEqual(len(requirements[role]),len(proposed))
        all_names = {x for x in requirements['collector'] if '::fifth_discriminator::tests::' in x}
        self.assertEqual(len(all_names),5)
        causal = (TERMINAL/'hourly229_fifth_causal.rs').read_text()
        for marker in ['check_transactions(', 'later(', 'third_discriminator::verify(', 'fourth_discriminator::verify(', 'fifth_discriminator::verify(']:
            self.assertIn(marker,causal)
        for name in ('hourly229_fifth_causal.rs','causal229_fifth_poh.rs','hourly229_98994104_fifth.rs'):
            self.assertIn('fifth_closure::check(', (TERMINAL/name).read_text())
        strict = (TERMINAL/'hourly229_98994104_fifth.rs').read_text()
        self.assertIn(read(PROFILE['finalized_source'])['schema'], strict)
        self.assertIn(read(PROFILE['compiler_drain'])['schema'], strict)
        collector = (TERMINAL/'hourly_fifth229.rs').read_text()
        guard_schema = 'foundation-epoch229-98994104-disk-guard-release-fit-v1'
        self.assertIn(guard_schema, (HERE/'launch.py').read_text())
        self.assertIn(guard_schema, collector.split('const EPOCH229_98994104_FIFTH_DISK:',1)[1].split('};',1)[0])
        self.assertIn('as (census_ref,projection)', (HERE/'install_verification.py').read_text())
        self.assertEqual(PROFILE['worker']['sha256'],'ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac')


if __name__ == '__main__':
    unittest.main()
