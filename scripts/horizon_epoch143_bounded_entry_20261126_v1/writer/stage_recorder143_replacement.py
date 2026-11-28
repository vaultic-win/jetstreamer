"""Stage the epoch 143 recorder and transfer its existing allocation after the shared price enrolls it."""
import argparse
import fcntl
import gzip
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0,str(HERE))
import recorder143_replacement as recorder

HELPERS = recorder.ROOT/'epoch170-from-73780397-ram-20261128-v1/operator-v1'
sys.path.insert(0,str(HELPERS))
from following_prepare import git, need, read, reference, save, seal
from closed_successor import persist

SRC = HERE/'recorder143_replacement.py'
PREP = recorder.RETRY/'preparation/recorder-replacement-v2'
MODULE = 'recorder143_replacement.py'
WRAPPER = """
def recorder_status(owner):
    original = booked_v1_recorder(owner)
    adapter = runpy.run_path(str(Path(__file__).with_name('recorder143_replacement.py')))
    return adapter['status'](owner, original)
"""


def compose(files):
    """Apply to a copy of a V55-or-later candidate package before its manifest and seal are emitted."""
    output = dict(files)
    raw, mode = files['third143_account.py']
    name = b'def recorder_status(owner):'
    need(MODULE not in files and raw.count(name) == 1 and raw.count(b'def charge_recorder(whole, recorder):') == 1
         and raw.count(b'def booked_v1_recorder(') == 0 and recorder.ARM['sha256'].encode() in raw
         and recorder.BOOK['sha256'].encode() in raw and
         files['idle143_compute_return.py'][0].count(b"allowed.add(recorder['unit'])") == 1 and
         files['capacity.py'][0].count(b"third['charge_recorder'](allocated, third['recorder_status'](fresh))") == 1,
         'the parent does not carry the single V1 booking and native census path')
    output['third143_account.py'] = raw.replace(name,b'def booked_v1_recorder(owner):')+WRAPPER.encode(), mode
    output[MODULE] = SRC.read_bytes(), 0o444
    return output


def source():
    rev = git(REPO,'rev-parse','HEAD').decode().strip()
    git(REPO,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for f in (SRC,Path(__file__)):
        need(git(REPO,'show',rev+':'+str(f.relative_to(REPO))) == f.read_bytes(), 'unpublished recorder source')
    return dict(revision=rev,module=reference(SRC),operation=reference(Path(__file__)),
                previous_booking=recorder.BOOK,previous_closure=recorder.STOP)


def prepare():
    record = source()
    PREP.mkdir(mode=0o700,exist_ok=True)
    recorder.OUT.mkdir(mode=0o700,exist_ok=True)
    for d in (recorder.OUT,PREP):
        st = d.lstat()
        need(d.resolve(strict=True) == d and st.st_uid == st.st_gid == 0 and st.st_mode & 0o777 == 0o700
             and st.st_dev == Path('/home/sol').stat().st_dev, 'different evidence directory owner or filesystem')
    save(PREP/'SOURCE.json',record)
    save(PREP/'SCOPE.json',recorder.scope())
    members = {MODULE:(SRC,0o444),'SCOPE.json':(PREP/'SCOPE.json',0o444),'SOURCE.json':(PREP/'SOURCE.json',0o444)}
    seal(recorder.DEPLOY,members,PREP/'PLAN.json')
    contract, operator = recorder.frozen()
    actual = recorder.command_state()
    old = recorder.system(recorder.PRIOR,('Id','ActiveState','MainPID','ControlPID','Job','ControlGroup'))
    need(old['ActiveState'] == actual['ActiveState'] == 'inactive' and all(
        s['MainPID'] == s['ControlPID'] == '0' and not s['Job'] and not s['ControlGroup'] for s in (old,actual)),
        'recorder is already active')
    original = dict(unit=recorder.PRIOR,active=False,armed=recorder.ARM,booking=recorder.BOOK,
                    invocation=recorder.load(recorder.ARM)['watcher_invocation'],**recorder.CAPS)
    candidate = recorder.status(None,original)
    need(candidate['phase'] == 'standby' and candidate['booking'] == recorder.BOOK, 'unexpected standby recorder')
    return save(PREP/'PREPARED.json',dict(scope=contract,operator=operator,source=reference(PREP/'SOURCE.json'),
                native=actual,previous=old,standby=candidate,no_process_started=True))


def arm():
    prepared = recorder.load(recorder.reference(PREP/'PREPARED.json'))
    contract, operator = recorder.frozen()
    need(prepared['scope'] == contract and prepared['operator'] == operator, 'different prepared scope')
    from adjacent_hourly170_issuer import current_provider, package
    provider, price = current_provider()
    members = package(provider,price)
    need(members.get(MODULE) == recorder.reference(recorder.SCRIPT)['sha256'], 'current issued price lacks the replacement source')
    model = runpy.run_path(str(provider/'capacity.py'))
    q = model['complete_roster'](False,active143_for_retry=True)
    prior = q['third143_exit_recorder']
    if prior['phase'] in ('observing','terminal'):
        need(prior['unit'] == recorder.UNIT and prior['scope'] == contract and prior['operator'] == operator, 'other recorder')
        return prior
    need(q['package'] == price and q['fits'] and not q['resource_credit_bytes'] and
         prior['unit'] == recorder.UNIT and prior['scope'] == contract and prior['operator'] == operator
         and prior['phase'] in ('standby','booked','preflight') and prior['booking'] == recorder.BOOK
         and all(prior[k] == v for k,v in recorder.CAPS.items()), 'no open funded replacement slot')
    owner = q['third_hourly_143_accounting']['owner']
    expected = recorder.load(recorder.ACTOR)
    guard = runpy.run_path(str(provider/'third143_guard.py'))
    plan = expected['guard_plan']
    sample, _ = guard['latest'](expected,recorder.load(plan))
    need(owner['actor'] == recorder.ACTOR and owner['iid'] == recorder.IID and owner['phase'] == 'released'
         and recorder.identity(recorder.PID) == (recorder.TICKS,'0::/system.slice/'+recorder.PRODUCER),
         'third producer or guard changed')
    st = os.statvfs(recorder.OUT)
    observed = st.f_bavail * st.f_frsize
    home = min(q['home_margin'], observed-max(q['required_home'],q['epoch143_protected_runway_required_home'],
            q['guard_floor'],*q['observed_sibling_guard_floors'],*[v for k,v in q.items() if k.endswith('_joint_guard_requirement')]))
    available = next(int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
    ram = min(q['ram_margin'],available-q['required_ram'])-(768+64)*(1 << 20)
    raw = gzip.compress((json.dumps(q,separators=(',',':'))+'\n').encode(),mtime=0)
    directories = [recorder.OLD,recorder.OUT,recorder.DEPLOY,PREP]
    footprint = sum(int(subprocess.check_output(['/usr/bin/du','-xs','-B1',str(d)]).split()[0]) for d in directories)
    need(min(home,ram,prior['remaining_donor_cpu_micros']) >= 0 and
         footprint+len(raw)+(64 << 10) <= recorder.CAPS['home'], 'unfunded recorder or evidence peak')
    if prior['phase'] == 'standby':
        stamp = str(time.time_ns())
        roster = recorder.OUT/('ROSTER_'+stamp+'.json.gz')
        persist(roster,raw)
        price_ref = save(recorder.OUT/('BOOKING_'+stamp+'.json'),dict(unit=recorder.UNIT,scope=contract,operator=operator,paid=recorder.BOOK,
            single_reservation=recorder.CAPS,fits=True,additional_resource_credit=0,provider=price,writer=q['writer'],
            roster=reference(roster),guard=dict(invocation_id=recorder.IID,plan=plan,sample=sample),
            ram_after=ram,home_after=home,cpu_after=prior['remaining_donor_cpu_micros'],evidence_charged=footprint,
            pending_170_control_ram=(768+64) << 20))
        intent = save(recorder.OUT/'INTENT.json',dict(scope=contract,operator=operator,prior_arm=recorder.ARM,
            prior_stop=recorder.STOP,unit=recorder.UNIT,actor=recorder.ACTOR,command=recorder.COMMAND,
            properties=list(recorder.PROPS),booking=price_ref,boot_id=expected['boot_id'],publication_authorized=False))
    else:
        intent, prior_intent = recorder.read_intent(contract,operator)
        need(recorder.load(prior_intent['booking'])['provider'] == price and not prior.get('armed'),
             'another price or completed recorder attempt owns the intent')
    if not prior['active']:
        need(not os.path.lexists(recorder.OUT/'START_REQUESTED.json') and not os.path.lexists(recorder.OUT/'PREFLIGHT.json'),
             'a prior start has an uncertain outcome')
        save(recorder.OUT/'START_REQUESTED.json',dict(intent=intent,unit=recorder.UNIT,request_unix_ns=time.time_ns(),
             provider=price,guard=sample,ram_after=ram,home_after=home))
        subprocess.run(['/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+recorder.UNIT,
                        *['--property='+v for v in recorder.PROPS],'--',*recorder.COMMAND],check=True,timeout=40)
    # The admission lock stays held through the native pidfd and receipt or until the startup timeout.
    start = time.monotonic()
    while not os.path.lexists(recorder.OUT/'ARMED.json') and time.monotonic()-start < 32:
        state = recorder.command_state()
        need(state['ActiveState'] in ('active','activating'), 'replacement recorder exited during start')
        time.sleep(0.2)
    live = runpy.run_path(str(provider/'third143_account.py'))
    result = live['recorder_status'](live['native']())
    need(result['phase'] in ('observing','terminal') and result['intent'] == intent and
         result['scope'] == contract and result['operator'] == operator, 'no native attachment for the replacement')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('prepare','arm'))
    args = p.parse_args()
    need(os.geteuid() == 0 and __debug__, 'root required')
    os.umask(0o077)
    if args.mode == 'prepare':
        answer = prepare()
    else:
        with recorder.LOCK.open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            answer = arm()
    print(json.dumps(answer),flush=True)
