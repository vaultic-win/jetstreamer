"""Qualify and issue the guarded 143 allocation used by the current 162 and 169 retry quotes."""

import argparse
import copy
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO/'scripts/horizon_epoch162_split_scratch'),
                str(REPO/'scripts/horizon_epoch169_hourly_retry'), str(REPO/'scripts/horizon_epoch170_checkpoint_suffix')]
import fifth162_turnover as shared
from derive143_bootstrap_retry import change, read_package
from following_prepare import git, need, read, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from qualify_adjacent_hourly170 import overlay

ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
EVIDENCE = ROOT/'epoch162-fifth-replay-20261128-v2'
ORIGINAL = ROOT/'epoch162-first-hourly-completion-20261127-v2/issued-price-v53'
ORIGINAL_SEAL = dict(path=str(ORIGINAL/'deployment-seal-receipt.json'), sha256='149cc11ab1c911f602d6ffaf6c8cc531a76455938ea0904124f0b8868a8e92b7')
ROUTES = [('fifth162_retry_price.py','fifth162_retry'), ('checkpoint169_73265924_retry_price.py','checkpoint169_73265924_retry')]


def revision(published):
    rev = git(REPO,'rev-parse','HEAD').decode().strip()
    if published:
        git(REPO,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for path in (Path(__file__).resolve(),HERE/'live143_reservation.py'):
        need(git(REPO,'show',rev+':'+str(path.relative_to(REPO))) == path.read_bytes(), 'unpublished price source')
    return rev


def derive(rev, parent, target, prior):
    inherited = read_package(parent, prior['sha256'])
    files = {n:(body.replace(bytes(parent),bytes(target)) if n.endswith('.py') else body, mode)
             for n,(body,mode) in inherited.items() if n != 'SHA256SUMS'}

    def edit(name, old, new):
        body, mode = files[name]
        files[name] = change(body.decode(),old,new).encode(), mode

    name = 'capacity.py'
    edit(name,'checkpoint169_73265924_retry=False, third143=False):',
              'checkpoint169_73265924_retry=False, third143=False, active143_for_retry=False):')
    line = '    peer, layout, proof, donor, base, row, fleet, own = common(None,read_only=True,prep143=prep143)'
    edit(name,line,'''    reservation = runpy.run_path(str(STOPPED.parent / 'third143_account.py'))
    initial143 = reservation['sample_live_reservation']() if active143_for_retry else None
'''+line)
    edit(name,"['protect'](core, custody, dormant)", "['protect'](core, custody, dormant, reservation, initial143)")
    edit(name,"    allocated = third['reserve'](final,fresh,prospective=third143)",
              """    last143 = reservation['sample_live_reservation']() if initial143 else None
    allocated = third['reserve'](final,fresh,prospective=third143, last143=last143)""")
    edit('idle143_compute_return.py',"    allowed = third['UNITS'] if active else set()",
         '''    allowed = set(third['UNITS']) if active else set()
    recorder = third['recorder_status'](current)
    if recorder['active']:
        allowed.add(recorder['unit'])''')
    anchor = "    return runpy.run_path(str(STOPPED.parent/'fifth162_runways.py'))['complete'](allocated)"
    edit('capacity.py',anchor,"    third['charge_recorder'](allocated, third['recorder_status'](fresh))\n"+anchor)
    name = 'price143_floor_retry.py'
    edit(name,'def protect(core, quote, dormant=None):','def protect(core, quote, dormant=None, reservation=None, initial143=None):')
    line = '    required = max(quote["required_home"], floor + remaining)'
    edit(name,line,'''    if initial143:
        live = reservation['live_runway'](quote, dormant, remaining, initial143)
        quote['live143_retry_reservation'] = live
        remaining = (60 << 30) - live['early_occupied']
        floor = max(floor, live['floor'])
'''+line)
    name = 'third143_account.py'
    edit(name,'import runpy\n','import runpy\nimport os\n')
    edit(name,'*, prospective=False, measured=None):','*, prospective=False, measured=None, last143=None):')
    edit(name,"    need(prior_runway == 64 * GIB - dormant,",'''    evidence = whole.get('live143_retry_reservation')
    if evidence:
        prior_runway = evidence['prior_runway']
    need(prior_runway == 64 * GIB - dormant,''')
    line = "    need(0 < occupied < TREE, 'third 143 tree exceeds the paid cap')"
    edit(name,line,'''    resident = 0
    if evidence:
        occupied, resident = bracket_live_reservation(whole, owner, evidence, last143)
        evidence.update(last=last143, occupied=occupied, resident=resident, nonresident_producer_cap=40*GIB-resident)
'''+line)
    edit(name,"    whole['required_ram'] += REBOOK_RAM","    whole['required_ram'] += REBOOK_RAM - resident")
    body, mode = files[name]
    files[name] = body + b'\n\n' + (HERE/'live143_reservation.py').read_bytes(), mode
    name = 'fifth162_runways.py'
    line = "    need(0 <= original <= 64*G and original+dormant == raw['guarded_hourly_remaining'], 'changed original 143 reservation')"
    edit(name,line,'''    evidence = whole.get('live143_retry_reservation')
    prior = evidence['prior_runway'] if evidence else original
    need(0 <= prior <= 64*G and prior+dormant == raw['guarded_hourly_remaining'], 'changed original 143 reservation')
    if evidence:
        original = 60*G - evidence['occupied']
        need(original == whole['third_hourly_143_accounting']['remaining_runway'], 'changed live 143 reservation')''')
    for name, route in ROUTES:
        key = route+'=phase=="prestart")'
        edit(name,key,route+'=phase=="prestart",active143_for_retry=True)')
    history=json.loads(files['SOURCE.json'][0])
    history.update(revision=rev, prior_shared_price=prior, live143_retry_source=rev)
    files['SOURCE.json']= (json.dumps(history,indent=2)+'\n').encode(),0o444
    return files


def make(directory, rev, parent, target, prior):
    files=derive(rev,parent,target,prior)
    members=persist_members(directory/'members',files,parent)
    result=seal(target,members,directory/'PLAN.json')
    expected={n:[sha256(body).hexdigest(),format(mode,'04o')] for n,(body,mode) in files.items()}
    need(shared.signature(result)==expected,'issued files differ from derived source')
    return result,expected


def check_projection(whole, path, route):
    recorder=whole['third143_exit_recorder']
    need(recorder['memory']==48<<20 and recorder['home']==1<<20 and recorder['cpu']==50_000
         and recorder['remaining_donor_cpu_micros']==2_050_000, 'recorder allocation missing from full roster')
    live=whole['live143_retry_reservation']
    row=whole['third_hourly_143_accounting']
    floor=whole['fifth162_simultaneous_runways']
    raw=whole['base_169']['native']['raw']
    need(live['early_occupied']+whole['epoch143_remaining_replay_home']==60<<30
         and live['prior_runway']+live['retained_bytes']==raw['guarded_hourly_remaining']==64<<30
         and row['remaining_runway']==floor['epoch143']==(60<<30)-live['occupied']
         and floor['minimum_floor']>=max(live['floor'],*whole['observed_sibling_guard_floors'])
         and 0<=live['resident']<=min(live['first']['resident'],live['last']['resident'],36<<30)
         and row['owner']['iid']==live['last']['owner']['iid'] and row['resource_credit_bytes']==0
         and whole['required_ram']+whole['ram_margin']==whole['available_ram']
         and whole['available_home']-whole['required_home']>=whole['home_margin'],
         'incomplete independent 143, sibling or whole-roster reservation')
    # The terminal 169 booking retains its output. The joint guard floor also
    # applies when a 162 or 169 producer is prospective, held or running.
    sharing = ('fifth_162_retry_accounting','checkpoint_169_73265924_retry_accounting')
    if any(whole[key]['charged'] and whole[key]['phase']!='terminal' for key in sharing):
        need(whole['available_home']-floor['minimum_floor']-floor['total']>=whole['home_margin'],
             'simultaneous growth is missing from the admission margin')
    model=runpy.run_path(str(path))
    kwargs=(model['MEASURED'],) if route=='fifth162_retry' else ()
    def price(ram,disk):
        return model['geometry'](whole,'prestart',None,disk,ram,*kwargs)
    field = 'fifth_162_retry_accounting' if route == 'fifth162_retry' else 'checkpoint_169_73265924_retry_accounting'
    booking = whole[field]
    if booking['phase']=='terminal':
        need(booking['owner'] and booking['charged'] and booking['additional_home']>=booking['maximum_output']
             and not booking.get('resident_bytes',booking.get('resident_credit',0)), 'closed retry lost custody')
        actual=dict(phase='terminal',invocation=booking['owner']['invocation_id'])
    elif booking['owner']:
        occupant = booking['owner']
        need(booking['phase'] in ('worker','bootstrap') and booking['charged'] and booking['writer_enrolled']
             and booking['observed_floor'] > 0 and booking['observed_floor'] <= floor['minimum_floor'],
             'foreign or incomplete existing retry booking')
        grant=read(occupant['release'])
        need(grant['iid']==occupant['invocation_id'] and read(grant['postguard'])['fits'], 'occupant has no paid release')
        actual=dict(phase=booking['phase'], invocation=grant['iid'], guard_floor=booking['observed_floor'])
    else:
        actual=price(whole['available_ram'],whole['available_home'])
        need(not price(whole['required_ram']-1,whole['available_home'])['fits']
             and not price(whole['available_ram'],floor['minimum_floor']+floor['total']-1)['fits'],
             'unfunded RAM or installed sibling floor passed')
    code=runpy.run_path(str(path.with_name('third143_account.py')))
    def refused(call):
        try:
            call()
        except ValueError:
            return
        raise ValueError('accepted a changed 143 reservation')
    changed=copy.deepcopy(live)
    changed['last']['owner']['iid']='0'*32
    refused(lambda:code['bracket_live_reservation'](whole,row['owner'],live,changed['last']))
    changed=copy.deepcopy(whole)
    changed['base_169']['native']['raw']['hourly_ram_resident']=1
    refused(lambda:code['bracket_live_reservation'](changed,row['owner'],live,live['last']))
    changed=copy.deepcopy(whole)
    changed['closed_143']['original_second_success']=None
    refused(lambda:code['live_runway'](changed,whole['epoch143_dormant_tree'],live['prior_runway'],live['first']))
    return dict(price=actual, current=live, retained=whole['closed_143'], runways=floor, fleet=whole['fleet'],
                writer=whole['writer'], gross_required_ram=whole['required_ram']+live['resident'])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('qualify','issue'))
    cli.add_argument('--proof',nargs=2)
    cli.add_argument('--parents',nargs=2,required=True,metavar=('PRICE_SHA','ACTIVE_WRITER_SHA'))
    args=cli.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0 and __debug__, 'root qualification context required')
    rev=revision(args.mode=='issue')
    with shared.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state=shared.current()
        number,parent,prior,_,writer,_,ready=state
        target=parent.with_name(f'issued-price-v{number+1}')
        need(args.parents==[prior['sha256'],writer['sha256']] and parent.parent==ORIGINAL.parent,
             'price or writer advanced before the requested operation')
        ancestor=prior
        while ancestor!=ORIGINAL_SEAL:
            current=Path(ancestor['path']).parent
            need(current.parent==ORIGINAL.parent and current.name.startswith('issued-price-v')
                 and int(current.name.removeprefix('issued-price-v'))>53
                 and frozen(current/'deployment-seal-receipt.json')==ancestor, 'unrecognized shared price lineage')
            ledger=read(frozen(current/'SOURCE.json'))
            predecessor=ledger['prior_shared_price']
            need(Path(predecessor['path']).parent==current.with_name('issued-price-v'+str(int(current.name.removeprefix('issued-price-v'))-1)),
                 'discontinuous price ancestry')
            ancestor=predecessor
        original=read(frozen(ORIGINAL/'SOURCE.json'))
        current=read(frozen(parent/'SOURCE.json'))
        for field in ('fifth162_retry_interface','checkpoint169_73265924_retry_interface'):
            need(current[field]==ready[field]==original[field], 'wrong shared retry '+field)
        if args.mode=='issue':
            path,sha=args.proof
            proof=frozen(Path(path))
            need(proof==dict(path=path,sha256=sha) and Path(path).parent==EVIDENCE and Path(path).name.startswith('LIVE143_RETRY_QUALIFIED_'),'unknown qualification')
            result=read(proof)
            need(result['revision']==rev and result['parent']==prior and result['writer']==writer and result['private_mount']
                 and set(result['candidates'])=={row[1] for row in ROUTES},'wrong qualification lineage')
            directory=EVIDENCE/('live143-price-'+rev)
            directory.mkdir(mode=0o700,exist_ok=True)
            need(result['members']=={n:[sha256(b).hexdigest(),format(m,'04o')] for n,(b,m) in derive(rev,parent,target,prior).items()},
                 'fixture and production would issue different files')
            pin,_=make(directory,rev,parent,target,prior)
            print(json.dumps(pin),flush=True)
            return
        need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'), 'qualification needs a private mount namespace')
        group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
        limit=(group/'memory.max').read_text().strip()
        need(limit.isdecimal() and 0<int(limit)<=512<<20 and (group/'memory.swap.max').read_text().strip()=='0',
             'bound the qualification under the unused retry reservation')
        # The parent rejects the newly armed recorder. Its sealed start booked both
        # the recorder and the idle 162 loan. Use that loan only for private fixture
        # staging, then run a fresh full candidate census before the two lane tests.
        evidence = read(dict(path=str(ROOT/'epoch143-third-hourly-20261128-v1/guard-retry-v2/terminal-capture-v1/CAPTURE_PRICE_1795894323696444605.json'),
                             sha256='29d8110689af1dbe2254c3f9a744644e87f38b794801404dcd0f6da5c1396682'))
        before=evidence['whole_roster']
        unit='horizon-qualify-162-fifth-replay-20261128-v2.service'
        status=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState,MainPID,ControlGroup,Job'],text=True)
        props=dict(line.split('=',1) for line in status.splitlines())
        memory=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))
        need(evidence['fits'] and evidence['provider']==prior and before['writer']==writer
             and before['base_169']['native']['fourth162_effective_cap']['selected']
             and before['fifth_162_retry_accounting']['owner'] is None
             and props==dict(ActiveState='inactive',MainPID='0',ControlGroup='',Job='')
             and not os.path.lexists(EVIDENCE/'SPLIT162_ENROLLMENT.json')
             and memory >= before['required_ram']-(54<<30)+int(limit)+evidence['additional_memory_bytes'],
             '162 staging loan is occupied or underfunded')
        subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=64M,noswap,mode=0700','tmpfs','/tmp'],check=True)
        # All fixture mounts die with this private namespace.
        scratch=Path('/tmp')
        overlay(scratch,parent.parent)
        pin, members=make(scratch,rev,parent,target,prior)
        standby=runpy.run_path(str(target/'capacity.py'))
        baseline=standby['whole_roster']()
        idle={}
        for route, field in (('fifth162_retry','fifth_162_retry_accounting'),
                             ('checkpoint169_73265924_retry','checkpoint_169_73265924_retry_accounting')):
            row=baseline[field]
            idle[route]=row['phase']=='precharged' and not row['owner'] and not row['enrollment']
        # The qualification shares an idle replay reservation under the production admission lock.
        donor=baseline['base_169']['native']
        caps=[donor[key]['producer_max'] for route,key in
              [('fifth162_retry','fourth162_effective_cap'),('checkpoint169_73265924_retry','adjacent_169_effective_cap')]
              if idle[route] and donor[key]['selected']]
        need(caps and baseline['available_ram'] >= baseline['required_ram']-min(caps)+int(limit)+(64<<20)
             and baseline['home_margin'] >= 2<<20 and baseline['writer']==writer, 'fixture loan is occupied or underfunded')
        candidates={}
        for name,route in ROUTES:
            whole=standby['complete_roster'](False,active143_for_retry=True,**{route:idle[route]})
            need(whole['package']==pin and whole['writer']==writer,'another qualification roster')
            candidates[route]=check_projection(whole,target/name,route)
        proof=dict(revision=rev,parent=prior,writer=writer,fixture=pin,members=members,candidates=candidates,private_mount=True)
        print(json.dumps(save(EVIDENCE/f'LIVE143_RETRY_QUALIFIED_{time.time_ns()}.json',proof)),flush=True)


if __name__=='__main__':
    main()
