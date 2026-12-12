"""Account for Foundation's same-host volatile checkpoint receivers across transfer and post-exit custody."""
import hashlib,json,os,stat,subprocess,time
from pathlib import Path
GIB=1<<30
ROOT=Path('/run/foundation-checkpoint-ram')
KNOWN={230:(99649822,10477755437,11,'0b240535b25b6d92b4470ac6d87b927137937ceec5396b91848c3bd793f8368f'),
       264:(114114098,15478222408,15,'368e9c47a9be0ab10d97c5f27327352a1956bb65206614a6382bc8ce0062d373')}
def cmd(*argv):return subprocess.check_output(argv,text=True,timeout=90).strip()
def read(p):
    s=p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o222,p
    d=p.read_bytes()
    return json.loads(d),{'path':str(p),'sha256':hashlib.sha256(d).hexdigest()}
def props(u,keys):return dict(l.split('=',1) for l in cmd('systemctl','show','-p',','.join(keys),u).splitlines())
def mask(s):
    ret=set()
    for v in s.replace(' ',',').split(','):
        if v:
            a,_,b=v.partition('-');ret.update(range(int(a),int(b or a)+1))
    return ret
def receivers():
    results={}
    if not ROOT.exists():return results
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir():continue
        assert d.name.isdigit() and int(d.name) in KNOWN,('unknown checkpoint RAM custody',d)
        epoch=int(d.name);boot,length,gib,source=KNOWN[epoch]
        admission,aref=read(d/'admission.json')
        launch,lref=read(d/'launch.json')
        unit=f'foundation-{epoch}-{boot}-ram-snapshot-intake-v1.service'
        assert admission['source_sha256']==launch['source_sha256']==source
        assert admission['epoch']==launch['epoch']==epoch and launch['admission_sha256']==aref['sha256']
        assert unit==launch['unit']==admission['candidate_unit'] and admission['input']['size']==length
        assert admission['total_receiver_ram_bytes']==gib*GIB+4*GIB+(64<<20)
        mount=d/'payload'
        assert mount.is_mount() and cmd('findmnt','-T',mount,'-n','-o','FSTYPE')=='tmpfs'
        assert 'noswap' in cmd('findmnt','-T',mount,'-n','-o','OPTIONS').split(',')
        assert int(cmd('findmnt','-T',mount,'-b','-n','-o','SIZE'))==gib*GIB
        live=props(unit,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','Job'])
        if live['ActiveState']=='active':
            assert live['InvocationID']==launch['owner']['InvocationID'] and int(live['MainPID'])>0 and live['AllowedCPUs']=='30-31'
            assert int(live['MemoryMax'])==admission['total_receiver_ram_bytes'] and live['MemorySwapMax']=='0'
            results[unit]={'active':True,'application_ram_bytes':int(live['MemoryMax']),'admission':aref,'launch':lref,'owner':live}
            continue
        assert live['ActiveState']=='inactive' and live['MainPID']=='0' and not live['Job'] and not live['ControlGroup'],('receiver transition',unit)
        proof,pref=read(d/'custody.json');assert proof['source_sha256']==source
        file=Path(proof['path']);s=file.lstat()
        assert file.parent==mount and file.resolve()==file and file.is_file() and s.st_uid==0 and not s.st_mode&0o222
        assert (s.st_dev,s.st_ino,s.st_size)==(proof['device'],proof['inode'],length)
        assert not (d/'auth').is_mount(),('auth mount remains to drain',d)
        results[unit]={'active':False,'application_ram_bytes':gib*GIB,'custody':pref,'admission':aref,'mount':str(mount)}
    return results

def full(census,cpus,memory,disk,device_path):
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    c=census['capacity']; assert census['schema']=='foundation-active-capacity-census-v1' and c['protected_226_suffix_state']=='verified-closed'
    assert census['filesystem_device']==device_path.stat().st_dev
    reserve=set().union(*(mask(Path(f'/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list').read_text()) for i in cpus))
    assert reserve==cpus|{i+64 for i in cpus}
    extra=receivers()
    needed=sum(v['application_ram_bytes'] for v in extra.values())
    guards=set();floors=[]
    for g in census['periodic_guards'].values():
        assert props(g['timer'],['ActiveState','InvocationID','Unit'])=={'ActiveState':'active','InvocationID':g['timer_invocation_id'],'Unit':g['unit']}
        assert reserve.isdisjoint(mask(props(g['unit'],['AllowedCPUs'])['AllowedCPUs']))
        guards.add(g['unit']); floors.append(g['minimum_free_bytes'])
    assert floors and max(floors)==c['guard_floor_bytes']
    active={l.split()[0] for l in cmd('systemctl','list-units','--type=service','--state=running,activating','--no-legend','--plain','--no-pager').splitlines()
            if l.startswith(('horizon-','foundation-','qa-','jetstreamer-','archive-','epoch','checkpoint-','gent-foundation'))}
    assert active-guards==set(census['owners'])|{k for k,v in extra.items() if v['active']},('unreconciled campaign owner',active-guards,set(census['owners']),extra)
    keys=['ActiveState','MainPID','InvocationID','AllowedCPUs','MemoryMax','ControlGroup','MemorySwapMax']
    for name,previous in census['owners'].items():
        facts=props(name,keys)
        assert all(facts[k]==previous['systemd'][k] for k in keys) and facts['ActiveState']=='active'
        assert reserve.isdisjoint(mask(facts['AllowedCPUs'])),name
    for p in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            allowed=os.sched_getaffinity(int(p.name));assert len(allowed)==os.cpu_count() or reserve.isdisjoint(allowed) or not (p/'cmdline').read_bytes(),p
        except (FileNotFoundError,ProcessLookupError):continue
    fs=os.statvfs(device_path);free=min(fs.f_bavail*fs.f_frsize,c['available_disk_bytes'])
    assert free>max(floors),('installed disk floor',free,max(floors))
    mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    margins={'hard_ram':c['host_total_memory_bytes']-c['required_hard_memory_bytes']-needed-memory,
             'available_ram':min(mem,c['available_memory_bytes'])-c['required_remaining_memory_bytes']-needed-memory,
             'disk':free-c['required_disk_bytes']-disk,'disk_to_installed_floor':free-max(floors)}
    assert min(margins['hard_ram'],margins['available_ram'])>=0,margins
    if disk:assert c['fits'] and margins['disk']>=0,margins
    return dict(margins=margins,cpus=sorted(cpus),siblings=sorted(reserve-cpus),hard_compiler_ram_bytes=memory,
        installed_guard_floor=max(floors),native_full_ext4_growth_fits=c['fits'],additional_retained_or_live_ram_bytes=needed,
        charged_auxiliary_owners=extra,native_owners=sorted(census['owners']),guards=sorted(guards),incremental_ext4_payload_and_workspace_bytes=disk)
