"""Price and book one serial build interval for the private fifth epoch 143 node."""

import argparse
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import runpy
import select
import stat
import subprocess
import tempfile
import time


RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
SCOPE = RT / 'epoch143-fifth-hourly-20261129-v1'
OP = SCOPE / 'parent-operator-v5'
STAGE = SCOPE / 'parent-build-v1'
PRICER = RT / 'epoch169-from-73286733-20261129-v1/input-operator-v1'
SERIAL = Path('/run/lock/horizon-epoch140-suffix-compiler.lock')
REVISION = 'f102442c36d16d8b828aacf0544bf391bb678acd'
G = 1 << 30
M = 1 << 20
DISK, RETAINED, RAM, CPU = 6 * G, 256 * M, 6 * G, 1_000_000
MAX_SLICE = 25 * 60
UNIT = re.compile(r'horizon-143-fifth-parent-[0-9]+\.service')
PROPS = ('Id', 'InvocationID', 'ActiveState', 'SubState', 'MainPID', 'ControlPID', 'ExecMainPID',
         'ExecMainCode', 'ExecMainStatus', 'Result', 'ExecMainStartTimestampMonotonic',
         'ExecMainExitTimestampMonotonic', 'MemoryMax', 'MemorySwapMax', 'CPUQuotaPerSecUSec', 'ControlGroup')


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def props(unit, keys=PROPS):
    return dict(line.split('=', 1) for line in run('systemctl', 'show', '--all', '-p', ','.join(keys), '--', unit).splitlines())


def verify_source(api, source):
    need(source.resolve(strict=True) == source and source.is_dir(), 'different source checkout')
    git = ('/usr/sbin/runuser', '-u', 'sol', '--', '/usr/bin/git', '-C', str(source))
    need(run(*git, 'rev-parse', 'HEAD') == REVISION and not run(*git, 'status', '--porcelain'),
         'source is not the clean fifth-checkpoint revision')
    run(*git, 'merge-base', '--is-ancestor', REVISION, 'origin/account-updates')
    need(source.stat().st_dev == Path('/home/sol').stat().st_dev, 'source is not on HOME')
    bootstrap = RT / 'epoch143-fifth-bootstrap-20261129-v1/VERIFIED_BOOTSTRAP.json'
    previous = (RT / 'epoch143-fourth-hourly-20261128-v1/retry-v4/terminal-capture-v1'
                / 'independent-readback-1795976506243075922/ACCEPTANCE.json')
    worker = Path('/usr/local/lib/jetstreamer/deploy-epochs144-147-upgradeable-loader-20261016-v1/jetstreamer-historical-worker-v1-4-25')
    inputs = {name: api['ref'](path) for name, path in [('bootstrap', bootstrap), ('predecessor', previous), ('worker', worker)]}
    need([ref['sha256'] for ref in inputs.values()] == [
        '4be50f49c0f6599bafa8ee436f174ede508673615c57364a29501a4a8f176f12',
        'd6b85b99688895600620310d031018c1843e897bfc1f5cb3ff1e3710251abc04',
        '2cca500106d274ebfbbc8c5bfa0e6e8343cd5e41003f9e82c93282800732d8c8',
    ], 'different fifth-checkpoint input or worker evidence')
    return inputs


def image_identity(image):
    s = image.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1
         and s.st_size == DISK and s.st_blocks * 512 >= DISK and s.st_dev == Path('/home/sol').stat().st_dev,
         'wrong fixed HOME compiler image')
    need(not run('losetup', '-j', str(image)), 'compiler image already attached')
    return f'{s.st_dev}:{s.st_ino}:{s.st_size}:{s.st_uid}:{stat.S_IMODE(s.st_mode):o}:{s.st_nlink}'


def funding(api, disk_new):
    helper = runpy.run_path(str(Path(__file__).with_name('compiler_funding.py')))
    roster, room = helper['current'](api, disk_new)
    caps = dict(home=0, already_reserved_home=disk_new + RETAINED, ram=RAM, cpu=CPU)
    margins = dict(home=room['available_for_input'], ram=room['ram_after_other_bookings'] - RAM,
                   cpu=room['cpu_after_other_bookings'] - CPU)
    return dict(roster=roster, room=room, caps=caps, margins=margins,
                fits=roster['fits'] and min(margins.values()) >= 0)


def runtime(api, price, handoff_unix=None):
    timer = api['read'](price['room']['fleet'])['sole_next_timer']
    state = props(timer, ('Id', 'ActiveState', 'NextElapseUSecRealtime'))
    need(state['Id'] == timer and state['ActiveState'] == 'active', 'the accepted cadence is unavailable')
    due = int(run('date', '-u', '-d', state['NextElapseUSecRealtime'], '+%s'))
    if handoff_unix is not None:
        due = min(due, handoff_unix)
    seconds = min(MAX_SLICE, int(due - time.time()) - 60)
    need(seconds >= 180, 'insufficient build time before the handoff or cadence')
    return seconds


def existing(api):
    for directory in sorted(STAGE.glob('attempt-*'), reverse=True):
        booking = directory / 'BOOKING.json'
        if not booking.exists():
            continue
        row = api['read'](api['ref'](booking))
        unit = row['unit']
        need(UNIT.fullmatch(unit) and row['revision'] == REVISION, 'different prior compiler booking')
        state = props(unit, ('ActiveState', 'ControlGroup', 'MainPID', 'ControlPID', 'Job'))
        need(state['ActiveState'] in ('inactive', 'failed') and not state['ControlGroup'] and not state['Job']
             and state['MainPID'] == state['ControlPID'] == '0', 'prior compiler invocation is not drained')
        terminal = directory / 'NATIVE_EXIT.json'
        need(terminal.is_file(), 'reconcile the prior native compiler outcome')
        proof = api['read'](api['ref'](terminal))
        if proof['outcome'] == 'qualified':
            need(api['ref'](Path(proof['artifact']['path'])) == proof['artifact'], 'qualified compiler output changed')
            return api['ref'](terminal)
    return None


def book(api, source, inputs, price, handoff_unix=None):
    import dbus

    save, ref = api['save'], api['ref']
    need(price['fits'], 'serial build does not fit the current roster')
    runtime(api, price, handoff_unix)
    STAGE.mkdir(mode=0o700, exist_ok=True)
    s = STAGE.lstat()
    need(STAGE.resolve() == STAGE and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == 0o700
         and s.st_dev == Path('/home/sol').stat().st_dev, 'wrong HOME build scope')
    (STAGE / 'work').mkdir(mode=0o700, exist_ok=True)
    image = STAGE / 'compiler.ext4'
    if not image.exists():
        with tempfile.NamedTemporaryFile(dir=STAGE, prefix='.compiler-', delete=False) as file:
            temporary = Path(file.name)
        try:
            with temporary.open('r+b') as file:
                os.posix_fallocate(file.fileno(), 0, DISK)
            run('mkfs.ext4', '-q', '-E', 'nodiscard,lazy_itable_init=0,lazy_journal_init=0', str(temporary))
            with temporary.open('rb') as file:
                os.fsync(file.fileno())
            os.replace(temporary, image)
            fd = os.open(STAGE, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            temporary.unlink(missing_ok=True)
    identity = image_identity(image)
    latest = funding(api, 0)
    need(latest['fits'] and (latest['room']['fleet'], latest['room']['provider'], latest['room']['writer'])
         == (price['room']['fleet'], price['room']['provider'], price['room']['writer']), 'build room changed during provisioning')
    stamp = str(time.time_ns())
    directory = STAGE / ('attempt-' + stamp)
    directory.mkdir(mode=0o700)
    output = directory / 'output'
    output.mkdir(mode=0o700)
    unit = f'horizon-143-fifth-parent-{stamp}.service'
    seconds = runtime(api, latest, handoff_unix)
    script = OP / 'build.sh'
    limits = ('Restart=no', f'RuntimeMaxSec={seconds}', 'TimeoutStopSec=25', 'MemoryMax=6G',
              'MemorySwapMax=0', 'CPUQuota=100%', 'CPUQuotaPeriodSec=100ms', 'TasksMax=256',
              'PrivateMounts=yes', 'PrivateNetwork=yes', 'PrivateTmp=yes', 'ProtectSystem=strict',
              'ProtectHome=read-only', 'NoNewPrivileges=yes', 'UMask=0077', 'LimitCORE=0',
              f'ReadWritePaths={image} {output}')
    before = save(directory / 'ROSTER_BEFORE_PROVISION.json', price)
    after = save(directory / 'ROSTER_BEFORE_START.json', latest)
    booking = directory / 'BOOKING.json'
    argv = ['systemd-run', '--quiet', '--service-type=exec', '--slice=horizonaudit.slice', '--unit='+unit,
            *['--property='+value for value in limits], '--', '/bin/bash', str(script), str(booking)]
    ticket = save(booking, dict(unit=unit, revision=REVISION, source=str(source), inputs=inputs, argv=argv,
                               limits=limits, image_identity=identity, roster_before=before, roster_after=after,
                               planned_handoff_unix=handoff_unix))
    manager_bus = dbus.SystemBus(private=True)
    manager = dbus.Interface(manager_bus.get_object('org.freedesktop.systemd1', '/org/freedesktop/systemd1'),
                             'org.freedesktop.systemd1.Manager')
    try:
        run(*argv)
        manager.RefUnit(unit)
        native = props(unit)
        pid = int(native['MainPID'])
        need(pid > 1 and native['Id'] == unit and native['ActiveState'] == 'active'
             and native['ExecMainPID'] == str(pid) and native['MemoryMax'] == str(RAM)
             and native['CPUQuotaPerSecUSec'] == '1s' and native['MemorySwapMax'] == '0'
             and native['ControlGroup'] == '/horizonaudit.slice/' + unit
             and re.fullmatch('[0-9a-f]{32}', native['InvocationID']), 'wrong native compiler invocation')
        pidfd = os.pidfd_open(pid)
        try:
            need(not select.select([pidfd], [], [], 0)[0]
                 and props(unit, ('InvocationID', 'MainPID')) == {key: native[key] for key in ('InvocationID', 'MainPID')},
                 'compiler main process changed')
            armed = save(directory / 'NATIVE_BOUND.json', dict(native=native, booking=ticket, script=ref(script),
                          pidfd_bound=True, unit_reference_held=True))
        except BaseException:
            os.close(pidfd)
            raise
    except BaseException:
        try:
            run('systemctl', 'stop', '--', unit)
        finally:
            manager_bus.close()
        raise
    return (unit, seconds, pidfd, native, armed, directory, manager_bus, manager)


def finish(api, active):
    unit, seconds, pidfd, original, armed, directory, bus, manager = active
    try:
        print(json.dumps(dict(unit=unit, enrollment=armed, invocation=original['InvocationID'])), flush=True)
        if not select.select([pidfd], [], [], seconds + 35)[0]:
            run('systemctl', 'stop', '--', unit)
        for _ in range(100):
            native = props(unit)
            if native['ActiveState'] in ('inactive', 'failed') and native['MainPID'] == native['ControlPID'] == '0':
                break
            time.sleep(.1)
        need(native['ActiveState'] in ('inactive', 'failed') and native['MainPID'] == native['ControlPID'] == '0'
             and all(original[key] == native[key] for key in ('Id', 'InvocationID', 'ExecMainPID', 'ExecMainStartTimestampMonotonic'))
             and int(native['ExecMainExitTimestampMonotonic']) > int(original['ExecMainStartTimestampMonotonic']),
             'compiler terminal is absent or belongs to a different invocation')
        image_identity(STAGE / 'compiler.ext4')
        success = native['Result'] == 'success' and native['ExecMainCode'] == '1' and native['ExecMainStatus'] == '0'
        output = directory / 'output'
        artifact = None
        if success:
            verify = subprocess.run(['sha256sum', '--check', 'SHA256SUMS'], cwd=output, capture_output=True)
            if verify.returncode == 0:
                artifact = api['ref'](output / 'jetstreamer-node')
        outcome = 'qualified' if artifact else ('invalid-output' if success else native['Result'])
        receipt = api['save'](directory / 'NATIVE_EXIT.json', dict(native=native, bound=armed, artifact=artifact,
                             outcome=outcome, cache_retained=True))
        need(outcome in ('qualified', 'timeout'), 'compiler failed; ' + receipt['path'])
        return receipt
    finally:
        try:
            if not select.select([pidfd], [], [], 0)[0]:
                run('systemctl', 'stop', '--', unit)
        finally:
            os.close(pidfd)
            try:
                manager.UnrefUnit(unit)
            finally:
                bus.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('quote', 'book'))
    parser.add_argument('source', type=Path)
    parser.add_argument('--handoff-unix', type=int, metavar='TIME',
                        help='end compilation a minute before this planned registration handoff (Unix seconds)')
    opts = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and Path(__file__).resolve() == OP / 'book.py', 'use the sealed Root operator')
    path = PRICER / 'stage.py'
    with path.open('rb') as stream:
        need(file_digest(stream, 'sha256').hexdigest() == '33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00',
             'different pricing entrypoint')
    api = runpy.run_path(str(path))
    need(api['package'](PRICER)['sha256'] == '928302f392d525b952d3faf7e7f9645933d9f5da0b44faaa855710f5828f335b',
         'different pricing operator seal')
    api['package'](OP)
    inputs = verify_source(api, opts.source)
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        image = STAGE / 'compiler.ext4'
        if image.exists():
            image_identity(image)
        price = funding(api, 0 if image.exists() else DISK)
        summary = {key: price[key] for key in ('fits', 'caps', 'margins', 'room')}
        if opts.handoff_unix is not None:
            summary['maximum_slice_seconds'] = runtime(api, price, opts.handoff_unix)
        print(json.dumps(summary), flush=True)
        if opts.action == 'quote':
            return
        prior = existing(api)
        if prior:
            print(json.dumps(dict(qualified=prior)), flush=True)
            return
        with SERIAL.open('rb') as serial:
            fcntl.flock(serial, fcntl.LOCK_EX | fcntl.LOCK_NB)
        active = book(api, opts.source, inputs, price, opts.handoff_unix)
        # The current roster has no compiler member. Hold its issuance lock until
        # this bounded slice drains, with the runtime cutoff ahead of the observer.
        print(json.dumps(dict(terminal=finish(api, active))), flush=True)


if __name__ == '__main__':
    main()
