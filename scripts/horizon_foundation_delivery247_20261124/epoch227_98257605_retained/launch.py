"""First-launch supervisor for the exact retained 227 endpoint; no admission on import."""
import copy
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

BASE = Path('/var/lib/jetstreamer')
DEPLOYED = BASE/'horizon227-checkpoint-98257605-retained-launch-tools-v1'
STATE = BASE/'horizon227-checkpoint-98257605-retained-production-v1'
TOOLS = BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
FIXTURE = BASE/'horizon227-checkpoint-98257605-retained-startup-fixture-v1'
INPUTS = BASE/'horizon227-checkpoint-98257605-retained-runtime-inputs-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1')
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service'
CONTROLLER = 'qa-227-checkpoint-98257605-retained-controller-v1.service'
GUARD = 'horizon-227-checkpoint-98257605-retained-protective-v1'
SCHEMA = 'foundation-epoch227-checkpoint-98257605'
FLAG = '--checkpoint227-98257605-retained-quote'
FIRST, END = 98217356, 98257605
MEMORY, SCRATCH = 176<<30, 128<<30
HOME = (16<<30)+(80<<20)
DISK = HOME+(16<<20)
CONTROLLER_RAM, GUARD_RAM = 512<<20, 1<<30
TOTAL_RAM = MEMORY+GUARD_RAM+CONTROLLER_RAM
CPU_SET = set(range(16,20))|set(range(26,32))
DURATION = 21600
LOG = STATE/'replay.log'
PROFILE = {'path':str(STATE/'profile.json'),'sha256':'bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0'}
STARTUP = {'path':str(FIXTURE/'startup-fixture.json'),'sha256':'8f7955ef12d50bc0fd0e70221c76f2ac6f59bc238dfd594a5cabddefcdccec55'}
FIT = {'path':str(BASE/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'),'sha256':'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'}
LEGACY = {'path':str(BASE/'horizon227-98225281-fleet-v1/epoch227_checkpoint_launch.py'),'sha256':'737822263a1dc383fca68be190b09e96bb20d781357622dc48cc789954841bc1'}
OWNER_KEYS = ['ActiveState','MainPID','InvocationID','AllowedCPUs','MemoryMax','ControlGroup','MemorySwapMax']
CHECKPOINT_FIELDS = {'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version'}


def ref(path):
    path=Path(path)
    with path.open('rb') as stream:
        return {'path':str(path),'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}


def bound(reference):
    path=Path(reference['path']);info=path.lstat()
    assert path.is_absolute() and path.resolve()==path and stat.S_ISREG(info.st_mode)
    assert info.st_uid==0 and not info.st_mode&0o222 and info.st_nlink==1
    assert ref(path)==reference
    return json.loads(path.read_bytes())


def run(*args,timeout=100):
    return subprocess.check_output(args,text=True,timeout=timeout).strip()


def props(unit,keys):
    return dict(row.split('=',1) for row in run('/usr/bin/systemctl','show',unit,'-p',','.join(keys)).splitlines())


def document(path,obj,mode=0o400):
    raw=(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()
    pending=path.with_name(path.name+'.pending')
    with pending.open('xb') as stream:
        os.fchmod(stream.fileno(),mode);stream.write(raw);stream.flush();os.fsync(stream.fileno())
    os.link(pending,path);pending.unlink()
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(path)


def profile_fields(profile):
    assert profile['schema']==SCHEMA+'-prepared-profile-v1'
    assert (profile['unit'],profile['run_root'],profile['epoch'])==(PRODUCER,str(ROOT),227)
    assert (profile['bootstrap_slot'],profile['first_archive_slot'],profile['first_replay_slot'],profile['terminal_slot'])==(98217355,FIRST,FIRST,END)
    assert (profile['output_positions'],profile['finalized_blocks'],profile['skips'])==(40250,37800,2450)
    assert (profile['producer_memory_bytes'],profile['guard_memory_bytes'],profile['controller_memory_bytes'])==(MEMORY,GUARD_RAM,CONTROLLER_RAM)
    assert (profile['tmpfs_bytes'],profile['maximum_root_physical_bytes'],profile['archive_output_cap_bytes'])==(SCRATCH,HOME,16<<30)
    assert profile['producer_cpus']==[16,17,18,19,28,29,30,31] and profile['guard_cpus']==[26] and profile['controller_cpus']==[27]
    assert len(profile['inputs'])==7 and len({r['target'] for r in profile['inputs']})==7
    assert profile['startup_fixture']==STARTUP
    assert profile['node']['sha256']=='6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c'
    assert profile['worker']['sha256']=='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
    assert profile['guard']['sha256']=='6266b63f12370a39e9586b98c0cad5e42f3f7e792ef16ee9a94b7be48c7446b1'
    assert profile['argv']==[profile['node']['path'],'227',str(ROOT/'ledger'),'--verify',f'--qualification-end-slot={END}',
        '--snapshot-archive='+profile['bootstrap']['path'],'--epoch-hashes='+str(INPUTS/'epoch-hashes.txt'),
        '--horizon-output='+str(ROOT/f'output/epoch-227-through-{END}.jet'),'--replay-scratch='+str(ROOT/'scratch')]
    assert profile['production_authorized'] is profile['publication_authorized'] is profile['launch_admitted'] is False
    semantic=profile['semantic_contract'];cursor=semantic['cursor_lineage'];overlap=semantic['required_strict_overlap']
    assert cursor['retained_cold']==112109474228 and cursor['next_extension_starts_at_raw_cursor']==112208418753
    assert cursor['future_terminal_cursor'] is None and cursor['difference_is_normalization_authority'] is False
    assert overlap['normalization_authorized'] is overlap['verified'] is False
    assert (overlap['positions'],overlap['blocks'],overlap['skips'])==(32214,30300,1914)
    assert overlap['raw_write_versions']=={'start':112109474228,'end':112208418753}
    assert set(semantic['observed_retained_checkpoints'])=={'98217355','98225281','98233224','98241655','98249569'}
    assert all(set(row)==CHECKPOINT_FIELDS for row in semantic['observed_retained_checkpoints'].values())


def plan_fields(plan):
    assert plan['schema']==SCHEMA+'-first-launch-plan-v1'
    assert plan['profile']==PROFILE and plan['startup_fixture']==STARTUP
    assert plan['fitter']==FIT and plan['legacy_launcher']==LEGACY
    assert plan['launcher']['path']==str(DEPLOYED/'launch.py')
    assert plan['replay_admitted'] is plan['publication_authorized'] is False
    assert plan['new_worker_bank_observed'] is False and plan['same_worker_bootstrap_check_required'] is True
    assert plan['separate_bank_probe_required'] is False
    assert set(plan['accepted_controls'])=={'native','fleet'}
    assert plan['native_release']['path'].startswith(str(BASE)+'/')
    assert re.fullmatch('[0-9a-f]{40}',plan['source_revision'])


def load_plan(expected_sha):
    reference={'path':str(DEPLOYED/'launch-plan.json'),'sha256':expected_sha}
    plan=bound(reference);plan_fields(plan)
    assert ref(__file__)==plan['launcher']
    for name in ('fitter','legacy_launcher'):assert ref(plan[name]['path'])==plan[name]
    for binding in plan['dependencies'].values():assert ref(binding['path'])==binding
    profile=bound(PROFILE);profile_fields(profile)
    startup=bound(STARTUP)
    assert startup['fixture_drained'] is startup['original_run_root_reusable'] is True
    assert startup['actual_historical_worker_started'] is False and startup['readonly_input_count']==7
    assert startup['producer_pid1_success_cursor'] and re.fullmatch('[0-9a-f]{32}',startup['invocation'])
    native=bound(plan['native_release'])
    assert native['build']==plan['accepted_controls']['native']
    assert native['roster']==plan['roster'] and ref(native['roster']['path'])==native['roster']
    for kind,acceptance in plan['accepted_controls'].items():
        accepted=bound(acceptance)
        assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
        assert re.fullmatch('[0-9a-f]{32}',accepted['invocation_id']) and accepted['pid1_success']
        assert ref(accepted['artifact']['path'])==accepted['artifact']
        assert accepted['artifact']==plan['roster' if kind=='native' else 'fleet']
    for name in ('node','worker','guard','runner','issuer','genesis','checkpoint_names','predecessor_manifest'):
        assert ref(profile[name]['path'])==profile[name]
    assets=runpy.run_path(str(TOOLS/'startup-controller.py'))
    spec=importlib.util.spec_from_file_location('retained227_support',TOOLS/'fixture_support.py')
    support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
    support.STATE,support.GUARD=STATE,GUARD
    fitter=runpy.run_path(FIT['path']);fitter['live'].__globals__['KIT']=TOOLS
    return reference,plan,profile,assets,support,fitter


def layout_check(profile,assets):
    layout=bound(ref(FIXTURE/'fixture-layout.json'))
    assert layout['inputs']==profile['inputs']
    assets['validate_home'](layout,ROOT)
    assets['validate_bindings'](profile['inputs'],ROOT,INPUTS/'epoch-hashes.txt',Path(profile['bootstrap']['path']))
    return layout


def no_producer():
    for unit in (PRODUCER,GUARD+'.service'):
        row=props(unit,['ActiveState','MainPID','ControlGroup','Job'])
        assert row==dict(ActiveState='inactive',MainPID='0',ControlGroup='',Job=''),(unit,row)
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    assert props(GUARD+'.timer',['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    assert not any((STATE/name).exists() for name in ('launch.json','runner-plan.json','terminal.json','failed-startup.json'))


def query(plan,flag,*tail):
    folder=BASE/('horizon262-foundation-roster-227-98257605-first-launch-'+str(time.time_ns()))
    reference=json.loads(run(plan['roster']['path'],str(folder),flag,*tail,timeout=100))
    assert reference==ref(folder/'roster.json')
    return reference,bound(reference)


def quote_fields(quote,profile_ref):
    cap=quote['capacity'];typed=quote['epoch227_checkpoint_quote']
    assert quote['schema']==SCHEMA+'-roster-v1'
    assert quote['admission_issued'] is quote['publication_authorized'] is quote['candidate_held'] is False
    assert cap['fits'] is True
    assert (typed['unit'],typed['terminal_slot'],typed['first_replay_slot'])==(PRODUCER,END,FIRST)
    assert typed['inputs']['profile']==profile_ref
    assert typed['minimum_free_bytes']==cap['checkpoint_227_worker_guard_floor_bytes']
    assert cap['candidate_total_memory_bytes']==TOTAL_RAM and cap['candidate_disk_bytes']==DISK
    assert parse_cpus(cap['cpus'])==CPU_SET


def parse_cpus(value):
    result=set()
    for word in value.replace(' ',',').split(','):
        if word:
            left,_,right=word.partition('-');result.update(range(int(left),int(right or left)+1))
    return result


def paired_quotes(plan):
    # The unchanged fitter consumes the native active-census schema; the separate
    # focused quote supplies the exact replay floor and launch registration.
    census_ref,census=query(plan,'--active-census-ready-226')
    quote_ref,quote=query(plan,FLAG,PROFILE['path'],PROFILE['sha256'])
    quote_fields(quote,PROFILE)
    assert census['schema']=='foundation-active-capacity-census-v1'
    same_roster_identities(census,quote)
    return census_ref,census,quote_ref,quote



def same_roster_identities(census,quote):
    # Memory use and the latest periodic sample can advance between two native
    # snapshots. Keep every owner identity and every other guard binding exact.
    def owners(report):
        return {name:{k:v for k,v in row.items() if k!='memory_current_bytes'} for name,row in report['owners'].items()}
    def guards(report):
        return {name:{k:v for k,v in row.items() if k!='latest_guard_sample'} for name,row in report['periodic_guards'].items()}
    assert owners(census)==owners(quote) and guards(census)==guards(quote)
    assert census['filesystem_device']==quote['filesystem_device']


def controller_census(census,quote,row,pid,invocation,ticks):
    controller_identity(row,pid,invocation)
    assert ticks>0 and CONTROLLER not in census['owners'] and CONTROLLER not in quote['owners']
    # Native accounts the checkpoint controller as periodic reserve, outside its
    # ordinary owner map. The focused quote includes it in its candidate instead.
    # Prove the exact charge before supplying its identity to the unchanged fitter.
    active=census['capacity'];focused=quote['capacity']
    assert active['candidate_total_memory_bytes']==0
    assert active['combined_host_and_periodic_memory_reserve_bytes']==focused['combined_host_and_periodic_memory_reserve_bytes']+CONTROLLER_RAM
    assert focused['required_hard_memory_bytes']==active['required_hard_memory_bytes']+TOTAL_RAM-CONTROLLER_RAM
    projected=copy.deepcopy(census)
    projected['owners'][CONTROLLER]={'systemd':row,'process_start_ticks':ticks}
    return projected


def controller_identity(row,pid,invocation):
    assert row['ActiveState']=='active' and row['MainPID']==str(pid)
    assert re.fullmatch('[0-9a-f]{32}',invocation) and row['InvocationID']==invocation
    assert row['AllowedCPUs']=='27' and row['MemoryMax']==str(CONTROLLER_RAM) and row['MemorySwapMax']=='0'
    assert row['ControlGroup']=='/system.slice/'+CONTROLLER


def fit_now(fitter,census,quote,own_controller=False):
    quote_fields(quote,PROFILE)
    assert 0<=time.time()-quote['recorded_unix_seconds']<90
    if own_controller:
        witness=bound(ref(STATE/'controller-launch.json'));row=props(CONTROLLER,OWNER_KEYS)
        controller_identity(row,os.getpid(),os.environ['INVOCATION_ID'])
        assert witness['owner']==row
        ticks=startticks(Path('/proc')/str(os.getpid()))
        assert witness['process_start_ticks']==ticks
        census=controller_census(census,quote,row,os.getpid(),os.environ['INVOCATION_ID'],ticks)
    else:
        assert CONTROLLER not in census['owners']
    cpu=CPU_SET-({27} if own_controller else set())
    ram=TOTAL_RAM-(CONTROLLER_RAM if own_controller else 0)
    fit=fitter['live'](census,DEPLOYED,cpu,ram,DISK)
    if own_controller:
        assert props(CONTROLLER,OWNER_KEYS)==row and startticks(Path('/proc')/str(os.getpid()))==ticks
        fit['supplemental_controller']={'unit':CONTROLLER,'systemd':row,'process_start_ticks':ticks,'already_reserved_bytes':CONTROLLER_RAM}
    return fit


def configure_legacy(profile,support):
    assert ref(LEGACY['path'])==LEGACY
    legacy=runpy.run_path(LEGACY['path'])
    cap=bound(profile['capability'])
    legacy['finish'].__globals__.update(ROOT=ROOT,STATE=STATE,UNIT=PRODUCER,GUARD=GUARD,CONTROL=CONTROLLER,
        END=END,DURATION=DURATION,MEMORY=MEMORY,HOME=HOME,SCRATCH=SCRATCH,LOG=LOG,
        ACCOUNTS=cap['terminal_accounts_hash'],BLOCKHASH=cap['terminal_blockhash'],
        ARTIFACT=ROOT/f'output/epoch-227-through-{END}.jet',shared=support)
    return legacy


def settings(legacy,profile):
    original=legacy['settings'](profile)
    result=[arg.replace('AllowedCPUs=24-31','AllowedCPUs=16-19,28-31').replace('CPUAffinity=24-31','CPUAffinity=16-19,28-31') for arg in original]
    for value in ('AllowedCPUs=16-19,28-31','CPUAffinity=16-19,28-31',f'MemoryMax={MEMORY}','MemorySwapMax=0',f'LimitFSIZE={SCRATCH}'):
        assert '--property='+value in result
    assert len([v for v in result if v.startswith('--property=BindReadOnlyPaths=')])==7
    # Preserve the exact readonly/noexec input contract qualified by the real
    # namespace and startup fixture. Scratch remains the sole executable copy.
    result.extend('--property=NoExecPaths='+row['target'] for row in profile['inputs'])
    assert [v for v in result if v.startswith('--property=NoExecPaths=')]==[
        '--property=NoExecPaths='+row['target'] for row in profile['inputs']]
    assert any(v.startswith('--property=TemporaryFileSystem=') and f'size={SCRATCH},' in v and ',noswap' in v for v in result)
    return result


def prepare_run(profile,assets):
    layout_check(profile,assets);no_producer()
    receipts=ROOT/'receipts';receipts.mkdir(mode=0o700);os.chown(receipts,1000,1000)
    for row in profile['inputs']:
        if row['source']!=row['target'] and Path(row['target']).is_relative_to(ROOT):
            Path(row['target']).touch(mode=0o444,exist_ok=False)
    for name,mode in [('startup',0o755),('guard-receipts',0o700)]:
        target=STATE/name;target.mkdir(mode=mode);target.chmod(mode)
    STATE.chmod(0o711)
    with LOG.open('xb') as stream:os.fchmod(stream.fileno(),0o400)


def startticks(proc):
    return int((proc/'stat').read_text().split(')',1)[1].split()[19])


def worker_identity(proc,expected_hash):
    before=startticks(proc);executable=proc/'exe';actual=executable.readlink()
    assert actual.name=='historical-worker' and actual.is_relative_to(ROOT/'scratch/.historical-runtime')
    assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+PRODUCER
    assert ref(executable)['sha256']==expected_hash
    assert startticks(proc)==before
    return before


def protected_worker(support,issuer,profile,invocation,plan):
    for path in sorted((STATE/'guard-receipts').glob('sample-*.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True):
        if not issuer.completed_sample(GUARD+'.service',path.stem.removeprefix('sample-')):continue
        _,sample,raw=issuer.read_document(path,0,writable=True)
        assert sample['producer_invocation_id']==invocation and sample['plan_sha256']==plan['sha256']
        assert sample['trip_reason'] is None and sample['producer_stop_enabled'] is True
        if not 0<=time.time()-sample['recorded_unix_seconds']<18:continue
        for pid,_vmas in sample['workers']:
            try:worker_identity(Path('/proc')/str(pid),profile['worker']['sha256'])
            except (FileNotFoundError,ProcessLookupError):continue
            return support.publish(STATE/'active-guard.json',raw)
    return None


def run_producer(reference,plan,profile,assets,support,fitter):
    witness=bound(ref(STATE/'controller-launch.json'))
    assert witness['plan']==reference
    controller_identity(props(CONTROLLER,OWNER_KEYS),os.getpid(),os.environ['INVOCATION_ID'])
    legacy=configure_legacy(profile,support);issuer=support.load_issuer(profile)
    census_ref,census,quote_ref,quote=paired_quotes(plan)
    child=None;timer=False;launch=None;identity=None
    try:
        with fitter['LOCK'].open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fit=fit_now(fitter,census,quote,True)
            document(STATE/'producer-fit.json',dict(schema=SCHEMA+'-producer-fit-v1',plan=reference,census=census_ref,quote=quote_ref,fit=fit,publication_authorized=False))
            prepare_run(profile,assets)
            floor=quote['epoch227_checkpoint_quote']['minimum_free_bytes']
            runner=document(STATE/'runner-plan.json',dict(schema=SCHEMA+'-retained-startup-v1',unit=PRODUCER,run_root=str(ROOT),startup_seconds=90,
                argv=profile['argv'],node_sha256=profile['node']['sha256'],minimum_free_bytes=floor,
                guard_plan_path=str(STATE/'guard-plan.json'),guard_sha256=profile['guard']['sha256'],release_root=str(STATE/'startup')),0o444)
            command=['/usr/bin/systemd-run','--quiet','--wait','--unit='+PRODUCER,*settings(legacy,profile),'--','/usr/bin/python3','-IB',profile['runner']['path'],runner['path'],runner['sha256']]
            child=subprocess.Popen(command)
            support.wait((ROOT/'receipts/startup-ready.json').is_file,14,'missing retained227 startup readiness')
            identity=issuer.producer_identity(PRODUCER);iid=identity['producer_invocation_id'];proc=Path('/proc')/str(identity['main_pid'])
            assets['observed_mounts'](proc,profile['inputs'])
            guard=support.guard_plan(proc,identity,floor)
            destination=STATE/'startup'/iid;destination.mkdir(mode=0o755);destination.chmod(0o755)
            support.run('/usr/bin/systemd-run','--quiet','--unit='+GUARD,'--on-active=150ms','--on-unit-inactive=8s',
                '--timer-property=AccuracySec=100ms','--property=Type=oneshot','--property=AllowedCPUs=26','--property=CPUAffinity=26',
                '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=TimeoutStartSec=20','--property=StartLimitIntervalSec=0',
                profile['guard']['path'],guard['path'],'--plan-sha256',guard['sha256'],'--self-sha256',profile['guard']['sha256'])
            timer=True
            legacy['verify_peers'](quote)
            released=issuer.issue(guard,profile['guard'],profile['runner'],runner,GUARD+'.timer',STATE/'startup')
            assert released['producer']==identity
            release=document(STATE/'startup-release.json',released)
            def observe():
                assert child.poll() is None,'producer exited before protected worker startup'
                return protected_worker(support,issuer,profile,iid,guard)
            sample=support.wait(observe,85,'guard did not observe the exact new worker')
            assert (proc/'cmdline').read_bytes()==b''.join(os.fsencode(v)+b'\0' for v in profile['argv'])
            assert startticks(proc)==identity['main_pid_start_ticks']
            info=LOG.stat()
            launch=document(STATE/'launch.json',dict(schema=SCHEMA+'-launch-v1',epoch=227,unit=PRODUCER,run_root=str(ROOT),
                invocation_id=iid,main_pid=identity['main_pid'],process_start_ticks=identity['main_pid_start_ticks'],
                roster=quote_ref,profile=PROFILE,executable=profile['node'],argv=profile['argv'],startup_release=release,
                guard_plan=guard,active_guard=sample,controller_launch=ref(STATE/'controller-launch.json'),launch_plan=reference,
                append_log=dict(path=str(LOG),device=info.st_dev,inode=info.st_ino),publication_authorized=False))
            print(json.dumps(launch),flush=True)
        # The supervisor waits for this one admitted process; reporting reads the
        # native launch.json registration and owns any first-progress observation.
        terminal=legacy['finish'](child,launch,identity)
        print(json.dumps(terminal),flush=True)
    except BaseException as error:
        if child is not None and child.poll() is None:
            support.run('/usr/bin/systemctl','stop',PRODUCER);child.wait(timeout=90)
        if timer:legacy['stop_guard']()
        document(STATE/'failed-startup.json',dict(schema=SCHEMA+'-first-attempt-failure-v1',plan=reference,
            exception=type(error).__name__,message=str(error),launch=launch,producer=identity,publication_authorized=False))
        raise


def admit_controller(reference,plan,profile,assets,support,fitter):
    census_ref,census,quote_ref,quote=paired_quotes(plan)
    with fitter['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=fit_now(fitter,census,quote)
        layout_check(profile,assets);no_producer()
        assert props(CONTROLLER,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (STATE/'controller-launch.json').exists()
        fit_ref=document(STATE/'precontroller-fit.json',dict(schema=SCHEMA+'-first-controller-fit-v1',plan=reference,census=census_ref,quote=quote_ref,fit=fit,publication_authorized=False))
        command=['/usr/bin/python3','-IB',str(DEPLOYED/'launch.py'),'run',reference['sha256']]
        run('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+CONTROLLER,
            '--property=AllowedCPUs=27','--property=CPUAffinity=27','--property=MemoryMax=512M','--property=MemorySwapMax=0',
            '--property=RuntimeMaxSec='+str(DURATION+600),'--property=Restart=no','--property=KillMode=control-group','--property=UMask=0077','--',*command)
        owner=props(CONTROLLER,OWNER_KEYS);controller_identity(owner,int(owner['MainPID']),owner['InvocationID'])
        return document(STATE/'controller-launch.json',dict(unit=CONTROLLER,owner=owner,process_start_ticks=startticks(Path('/proc')/owner['MainPID']),fit=fit_ref,plan=reference,publication_authorized=False))


def main():
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==DEPLOYED/'launch.py'
    assert len(sys.argv)==3 and sys.argv[1] in ('check','admit','run') and re.fullmatch('[0-9a-f]{64}',sys.argv[2])
    os.umask(0o077)
    reference,plan,profile,assets,support,fitter=load_plan(sys.argv[2])
    if sys.argv[1]=='check':
        layout_check(profile,assets);legacy=configure_legacy(profile,support);settings(legacy,profile)
        print(json.dumps(dict(plan=reference,profile=PROFILE,worker_started=False,admission_issued=False)))
    elif sys.argv[1]=='admit':print(json.dumps(admit_controller(reference,plan,profile,assets,support,fitter)),flush=True)
    else:
        support.wait((STATE/'controller-launch.json').is_file,15,'missing bound first controller admission')
        run_producer(reference,plan,profile,assets,support,fitter)


if __name__=='__main__':main()
