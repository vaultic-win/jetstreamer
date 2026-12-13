"""Retain a successful worker only after PID1 success, drain and a new custody fit."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

CONTROL = Path(__file__).resolve().parent

def main():
    assert len(sys.argv) in (2,4) and sys.argv[1]=='finish' and __debug__ and os.geteuid()==0
    m = runpy.run_path(str(CONTROL/'launch.py'))
    prior=m['bound'](m['ref'](m['KIT']/'launch.json'))
    admitted=prior['report_completion']
    report=admitted if len(sys.argv)==2 else dict(path=sys.argv[2],sha256=sys.argv[3])
    if report!=admitted:
        # A later report may pay only for postexit custody. Bind the real admission independently.
        prior_cut=m['bound'](admitted)
        stamp=m['bound'](prior_cut['observer'])['recorded_at_utc']
        m['Q']['report'](admitted,m['Q']['ACCEPTED'],m['datetime'].datetime.fromisoformat(stamp).timestamp())
    binding, release = m['check'](report,prior['selected_pair'])
    ref, bound, run, save = (m[k] for k in ('ref', 'bound', 'run', 'save'))
    kit, state, unit = (m[k] for k in ('KIT', 'STATE', 'UNIT'))
    assert CONTROL == kit/'controls'
    h = m['common'](); launch_ref = ref(kit/'launch.json'); launch = bound(launch_ref)
    admission = bound(launch['admission'])
    assert prior==launch and launch['selected_pair']==admission['selected_pair']
    assert launch['report_completion']==admission['report_completion']==admitted
    assert admission['accepted_controls']==binding['accepted_controls'] and admission['native_release']==binding['native_release']
    assert admission['controls']==binding['controls'] and admission['unit']==unit and admission['cpus']==[0,1,2,3]
    assert admission['maximum_seconds']==1440 and admission['no_swap'] is True and launch['owner']['AllowedCPUs']=='0-3'
    assert admission['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert launch['owner']['ControlGroup']=='/system.slice/'+unit
    iid = launch['owner']['InvocationID']
    h['drained'](unit)
    cursor = h['clean_success'](unit, iid, admission['boot_id'].replace('-', ''))
    out = state/'payload'; worker = out/'jetstreamer-historical-worker-v1-6-20'
    assert out.is_mount() and worker.is_file() and not worker.is_symlink()
    assert set(p.name for p in out.iterdir())=={'worker.json','native-tests.txt',worker.name}
    for p in out.iterdir():
        st=p.lstat()
        assert p.resolve(strict=True)==p and p.is_file() and st.st_nlink==1 and st.st_uid==st.st_gid==1000
        assert st.st_mode&0o7777==(0o500 if p==worker else 0o400)
    snapshot={p.name:ref(p) for p in out.iterdir()}
    receipt = json.loads((out/'worker.json').read_bytes())
    assert receipt['invocation_id'] == iid and receipt['admission_sha256'] == launch['admission']['sha256']
    assert receipt['source'] == m['REV'] and receipt['native_tests_passed'] == 26
    assert receipt['worker_sha256'] == ref(worker)['sha256'] and receipt['worker_bytes'] == worker.stat().st_size
    assert receipt['native_tests_sha256'] == ref(out/'native-tests.txt')['sha256']
    recipe=json.loads((CONTROL/'recipe.json').read_bytes())
    assert receipt['verified_source_files']==291 and receipt['worker_sha256']!=m['OLD_WORKER']
    assert receipt['features']==[recipe['feature']] and receipt['dependency_test_overlay']==recipe['dependency_test_overlay']
    assert receipt['cache']==recipe['locked_cache']
    assert receipt['used_registry_archives'] and set(receipt['used_registry_archives'])<=set(receipt['checked_registry_archives'])
    assert len(set(receipt['checked_registry_archives']))<=receipt['cache']['registry_archives']
    assert receipt['native_test_selectors']==recipe['test_selectors']
    assert [r['argv'] for r in receipt['command_results']]==recipe['argv'] and all(r['exit_code']==0 for r in receipt['command_results'])
    assert runpy.run_path(str(CONTROL/'artifact_custody.py'))['validate_worker_receipt'](receipt,recipe)
    transcript=(out/'native-tests.txt').read_text()
    assert transcript.count('test result: ok. 1 passed; 0 failed')==26
    for name in recipe['test_selectors']:assert transcript.splitlines().count(f'test {name} ... ok')==1
    assert receipt['publication_authorized'] is False
    assert set(p.name for p in out.iterdir()) == {'worker.json', 'native-tests.txt', worker.name}
    assert sum(p.stat().st_size for p in out.iterdir()) < m['HANDBACK']
    assert out.is_mount() and int(run('findmnt', '-T', str(out), '-b', '-n', '-o', 'SIZE')) == m['HANDBACK']
    for fd in Path('/proc').glob('[0-9]*/fd/*'):
        try:
            target = os.readlink(fd)
            assert target != str(out) and not target.startswith(str(out)+'/'), str(fd)
        except (FileNotFoundError, ProcessLookupError):
            continue
    assert not (kit/'handback').exists() and not (kit/'worker-drain.json').exists()
    folder = m['V']/('horizon262-foundation-roster-229-99001853-retained-custody-'+str(time.time_ns()))
    census_ref = json.loads(run(release['roster']['path'], str(folder), '--active-census-ready-226'))
    census = bound(census_ref); fitter = runpy.run_path(str(CONTROL/'fit.py'))
    with m['LOCK'].open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit = fitter['live'](census, kit, {0,1,2,3}, m['HANDBACK'], m['EVIDENCE'],report)
        h['drained'](unit)
        assert snapshot=={p.name:ref(p) for p in out.iterdir()} and out.is_mount()
        postexit = save(kit/'postexit-custody-admission.json', dict(native_census=census_ref, fit=fit,qualified_controls=binding['qualified_controls'],report_completion=report,admission_report=admitted,
            compiler_drained=True, still_charged_handback_bytes=m['HANDBACK'], publication_authorized=False))
        sources = {p.name: p for p in out.iterdir()}
        sources.update({'admission.json': state/'admission.json', 'build.log': state/'build.log'})
        plan = save(kit/'handback-plan.json', dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(kit/'handback'),
            members=[dict(name=name, source=str(p), sha256=ref(p)['sha256'], mode=0o555 if p==worker else 0o444) for name,p in sorted(sources.items())]))
        sealer = m['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
        sealsha = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        assert ref(sealer)['sha256'] == sealsha
        m['Q']['seal'](bound(plan),plan)
        assert snapshot=={p.name:ref(p) for p in out.iterdir()}
        assert all(ref(kit/'handback'/name)['sha256'] == ref(p)['sha256'] for name,p in sources.items())
        run('umount', str(out)); assert not out.is_mount()
        h['drained'](unit)
        assert not list(out.iterdir()) and m['Q']['sealed'](kit/'handback')
        assert ref(kit/'handback'/worker.name)['sha256']==receipt['worker_sha256']
        assert ref(kit/'handback/admission.json')['sha256']==launch['admission']['sha256']
        proof = save(kit/'worker-drain.json', dict(schema='foundation-229-99001853-retained-candidate-worker-drain-v1',
            invocation_id=iid, launch=launch_ref, admission=ref(kit/'handback/admission.json'),
            worker=ref(kit/'handback'/worker.name), receipt=ref(kit/'handback/worker.json'),
            test_transcript=ref(kit/'handback/native-tests.txt'), compiler_log=ref(kit/'handback/build.log'),
            sealed_custody=ref(kit/'handback/deployment-seal-receipt.json'), postexit_fit=postexit,
            pid1_success_cursor=cursor, producer_cgroup_drained=True, compiler_private_work_tmpfs_drained=True,
            retained_output_tmpfs_drained=True, final_stdio_fixture_checked_retained_executable=True, retained_production_artifact=receipt['production_artifact'], stdio_artifact=receipt['stdio_artifact'], cargo_companion=receipt['cargo_companion'],
            parent_started=False, replay_admitted=False, publication_authorized=False))
        print(json.dumps(proof))

if __name__ == '__main__':
    main()
