"""Book and stream the generation-pinned tenth epoch 162 terminal Bank."""

import argparse
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from tenth162_source import IID, LAST, PACKET, RT, sources

STATE = RT / 'epoch162-tenth-input-20261130-v1'
ALIAS = '/run/horizon-162-tenth-input-v1'
STREAM = STATE / 'stream-v1'
SEAL = '92c5004204e3d776d5dd485c0cff81a3a970352dcc7e0bfd4b29a497ecdfc527'
PRICER = RT / 'epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py'
PRICER_SHA = 'cb1c9faef264afc16914a1b82a523926e4af4d27d2ab912a4cf0af817e0017ea'
ROUTE = Path('/home/sol/.jetstreamer-private/epoch162-second-hourly-20261128-v1/BOOTSTRAP_CUSTODY.json')
ROUTE_SHA = 'd4b8475ba06485a5123df5b88f37e00ad76fb106a0b23be484a127aa58f97b16'
MIB = 1 << 20
CAP = dict(home=16*MIB, ram=528*MIB, unit_memory=512*MIB, cpu=500_000, maximum_receipt_bytes=65536)


def funding(api, packet, *, previous="ninth", invocation=IID):
    (pv, provider), (wv, writer) = versions = api['current']()
    need = api['need']
    need(pv >= 79 and wv >= 108, 'price and writer predate the ninth 162 enrollment')
    roster = runpy.run_path(str(provider/'capacity.py'))['complete_roster'](False, active143_for_retry=True)
    head = api['read'](roster['fleet'])
    latest = max(RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda p:p.stat().st_mtime_ns)
    lane = roster[f'{previous}_162_accounting']
    owner = lane['owner']
    need(api['current']() == versions and roster['fleet'] == api['ref'](latest) and head['owner'] == '/root'
         and head['all_active_status_reports_authenticated_readback'] and roster['writer'] == api['ref'](writer)
         and roster['package'] == api['package'](provider) and not roster['preparation_only']
         and not roster['resource_credit_bytes'] and lane['writer_enrolled'] and lane['charged']
         and owner and owner['invocation_id'] == invocation and owner['actor'] == packet['prior_held']
         and lane['phase'] in ('worker', 'terminal'), f'different live or closed {previous} 162 custody')
    fs = os.statvfs('/home/sol')
    mem = next(int(row.split()[1])*1024 for row in Path('/proc/meminfo').read_text().splitlines()
               if row.startswith('MemAvailable:'))
    joint = roster['fifth162_simultaneous_runways']
    floor = max(roster['required_home'], roster['guard_floor'], roster['available_home'] - roster['home_margin'],
                max([joint['minimum_floor'], *roster['observed_sibling_guard_floors']]) + joint['total'],
                roster['epoch143_protected_runway_required_home'],
                *(v for k,v in roster.items() if k.endswith('_joint_guard_requirement')))
    margin = dict(home=min(roster['available_home'], fs.f_bavail*fs.f_frsize) - floor - (82*MIB) - CAP['home'],
                  ram=min(roster['ram_margin'], min(roster['available_ram'], mem) - roster['required_ram'])
                      - ((2048+128+768+64)*MIB) - CAP['ram'],
                  cpu=min(roster[k]['remaining_donor_cpu_micros']
                          for k in ('third143_exit_recorder', 'fifth162_exit_recorder')) - 750_000 - CAP['cpu'])
    date = subprocess.check_output(['systemctl','show',head['sole_next_timer'],
                                    '-p','NextElapseUSecRealtime','--value'],text=True,timeout=10).strip()
    deadline = int(subprocess.check_output(['date','-u','-d',date,'+%s'],text=True,timeout=10))
    quote = dict(fits=roster['fits'] and min(margin.values()) >= 0 and deadline-time.time() > 330,
                 floor=floor, margins=margin, caps=CAP, observer_deadline=deadline,
                 fleet=roster['fleet'], writer=roster['writer'], provider=roster['package'],
                 previous_invocation=invocation, borrowed_reserve_used_bytes=0,
                 **{f'{previous}_phase':lane['phase']})
    return quote, roster


def stream(api, quote, roster, packet, stream_pin, route, *, interval="tenth",
           state=STATE, packet_root=PACKET, bundle=STREAM, alias=ALIAS, last=LAST):
    need, save, ref = (api[k] for k in ('need','save','ref'))
    need(quote['fits'], 'the funded terminal read would overbook the fleet or cross its next sample')
    stamp = time.time_ns()
    unit = f'horizon-162-{interval}-terminal-{stamp}.service'
    bank = packet_root/'bank'
    witness = bank/'TERMINAL_BANK_WITNESS.json'
    need(bank.resolve() == bank and not any(bank.iterdir())
         and (bank.stat().st_uid, bank.stat().st_gid, bank.stat().st_mode & 0o777) == (1001,1003,0o700)
         and state.stat().st_dev == bank.stat().st_dev == Path('/home/sol').stat().st_dev,
         'terminal receipt directory has foreign state or storage')
    need(not (state/'TERMINAL_READ_COMPLETE.json').exists(), 'terminal stage is already complete')
    booked = save(state/f'TERMINAL_BOOKING_{stamp}.json',
                  dict(quote, unit=unit, stream=stream_pin, packet=ref(bundle / f'{interval.upper()}_INPUT_SOURCE.json'),
                       roster=save(state/f'ROSTER_{stamp}.json',roster), exclusive_lock_through_exit=True))
    print(json.dumps(dict(booking=booked,margins=quote['margins']),sort_keys=True),flush=True)
    # The token and Cloud SDK state are private, scoped and kept off the shared workspace.
    with tempfile.TemporaryDirectory(prefix='stream-auth-',dir=packet_root) as temp:
        token = Path(temp)/'token'
        os.chown(temp,1001,1003)
        with token.open('xb') as out:
            subprocess.run(['/usr/sbin/runuser','-u','sol','--','/usr/bin/env',
                            'CLOUDSDK_CONFIG=/home/sol/.config/gcloud','CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true',
                            'CLOUDSDK_CORE_DISABLE_PROMPTS=1',route['gcloud_bin'],
                            'auth','print-access-token','--account',route['gcloud_account']],
                           stdout=out,stderr=subprocess.DEVNULL,check=True,timeout=25)
            need(out.tell()>20,'the existing GCS identity produced no token')
        token.chmod(0o400)
        os.chown(token,1001,1003)
        need(quote['observer_deadline'] - time.time() > 285,'terminal run lost its cadence window')
        args = ['systemd-run','--quiet','--wait','--pipe','--service-type=exec','--unit='+unit,
                '--property=User=sol','--property=Group=horizon','--property=MemoryMax=512M',
                '--property=MemorySwapMax=0','--property=CPUQuota=50%','--property=TasksMax=96',
                '--property=RuntimeMaxSec=240','--property=ProtectSystem=strict','--property=ProtectHome=read-only',
                '--property=PrivateDevices=yes','--property=PrivateTmp=yes','--property=NoNewPrivileges=yes',
                '--property=TemporaryFileSystem=/tmp:rw,nosuid,nodev,noswap,size=16M,mode=1777',
                '--property=LimitFSIZE=65536',f'--property=BindReadOnlyPaths={bundle}:{alias}',
                '--property=ReadWritePaths='+str(bank),'--setenv=CLOUDSDK_CONFIG=/tmp/gcloud',
                '--setenv=CLOUDSDK_AUTH_ACCESS_TOKEN_FILE='+str(token),'--setenv=CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true',
                '--setenv=CLOUDSDK_CORE_DISABLE_PROMPTS=1','--',api['BUNDLED'],'-IB',alias+'/read.py','terminal']
        subprocess.run(args,check=True,timeout=270)
    event = api['successful'](unit)
    need([p.name for p in bank.iterdir()] == [witness.name] and witness.stat().st_size <= CAP['maximum_receipt_bytes'],
         'Bank read produced an unexpected output')
    pin = ref(witness)
    body = api['read'](pin)
    terminal = packet['terminal']
    raw = body['raw_archive_readback']
    need(body['schema'] == f'horizon-162-{interval}-independent-v156-bank-v1'
         and body['invocation_id'] == event['INVOCATION_ID'] and not body['payload_stored']
         and body['source'] == terminal and (body['bank']['slot'], body['bank']['epoch']) == (last,162)
         and body['bank']['slot_complete'] and body['version'] == '1.2.0'
         and raw['bytes'] == terminal['size'] and all(raw[k] == terminal[k] for k in ('md5_hash','crc32c_hash')),
         'terminal Bank receipt does not identify the planned generation')
    return save(state/'TERMINAL_READ_COMPLETE.json',
                dict(intent=booked,unit=unit,pid1=event,receipt=pin,source=terminal,exit=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('quote','stream'))
    args = parser.parse_args()
    os.umask(0o077)
    with PRICER.open('rb') as pricer_file:
        if file_digest(pricer_file,'sha256').hexdigest()!=PRICER_SHA:
            raise ValueError('different current roster adapter')
    api = runpy.run_path(str(PRICER))
    need = api['need']
    need(os.geteuid()==0 and __debug__, 'run as the funded stream operator')
    stream_pin = api['package'](STREAM)
    need(stream_pin['sha256']==SEAL, 'different sealed stream bundle')
    route = api['fixed'](ROUTE,ROUTE_SHA)
    need(api['ref'](Path(route['gcloud_bin']))['sha256']==route['gcloud_bin_sha256'], 'different GCS client')
    packet = sources()
    need(api['read'](api['ref'](STREAM/'TENTH_INPUT_SOURCE.json')) == packet, 'different sealed source inputs')
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        complete = STATE/'TERMINAL_READ_COMPLETE.json'
        if complete.exists():
            pin = api['ref'](complete)
            past = api['read'](pin)
            need(past['source']==packet['terminal'] and not past['exit']
                 and api['successful'](past['unit']) == past['pid1'] and api['read'](past['receipt']),
                 'different retired terminal read')
            print(json.dumps(pin,sort_keys=True),flush=True)
            return
        quote, roster = funding(api,packet)
        result = stream(api,quote,roster,packet,stream_pin,route) if args.mode == 'stream' else quote
        print(json.dumps(result,sort_keys=True),flush=True)


if __name__ == '__main__':
    main()
