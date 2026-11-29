"""Authenticate closed fourth-interval custody and the separate fifth build runway."""

from hashlib import file_digest
import json
from pathlib import Path
import stat
import subprocess


RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
FOURTH = RT / 'epoch143-fourth-hourly-20261128-v1/retry-v4'
FIFTH = RT / 'epoch143-fifth-hourly-20261129-v1'
CAPTURE = FOURTH / 'terminal-capture-v1'
READBACK = CAPTURE / 'independent-readback-1795976506243075922'
RUN = Path('/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1')
INPUT = Path('/home/sol/.jetstreamer-private/epoch143-fifth-input-20261129-v1')
UNIT = 'horizon-qualify-143-fourth-hourly-20261128-v1.service'
GUARD = 'horizon-guard-143-fourth-hourly-20261128-v4'
NEXT = 'horizon-qualify-143-fifth-hourly-20261129-v1.service'
IID = '379ae43bb99f4d03bdd925547a831ab5'
GIB = 1 << 30
COMPILER = 6 * GIB + (256 << 20)
CONTROL = 64 << 20
PINS = {
    'closure': (CAPTURE / 'POST_EXIT_CLOSURE.json', '758c9239bd04aad19b3640c5cf588faf67645c91f7a71ba3901b1134ac1dc690'),
    'acceptance': (READBACK / 'ACCEPTANCE.json', 'd6b85b99688895600620310d031018c1843e897bfc1f5cb3ff1e3710251abc04'),
    'bootstrap': (RT / 'epoch143-fifth-bootstrap-20261129-v1/VERIFIED_BOOTSTRAP.json', '4be50f49c0f6599bafa8ee436f174ede508673615c57364a29501a4a8f176f12'),
    'compiler_operator': (FIFTH / 'parent-operator-v1/deployment-seal-receipt.json', '5354fd4cbf4fb054b1b76b26dc7bd222ba97444474fa5b085c6b837403a9a537'),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def reference(path):
    path = Path(path)
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
         'invalid custody file ' + str(path))
    with path.open('rb') as source:
        return dict(path=str(path), sha256=file_digest(source, 'sha256').hexdigest())


def read(pin):
    path = Path(pin['path'])
    need(reference(path) == pin, 'changed custody evidence ' + str(path))
    return json.loads(path.read_bytes())


def pinned(name):
    path, digest = PINS[name]
    pin = dict(path=str(path), sha256=digest)
    return pin, read(pin)


def native_idle(unit):
    p = subprocess.run(['/usr/bin/systemctl', 'show', '--all', '-p',
                        'Id,ActiveState,MainPID,ControlPID,ControlGroup,InvocationID,Job', '--', unit],
                       check=False, text=True, capture_output=True, timeout=15)
    row = dict(line.split('=', 1) for line in p.stdout.splitlines())
    need(p.returncode in (0, 4) and row['Id'] == unit and row['ActiveState'] in ('inactive', 'failed')
         and not row['Job'] and not row.get('ControlGroup')
         and row.get('MainPID', '0') == row.get('ControlPID', '0') == '0'
         and not (Path('/sys/fs/cgroup/system.slice') / unit).exists(), 'native scope has not drained ' + unit)
    return row


def physical(path):
    return int(subprocess.check_output(['/usr/bin/du', '-sx', '-B1', str(path)],
                                       text=True, timeout=20).split()[0])


def measure(owner):
    """Resolve exact closure, actual retaining bytes and the pending fifth compiler allocation."""
    closure_pin, closure = pinned('closure')
    acceptance_pin, accepted = pinned('acceptance')
    bootstrap_pin, bootstrap = pinned('bootstrap')
    operator_pin, operator = pinned('compiler_operator')
    units = (UNIT, GUARD + '.service', GUARD + '.timer', NEXT)
    before = {name: native_idle(name) for name in units}
    actor = read(closure['actor'])
    plan = read(actor['guard_plan'])
    event = closure['native_exit']
    need(owner['phase'] == 'drained' and owner['iid'] == IID and owner['actor'] == closure['actor']
         and closure['cgroups_drained'] and not closure['resource_credit_bytes']
         and closure['producer_invocation_id'] == actor['producer_invocation_id'] == plan['invocation_id'] == IID
         and event['UNIT'] == actor['unit'] == plan['unit'] == owner['unit'] == UNIT
         and event['INVOCATION_ID'] == IID and event['_PID'] == '1' and event['_UID'] == '0'
         and event['MESSAGE_ID'] == '7ad2d189f7e94e70a38c781354912448'
         and plan['worker_root'] == str(RUN) and plan['receipt_directory'] == str(FOURTH / 'guard-receipts')
         and plan['maximum_root_physical_bytes'] == 60 * GIB
         and accepted['reader_drained'] and accepted['producer_invocation_id'] == IID
         and accepted['terminal_slot'] == closure['terminal_slot'] == bootstrap['slot'] == 61_808_486
         and accepted['output_slot_start'] == 61_801_663 and accepted['output_slot_count'] == 6_824
         and not any((accepted['publication_authorized'], closure['archive_publication_authorized'],
                      bootstrap['archive_publication_authorized'], accepted['resource_credit_bytes'])),
         'different or incomplete fourth checkpoint closure')
    validation = read(accepted['independent_validation'])
    archive = Path(accepted['archive']['path'])
    s = archive.lstat()
    n = closure['archive']
    need(archive.parent == RUN and archive.resolve() == archive and stat.S_ISREG(s.st_mode) and s.st_nlink == 1
         and (s.st_dev, s.st_ino, s.st_size, s.st_blocks * 512) == (n['device'], n['inode'], n['bytes'], n['allocated_bytes'])
         and s.st_size == accepted['archive_bytes'] and n['path'] == str(archive)
         and accepted['archive']['sha256'] == n['sha256_from_native_segment'] == validation['archive_sha256']
         and accepted['segment_manifest'] == closure['segment']
         and reference(closure['segment']['path']) == closure['segment']
         and not archive.with_suffix('.jet.sha256').exists(), 'fourth archive custody changed')

    receipt = read(bootstrap['intake'])
    snapshots = sorted(INPUT.glob('intake/snapshot-61808486-*.tar.zst'))
    need(len(snapshots) == 1 and bootstrap['bytes'] == 2_453_854_177 and receipt['generation'] == 1_634_786_654_834_209,
         'the one local fifth bootstrap is unavailable')
    snapshot = snapshots[0]
    i = snapshot.lstat()
    need(snapshot.resolve() == snapshot and stat.S_ISREG(i.st_mode) and i.st_nlink == 1 and i.st_size == bootstrap['bytes']
         and str(snapshot) == receipt['destination'] and bootstrap['sha256'] == receipt['file']['sha256']
         and (i.st_dev, i.st_ino, i.st_size, stat.S_IMODE(i.st_mode), i.st_uid, i.st_mtime_ns) == tuple(
             receipt['file'][key] for key in ('device', 'inode', 'size', 'mode', 'uid', 'mtime_ns'))
         and operator['destination'] == str(FIFTH / 'parent-operator-v1'), 'different pending compiler or payload')
    for member in operator['members']:
        path = Path(operator['destination']) / member['name']
        need(reference(path)['sha256'] == member['sha256'], 'changed pending compiler recipe')

    tree = physical(RUN)
    boot_tree = physical(INPUT)
    control = physical(FOURTH)
    compiler_image = FIFTH / 'parent-build-v1/compiler.ext4'
    compiler_allocated = 0
    if compiler_image.exists():
        status = compiler_image.lstat()
        need(compiler_image.resolve() == compiler_image and stat.S_ISREG(status.st_mode) and status.st_uid == 0
             and status.st_nlink == 1 and status.st_size == 6 * GIB and status.st_blocks * 512 >= status.st_size
             and status.st_dev == RUN.stat().st_dev, 'pending compiler image lacks fixed HOME allocation')
        compiler_allocated = status.st_size
    need(tree >= s.st_blocks * 512 and boot_tree >= i.st_blocks * 512 and tree < 60 * GIB
         and before == {name: native_idle(name) for name in units}, 'custody moved during measurement')
    return dict(schema='horizon-143-fifth-preparation-runway-v1', closure=closure_pin, acceptance=acceptance_pin,
                bootstrap=bootstrap_pin, compiler_operator=operator_pin, native=before,
                closed_fourth_tree_bytes=tree, archive_bytes=s.st_blocks * 512,
                closed_fourth_controls_bytes=control, fifth_bootstrap_tree_bytes=boot_tree,
                fifth_bootstrap_allocated_bytes=i.st_blocks * 512, future_bootstrap_bytes=0,
                physical_compiler_bytes=compiler_allocated, future_compiler_bytes=COMPILER - compiler_allocated,
                future_control_bytes=CONTROL, future_home_bytes=COMPILER - compiler_allocated + CONTROL,
                fifth_replay_admitted=False, resource_credit_bytes=0)
