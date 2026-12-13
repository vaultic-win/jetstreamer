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
DEPLOYED = BASE/'horizon227-checkpoint-98265248-retained-launch-tools-v7'
STATE = BASE/'horizon227-checkpoint-98265248-retained-production-v7'
TOOLS = BASE/'horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure'
FIXTURE = BASE/'horizon227-checkpoint-98265248-retained-startup-fixture-v7'
INPUTS = BASE/'horizon227-checkpoint-98265248-retained-runtime-inputs-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
VISIBLE = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1')
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
CONTROLLER = 'qa-227-checkpoint-98265248-retained-controller-v7.service'
GUARD = 'horizon-227-checkpoint-98265248-retained-protective-v7'
SCHEMA = 'foundation-epoch227-checkpoint-98265248'
FLAG = '--checkpoint227-98265248-retained-v7-quote'
FIRST, END = 98217356, 98265248
MEMORY, SCRATCH = 208<<30, 160<<30
HOME = (20<<30)+(80<<20)
EXTERNAL = (10<<30)+(128<<20)
DISK = HOME+EXTERNAL
CONTROLLER_RAM, GUARD_RAM = 512<<20, 1<<30
TOTAL_RAM = MEMORY+GUARD_RAM+CONTROLLER_RAM
CPU_SET = {38,39,40,41,44,45}
DURATION = 64800
LOG = STATE/'replay.log'
PROFILE_PATH = STATE/'profile.json'
STARTUP_PATH = FIXTURE/'startup-fixture.json'
FIT_ROOT = BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
FIT = {'path':str(FIT_ROOT/'fit.py'),'sha256':'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'}
AUX = {'auxiliary.py':'4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c',
       'prepare-230.py':'3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'}
GUARD_BUILD=BASE/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v7'
PROFILE=STARTUP=FIXTURE_FIT=ASSET_BINDING=ACCEPTED_GUARD=GUARD_BINARY=PREREQS=None
LEGACY = {'path':str(BASE/'horizon227-98225281-fleet-v1/epoch227_checkpoint_launch.py'),'sha256':'737822263a1dc383fca68be190b09e96bb20d781357622dc48cc789954841bc1'}
OWNER_KEYS = ['ActiveState','MainPID','InvocationID','AllowedCPUs','MemoryMax','ControlGroup','MemorySwapMax']
CHECKPOINT_FIELDS = {'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version'}


def ref(path):
    path=Path(path)
    with path.open('rb') as stream:
        return {'path':str(path),'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}


def check(reference):
    path=Path(reference['path']);before=path.lstat()
    assert path.is_absolute() and path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
    assert before.st_uid==0 and not before.st_mode&0o222 and before.st_nlink==1
    assert ref(path)==reference
    after=path.lstat()
    assert os.path.samestat(before,after) and before.st_ctime_ns==after.st_ctime_ns
    return path


def bound(reference):
    path=check(reference)
    assert 0<path.lstat().st_size<=16<<20
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==reference['sha256']
    return json.loads(raw)


def binding(reference,path):
    assert reference==dict(path=str(path),sha256=reference['sha256'])
    assert re.fullmatch('[0-9a-f]{64}',reference['sha256']) and int(reference['sha256'],16)
    return reference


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


def profile_fields(profile,fixture,accepted,guard,prereqs):
    assert fixture==STARTUP and accepted==ACCEPTED_GUARD and guard==GUARD_BINARY
    assert hashlib.sha256((json.dumps(profile,sort_keys=True,indent=2)+'\n').encode()).hexdigest()==PROFILE['sha256']
    assert profile['schema']==SCHEMA+'-prepared-profile-v7'
    assert (profile['unit'],profile['run_root'],profile['epoch'])==(PRODUCER,str(ROOT),227)
    assert (profile['bootstrap_slot'],profile['first_archive_slot'],profile['first_replay_slot'],profile['terminal_slot'])==(98217355,FIRST,FIRST,END)
    assert (profile['output_positions'],profile['finalized_blocks'],profile['skips'])==(47893,44900,2993)
    assert (profile['producer_memory_bytes'],profile['guard_memory_bytes'],profile['controller_memory_bytes'])==(MEMORY,GUARD_RAM,CONTROLLER_RAM)
    assert (profile['tmpfs_bytes'],profile['maximum_root_physical_bytes'],profile['archive_output_cap_bytes'])==(SCRATCH,HOME,20<<30)
    assert profile['producer_cpus']==[38,39,40,41] and profile['guard_cpus']==[44] and profile['controller_cpus']==[45]
    assert profile['excluded_siblings']==list(range(102,110))
    assert profile['visible_root']==str(VISIBLE)
    assert len(profile['inputs'])==7 and len({r['target'] for r in profile['inputs']})==7
    assert profile['startup_fixture']==binding(fixture,STARTUP_PATH)
    assert profile['node']['sha256']=='415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe'
    assert profile['worker']['sha256']=='4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12'
    assert profile['guard']==binding(guard,GUARD_BUILD/'output/guard')
    assert profile['guard_acceptance']==binding(accepted,GUARD_BUILD/'accepted-build.json')
    assert profile['prerequisites']==PREREQS
    runpy.run_path(str(DEPLOYED/'startup_proof.py'))['generation'](profile,prereqs)
    assert all(prereqs[k]==profile[k] for k in ['node','worker','argv','inputs'])
    assert all(profile[k]==prereqs[k] for k in ['environment','namespace_preflight','namespace_scope','copied_worker_eof_drain',
        'worker_copy_proof','semantic_contract','required_strict_overlap','previous_recovery','checkpoint_names','predecessor_manifest'])
    assert profile['copied_worker_eof_qualified'] is profile['producer_uid_capability_verified'] is True
    assert profile['translation_authorized'] is profile['strict_overlap_verified'] is profile['bank_witness'] is False
    assert profile['argv']==[profile['node']['path'],'227',str(VISIBLE/'ledger'),'--verify',f'--qualification-end-slot={END}',
        '--snapshot-archive='+profile['bootstrap']['path'],'--epoch-hashes='+str(INPUTS/'epoch-hashes.txt'),
        '--horizon-output='+str(VISIBLE/f'output/epoch-227-through-{END}.jet'),'--replay-scratch='+str(VISIBLE/'scratch')]
    assert profile['production_authorized'] is profile['publication_authorized'] is profile['launch_admitted'] is False
    semantic=profile['semantic_contract'];cursor=semantic['cursor_lineage'];overlap=semantic['required_strict_overlap']
    assert cursor['retained_cold']==112109474228 and cursor['next_extension_starts_at_raw_cursor']==112232703399
    assert cursor['future_terminal_cursor'] is None and cursor['difference_is_normalization_authority'] is False
    assert overlap['normalization_authorized'] is overlap['verified'] is False
    assert (overlap['positions'],overlap['blocks'],overlap['skips'])==(40250,37800,2450)
    assert overlap['raw_write_versions']=={'start':112109474228,'end':112232703399}
    assert set(semantic['observed_retained_checkpoints'])=={'98217355','98225281','98233224','98241655','98249569','98257605'}
    assert all(set(row)==CHECKPOINT_FIELDS for row in semantic['observed_retained_checkpoints'].values())


def plan_fields(plan):
    assert plan['schema']==SCHEMA+'-first-launch-plan-v7'
    assert plan['profile']==PROFILE and plan['startup_fixture']==STARTUP
    assert plan['guard']==GUARD_BINARY and plan['guard_acceptance']==ACCEPTED_GUARD
    assert set(plan['dependencies'])==set(bound(ASSET_BINDING))|{'asset-bindings.json'}
    assert plan['prerequisites']==PREREQS and plan['runtime_seconds']==DURATION
    assert plan['fitter']==FIT and plan['legacy_launcher']==LEGACY
    assert plan['launcher']['path']==str(DEPLOYED/'launch.py')
    assert plan['replay_admitted'] is plan['publication_authorized'] is False
    assert plan['new_worker_bank_observed'] is False and plan['same_worker_bootstrap_check_required'] is True
    assert plan['separate_bank_probe_required'] is False
    assert set(plan['accepted_controls'])==set(plan['control_drains'])=={'native','collector','fleet'}
    assert plan['source_overlay']['compiled'] is False
    assert all(plan['required_tests'][role] for role in ('native','collector','fleet'))
    assert plan['previous_strict_timeout_retained'] is True and plan['raw_cursors_only'] is True
    assert plan['native_release']['path'].startswith(str(BASE)+'/')
    assert re.fullmatch('[0-9a-f]{40}',plan['source_revision'])


OPERATOR = BASE/'horizon227-checkpoint-98265248-retained-controller-owner-v1'
PROJECTOR = dict(path=str(OPERATOR/'account_controller.py'),sha256='3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e')
CLOSED212 = dict(path=str(DEPLOYED/'peer-dispositions/epoch-212-verified-closed.json'),
    sha256='f9cc5beff462fecb352c653f55099e35fe1878cfa9e9b723458a123a686a0aab')
CLOSURE212 = dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-strict-collector-closure-v1054.json',
    sha256='b9e766efd38f2d73162558c47cf7a098c0415af2a4152e802c48500c86ed6724')
LAUNCH256 = dict(path=str(BASE/'horizon256-recovery-reader-delivery-dec13-v1/launch.json'),
    sha256='1f8debb3f5c7bf5ddb72b19b503c01373b31b6cf33904c0ba098277feaef4bc6')
UNIT256 = 'horizon-upload-256-recovery-reader-dec13-v1.service'
FIELDS256 = ('ActiveState','AllowedCPUs','ControlGroup','Delegate','ExecStart','Id','InvocationID','Job',
             'KillMode','LoadState','MainPID','MemoryMax','MemorySwapMax','NRestarts','Restart','Result','RuntimeMaxUSec','SubState')
START256 = 'Sun 2026-12-13 17:03:10 UTC'
PID256 = '3236557'
TICKS256 = 31200480


def operator_refs(reference):
    projector=runpy.run_path(str(check(PROJECTOR)))
    result=projector['operator_refs'](reference,bound)
    assert result['projector']==PROJECTOR and ref(__file__)==result['operator']
    return result


def owner256_fields(launchref,launch,actual,current,stamp,ticks):
    # Manager reload retains the unit, process and argv but clears the
    # two volatile fields in the serialized ExecStart property.
    assert launchref==LAUNCH256 and launch==bound(LAUNCH256)
    owner=launch['owner']
    assert owner['Id']==UNIT256 and owner['MainPID']==PID256
    assert owner['InvocationID']=='9090da0046434fa5892be998b79f78f6'
    assert launch['process_start_ticks']==actual['process_start_ticks']==ticks==TICKS256
    assert stamp==START256
    raw=owner['ExecStart']
    assert raw.count('start_time=['+START256+']')==raw.count('; pid='+PID256+' ;')==1
    reloaded=raw.replace('start_time=['+START256+']','start_time=[n/a]').replace('; pid='+PID256+' ;','; pid=0 ;')
    assert set(current)==set(owner)==set(FIELDS256)
    assert current==owner or current==dict(owner,ExecStart=reloaded)
    assert current==actual['systemd']


def live256(launchref,launch,actual):
    proc=Path('/proc')/PID256
    ticks=startticks(proc)
    state=props(UNIT256,[*FIELDS256,'ExecMainStartTimestamp'])
    stamp=state.pop('ExecMainStartTimestamp')
    owner256_fields(launchref,launch,actual,state,stamp,ticks)
    assert (proc/'cmdline').read_bytes()==b''.join(os.fsencode(x)+b'\0' for x in launch['argv'])
    assert (proc/'cgroup').read_text()=='0::/system.slice/'+UNIT256+'\n'
    assert (proc/'exe').samefile(launch['argv'][0])
    assert ticks==startticks(proc) and state==props(UNIT256,FIELDS256)


def load_plan(expected_sha):
    reference={'path':str(DEPLOYED/'launch-plan.json'),'sha256':expected_sha}
    plan=bound(reference)
    bind_inputs(plan);plan_fields(plan)
    check(binding(plan['launcher'],DEPLOYED/'launch.py'))
    check(binding(plan['projector'],DEPLOYED/'account_controller.py'))
    gate=check(binding(plan['source_gate'],DEPLOYED/'source_proof.py'))
    assert runpy.run_path(str(gate))['controls'](reference,bound,ref)==plan
    assert operator_refs(reference)['operator']==ref(__file__)
    for name in ('fitter','legacy_launcher'):check(plan[name])
    for name,h in AUX.items():check(dict(path=str(FIT_ROOT/name),sha256=h))
    for name,item in plan['dependencies'].items():
        assert Path(name).name==name
        check(binding(item,TOOLS/name))
    profile=bound(plan['profile'])
    profile_fields(profile,plan['startup_fixture'],plan['guard_acceptance'],plan['guard'],bound(PREREQS))
    startup=bound(plan['startup_fixture'])
    assert startup['fixture_drained'] is startup['original_run_root_reusable'] is True
    assert startup['actual_historical_worker_started'] is False and startup['readonly_input_count']==7
    assert startup['schema']==SCHEMA+'-retained-startup-fixture-v7'
    assert startup['producer_pid1_success_cursor'] and re.fullmatch('[0-9a-f]{32}',startup['invocation'])
    assert int(startup['invocation'],16)>0
    assert startup['fixture_fit']==FIXTURE_FIT and bound(FIXTURE_FIT)['fixture_assets']==ASSET_BINDING
    native=bound(plan['native_release'])
    assert native['build']==plan['accepted_controls']['native']
    assert native['roster']==plan['roster'] and ref(native['roster']['path'])==native['roster']
    for kind,acceptance in plan['accepted_controls'].items():
        accepted=bound(acceptance)
        assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
        assert re.fullmatch('[0-9a-f]{32}',accepted['invocation_id']) and accepted['pid1_success']
        drain=plan['control_drains'][kind]
        assert drain['acceptance']==acceptance and drain['invocation_id']==accepted['invocation_id']
        actual=bound(drain['drain'])
        assert actual['physically_drained'] is True and actual['invocation_id']==accepted['invocation_id']
        assert actual['launch']==accepted['launch'] and actual['pid1_success']==accepted['pid1_success']
        assert accepted['source_revision']==plan['source_revision']
        assert all('test '+name+' ... ok' in accepted['additional_exact_tests'][name].splitlines()
                   for name,ignored in plan['required_tests'][kind])
        check(accepted['artifact'])
        assert accepted['artifact']==plan['roster' if kind=='native' else kind]
    assets,support,dependencies=qualified_assets(profile,plan['startup_fixture'])
    assert dependencies==plan['dependencies']
    fitter=runpy.run_path(FIT['path'])
    fitter['live'].__globals__['KIT']=FIT_ROOT
    assert fitter['LOCK']==assets['LOCK']
    return reference,plan,profile,assets,support,fitter


def bind_inputs(plan):
    global PROFILE,STARTUP,FIXTURE_FIT,ASSET_BINDING,ACCEPTED_GUARD,GUARD_BINARY,PREREQS
    PROFILE=binding(plan['profile'],PROFILE_PATH)
    STARTUP=binding(plan['startup_fixture'],STARTUP_PATH)
    FIXTURE_FIT=binding(plan['fixture_fit'],FIXTURE/'fixture-fit.json')
    ASSET_BINDING=binding(plan['asset_binding'],TOOLS/'asset-bindings.json')
    ACCEPTED_GUARD=binding(plan['guard_acceptance'],GUARD_BUILD/'accepted-build.json')
    GUARD_BINARY=binding(plan['guard'],GUARD_BUILD/'output/guard')
    PREREQS=binding(plan['prerequisites'],Path('/home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json'))


def qualified_assets(profile,fixture_ref):
    # Verify every import against the sealed asset list before executing its module.
    seal=bound(ref(TOOLS/'deployment-seal-receipt.json'))
    assert seal['destination']==str(TOOLS) and seal['publication_authorized'] is False
    dependencies={m['name']:dict(path=str(TOOLS/m['name']),sha256=m['sha256']) for m in seal['members']}
    assert len(dependencies)==len(seal['members'])==52
    assert dependencies['asset-bindings.json']==ASSET_BINDING
    assert {k:v['sha256'] for k,v in dependencies.items() if k!='asset-bindings.json'}==bound(ASSET_BINDING)
    for key,item in dependencies.items():
        assert Path(key).name==key
        check(item)
    runpy.run_path(str(DEPLOYED/'startup_proof.py'))['fixture'](profile,bound(fixture_ref),bound)
    for name in ('node','worker','guard','runner','issuer','scratch_bootstrap','genesis','checkpoint_names','predecessor_manifest'):
        check(profile[name])
    assets=runpy.run_path(str(TOOLS/'startup-controller.py'))
    spec=importlib.util.spec_from_file_location('retained227_support',TOOLS/'fixture_support.py')
    support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
    assert (support.STATE,support.ROOT,support.UNIT)==(FIXTURE,ROOT,PRODUCER)
    fixture=vars(support)
    ops=assets['operations'](fixture)
    _,draft,_=assets['checked_assets'](ops,fixture)
    layout=layout_check(profile,assets)
    # This call is verification-only. The fixture must already have issued both files.
    binding(fixture_ref,STARTUP_PATH)
    assert bound(ref(PROFILE_PATH))==profile and bound(profile['capability'])==bound(dependencies['capability.json'])
    def refuse(*args,**kwargs):raise RuntimeError('launch cannot synthesize fixture assets')
    locked=dict(fixture,publish=refuse,document=refuse)
    assert assets['profile_from_fixture'](ops,locked,fixture_ref,draft,layout)==ref(PROFILE_PATH)
    support.STATE,support.GUARD=STATE,GUARD
    return assets,support,dependencies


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
    folder=BASE/('horizon262-foundation-roster-227-98265248-first-launch-'+str(time.time_ns()))
    reference=json.loads(run(plan['roster']['path'],str(folder),flag,*tail,timeout=100))
    assert reference==ref(folder/'roster.json')
    return reference,bound(reference)


def quote_fields(quote,profile_ref):
    cap=quote['capacity'];typed=quote['epoch227_checkpoint_quote']
    assert quote['schema']==SCHEMA+'-roster-v7'
    assert quote['admission_issued'] is quote['publication_authorized'] is quote['candidate_held'] is False
    assert cap['fits'] is True
    assert (typed['unit'],typed['terminal_slot'],typed['first_replay_slot'])==(PRODUCER,END,FIRST)
    assert typed['inputs']['profile']==profile_ref
    assert typed['minimum_free_bytes']==cap['checkpoint_227_worker_guard_floor_bytes']
    assert cap['candidate_total_memory_bytes']==TOTAL_RAM and cap['candidate_disk_bytes']==DISK
    assert parse_cpus(cap['cpus'])==CPU_SET
    assert typed['exclusive_online_cpus']==sorted(CPU_SET|{i+64 for i in CPU_SET})
    assert (typed['producer_cpus'],typed['guard_cpu'],typed['controller_cpu'])==([38,39,40,41],44,45)
    assert (typed['external_evidence_bytes'],typed['home_tree_bytes'])==(EXTERNAL,HOME)
    assert typed['tmpfs_bytes_inside_producer_cgroup']==SCRATCH
    assert (typed['producer_memory_bytes'],typed['guard_memory_bytes'],typed['controller_memory_bytes'])==(MEMORY,GUARD_RAM,CONTROLLER_RAM)
    assert typed['minimum_free_bytes']==cap['protected_existing_disk_bytes']-cap['guard_floor_bytes']+EXTERNAL
    assert typed['maximum_swap_bytes']==0 and typed['natural_completion'] is True
    assert typed['entry_replay_authorized'] is typed['publication_authorized'] is False


def parse_cpus(value):
    result=set()
    for word in value.replace(' ',',').split(','):
        if word:
            left,_,right=word.partition('-');result.update(range(int(left),int(right or left)+1))
    return result


def paired_quotes(plan):
    PROFILE=plan['profile']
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
    for name in ('completion','observer','fleet','checkpoint_227_controllers','verification_handoffs'):
        assert census[name]==quote[name],name


def controller_census(census,quote,row,pid,invocation,ticks):
    controller_identity(row,pid,invocation)
    assert ticks>0 and CONTROLLER not in census['owners'] and CONTROLLER not in quote['owners']
    # Native accounts the checkpoint controller as periodic reserve, outside its
    # ordinary owner map. The focused quote includes it in its candidate instead.
    # Prove the exact charge before supplying its identity to the unchanged fitter.
    active=census['capacity'];focused=quote['capacity']
    assert active['candidate_total_memory_bytes']==0
    assert active['checkpoint_227_controller_memory_bytes']==CONTROLLER_RAM
    assert focused['checkpoint_227_controller_memory_bytes']==0
    observed,=census['checkpoint_227_controllers']
    assert observed['Id']==CONTROLLER and all(observed[k]==v for k,v in row.items())
    assert active['combined_host_and_periodic_memory_reserve_bytes']==focused['combined_host_and_periodic_memory_reserve_bytes']+CONTROLLER_RAM
    assert focused['required_hard_memory_bytes']==active['required_hard_memory_bytes']+TOTAL_RAM-CONTROLLER_RAM
    projected=copy.deepcopy(census)
    projected['owners'][CONTROLLER]={'systemd':row,'process_start_ticks':ticks}
    return projected


def controller_identity(row,pid,invocation):
    assert row['ActiveState']=='active' and row['MainPID']==str(pid)
    assert re.fullmatch('[0-9a-f]{32}',invocation) and row['InvocationID']==invocation
    assert row['AllowedCPUs']=='45' and row['MemoryMax']==str(CONTROLLER_RAM) and row['MemorySwapMax']=='0'
    assert row['ControlGroup']=='/system.slice/'+CONTROLLER


def cadence(observer,now,window):
    from datetime import datetime
    stamp=lambda v:datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    start=stamp(observer['recorded_at_utc']);policy=observer['cadence']
    end=stamp(policy['next_routine_observation_not_before_utc'])
    assert policy['routine_minimum_interval_enforced'] is True and policy['minimum_interval_seconds']==1800
    assert policy['observation_reason']=='routine' and start<=now and start+1800==end
    assert now+window+90<end,'startup must finish before the next observation'
    return end


def report_fields(census,report,config,observer,fleet,donor,now,window):
    assert report['observer']==census['observer'] and report['fleet']==census['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('admission_issued','publication_authorized','r2_mutations','remote_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['protected_226_suffix_state']=='verified-closed'
    assert cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert not any('-verification-dispatch-' in name for name in census['owners'])
    assert set(census['verification_handoffs'])<=set(census['owners'])
    assert fleet['observer_receipt']==census['observer']['path'] and fleet['observer_sha256']==census['observer']['sha256']
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert report['controls']=={key:config[key+'_acceptance'] for key in ('native','collector','fleet')}
    expected=donor['builds']
    if 'delivery256' in donor:
        assert report['controls'] in (expected,donor['preceding_report_controls'])
        launchref,launch=donor['delivery256']
        assert census['active_delivery_256_launch']==launchref
        assert 'horizon-upload-253-staged-reader-dec13-v2.service' not in census['owners']
        actual=census['owners']['horizon-upload-256-recovery-reader-dec13-v1.service']
        live256(launchref,launch,actual)
        assert actual['process_start_ticks']==launch['process_start_ticks']
        assert cap['active_delivery_256_evidence_bytes']==1<<30
    else:assert report['controls']==expected
    return cadence(observer,now,window)


def report_deadline(census,donor,own_controller):
    report=bound(census['completion'])
    config=bound(report['configuration'])
    observer=bound(census['observer'])
    fleet=bound(census['fleet'])
    # Two more native snapshots precede producer startup during controller admission.
    return report_fields(census,report,config,observer,fleet,donor,time.time(),120 if own_controller else 320)


def peer_binding_fields(plan,proof):
    """Require one explicit disposition for every retained replay peer."""
    assert proof['schema']=='foundation-227-98265248-after266-peer-proof-v1'
    assert proof['scope_bindings']==plan['scope_bindings']
    assert proof['publication_authorized'] is proof['admission_issued'] is False
    rows=proof['peers']
    assert set(rows)=={'212','264','266'}
    for epoch,row in rows.items():
        assert row['epoch']==int(epoch) and row['publication_authorized'] is False
        assert row['mode'] in ('qualified-dispatch','verification-started','verified-closed')
        assert row['evidence'] and all(set(r)=={'path','sha256'} for r in row['evidence'])
        if row.get('original_dispatch_retained'):
            assert row['accepted_controls']==plan['accepted_controls']
            assert row['native_release']==plan['native_release']
            assert row['preceding_controls']==plan['delivery256_controls']
        if epoch=='264':
            assert row['mode']=='verified-closed'
            assert row['strict_verified'] is row['collector_drained'] is True
        if row['mode']=='qualified-dispatch':
            assert row['accepted_controls']==plan['accepted_controls']
            assert row['native_release']==plan['native_release']
        elif row['mode']=='verification-started':
            assert row['producer_drained'] is row['guard_drained'] is row['dispatcher_drained'] is True
            assert re.fullmatch('[0-9a-f]{32}',row['verifier_invocation']) and int(row['verifier_invocation'],16)
        else:
            assert row['full_verified'] is row['producer_drained'] is row['guard_drained'] is row['verifier_drained'] is True
    return rows


def peer_bindings(reference,plan):
    # The final joint-control integration supplies this generation's reviewed
    # peer validator. Missing integration fails closed before a census/launch.
    own=runpy.run_path(str(check(plan['source_gate'])))
    tip=own['git']('rev-parse','origin/account-updates').decode().strip()
    gate=own['module'](plan,bound,ref,tip)
    proof=gate['validate_peers'](plan['scope_bindings'],plan['peer_bindings'],bound,ref,own['git'],tip)
    assert proof['source_tip']==tip
    initial=peer_binding_fields(plan,proof)
    assert initial['212']['mode']=='verification-started'
    closed=bound(CLOSED212)
    assert closed['previous_disposition']==plan['peer_bindings']['212']
    assert closed['collector_closure']==CLOSURE212
    reconciliation=bound(CLOSURE212)
    assert reconciliation['epoch']==212 and reconciliation['publication_authorized'] is False
    successor={**plan['peer_bindings'],'212':CLOSED212}
    checked=gate['validate_peers'](plan['scope_bindings'],successor,bound,ref,own['git'],tip)
    assert checked['source_tip']==tip
    peers=peer_binding_fields(plan,checked)
    assert peers['212']['mode']=='verified-closed' and peers['212']['verifier_drained'] is True
    assert reconciliation['verification']==closed['verified_drain']
    assert reconciliation['verified_positions']==56625 and reconciliation['overlap']==49616
    assert len(closed['worker_complete_boot_journal'])==5
    assert reconciliation['boot']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert json.loads(reconciliation['collector_record']['MESSAGE'])==closed['verified_drain']
    for kind,event,unit in (('worker','worker_success','worker_unit'),('collector','collector_end','collector_unit')):
        owner=reconciliation[kind+'_state']
        proof=reconciliation[event]
        assert proof['UNIT']==owner['Id']==peers['212'][unit]
        assert proof['_PID']=='1' and proof['_BOOT_ID']==reconciliation['boot']
        assert proof['INVOCATION_ID']==reconciliation[kind+'_invocation']
        assert proof['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448'
        assert owner['MainPID']==owner['ControlPID']==owner['ExecMainStatus']=='0'
        assert owner['ControlGroup']==owner['Job']=='' and owner['ActiveState']=='inactive' and owner['Result']=='success'
        assert not (Path('/sys/fs/cgroup/system.slice')/owner['Id']).exists()
    assert all(peers[e]==initial[e] for e in ('264','266'))
    assert own['git']('rev-parse','origin/account-updates').decode().strip()==tip
    return peers


def admission_controls(reference,plan):
    result=dict(builds=plan['accepted_controls'],release=plan['native_release'],roster=plan['roster'],
        overlay=plan['source_overlay'],peers=peer_bindings(reference,plan))
    if plan.get('joint_source_gate_family')=='after256-self-contained-v1':
        claim=bound(plan['delivery256_claim']);launch=claim['evidence'][1]
        result.update(preceding_report_controls=plan['preceding_report_controls'],delivery256=(launch,bound(launch)))
    return result



def peer_census_fields(rows,census):
    """A stored launch is historical; the fresh native census proves current use."""
    for epoch,row in rows.items():
        if not row.get('original_dispatch_retained'):continue
        owners=census['owners'];handoffs=census['verification_handoffs']
        assert row['producer_unit'] not in owners and row['dispatcher_unit'] not in owners
        worker=row['worker_unit'];collector=row['collector_unit']
        if row['mode']=='verification-started':
            assert worker in owners and collector not in owners
            assert handoffs[worker]==row['verifier_admission']
            current=owners[worker]['systemd'];original=row['verifier_owner']
            assert all(current[k]==original[k] for k in ('Id','InvocationID','MainPID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'))
            assert current['ActiveState']=='active'
            assert owners[worker]['process_start_ticks']>0
        else:
            assert row['mode']=='verified-closed' and worker not in owners
            # The collector may still be finishing its verified-drain receipt;
            # it remains an exactly enrolled, fully charged native census owner.
            if collector in owners:
                assert handoffs[collector]==row['completion']
                assert owners[collector]['systemd']['ActiveState']=='active'
            else:assert collector not in handoffs
    return rows


def fit_now(fitter,census,quote,PROFILE,donor,own_controller=False):
    quote_fields(quote,PROFILE)
    assert 0<=time.time()-quote['recorded_unix_seconds']<90
    deadline=report_deadline(census,donor,own_controller)
    peer_census_fields(donor['peers'],census)
    if own_controller:
        witness=bound(ref(STATE/'controller-launch.json'));row=props(CONTROLLER,OWNER_KEYS)
        controller_identity(row,os.getpid(),os.environ['INVOCATION_ID'])
        assert witness['owner']==row
        ticks=startticks(Path('/proc')/str(os.getpid()))
        assert witness['process_start_ticks']==ticks
        census=controller_census(census,quote,row,os.getpid(),os.environ['INVOCATION_ID'],ticks)
    else:
        assert CONTROLLER not in census['owners'] and not census['checkpoint_227_controllers']
    cpu=CPU_SET-({45} if own_controller else set())
    ram=TOTAL_RAM-(CONTROLLER_RAM if own_controller else 0)
    # The accepted donor consumes a full active snapshot; the focused
    # guard floor and charge must match our independent resource projection.
    assert not any('dispatch-' in unit for unit in census['verification_handoffs'])
    fit=fitter['live'](census,DEPLOYED,cpu,ram,DISK)
    assert fit['owners']==sorted(census['owners'])
    assert fit['guards']==sorted(row['unit'] for row in census['periodic_guards'].values())
    assert fit['cpus']==sorted(cpu) and fit['siblings']==sorted(i+64 for i in cpu)
    assert (fit['ram_bytes'],fit['persistent_bytes'])==(ram,DISK)
    assert set(fit['margins'])=={'hard_ram','available_ram','disk'} and min(fit['margins'].values())>=0
    assert fit['extra_266_disk']>=0 and fit['held_and_auxiliary_ram_bytes']>=0
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={n for n,r in held.items() if r['active']}
    extra=sum(r['application_ram_bytes'] for n,r in held.items() if not r['active'] or n not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extra
    assert fit['margins']['hard_ram']==census['capacity']['host_total_memory_bytes']-quote['capacity']['required_hard_memory_bytes']-extra
    assert time.time()+(210 if own_controller else 410)<deadline
    fit.update(peers=donor['peers'],report=census['completion'],report_deadline_unix=deadline)
    for key in ('observer','fleet','completion'):
        assert ref(census[key]['path'])==census[key]
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert 0<=time.time()-quote['recorded_unix_seconds']<90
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
    # A tripped guard writes owner-only 0600 stop records. Preserve their
    # original bytes and force terminal failure; do not chmod the evidence.
    old=legacy['immutable']
    def snapshot(path):
        if path!=STATE/'guard-receipts/stop-completion.json':
            return old(path)
        digest,document,_=support.load_issuer(profile).read_document(path,0,writable=True)
        assert document and digest['path']==str(path)
        return digest
    legacy['finish'].__globals__['immutable']=snapshot
    return legacy


def settings(legacy,profile):
    original=legacy['settings'](profile)
    result=[arg.replace(str(ROOT),str(VISIBLE)).replace('AllowedCPUs=24-31','AllowedCPUs=38-41')
               .replace('CPUAffinity=24-31','CPUAffinity=38-41')
               .replace('CPUQuota=800%','CPUQuota=400%')
            for arg in original if arg.startswith('--property=')]
    for value in ('AllowedCPUs=38-41','CPUAffinity=38-41','CPUQuota=400%',f'MemoryMax={MEMORY}',
            'MemorySwapMax=0',f'LimitFSIZE={SCRATCH}',f'RuntimeMaxSec={DURATION}',
            'ProtectSystem=strict','ProtectHome=read-only','NoNewPrivileges=yes','CapabilityBoundingSet=',
            'User=1000','Group=1000','KillMode=control-group','Restart=no','UMask=0077'):
        assert result.count('--property='+value)==1
    assert [v for v in result if v.startswith('--property=BindReadOnlyPaths=')]==[
        '--property=BindReadOnlyPaths='+row['source']+':'+row['target'] for row in profile['inputs']]
    result.extend('--property=NoExecPaths='+row['target'] for row in profile['inputs'])
    assert not any(v.startswith(('--property=BindPaths=','--property=MountFlags=')) for v in result)
    result.extend(['--property=ReadOnlyPaths='+str(ROOT),
        '--property=BindReadOnlyPaths='+str(ROOT)+':'+str(ROOT)+':norbind',
        '--property=NoExecPaths='+str(ROOT),
        '--property=PrivateMounts=yes','--property=MountFlags=private',
        '--property=BindPaths='+str(ROOT)+':'+str(VISIBLE)+':norbind',
        '--property=NoExecPaths='+str(VISIBLE),'--property=NoExecPaths='+str(VISIBLE/'ledger/compact-indexes'),
        '--property=BindReadOnlyPaths='+str(ROOT/'ledger/compact-indexes')+':'+str(VISIBLE/'ledger/compact-indexes')+':norbind'])
    assert len([v for v in result if v.startswith('--property=NoExecPaths=')])==10
    mount,=[v for v in result if v.startswith('--property=TemporaryFileSystem=')]
    assert mount=='--property=TemporaryFileSystem='+str(VISIBLE/'scratch')+f':rw,size={SCRATCH},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,nosuid,nodev,exec,noswap'
    result=[v for v in result if not v.startswith('--property=TemporaryFileSystem=')]
    caps='CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN'
    replacements={'--property=User=1000':'--property=User=0','--property=Group=1000':'--property=Group=0','--property=CapabilityBoundingSet=':'--property=CapabilityBoundingSet='+caps}
    result=[replacements.get(v,v) for v in result]
    result.append('--property=AmbientCapabilities='+caps)
    env=profile['environment']
    assert env=={
        'CLOUDSDK_CONFIG':str(VISIBLE/'scratch/empty-gcloud'),'CLOUDSDK_CORE_DISABLE_PROMPTS':'1',
        'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME':'1','JETSTREAMER_FORCE_LEGACY_INDEX':'1',
        'JETSTREAMER_HISTORICAL_WORKER_V1_6_25':profile['worker']['path'],
        'JETSTREAMER_NETWORK':'mainnet','JETSTREAMER_PRIVATE_RUN_ROOT':str(VISIBLE/'state'),
        'JETSTREAMER_SKIP_SNAPSHOT_VERIFY':'0','JETSTREAMER_VERIFY_SNAPSHOTS':'1',
        'LANG':'C','PATH':'/usr/bin:/bin','RAYON_NUM_THREADS':'2','RUST_LOG':'info',
        'RUST_MIN_STACK':'67108864','SOLANA_RAYON_THREADS':'2','TMPDIR':str(VISIBLE/'scratch'),
        'TOKIO_WORKER_THREADS':'2'}
    # Use exactly the parent-view qualification's environment. The old 8-thread
    # defaults and stale archive credentials must not leak into this launch.
    extra='SSH_AUTH_SOCK GOOGLE_APPLICATION_CREDENTIALS CLOUDSDK_AUTH_ACCESS_TOKEN AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN R2_ACCESS_KEY_ID R2_SECRET_ACCESS_KEY'
    result=[v+' '+extra if v.startswith('--property=UnsetEnvironment=') else v for v in result]
    assert sum(v.startswith('--property=UnsetEnvironment=') for v in result)==1
    result.extend('--setenv='+key+'='+value for key,value in sorted(env.items()))
    assert all(len(v.encode())<60000 for v in result)
    return result


def prepare_run(profile,assets):
    layout_check(profile,assets);no_producer()
    receipts=ROOT/'receipts';receipts.mkdir(mode=0o700);os.chown(receipts,1000,1000)
    for row in profile['inputs']:
        target=Path(row['target'])
        if row['source']!=row['target'] and target.is_relative_to(VISIBLE):
            (ROOT/target.relative_to(VISIBLE)).touch(mode=0o444,exist_ok=False)
    for name,mode in [('startup',0o755),('guard-receipts',0o700)]:
        target=STATE/name;target.mkdir(mode=mode);target.chmod(mode)
    STATE.chmod(0o711)
    with LOG.open('xb') as stream:os.fchmod(stream.fileno(),0o400)


def startticks(proc):
    return int((proc/'stat').read_text().rsplit(')',1)[1].split()[19])


def worker_identity(proc,expected_hash):
    before=startticks(proc);executable=proc/'exe';actual=executable.readlink()
    assert actual.name=='historical-worker' and actual.is_relative_to(VISIBLE/'scratch/.historical-runtime')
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
        assert sample['plan']==plan['path'] and sample['guard_sha256']==profile['guard']['sha256']
        assert sample['epoch227_split_storage']['error'] is None
        assert sample['epoch227_split_storage']['binding']==bound(plan)['epoch227_split_storage']
        if not sample['workers']:continue
        [(pid,vmas)]=sample['workers']
        assert 1<pid and 0<vmas<=3500000
        try:worker_identity(Path('/proc')/str(pid),profile['worker']['sha256'])
        except (FileNotFoundError,ProcessLookupError):continue
        return support.publish(STATE/'active-guard.json',raw)
    return None


def run_producer(reference,plan,profile,assets,support,fitter):
    PROFILE=plan['profile']
    witness=bound(ref(STATE/'controller-launch.json'))
    assert witness['plan']==reference and all(witness[k]==v for k,v in operator_refs(reference).items())
    controller_identity(props(CONTROLLER,OWNER_KEYS),os.getpid(),os.environ['INVOCATION_ID'])
    legacy=configure_legacy(profile,support);issuer=support.load_issuer(profile)
    census_ref,census,quote_ref,quote=paired_quotes(plan)
    child=None;timer=None;launch=None;identity=None
    try:
        with fitter['LOCK'].open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fit=fit_now(fitter,census,quote,PROFILE,admission_controls(reference,plan),True)
            document(STATE/'producer-fit.json',dict(schema=SCHEMA+'-producer-fit-v1',plan=reference,census=census_ref,quote=quote_ref,fit=fit,publication_authorized=False))
            prepare_run(profile,assets)
            floor=quote['epoch227_checkpoint_quote']['minimum_free_bytes']
            runner=document(STATE/'runner-plan.json',dict(schema=SCHEMA+'-retained-startup-v7',unit=PRODUCER,run_root=str(VISIBLE),startup_seconds=90,
                argv=profile['argv'],node_sha256=profile['node']['sha256'],minimum_free_bytes=floor,
                guard_plan_path=str(STATE/'guard-plan.json'),guard_sha256=profile['guard']['sha256'],release_root=str(STATE/'startup')),0o444)
            layout=bound(ref(FIXTURE/'fixture-layout.json'))
            scratch_module=runpy.run_path(profile['scratch_bootstrap']['path'])
            scratch_plan=document(STATE/'scratch-bootstrap-plan.json',scratch_module['plan'](
                ref(FIXTURE/'fixture-layout.json'),layout,profile['runner'],runner,profile['scratch_bootstrap'],
                Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'production'),0o444)
            command=['/usr/bin/systemd-run','--quiet','--wait','--unit='+PRODUCER,*settings(legacy,profile),'--','/usr/bin/python3','-IB',profile['scratch_bootstrap']['path'],'mount',scratch_plan['path'],scratch_plan['sha256']]
            assert 0<=time.time()-census['recorded_unix_seconds']<90 and time.time()+210<fit['report_deadline_unix']
            child=subprocess.Popen(command)
            support.wait((ROOT/'receipts/startup-ready.json').is_file,14,'missing retained227 startup readiness')
            identity=issuer.producer_identity(PRODUCER);iid=identity['producer_invocation_id'];proc=Path('/proc')/str(identity['main_pid'])
            layout=bound(ref(FIXTURE/'fixture-layout.json'))
            observed=assets['C']['A']['snapshot'](layout['alias_anchor'],int(proc.name),layout['inputs'])
            observed_ref=document(STATE/'private-alias-observation-initial.json',observed)
            assets['observed_mounts'](proc,profile['inputs'])
            alias_proof=assets['C']['private_alias'](proc,layout,observed)
            alias=document(STATE/'private-alias.json',dict(unit=PRODUCER,invocation=iid,main_pid=identity['main_pid'],
                anchor=layout['alias_anchor'],proof=alias_proof,observation=observed_ref,prerequisites=profile['prerequisites'],publication_authorized=False))
            guard=support.guard_plan(proc,identity,floor)
            destination=STATE/'startup'/iid;destination.mkdir(mode=0o755);destination.chmod(0o755)
            support.run('/usr/bin/systemd-run','--quiet','--unit='+GUARD,'--on-active=150ms','--on-unit-inactive=8s',
                '--timer-property=AccuracySec=100ms','--property=Type=oneshot','--property=AllowedCPUs=44','--property=CPUAffinity=44',
                '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=TimeoutStartSec=20','--property=StartLimitIntervalSec=0',
                profile['guard']['path'],guard['path'],'--plan-sha256',guard['sha256'],'--self-sha256',profile['guard']['sha256'])
            timer=issuer.require_guard_timer(GUARD+'.timer',profile['guard'],guard)
            original_stop=legacy['stop_guard']
            def drain_guard():
                assert timer==issuer.require_guard_timer(GUARD+'.timer',profile['guard'],guard)
                result=original_stop()
                assert props(GUARD+'.timer',['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
                assert not (Path('/sys/fs/cgroup/system.slice')/(GUARD+'.service')).exists()
                return result
            legacy['finish'].__globals__['stop_guard']=drain_guard
            assert peer_bindings(reference,plan)==fit['peers']
            observed=assets['C']['A']['snapshot'](layout['alias_anchor'],int(proc.name),layout['inputs'])
            before_alias=document(STATE/'private-alias-observation-before-release.json',observed)
            assert assets['C']['private_alias'](proc,layout,observed)==alias_proof
            released=issuer.issue(guard,profile['guard'],profile['runner'],runner,GUARD+'.timer',STATE/'startup')
            assert released['producer']==identity and released['timer']==timer
            release=document(STATE/'startup-release.json',released)
            def observe():
                assert child.poll() is None,'producer exited before protected worker startup'
                return protected_worker(support,issuer,profile,iid,guard)
            sample=support.wait(observe,85,'guard did not observe the exact new worker')
            assert (proc/'cmdline').read_bytes()==b''.join(os.fsencode(v)+b'\0' for v in profile['argv'])
            assert issuer.producer_identity(PRODUCER)==identity
            assets['observed_mounts'](proc,profile['inputs'])
            assert startticks(proc)==identity['main_pid_start_ticks']
            info=LOG.stat()
            assert info.st_uid==0 and info.st_nlink==1 and stat.S_ISREG(info.st_mode) and not info.st_mode&0o077
            assert os.path.samestat(info,(proc/'fd/1').stat()) and os.path.samestat((proc/'exe').stat(),Path(profile['node']['path']).stat())
            observed=assets['C']['A']['snapshot'](layout['alias_anchor'],int(proc.name),layout['inputs'])
            registration_alias=document(STATE/'private-alias-observation-registration.json',observed)
            assert assets['C']['private_alias'](proc,layout,observed)==alias_proof
            launch=document(STATE/'launch.json',dict(schema=SCHEMA+'-launch-v7',epoch=227,unit=PRODUCER,run_root=str(ROOT),
                invocation_id=iid,main_pid=identity['main_pid'],process_start_ticks=identity['main_pid_start_ticks'],
                roster=quote_ref,profile=PROFILE,executable=profile['node'],argv=profile['argv'],startup_release=release,
                guard_plan=guard,active_guard=sample,private_alias=alias,scratch_bootstrap=scratch_plan,alias_observations={'before-release':before_alias,'registration':registration_alias},controller_launch=ref(STATE/'controller-launch.json'),launch_plan=reference,
                append_log=dict(path=str(LOG),device=info.st_dev,inode=info.st_ino),publication_authorized=False))
            print(json.dumps(launch),flush=True)
        # The supervisor waits for this one admitted process; reporting reads the
        # native launch.json registration and owns any first-progress observation.
        terminal=legacy['finish'](child,launch,identity)
        print(json.dumps(terminal),flush=True)
    except BaseException as error:
        # The runner is inert until this guard/identity pair has been proven.
        # Never target a replacement unit or stop its timer on an error path.
        try:
            if child is not None and child.poll() is None:
                if identity is None:
                    child.wait(timeout=105)
                else:
                    assert issuer.producer_identity(PRODUCER)==identity
                    run('/usr/bin/systemctl','stop',PRODUCER,timeout=90)
                    child.wait(timeout=90)
            if timer and props(GUARD+'.timer',['ActiveState'])['ActiveState']=='active':
                assert child is not None and child.poll() is not None
                drain_guard()
        finally:
            destination='failed-startup.json' if launch is None else 'failed-supervision.json'
            document(STATE/destination,dict(schema=SCHEMA+'-first-attempt-failure-v1',plan=reference,
                exception=type(error).__name__,message=str(error),launch=launch,producer=identity,publication_authorized=False))
        raise


def admit_controller(reference,plan,profile,assets,support,fitter):
    supplemental=operator_refs(reference)
    census_ref,census,quote_ref,quote=paired_quotes(plan)
    with fitter['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=fit_now(fitter,census,quote,plan['profile'],admission_controls(reference,plan))
        layout_check(profile,assets);no_producer()
        assert props(CONTROLLER,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (STATE/'controller-launch.json').exists()
        fit_ref=document(STATE/'precontroller-fit.json',dict(schema=SCHEMA+'-first-controller-fit-v1',plan=reference,census=census_ref,quote=quote_ref,fit=fit,publication_authorized=False))
        command=['/usr/bin/python3','-IB',str(OPERATOR/'launch.py'),'run',reference['sha256']]
        run('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+CONTROLLER,'--setenv=SSH_AUTH_SOCK',
            '--property=AllowedCPUs=45','--property=CPUAffinity=45','--property=MemoryMax=512M','--property=MemorySwapMax=0',
            '--property=RuntimeMaxSec='+str(DURATION+600),'--property=Restart=no','--property=KillMode=control-group','--property=UMask=0077','--',*command)
        os.environ.pop('SSH_AUTH_SOCK')
        owner=props(CONTROLLER,OWNER_KEYS);controller_identity(owner,int(owner['MainPID']),owner['InvocationID'])
        return document(STATE/'controller-launch.json',dict(unit=CONTROLLER,owner=owner,process_start_ticks=startticks(Path('/proc')/owner['MainPID']),fit=fit_ref,plan=reference,publication_authorized=False,**supplemental))


def check_git_agent():
    # The sealed asset checker verifies origin as the operator. The replay
    # itself must never need the Git transport or any cloud credentials.
    value=os.environ.get('SSH_AUTH_SOCK','')
    assert re.fullmatch(r'/[a-zA-Z0-9_@.+-]+(?:/[a-zA-Z0-9_@.+-]+)*',value)
    agent=Path(value)
    assert str(agent)==value and agent.resolve(strict=True)==agent
    sock=agent.lstat();parent=agent.parent.lstat()
    assert stat.S_ISSOCK(sock.st_mode) and stat.S_ISDIR(parent.st_mode)
    assert sock.st_uid==parent.st_uid==1000 and not (sock.st_mode|parent.st_mode)&0o022
    return sock.st_dev,sock.st_ino,sock.st_ctime_ns,parent.st_dev,parent.st_ino


def main():
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve()==OPERATOR/'launch.py'
    assert len(sys.argv)==3 and sys.argv[1] in ('check','admit','run') and re.fullmatch('[0-9a-f]{64}',sys.argv[2])
    os.umask(0o077)
    agent=check_git_agent()
    reference,plan,profile,assets,support,fitter=load_plan(sys.argv[2])
    assert check_git_agent()==agent
    if sys.argv[1]!='admit':
        os.environ.pop('SSH_AUTH_SOCK')
    if sys.argv[1]=='check':
        layout_check(profile,assets);legacy=configure_legacy(profile,support);settings(legacy,profile)
        print(json.dumps(dict(plan=reference,profile=plan["profile"],worker_started=False,admission_issued=False)))
    elif sys.argv[1]=='admit':print(json.dumps(admit_controller(reference,plan,profile,assets,support,fitter)),flush=True)
    else:
        support.wait((STATE/'controller-launch.json').is_file,15,'missing bound first controller admission')
        run_producer(reference,plan,profile,assets,support,fitter)


if __name__=='__main__':main()
