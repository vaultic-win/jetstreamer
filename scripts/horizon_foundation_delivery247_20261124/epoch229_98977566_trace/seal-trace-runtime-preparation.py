"""Bind the exact drained images, inert guard fixture and private disk-backed scope."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import sys
import time

STATE = Path('/var/lib/jetstreamer/horizon229-98977566-trace-compiler-v1')
FIXTURE = Path('/var/lib/jetstreamer/horizon229-98977566-trace-disk-fixture-v2/acceptance.json')
LOCAL = Path(__file__).resolve().parent
OPS = runpy.run_path(str(STATE/'controls/compiler-control.py'))
REF, BOUND, SEAL, RUN = (OPS[k] for k in ('ref','bound','seal','run'))
DRAFT_SHA = '5803047d1357d93785d20620d9275b3b818ed649531f5b819c7b10a495db37b6'



def fingerprint(path):
    s=Path(path).stat()
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]


def main():
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) >= 3 and sys.argv[3:] in ([], ['--parallel-preparation'])
    draft_path = LOCAL/'trace-disk-placement-draft.json'
    assert REF(draft_path)['sha256']==DRAFT_SHA
    draft = json.loads(draft_path.read_bytes())
    receipts = {}
    for phase in ('worker','parent'):
        proof = REF(STATE/f'{phase}-drain.json'); evidence = BOUND(proof)
        assert evidence['compiler_drained'] is True and evidence['phase']==phase
        assert evidence['replay_admitted'] is evidence['publication_authorized'] is False
        assert all(REF(x['path'])==x for x in evidence['handback'].values())
        receipts[phase]=(proof,evidence)
    worker=receipts['worker'][1]['handback']['jetstreamer-historical-worker-v1-6-20']
    worker_receipt=BOUND(receipts['worker'][1]['handback']['worker.json'])
    parent=receipts['parent'][1]['handback']['jetstreamer-node']
    parent_receipt=BOUND(receipts['parent'][1]['handback']['parent.json'])
    capability=BOUND(receipts['parent'][1]['handback']['capability.json'])
    assert capability['worker_sha256']==worker_receipt['worker_sha256']==parent_receipt['worker_sha256']==worker['sha256']
    assert parent_receipt['parent_sha256']==parent['sha256']
    assert worker_receipt['native_tests_passed']==5 and len(parent_receipt['native_tests'])==3
    assert capability['worker_spawned'] is capability['publication_authorized'] is capability['runtime_promotion_authorized'] is False
    assert (capability['bootstrap_slot'],capability['output_slot_start'],capability['terminal_slot'])==(98939266,98939267,98978468)
    assert Path(capability['worker_executable'])==Path(worker['path'])
    plan=draft['plan'];plan['node_sha256']=parent['sha256']
    assert plan['run_root']==capability['run_root']
    assert len(plan['readonly_inputs'])==6
    for row in plan['readonly_inputs']:
        if row['source']==worker['path']:
            row.update(stamp=fingerprint(worker['path']),sha256=worker['sha256'])
        assert fingerprint(row['source'])==row['stamp']
    assert REF(draft['runner']['path'])==draft['runner'] and REF(plan['guard']['path'])==plan['guard']
    fixture_ref=REF(FIXTURE)
    proof=BOUND(fixture_ref)
    assert proof['runner']['sha256']==draft['runner']['sha256'] and proof['private_trace_started'] is False
    assert all(row['ActiveState']=='inactive' and not row['ControlGroup'] and row['MainPID']=='0'
               for row in proof['drained'].values())
    assert proof['pid1_success_cursor']
    release_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);release=BOUND(release_ref)
    assert release['publication_authorized'] is False and REF(release['roster']['path'])==release['roster']
    if sys.argv[3:]:
        roster,owners,guards,support,sample=OPS['parallel_preparation'](release)
        native=None
    else:
        OPS['window'](release,5)
        folder=OPS['BASE']/f'horizon262-foundation-roster-229-98977566-disk-turnover-{time.time_ns()}'
        native=json.loads(RUN(release['roster']['path'],folder,'--active-census',timeout=75))
        assert native==REF(folder/'roster.json');roster=BOUND(native)
        owners,guards,support=OPS['current_owners'](roster)
        sample=None
    cap=roster['capacity'];assert cap['fits'] and cap['live_guard_floor_bytes']==cap['guard_floor_bytes']
    layout=draft['runtime'];cpus=set(layout['producer_cpus'])|{layout['guard_cpu'],layout['terminal_cpu']}
    physical=cpus|{i+64 for i in cpus}
    assigned=owners|guards|{key:entry['owner'] for key,entry in support.items()}
    cpu_conflicts={key:sorted(OPS['cpu_set'](row['AllowedCPUs'])&physical) for key,row in assigned.items()
                   if OPS['cpu_set'](row['AllowedCPUs'])&physical}
    for cpu in cpus:
        assert Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text().strip()==f'{cpu},{cpu+64}'
    task_conflicts=[]
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask=os.sched_getaffinity(int(task.name))
            if len(mask)!=os.cpu_count() and mask & physical and (task/'cmdline').read_bytes():task_conflicts.append(str(task))
        except (ProcessLookupError,FileNotFoundError):
            pass
    store=os.statvfs('/home/ubuntu');disk=store.f_bavail*store.f_frsize
    ram=int(re.search(r'^MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text(),re.M)[1])*1024
    home_committed=cap['required_disk_bytes']+sum(row['disk_bytes'] for row in support.values())
    memory=layout['total_quote_ram_bytes']+sum(row['ram_bytes'] for row in support.values())
    margin={'home_bytes':min(disk,cap['available_disk_bytes'])-home_committed-layout['total_quote_home_bytes'],
            'ram_hard_bytes':cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-memory,
            'ram_live_bytes':min(ram,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-memory}
    plan['minimum_free_bytes']=home_committed+layout['home_evidence_bytes']
    module_spec=importlib.util.spec_from_file_location('bound_trace_runner',draft['runner']['path'])
    runner=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(runner)
    assert runner.scope(plan)[0]==Path(plan['run_root'])
    node_proj=dict(source=parent['path'],target=plan['argv'][0],sha256=parent['sha256'],stamp=fingerprint(parent['path']))
    terminal=draft['prior_pid1_terminal'];prior=BOUND(terminal)
    assert prior['invocation_id']=='01ee9ee288e64dde828d210a5eec12ea' and prior['exit_status']==1
    assert prior['publication_authorized'] is False and prior['guard_drained'] is True
    proof=SEAL(STATE/'disk-trace-runtime-preparation-v2.json',dict(
        schema='foundation-epoch229-98977566-disk-trace-runtime-preparation-v1',epoch=229,
        bootstrap_slot=98939266,slots=[98939267,98978468],worker=worker,node=parent,node_projection=node_proj,
        worker_drain=receipts['worker'][0],parent_drain=receipts['parent'][0],
        worker_acceptance=receipts['worker'][1]['handback']['worker.json'],
        parent_acceptance=receipts['parent'][1]['handback']['parent.json'],
        exact_parent_capability=receipts['parent'][1]['handback']['capability.json'],
        inert_guard_acceptance=dict(path=str(FIXTURE),sha256=fixture_ref['sha256']),bootstrap_input_rehash=draft['in_place_source_rehash'],
        runner=draft['runner'],runner_plan_candidate=plan,environment=draft['environment'],previous_failed_invocation=terminal,
        resources=layout,quote=dict(census=native,parallel_census=sample,active_release=release_ref,owners=owners,guards=guards,
         support=support,margins=margin,owner_cpu_conflicts=cpu_conflicts,task_cpu_conflicts=task_conflicts,
         fit_arithmetic=min(margin.values())>=0,cpu_available=not cpu_conflicts and not task_conflicts),
        required_next_step='Register the exact trace route with the active fleet and admission controller, then bind a fresh candidate fit, runtime guard floor, and terminal watcher before launch.',
        floor_is_candidate_quotation=True,fresh_admission_issued=False,replay_started=False,publication_authorized=False))
    print(json.dumps(proof,sort_keys=True))


if __name__=='__main__':
    main()
