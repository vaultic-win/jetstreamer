"""Bind V5b observation and all current owners. Never price the reduced membership view."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import os
import re
import runpy
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
V=C['V']
R=Path('/home/ubuntu/.codex/diagnostics')
PEER=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name(
    'epoch229_99001853_postincident_enrollment_v5'))/'peer229.py'))
pin=C['pin']
ROLE=runpy.run_path(str(HERE/'role229.py'))
BASE='horizon229-99001853-joint-controls-after227-dec13-v5b-'
ACCEPTED={k:pin(V/(BASE+k)/'accepted-build.json',digest) for k,digest in (
    ('native','4e4fd749758c57d92e28d053451c0763e68215403042f797f213eb7d44b25831'),
    ('collector','610a5f3fe9c25b21ff1f432063e0952e6974955e09dd05975a2366f1e19c4a13'),
    ('fleet','b477442e192455e7e4781fae44a00ecf7c3f482b499d118677ec94ba13067081'))}
RELEASE=pin(V/(BASE+'native')/'native-roster-release.json','1c08201823e49f9835d963a67218466e30f41cf62ac90d432b616a6a71aca7db')
Q=pin(PEER['QUALIFIED'],'46e32d80b2db3b7197a1d7201bd623490540bde5a4bbe0eca086b87bbaee025b')
TRANSITION=pin(V/'horizon227-98265248-private-verification-after231-229-dec13-v1/installation.json',
               'abf30b048de88e81b6af4b8c648c4caff4d0c4caa7bf02b07a435ac46194aa4d')
SETUP=pin(PEER['STATE']/'release.json','b400b73cbfc9f3e92de4c032c037451a957c9b21235af304e80365a08ccead9e')
INST=pin(PEER['STATE']/'verification-installation.json','5c588990152e1e38a3d6682b231985f47b12c9ca05d0966ee66d9009c72b4bfb')
PL=pin(V/'horizon229-99001853-operator-after227-dec13-v5b/placement.py',
       '55eb299fff1d8304dfb5ce20b06a0cfc045235e55c59446b093ae7ae30facc3a')
E231=V/'horizon231-99958116-retained-runtime-dec13-v2'
WATCH={'229':pin(PEER['WATCH'],'d916ec62a0f3889c51931e4f437d51a98bf3566019d4c78b973ad2e27b3770c3'),
       '231':pin(E231/'terminal-watcher.json','eea02f6152bff5db25a3b670b881669b694b8e0810f5b55202485c90a16c5f2d')}
REGS={'227':pin(V/'horizon227-checkpoint-98265248-retained-production-v7/launch.json',
                '89d955b36aa5d16d9bd68f2391432f050e5adf89ac2608e5e412096fd8c70105'),
      '229':pin(PEER['REG'],'d1cf634991631338a98284bdc635a7b40af34a05026fce9f15c2a04fd84e0779'),
      '231':pin(E231/'cadence-registration.json','0a79ad887d15d5043ae054631f1903537f3afafd3738e547ad1b7c724c51bbd3')}
HAND=pin(V/'horizon256-recovery-reader-delivery-dec13-v1/launch.json',
         '1f8debb3f5c7bf5ddb72b19b503c01373b31b6cf33904c0ba098277feaef4bc6')
CTRL='qa-227-checkpoint-98265248-retained-controller-v7.service'
FIT='424f5cbce4a70912b20ff5445e21d9b3fb1b6d3427348f334035b043638a0215'
ACTOR=C['SOURCE']+'epoch229_99001853_postincident_enrollment_v5/verify_private.py'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
JOINT='retained231_229_after227_dec13'
HISTORY=pin(R/'horizon-foundation-seven-lane-v1059/completion.json',
            '9b7471aa6060925aa7f9a5e828416aaaa6971d56f65e626f8dc5bde401bd4e7c')


def report(ref,read):
    """Bind a real compatible routine cut. The caller enforces its remaining wall window."""
    path=Path(ref['path'])
    n=re.fullmatch(r'horizon-foundation-seven-lane-v([1-9][0-9]*)',path.parent.name)[1]
    assert int(n)>=1059 and path==R/path.parent.name/'completion.json'
    assert ref==pin(path,ref['sha256'])
    if n=='1059':assert ref==HISTORY
    done=read(ref)
    assert done['controls']==ACCEPTED and not done['archive_publications']
    for tag,loc in (('observer',R/f'horizon-resume-observer-20261120-v{n}.json'),
                    ('fleet',path.with_name('fleet.json')),('configuration',path.with_name('reporting-config.json'))):
        assert done[tag]==pin(loc,done[tag]['sha256'])
    obs=read(done['observer'])
    cadence=obs['cadence']
    assert cadence['routine_minimum_interval_enforced'] is True and cadence['minimum_interval_seconds']==1800
    assert cadence['observation_reason']=='routine'
    when=datetime.fromisoformat(obs['recorded_at_utc'])
    assert when.tzinfo and when.utcoffset().total_seconds()==0 and datetime.fromisoformat(cadence['effective_not_before_utc'])<=when
    stamp=when.timestamp()
    deadline=datetime.fromisoformat(cadence['next_routine_observation_not_before_utc']).timestamp()
    assert deadline==stamp+1800
    cfg=read(done['configuration'])
    fleet=read(done['fleet'])
    assert fleet['sampled_at_utc']==obs['recorded_at_utc']
    assert all(fleet[k] is False for k in ('producer_mutations','remote_mutations','publication_authorized'))
    assert (fleet['first_epoch'],fleet['last_epoch'],fleet['inventory']['anomalies'])==(201,300,0)
    entries=fleet['inventory']['entries']
    assert len(entries)==100 and {x['epoch'] for x in entries}==set(range(201,301))
    assert [x['state'] for x in entries if x['epoch']==C['EPOCH']]==['missing']
    assert done['observer']==pin(fleet['observer_receipt'],fleet['observer_sha256'])
    plan_ref=pin(path.with_name('fleet-plan.json'),fleet['plan_sha256'])
    assert fleet['plan']==plan_ref['path']
    plan=read(plan_ref)
    assert plan['observer']==done['observer']
    checked=cfg[JOINT]['review']
    assert checked['qualified']==Q and checked['transition']==TRANSITION and checked['release']==RELEASE
    assert checked['publication_authorized'] is False and checked['proof']['checked_tip']==checked['tip']
    assert checked['builds']==ACCEPTED=={k:cfg[k+'_acceptance'] for k in ACCEPTED}
    assert checked['original227']['registration']==REGS['227'] and checked['claims'].keys()==WATCH.keys()
    assert {e:cfg['live_diagnostics'][e] for e in REGS}==REGS
    active={str(x['epoch']):x for x in fleet['active']}
    assert len(active)==len(fleet['active'])
    assert set(active) in (set(REGS)|{'256'},(set(REGS)-{'229'})|{'256'})
    pinned={}
    for e,registration in REGS.items():
        launch=read(registration)
        if e in WATCH:
            claim=checked['claims'][e]
            assert claim['registration']==registration and claim['watcher']==WATCH[e]
            assert all(claim['claim'][k]==v for k,v in launch.items())
        p,=[x for x in plan['diagnostics'] if str(x['epoch'])==e]
        d,=[x for x in fleet['diagnostics'] if str(x['epoch'])==e]
        unit=launch['unit']
        if e=='229':
            cut=ROLE['observed'](fleet,obs,plan,claim,d,registration)
            assert p['launch_receipt']==registration and registration in plan['gates'][e]['evidence']
            assert p['unit']==d['unit']['Id']==unit and p['invocation_id']==launch['invocation_id']
            if e not in active:
                continue
        a=active[e]
        assert d['live'] is True and a['phase']=='diagnostic-qualification'
        assert a['producer']==d['unit']==fleet['unit_census'][unit]
        assert p['launch_receipt']==registration and registration in plan['gates'][e]['evidence']
        assert p['unit']==d['unit']['Id']==unit
        for x in (d,a):assert pin(x['launch_receipt'],x['launch_receipt_sha256'])==registration
        assert p['invocation_id']==d['launch_invocation_id']==d['unit']['InvocationID']==launch['invocation_id']
        assert d['unit']['MainPID']==str(launch['main_pid']) and d['unit']['NRestarts']=='0'
        pinned[unit]=dict(iid=launch['invocation_id'],pid=d['unit']['MainPID'],ticks=launch['process_start_ticks'])
    a=active['256']
    launch=read(HAND)
    assert a['live'] is True and a['ordinary_replay_claim'] is False and a['evidence'][1]==HAND
    assert a['expected_invocation_id']==launch['owner']['InvocationID']==a['unit']['InvocationID']
    assert a['unit']['MainPID']==launch['owner']['MainPID']
    pinned[a['unit']['Id']]=dict(iid=a['expected_invocation_id'],pid=a['unit']['MainPID'],ticks=launch['process_start_ticks'])
    assert len(pinned)==len(active)
    return dict(completion=ref,observer=done['observer'],fleet=done['fleet'],plan=plan_ref,configuration=done['configuration'],
                controls=ACCEPTED,deadline=deadline,sample=stamp,pinned=pinned,e229=cut,qualified=Q,transition=TRANSITION)


def checked_controls(I):
    """The original operator authenticates the closed compilers and their published source maps."""
    ref,read=I['ref'],I['read']
    assert ref(PL['path'])==PL
    st=I['identity'](PL['path'])
    assert (st['uid'],st['gid'],st['mode'])==(0,0,0o444)
    P=runpy.run_path(PL['path'])
    release,installation=read(SETUP),read(INST)
    assert release['startup_operator']['placement']==PL
    assert release['operator_revision']==C['BASE'] and release['native_release']==RELEASE
    assert release['qualified_controls']==Q and installation['release']==SETUP
    assert release['boot_id'].replace('-','')==BOOT
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')==BOOT
    assert release['roster']==read(RELEASE)['roster']
    assert P['validate_source'](I,dict(ACTOR_SOURCE=ACTOR),release,read(installation['verification_release']),installation)
    controls,peer=P['modules'](I,release)
    pair=P['current'](I,release)
    assert pair['transition']==TRANSITION and pair['qualified']==Q
    assert pair['active231']==dict(registration=REGS['231'],watcher=WATCH['231'])
    assert pair['controls']['activation']['registration']==REGS['227']
    expected=read(release['contract'])['roles']['native']['member_hashes']
    assert expected['fit227.py']==FIT and expected['account_controller_227.py']==P['PROJECT']
    return P,release,pair,controls,peer


def membership(census,row,watcher,floor,owner_fields):
    """Build a reversible history-only view after authenticating both E229 owners."""
    assert census['active_diagnostic_229_registration']==REGS['229']
    assert row['dispatch_release']==SETUP and row['qualified_controls']==Q
    unit,watch=PEER['UNIT'],PEER['WATCHER']
    owners=census['owners']
    producer=owners[unit]
    w=watcher['watcher']
    assert watcher['registration']==REGS['229'] and watcher['unit']==watch
    owner_fields(producer['systemd'],unit,row['invocation_id'],row['main_pid'],'0-5',192<<30)
    owner_fields(owners[watch]['systemd'],watch,w['InvocationID'],w['MainPID'],'7',2<<30)
    assert producer['process_start_ticks']==row['process_start_ticks']>0 and owners[watch]['process_start_ticks']>0
    assert PEER['GUARD'] not in owners and PEER['DISPATCH'] not in owners
    guard=census['periodic_guards']['229']
    assert guard['producer']==producer['systemd'] and guard['plan']==row['guard_plan']
    assert guard['unit']==PEER['GUARD'] and guard['timer']==PEER['TIMER']
    timer=row['evidence']['first_guarded_worker']['timer']
    assert timer==dict(ActiveState='active',Id=guard['timer'],InvocationID=guard['timer_invocation_id'],Unit=guard['unit'])
    assert guard['minimum_free_bytes']==floor>0 and guard['maximum_root_physical_bytes']==384<<30
    assert guard['retained_guard_sample']==row['active_guard']
    sample=Path(guard['latest_guard_sample']['path'])
    assert sample.parent==PEER['STATE']/'guard-receipts' and re.fullmatch('sample-[0-9a-f]{32}[.]json',sample.name)
    assert guard['executable']['sha256']=='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'
    assert guard['guard_command']==('{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB '+
        str(PEER['STATE']/'actor.py')+' guard '+row['runner_plan']['sha256']+' '+guard['plan']['sha256']+' ; ignore_errors=no')
    view=deepcopy(census)
    dropped={name:view['owners'].pop(name) for name in (unit,watch)}
    assert view['periodic_guards'].pop('229')==guard
    view['active_diagnostic_229_registration']=None
    assert view['owners']|dropped==owners and view['periodic_guards']|{'229':guard}==census['periodic_guards']
    assert view['capacity']==census['capacity']
    return view


def mask(raw):
    cpus=set()
    for item in re.split('[ ,]+',raw.strip()):
        a,_,b=item.partition('-')
        assert 0<=int(a)<=int(b or a)<128
        cpus.update(range(int(a),int(b or a)+1))
    assert cpus
    return cpus


def reconcile(census,fit,report):
    """Prove that every original debit remains in the candidate quote."""
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[x]==report[x] for x in ('completion','fleet','observer'))
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations','candidate_held'))
    pinned=ROLE['pins'](census,report,fit['e229'])
    owners=census['owners']
    assert set(census['verification_handoffs'])<=owners.keys()
    assert not any('verification-dispatch-' in name for name in owners)
    for unit,expected in pinned.items():
        current=owners[unit]
        actual=current['systemd']
        assert expected==dict(pid=actual['MainPID'],iid=actual['InvocationID'],ticks=current['process_start_ticks'])
    assert census['active_delivery_256_launch']==HAND
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    assert cap['checkpoint_227_controller_memory_bytes']==512<<20
    assert cap['active_delivery_256_evidence_bytes']==1<<30
    controller,=census['checkpoint_227_controllers']
    assert controller['Id']==CTRL and CTRL not in owners
    witness=fit['registered_controller_227']
    assert witness['invocations']==[controller['InvocationID']]
    assert witness['cpus']==[45] and witness['process_start_ticks']==witness['end_start_ticks']>0
    assert witness['boot_id'].replace('-','')==BOOT and witness['uids']==['0']*4
    assert fit['owners']==sorted(owners.keys()|{CTRL})
    assert fit['guards']==sorted(g['unit'] for g in census['periodic_guards'].values())
    cpus=C['CPUS']
    assert fit['cpus']==cpus and fit['siblings']==[x+64 for x in cpus]
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    for row in [*[owner['systemd'] for owner in owners.values()],controller,*fit['auxiliary'].values()]:
        assert C['PHYSICAL'].isdisjoint(mask(row['AllowedCPUs']))
    hard=growth=cap['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extras=sum(x['application_ram_bytes'] for k,x in held.items() if not x['active'] or k not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras==26<<30
    assert fit['ram_bytes']==C['RAM'] and fit['persistent_bytes']==C['DISK'] and fit['extra_266_disk']>=0
    margin=fit['margins']
    assert margin['hard_ram']==cap['host_total_memory_bytes']-hard-C['RAM']-extras
    assert 0<=margin['available_ram']<=cap['available_memory_bytes']-growth-C['RAM']-extras
    assert 0<=margin['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-C['DISK']-fit['extra_266_disk']
    assert min(margin.values())>=0
    return fit


def fresh(census,evidence,now):
    assert 0<=now-census['recorded_unix_seconds']<90
    assert census['recorded_unix_seconds']>=evidence['sample']
    C['window'](evidence['deadline'],now)


def confirm(I,census,evidence,fit,*,saved=False):
    read=I['read']
    row=PEER['claim'](read(REGS['229']),read)
    watch=PEER['watcher'](row,REGS['229'],WATCH['229'],read)
    original=fit['e229']
    assert ROLE['bind'](I,globals(),row,watch,census,evidence['e229'],original if saved else None)==original
    return reconcile(census,fit,evidence)


def live(I,census,evidence,verified):
    """Caller holds the shared cycle lock. The only fit input is the unmodified census."""
    P,release,pair,controls,peer=verified
    read=I['read']
    fresh(census,evidence,time.time())
    row=PEER['claim'](read(REGS['229']),read)
    watch=PEER['watcher'](row,REGS['229'],WATCH['229'],read)
    role=ROLE['bind'](I,globals(),row,watch,census,evidence['e229'])
    historical=(membership(census,row,watch,read(row['admission'])['minimum_free_bytes'],peer['owner_fields'])
                if role['role']==PEER['UNIT'] else census)
    prior,claim,delivery=P['previous'](I,historical,pair,controls,peer)
    assert prior['registration']==REGS['231'] and delivery['launch']==HAND
    controls['Y']['charged256'](census,delivery)
    fitter=P['verified_module'](I,P['CURRENT'],'fit227.py',FIT)
    assert fitter['FITTER_SHA']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    copied=deepcopy(census)
    fit=fitter['live'](census,C['ROOT'],set(C['CPUS']),C['RAM'],C['DISK'])
    assert copied==census and 'e229' not in fit
    fit['e229']=role
    reconcile(census,fit,evidence)
    projected,witness=fitter['verified'](P['CURRENT']/'account_controller_227.py',P['PROJECT'])['projected'](census)
    assert witness==fit['registered_controller_227']
    P['controller_check'](census,projected,witness,claim,read)
    assert P['current'](I,release)==pair
    assert report(evidence['completion'],read)==evidence
    fresh(census,evidence,time.time())
    return fit
