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


def stages(census,cfg,bound):
    owners=census['owners']
    proofs=census['verification_handoffs']
    assert set(proofs)<=owners.keys()
    expected=0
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


def admitted_owners(census,delivery):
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
        assert current["MainPID"]=="4159264"
    else:
        assert delivery.get("completion") and delivery.get("deletion")


def mask(value):
    result=set()
    for chunk in re.split('[ ,]+',value.strip()):
        first,_,last=chunk.partition('-')
        assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result


def check_fit(census,fit,report_ref,bound,cpus,ram,disk):
    """Reconcile the already authenticated 2755ff6a projection and e38a73d5 live fit."""
    assert set(cpus) == {16,17,18,19,26,27} and ram>0 and disk>0
    c=bound(report_ref)
    assert census['completion']==report_ref and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    cfg=bound(c['configuration'])
    stages(census,cfg,bound)
    admitted_owners(census,cfg['delivery253'])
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
