"""Render a reviewable recovery package from accepted metadata; never admit or seal."""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
EVIDENCE = AUDIT/'229-terminal-entry-offset-collector-preparation-dec11-v1/recovery-evidence.json'
EVIDENCE_SHA = 'cad4e05a2319a07f64ee6c98ab152b985aacfb23327cbd018786dfffbe04b21f'


def main(stage):
    assert os.geteuid() == 0 and __debug__ and stage.is_absolute() and not stage.exists()
    m = runpy.run_path(str(HERE/'recover.py'))
    git = ['git', '-c', 'safe.directory='+str(TREE), '-C', str(TREE)]
    revision = subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True).strip()
    assert not subprocess.check_output([*git, 'status', '--porcelain'])
    evidence = m['bound'](dict(path=str(EVIDENCE), sha256=EVIDENCE_SHA))
    build = m['bound'](dict(path=str(m['BUILD']), sha256=m['BUILD_SHA']))
    assert build['tests_passed'] and len(build['additional_exact_tests']) == 85
    source = 'scripts/horizon_foundation_delivery247_20261124/epoch229_terminal_entry_offset_recovery'
    terminal = m['bound'](evidence['failed_terminal'])
    watcher = json.loads((m['STATE']/'terminal-watcher.json').read_bytes())
    p = dict(schema='foundation-229-terminal-entry-offset-recovery-plan-v1', evidence=evidence,
        evidence_capture=dict(path=str(EVIDENCE), sha256=EVIDENCE_SHA),
        producer_invocation=m['IID'], registration_sha256=m['REGISTRATION'],
        failed_terminal=evidence['failed_terminal'], retained_terminal=str(m['RETAINED']),
        collector_acceptance=dict(path=str(m['BUILD']), sha256=m['BUILD_SHA']), collector=build['artifact'],
        native_release=dict(path=str(m['NATIVE']), sha256=m['NATIVE_SHA']),
        fitter=m['ref'](m['FITTER']), common=m['ref'](m['COMMON']), boot_id=terminal['boot_id'],
        source_worktree=str(TREE), source_revision=revision, source_directory=source,
        actor_sha256=m['ref'](HERE/'recover.py')['sha256'], worker_sha256=m['ref'](HERE/'worker.py')['sha256'],
        closed_invocations={m['PRODUCER']:m['IID'], m['WATCHER']:watcher['watcher']['InvocationID'],
            m['GUARD']+'.service':terminal['guard']['InvocationID'], m['GUARD']+'.timer':'',
            m['DISPATCH']:'f10a34bb6dce4aafb35de67bbfb7464d', m['VERIFIER']:'', m['COLLECT']:''},
        cpus=[25], siblings=[89], service_memory_bytes=m['RAM'], controller_memory_bytes=m['CONTROLLER_RAM'],
        persistent_bytes=m['DISK'], runtime_max_seconds=m['DURATION'],
        full_poh_verified=False, publication_authorized=False)
    m['evidence_policy'](p)
    m['unchanged'](p)
    assert m['ref'](m['NATIVE']) == p['native_release']
    stage.mkdir(mode=0o700)
    plan = m['publish'](stage/'plan.json', p)
    members = [dict(name=n, source=str(HERE/n), sha256=m['ref'](HERE/n)['sha256'], mode=0o444)
               for n in ('recover.py', 'worker.py', 'verifier_transition.py')]
    members.append(dict(name='plan.json', source=plan['path'], sha256=plan['sha256'], mode=0o444))
    deployment = m['publish'](stage/'deployment-plan.json', dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(m['KIT']), members=members))
    ready = m['publish'](stage/'prepared.json', dict(schema='foundation-229-terminal-recovery-prepared-v1',
        plan=plan, deployment_plan=deployment, source_revision=revision, collector_acceptance=p['collector_acceptance'],
        collector=p['collector'], no_compiler_required=True, sealed=False, recovery_started=False,
        publication_authorized=False, root_command=['sudo','-n','systemd-run','--scope','--quiet',
            '--unit=foundation229-fourth-terminal-recovery-controller-dec11-v1.scope',
            '--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',
            str(m['KIT']/'recover.py'),'run',plan['sha256']]))
    print(json.dumps(dict(prepared=ready, deployment_plan=deployment, plan=plan)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, type=Path)
    main(parser.parse_args().stage)
