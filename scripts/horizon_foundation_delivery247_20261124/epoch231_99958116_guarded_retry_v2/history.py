"""Validate closed, immutable E231 evidence without changing or reusing any old attempt."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.name == 'epoch231_99958116_guarded_retry_v2'
OLD = HERE.with_name('epoch231_99958116_namespace_joint_v1014_eof_v6') if CHECKOUT else HERE
F = runpy.run_path(str(OLD/'failure_policy.py'))
M = runpy.run_path(str(HERE/'common.py'))
V = M['V']
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
INCIDENT = AUDIT/'incident-063016-v1034-dec13-v1'
STATE = V/'horizon231-99958116-retained-runtime-dec12-v1'
EOF = V/'horizon231-99958116-worker-eof-joint-dec12-v6'
ORIGINAL = '14166ff3fae64a5ebde694fc14d613bf'
REPLACEMENT = '395168080ee54d11a77d4e3a43fbe519'
OLD_NODE = 'fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987'
OLD_UNIT = 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
OLD_ROOT = '/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1'


def pin(path, digest):
    assert path.is_absolute() and M['digest'](digest)
    return dict(path=str(path), sha256=digest)


REFS = {
    'registration': pin(STATE/'cadence-registration.json', '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8'),
    'profile': pin(STATE/'profile.json', '591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313'),
    'startup': pin(STATE/'admitted/startup.json', '7820fd2d1fa1fef50c94e5ae2f43a1cf2b8639bb315776b09b9771413425b27b'),
    'incident': pin(INCIDENT/'incident.json', '1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872'),
    'guards': pin(INCIDENT/'orphan-guards-drain.json', '63c6c51c787aa9f6da5bb13c40f38faa4f0313c9391ac92636a83e8fe6154284'),
    'noexec': F['NEGATIVE'],
    'eof_refusal': F['FAILURE'],
    'eof': pin(EOF/'verified-drain.json', 'e6506598afee50e5c4a58ae14f280d79b766e8456a4c9ac455683a00fbcaa3fd'),
    'scope': pin(EOF/'scope.json', '74f603b0705353e523c70613637a3640890ffb8e389716bf9e2f85dad69c4305'),
    'actor': pin(V/'horizon231-99958116-production-actor-qualification-dec13-v3/accepted-actor.json',
                 '6f97a9cfa88858b7754808cfed29e3e4927a7a843ba11f75f9a87e3ac92365ec'),
    'refusal1': pin(AUDIT/'231-startup-refusal-v1023-dec13-v1.json', '0750a29c0215d89ce1c4f1f5d1f3ed9f1cc7b5b42a055487fa76b72387cf785f'),
    'refusal2': pin(AUDIT/'231-startup-refusal-v1024-dec13-v2.json', 'e2e834df65c61003080531f2ab74fe3b20a2273417b5aeabbc678a1a0c47aa71'),
    'view': pin(V/'horizon231-99958116-parent-exec-view-dec12-v3/verified-drain.json',
                '850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1'),
}


def validate(read=M['bound']):
    data = {name: read(r) for name, r in REFS.items()}
    event = data['incident']
    interrupted = event['epochs']['231']
    reg, startup, profile = data['registration'], data['startup'], data['profile']
    assert event['all_interrupted_drained'] is True and event['guard_drain'] == REFS['guards']
    assert event['verification_accepted'] is event['publication_authorized'] is False
    assert interrupted['registration'] == REFS['registration']
    assert interrupted['original_iid'] == reg['invocation_id'] == ORIGINAL
    assert interrupted['replacement_iid'] == REPLACEMENT
    assert interrupted['physically_drained'] is interrupted['guard_drained'] is True
    assert interrupted['publication_authorized'] is False
    assert interrupted['unit'] == reg['unit'] == profile['unit'] == OLD_UNIT != M['UNIT']
    assert reg['run_root'] == profile['run_root'] == OLD_ROOT != str(M['ROOT'])
    assert reg['startup_scope'] == REFS['startup'] and reg['profile'] == startup['production_profile'] == REFS['profile']
    guard = data['guards']['guards']['231']
    assert guard['registration'] == REFS['registration'] and guard['timer_after']['ActiveState'] == 'inactive'
    for row in [interrupted['exit_properties'], interrupted['watcher']['exit_properties'],
                interrupted['dispatch']['exit_properties'], guard['guard_after']]:
        assert row['MainPID'] == row['ControlPID'] == '0' and row['ControlGroup'] == row['Job'] == ''
        assert row['ActiveState'] == 'failed' and row['Result'] == 'exit-code' and row['ExecMainStatus'] == '1'
    assert interrupted['exit_properties']['InvocationID'] == REPLACEMENT
    assert profile['workerless_fixture'] == data['eof']['negative'] == REFS['noexec']
    assert profile['zero_frame_eof_fixture'] == REFS['eof']
    assert profile['namespace_scope'] == data['eof']['scope'] == REFS['scope']
    assert data['eof']['prior_eof_failure'] == F['validate'](data['eof_refusal'])
    for phase in ['noexec','eof']:
        row=data[phase]
        assert row['producer_drained'] is row['guard_drained'] is row['scratch_drained'] is True
        assert row['replay_admitted'] is row['publication_authorized'] is False
    scope = data['scope']['profile']
    assert profile['readonly_bindings'] == scope['file_bindings'] and len(scope['file_bindings']) == 18
    assert profile['metadata'] == scope['metadata'] == M['metadata_refs']()
    assert profile['worker'] == scope['worker'] and profile['worker']['sha256'] == M['G']['WORKER']['sha256']
    assert profile['node']['sha256'] == scope['node']['sha256'] == OLD_NODE
    assert profile['source'] == M['G']['SOURCE']
    assert startup['production_namespace_qualification'] == REFS['actor']
    actor = data['actor']
    assert actor['profile'] == REFS['profile'] and actor['actor'] == startup['actor']
    assert actor['actor']['sha256'] == '92175ffbf37ff99a815084fd9ae0869f6d1beaea4d5b1dcbe2fe9b013b50855e'
    assert startup['mount_helper']['sha256'] == data['eof']['mount_helper']['sha256'] == M['MOUNT_SHA']
    assert actor['prior_failed_attempt'] == REFS['refusal2']
    assert data['refusal2']['original_failure'] == REFS['refusal1']
    for row in (data['refusal1'],data['refusal2']):
        assert row['physically_drained'] is row['guard_drained'] is row['timer_inactive'] is True
        assert row['startup_accepted'] is row['publication_authorized'] is row['replay_started'] is False
    assert actor['parent_view'] == REFS['view'] and actor['original_view_count'] == 18
    for row in (actor,data['view']['verdict']):
        assert row['accepted'] is row['source_mounts_noexec'] is row['parent_view_exec_proven'] is True
        assert row['producer_drained'] is row['guard_drained'] is row['mounts_drained'] is True
        assert row['node_exec_binding'] == startup['node_exec_binding']
        assert row['replay_started'] is row['publication_authorized'] is False
    assert actor['production_actor_qualified'] is True and data['view']['verdict']['production_actor_qualified'] is False
    return REFS
