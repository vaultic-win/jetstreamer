"""Stage, price and dispatch the native retirement of the closed epoch 168 trace partial."""
import argparse
import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
STATE = RT / 'epoch168-closed-trace-retirement-20261129-v1'
OP, BUILD, TOOL = (STATE / name for name in ('operator-v1', 'build-v1', 'tools-v1'))
BASE = RT / 'root-0156-build-image-retirement-review-20261129-v1'
BUILDER = BASE / 'snapshot-inputs-operator-v2/dispatch_fallback168.py'
PRICE = RT / 'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
COMPUTE = RT / 'epoch143-fifth-hourly-20261129-v1/parent-operator-v2/compiler_funding.py'
P74 = 'd72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6'
V105 = 'c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50'
SERDE = Path('/home/sol/.jetstreamer-private/holding166-retry6-census-target-20261119-v2/debug/deps/libserde-1b7dfe2bf6434660.rlib')
SOURCES = ('main.rs', 'anza_obsolete_168.rs', 'anza_obsolete_168_trace.rs', 'anza_obsolete_168_mask.py',
           'anza_obsolete_168_trace_plan.json')
CONTROLLER = 'scripts/horizon_epoch143_build_image_retirement/closed_trace168.py'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def module(path, sha256):
    info = path.lstat()
    need(path.resolve(strict=True) == path and info.st_uid == 0 and not info.st_mode & 0o222
         and digest(path) == sha256, 'changed installed module ' + str(path))
    return runpy.run_path(str(path))


def stage(api, donor):
    here = Path(__file__).resolve()
    repo = here.parents[2]
    need(repo / CONTROLLER == here, 'stage from the source checkout')
    commit = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    paths = {name: repo/'tools/horizon-retire-completed/src'/name for name in SOURCES}
    paths['dispatch_fallback168.py'] = here
    members = []
    for name, path in paths.items():
        data = subprocess.check_output(['git','-C',str(repo),'show',commit+':'+str(path.relative_to(repo))])
        sha = hashlib.sha256(data).hexdigest()
        need(digest(path) == sha, 'uncommitted source: ' + str(path))
        members.append(dict(name=name, source=str(path), sha256=sha, mode=0o444))
    STATE.mkdir(mode=0o700,exist_ok=True)
    need(STATE.resolve(strict=True)==STATE and STATE.stat().st_uid==0 and STATE.stat().st_mode&0o777==0o700,
         'different controller state location')
    api['save'](STATE/'SOURCE.json',dict(commit=commit, files=members))
    plan = api['save'](STATE/'OPERATOR_PLAN.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                                 destination=str(OP),members=members))
    need(digest(donor['SEALER']) == donor['SEALER_SHA'], 'different sealer')
    if not OP.exists():
        subprocess.run([str(donor['SEALER']),plan['path'],'--plan-sha256',plan['sha256'],
                        '--self-sha256',donor['SEALER_SHA']],check=True)
    pin = api['package'](OP)
    need(api['read'](pin)['plan_sha256']==plan['sha256'], 'different installed operator')
    return pin


def inputs(api, donor):
    recipe = api['fixed'](donor['RECIPE'],donor['RECIPE_SHA'])
    deps = {name:recipe['deps'][name] for name in ('anyhow','libc','serde_json','sha2')}
    deps['serde'] = dict(path=str(SERDE),sha256='cb2e98826e22c1c6480305dce574448a75c3b2d0969c76851725d1c7ba2899bc')
    for pin in [recipe['compiler'],*deps.values()]:
        need(api['ref'](Path(pin['path']))==pin,'compiler or dependency has changed')
    return dict(operator=api['package'](OP),source=api['ref'](STATE/'SOURCE.json'),compiler=recipe['compiler'],
                dependencies=deps,sources={name:api['ref'](OP/name) for name in SOURCES})


def command(api, donor):
    pins=inputs(api,donor)
    args=[pins['compiler']['path'],'--edition=2024','-C','opt-level=2','-C','strip=symbols',
          '--cfg','feature="anza-obsolete-168"',str(OP/'main.rs'),'-L','dependency='+str(SERDE.parent)]
    for name,pin in pins['dependencies'].items():
        args.extend(['--extern',name+'='+pin['path']])
    return [*args,'-o','/tmp/retire']


def funding(api):
    pricer=module(COMPUTE,'bd7d97463b48a875feaca24fb8a3a52cfc5d8d4a4dcbc839cc4dc8c5e4dc2d9f')
    # This bounded build is a separate expense. Preserve the entire 6 GiB for
    # the as-yet-unbuilt fifth-143 image and charge the trace tool on top.
    whole, room = pricer['current'](api,6<<30)
    need(whole['package']['sha256']==P74 and whole['writer']['sha256']==V105
         and len(room['active169'])==1 and room['active169'][0]['invocation_id']=='7e4d7e539b164002a42840e5059fdfa9',
         'different shared provider, writer or guard')
    return whole, room


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('stage','price','build','worker','check','apply'))
    ap.add_argument('ticket',nargs='*')
    args=ap.parse_args()
    need(os.geteuid()==0 and __debug__, 'requires normal root interpreter')
    os.umask(0o077)
    api=module(PRICE,'33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00')
    donor=module(BUILDER,'0b584f51885789d8e2fae67776848fbe63463517dcec050e6eb4e9d82cf1879f')
    if args.action=='stage':
        return stage(api,donor)
    need(Path(__file__).resolve()==OP/'dispatch_fallback168.py', 'call the sealed operator')
    api['package'](OP)
    # The previous bounded launcher checks cgroup limits, books all three resources
    # under the shared lock, validates PID1 exit and seals the executable.
    scope=donor['book'].__globals__
    scope.update(OP=OP,WORK=BUILD,TOOL=TOOL,SOURCES=SOURCES,booked_inputs=lambda a:inputs(a,donor),
                 compile_args=lambda a:command(a,donor),funding=funding)
    if args.action=='price':
        whole,room=funding(api)
        caps=dict(home=64<<20,ram=512<<20,cpu=500000)
        margin=dict(home=room['available_for_input']-caps['home'],ram=room['ram_after_other_bookings']-caps['ram'],
                    cpu=room['cpu_after_other_bookings']-caps['cpu'])
        return dict(fits=whole['fits'] and min(margin.values())>=0,margin=margin,caps=caps,
                    provider=room['provider'],writer=room['writer'],fleet=room['fleet'])
    if args.action=='build':
        return donor['book'](api)
    if args.action=='worker':
        need(len(args.ticket)==2,'expected build ticket and digest')
        return donor['worker'](api,dict(path=args.ticket[0],sha256=args.ticket[1]))
    complete=api['read'](api['ref'](BUILD/'BUILD.json'))
    donor['confirm'](api,complete['ticket'])
    plan=OP/'anza_obsolete_168_trace_plan.json'
    binary=TOOL/'retire'
    need(digest(binary)==complete['artifact']['sha256'],'different sealed executable')
    argv=[str(binary),str(plan),digest(plan),digest(binary)]
    if args.action=='check':
        argv.append('--check-only')
    os.execv(str(binary),argv)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True),flush=True)
