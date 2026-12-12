"""Pure complete-lifecycle pricing. It is not a live admission or a reservation."""
import runpy
from pathlib import Path

C = runpy.run_path(str(Path(__file__).with_name('contract.py')))
GIB, MIB = 1 << 30, 1 << 20
PRODUCER = 192 * GIB
SCRATCH = 96 * GIB  # Charged inside PRODUCER, never counted as free memory.
GUARD, WATCHER, STARTUP = GIB, 2 * GIB, 512 * MIB
TREE = 20 * GIB
SAMPLING = 4 * GIB
RECEIPTS = 128 * MIB
VERIFIER = 16 * GIB
VERIFIER_CONTROL = GIB
VERIFY_RECEIPTS = 128 * MIB


def projection():
    """All future changes are charged; held files remain in the current baseline."""
    maximum = PRODUCER + GUARD + WATCHER + STARTUP
    return dict(
        schema='foundation-231-99958116-prospective-lifecycle-v1',
        producer_cpus=C['PRODUCER_CPUS'], guard_cpu=C['GUARD_CPU'], watcher_cpu=C['WATCHER_CPU'],
        exclusive_cpus=C['EXCLUSIVE_CPUS'], excluded_siblings=C['SIBLINGS'],
        producer_ram_bytes=PRODUCER, scratch_tmpfs_bytes=SCRATCH,
        scratch_charged_inside_producer=True, memory_swap_max=0,
        guard_ram_bytes=GUARD, watcher_ram_bytes=WATCHER, startup_ram_bytes=STARTUP,
        candidate_total_memory_bytes=maximum,
        home_output_cap_bytes=TREE, guard_sampling_allowance_bytes=SAMPLING,
        replay_receipt_bytes=RECEIPTS, verifier_receipt_bytes=VERIFY_RECEIPTS,
        complete_future_home_bytes=TREE + SAMPLING + RECEIPTS + VERIFY_RECEIPTS,
        new_bootstrap_bytes=0, bootstrap_disk_already_held_bytes=10_205_180_990,
        prior_overlap_archive_already_held_bytes=9_825_713_675,
        held_input_policy='retain existing allocated bytes; do not add another logical payload copy',
        maximum_replay_seconds=32400, maximum_watcher_seconds=32700,
        full_poh_and_strict_must_finish_before_successor=True,
        transitions=[
            dict(phase='guarded-startup', memory_bytes=maximum,
                 cpus=C['EXCLUSIVE_CPUS'], maximum_seconds=180,
                 gate='exact source, current corrected full-roster fit, held guard and protected node exec view'),
            dict(phase='replay', memory_bytes=PRODUCER + GUARD + WATCHER,
                 cpus=C['EXCLUSIVE_CPUS'], maximum_seconds=32400,
                 gate='all six checkpoints, actual invocation progress, guard stays through physical drain'),
            dict(phase='terminal-collection', memory_bytes=GUARD + WATCHER,
                 cpus=[C['GUARD_CPU'], C['WATCHER_CPU']], maximum_seconds=300,
                 gate='PID1 success, no producer cgroup or tasks, scratch mount gone, then guard drain'),
            dict(phase='full-poh-and-strict-overlap', memory_bytes=VERIFIER + VERIFIER_CONTROL,
                 cpus=C['PRODUCER_CPUS'] + [C['WATCHER_CPU']], maximum_seconds=7200,
                 gate='separate fresh full-roster fit after exact collector and producer drain; one serial worker'),
            dict(phase='retained', memory_bytes=0, cpus=[], maximum_seconds=None,
                 gate='retain actual output and receipts; no new reservation while stopped'),
        ],
        corrected_264_memory_required_bytes=147 * GIB + 512 * MIB,
        shared_source_integration_required=True, live_fit_performed=False,
        resources_reserved=False, replay_admitted=False, publication_authorized=False,
    )


def validate(candidate):
    C['need'](candidate == projection(), 'lifecycle projection differs')
    cpu = set(candidate['exclusive_cpus']) | set(candidate['excluded_siblings'])
    for name, protected in [('E212', set(range(20, 26))), ('E264', set(range(28, 36)))]:
        physical = protected | {v + 64 for v in protected}
        C['need'](cpu.isdisjoint(physical), name + ' CPU conflict')
    C['need'](candidate['candidate_total_memory_bytes'] == 195 * GIB + 512 * MIB,
              'startup, watcher and guard must all be charged')
    return candidate


def gate_transition(phase, evidence):
    """No capacity release from exit codes alone; all booleans are strict."""
    required = {
        'terminal-collection': ['producer_pid1_success', 'producer_cgroup_absent', 'producer_tasks_absent',
                                'scratch_mount_absent'],
        'full-poh-and-strict-overlap': ['producer_pid1_success', 'producer_cgroup_absent', 'producer_tasks_absent',
                                      'scratch_mount_absent', 'guard_drained', 'collector_drained',
                                      'terminal_custody_verified', 'fresh_full_roster_fit'],
        'retained': ['verifier_pid1_success', 'verifier_cgroup_absent', 'verifier_tasks_absent',
                     'full_poh_verified', 'strict_raw_overlap_verified', 'all_ten_checkpoint_fields_verified',
                     'collector_drained'],
    }
    C['need'](phase in required, 'unknown transition')
    C['need'](all(evidence.get(key) is True for key in required[phase]), 'incomplete physical closure')
    if phase == 'retained':
        C['need'](evidence.get('full_positions') == C['POSITIONS']
                  and type(evidence.get('full_positions')) is int, 'full recording extent')
        C['need'](evidence.get('overlap_positions') == C['OVERLAP_POSITIONS']
                  and type(evidence.get('overlap_positions')) is int, 'strict overlap extent')
        C['need'](evidence.get('normalization_authorized') is False, 'no normalized comparison')
    return True
