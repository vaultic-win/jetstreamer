"""Price the full E229 V5 focused quote. The candidate is already in native totals."""
from pathlib import Path
import json
import os
import re
import runpy
import stat
import time

if not __debug__:raise RuntimeError('Assertions required')

BASE=Path('/var/lib/jetstreamer')
STATE=BASE/'horizon229-99001853-retained-disk-v5'
VERIFY=BASE/'horizon229-99001853-retained-private-verification-v5'
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5')
CTRL='qa-227-checkpoint-98265248-retained-controller-v7.service'
UNIT227='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
CURRENT=BASE/'horizon229-99001853-joint-controls-after227-dec13-v5b-native'
DISPATCH227=BASE/'horizon227-98265248-private-verification-after231-229-dec13-v1'
STRICT227=BASE/'horizon227-98265248-private-overlap-after231-229-dec13-v1'
ORIGINAL227=dict(path=str(QUALIFIED.parent.with_name('227-98265248-joint-controls-after256-dec13-v1')/'qualified-controls.json'),
                 sha256='e3baf50458624ce00e8838360167de9850d8b00cf88c8d9492088515436dd01d')
PHYSICAL=set(range(8))|set(range(64,72))
RAM=(195<<30)+(512<<20)
DISK=(394<<30)+(128<<20)
PROJECT='3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e'
ACTOR227='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after231_229_dec13/dispatch.py'
REPOSITORY='/home/ubuntu/workspace/jetstreamer'


def exact(r,path):
    assert r==dict(path=str(path),sha256=r['sha256'])
    assert re.fullmatch('[0-9a-f]{64}',r['sha256']) and int(r['sha256'],16)
    return r


def compiler_drains(I,scope,builds,boot):
    """Match every accepted build to its own manager event and physical exit."""
    actions=('native','collector','fleet')
    assert set(scope['drains'])==set(builds)==set(actions)
    observed={}
    for role in actions:
        folder=CURRENT.with_name(CURRENT.name.removesuffix('native')+role)
        assert I['read'](exact(scope[role],folder/'accepted-build.json'))==builds[role]
        b=builds[role]
        unit='qa-foundation-'+folder.name.removeprefix('horizon')+'.service'
        invocation=b['invocation_id']
        assert re.fullmatch('[0-9a-f]{32}',invocation) and int(invocation,16)
        assert invocation not in observed and b['tests_passed'] is True and b['publication_authorized'] is False
        actual=I['read'](exact(scope['drains'][role],folder/'verified-drain.json'))
        assert actual['unit']==unit and actual['invocation_id']==invocation
        assert actual['physically_drained'] is True and actual['publication_authorized'] is False
        assert actual['launch']==b['launch'] and actual['build']==b['native_build']
        assert I['closed'](unit)
        event=I['success'](unit,invocation,boot)
        assert actual['pid1_success']==b['pid1_success']==event['__CURSOR'] and event['__CURSOR']
        observed[invocation]=unit
    return observed


def validate_source(I,V,release,verification,installation):
    assert release['qualified_controls']==exact(verification['qualified_controls'],QUALIFIED)
    assert installation['qualified_controls']==release['qualified_controls']
    read=I['read']
    accepted=read(release['qualified_controls'])
    x=accepted['scope_bindings']
    assert x['retained227_controls']==ORIGINAL227
    assert release['native_builds']==dict(roster=x['native'],collector=x['collector'],fleet=x['fleet'])
    assert release['native_release']==x['roster_release']
    assert release['source_policy']['sha256']==x['source_policy']['sha256']
    assert read(x['source_policy'])==read(release['source_policy'])
    assert x['contract']==release['contract']
    contract=read(x['contract'])
    assert contract['compiler_controls']==release['compiler_controls']
    assert release['source_revision']==accepted['private']==contract['private']
    assert accepted['restored']==contract['restored']
    gate=verified_module(I,VERIFY,'source_gate.py',release['gate']['sha256'])
    cache=verified_module(I,VERIFY,'source_cache.py',release['source_cache']['sha256'])
    tip=cache['tip']()
    fast=cache['batched'](cache['corpus'](x,read,tip))
    checks=gate['qualified'](release['qualified_controls'],read,fast,tip)
    assert checks['proof']['checked_tip']==tip and checks['contract']==contract
    assert checks['release']['roster']==release['roster']
    compiler_drains(I,x,checks['builds'],release['boot_id'])
    for role in ('native','collector','fleet'):
        build=checks['builds'][role]
        image=build['artifact']
        assert image==I['ref'](image['path'])
        if role=='collector':assert verification['collector']==image
        else:
            assert image==release['roster' if role=='native' else 'fleet']
            assert build['source_hashes'][V['ACTOR_SOURCE']]==verification['actor']['sha256']
    assert cache['tip']()==tip
    return True


def verified_module(I,folder,name,digest):
    path=folder/name
    assert path.resolve(strict=True)==path
    s=I['identity'](path)
    assert s['mode']==0o444 and s['uid']==s['gid']==0 and s['size']<=16<<20
    assert I['ref'](path)==dict(path=str(path),sha256=digest)
    return runpy.run_path(str(path))


def modules(I,release):
    row=I['read'](release['contract'])['roles']['native']
    assert row['kit']==str(CURRENT)
    m=row['member_hashes']
    for n,h in m.items():
        if n.endswith('.py'):
            s=I['identity'](CURRENT/n)
            assert s['mode']==0o444 and s['uid']==s['gid']==0
            assert I['ref'](CURRENT/n)['sha256']==h
    return (verified_module(I,CURRENT,'current227.py',m['current227.py']),
            verified_module(I,STATE,'peer231.py',release['peer231']['sha256']))


def old_dispatch(I,release):
    """Check the two E227 placements before adding E229 to their future census."""
    verifier=verified_module(I,STATE,'peer227.py',release['peer227']['sha256'])
    assert verifier['INSTALL']==DISPATCH227/'installation.json' and verifier['SOURCE']==ACTOR227
    native=I['read'](release['native_builds']['roster'])
    return verifier['installed'](I,release['qualified_controls'],release['compiler_controls'],
        native,release['gate']['sha256'],release['source_cache']['sha256'])


def current(I,release):
    ref,read=I['ref'],I['read']
    controls,peer=modules(I,release)
    activation=controls['checked'](release['compiler_controls'])
    assert activation['activation']['qualified']==ORIGINAL227
    reg=ref(peer['REG'])
    watcher=ref(peer['WATCH'])
    row=peer['claim'](read(reg),read)
    peer['watcher'](row,reg,watcher,read)
    assert row['qualified_controls']==release['qualified_controls']
    original=read(row['dispatch_release'])
    installed=old_dispatch(I,release)
    for key in ('native_builds','source_policy','compiler_controls','contract','qualified_controls','native_release'):
        if key=='source_policy':
            assert original[key]['sha256']==release[key]['sha256']
        else:assert original[key]==release[key]
    assert original['transition227']==installed
    return dict(controls=activation,transition=installed,
                active231=dict(registration=reg,watcher=watcher),qualified=release['qualified_controls'])


def quote(I,release,pair,folder,flag):
    assert pair['qualified']==release['qualified_controls']
    assert exact(release['roster'],CURRENT/'output/horizon-native262-foundation-roster')
    assert I['ref'](release['roster']['path'])==release['roster']
    assert flag=='--retained229-99001853-v5-disk-quote'
    assert folder.parent==BASE and not os.path.lexists(folder)
    return json.loads(I['run'](release['roster']['path'],folder,flag,timeout=90))


def fresh(census,fit=None,now=None):
    stamp=time.time() if now is None else now
    assert 0<=stamp-census['recorded_unix_seconds']<90
    if fit:
        assert fit['sampled']==census['recorded_unix_seconds']
        assert fit['completion']==census['completion']
        assert fit['deadline']>stamp and min(fit['margins'].values())>=0


def cost(census,profile,projected,owners,guards,mounts,charge,supp_ram,supp_disk,available,actual_disk):
    """The native quote already includes this candidate, guard and startup scope."""
    capacity=census['capacity']
    assert capacity==projected['capacity'] and projected['periodic_guards']==census['periodic_guards']
    assert capacity['fits'] is True and census['candidate_held'] is False
    assert capacity['candidate_total_memory_bytes']==profile['total_candidate_hard_memory_bytes']==RAM
    assert capacity['candidate_disk_bytes']==profile['placement_home_bytes']==DISK
    assert capacity['required_disk_bytes']==capacity['protected_existing_disk_bytes']+DISK
    assert capacity['checkpoint_227_controller_memory_bytes']==512<<20
    assert CTRL not in census['owners'] and projected['owners'].keys()==census['owners'].keys()|{CTRL}
    assert set(owners)==projected['owners'].keys() and set(guards)=={r['unit'] for r in census['periodic_guards'].values()}
    assert all(projected['owners'][k]==v for k,v in census['owners'].items())
    assert capacity['host_total_memory_bytes']==available['MemTotal:']
    hard=growth=RAM+capacity['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in census['owners'].items():
        row=entry['systemd']
        assert row['Id']==name and row['MemorySwapMax']=='0' and entry['process_start_ticks']>0
        cap,used=int(row['MemoryMax']),entry['memory_current_bytes']
        assert 0<=used<=cap and cap>0
        hard+=cap
        growth+=cap-used
    assert hard==capacity['required_hard_memory_bytes'] and growth==capacity['required_remaining_memory_bytes']
    assert charge==sum(v['application_ram_bytes'] for n,v in mounts.items() if not v['active'] or n not in owners)
    assert min(charge,supp_ram,supp_disk)>=0
    margins=dict(hard_ram=capacity['host_total_memory_bytes']-hard-charge-supp_ram,
        available_ram=min(capacity['available_memory_bytes'],available['MemAvailable:'])-growth-charge-supp_ram,
        disk=min(capacity['available_disk_bytes'],actual_disk)-capacity['required_disk_bytes']-supp_disk)
    assert min(margins.values())>=0,margins
    return margins


def report_fields(I,census):
    read=I['read']
    d=read(census['completion'])
    assert census['observer']==d['observer'] and census['fleet']==d['fleet']
    fleet=read(d['fleet'])
    obs=read(d['observer'])
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    inventory=fleet['inventory']['entries']
    assert len(inventory)==100 and {r['epoch'] for r in inventory}==set(range(201,301))
    [row]=[r for r in inventory if r['epoch']==229]
    assert row['state']=='missing'
    assert all(census[k] is False for k in ('remote_mutations','r2_mutations'))
    assert census['epoch']==229 and census['publication_authorized'] is census['admission_issued'] is False
    assert census['schema']=='foundation-epoch229-99001853-retained-disk-roster-v5'
    assert census['candidate_held'] is False and not census.get('active_diagnostic_229_registration')
    assert not census.get('active_delivery_253_launch') and not census['capacity'].get('active_delivery_253_evidence_bytes',0)
    assert not any('verification-dispatch-' in key for key in census['owners'])
    scope=census['focused_229_quote']
    assert (scope['first_slot'],scope['first_recorded_slot'],scope['last_slot'])==(98978469,98978469,99001853)
    assert set(scope['candidate_cpus'])==set(range(6)) and set(scope['exclusive_online_cpus'])==PHYSICAL
    assert (scope['guard_cpu'],scope['control_cpu'])==(6,7)
    assert scope['candidate_memory_bytes']==RAM and scope['candidate_disk_bytes']==DISK
    return obs['recorded_at_utc'],row


def controller_check(census,projected,witness,claim,read):
    before=census['owners']
    ctl,=census['checkpoint_227_controllers']
    assert ctl['Id']==CTRL and ctl['AllowedCPUs']=='45' and ctl['MemoryMax']==str(512<<20)
    assert ctl['ActiveState']=='active' and ctl['MemorySwapMax']=='0' and ctl['ControlGroup']=='/system.slice/'+CTRL
    assert projected['capacity']==census['capacity'] and projected['periodic_guards']==census['periodic_guards']
    assert CTRL not in before and before.keys()|{CTRL}==projected['owners'].keys()
    assert all(projected['owners'][n]==v for n,v in before.items())
    assert witness['invocations']==[ctl['InvocationID']]
    assert witness['cgroup']=='0::/system.slice/'+CTRL+'\n'
    assert witness['cpus']==[45] and witness['uids']==['0']*4
    assert all(ctl[k]==v for k,v in witness['owner'].items())
    controller=read(claim['controller_launch'])
    assert controller['owner']==witness['owner'] and controller['owner']['InvocationID']==ctl['InvocationID']
    assert controller['process_start_ticks']==witness['process_start_ticks']==witness['end_start_ticks']>0
    assert projected['owners'][CTRL]==dict(systemd=ctl,process_start_ticks=witness['process_start_ticks'])


def previous(I,census,pair,controls,peer):
    """Use the E231 projection only for older membership checks. Price the untouched census."""
    read=I['read']
    view,evidence=peer['project'](census,pair['active231'],read,I['ref'])
    assert evidence['qualified_controls']==pair['qualified']
    assert view['capacity']==census['capacity'] and view['owners'].keys()|{peer['UNIT'],peer['WATCHER']}==census['owners'].keys()
    assert view['periodic_guards'].keys()|{'231'}==census['periodic_guards'].keys()
    b=pair['controls']
    controls['recorded'](b)
    active=b['activation']['registration']
    assert census['active_diagnostic_227_registration']==active
    claim=controls['claim227'](read(active),read)
    controls['census_active'](view,claim,active)
    y=controls['Y']
    K,J,H=controls['K'],controls['J'],controls['I']
    props=I['props']
    K['drained264'](props)
    J['drained'](props,os.path.lexists,J['historical_failure'](read))
    H['no_interrupted_owners'](read(H['INCIDENT']),props,lambda name:(Path('/sys/fs/cgroup/system.slice')/name).exists())
    # The controller inputs and E256 launch are irreducible. No post-install
    # transition may silently remove either charge from this generation.
    x=read(b['prior']['qualified'])['scope_bindings']
    delivery=y['delivery'](b['prior'],x,read)
    assert delivery and delivery['claim']==b['prior']['claim']
    y['charged256'](census,delivery)
    assert set(census['verification_handoffs'])<=census['owners'].keys()
    assert not census['owners'].keys()&H['INTERRUPTED']
    assert not census['verification_handoffs'].keys()&H['INTERRUPTED']
    return evidence,claim,delivery


def cpu_checks(ops,census,owners,guards,held=None):
    cpus=ops['support_tools']()['cpus']
    assert cpus(census['capacity']['cpus'])==set(range(6))
    if held:
        assert held['Id']=='horizon-qualify-229-99001853-retained-disk-v5.service'
        assert held['ControlGroup']=='/system.slice/'+held['Id']
        assert held['AllowedCPUs']=='0-5' and held['MemoryMax']==str(192<<30)
        assert held['MemorySwapMax']=='0' and held['ActiveState']=='active' and held['NRestarts']=='0'
        assert os.sched_getaffinity(0)==set(range(8))
    else:
        assert os.sched_getaffinity(0)==set(range(128))
    for cpu in range(8):
        mask=Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text()
        assert cpus(mask)=={cpu,cpu+64}
    for name,owner in owners.items():
        assert owner['Id']==name and owner['AllowedCPUs']
        assert cpus(owner['AllowedCPUs']).isdisjoint(PHYSICAL),name
    for name in guards:
        assert cpus(ops['props'](name,'AllowedCPUs')['AllowedCPUs']).isdisjoint(PHYSICAL),name
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            tid=int(task.name)
            pinned=os.sched_getaffinity(tid)
            if len(pinned)==128 or pinned.isdisjoint(PHYSICAL) or not (task/'cmdline').read_bytes():continue
            assert held,task
            if tid==os.getpid():
                assert pinned==set(range(8))
                continue
            assert tid==int(held['MainPID']) and pinned==set(range(6)),task
            assert (task/'cgroup').read_text().strip()=='0::'+held['ControlGroup']
        except (FileNotFoundError,ProcessLookupError):
            continue


def controller(I,V,census):
    # Reuse the original V7 source/release gate once per quote. A changed
    # process or stale start time is rejected by each fresh capture.
    assert V['PROJECTORS']['account_controller.py']==PROJECT
    for name,sha in V['PROJECTORS'].items():
        assert I['ref'](VERIFY/name)==dict(path=str(VERIFY/name),sha256=sha)
    module=verified_module(I,VERIFY,'account_controller.py',PROJECT)
    path=module['CAPTURE']
    info=I['identity'](path)
    assert info['uid']==0 and not info['mode']&0o222 and I['ref'](path)['sha256']==module['CAPTURE_SHA']
    helper=runpy.run_path(str(path))
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    config=module['config'](census,helper['bound'],boot)
    assert config['producer_launch']==census['active_diagnostic_227_registration']
    assert config['controller_memory_bytes']==512<<20
    assert config['delivery_booking']==census['capacity']['delivery_booking']
    def project():
        snapshot=helper['capture'](config)
        view=module['project'](census,config,snapshot)
        assert helper['capture'](config)==snapshot
        assert I['ref'](path)['sha256']==module['CAPTURE_SHA']
        return view,snapshot
    return project


def space_now(census):
    assert ROOT.parent.stat().st_dev==census['filesystem_device']
    space=os.statvfs(ROOT.parent)
    memory={line.split()[0]:int(line.split()[1])<<10 for line in Path('/proc/meminfo').read_text().splitlines()
            if line.startswith(('MemAvailable:','MemTotal:'))}
    return memory,space.f_bavail*space.f_frsize


def permanent_owners(projected,running,guards):
    """Only the guard service can disappear while its independently checked timer remains."""
    guard_names={g['unit'] for g in projected['periodic_guards'].values()}
    assert set(guards)==guard_names and guard_names.isdisjoint(projected['owners'])
    assert set(running)-guard_names==projected['owners'].keys()
    for name,row in running.items():
        assert row['Id']==name
        if name not in guard_names:
            assert row=={k:projected['owners'][name]['systemd'][k] for k in row}
    return {k:v for k,v in running.items() if k not in guard_names}


def price(I,ops,V,census,profile,release,pair,project):
    fresh(census)
    when,remote=report_fields(I,census)
    controls,peer=modules(I,release)
    sampled=controls['Q']['timestamp'](when)
    deadline=sampled+1800
    assert int(sampled)<=census['recorded_unix_seconds']<=time.time()<deadline
    e231,e227,e256=previous(I,census,pair,controls,peer)
    # Only the common live-owner accountant expects the census discriminator.
    # The native focused quote remains intact and already includes E229.
    projected,witness=project()
    controller_check(census,projected,witness,e227,I['read'])
    support=ops['support_tools']()
    running,guards,auxiliary,extra_disk,extra_ram=support['live_scope'](projected)
    assert not auxiliary and extra_disk==extra_ram==0
    owners=permanent_owners(projected,running,guards)
    cpu_checks(ops,census,owners,guards)
    mounts,charge=V['held_receiver_ram'](owners)
    margins=cost(census,profile,projected,owners,guards,mounts,charge,extra_ram,extra_disk,*space_now(census))
    support['assert_same_running'](owners,projected)
    assert project()==(projected,witness)
    assert I['read'](census['completion'])['fleet']==census['fleet']
    assert current(I,release)==pair and previous(I,census,pair,controls,peer)==(e231,e227,e256)
    assert os.sched_getaffinity(0)==set(range(128))
    result=dict(cpus=list(range(8)),siblings=list(range(64,72)),ram_bytes=RAM,persistent_bytes=DISK,
        sampled=census['recorded_unix_seconds'],deadline=deadline,completion=census['completion'],remote=remote,
        additional_mount_ram_bytes=charge,ram_custody=mounts,owners=owners,guard_units=sorted(guards),
        support=auxiliary,additional_disk_bytes=extra_disk,additional_ram_bytes=extra_ram,margins=margins,
        registered_controller_227=witness,registration227=pair['controls']['activation']['registration'],
        active231=e231,delivery256_claim=e256['claim'],qualified_controls=pair['qualified'],transition227=pair['transition'],
        production_admitted=False,publication_authorized=False)
    fresh(census,result)
    return result


def held(I,ops,V,census,profile,fit,owner,project):
    # The dropped actor is still inert. Do the full task check before arming
    # the 10-second guard timer. No other owner may cross either SMT sibling.
    fresh(census,fit)
    projected,witness=project()
    assert witness==fit['registered_controller_227']
    assert I['ref'](fit['transition227']['path'])==fit['transition227']
    assert I['ref'](fit['active231']['registration']['path'])==fit['active231']['registration']
    assert I['ref'](fit['registration227']['path'])==fit['registration227']
    assert I['ref'](fit['delivery256_claim']['path'])==fit['delivery256_claim']
    owners=fit['owners']
    guards=fit['guard_units']
    assert owner['Id'] not in owners and set(owners)==projected['owners'].keys()
    cpu_checks(ops,census,owners,guards,owner)
    live={row.split()[0] for row in I['run']('systemctl','list-units','--type=service',
        '--state=running,activating','--plain','--no-pager','--no-legend').splitlines()
        if row.startswith(('horizon-','epoch','foundation-','qa-','archive-','jetstreamer-','checkpoint-foundation-','gent-foundation'))}
    assert owner['Id'] in live and live<=set(owners)|set(guards)|{owner['Id']}
    for name,record in owners.items():
        assert I['props'](name,list(record))==record
        pid=int(record['MainPID'])
        ticks=int((Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()[19])
        assert ticks==projected['owners'][name]['process_start_ticks']
    for g in census['periodic_guards'].values():
        assert I['props'](g['timer'],['ActiveState','InvocationID','Unit'])==dict(
            ActiveState='active',InvocationID=g['timer_invocation_id'],Unit=g['unit'])
    mounts,charge=V['held_receiver_ram'](owners)
    assert mounts==fit['ram_custody'] and charge==fit['additional_mount_ram_bytes']
    margins=cost(census,profile,projected,owners,guards,mounts,charge,fit['additional_ram_bytes'],
                 fit['additional_disk_bytes'],*space_now(census))
    assert project()==(projected,witness)
    fresh(census,fit)
    return dict(held_unit=owner,completion=census['completion'],sampled=fit['sampled'],margins=margins,
                registered_controller_227=witness,checked_ns=time.time_ns(),publication_authorized=False)
