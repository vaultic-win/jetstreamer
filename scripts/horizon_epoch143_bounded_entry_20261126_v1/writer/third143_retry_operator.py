"""Derive a fresh booking and release namespace from the authenticated third-hourly operator."""
from pathlib import Path
import json
import os
import subprocess

import third143_guard as g
from third143_guard import need

LAUNCH = dict(path=str(g.BASE/'operator-third-v1/launch_third_hourly143.py'),
              sha256='eee0a3f4f733b044497dc44912b17e2c0bb6605c1cd8e3abf28d6658e7b63056')
CAPTURE = dict(path=str(g.BASE/'operator-third-v1/capture_third_hourly143.py'),
               sha256='7ee14f82d81fbb858ab60c881e31e7c16d06c41106a17740ce7ad4c9b7d5bc64')


def once(text, old, new):
    need(text.count(old) == 1, 'different inherited code: '+old)
    return text.replace(old, new)


def operator(body):
    body = once(body,'BASE = RT / "epoch143-third-hourly-20261128-v1"', '''sys.path.insert(0, str(Path(__file__).resolve().parent))
import third143_guard as telemetry
ORIGINAL = telemetry.BASE
BASE = telemetry.RETRY''')
    body = once(body,'RECEIPTS = BASE / "guard-receipts"','RECEIPTS = telemetry.RECEIPTS')
    for name in ('tools-v1','node-v1'):
        body = body.replace(f'BASE / "{name}"', f'ORIGINAL / "{name}"')
    body = once(body,'    contract = read(contract_ref)\n    need(contract["unit"]', '''    contract = read(contract_ref)
    scope = ref(BASE/'contract-v1/RETRY.json')
    details = telemetry.scope_data(telemetry.immutable, scope)
    need(contract_ref == details['contract'] and details['operator']['path'] == str(Path(__file__).parent/'deployment-seal-receipt.json')
         and member(Path(__file__).parent,Path(__file__).name,details['operator']) == ref(Path(__file__))
         and member(Path(__file__).parent,'third143_guard.py',details['operator']) == ref(Path(telemetry.__file__)),
         'different retry contract or operator')
    need(contract["unit"]''')
    body = once(body,'    booking["guard_seal"] = guard_seal','    booking["guard_seal"] = guard_seal\n    booking["retry_scope"] = scope')
    body = once(body,'         and ready["third_hourly143_prefix"] == booking["closure"]',
                '         and ready["third143_guard_retry"] == booking["retry_scope"]\n'
                '         and ready["third_hourly143_prefix"] == booking["closure"]')
    body = once(body,'    need(RECEIPTS.is_dir() and not any(RECEIPTS.iterdir()), "occupied third 143 guard receipts")',
                '''    previous = telemetry.archived(telemetry.immutable)
    need({p.name for p in RECEIPTS.iterdir()} == {telemetry.FIRST}
         and previous == details['history'], 'guard directory has an unreconciled attempt')''')
    body = once(body,'samples = sorted(RECEIPTS.glob("sample-*.json"))',
                'samples = sorted((p for p in RECEIPTS.glob("sample-*.json") if p.name != telemetry.FIRST),\n'
                '                             key=lambda p:p.lstat().st_mtime_ns)')
    body = once(body,'        sample_ref = ref(samples[0])\n        sample = json.loads(samples[0].read_bytes())',
                '''        sample_ref, sample, sample_inode = telemetry.sample(RECEIPTS, samples[0])
        telemetry.check(sample, iid, pid, guard_plan, floor)''')
    body = once(body,'        actor_ref = durable(HELD, actor)',
                '''        actor.update(retry_scope=scope, first_guard_inode=sample_inode)
        actor_ref = durable(HELD, actor)''')
    body = once(body,'        permit = durable(BARRIER / "allow", iid.encode())',
                '''        telemetry.latest(actor, read(guard_plan))
        permit = durable(BARRIER / "allow", iid.encode())''')
    return body


def capture(body):
    body = once(body,'from launch_third_hourly143 import BASE', 'from launch_third_hourly143 import telemetry, BASE')
    body = once(body,'    guard = json.loads(item.read_bytes())',
                '''    if item.name == telemetry.FIRST:
        return None
    pin, guard, _ = telemetry.sample(RECEIPTS, item)
    telemetry.check(guard, actor['producer_invocation_id'], actor['producer_pid'],
                    actor['guard_plan'], read(actor['guard_plan'])['minimum_free_bytes'])''')
    return once(body,'return dict(receipt=ref(item),','return dict(receipt=pin,')


def exits(history):
    result = {}
    for name, iid in ((g.UNIT,history['producer_iid']),(g.GUARD+'.service',history['guard_iid']),
                      (g.GUARD+'.timer',history['timer_iid'])):
        selectors = dict(_PID='1',_UID='0',_BOOT_ID=history['boot'],UNIT=name,INVOCATION_ID=iid,
                         MESSAGE_ID='7ad2d189f7e94e70a38c781354912448')
        raw = subprocess.check_output(['/usr/bin/journalctl','-q','--no-pager','-o','json',
                                      *(k+'='+v for k,v in selectors.items())],text=True,timeout=12)
        row, = [json.loads(s) for s in raw.splitlines()]
        need(all(row[k] == v for k,v in selectors.items()) and row['MESSAGE'] == name+': Deactivated successfully.',
             'foreign predecessor PID1 terminal '+name)
        result[name] = {k:row[k] for k in (*selectors,'__CURSOR','__REALTIME_TIMESTAMP')}
    refusal = g.immutable(history['receipts']['refusal'])
    need(all(result[g.UNIT][k] == v for k,v in refusal['native_exit'].items()), 'different held refusal PID1 exit')
    return result


def verify_drain():
    for name in (g.UNIT,g.GUARD+'.service',g.GUARD+'.timer'):
        fields = 'Id,ActiveState,Job,MainPID,ControlPID,ControlGroup'
        result = subprocess.run(['/usr/bin/systemctl','show',name,'-p',fields],capture_output=True,text=True,timeout=12)
        state = dict(line.split('=',1) for line in result.stdout.splitlines())
        need(result.returncode in (0,4) and state['Id'] == name and state['ActiveState'] == 'inactive'
             and not state['Job'] and not state.get('ControlGroup')
             and state.get('MainPID','0') == state.get('ControlPID','0') == '0'
             and not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/name), 'undrained prior unit '+name)
    contract = g.immutable(g.CONTRACT)
    run = Path(contract['private_run'])
    need({p.name for p in g.RECEIPTS.iterdir()} == {g.FIRST}
         and not os.path.lexists(contract['prepared_output_file'])
         and not any((run/'private').iterdir()) and not any((run/'scratch').iterdir())
         and {p.name for p in (run/'ledger').iterdir()} == {'genesis.tar.bz2'},
         'old producer left an unreconciled guard, payload or private output')
