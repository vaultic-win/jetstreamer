"""Start and supervise the registered private epoch 229 Bank trace."""
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path('/var/lib/jetstreamer')
STATE = BASE/'horizon229-98977566-trace-runtime-v1'
KIT = BASE/'horizon229-98977566-trace-fleet-v1'
SCOPE_PATH = BASE/'horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json'
OPS = runpy.run_path(str(BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
RUN, SHOW, REF, BOUND, SEAL = (OPS[key] for key in ('run','show','ref','bound','seal'))
UNIT = 'horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service'
SUPERVISOR = 'qa-229-hourly-98977566-disk-trace-controller-v1.service'
GUARD = 'horizon-229-hourly-98978468-bank98977566-trace-protective-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1')
BOOTSTRAP, FIRST, LAST = 98_939_266, 98_939_267, 98_978_468
OUTPUT = ROOT/f'output/epoch-229-{FIRST}-{LAST}.jet'
FLAG = '--demotion229-window-98978468-bank98977566-trace-quote'
RUNTIME = 24_300
LAUNCHER_MEMORY = (2 << 30) + (512 << 20)
EVIDENCE = 256 << 20
WORKER_RAM = 128 << 30
GUARD_CAP = 136 << 30
SAMPLING_ALLOWANCE = 10 << 30
SCOPE = set(range(6))|{9,11,24,25}
PHYSICAL = SCOPE|{cpu+64 for cpu in SCOPE}
CPU = '0-5,24-25'
TRACE_FILTER = 'epoch229_frozen_bank|epoch229_slot_hashes child=98977566|9897756[456]|failed to match hash|historical trace'


def native_module(path):
    spec=importlib.util.spec_from_file_location('registered229_disk_runner',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def wait(predicate, timeout, purpose):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        value=predicate()
        if value:
            return value
        time.sleep(0.2)
    raise TimeoutError(purpose)


def fingerprint(path):
    item=Path(path).stat()
    return [item.st_dev,item.st_ino,item.st_size,item.st_mtime_ns,item.st_ctime_ns]


def file_projection(row):
    source,target=Path(row['source']),Path(row['target'])
    assert source.resolve()==source and source.is_file() and fingerprint(source)==row['stamp'],source
    assert target.resolve()==target and target.is_file() and target.stat().st_size==0,target
    return f'{source}:{target}'


def prepare(scope):
    source=BOUND(scope); plan=source['runner_plan_candidate']; images=STATE/'images'
    assert not ROOT.exists() and not STATE.exists()
    assert source['slots']==[FIRST,LAST] and plan['unit']==UNIT and plan['run_root']==str(ROOT)
    assert ROOT.parent.stat().st_dev == STATE.parent.stat().st_dev
    fixture=BOUND(source['inert_guard_acceptance'])
    assert fixture['private_trace_started'] is False and fixture['runner']['sha256']==source['runner']['sha256']
    reference=source['runner']; runner_dir=KIT/'tools';assert runner_dir.is_dir()
    runner=REF(runner_dir/'trace-disk-startup.py');assert runner['sha256']==reference['sha256']
    STATE.mkdir(mode=0o755);STATE.chmod(0o755)
    for leaf in ('startup','guard-receipts','images'):
        path=STATE/leaf;path.mkdir(mode=0o700 if leaf=='guard-receipts' else 0o755)
        if leaf!='guard-receipts':path.chmod(0o755)
    ROOT.mkdir(mode=0o700);os.chown(ROOT,1000,1000)
    for leaf in ('ledger','output','scratch','receipts','state'):
        path=ROOT/leaf;path.mkdir(mode=0o700);os.chown(path,1000,1000)
    for row in plan['readonly_inputs']:
        dest=Path(row['target']);assert dest.is_relative_to(ROOT/'ledger')
        dest.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        for existing in dest.parents:
            if existing==ROOT/'ledger':break
            existing.chmod(0o755)
        dest.touch(mode=0o444,exist_ok=False)
        file_projection(row)
    node=Path(source['node_projection']['target']);assert node.parent==images
    node.touch(mode=0o555,exist_ok=False)
    file_projection(source['node_projection'])
    return SEAL(STATE/'profile.json',dict(schema='foundation-epoch229-hourly-demotion-profile-v1',epoch=229,
         unit=UNIT,run_root=str(ROOT),range=[FIRST,LAST],source=scope,native_acceptance=source['parent_acceptance'],
         node=source['node'],worker=source['worker'],runner=runner,startup_fixture=source['inert_guard_acceptance'],
         guard=plan['guard'],historical_trace=False,frozen_bank_trace=True,capture_directory=None,argv=plan['argv'],
         publication_authorized=False))


def manager():
    owner=SHOW(SUPERVISOR)
    assert owner['InvocationID']==os.environ['INVOCATION_ID'] and owner['MainPID']==str(os.getpid())
    assert owner['AllowedCPUs']=='9' and owner['MemoryMax']==str(LAUNCHER_MEMORY) and owner['MemorySwapMax']=='0'
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+SUPERVISOR
    return owner


def fit_terms(roster, caps, supplemental):
    disk=os.statvfs('/home/ubuntu')
    available=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    extra_ram=sum(entry['ram_bytes'] for entry in supplemental.values())
    extra_disk=sum(entry['disk_bytes'] for entry in supplemental.values())
    return dict(home_bytes=min(caps['available_disk_bytes'],disk.f_bavail*disk.f_frsize)-caps['required_disk_bytes']-extra_disk,
        live_ram_bytes=min(caps['available_memory_bytes'],available)-caps['required_remaining_memory_bytes']-extra_ram,
        hard_ram_bytes=caps['host_total_memory_bytes']-caps['required_hard_memory_bytes']-extra_ram)


def measured_peers(roster, own):
    # The native candidate ceiling already includes its bound supervisor.
    assert SHOW(SUPERVISOR)==own
    safe_roster=dict(roster)
    # current_owners uses the independently sealed systemd record for every unit in owners.
    safe_roster['owners']=dict(roster['owners'])|{SUPERVISOR:dict(systemd=own)}
    peers, guards, support=OPS['current_owners'](safe_roster)
    assert peers.pop(SUPERVISOR)==own
    for record in [*peers.values(),*guards.values(),*(row['owner'] for row in support.values())]:
        assert OPS['cpu_set'](record['AllowedCPUs']).isdisjoint(PHYSICAL),record
    for cpu in SCOPE:
        path=Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list')
        assert path.read_text().strip()==f'{cpu},{cpu+64}'
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            if os.sched_getaffinity(int(task.name)) & PHYSICAL and (task/'cmdline').read_bytes():
                affinity=os.sched_getaffinity(int(task.name))
                assert len(affinity)==os.cpu_count() or (task/'cgroup').read_text().strip()=='0::/system.slice/'+SUPERVISOR,task
        except (FileNotFoundError,ProcessLookupError):
            pass
    return peers,guards,support


def guard_drained():
    timer=SHOW(GUARD+'.timer','ActiveState,Job')
    if timer['ActiveState']!='inactive':RUN('systemctl','stop',GUARD+'.timer')
    def closed():
        status=SHOW(GUARD+'.service','ActiveState,MainPID,ControlGroup,Job')
        return status if status['ActiveState'] in ('inactive','failed') and status['MainPID']=='0' and not (
            status['ControlGroup'] or status['Job'] or (Path('/sys/fs/cgroup/system.slice')/(GUARD+'.service')).exists()) else None
    return wait(closed,25,'epoch 229 trace guard did not drain')


def active_worker(native, invocation, plan_ref, worker):
    for entry in sorted((STATE/'guard-receipts').glob('sample-*.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True):
        gid=entry.stem.removeprefix('sample-')
        if not native.completed_sample(GUARD+'.service',gid):
            continue
        _,row,raw=native.read_document(entry,0,writable=True)
        assert row['guard_invocation_id']==gid and row['producer_invocation_id']==invocation and row['plan_sha256']==plan_ref['sha256']
        assert row['trip_reason'] is None and row['producer_stop_enabled'] is True
        assert row['maximum_root_physical_bytes']==GUARD_CAP
        if not row['workers']:
            return None
        assert len(row['workers'])==1
        proc=Path(f"/proc/{row['workers'][0][0]}")
        try:
            path=(proc/'exe').readlink()
            assert path.name=='historical-worker' and path.is_relative_to(ROOT/'scratch/.historical-runtime')
            assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+UNIT
            assert REF(proc/'exe')['sha256']==worker['sha256']
        except (FileNotFoundError, ProcessLookupError):
            return None
        return row,raw
    return None


def private_bytes(path, raw):
    with path.open('xb') as out:
        out.write(raw);out.flush();os.fchmod(out.fileno(),0o400);os.fsync(out.fileno())
    return REF(path)


def first_progress(child, launch, invocation, worker, guard_ref, native):
    time_limit=time.monotonic()+RUNTIME
    while child.poll() is None and time.monotonic()<time_limit:
        reply=RUN('journalctl','-b','--no-pager','-o','json','-n','80',f'_SYSTEMD_INVOCATION_ID={invocation}',
                  '--grep=progress slot [0-9]+/',timeout=20)
        positions=[]
        for raw in reply.splitlines():
            item=json.loads(raw);matched=re.search(r'progress slot (\d+)/'+str(LAST),item['MESSAGE'])
            if matched:
                slot=int(matched[1]);assert BOOTSTRAP<=slot<=LAST
                if slot == BOOTSTRAP:
                    continue
                if not positions or slot>positions[-1]['slot']:
                    positions.append(dict(slot=slot,utc_usec=int(item['__REALTIME_TIMESTAMP']),journal_cursor=item['__CURSOR']))
        if len(positions)>1:
            sample=active_worker(native,invocation,guard_ref,worker)
            if sample is not None:
                row,body=sample;stamp=private_bytes(STATE/'first-progress-guard.json',body)
                proof=SEAL(STATE/'first-protected-progress.json',dict(schema='foundation-epoch229-98977566-first-protected-progress-v1',
                    invocation_id=invocation,registration=launch,guard=stamp,worker_pid=row['workers'][0][0],
                    first=positions[:2],latest=positions[-1],publication_authorized=False))
                print(json.dumps(proof,sort_keys=True),flush=True)
                break
        try:
            child.wait(timeout=12)
        except subprocess.TimeoutExpired:
            pass


def finish(child, start, invocation):
    child.wait(timeout=RUNTIME+120)
    observed=SHOW(UNIT,'ActiveState,MainPID,ControlGroup,Job,ExecMainStatus,ExecMainCode,InvocationID,Result')
    true_status=int(observed['ExecMainStatus']);assert observed['InvocationID']==invocation
    assert observed['ActiveState'] in ('failed','inactive') and observed['MainPID']=='0' and not observed['ControlGroup'] and not observed['Job']
    drained={k:observed[k] for k in ('ActiveState','MainPID','ControlGroup','Job')}
    assert not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
    stopped=guard_drained()
    pid1=RUN('journalctl','-b','--no-pager','-o','json','_PID=1','_UID=0',f'UNIT={UNIT}',f'INVOCATION_ID={invocation}',timeout=25)
    events=[json.loads(line) for line in pid1.splitlines()]
    assert any(row['UNIT']==UNIT and row['INVOCATION_ID']==invocation for row in events)
    log=RUN('journalctl','-b','--no-pager','-o','short-iso-precise','-n','1500',f'_SYSTEMD_INVOCATION_ID={invocation}',timeout=25)
    trace=RUN('journalctl','-b','--no-pager','-o','short-iso-precise','-n','512',f'_SYSTEMD_INVOCATION_ID={invocation}',
              '--grep='+TRACE_FILTER,timeout=25)
    comparison=private_bytes(STATE/'vote-boundary-trace.log',(trace+'\n').encode()[-(4<<20):])
    expected='accounts_hash=45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU last_blockhash=Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ '
    checkpoint=any(f'historical checkpoint slot={LAST} ' in line and expected in line and ' complete=true ' in line for line in log.splitlines())
    artifact=None; length=None
    if OUTPUT.is_file():
        meta=OUTPUT.lstat();assert OUTPUT.resolve()==OUTPUT and meta.st_nlink==1
        for p,mode in ((OUTPUT,0o400),(OUTPUT.parent,0o500)):
            os.chown(p,0,0);p.chmod(mode)
        artifact=REF(OUTPUT);length=OUTPUT.stat().st_size
    stop=STATE/'guard-receipts/stop-completion.json'
    closed=SEAL(STATE/'terminal.json',dict(schema='foundation-epoch229-hourly-demotion-terminal-v1',epoch=229,launch=start,
          invocation_id=invocation,producer=drained,guard=stopped,guard_drained=True,exit_status=true_status,
          pid1=private_bytes(STATE/'pid1.jsonl',(pid1+'\n').encode()),terminal_journal_tail=private_bytes(STATE/'worker.journal',log.encode()[-(2<<20):]),
          vote_boundary_trace=comparison,private_output=artifact,output_bytes=length,publication_authorized=False,
          protected_repair_boundary=None,protective_stop=REF(stop) if stop.is_file() else None,
          terminal_checkpoint_verified=bool(true_status==0 and checkpoint and artifact and not stop.is_file()),
          next_action='Compare the frozen parent Bank and child SlotHashes with the signed votes at the private trace boundary.'))
    print(json.dumps(closed,sort_keys=True),flush=True)


def launch(release):
    owner=manager(); scope=release['scope']
    assert Path(scope['path'])==SCOPE_PATH
    prepared=BOUND(scope); profile_ref=REF(STATE/'profile.json');profile=BOUND(profile_ref)
    assert release['profile']==profile_ref and profile['source']==scope and release['launcher']==REF(Path(__file__))
    assert REF(release['roster']['path'])==release['roster']
    sources=BOUND(release['qualification'])['source_provenance']
    assert all(REF(item['path'])==item for item in sources['deployed'].values())
    directory=BASE/f'horizon262-foundation-roster-229-98977566-native-admission-{time.time_ns()}'
    quoted=json.loads(RUN(release['roster']['path'],directory,FLAG,timeout=75));assert quoted==REF(directory/'roster.json')
    roster=BOUND(quoted);caps=roster['capacity'];terms=roster['epoch229_hourly_demotion_quote']
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        OPS['window'](release,120)
        assert 0<=time.time()-roster['recorded_unix_seconds']<90 and manager()==owner
        assert roster['schema']=='foundation-epoch229-hourly-demotion-roster-v25' and not roster['admission_issued']
        assert caps['fits'] and caps['candidate_disk_bytes']==GUARD_CAP+SAMPLING_ALLOWANCE+EVIDENCE
        assert caps['candidate_total_memory_bytes']==WORKER_RAM+(1<<30)+LAUNCHER_MEMORY
        assert terms['inputs']['scope']==scope and terms['inputs']['guard_fixture']==profile['startup_fixture']
        assert all(terms['inputs'][name]==profile[name] for name in ('node','worker','guard','native_acceptance'))
        assert terms['inputs']['issuer']['sha256']==profile['runner']['sha256']
        assert (terms['first_slot'],terms['last_slot'],terms['unit'],terms['run_root'])==(FIRST,LAST,UNIT,str(ROOT))
        assert terms['frozen_bank_trace'] is True and terms['capture_directory'] is None
        assert roster['epoch229_home_scratch_supervisor']['InvocationID']==owner['InvocationID']
        peers,guards,support=measured_peers(roster,owner)
        margins=fit_terms(roster,caps,support)
        assert min(margins.values())>=0,margins
        floor=terms['minimum_free_bytes'];assert floor==caps['protected_existing_disk_bytes']-caps['guard_floor_bytes']+EVIDENCE
        plan=prepared['runner_plan_candidate']|{'minimum_free_bytes':floor}
        native=native_module(Path(profile['runner']['path']));assert native.scope(plan)==(ROOT,STATE,GUARD+'.timer')
        assert all(SHOW(name,'LoadState')['LoadState']=='not-found' for name in (UNIT,GUARD+'.timer',GUARD+'.service'))
        binds=[file_projection(row) for row in plan['readonly_inputs']]+[file_projection(prepared['node_projection'])]
        opts=['User=1000','Group=1000','AllowedCPUs='+CPU,'CPUAffinity='+CPU,'MemoryMax=128G','MemorySwapMax=0',
              f'RuntimeMaxSec={RUNTIME}','KillMode=control-group','OOMPolicy=kill','Restart=no','ProtectSystem=strict',
              'ProtectHome=read-only','NoNewPrivileges=yes','UMask=0077',f'ReadWritePaths={ROOT}',
              'ReadOnlyPaths=/tmp /var/tmp','BindReadOnlyPaths='+' '.join(binds),'StandardOutput=journal','StandardError=inherit']
        admitted=SEAL(STATE/'admission.json',dict(schema='foundation-epoch229-hourly-demotion-admission-v1',epoch=229,
             profile=profile_ref,roster=quoted,launcher=release['launcher'],admitted=True,publication_authorized=False,
             source_provenance=sources,protected_owners=peers,protected_guards=guards,supplemental=support,margins=margins))
        runplan=SEAL(STATE/'runner-plan.json',plan,0o444)
        args=['/usr/bin/python3','-IB',profile['runner']['path'],'--run',runplan['path'],runplan['sha256']]
        assert 'JETSTREAMER_EPOCH229_BANK_TRACE_DIR' not in prepared['environment']
        child=subprocess.Popen(['systemd-run','--quiet','--wait','--service-type=exec','--unit='+UNIT,
                *(f'--property={prop}' for prop in opts),*(f'--setenv={k}={v}' for k,v in prepared['environment'].items()),'--',*args])
        armed=False
        try:
            wait((ROOT/'receipts/startup-ready.json').is_file,12,'epoch 229 runner not ready')
            identity=native.native.producer_identity(UNIT);invocation=identity['producer_invocation_id']
            proc=Path(f"/proc/{identity['main_pid']}")
            native.check_storage(ROOT,proc,plan)
            token=STATE/'startup'/invocation;token.mkdir(mode=0o755);token.chmod(0o755)
            guard=plan['guard']
            gd=SEAL(STATE/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,
                 invocation_id=invocation,filesystem='/home/ubuntu',minimum_free_bytes=floor,worker_root=str(ROOT),
                 maximum_worker_vmas=3_500_000,maximum_root_physical_bytes=GUARD_CAP,receipt_directory=str(STATE/'guard-receipts')))
            RUN('systemd-run','--quiet','--unit='+GUARD,'--on-active=150ms','--on-unit-inactive=5s',
                '--timer-property=AccuracySec=100ms','--property=Type=oneshot','--property=AllowedCPUs=11',
                '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=TimeoutStartSec=20',
                '--property=StartLimitIntervalSec=0',guard['path'],gd['path'],'--plan-sha256',gd['sha256'],'--self-sha256',guard['sha256'])
            armed=True
            for name, snapshot in peers.items():
                assert SHOW(name)==snapshot, name
            for guarded in roster['periodic_guards'].values():
                assert SHOW(guarded['timer'],'ActiveState,InvocationID,Unit')==dict(
                    ActiveState='active',InvocationID=guarded['timer_invocation_id'],Unit=guarded['unit'])
            held=native.issue(Path(runplan['path']),runplan['sha256'])
            assert held['producer']==identity
            startup=SEAL(STATE/'startup-release.json',held)
            _,raw=wait(lambda:active_worker(native.native,invocation,gd,profile['worker']),75,'no live guard sample for exact historical worker')
            sampled=private_bytes(STATE/'active-guard.json',raw)
            assert (proc/'exe').samefile(profile['node']['path'])
            assert (proc/'cmdline').read_bytes()==b''.join(os.fsencode(x)+b'\0' for x in profile['argv'])
            pid=identity['main_pid']; running=SHOW(UNIT,'ActiveState,Id,InvocationID,MainPID,SubState,NRestarts,LoadState,Result')
            assert running['MainPID']==str(pid) and running['InvocationID']==invocation and running['ActiveState']=='active'
            entry=dict(unit=UNIT,active_state=running['ActiveState'],sub_state=running['SubState'],main_pid=pid,
                       restarts=int(running['NRestarts']),load_state=running['LoadState'],result=running['Result'],invocation_id=invocation)
            started=SEAL(STATE/'cadence-registration.json',dict(schema='jetstreamer-historical-performance-launch-receipt-v1',
                  kind='epoch229-private-hourly-transaction-demotion',epoch=229,unit=UNIT,run_root=str(ROOT),invocation_id=invocation,
                  main_pid=pid,process_start_ticks=identity['main_pid_start_ticks'],launched=True,entry_replay_requested=True,
                  node_path=profile['node']['path'],worker=profile['worker'],bootstrap_slot=BOOTSTRAP,first_replay_slot=FIRST,
                  target_slot=LAST,terminal_slot=LAST,last_epoch_slot=230*432000-1,profile=profile_ref,admission=admitted,
                  runner_plan=runplan,startup_release=startup,guard_plan=gd,active_guard=sampled,evidence={'units':[entry]},
                  remote_mutations=False,r2_mutations=False,canonical_epoch_publication_authorized=False))
            print(json.dumps(started,sort_keys=True),flush=True)
        except BaseException:
            if SHOW(UNIT,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
                RUN('systemctl','stop',UNIT)
            child.wait(timeout=90)
            if armed:
                guard_drained()
            raise
    try:
        first_progress(child,started,invocation,profile['worker'],gd,native.native)
    except Exception as error:
        print(f'first-progress receipt deferred to the standing observer: {error}',flush=True)
    finish(child,started,invocation)


def main():
    assert os.geteuid()==0 and __debug__
    os.umask(0o077)
    if len(sys.argv)==3 and sys.argv[1]=='prepare':
        print(json.dumps(prepare(dict(path=str(SCOPE_PATH),sha256=sys.argv[2])),sort_keys=True))
    else:
        assert sys.argv[1:]==['run']
        launch(BOUND(REF(KIT/'acceptance.json')))


if __name__=='__main__':
    main()
