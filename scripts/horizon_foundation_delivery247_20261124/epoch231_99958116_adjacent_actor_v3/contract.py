"""Pure source contract for the next retained 231 replay; no host observations."""
from pathlib import Path
import re
import hashlib
import json

V = Path('/var/lib/jetstreamer')
STATE = V / 'horizon231-99958116-retained-runtime-dec13-v2'
ROOT = Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2')
UNIT = 'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service'
GUARD_UNIT = 'horizon-231-99958116-retained-protective-dec13-v2.service'
WATCHER = 'epoch231-99958116-retained-terminal-dec13-v2.service'
REHEARSAL = V / 'horizon231-99958116-actor-rehearsal-retry-dec13-v3'
REHEARSAL_UNIT = 'horizon-qualify-231-99958116-actor-rehearsal-retry-dec13-v3.service'
REHEARSAL_GUARD = 'horizon-231-99958116-actor-rehearsal-retry-dec13-v3-guard.service'
PRODUCER_CPUS = [16, 17, 18, 19]
GUARD_CPU, WATCHER_CPU = 26, 27
EXCLUSIVE_CPUS = [*PRODUCER_CPUS, GUARD_CPU, WATCHER_CPU]
SIBLINGS = [cpu + 64 for cpu in EXCLUSIVE_CPUS]
FIRST, LAST, BOOTSTRAP = 99_919_375, 99_958_116, 99_919_374
POSITIONS, BLOCKS, SKIPS = 38_742, 35_600, 3_142
OVERLAP_POSITIONS, OVERLAP_BLOCKS, OVERLAP_SKIPS = 30_675, 28_000, 2_675
CHECKPOINTS = [99_919_374, 99_926_737, 99_934_488, 99_941_839, 99_950_049, 99_958_116]
RAW_RANGE = [118_278_697_028, 118_376_056_735]
CHECKPOINT_FIELDS = ['accounts_hash', 'bank_hash', 'capitalization', 'last_blockhash',
                     'next_write_version', 'slot', 'slot_complete', 'tick_height',
                     'transaction_count', 'write_count']
NODE_SHA = 'b981d69a5ac573c8545d8c6e05b4dfdd13cf52d9dea6a8ca2055021de73dfb00'
WORKER_SHA = 'f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'
PARENT_REVISION = '4826f26fad5f61c30ce99925ff0ea6eaa35c0fab'
HISTORICAL_SHA = 'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
END_ACCOUNTS = 'EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY'
END_BLOCKHASH = 'HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU'


PARENT_DIR=V/'horizon231-99958116-retained-parent-build-dec13-v2'
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
CONFIRM_SOURCE=dict(path=str(PARENT_DIR/'controls/confirm.py'),sha256='d5d2d7b05151162402cb6eaf7b4e0e141cd646bd8277dfcc9fb280f0ddbad04e')
READBACK=dict(path=str(PARENT_DIR/'controls/verify-drain.py'),sha256='8584ae1d2740ce2924dcd0a4d80b7595b2f9369b020065ed8ec25f03187acb0f')
SOURCES=dict(path=str(PARENT_DIR/'controls/parent-sources.json'),sha256='36196bf2afaf0805aef3e5a5561633be8897cbba1e1cf93a3a3eddd18bd0dbf9')
SOURCE=dict(path=str(V/'horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json'),sha256='42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7')
WORKER=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20'),sha256='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773')
WORKER_DRAIN=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/worker-drain.json'),sha256='cf80c6e73d2ba20ca28cfcf6355759a270d87165d1faa29b5b7d7852ff46174b')
WORKER_RECIPE=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/controls/recipe.json'),sha256='dbccf108ae0ddf129675f76dd7618039c421c59aa89f3206608e3dbe2dca12b5')
GUARD=dict(path=str(V/'horizon229-98947168-scratch96-guard-v1/guard'),sha256='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')

VIEW = V/'horizon231-99958116-parent-view-retry-dec13-v2'
VIEW_UNIT = 'horizon-qualify-231-99958116-parent-view-retry-dec13-v2.service'
VIEW_GUARD = VIEW_UNIT.removesuffix('.service')+'-guard.service'
ACTORS = STATE/'production-v3'
NEGATIVE = V/'horizon231-99958116-workerless-retry-dec13-v3'
EOF = V/'horizon231-99958116-worker-eof-retry-dec13-v3'
PROBE = '--foundation231-parent-exec-view-reject-only'
STDERR = b'usage: 231 DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX\n'
MOUNT_SHA='158b4f3833c87439e74e26f83181788e874cbe89372c5197fec75f369feaf340'
PHASES = ('parent-view','actor-rehearsal')
NAMES = (*PHASES,'production')
KITS = dict(zip(NAMES,(VIEW,REHEARSAL,STATE)))
UNITS = dict(zip(NAMES,(VIEW_UNIT,REHEARSAL_UNIT,UNIT)))
GUARDS = dict(zip(NAMES,(VIEW_GUARD,REHEARSAL_GUARD,GUARD_UNIT)))
ACTOR_FILES = ('contract.py','startup.py','namespace.py','mount_namespace.py','actor_views.py')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def encode(x):
    return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()


def sha(x):
    return hashlib.sha256(x).hexdigest()


def ref(path,digest):
    assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)


def exact(reference,path):
    assert reference==ref(path,reference['sha256'])
    return reference


NEGATIVE_DRAIN=ref(NEGATIVE/'verified-drain.json','268923bded82a2f5f98675db1eb20e6724fab3aca2f36aa7b68a70321a881f22')
EOF_DRAIN=ref(EOF/'verified-drain.json','7d955a757859632d56c0d1efc1cf13af259382942df90e3cac85390c5da4cd35')
PROFILE=ref(STATE/'profile.json','5310d21b66eec20380c791e77283716160de967428300f872a19784a62b54e02')
PARSER=ref(STATE/'source-contract.json','ad29e133eed40c0b7139faeb6f688c89a0d864d087f864c9eb83e60f45e4e8a0')
NODE=ref(STATE/'images/jetstreamer-node',NODE_SHA)
BUILD=ref(PARENT_DIR/'output/build.json','aa060d5e94006449d47c5dd823f5911a3de22d8710d8e9be777c24bad5283e6e')
ADMISSION=ref(PARENT_DIR/'admission.json','18ade7067ef6e7f7d05c1f7f260ccae4849e79e9ed54d6f7f73ec07d9f1e5e31')
LAUNCH=ref(PARENT_DIR/'launch.json','defbb51c61dd9827c5cf35c906839a1a0cf5dc145dcb44595c9cbd4e5c546336')
IID='6c19f5aef65544bd97c3d9ef6b4d7398'
TRANSITION='b5bb99bbb392ce9b5c5d22e8dbbe0921d8bd4e354a6d02beae20257404946573'


CONFIRMED=ref(PARENT_DIR/'qualified-parent.json','59180ae3e1a6f3e90323aaae5ad565f1b4901a61eb38b547c8f2dd4ec764b379')
DRAIN=ref(PARENT_DIR/'verified-drain.json','d2938556e495fd423053240bcea943ce2243e6ddaeb1de87f7273ffe1252d7c8')
POST=ref(PARENT_DIR/'readback-admission.json','c0ee78daf78dfbff88a4be61fedf66ab513dae0c78b88baa38de36c702959e08')
COMPANION=ref('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-confirm-scope-v1047-v2.py',
              '2e5636476ef329b2667ae1377cff7627491f736f7dfcdaa7a4f582eb2998427b')
READ_IID='cf5294821c744bbd8d80e12cdff02265'
EVIDENCE=dict(confirmation=CONFIRMED,original_confirm=CONFIRM_SOURCE,scope_confirm=COMPANION,readback=READBACK,
              readback_admission=POST,readback_invocation=READ_IID,drain=DRAIN)


def budget(phase):
    assert phase in PHASES
    parent = phase==PHASES[0]
    cpus = [16,17] if parent else EXCLUSIVE_CPUS
    return dict(cpus=cpus,siblings=[k+64 for k in cpus],
                ram_bytes=(3 if parent else 195)*(1<<30)+(512<<20),
                home_bytes=(512<<20) if parent else 26038239232,
                producer_cpus=[16] if parent else PRODUCER_CPUS,guard_cpu=17 if parent else GUARD_CPU,
                producer_memory_bytes=(2 if parent else 192)<<30,guard_bytes=1<<30,
                controller_bytes=512<<20,watcher_bytes=0 if parent else 2<<30,
                root_cap=(64<<20) if parent else 20<<30,runtime_seconds=90,swap_bytes=0)


def profile(p):
    assert p['schema']=='foundation-231-99958116-retained-retry-candidate-v2'
    assert (p['unit'],p['guard_unit'],p['watcher_unit'])==(UNIT,GUARD_UNIT,WATCHER)
    assert p['run_root']==str(ROOT) and p['state_dir']==str(STATE) and p['source']==SOURCE
    assert p['parent_confirmation']==CONFIRMED and p['scope_confirmation']==EVIDENCE
    assert p['workerless_fixture']==NEGATIVE_DRAIN and p['zero_frame_eof_fixture']==EOF_DRAIN
    assert p['node']==NODE and p['node_copy_source']==ref(PARENT_DIR/'output/jetstreamer-node',NODE_SHA)
    assert p['compiled_parent']==dict(admission=ADMISSION,launch=LAUNCH,build=BUILD,invocation=IID,revision=PARENT_REVISION)
    assert p['worker']==ref(NEGATIVE/'images/jetstreamer-historical-worker-v1-6-20',WORKER_SHA)
    assert p['worker_execution_route']==dict(method='parent-hash-copy-then-exec',source_mount_noexec=True,
        parent_revision=PARENT_REVISION,parent_historical_sha256=HISTORICAL_SHA,
        qualification=p['zero_frame_eof_fixture'],scratch_tmpfs_bytes=96<<30)
    assert p['qualified_mount_helper']==ref(EOF/'mount_namespace.py',MOUNT_SHA)
    assert p['node_plan_inputs']['worker']==p['worker'] and p['guard']==GUARD
    assert p['checkpoint_slots']==CHECKPOINTS and p['verification']['checkpoint_slots']==CHECKPOINTS[1:-1]
    assert (p['first_slot'],p['last_slot'],p['positions'],p['blocks'],p['skips'])==(FIRST,LAST,POSITIONS,BLOCKS,SKIPS)
    v=p['verification']
    assert (v['full_positions'],v['full_blocks'],v['full_skips'])==(POSITIONS,BLOCKS,SKIPS)
    assert (v['strict_positions'],v['strict_blocks'],v['strict_skips'])==(OVERLAP_POSITIONS,OVERLAP_BLOCKS,OVERLAP_SKIPS)
    assert v['all_ten_checkpoint_fields_required'] is v['all_record_fields_required'] is True
    assert v['raw_write_range']==RAW_RANGE and v['normalization_authorized'] is False
    assert sha(encode(v))=='8cf2ea754d4e30899c3db1f6e2bdb00a26ef7dd6799ff2d120701d29002b9e2d'
    assert sha(encode(p['strict_overlap']))=='e6cb37d96fdab391bf7f277627f2a2b996389a76e96956c42af8c528a4986d16'
    assert p['strict_overlap_required_positions']==OVERLAP_POSITIONS
    assert p['epoch']==231 and p['bootstrap_slot']==BOOTSTRAP
    assert (p['producer_cpus'],p['guard_cpu'],p['watcher_cpu'])==('16-19',GUARD_CPU,WATCHER_CPU)
    assert p['exclusive_cpus']=='16-19,26-27,80-83,90-91'
    assert p['expected_terminal_accounts_hash']==END_ACCOUNTS and p['expected_terminal_blockhash']==END_BLOCKHASH
    assert p['archive']==str(ROOT/'output/epoch-231-slots-99919375-99958116.jet')
    assert p['lifecycle']['exclusive_cpus']==EXCLUSIVE_CPUS and p['lifecycle']['excluded_siblings']==SIBLINGS
    assert p['lifecycle']['candidate_total_memory_bytes']==budget(PHASES[1])['ram_bytes']
    assert p['lifecycle']['complete_future_home_bytes']==budget(PHASES[1])['home_bytes']
    rows=p['readonly_bindings']
    assert [r['kind'] for r in rows]==['index']*3+['snapshot']+['metadata']*12+['node','worker']
    assert len({(r['device'],r['inode']) for r in rows})==len({r['destination'] for r in rows})==18
    assert rows[-2]['path']==str(NEGATIVE/'images/jetstreamer-node')
    assert rows[-2]['sha256']==NODE_SHA and rows[-2]['size']==p['node_copy_bytes']>0
    assert rows[-1]['sha256']==WORKER_SHA and rows[-1]['path']==p['worker']['path']
    assert all(r['uid']==0 and not r['mode']&0o222 for r in rows)
    assert p['replay_admitted'] is p['publication_authorized'] is p['live_fit_performed'] is False
    assert sha(encode(p))==PROFILE['sha256']
    return p


def rejection(source,p):
    assert sha(encode(source))==PARSER['sha256']
    assert source['schema']=='foundation-231-99958116-parent-rejection-source-v1'
    assert source['parent_confirmation']==p['parent_confirmation'] and source['parent_revision']==PARENT_REVISION
    assert source['parent_sha256']==NODE_SHA and source['argv_tail']==[PROBE]
    assert source['expected_exit_code']==2 and source['stderr_sha256']==sha(STDERR)
    assert source['stdout_bytes']==0 and source['plan_opened'] is source['normal_initialization_reached'] is False
    assert source['worker_started'] is source['replay_started'] is source['publication_authorized'] is False


def guard_plan(phase,iid,minimum):
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16) and type(minimum) is int and minimum>0
    return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNITS[phase],invocation_id=iid,
        filesystem='/home/ubuntu',minimum_free_bytes=minimum,worker_root=str(ROOT),
        maximum_root_physical_bytes=budget(phase)['root_cap'] if phase in PHASES else 20<<30,
        maximum_worker_vmas=3500000,receipt_directory=str(KITS[phase]/'guard'))


def accepted(phase,result,pin,node,actor=None):
    assert phase in PHASES and result['phase']==phase
    assert result['schema']==('foundation-231-99958116-retry-exec-verdict-v2' if phase==PHASES[0] else 'foundation-231-99958116-retry-exec-verdict-v3')
    assert result['accepted'] is True and result['profile']==pin and result['node_exec_binding']==node
    assert result['source_mounts_noexec'] is result['parent_view_exec_proven'] is True
    assert result['producer_drained'] is result['guard_drained'] is result['mounts_drained'] is True
    assert result['original_view_count']==18 and result['guard_kept_until_physical_drain'] is True
    assert result['production_actor_qualified'] is (phase==PHASES[1])
    assert result['replay_started'] is result['worker_started'] is result['publication_authorized'] is False
    assert result['unit']==UNITS[phase] and result['guard_unit']==GUARDS[phase]
    assert result['guarded_profile']['exclusive_cpus']==EXCLUSIVE_CPUS
    assert result['replay_admitted'] is False and result['scope_confirmation']==EVIDENCE
    assert result['same_pid_exec'] is True and result['parent_sha256']==NODE_SHA and result['parser_exit']==2
    assert re.fullmatch('[a-f0-9]{32}',result['invocation_id']) and int(result['invocation_id'],16)
    assert result['actor']['path']==str(VIEW/'view.py' if phase==PHASES[0] else ACTORS/'startup.py')
    if actor is not None:
        assert result['actor']==actor
    return result


ORIGINAL_REHEARSAL=V/'horizon231-99958116-actor-rehearsal-retry-dec13-v2'
VIEW_VERIFIED=ref(VIEW/'verified-drain.json','be922aaaa76c28d0ce425ae416f1658dafb8ebec938f4b87c72a1450e16a3a22')
ORIGINAL_ACCEPTED=ref(ORIGINAL_REHEARSAL/'accepted-actor.json','2699501406da5ea36609dd77c66576c2e29bf43d5451c4188ca2b875f165ebfe')
ORIGINAL_REQUEST=ref(ORIGINAL_REHEARSAL/'request.json','565a99595cca499a6d1ec575fc0eb2111e8a20af354afabeba0aad4a1b4e0fb4')
ADJACENT='jetstreamer-epoch231-adjacent-admission-v1'
PLAN='jetstreamer-private-epoch231-adjacent-plan-v1'
INPUTS={'predecessor_terminal','predecessor_verification','snapshot','worker','genesis','index_projection','hourly_source'}
FIELDS={'schema','admission','node_sha256','producer_unit','run_root','minimum_free_bytes'}|INPUTS


def node_plan(p,admission,floor):
    profile(p)
    exact(admission,STATE/'admitted/admission.json')
    assert type(floor) is int and 0<floor<1<<64
    inputs=p['node_plan_inputs']
    assert set(inputs)==INPUTS
    assert inputs['worker']==p['worker'] and inputs['hourly_source']==SOURCE
    for row in inputs.values():
        path=Path(row['path'])
        assert path.is_absolute() and not path.is_relative_to(ROOT)
        exact(row,path)
    return dict(inputs,schema=PLAN,producer_unit=UNIT,run_root=str(ROOT),admission=admission,
                node_sha256=NODE_SHA,minimum_free_bytes=floor)


def adjacent(p,ref,a,plan,now):
    # Match the retained feature's AdjacentPlan (deny_unknown_fields).
    # Free space is independently checked by the native quote and twice by the node.
    assert a['schema']==ADJACENT and a['epochs']==[231] and type(a['epochs'][0]) is int
    assert a['producer_unit']==UNIT and a['guard_unit']==GUARD_UNIT and a['run_root']==str(ROOT)
    assert a['profile']==PROFILE and a['boot_id']==BOOT
    assert a['admitted'] is a['replay_admitted'] is True and a['publication_authorized'] is False
    assert a['complete_fleet_and_century_floor_bound'] is a['actual_guard_and_owner_qualified'] is True
    assert (a['first_slot'],a['last_slot'],a['scratch_mount_bytes'])==(FIRST,LAST,96<<30)
    assert all(type(a[k]) is int for k in ('first_slot','last_slot','scratch_mount_bytes'))
    assert a['node_sha256']==NODE_SHA and a['worker_sha256']==WORKER_SHA
    assert a['parent_view']==VIEW_VERIFIED and a['previous_actor']==ORIGINAL_ACCEPTED
    assert type(now) is type(a['recorded_unix_seconds']) is int
    assert 0<=now-a['recorded_unix_seconds']<=900
    assert set(plan)==FIELDS and encode(plan)==encode(node_plan(p,ref,a['minimum_free_bytes']))
    assert len(encode(a))<=1<<20 and len(encode(plan))<=1<<20
    assert sha(encode(a))==ref['sha256']
    for name in ('hourly_source','index_projection','snapshot','worker'):
        assert a[name+'_sha256']==plan[name]['sha256']
    for name in ('predecessor_terminal','predecessor_verification'):
        assert a[name]==plan[name]
