"""Reconcile the E212, E230, E264 and E266 roster, E253 delivery and held allocations at each independent fit."""
from pathlib import Path
import re
V=Path("/var/lib/jetstreamer")
def link(p,h):return dict(path=str(p),sha256=h)
def identifier(value,n):
    assert re.fullmatch("[0-9a-f]{%d}"%n,value) and int(value,16)
G=1<<30
PUBLISHER='horizon-upload-256-current-reader-v1.service'
PUBLISHER_REF=link(V/'horizon256-current-reader-delivery-v1/launch.json',
                   '678c1a08d9c791edfb26b6585b4d0ca014152965304e4f0a0b0e71f387a32756')
CONTROLLER='qa-227-checkpoint-98257605-retained-controller-v1.service'
GUARD=link(V/'horizon229-98947168-scratch96-guard-v1/guard','12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
# Generation, producer cores, watcher, worker GiB, guarded tree GiB and verifier cores.
LANES={
    '212':('212-91685157-retained','v1','20-23','25',144,160,'20-21'),
    '229':('229-98994104-bank98989675','v1','0-5','7',192,256,'0-1'),
    '230':('230-99698428-retained','v2','38-43','45',192,384,'38-39'),
    '264':('264-114149276-retained','v3','28-33','35',144,484,'28-29'),
    '266':('266-115167580-retained','v1','56-61','63',192,208,'56-57')}
EXISTING={
    '212':('b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce','81595794aea3435482d5e644561d7f1f'),
    '230':('bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5','3f780e3592e74c52b5a00d43f6e3ca02')}
NEW={
    '264':('c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8',114128536,114149276),
    '266':('b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381',115133733,115167580)}
BOOTSTRAP={
    '264':V/'horizon264-114149276-retained-disk-v3',
    '266':V/'horizon266-115167580-retained-disk-dec12-v1'}


def registration(epoch,r,doc):
    profile,first,last=NEW[epoch]
    name,version,*_=LANES[epoch]
    folder=BOOTSTRAP[epoch]
    identifier(r['sha256'],64)
    assert r==link(folder/'cadence-registration.json',r['sha256'])
    assert doc['schema']=='jetstreamer-historical-performance-launch-receipt-v1'
    assert doc['epoch']==int(epoch) and doc['profile']==link(folder/'profile.json',profile)
    assert doc['unit']==f'horizon-qualify-{name}-disk-{version}.service'
    assert doc['launched'] is doc['entry_replay_requested'] is True
    assert doc['canonical_epoch_publication_authorized'] is doc['remote_mutations'] is doc['r2_mutations'] is False
    assert doc['bootstrap_slot']==first and doc['first_replay_slot']==first+1
    assert doc['terminal_slot']==doc['target_slot']==last
    assert type(doc['main_pid']) is int and doc['main_pid']>1
    assert type(doc['process_start_ticks']) is int and doc['process_start_ticks']>0
    identifier(doc['invocation_id'],32)
    return doc


def owner(owners,name,cpus,ram):
    row=owners[name]
    unit=row['systemd']
    assert unit['Id']==name and unit['AllowedCPUs']==cpus and unit['MemoryMax']==str(int(ram*G))
    assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+name and unit['MemorySwapMax']=='0'
    assert int(unit['MainPID'])>1 and row['process_start_ticks']>0
    identifier(unit['InvocationID'],32)
    return unit


WIDTH=link(V/'horizon231-99958116-retained-producer-width-dec13-v1/width_contract.py',
           '68440ba40057815ca7fc4bc211069fefc839b1a69ee031eff0cf134aea282094')
W_ACCEPT=link(V/'horizon231-99958116-width-v1028-dec13-v1-native/accepted-build.json',
              'ba96d60e7fadcc16ea0d596316752f616e1782cd8454b00972b83ad18d6dcbbf')
W_RELEASE=link(V/'horizon231-99958116-width-v1028-dec13-v1-native/native-roster-release.json',
               '8b101aeae472058f305590497ec60c01b1a9b26eeb38911aa52eab5dcb044947')


def width231(doc,bound):
    check=verified(WIDTH)
    assert doc['schema']=='jetstreamer-historical-performance-launch-receipt-v1'
    assert doc['dispatch_release']==check['ORIGINAL_REF']
    admission=bound(doc['admission'])
    width=doc['producer_control_release']
    assert admission['dispatch_release']==doc['dispatch_release'] and admission['producer_control_release']==width
    assert admission['admitted'] is True and admission['publication_authorized'] is False
    assert admission['profile']==doc['profile'] and admission['producer_unit']==doc['unit']
    assert admission['run_root']==doc['run_root']
    packet=bound(width)
    assert packet['producer_builds']['native']==W_ACCEPT
    assert packet['native_release']==W_RELEASE and bound(W_RELEASE)['build']==W_ACCEPT
    donor=bound(check['ORIGINAL_REF'])
    pair={role:bound(item) for role,item in packet['producer_builds'].items()}
    baseline={k:bound(ACCEPTED[k]) for k in ('native','fleet')}
    check['release'](width,packet,donor,pair,baseline)
    for role,acceptance in pair.items():
        directory=Path(packet['producer_builds'][role]['path']).parent
        assert len(acceptance['additional_exact_tests'])==dict(native=208,fleet=69)[role]
        assert bound(acceptance['launch'])['owner']['InvocationID']==acceptance['invocation_id']
        release=bound(bound(acceptance['launch'])['admission'])
        assert release['roster_release']==NATIVE and release['unit']=='qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    assert bound(packet['preserved_verification_scope'])['roster_release']==doc['dispatch_release']
    assert bound(packet['preserved_verification_installation'])['scope']==packet['preserved_verification_scope']
    return width


def registered231(reg,cfg,explicit):
    current=cfg.get('after231_dispatches',{}).get('registrations',{}).get('231')
    if current:
        assert cfg['live_diagnostics']['231']==current
    if explicit:
        identifier(explicit,64)
        assert reg is not None and reg['sha256']==explicit
    if reg:
        assert reg==current or (current is None and explicit==reg['sha256'])


def retained231(census,cfg,bound,explicit=None):
    owners,proofs = census['owners'],census['verification_handoffs']
    producer='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
    watcher='epoch231-99958116-retained-terminal-dec12-v1.service'
    guard='horizon-231-99958116-retained-protective-dec12-v1'
    worker='qa-foundation-231-99958116-retained-private-verification-v1.service'
    collect='foundation-231-99958116-retained-verification-collect-v1.service'
    state=V/'horizon231-99958116-retained-runtime-dec12-v1'
    verifier=V/'horizon231-99958116-retained-private-verification-v1'
    reg=census['active_hourly_231_registration']
    registered231(reg,cfg,explicit)
    g=census['periodic_guards'].get('231')
    active=producer in owners
    assert active==(watcher in owners)==(reg is not None)==(g is not None)
    assert sum(name in owners for name in (producer,worker,collect))<=1
    if active:
        assert reg==link(state/'cadence-registration.json',reg['sha256'])
        doc=bound(reg)
        assert doc['epoch']==231 and doc['unit']==producer and doc['launched'] is True
        assert doc['profile']==link(state/'profile.json','591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313')
        assert doc['diagnostic_only'] is True
        assert doc['canonical_epoch_publication_authorized'] is doc['remote_mutations'] is doc['r2_mutations'] is False
        width231(doc,bound)
        primary=owner(owners,producer,'16-19',192)
        assert doc['process_start_ticks']==owners[producer]['process_start_ticks']
        assert (doc['invocation_id'],doc['main_pid'])==(primary['InvocationID'],int(primary['MainPID']))
        owner(owners,watcher,'27',2)
        assert g['unit']==guard+'.service' and g['timer']==guard+'.timer'
        identifier(g['timer_invocation_id'],32)
        assert g['maximum_root_physical_bytes']==20*G
        for key in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
            assert g['producer'][key]==primary[key]
    expected=0
    for key,cpus,ram,filename,mib in ((worker,'16-19',16,'admission.json',128),(collect,'27',1,'completion.json',4)):
        assert (key in owners)==(key in proofs)
        if key in owners:
            owner(owners,key,cpus,ram)
            identifier(proofs[key]['sha256'],64)
            assert proofs[key]==link(verifier/filename,proofs[key]['sha256'])
            expected+=mib<<20
    return expected


def stages(census,cfg,bound,explicit=None):
    owners=census['owners']
    proofs=census['verification_handoffs']
    assert set(proofs)<=owners.keys()
    expected=retained231(census,cfg,bound,explicit)
    for e,(name,version,cpus,admin,ram,tree,worker) in LANES.items():
        producer=f'horizon-qualify-{name}-disk-{version}.service'
        watcher=f'epoch{name}-disk-terminal-{version}.service'
        guard=f'horizon-{name}-disk-protective-{version}'
        active=producer in owners
        g=census['periodic_guards'].get(e)
        reg=census.get('active_hourly_'+e+'_registration')
        assert active==(g is not None)==(reg is not None)==(watcher in owners)
        assert sum(row['unit']==guard+'.service' for row in census['periodic_guards'].values())==int(active)
        if active:
            unit=owner(owners,producer,cpus,ram)
            owner(owners,watcher,admin,2)
            suffix=version if e in ('229','264') else 'dec12-'+version
            assert reg==link(V/f'horizon{name}-disk-{suffix}/cadence-registration.json',reg['sha256'])
            if e in EXISTING:
                assert (reg['sha256'],unit['InvocationID'])==EXISTING[e]
            elif e in NEW:
                assert cfg['live_diagnostics'][e]==reg
                doc=registration(e,reg,bound(reg))
                assert doc['invocation_id']==unit['InvocationID'] and doc['main_pid']==int(unit['MainPID'])
                assert doc['process_start_ticks']==owners[producer]['process_start_ticks']
            assert g['unit']==guard+'.service' and g['timer']==guard+'.timer'
            assert g['maximum_root_physical_bytes']==tree*G and g['executable']==GUARD
            identifier(g['timer_invocation_id'],32)
            for key in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
                assert g['producer'][key]==unit[key]
        state=V/f'horizon{name}-private-verification-{version}'
        phases=(f'foundation-{name}-verification-dispatch-{version}.service',
                f'qa-foundation-{name}-private-verification-{version}.service',
                f'foundation-{name}-verification-collect-{version}.service')
        for index,key in enumerate(phases):
            assert (key in owners)==(key in proofs)
            if key not in owners:
                continue
            assert not active
            verifier=index==1
            unit=owner(owners,key,worker if verifier else admin,5 if verifier else 1)
            basename=(f"dispatch-{unit['InvocationID']}.json",'admission.json','completion.json')[index]
            # A compiler is absent from the active replay roster. Keep every dispatch serialized.
            assert index!=0, 'defer this compiler admission until the dispatcher has drained'
            identifier(proofs[key]['sha256'],64)
            assert proofs[key]==link(state/basename,proofs[key]['sha256'])
            expected+=(64 if verifier else 4)<<20
    assert census['capacity']['verification_handoff_disk_bytes']>=expected
    upload=PUBLISHER in owners
    assert census.get('active_delivery_256_launch')==(PUBLISHER_REF if upload else None)
    evidence=census['capacity'].get('active_delivery_256_evidence_bytes',0)
    assert type(evidence) is int and evidence==(G if upload else 0)
    if upload:
        assert owner(owners,PUBLISHER,'48-51',32)['InvocationID']=='aa101df9e40c4467a671fe4e113de5f6'


UPLOAD="horizon-upload-253-current-reader-v1.service"
LAUNCH=link(V/"horizon253-current-reader-delivery-v1/launch.json",
            "900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c")
UPLOAD_IID="b05302bce20f4975a4611a536b01977d"


def admitted_owners(census,delivery,bound,completion253=None):
    owners=census["owners"]
    assert PUBLISHER not in owners and "253" not in census["periodic_guards"]
    assert "229" not in census["periodic_guards"] and not census.get("active_hourly_229_registration")
    assert not any("229-98994104-bank98989675" in n for n in owners)
    assert not any('-verification-dispatch-' in name for name in owners)
    assert not any('266-115161723-retained' in name for name in owners)
    assert not any('230-99698428-retained' in name for name in owners)
    assert "230" not in census["periodic_guards"] and not census.get("active_hourly_230_registration")
    present=UPLOAD in owners
    charged=census["capacity"].get("active_delivery_253_evidence_bytes",0)
    assert type(charged) is int and charged==(G if present else 0)
    assert census.get("active_delivery_253_launch")== (LAUNCH if present else None)
    if present:
        current=owner(owners,UPLOAD,"48-51",32)
        assert current["InvocationID"]==UPLOAD_IID
        assert "completion" not in delivery and "deletion" not in delivery
        assert current["MainPID"]=="4159264" and completion253 is None
        return None
    claimed=delivery.get('completion')
    if completion253 is None:
        assert claimed, 'bind the exact post-observation 253 completion'
        completion253=claimed['sha256']
    identifier(completion253,64)
    completion=link(V/'horizon253-current-reader-delivery-v1/completion.json',completion253)
    assert claimed is None or completion==claimed
    doc=bound(completion)
    assert doc['schema']=='foundation-epoch253-delivery-completion-v1' and doc['epoch']==253
    assert doc['launch']==LAUNCH and doc['invocation_id']==UPLOAD_IID
    assert doc['physically_drained'] is True and doc['pid1_success'] and doc['readback']
    assert doc['publication_authorized'] is doc['local_retirement_authorized'] is False
    return completion


def mask(value):
    result=set()
    for chunk in re.split('[ ,]+',value.strip()):
        first,_,last=chunk.partition('-')
        assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result


def reconcile(census,fit,report_ref,bound,cpus,ram,disk,explicit=None,completion253=None):
    """Reconcile the already authenticated 2755ff6a projection and e38a73d5 live fit."""
    c=bound(report_ref)
    assert census['completion']==report_ref and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    cfg=bound(c['configuration'])
    stages(census,cfg,bound,explicit)
    admitted_owners(census,cfg['delivery253'],bound,completion253)
    owners=census['owners']
    ctl=census['checkpoint_227_controllers']
    assert not ctl or (len(ctl)==1 and ctl[0]['Id']==CONTROLLER and cap['checkpoint_227_controller_memory_bytes']>0)
    assert CONTROLLER not in owners and (fit['registered_controller_227'] is not None)==bool(ctl)
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in ctl})
    assert fit['guards']==sorted(row['unit'] for row in census['periodic_guards'].values())
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    assert fit['cpus']==sorted(cpus) and fit['siblings']==sorted(i+64 for i in cpus)
    forbidden=set(cpus)|set(fit['siblings'])
    for row in [*[entry['systemd'] for entry in owners.values()],*ctl,*fit['auxiliary'].values()]:
        assert forbidden.isdisjoint(mask(row['AllowedCPUs']))
    hard=growth=cap['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras>=0
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk and fit['extra_266_disk']>=0
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit

from datetime import datetime
import os, runpy, stat, hashlib, time

HERE=Path(__file__).resolve().parent
ROOT=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
FIT=link(ROOT/'fit.py','e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PROJECT=link(V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py',
             '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
DIAGNOSTICS=Path('/home/ubuntu/.codex/diagnostics')
STEM='horizon231-99958116-controls-v1023-dec13-v4-'
ACCEPTED={k:link(V/(STEM+k)/'accepted-build.json',h) for k,h in {
    'native':'1ee01be8afc44f8d73ce0c068a2134b729401429740604bb3f8cd69aeba45883',
    'collector':'1915ce4e788344a65ada7e0bbb3a8112baf186a88d1f2ba16ef76036f897359f',
    'fleet':'649e384b130e8983fa82ed5f49620687f7f87e80197999e24a3c603ebe47292d'}.items()}
NATIVE=link(V/(STEM+'native')/'native-roster-release.json','f6c93bf185ed7e9cdbdce03a4ed8aa4cb64a7352c4195b5680771fd4f14fc92e')
NATIVE_SHA='fe4d0c9817a597570ebda99f6114115dc14f39ff1fcded57feaac55109dd6ab9'
REV='cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
INSTALLED={'212':'fa8c761ab3a6aa7b0644889733ba4993b27667a202eab7216ed0e17bbba43a07',
           '264':'fa83d9ec4da812e0fb7f605877df1a3171da8dd7924ea355e946714b2e87f2db',
           '266':'c4412904a262be46a25e2d1eddf1ab2f8482d49236c70476264c2b68541ad454'}
CLAIM253=link(V/'horizon253-current-reader-delivery-v1/pipeline-claim.json','6cdc8bff16dc1df5bf512cf25f49184606ee895fdc2f8546509922a5a0dcbcfa')
CLOSED229=link(V/'horizon229-98994104-bank98989675-disk-v1/strict-overlap-verified-drain.json','ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e')


def report(reference,bound,seconds,now):
    path=Path(reference['path'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert path.parent.parent==DIAGNOSTICS and path.name=='completion.json' and match and int(match[1])>=1028
    c=bound(reference)
    assert c['controls']==ACCEPTED
    assert c['observer']['path']==str(DIAGNOSTICS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert c['fleet']['path']==str(path.with_name('fleet.json'))
    assert c['configuration']['path']==str(path.with_name('reporting-config.json'))
    obs,fleet,cfg=(bound(c[k]) for k in ('observer','fleet','configuration'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(c['observer']['path'],c['observer']['sha256'])
    assert fleet['first_epoch']==201 and fleet['last_epoch']==300 and fleet['sampled_at_utc']==obs['recorded_at_utc']
    snap=cfg['after231_dispatches'];review=snap['review']
    assert review['builds']==snap['builds']==snap['activation']['builds']==ACCEPTED
    assert {k:cfg[k+'_acceptance'] for k in ACCEPTED}==ACCEPTED
    assert review['release']==NATIVE and review['build']==REV
    assert review['compiled_paths']==878 and review['published_paths']==991
    assert {e:r['sha256'] for e,r in snap['activation']['dispatches'].items()}==INSTALLED
    assert all(bound(r)['source_revision']==REV for r in ACCEPTED.values())
    assert Path(fleet['plan'])==path.with_name('fleet-plan.json')
    plan=bound(link(fleet['plan'],fleet['plan_sha256']))
    assert plan['observer']==c['observer'] and plan['output']==c['fleet']['path']
    assert CLAIM253 in plan['gates']['253']['evidence'] and LAUNCH in plan['gates']['253']['evidence']
    assert CLOSED229 in plan['gates']['229']['evidence'] and bound(CLOSED229)['strict_overlap_verified'] is True
    for e in INSTALLED:
        reg=cfg['live_diagnostics'][e]
        row,=[d for d in plan['diagnostics'] if d['epoch']==int(e)]
        assert row['launch_receipt']==reg and row['unit']==bound(reg)['unit']
        assert all(r in cfg['evidence_additions'][e] for r in [*ACCEPTED.values(),NATIVE])
    cad=obs['cadence']
    assert cad['observation_reason']=='routine' and cad['routine_minimum_interval_enforced'] is True
    assert cad['minimum_interval_seconds']==1800
    ts=lambda v:datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    end=ts(cad['next_routine_observation_not_before_utc'])
    assert end==ts(obs['recorded_at_utc'])+1800
    assert ts(obs['recorded_at_utc'])<=now and now+seconds+90<end,'wait for a fresh accepted completion'
    return end


def verified(binding):
    path=Path(binding['path']);s=path.lstat()
    assert path.resolve()==path and stat.S_ISREG(s.st_mode) and not s.st_mode&0o222 and s.st_uid==0 and s.st_nlink==1
    assert hashlib.sha256(path.read_bytes()).hexdigest()==binding['sha256']
    return runpy.run_path(str(path))


def live(census,kit,cpus,ram,disk,reference,bound,seconds,explicit=None,completion253=None):
    assert (set(cpus),ram,disk) in [({38,39},4<<30,128<<20),({38,44},2<<30,144<<20)]
    assert census['completion']==reference
    end=report(reference,bound,seconds,time.time())
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    helper=verified(PROJECT)
    fitter=verified(FIT)
    fitter['live'].__globals__['KIT']=ROOT
    snapshot,controller=helper['projected'](census)
    assert snapshot['capacity']==census['capacity'] and snapshot['periodic_guards']==census['periodic_guards']
    result=fitter['live'](snapshot,kit,cpus,ram,disk)
    assert helper['projected'](census)[1]==controller
    result=dict(result,registered_controller_227=controller)
    reconcile(census,result,reference,bound,cpus,ram,disk,explicit,completion253)
    assert 0<=time.time()-census['recorded_unix_seconds']<90 and time.time()+seconds+90<end
    return dict(result,quote_release=NATIVE,report=reference,report_deadline_unix=end,
                post_report_253=completion253,post_report_231=explicit,active_231=census["active_hourly_231_registration"])
