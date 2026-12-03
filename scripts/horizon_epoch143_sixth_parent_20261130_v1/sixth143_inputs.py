"""Restore the sixth epoch 143 bootstrap from the exact FR2 generation and retain local custody."""
import argparse
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'horizon_epoch170_checkpoint_suffix'), str(HERE.parent/'horizon_epoch162_split_scratch')]
from following_prepare import git, need, read, reference, save, seal
from tenth162_terminal_operator import PRICER, PRICER_SHA, ROUTE, RT
from twelfth162_read import ROUTE_SHA

BASE = RT/'epoch143-sixth-input-20261130-v1'
PACKET = Path('/home/sol/.jetstreamer-private')/BASE.name
PAIR = dict(path=str(BASE/'GENERATION_PINNED_PAIR.json'),sha256='ae57ee6d53c3c0f554e11e8da65f69bdcb88f5c59af43b10b346d9806361fad7')
RESTORE_SHA = '3760456b57b93fa12a5fbd3656e1af3d0faea3c95ee64806decd39b274b6de37'
RESTORE = BASE/'restore-operator-v1/restore_bound_gcs_snapshot.py'
IID = 'f88b3f1e2b1c48aeb4bc9e290f3fec60'
MIB = 1 << 20
CAP_RAM = 768*MIB
CAP_CPU = 500_000


@dataclass(frozen=True)
class Intake:
    name: str
    slot: int
    base: Path
    packet: Path
    pair: dict
    predecessor: str
    cpu_micros: int = CAP_CPU
    runtime_seconds: int = 240
    gcloud_account: str | None = None

    @property
    def destination(self):
        return self.packet / "intake"

    @property
    def restorer(self):
        return self.base / "restore-operator-v1/restore_bound_gcs_snapshot.py"

    @property
    def helper_directory(self):
        return f"/run/horizon-143-{self.name}-restore"


SIXTH = Intake("sixth", 61_818_362, BASE, PACKET, PAIR, IID)


def sources():
    pair = read(PAIR)
    bootstrap, terminal = (read(pair[key]) for key in ('bootstrap','terminal'))
    need(pair['schema']=='horizon-143-sixth-source-pair-v1' and pair['epoch']==143
         and (pair['first'],pair['last'],pair['positions'])==(61_818_363,61_819_933,1571)
         and pair['preceding_invocation']==IID==read(pair['preceding_owner'])['producer_invocation_id']
         and read(pair['preceding_exit_capture'])['producer']['InvocationID']==IID
         and not pair['publication_authorized'], 'different source pair or predecessor')
    need(bootstrap['bucket']=='mainnet-beta-ledger-europe-fr2' and bootstrap['generation']=='1634786434962169'
         and bootstrap['size']==2398454039 and bootstrap['crc32c_hash']=='mBRz3A==' and bootstrap['md5_hash']=='vF5fi1BLYIBbAXqidR7ZcQ=='
         and bootstrap['storage_url']==f"gs://{bootstrap['bucket']}/{bootstrap['name']}#{bootstrap['generation']}"
         and Path(bootstrap['name']).name=='snapshot-61818362-8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT.tar.zst'
         and '/snapshot-61819933-' in terminal['name'], 'different bootstrap or terminal generation')
    return pair, bootstrap


def adapter():
    need(reference(PRICER)['sha256']==PRICER_SHA,'different installed roster adapter')
    return runpy.run_path(str(PRICER))


def stage():
    repo = HERE.parents[1]
    source = HERE.parent/'restore_bound_gcs_snapshot.py'
    rev = git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for p in (Path(__file__).resolve(),source):
        need(git(repo,'show',rev+':'+str(p.relative_to(repo)))==p.read_bytes(),'unmerged intake source '+p.name)
    need(reference(source)['sha256']==RESTORE_SHA,'changed multi-region restorer')
    return seal(RESTORE.parent,{RESTORE.name:(source,0o444)},BASE/'RESTORE_PLAN.json')


def require_owner(roster, closed_prefix):
    account = roster['fifth_hourly_143_accounting']
    owner = account['owner']
    if closed_prefix is None:
        need(owner.get('invocation_id') == IID and account['charged'],
             'unaccounted fifth epoch 143 producer')
        return
    # The existing provider drops the live-only invocation_id when the actor drains.
    # Its retained iid and actor must match the native exit and the accepted fleet.
    pair = read(PAIR)
    actor = pair['preceding_owner']
    native = read(closed_prefix['native'])
    terminal = read(roster['fleet'])['current_private143_fifth_hourly']
    event = closed_prefix['manager']
    need(account['phase'] == owner['phase'] == 'drained' and not account['charged']
         and owner['iid'] == native['monitor']['MONITOR_INVOCATION_ID'] == IID
         and owner['unit'] == event['UNIT'] == native['monitor']['MONITOR_UNIT']
         and owner['actor'] == native['producer'] == terminal['held_owner'] == actor
         and terminal['phase'] == 'terminal' and terminal['native_terminal']['invocation_id'] == IID
         and terminal['native_terminal']['cursor'] == event['__CURSOR']
         and not any(row['epoch'] == 143 for row in roster['base_169']['native']['observed_actors']),
         'fifth epoch 143 prefix does not belong to the drained roster owner')


def preparation_deadline(head, fleet, writer):
    """Use the sole observer, including its authenticated reschedule after a missed RSS census."""
    timer = head["sole_next_timer"]
    tick = subprocess.check_output(["systemctl","show",timer,"-p","NextElapseUSecRealtime","--value"],text=True).strip()
    if tick:
        return int(subprocess.check_output(["date","-u","-d",tick,"+%s"],text=True)), None
    program = Path(read(writer)["new"]["program"])
    original = head["sole_next_observer"]
    root = program.parent.parent
    need(root == RT/"survivor172-cadence-20261122-v1" and program.name == "status_cycle.py", "unexpected writer")
    record = root / ("recover-" + original["sha256"][:20])
    receipt = reference(record/"REGISTERED.json")
    recovered = read(receipt)
    need(recovered["terminal"]["path"] == str(record/"TERMINAL.json")
         and recovered["config"]["path"] == str(record/"sealed-next/observer.json"), "foreign recovery registration")
    missed = read(recovered["terminal"])
    api = runpy.run_path(str(program))
    cfg = api["sealed"](original)
    replacement = api["sealed"](recovered["config"])
    sample = read(missed["failed_sample"])
    due = replacement["not_before_utc"]
    names = api["names"](due)
    need(missed["prior_config"] == original and missed["fleet"] == fleet and missed["error"] == "native HOST RSS unavailable"
         and missed["failed_sample"]["path"] == cfg["output"] and api["resident_clock"].incomplete(sample)
         and api["names"](cfg["not_before_utc"])["timer"] == timer
         and replacement == dict(cfg,not_before_utc=due,output=str(names["sample"]))
         and (api["utc"](due)-api["utc"](sample["recorded_at_utc"])).total_seconds() >= 1800
         and api["timer_names"]() == [names["timer"]], "different recovered observation or concurrent clock")
    props = api["owners"].show(names["timer"],("ActiveState","SubState","Triggers","TimersCalendar"))
    unit = names["timer"].removesuffix(".timer") + ".service"
    command = api["owners"].show(unit,("ExecStart",))["ExecStart"]
    need(props["ActiveState"] == "active" and props["SubState"] == "waiting" and props["Triggers"] == unit
         and api["utc"](due).strftime("%F %T UTC") in props["TimersCalendar"]
         and str(api["race166"].NATIVE)+" "+recovered["config"]["path"]+" " in command,
         "recovery timer differs from its sealed config")
    return int(api["utc"](due).timestamp()), receipt


def provider_snapshot(directory):
    """Load the sealed provider without reusing the intake process's imports."""
    command = """
import json, runpy, sys
from pathlib import Path

directory, support = map(Path, sys.argv[1:])
sys.path[:0] = [str(directory), str(support)]
from following_prepare import need, read, reference
from installed_physical import compiler_disk

roster = runpy.run_path(str(directory / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
physical = compiler_disk({"read": read, "ref": reference, "need": need}, directory, roster)
print(json.dumps((roster, physical)))
"""
    support = HERE.parent / "horizon_epoch170_checkpoint_suffix"
    output = subprocess.check_output(
        ["/usr/bin/python3", "-IB", "-c", command, str(directory), str(support)], text=True, timeout=280)
    return json.loads(output.strip().splitlines()[-1])


def quote(api, disk, ram, cpu, *, time_needed, closed_prefix=None, owner_check=require_owner, intake=SIXTH):
    (pv,directory),(wv,writer)=api['current']()
    roster, physical = provider_snapshot(directory)
    latest=max(RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    need(roster['fleet']==reference(latest) and roster['package']==api['package'](directory) and
         roster['writer']==api['ref'](writer) and not roster['resource_credit_bytes'] and
         not roster['preparation_only'] and read(roster['fleet'])['owner']=='/root','superseded or incomplete native census')
    owner_check(roster, closed_prefix)
    fs=os.statvfs(intake.base); available=min(roster['available_home'],fs.f_bavail*fs.f_frsize)
    memory=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    margins=dict(home=available-physical['required']-82*MIB-disk,
                 ram=min(roster['ram_margin'],memory-roster['required_ram'])-(2048+128+768+64)*MIB-ram,
                 cpu=min(roster[k]['remaining_donor_cpu_micros'] for k in ('third143_exit_recorder','fifth162_exit_recorder'))-750_000-cpu)
    head=read(roster['fleet'])
    deadline, recovery = preparation_deadline(head,roster["fleet"],roster["writer"])
    return dict(fits=min(margins.values())>=0 and deadline-time.time()>time_needed,margins=margins,caps=dict(home=disk,ram=ram,cpu_micros=cpu),
                floor=physical['required'],physical=physical,observer_deadline=deadline,observer_recovery=recovery,fleet=roster['fleet'],
                provider=roster['package'],writer=roster['writer'],resource_credit_bytes=0),roster


def custody(api, pair, boot, intent, intake=SIXTH):
    booking=read(intent)
    unit=booking['unit']
    pin=reference(intake.destination/'BOOTSTRAP_CUSTODY.json')
    body=read(pin); target=intake.destination/Path(boot['name']).name; st=target.lstat(); file=body['file']
    need(booking['source']==intake.pair and booking['restorer']==reference(intake.restorer) and booking['unit'].startswith(f'horizon-143-{intake.name}-bootstrap-')
         and booking['destination']==body['destination']==str(target) and booking['fits']
         and body['versioned_uri']==boot['storage_url'] and body['generation']==int(boot['generation'])
         and body['snapshot_slot']==intake.slot and body['script_sha256']==RESTORE_SHA and
         not body['remote_mutations'] and not body['r2_mutations'] and file['size']==boot['size']
         and file['crc32c_base64']==boot['crc32c_hash'] and file['md5_base64']==boot['md5_hash']
         and re.fullmatch('[0-9a-f]{64}',file['sha256']) and stat.S_ISREG(st.st_mode) and st.st_nlink==1
         and st.st_mode&0o777==0o600 and st.st_uid==1001 and st.st_gid==1003 and
         (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==tuple(file[k] for k in ('device','inode','size','mtime_ns')),
         'different locally restored generation or file')
    if intake.gcloud_account is not None:
        need(booking.get('gcloud_account') == body.get('gcloud_account') == intake.gcloud_account,
             'bootstrap receipt used a different GCS identity')
    event=api['successful'](unit)
    need(event['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448' and event['UNIT']==unit
         and not Path('/sys/fs/cgroup/system.slice',unit).exists(),'bootstrap unit still occupied')
    native=dict(schema='horizon-143-hourly-custody-v1',slot=intake.slot,bytes=st.st_size,
                generation=int(boot['generation']),crc32c=boot['crc32c_hash'],md5=boot['md5_hash'],
                snapshot=dict(path=str(target),sha256=file['sha256']))
    native_ref=save(intake.base/f'{intake.name.upper()}_BOOTSTRAP_NATIVE_CUSTODY.json',native)
    result=dict(source=pair['bootstrap'],pair=intake.pair,intent=intent,receipt=pin,
                local_native_custody=native_ref,unit=unit,pid1=event,file=file,predecessor_invocation=intake.predecessor,
                predecessor_completed=False,predecessor_acceptance_required=True,publication_authorized=False)
    acceptance = booking.get("predecessor_acceptance")
    if acceptance:
        checked = read(acceptance)
        need(checked["producer_invocation_id"] == intake.predecessor and checked["terminal_slot"] == intake.slot
             and checked["reader_drained"] and not checked["publication_authorized"],
             "different accepted predecessor for the restored bootstrap")
        result.update(predecessor_completed=True, predecessor_acceptance=acceptance)
    path = intake.base / 'VERIFIED_BOOTSTRAP.json'
    if path.exists():
        existing = reference(path)
        need(read(existing) == result, 'different existing bootstrap custody')
        return existing
    return save(path, result)


def restore(api, pair, boot, q, roster, intake=SIXTH, *, predecessor_acceptance=None):
    complete=intake.base/'VERIFIED_BOOTSTRAP.json'
    if complete.exists():
        saved=read(reference(complete))
        return custody(api,pair,boot,saved['intent'],intake)
    if (intake.destination/'BOOTSTRAP_CUSTODY.json').exists():
        choices=[p for p in intake.base.glob('BOOTSTRAP_INTENT_*.json') if read(reference(p))['source']==intake.pair]
        need(len(choices)==1,'interrupted intake has ambiguous custody')
        return custody(api,pair,boot,reference(choices[0]),intake)
    need(reference(intake.restorer)['sha256']==RESTORE_SHA,'different sealed intake tool')
    need(q['caps']['cpu_micros'] == intake.cpu_micros, 'restore CPU quota differs from the quote')
    if not q['fits']:
        pin=save(intake.base/f'BOOTSTRAP_REFUSED_{time.time_ns()}.json',q)
        raise ValueError('bootstrap quote refused '+json.dumps(dict(quote=pin,margins=q['margins'],
                         seconds_to_observer=round(q['observer_deadline']-time.time())),sort_keys=True))
    if not intake.destination.exists():
        intake.destination.mkdir(mode=0o700)
        os.chown(intake.destination,1001,1003)
    st=intake.destination.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_mode&0o777==0o700 and (st.st_uid,st.st_gid)==(1001,1003)
         and intake.destination.resolve()==intake.destination and not any(intake.destination.iterdir()),'occupied or foreign private intake')
    target=intake.destination/Path(boot['name']).name
    stamp=time.time_ns(); unit=f'horizon-143-{intake.name}-bootstrap-{stamp}.service'
    route=api['fixed'](ROUTE,ROUTE_SHA)
    if intake.gcloud_account is not None:
        need(intake.gcloud_account == f"gce-ci@{route['billing_project']}.iam.gserviceaccount.com",
             'bootstrap identity belongs to a different GCS project')
        route = dict(route, gcloud_account=intake.gcloud_account)
    need(reference(Path(route['gcloud_bin']))['sha256']==route['gcloud_bin_sha256'],'different GCS client')
    intent=save(intake.base/f'BOOTSTRAP_INTENT_{stamp}.json',dict(q,**({"predecessor_acceptance":predecessor_acceptance} if predecessor_acceptance else {}),
                source=intake.pair,restorer=reference(intake.restorer),unit=unit,gcloud_account=route['gcloud_account'],
        destination=str(target),roster=save(intake.base/f'BOOTSTRAP_ROSTER_{stamp}.json',roster),exclusive_lock_through_exit=True))
    with tempfile.TemporaryDirectory(prefix='auth-',dir=intake.packet) as name:
        private=Path(name); os.chown(private,1001,1003)
        config=private/'config'; config.mkdir(mode=0o700); os.chown(config,1001,1003)
        token=private/'token'
        with token.open('xb') as stream:
            subprocess.run(['runuser','-u','sol','--','env','CLOUDSDK_CONFIG=/home/sol/.config/gcloud',
                'CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true','CLOUDSDK_CORE_DISABLE_PROMPTS=1',route['gcloud_bin'],
                'auth','print-access-token','--account',route['gcloud_account']],stdout=stream,stderr=subprocess.DEVNULL,timeout=25,check=True)
            need(stream.tell()>20,'existing GCS session did not issue a token')
        token.chmod(0o400); os.chown(token,1001,1003)
        helper = intake.helper_directory + "/restore.py"
        props=['User=sol','Group=horizon','MemoryMax=768M','MemorySwapMax=0',
            f'CPUQuota={intake.cpu_micros / 10_000:g}%','TasksMax=128',f'RuntimeMaxSec={intake.runtime_seconds}',
            'TimeoutStopSec=20','ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','PrivateTmp=yes',
            'NoNewPrivileges=yes','UMask=0077',f'TemporaryFileSystem={intake.helper_directory}:rw,nosuid,nodev,size=2M,mode=0755',
            f'BindReadOnlyPaths={intake.restorer}:{helper}',f'LimitFSIZE={boot["size"]}',f'ReadWritePaths={intake.destination} {config}']
        env={'CLOUDSDK_CONFIG':config,'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':token,'CLOUDSDK_CORE_DISABLE_FILE_LOGGING':'true',
             'CLOUDSDK_CORE_DISABLE_PROMPTS':'1','CLOUDSDK_STORAGE_PROCESS_COUNT':'1','CLOUDSDK_STORAGE_THREAD_COUNT':'1',
             'CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD':'0'}
        need(q['observer_deadline']-time.time()>intake.runtime_seconds+45,'restore no longer fits the current cadence window')
        subprocess.run(['systemd-run','--quiet','--wait','--service-type=exec','--unit='+unit,
            *['--property='+p for p in props],*[f'--setenv={k}={v}' for k,v in env.items()],'--','/usr/bin/python3','-IB',helper,
            '--gcloud-bin',route['gcloud_bin'],'--gcloud-account',route['gcloud_account'],'--billing-project',route['billing_project'],
            '--versioned-uri',boot['storage_url'],'--destination',str(target),'--expected-size',str(boot['size']),
            '--expected-crc32c',boot['crc32c_hash'],'--expected-md5',boot['md5_hash'],'--receipt',str(intake.destination/'BOOTSTRAP_CUSTODY.json'),
            '--filesystem','/home/sol','--minimum-free-bytes',str(q['floor']+(82+128)*MIB)],
            check=True,timeout=intake.runtime_seconds+30)
    return custody(api,pair,boot,intent,intake)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('check','stage','quote','restore'))
    mode=parser.parse_args().mode; os.umask(0o077)
    pair,boot=sources()
    if mode=='check':
        result=dict(source=PAIR,bootstrap=pair['bootstrap'],terminal=pair['terminal'])
    elif mode=='stage':
        result=stage()
    else:
        api=adapter()
        with api['LOCK'].open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            budget=(boot['size']+4095)//4096*4096+128*MIB
            q,roster=quote(api,budget,CAP_RAM,CAP_CPU,time_needed=330)
            result=restore(api,pair,boot,q,roster) if mode=='restore' else q
    print(json.dumps(result,sort_keys=True),flush=True)
