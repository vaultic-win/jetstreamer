"""Build the closed epoch 168 fallback compiler retirement tool, then check or apply its exact scope."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
ROOT = RT / 'root-0156-build-image-retirement-review-20261129-v1'
OP = ROOT / 'fallback168-operator-v1'
WORK = ROOT / 'fallback168-build-v1'
TOOL = ROOT / 'fallback168-tools-v1'
PRICER = RT / 'epoch169-from-73286733-20261129-v1/input-operator-v1'
PRICER_SHA = '33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00'
PRICE_SEAL = 'd254efe8cf046847b0fd5ea634da4e78f88ed22fdb5835620943e04c9fe0c448'
WRITER_SHA = '9fa702f266cf54f36bde56e73a2fb97c2d936d51a0d62c011f446bd84752bb92'
RECIPE = ROOT / 'third143-build-v1/BUILD.json'
RECIPE_SHA = '117ef3616454cd0ac4e947b473d0c8694b8bb3fd4cf8e5d5ee5b2f4639aa4c8d'
SEALER = Path('/usr/local/lib/jetstreamer/horizon-deployment-sealer-umask-20261021-v1/jetstreamer-seal-deployment')
SEALER_SHA = 'e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3'
CODE = '1bf8f6142ad843d77ae7f2bbea36d8de919677cf'
SOURCES = ('retire.rs', 'wire.rs', 'prefix162.rs', 'third143.rs', 'fallback168.rs')
M = 1 << 20
PRICE_VERSION, WRITER_VERSION = 72, 104

# The same bounded build serves a separate sealed deployment for snapshot custody.
SNAPSHOT_OP = ROOT / 'snapshot-inputs-operator-v2'
if Path(__file__).resolve().parent == SNAPSHOT_OP:
    OP = SNAPSHOT_OP
    WORK = ROOT / 'snapshot-inputs-build-v2'
    TOOL = ROOT / 'snapshot-inputs-tools-v2'
    CODE = 'df1328cd14eb8f43471f8699ff36442e5cd44080'
    PRICE_VERSION, WRITER_VERSION = 73, 105
    PRICE_SEAL = '9f8cbf847ba028fe2c50c968e57ed20f07f3f015caa02eecd638050161068161'
    WRITER_SHA = 'c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50'
    SOURCES = (*SOURCES, 'closed_snapshots.rs')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def booked_inputs(api):
    ref, fixed = api['ref'], api['fixed']
    operator = api['package'](OP)
    recipe = fixed(RECIPE, RECIPE_SHA)
    need(all(ref(Path(p['path'])) == p for p in [recipe['compiler'], *recipe['deps'].values()]), 'compiler or externs changed')
    sources = {name: ref(OP / name) for name in SOURCES}
    return dict(operator=operator, recipe=ref(RECIPE), compiler=recipe['compiler'],
                dependencies=recipe['deps'], rust_source_revision=CODE, sources=sources)


def funding(api):
    versions = api['current']()
    need((versions[0][0], versions[1][0]) == (PRICE_VERSION, WRITER_VERSION), 'active provider changed')
    custody = api['fixed'](api['P'] / 'PREDECESSOR_CUSTODY.json', 'f27e9ca5587f484221c7d1e34864325dd6ed411e84b42bb850dc5fe7df18ebd5')
    roster, room = api['funding'](custody)
    need(room['provider']['sha256'] == PRICE_SEAL and room['writer']['sha256'] == WRITER_SHA, 'wrong sealed price or writer')
    return roster, room


def compile_args(api):
    recipe = api['fixed'](RECIPE, RECIPE_SHA)
    args = recipe['argv'].copy()
    need(args[0] == recipe['compiler']['path'] and args[6] == recipe['sources']['retire.rs']['path']
         and args[-2:] == ['-o', recipe['artifact']['path']], 'different qualified command')
    args[6] = str(OP / 'retire.rs')
    args[-1] = '/tmp/retire'
    return args


def worker(api, ticket):
    ref, read = api['ref'], api['read']
    plan = read(ticket)
    need(plan['inputs'] == booked_inputs(api) and Path(ticket['path']).parent == WORK and plan['fits'], 'incorrect ticket')
    unit = plan['unit']
    control = '/system.slice/' + unit
    need(Path('/proc/self/cgroup').read_text().strip() == '0::' + control, 'incorrect worker cgroup')
    cg = Path('/sys/fs/cgroup') / control.lstrip('/')
    expected = {'cpu.max':'50000 100000', 'memory.max':str(512 * M), 'memory.swap.max':'0', 'pids.max':'48'}
    need(all((cg / k).read_text().strip() == v for k,v in expected.items()), 'different sandbox limits')
    disk = os.statvfs('/tmp')
    need(subprocess.check_output(['findmnt', '-no', 'FSTYPE', '-T', '/tmp'], text=True).strip() == 'tmpfs'
         and disk.f_blocks * disk.f_frsize <= 96 * M, 'wrong compiler temp storage')
    args = compile_args(api)
    subprocess.run(args, cwd='/tmp', env=dict(os.environ, TMPDIR='/tmp'), check=True)
    artifact = Path(args[-1]); size = artifact.stat().st_size
    need(0 < size < 8 * M, 'retained executable exceeds booking')
    directory = Path(plan['output']); need(directory.parent == WORK, 'invalid output directory')
    with (directory / 'retire').open('xb') as target:
        os.fchmod(target.fileno(), 0o500); target.write(artifact.read_bytes()); target.flush(); os.fsync(target.fileno())
    need(digest(artifact) == digest(directory / 'retire'), 'retained executable differs')
    return api['save'](directory / 'RESULT.json', dict(artifact=ref(directory / 'retire'), unit=unit,
                       invocation=os.environ['INVOCATION_ID'], ticket=ticket, limits=expected, argv=args))


def confirm(api, ticket):
    read, ref, save = api['read'], api['ref'], api['save']
    plan = read(ticket); inputs = booked_inputs(api)
    need(plan['inputs'] == inputs and plan['fits'], 'original compiler booking changed')
    event = api['successful'](plan['unit']); output = Path(plan['output'])
    result = ref(output / 'RESULT.json'); rr = read(result)
    need(rr['unit'] == plan['unit'] and rr['ticket'] == ticket and rr['invocation'] == event['INVOCATION_ID']
         and rr['artifact'] == ref(output / 'retire') and rr['argv'] == compile_args(api), 'unbound compiler output')
    completed = save(WORK / 'BUILD.json', dict(ticket=ticket, result=result, artifact=rr['artifact'], pid1=event, inputs=inputs))
    need(digest(SEALER) == SEALER_SHA, 'different deployment sealer')
    members = [dict(name=name, source=p['path'], sha256=p['sha256'], mode=mode)
               for name,p,mode in [('retire', rr['artifact'], 0o555), ('BUILD.json', completed, 0o444)]]
    seal = save(WORK / 'DEPLOYMENT_PLAN.json', dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(TOOL), members=members))
    if not TOOL.exists():
        subprocess.run([str(SEALER), seal['path'], '--plan-sha256', seal['sha256'], '--self-sha256', SEALER_SHA], check=True)
    pin = api['package'](TOOL)
    need(read(pin)['plan_sha256'] == seal['sha256'] and digest(TOOL / 'retire') == rr['artifact']['sha256'], 'different deployed tool')
    return pin


def book(api):
    read, ref, save = api['read'], api['ref'], api['save']
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        WORK.mkdir(mode=0o700, exist_ok=True)
        st = WORK.lstat()
        need(WORK.resolve() == WORK and stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and st.st_mode & 0o777 == 0o700
             and st.st_dev == Path('/home/sol').stat().st_dev, 'incorrect build storage')
        for prev in sorted(WORK.glob('BOOKING_*.json'), reverse=True):
            ticket = ref(prev); unit = read(ticket)['unit']
            state = subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','--value'], text=True).strip()
            need(state in ('failed','inactive'), 'previous build active')
            success = subprocess.check_output(['journalctl','-q','--no-pager','-o','cat','_PID=1','_UID=0','UNIT='+unit,'MESSAGE_ID='+api['SUCCESS']])
            if success.strip():
                return confirm(api, ticket)
        inputs = booked_inputs(api)
        roster, room = funding(api)
        caps = dict(home=64*M, ram=512*M, cpu=500000)
        margin = dict(home=room['available_for_input']-caps['home'], ram=room['ram_after_other_bookings']-caps['ram'],
                      cpu=room['cpu_after_other_bookings']-caps['cpu'])
        fit = roster['fits'] and min(margin.values()) >= 0
        stamp = str(time.time_ns()); unit = ('horizon-closed-snapshot-build-' if OP == SNAPSHOT_OP else 'horizon-168-fallback-retirement-build-')+stamp+'.service'
        output = WORK / stamp
        price = save(WORK / ('PRICE_'+stamp+'.json'), dict(roster=save(WORK / ('ROSTER_'+stamp+'.json'), roster),
                     room=room, caps=caps, margin=margin, fits=fit))
        print(json.dumps(dict(price=price, margin=margin, fits=fit)), flush=True)
        need(fit, 'bounded build exceeds complete roster')
        timer = read(roster['fleet'])['sole_next_timer']
        due = subprocess.check_output(['systemctl','show',timer,'-p','NextElapseUSecRealtime','--value'], text=True).strip()
        deadline = int(subprocess.check_output(['date','-u','-d',due,'+%s'], text=True))
        need(deadline-time.time() > 120, '90-second build overlaps established cadence')
        output.mkdir(mode=0o700)
        props = ['CPUQuota=50%','CPUQuotaPeriodSec=100ms','MemoryMax=512M','MemorySwapMax=0','TasksMax=48',
                 'RuntimeMaxSec=90','UMask=0077','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
                 'PrivateNetwork=yes','PrivateDevices=yes','LimitCORE=0','ReadWritePaths='+str(output),
                 'TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=96M,mode=1777']
        ticket = save(WORK / ('BOOKING_'+stamp+'.json'), dict(unit=unit, output=str(output), inputs=inputs,
                      price=price, properties=props, fits=fit))
        subprocess.run(['systemd-run','--wait','--quiet','--pipe','--service-type=exec','--unit='+unit,
                        *['--property='+p for p in props], '--','/usr/bin/python3','-IB',str(OP / 'dispatch_fallback168.py'),
                        'worker',ticket['path'],ticket['sha256']], check=True)
        return confirm(api, ticket)


def main():
    parser = argparse.ArgumentParser(description=__doc__); actions = parser.add_subparsers(dest='action', required=True)
    for name in ('static','build','check','apply'):
        actions.add_parser(name)
    child = actions.add_parser('worker'); child.add_argument('path'); child.add_argument('sha256')
    args = parser.parse_args(); os.umask(0o077)
    need(os.geteuid() == 0 and Path(__file__).resolve() == OP / 'dispatch_fallback168.py', 'use the sealed root operator')
    need(digest(PRICER / 'stage.py') == PRICER_SHA, 'different pricing code')
    api = runpy.run_path(str(PRICER / 'stage.py'))
    need(api['package'](PRICER)['sha256'] == '928302f392d525b952d3faf7e7f9645933d9f5da0b44faaa855710f5828f335b', 'different price operator')
    if args.action == 'static':
        result = booked_inputs(api)
    elif args.action == 'worker':
        result = worker(api, dict(path=args.path, sha256=args.sha256))
    elif args.action == 'build':
        result = book(api)
    else:
        need(OP != SNAPSHOT_OP, 'use the generation-checked snapshot controller')
        completion = api['read'](api['ref'](WORK / 'BUILD.json'))
        confirm(api, completion['ticket'])
        binary = str(TOOL / 'retire'); os.execv(binary, [binary, '--'+args.action+'-fallback168'])
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
