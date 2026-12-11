"""Minimal immutable surface of the already qualified guarded start protocol.

Functions below retain their accepted donor bodies. The caller supplies only
bounded local receipt and PID 1 operations; no archived campaign import graph.
"""
import re
import os
import stat
import fcntl
from contextlib import contextmanager
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace


def operations(ops):
    return SimpleNamespace(
        props=lambda unit, fields: ops["props"](unit, ",".join(fields)),
        ref=ops["ref"],
        bound=lambda reference: ops["bound"](reference, sealed=False),
        funds=SimpleNamespace(put=ops["seal"]),
    )

# Accepted donor /var/lib/jetstreamer/horizon231-99926737-direct-controls-build-v2/epoch230_checkpoint_continuation_launch.py SHA256 c2e59448f6f918ce2e59caba3e17cd19a75de6740df41ad4bac66e2bde3e1c24
def guard_sample(ops, path):
    info = path.lstat()
    assert path.is_file() and path.resolve() == path and info.st_uid == 0 and info.st_nlink == 1
    assert not info.st_mode & 0o022, 'guard receipt is writable by another account'
    reference = ops.ref(path)
    return reference, ops.bound(reference)

def activate_guarded(kit, epoch, state, tokens, producer_unit, guard_unit, guard, template, launch,
                     props, prestart, argv, *, on_held=None, before_release=None, guard_cpuset=None,
                     active_sample=None, active_timeout=105, node_identity_path=None):
    ops, runner, startup = kit.ops, kit.replay, kit.startup
    receipts = state / 'guard-receipts'
    timer_unit = guard_unit.replace('.service', '.timer')
    startup.systemd_run(producer_unit, [*props, '--property=' + prestart], argv, '--slice=system.slice')

    def held():
        row = ops.props(producer_unit, ['InvocationID', 'ActiveState', 'SubState', 'MainPID', 'ControlPID', 'NRestarts'])
        if (row['ActiveState'], row['SubState'], row['MainPID']) == ('activating', 'start-pre', '0'):
            assert int(row['ControlPID']) > 0 and row['NRestarts'] == '0'
            return row
        return None

    prestart_owner = startup.until(held, 12)
    iid = prestart_owner['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}', iid)
    if on_held is not None:
        on_held(prestart_owner)
    plan = ops.funds.put(state / 'guard-plan.json', dict(template, invocation_id=iid))
    guard_props = ['--property=Type=oneshot', '--property=User=root', '--property=UMask=0077',
                   '--property=Restart=no', '--property=MemoryMax=1G', '--property=MemorySwapMax=0',
                   '--property=CPUQuota=100%', '--property=TasksMax=256', '--property=TimeoutStartSec=90',
                   '--property=ProtectSystem=strict', '--property=ProtectHome=read-only', '--property=PrivateNetwork=yes',
                   '--property=NoNewPrivileges=yes', '--property=CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_SYS_PTRACE',
                   '--property=AmbientCapabilities=CAP_DAC_OVERRIDE CAP_SYS_PTRACE', f'--property=ReadWritePaths={receipts}']
    if guard_cpuset is not None:
        guard_props.append(f"--property=AllowedCPUs={guard_cpuset}")
    runner.PRODUCER, runner.GUARD_UNIT, runner.TIMER, runner.RECEIPTS = producer_unit, guard_unit, timer_unit, receipts
    runner.GUARD_SHA = guard['sha256']
    startup.systemd_run(guard_unit, guard_props, [guard['path'], plan['path'], '--plan-sha256', plan['sha256'],
                        '--self-sha256', guard['sha256']], '--on-active=1s', '--on-unit-inactive=60s',
                       '--timer-property=AccuracySec=1s', '--timer-property=RandomizedDelaySec=0')

    def guard_completed():
        reading = runner.first_guard(iid, plan)
        if reading is None:
            return None
        _, sample = reading
        result = ops.props(guard_unit, ['ActiveState', 'InvocationID', 'Result', 'ExecMainStatus', 'MainPID'])
        if result['ActiveState'] != 'inactive':
            return None
        assert result['InvocationID'] == sample['guard_invocation_id'] and result['Result'] == 'success'
        assert result['ExecMainStatus'] == result['MainPID'] == '0'
        return reading, result

    (first, sample), completed = startup.until(guard_completed, 32)
    clock, next_tick = startup.until(runner.timer_ready, 10)
    assert held()['InvocationID'] == iid and sample['root_physical_observation_error'] is None
    if before_release is not None:
        before_release(prestart_owner, plan, sample, clock, next_tick)
        assert held() == prestart_owner and time.monotonic_ns() // 1000 < next_tick
    token_dir = tokens / iid
    token_dir.mkdir(mode=0o755)
    token_dir.chmod(0o755)
    token = ops.funds.put(token_dir / 'guard-admission.json', {
        'epoch': epoch, 'unit': producer_unit, 'invocation_id': iid, 'first_guard': first, 'completed_guard': completed,
        'guard_plan': plan, 'guard_timer_invocation': clock['InvocationID'], 'next_guard_monotonic_usec': next_tick,
        'admission': launch, 'publication_authorized': False,
    })

    def running():
        row = ops.props(producer_unit, ['InvocationID', 'MainPID', 'ActiveState', 'SubState', 'NRestarts', 'LoadState', 'Result'])
        if row['InvocationID'] == iid and row['ActiveState'] in ('inactive', 'failed'):
            raise RuntimeError(f"{producer_unit} invocation {iid} exited before active guard verification: {row['Result']}")
        if (row['ActiveState'], row['SubState']) != ('active', 'running'):
            return None
        pid = int(row['MainPID'])
        assert row['InvocationID'] == iid and row['NRestarts'] == '0' and pid > 0
        assert (Path('/proc') / str(pid) / 'exe').samefile(node_identity_path or argv[0])
        for path in receipts.glob('sample-*.json'):
            reference, sample = guard_sample(ops, path)
            assert sample['producer_invocation_id'] == iid and sample['plan_sha256'] == plan['sha256']
            assert sample['guard_sha256'] == guard['sha256'] and sample['trip_reason'] is None
            assert sample['producer_stop_enabled'] is True
            if sample['producer']['active'] == 'active':
                assert sample['producer']['pid'] == pid and sample['worker_observation_error'] is None
                assert sample['root_physical_observation_error'] is None
                if active_sample is None or active_sample(sample):
                    return row, pid, reference
        return None

    row, pid, active_guard = startup.until(running, active_timeout)
    assert startup.until(runner.timer_ready, 10)[0]['InvocationID'] == clock['InvocationID']
    unit = dict(unit=producer_unit, invocation_id=iid, main_pid=pid, active_state=row['ActiveState'], sub_state=row['SubState'],
                load_state=row['LoadState'], result=row['Result'], restarts=0)
    return unit, plan, token, active_guard

# Accepted donor /var/lib/jetstreamer/horizon271-external-node-v277/launch.py SHA256 67d07f05f69324d411e0101fc1003d78920a0fe9635e32e79456e90f6e567f3f
def first_guard(iid, plan):
    samples = sorted(RECEIPTS.glob("sample-*.json"),key=lambda p:p.stat().st_mtime_ns)
    if not samples:
        return None
    ref = ops.ref(samples[0])
    sample = ops.bound(ref)
    assert sample["producer_invocation_id"] == iid and sample["plan_sha256"] == plan["sha256"]
    assert sample["guard_sha256"] == GUARD_SHA and sample["trip_reason"] is None and sample["producer_stop_enabled"]
    assert (sample["producer"]["active"],sample["producer"]["sub"]) == ("activating","start-pre")
    assert sample["producer"]["cgroup"] == "/system.slice/"+PRODUCER
    return ref,sample

def timer_ready():
    state = ops.props(TIMER,["InvocationID","ActiveState","SubState","Unit"])
    assert (state["ActiveState"],state["Unit"]) == ("active",GUARD_UNIT)
    if state["SubState"] != "waiting":
        return None
    assert re.fullmatch("[0-9a-f]{32}",state["InvocationID"])
    node = "/org/freedesktop/systemd1/unit/" + re.sub("[^A-Za-z0-9]",lambda m:"_"+format(ord(m[0]),"02x"),TIMER)
    reply = subprocess.check_output(["busctl","get-property","org.freedesktop.systemd1",node,
        "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic"],text=True,timeout=8).split()
    assert reply[0] == "t"
    deadline = int(reply[1])
    return (state,deadline) if deadline>time.monotonic_ns()//1000 else None

# Accepted donor /var/lib/jetstreamer/horizon252-bootstrap-rotation-v271/launch.py SHA256 773ceadfcd184cd880cc03922db99981fd18566739e9ca142ae1bfda59b5744c
def systemd_run(unit, props, argv, *special):
    subprocess.run(["systemd-run","--quiet","--no-block","--expand-environment=no",
                    "--unit="+unit,*special,*props,"--",*argv], check=True, timeout=25)

def until(fn, timeout):
    end = time.monotonic()+timeout
    while time.monotonic()<end:
        item = fn()
        if item:
            return item
        time.sleep(0.25)
    raise TimeoutError("PID1 did not reach the expected known transition")


# Same path and issuer-before-cycle order as epoch292_ram_restore.py and
# native266_full/bounded.rs. Do not recreate or replace a missing lock here.
ISSUER_LOCK = Path('/run/horizon292-300-finite-v205-a1/issuer.lock')


def issuer_identity():
    parent = ISSUER_LOCK.parent.lstat()
    assert ISSUER_LOCK.parent.resolve() == ISSUER_LOCK.parent
    assert stat.S_ISDIR(parent.st_mode) and parent.st_uid == parent.st_gid == 0 and not parent.st_mode & 0o022
    info = ISSUER_LOCK.lstat()
    assert ISSUER_LOCK.resolve() == ISSUER_LOCK
    assert stat.S_ISREG(info.st_mode) and info.st_uid == info.st_gid == 0 and info.st_nlink == 1
    assert stat.S_IMODE(info.st_mode) == 0o644
    return info.st_dev, info.st_ino


@contextmanager
def partition_lock():
    expected = issuer_identity()
    fd = os.open(ISSUER_LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        assert (info.st_dev, info.st_ino) == expected == issuer_identity()
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert (info.st_dev, info.st_ino) == issuer_identity()
        yield
    finally:
        os.close(fd)
