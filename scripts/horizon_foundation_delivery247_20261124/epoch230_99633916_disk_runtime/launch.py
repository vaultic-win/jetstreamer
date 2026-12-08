"""Admit and start the guarded, disk-backed epoch 230 checkpoint."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path('/var/lib/jetstreamer')
OPS = runpy.run_path(str(BASE / 'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
REF, BOUND, SHOW, RUN, SEAL = (OPS[key] for key in ('ref', 'bound', 'show', 'run', 'seal'))
TOOLS = Path(__file__).resolve().parent
STATE = BASE / 'horizon230-99633916-disk-production-v1'
RELEASE = BASE / 'horizon230-99633916-disk-fleet-v1/acceptance.json'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1')
UNIT = 'horizon-qualify-230-retained-99633916-disk-v1.service'
CONTROLLER = 'qa-230-retained-99633916-disk-controller-v1.service'
GUARD = 'horizon-230-retained-99633916-disk-protective-v1'
TERMINAL = 'epoch230-retained-99633916-disk-terminal-v1.service'
FLAG = '--retained230-99633916-disk-quote'
FIRST, LAST = 99_603_084, 99_633_916
FIELDS = OPS['OWNER_FIELDS']
NATIVE_OWNER_FIELDS = ('Id,LoadState,ActiveState,SubState,InvocationID,MainPID,NRestarts,Result,Job,'
                       'Restart,KillMode,Delegate,ControlGroup,MemoryMax,MemorySwapMax,ExecStart,AllowedCPUs')


def validated_release():
    ref = REF(RELEASE)
    release = BOUND(ref)
    assert release['schema'] == 'foundation-epoch230-99633916-disk-fleet-release-v1'
    assert release['admission_authorized'] is release['publication_authorized'] is False
    proof = BOUND(release['qualification'])
    assert proof['same_cutoff_equivalent'] is True
    assert proof['previous_release'] == release['previous_release']
    assert proof['admission_issued'] is proof['publication_authorized'] is False
    for key in ('roster', 'fleet', 'profile', 'preflight', 'collector', 'build_drain'):
        assert proof[key] == release[key] == REF(release[key]['path']), key
    assert release['cadence_entry'] == release['binding'] == REF(release['binding']['path'])
    profile = BOUND(release['profile'])
    assert (profile['unit'], profile['run_root'], profile['slots']) == (UNIT, str(ROOT), [FIRST, LAST])
    assert profile['schema'] == 'foundation-epoch230-99633916-disk-runtime-profile-v1'
    assert profile['publication_authorized'] is profile['production_admitted'] is False
    assert profile['tmpfs_bytes'] == profile['swap_bytes'] == 0
    assert BOUND(release['preflight'])['namespace_drained'] is True
    sources = REF(TOOLS / 'installed-source.json')
    for member in BOUND(sources)['deployed'].values():
        assert REF(member['path']) == member
    return ref, release, profile, sources


def fresh_quote(release, profile):
    prior = OPS['window'](release, 35)
    folder = BASE / f'horizon262-foundation-roster-230-99633916-launch-{time.time_ns()}'
    ref = json.loads(RUN(release['roster']['path'], folder, FLAG, timeout=75))
    assert ref == REF(folder / 'roster.json')
    doc = BOUND(ref)
    quote = doc['focused_230_quote']
    assert doc['schema'] == 'foundation-epoch230-99633916-disk-roster-v1'
    assert doc['publication_authorized'] is doc['admission_issued'] is False
    assert quote['profile'] == release['profile'] and quote['preflight'] == release['preflight']
    assert (quote['first_slot'], quote['last_slot'], quote['workspace_filesystem']) == (FIRST, LAST, 'ext4')
    assert doc['capacity']['candidate_disk_bytes'] == (474 << 30) + (128 << 20)
    assert doc['capacity']['candidate_total_memory_bytes'] == (131 << 30) + (512 << 20)
    assert quote['sampled_tree_cap_bytes'] == profile['disk_bytes_whole_tree'] == 464 << 30
    return prior, ref, doc


def locked_fit(prior, release, profile, roster, own=None):
    assert OPS['window'](release, 35) == prior and 0 <= time.time() - roster['recorded_unix_seconds'] < 90
    owners = {name: SHOW(name) for name in roster['owners']}
    for name, row in owners.items():
        expected = roster['owners'][name]['systemd']
        assert row == {key: expected[key] for key in row}, name
    guard_cpus = {}
    for row in roster['periodic_guards'].values():
        assert SHOW(row['timer'], 'ActiveState,InvocationID,Unit') == dict(
            ActiveState='active', InvocationID=row['timer_invocation_id'], Unit=row['unit'])
        guard_cpus[row['unit']] = SHOW(row['unit'], 'AllowedCPUs')
    live = {line.split()[0] for line in RUN('systemctl','list-units','--type=service',
            '--state=running,activating','--no-legend','--plain','--no-pager').splitlines()
            if line.startswith(OPS['RELATED'])}
    support = {}
    covered = owners.keys() | guard_cpus.keys()
    if own:
        assert own == SHOW(CONTROLLER,NATIVE_OWNER_FIELDS)
        covered = covered | {CONTROLLER}
    known = {
        'qa-229-hourly-98977566-disk-trace-controller-v1.service': (
            BASE/'horizon229-98977566-trace-fleet-v1/controller-launch.json', 2560 << 20, 64 << 20),
        'epoch266-window-115114663-retained-terminal-v1.service': (
            BASE/'horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json', 1 << 30, 64 << 20),
    }
    for name in sorted(live - covered):
        if name not in known:
            raise RuntimeError(f'live owner needs an exact 230 fit binding: {name}')
        path, ram, disk = known[name]
        receipt = REF(path)
        details = BOUND(receipt)
        owner = SHOW(name)
        assert details['publication_authorized'] is False and owner == {key: details['owner'][key] for key in owner}
        assert owner['MemoryMax'] == str(ram) and owner['MemorySwapMax'] == '0'
        # The active census already adds the separately identified epoch 229 supervisor RAM.
        native_supervisor = roster.get('epoch229_home_scratch_supervisor')
        included = isinstance(native_supervisor, dict) and native_supervisor.get('InvocationID') == owner['InvocationID']
        support[name] = dict(owner=owner, receipt=receipt, ram=0 if included else ram, disk=disk)
    protected = set(profile['physical_cpu_scope'])
    controller_scope = {profile['controller_cpu'], profile['controller_cpu'] + 64} if own else set()
    restricted = [row for name,row in owners.items() if not own or name!=CONTROLLER]
    restricted.extend(guard_cpus.values())
    restricted.extend(row['owner'] for row in support.values())
    for row in restricted:
        assert OPS['cpu_set'](row['AllowedCPUs']).isdisjoint(protected), row
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask = os.sched_getaffinity(int(task.name))
            if len(mask) != os.cpu_count() and mask & protected and (task/'cmdline').read_bytes():
                assert own and int(task.parent.parent.name) == int(own['MainPID']) and mask <= controller_scope, task
        except (ProcessLookupError, FileNotFoundError):
            continue
    fs = os.statvfs('/home/ubuntu')
    assert Path('/home/ubuntu').stat().st_dev == roster['filesystem_device']
    avail = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                 if line.startswith('MemAvailable:'))
    cap = roster['capacity']
    assert cap['protected_226_suffix_state']=='verified-closed'
    ram = sum(row['ram'] for row in support.values())
    disk = sum(row['disk'] for row in support.values())
    margins = dict(home_bytes=min(fs.f_bavail*fs.f_frsize,cap['available_disk_bytes'])-cap['required_disk_bytes']-disk,
                   live_ram_bytes=min(avail,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-ram,
                   hard_ram_bytes=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-ram)
    assert cap['fits'] and min(margins.values()) >= 0, margins
    return dict(owners=owners, guard_cpus=guard_cpus, support=support, margins=margins)


def new_unit(name, properties, command, environment=None):
    RUN('systemd-run','--quiet','--service-type=exec','--unit='+name,
        *('--property='+item for item in properties),
        *('--setenv='+key+'='+value for key,value in (environment or {}).items()),'--',*command,timeout=20)
    return SHOW(name)


def absent(name):
    return SHOW(name,'LoadState,ActiveState,Job') == dict(LoadState='not-found',ActiveState='inactive',Job='')


def dispatch():
    ref, release, profile, sources = validated_release()
    prior, quote, roster = fresh_quote(release, profile)
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit = locked_fit(prior,release,profile,roster)
        assert not STATE.exists() and not ROOT.exists() and absent(CONTROLLER) and absent(UNIT)
        STATE.mkdir(mode=0o755); STATE.chmod(0o755)
        proof = SEAL(STATE/'controller-fit.json',dict(release=ref, roster=quote, source=sources,
                                                    publication_authorized=False, **fit))
        props=['AllowedCPUs=63','CPUAffinity=63','MemoryMax=512M','MemorySwapMax=0','RuntimeMaxSec=900',
               'KillMode=control-group','Restart=no','NoNewPrivileges=yes','UMask=0077']
        new_unit(CONTROLLER,props,['/usr/bin/python3','-IB',str(Path(__file__).resolve()),'run'])
        owner=SHOW(CONTROLLER,NATIVE_OWNER_FIELDS)
        assert (owner['ActiveState'],owner['AllowedCPUs'],owner['MemoryMax'],owner['MemorySwapMax']) == (
            'active','63',str(512<<20),'0')
        return SEAL(STATE/'controller-launch.json',dict(schema='foundation-epoch230-99633916-disk-controller-launch-v1',
                    owner=owner,profile=release['profile'],fit=proof,publication_authorized=False))


def wait(predicate, seconds, description):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        answer=predicate()
        if answer:
            return answer
        time.sleep(.15)
    raise TimeoutError(description)


def create_projection(profile, profile_ref):
    assert Path('/home/ubuntu').stat().st_dev == STATE.stat().st_dev
    ROOT.mkdir(mode=0o700); os.chown(ROOT,1000,1000)
    for entry in ('ledger','output','scratch','receipts','state'):
        path=ROOT/entry; path.mkdir(mode=0o700); os.chown(path,1000,1000)
    profile_link=STATE/'profile.json'
    with profile_link.open('xb') as f:
        f.write(Path(profile_ref['path']).read_bytes()); f.flush(); os.fchmod(f.fileno(),0o444); os.fsync(f.fileno())
    assert REF(profile_link)['sha256']==profile_ref['sha256']
    (STATE/'startup').mkdir(mode=0o755); (STATE/'startup').chmod(0o755)
    (STATE/'guard-receipts').mkdir(mode=0o700)
    bindings=[]
    for row in profile['readonly_bindings']:
        source=Path(row['path']); target=Path(row['destination']); stat=source.stat()
        assert source.resolve()==source and target.is_relative_to(ROOT/'ledger')
        assert (stat.st_dev,stat.st_ino,stat.st_size,stat.st_ctime_ns,stat.st_mtime_ns) == tuple(
            row[key] for key in ('device','inode','size','ctime_ns','mtime_ns'))
        target.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        for parent in target.parents:
            if parent==ROOT/'ledger': break
            parent.chmod(0o755)
        with target.open('xb') as f:
            os.fchmod(f.fileno(),0o444)
        bindings.append(f'{source}:{target}')
    return bindings


def live_sample(startup, invocation, planned, profile):
    for path in sorted((STATE/'guard-receipts').glob('sample-*.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True):
        ident=path.stem.removeprefix('sample-')
        if not startup['native'].completed_sample(GUARD+'.service',ident):
            continue
        reference,row,_=startup['native'].read_document(path,0,writable=True)
        assert row['guard_invocation_id']==ident and row['producer_invocation_id']==invocation
        assert row['plan_sha256']==planned['sha256'] and row['producer_stop_enabled'] and row['trip_reason'] is None
        if not row['workers']:
            return None
        assert len(row['workers'])==1
        proc=Path('/proc')/str(row['workers'][0][0]); exe=proc/'exe'
        try:
            assert exe.readlink().name=='historical-worker'
            assert (proc/'cgroup').read_text().strip()==f'0::/system.slice/{UNIT}'
            assert REF(exe)['sha256']==profile['worker']['sha256']
        except (FileNotFoundError,ProcessLookupError):
            return None
        path.chmod(0o400)
        assert REF(path)==reference
        return reference
    return None


def launch_worker(release, profile, roster_ref, quote, fit, deadline):
    def available(seconds):
        remaining=min(seconds,deadline-time.monotonic())
        if remaining<1:
            raise TimeoutError('the protected startup window reached its drain allowance')
        return remaining

    floor=quote['minimum_free_bytes']
    binds=create_projection(profile,release['profile'])
    admission=SEAL(STATE/'admission.json',dict(schema='foundation-epoch230-focused-admission-v1',epoch=230, profile=release['profile'],
        bootstrap_custody=profile['bootstrap_custody'],preflight=release['preflight'],roster=roster_ref,
        admitted=True,publication_authorized=False,first_slot=FIRST,first_recorded_slot=FIRST,last_slot=LAST,minimum_free_bytes=floor,
        live_fit=fit))
    plan=SEAL(STATE/'runner-plan.json',dict(schema='foundation-epoch230-99633916-disk-startup-v1',unit=UNIT,
        profile=release['profile'],run_root=str(ROOT),guard=profile['guard'],maximum_root_physical_bytes=464<<30,
        node_sha256=profile['node']['sha256'],argv=profile['argv'],guard_plan_path=str(STATE/'guard-plan.json'),
        minimum_free_bytes=floor,release_root=str(STATE/'startup'),disk_layout_sha256=REF(TOOLS/'disk_layout.py')['sha256']),0o444)
    assets=STATE/'assets'; assets.mkdir(mode=0o755); assets.chmod(0o755)
    for name in ('disk_startup.py','disk_layout.py','epoch227_split_startup.py','epoch229_demotion_startup.py'):
        target=assets/name
        with target.open('xb') as f:
            f.write((TOOLS/name).read_bytes()); f.flush(); os.fchmod(f.fileno(),0o444); os.fsync(f.fileno())
        assert REF(target)['sha256']==REF(TOOLS/name)['sha256']
    runner=assets/'disk_startup.py'; startup=runpy.run_path(str(runner)); startup['scope'](BOUND(plan))
    opts=['User=1000','Group=1000','AllowedCPUs=26-27,56-57,59-62','CPUAffinity=26-27,56-57,59-62',
          'MemoryMax=128G','MemorySwapMax=0','RuntimeMaxSec=28800','KillMode=control-group','Restart=no',
          'OOMPolicy=kill','TimeoutStopSec=15','ProtectSystem=strict','ProtectHome=read-only','NoNewPrivileges=yes','UMask=0077',
          f'ReadWritePaths={ROOT}','ReadOnlyPaths=/tmp /var/tmp '+ ' '.join(str(ROOT/p) for p in profile['readonly_directories']),
          'BindReadOnlyPaths='+ ' '.join(binds),'StandardOutput=journal','StandardError=inherit']
    new_unit(UNIT,opts,['/usr/bin/python3','-IB',str(runner),'--run',plan['path'],plan['sha256']],profile['environment'])
    try:
        wait((ROOT/'receipts/startup-ready.json').is_file,available(15),'disk runner did not signal readiness')
        identity=startup['native'].producer_identity(UNIT); invocation=identity['producer_invocation_id']
        token=STATE/'startup'/invocation; token.mkdir(mode=0o755); token.chmod(0o755)
        guard=SEAL(STATE/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,
            invocation_id=invocation,filesystem='/home/ubuntu',minimum_free_bytes=floor,worker_root=str(ROOT),
            maximum_worker_vmas=3_500_000,maximum_root_physical_bytes=464<<30,receipt_directory=str(STATE/'guard-receipts')))
        artifact=profile['guard']
        RUN('systemd-run','--quiet','--unit='+GUARD,'--on-active=150ms','--on-unit-inactive=5s','--timer-property=AccuracySec=100ms',
            '--property=Type=oneshot','--property=AllowedCPUs=46','--property=CPUAffinity=46','--property=MemoryMax=1G',
            '--property=MemorySwapMax=0','--property=TimeoutStartSec=20','--property=StartLimitIntervalSec=0',
            artifact['path'],guard['path'],'--plan-sha256',guard['sha256'],'--self-sha256',artifact['sha256'])
        started=json.loads(RUN('/usr/bin/python3','-IB',runner,'--issue',plan['path'],plan['sha256'],timeout=available(90)))
        startup_ref=SEAL(STATE/'startup-release.json',started)
        token_dir=STATE/'tokens'/invocation; token_dir.mkdir(mode=0o700,parents=True)
        token_ref=SEAL(token_dir/'guard-admission.json',dict(unit=UNIT, invocation_id=invocation,
            guard_plan=guard,admission=admission,guard_timer_invocation=started['timer']['InvocationID']))
        accepted=SEAL(STATE/'guard-release-fit.json',dict(schema='foundation-epoch230-99633916-disk-guard-release-fit-v1',
            roster=roster_ref,guard_plan=guard,invocation_id=invocation,startup_release=startup_ref,publication_authorized=False))
        sample=wait(lambda:live_sample(startup,invocation,guard,profile),available(85),'guard did not observe the exact worker')
        pid=identity['main_pid']; running=SHOW(UNIT,'Id,ActiveState,SubState,InvocationID,MainPID,NRestarts,LoadState,Result')
        assert running['InvocationID']==invocation and running['MainPID']==str(pid) and running['ActiveState']=='active'
        evidence=dict(unit=UNIT,active_state=running['ActiveState'],sub_state=running['SubState'],invocation_id=invocation,
                      main_pid=pid,restarts=int(running['NRestarts']),load_state=running['LoadState'],result=running['Result'])
        registered=SEAL(STATE/'cadence-registration.json',dict(schema='jetstreamer-historical-performance-launch-receipt-v1',
            kind='epoch230-private-retained-99633916-disk-window',epoch=230,unit=UNIT,run_root=str(ROOT),invocation_id=invocation,
            main_pid=pid,process_start_ticks=identity['main_pid_start_ticks'],bootstrap_slot=FIRST-1,first_replay_slot=FIRST,
            target_slot=LAST,terminal_slot=LAST,launched=True,entry_replay_requested=True,canonical_epoch_publication_authorized=False,
            node_path=profile['node']['path'],worker=profile['worker'],profile=release['profile'],bootstrap_custody=profile['bootstrap_custody'],
            admission=admission,runner_plan=plan,launch_token=token_ref,guard_plan=guard,active_guard=sample,
            guard_release_fit=accepted,evidence=dict(units=[evidence]),
            remote_mutations=False,r2_mutations=False))
        collector=release['collector']
        watcher=new_unit(TERMINAL,['AllowedCPUs=47','CPUAffinity=47','MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=29040',
            'KillMode=control-group','TimeoutStopSec=10','Restart=no','NoNewPrivileges=yes','UMask=0077'],
            [collector['path'],'monitor-hourly230-99633916-disk-terminal',registered['sha256']])
        assert watcher['ActiveState']=='active' and watcher['AllowedCPUs']=='47'
        watch=SEAL(STATE/'terminal-watcher.json',dict(schema='foundation-epoch230-hourly-terminal-watcher-v1',unit=TERMINAL,
            registration=registered,artifact=collector,watcher=watcher,publication_authorized=False))
        return dict(launch=registered,guard=guard,first_live_guard=sample,watcher=watch)
    except BaseException as error:
        RUN('systemctl','stop',UNIT,timeout=20)
        if SHOW(GUARD+'.timer','LoadState')['LoadState']=='loaded':
            RUN('systemctl','stop',GUARD+'.timer',timeout=5)
        if SHOW(TERMINAL,'ActiveState')['ActiveState']=='active':
            RUN('systemctl','stop',TERMINAL,timeout=15)
        registration=STATE/'cadence-registration.json'
        if registration.exists():
            registration.rename(STATE/'failed-cadence-registration.json')
        SEAL(STATE/'failed-startup.json',dict(reason=str(error),producer=SHOW(UNIT),
             guard_timer=SHOW(GUARD+'.timer','ActiveState,Job'),publication_authorized=False))
        raise


def start():
    ref,release,profile,sources=validated_release()
    dispatch_ref=wait(lambda:(STATE/'controller-launch.json').is_file() and REF(STATE/'controller-launch.json'),
                      15,'controller launch receipt did not arrive')
    dispatch=BOUND(dispatch_ref); owner=dispatch['owner']
    assert owner==SHOW(CONTROLLER,NATIVE_OWNER_FIELDS)
    assert owner['InvocationID']==os.environ['INVOCATION_ID'] and int(owner['MainPID'])==os.getpid()
    assert BOUND(dispatch['fit'])['release']==ref and BOUND(dispatch['fit'])['source']==sources
    deadline=time.monotonic()+40
    while True:
        try:
            prior,quote,roster=fresh_quote(release,profile)
            break
        except subprocess.CalledProcessError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(.5)
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=locked_fit(prior,release,profile,roster,owner)
        assert all(absent(unit) for unit in (UNIT,GUARD+'.service',GUARD+'.timer',TERMINAL))
        result=launch_worker(release,profile,quote,roster['focused_230_quote'],fit,prior[1]/1e6-45)
    return result


def main():
    assert __debug__ and os.geteuid()==0 and sys.argv[1:] in (['dispatch'],['run'])
    os.umask(0o077)
    operation=dispatch if sys.argv[1]=='dispatch' else start
    print(json.dumps(operation(),sort_keys=True),flush=True)


if __name__=='__main__':
    main()
