"""Install the lineage-aware dispatch into the already-armed epoch 296 selector."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

BASE = Path('/var/lib/jetstreamer')
STATE = BASE / 'horizon296-retained-prefix-selection-v3'
HOLDER_STATE = BASE / 'horizon296-retained-prefix-restore-v2'
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
EVENT = STATE / 'cadence-lineage-install-v3.json'
UNIT = 'checkpoint-foundation-296-select-v3.service'
WATCHER = 'checkpoint-foundation-296-select-v3.path'
HOLDER = 'foundation-296-retained-prefix-restore-v2.service'
SELECTOR = 'foundation-296-retained-prefix-selection-v3.service'
CADENCE = 'foundation-publication-cadence-v222.service'
TIMER = 'foundation-publication-cadence-v222.timer'
RELEASE = BASE / 'horizon-foundation-v856-native-recovery-v2/acceptance.json'
RELEASE_SHA = '3f179d8e1e103721cf9cd334886624235425d1344b04a5c27ef3a4241172ca13'
NATIVE266 = BASE / 'horizon266-window-115114663-retained-fleet-v1/acceptance.json'
NATIVE229 = BASE / 'horizon229-98977566-trace-fleet-v1/acceptance.json'
NATIVE_V858 = BASE / 'horizon-foundation-v858-native-recovery-v1/acceptance.json'
NATIVE_V858_V2 = BASE / 'horizon-foundation-v858-native-recovery-v2/acceptance.json'
SCRIPT_SHA = '814127908542703d97a9876964237d6ceab4068a2befd77987d5700f8d80fa14'
TARGET = STATE / 'select-cadence-native-descendants-v4.py'
UNIT_DIR = Path('/etc/systemd/system')
FRAGMENT = UNIT_DIR / UNIT
DROPIN_DIR = UNIT_DIR / (UNIT + '.d')
DROPIN = DROPIN_DIR / '93-native-cadence-lineage.conf'
COMMAND = f'/usr/bin/python3 -B {TARGET} dispatch'
DROPIN_BODY = f'[Service]\nExecStart=\nExecStart={COMMAND}\n'.encode()


def run(*command, timeout=45):
    return subprocess.check_output(command, timeout=timeout, text=True)


def props(unit, fields):
    return dict(line.split('=', 1) for line in run('systemctl','show','-p',fields,unit).splitlines())


def cadence_snapshot():
    snapshot = props(CADENCE, 'InvocationID,ExecStart,ExecStartPost,OnSuccess,ActiveState,Job,Result')
    for key in ('ExecStart', 'ExecStartPost'):
        # Reload preserves configured argv but clears completed ExecStart metadata.
        snapshot[key] = [item.split(' ;', 1)[0] for item in snapshot[key].split('argv[]=')[1:]]
    snapshot['OnSuccess'] = sorted(snapshot['OnSuccess'].split())
    return snapshot


def ref(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def publish(path, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        os.fchmod(temp.fileno(), mode)
        os.fsync(temp.fileno())
        os.link(temp.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return ref(path)


def idle(restored):
    worker = props(SELECTOR, 'ActiveState,Job,MainPID')
    assert worker == {'ActiveState':'inactive','MainPID':'0','Job':''},worker
    dispatch = props(UNIT, 'ActiveState,Job,MainPID,Result,InvocationID')
    assert not dispatch['Job'] and dispatch['MainPID'] == '0', dispatch
    assert (dispatch['ActiveState'],dispatch['Result']) in (
        ('inactive','success'), ('failed','exit-code')), dispatch
    receipt = HOLDER_STATE / 'restored.json'
    observed = ref(receipt) if receipt.exists() else None
    assert observed == restored, observed
    if dispatch['ActiveState'] == 'failed':
        assert restored is not None and dispatch['InvocationID']
    assert not any((STATE/name).exists() for name in ('admission.json','launch.json','opened.json','completion.json','drain.json'))
    return dispatch


def main():
    assert os.geteuid()==0 and __debug__
    os.umask(0o077)
    directory=Path(__file__).resolve().parent
    candidate = directory/'select-native-descendants.py'
    source = candidate.read_bytes()
    assert hashlib.sha256(source).hexdigest()==SCRIPT_SHA and ref(RELEASE)['sha256']==RELEASE_SHA
    prior_ref = ref(EVENT)
    assert prior_ref['sha256'] == '7596b226969117a4087c78f17bc2c37d91e2b1ee18caed551716c428f05c9859'
    previous = json.loads(EVENT.read_bytes())
    assert previous['selector_started'] is previous['publication_authorized'] is False
    for pin in (previous['script'],previous['dropin'],previous['static_with_live_holder']['original_build']['original_image']):
        assert ref(Path(pin['path'])) == pin
    cadence = cadence_snapshot()
    static = json.loads(run('/usr/bin/python3','-IB',str(candidate),'static'))
    release = Path(static['release']['path'])
    assert release in (RELEASE, NATIVE266, NATIVE229, NATIVE_V858, NATIVE_V858_V2) and static['release'] == ref(release)
    binding = json.loads(release.read_bytes())['binding']['path']
    assert cadence['ExecStart'] == [f'/usr/bin/python3 -B {binding} run'] and (cadence['ActiveState'],cadence['Job'],cadence['Result']) == (
        'inactive','','success')
    holder_fields='ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax'
    holder=props(HOLDER,holder_fields)
    assert holder['ActiveState']=='active' and holder['InvocationID']=='8b462f6da254460bb4a41e5f5bc652fc'
    watcher=props(WATCHER,'ActiveState,InvocationID,Unit')
    timer=props(TIMER,'ActiveState,InvocationID,Unit')
    timer_boundary=props(TIMER,'LastTriggerUSec,NextElapseUSecMonotonic')
    assert watcher==previous['watcher'] and timer==previous['timer']
    before=props(UNIT,'ExecStart')['ExecStart']
    assert f"{previous['script']['path']} dispatch ;" in before
    quote_path = BASE / f"horizon262-foundation-roster-296-select-v3-native-lineage-{time.time_ns()}"
    quote = json.loads(run('/usr/bin/python3','-IB',str(candidate),'quote',str(quote_path),timeout=75))
    assert quote['fits'] and quote['release'] == ref(release) and not quote['admitted']
    assert quote['holder'] == ref(HOLDER_STATE/'launch.json')
    restore = quote['restored']
    if restore is not None:
        assert restore['path'] == str(HOLDER_STATE/'restored.json')
    with (CONTROL/'cycle.lock').open('rb') as cycle, (STATE/'dispatch.lock').open('a') as dispatch:
        fcntl.flock(cycle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fcntl.flock(dispatch,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old_dispatch = idle(restore)
        assert cadence_snapshot() == cadence
        assert props(HOLDER,holder_fields) == holder
        assert time.time() - json.loads(Path(quote['census']['path']).read_bytes())['recorded_unix_seconds'] < 60
        new=ref(TARGET) if TARGET.exists() else publish(TARGET,source,0o400)
        assert TARGET.stat().st_uid==0 and TARGET.stat().st_mode & 0o777==0o400
        assert new['sha256']==SCRIPT_SHA
        result=json.loads(run('/usr/bin/python3','-I',str(TARGET),'static'))
        assert result['release']==ref(release) and result['restored'] == restore and result['admitted'] is False
        assert result['holder']==ref(HOLDER_STATE/'launch.json')
        assert previous['holder']=={key:holder[key] for key in previous['holder']}
        DROPIN_DIR.mkdir(mode=0o755,exist_ok=True)
        with tempfile.TemporaryDirectory() as temp:
            sample=Path(temp)/UNIT
            old = FRAGMENT.read_text()
            assert old.count('ExecStart=') == 1
            original, = (line for line in old.splitlines() if line.startswith('ExecStart='))
            sample.write_text(old.replace(original, 'ExecStart='+COMMAND))
            assert COMMAND in sample.read_text()
            run('systemd-analyze','verify',str(sample))
        dropin=publish(DROPIN,DROPIN_BODY,0o644)
        try:
            run('systemctl','daemon-reload')
            after=props(UNIT,'ExecStart')['ExecStart']
            assert f'argv[]={COMMAND} ;' in after
            assert cadence_snapshot()==cadence
            assert props(HOLDER,holder_fields)==holder and props(WATCHER,'ActiveState,InvocationID,Unit')==watcher
            assert props(TIMER,'ActiveState,InvocationID,Unit')==timer
            assert props(TIMER,'LastTriggerUSec,NextElapseUSecMonotonic')==timer_boundary
            assert idle(restore) == old_dispatch
        except (AssertionError,subprocess.SubprocessError):
            DROPIN.unlink()
            run('systemctl','daemon-reload')
            raise
        receipt={'schema':'foundation-epoch296-selector-cadence-lineage-install-v4',
                 'script':new,'old_script':previous['script'],'event_install':ref(EVENT),'dropin':dropin,
                 'cadence':ref(release),'holder':holder,'watcher':watcher,'timer':timer,'timer_boundary':timer_boundary,
                 'read_only_quote':quote,'old_exec_start':before,'new_exec_start':after,'static_with_live_holder':result,
                 'selector_started':False,'verified_restore':restore,'initial_dispatch':old_dispatch,
                 'callback_pending':restore is not None,'publication_authorized':False}
        print(json.dumps(publish(STATE/'cadence-lineage-install-v4.json',
              (json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode(),0o400),sort_keys=True))


if __name__=='__main__':
    main()
