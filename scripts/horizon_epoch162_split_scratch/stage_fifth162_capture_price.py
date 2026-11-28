"""Qualify or issue the next full-roster price for the already running fifth recorder."""
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
UTIL = HERE.parent/'horizon_epoch170_checkpoint_suffix'
sys.path[:0] = [str(HERE),str(UTIL),str(HERE.parent/'horizon_epoch143_bounded_entry_20261126_v1/writer')]
import fifth162_capture_account as account
from following_prepare import need,read,reference,save,seal,git
from stage_adjacent_hourly170 import persist_members
from qualify_adjacent_hourly170 import overlay
from derive143_bootstrap_retry import read_package

ROOT = account.RT/'epoch162-first-hourly-completion-20261127-v2'
OLD, NEW = ROOT/'issued-price-v60',ROOT/'issued-price-v61'
PARENT = dict(path=str(OLD/'deployment-seal-receipt.json'),sha256='77bfc5a3384f140c1353ba1a35bac2032fcf5f205b13ceb9af94ee06a42e75f4')
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
NAME = 'fifth162_capture_account.py'
OUT = account.F/'capture-price-v61'
PRIOR169 = account.RT/'epoch169-from-73272879-20261128-v1'
M = 1<<20


def changed(files,name,old,new):
    raw,mode = files[name]
    need(raw.count(old.encode())==1,'unexpected anchor '+name)
    files[name] = raw.replace(old.encode(),new.encode()),mode


def revision():
    names = [str(p.relative_to(REPO)) for p in (HERE/NAME,Path(__file__).resolve())]
    rev = git(REPO,'log','-1','--format=%H','HEAD','--',*names).decode().strip()
    git(REPO,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for n in names:
        need(git(REPO,'show',rev+':'+n)==(REPO/n).read_bytes(),'unpublished census source '+n)
    return rev


def make(stage,rev):
    need(reference(OLD/'deployment-seal-receipt.json')==PARENT,'other parent price')
    files = read_package(OLD,PARENT['sha256'])
    need(len(files)==79 and NAME not in files,'unrecognized parent membership')
    files = {n:(v.replace(bytes(OLD),bytes(NEW)) if n.endswith('.py') else v,m) for n,(v,m) in files.items() if n!='SHA256SUMS'}
    files[NAME] = (HERE/NAME).read_bytes(),0o444
    load = 'runpy.run_path(str(Path(__file__).with_name("'+NAME+'")))'
    changed(files,'verification157.py','    for name in sorted(groups):','    capture = None\n    for name in sorted(groups):')
    changed(files,'verification157.py','        elif SCAN.fullmatch(name):',
            '        elif name == '+repr(account.UNIT)+':\n            capture = '+load+'["audit"](core,name)\n        elif SCAN.fullmatch(name):')
    changed(files,'verification157.py','return dict(private167=private167,controls167=controls,','return dict(fifth162_capture=capture,private167=private167,controls167=controls,')
    changed(files,'capacity.py',"'fourth143_account.py','fourth143_guard.py'","'fourth143_account.py','fourth143_guard.py','"+NAME+"'")
    line="return fourth['reserve'](whole,base['native']['raw']['fourth_hourly_143_owner'],fourth['native'](),prospective=fourth143)"
    changed(files,'capacity.py',line,line.replace('return ','whole = ')+'\n    return '+load+'["charge"](whole,audits["fifth162_capture"])')
    hist = json.loads(files['SOURCE.json'][0])
    need(hist['fourth_hourly143_contract'] and hist['checkpoint169_73272879_interface'],'incomplete parent scope')
    hist.update(revision=rev,prior_shared_price=PARENT,fifth162_exit_recorder=account.BOUND,fifth162_exit_booking=account.BOOK)
    files['SOURCE.json'] = (json.dumps(hist,sort_keys=True,indent=2)+'\n').encode(),0o444
    values={n:[hashlib.sha256(v).hexdigest(),format(m,'o')] for n,(v,m) in files.items()}
    entries=persist_members(stage,files,OLD)
    sealed=seal(NEW,entries,stage/'PLAN.json')
    after={r['name']:[r['sha256'],format(int(r['mode'],8),'o')] for r in read(sealed)['members']}
    need(after==values,'sealed capture price differs from derived members')
    return sealed,values


def active():
    parents = sorted(int(p.name.split('-v')[-1]) for p in ROOT.glob('issued-price-v*') if p.name.split('-v')[-1].isdigit() and (p/'deployment-seal-receipt.json').exists())
    need(parents[-1]==60,'shared price advanced')
    latest=max(account.RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    return reference(latest)


def fixture(rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'isolated price rehearsal required')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    need((group/'memory.max').read_text().strip()==str(384*M) and (group/'memory.swap.max').read_text().strip()=='0'
         and (group/'cpu.max').read_text().split()==['25000','100000'],'unbounded price fixture')
    scratch=Path('/tmp')
    opts=subprocess.check_output(['findmnt','-n','-o','FSTYPE,OPTIONS','-T',scratch],text=True).split()
    fs=os.statvfs(scratch)
    need(opts[0]=='tmpfs' and 'noswap' in opts[1].split(',') and fs.f_blocks*fs.f_frsize<=48*M,'unpriced overlay')
    head=active()
    paid=read(account.BOOK)
    prior=read(paid['roster'])
    mib = 1<<20
    v=os.statvfs('/home/sol')
    mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    need(paid['fits'] and prior['package']==PARENT and (time.time()-prior['recorded_unix_seconds'])<1800
         and min(paid['margin']['ram'],mem-prior['required_ram']-paid['charged']['ram'])>=432*mib
         and paid['margin']['cpu']>=250_000 and min(paid['margin']['home'],v.f_bavail*v.f_frsize-prior['required_home'])>=2*mib,
         'qualification exceeds recent booked margins')
    overlay(scratch,ROOT)
    receipt,values=make(scratch/'source',rev)
    # Exercise the exact ordinary preview that failed for the root launcher with private writes to its preview directory.
    need(PRIOR169.stat().st_dev==Path('/home/sol').stat().st_dev, '169 fixture must price the production HOME filesystem')
    source=HERE.parent/'horizon_epoch169_hourly_retry'
    sys.path.insert(0,str(source))
    import checkpoint169_turnover as launch
    import following169_registration as reg
    contract=reg.Contract('97968706fcc5b48f9baf48ea879c4bb7da5d11e76acb0976abe5f7c8c9e29a22','3e6a829150d956e4628269a29885c4dfb62aeb4be4bc9e13ec7158c1c26b59eb')
    current=launch.shared.current()
    need(current[0]==61 and current[2]==receipt,'ordinary 169 selector did not select the candidate')
    rev169=launch.revision(retry=False,third=False,following=True)
    spec=launch.enrollment(contract,current,rev169)
    op=runpy.run_path(str(contract.route.pkg/'launch.py'))
    ref=save(OUT/('CHECKPOINT169_PREVIEW_'+str(time.time_ns())+'.json'),dict(spec,preview=True))
    q=runpy.run_path(spec['capacity']['path'])['quote']('prestart',None,op['l'].profile(44),ref)
    whole=q['whole_roster']
    rec=whole['fifth162_exit_recorder']
    need(q['current_free_home']>(1<<40) and whole['package']==receipt and whole['fleet']==head and whole['writer']==current[4] and
         rec['armed']==account.ARM and rec['booking']==account.BOOK and rec['ram']==account.RAM and rec['cpu']==account.CPU
         and rec['home']==account.HOME and rec['remaining_donor_cpu_micros']+account.CPU==rec['previous_donor_cpu_micros']
         and whole['third143_exit_recorder']['remaining_donor_cpu_micros']==rec['remaining_donor_cpu_micros']
         and whole['required_ram']+whole['ram_margin']<=whole['available_ram'] and whole['required_home']+whole['home_margin']<=whole['available_home']
         and (q['fits']==(q['home_margin']>=0 and q['ram_margin']>=0)) and q['unit']==op['l'].UNIT and 'fourth_hourly_143_owner' in whole['base_169']['native']['raw'],
         '169 prestart missed enrolled capture or another existing booking')
    need(whole['ram_margin']>=432*M and whole['home_margin']>=2*M and rec['remaining_donor_cpu_micros']>=250_000,
         'live candidate cannot cover the small fixture')
    for change in ('duplicate','foreign'):
        try:
            if change=='duplicate':
                account.charge(copy.deepcopy(whole),account.state())
            else:
                account.audit(type('Core',(),dict(need=staticmethod(need))),'other.service')
        except ValueError as e:
            need(str(e) in ('fifth recorder changed across roster','foreign fifth recorder audit unit'),'unexpected negative')
        else:
            raise ValueError('accepted '+change)
    return save(OUT/('QUALIFIED_'+str(time.time_ns())+'.json'),dict(source=rev,parent=PARENT,fixture=receipt,members=values,
                recorder=rec,full_price=whole['package'],writer=current[4],fleet=head,prestart169={k:q[k] for k in ('unit','fits','home_margin','ram_margin')},
                fixture_ram=384*M,fixture_tmpfs=48*M,fixture_cpu=250000,fixture_home=2*M,
                negatives=['foreign audit member','duplicate charge'],producer_started=False,writer_mutated=False))


def issue(rev,path,digest):
    active()
    proof=dict(path=path,sha256=digest)
    need(Path(path).parent==OUT and Path(path).name.startswith('QUALIFIED_'),'foreign QA receipt')
    qa=read(proof)
    need(qa['source']==rev and qa['parent']==PARENT and qa['recorder']['booking']==account.BOOK and qa['recorder']['armed']==account.ARM
         and len(qa['negatives'])==2 and not qa['producer_started'] and not qa['writer_mutated'],'unqualified capture price')
    account.state()
    receipt,values=make(OUT/('production-'+rev),rev)
    need(qa['members']==values,'production bytes differ from QA')
    return receipt


if __name__=='__main__':
    os.umask(0o077)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        rev=revision()
        OUT.mkdir(mode=0o700,exist_ok=True)
        if sys.argv[1:]==['qualify']:
            result=fixture(rev)
        elif len(sys.argv)==4 and sys.argv[1]=='issue':
            result=issue(rev,*sys.argv[2:])
        else:
            raise ValueError('qualify | issue PATH SHA256')
    print(json.dumps(result),flush=True)
