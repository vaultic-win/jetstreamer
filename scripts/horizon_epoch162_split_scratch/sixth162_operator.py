"""Bind the sixth replay to the fifth producer's captured terminal, decoded Bank and retained private archive."""
import argparse
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from second_interval import bind,exact,need,reference,seal
from third_inputs import PRIVATE,RT,local_bootstrap,validate_previous,validate_source
from third_interval import successor_profile

OLD = RT/'epoch162-fifth-replay-20261128-v3'
OLD_OP = OLD/'operator-54-v3'
BASE = RT/'epoch162-sixth-replay-20261128-v1'
PKG = BASE/'operator-54-v2'
INTERFACE_FILE = BASE/'INTERFACE_54_v2.json'
SCOPE = dict(path=str(BASE/'SCOPE_54.json'),sha256='2a3e6a833a7548403cdf7ccc9775699ffda324734b885c21de3b1c9867fd9d63')
SCOPE_REVISION = 'a99f3d55c664443fae7b40434151dff299c94088'
DATA = BASE/'split-v1'
FIELD = 'current_private162_sixth_hourly'
KEY = 'sixth162'
ACCOUNT = 'sixth_162_accounting'
IID = 'd9549a048bdc4673947294053acf3826'
UNIT = 'horizon-qualify-162-sixth-replay-20261128-v1.service'
ALIAS = '/run/horizon-162-sixth-replay-v1'
INPUT = PRIVATE/'epoch162-sixth-input-20261128-v1'
SLOTS = (70_019_040,70_025_974)
PAIR = dict(path=str(INPUT/'CHECKPOINT_PAIR.json'),sha256='db2f75d1ad4255f5cc0b22dbd50bb1a7b975bff9de082f90cb2d211fd50fd746')
PRIOR = dict(path=str(OLD/'INTERFACE_54.json'),sha256='f19919608e702dac163656f5f47be4955118e93cd6a7baa52f3c77d405280cd9')
STATIC = dict(path=str(BASE/'static-proof-v1/NATIVE_GUARD_VALIDATED.json'),sha256='06dd6540652a8aa9b178bf96a8f41426eb32b5a6a040de61e185081c1d6940c4')
BUILD = 'cc2601a214d9f339cdd217381fe9802ee234621d'
NAMES = BASE/'checkpoints.txt'
NATIVE = dict(path=str(INPUT/'NATIVE_READ_COMPLETE.json'),sha256='49a27d2314615acd5d58a3e552f75864518a3d20d841eafb4165df64b880b1cb')
COVER = dict(path=str(INPUT/'ORIGINAL_SLOT_COVERAGE.json'),sha256='972fb7f8c21bb9f0bc7183b30fe2ea618ecbb0d02010c7c924b4317175a36533')
RESIDENT = dict(path=str(INPUT/'RESIDENT_ORIGINALS.json'),sha256='21d960c39e071aa111373247bc6c8eaacccf167d500719898a517ad8b3778af1')
ARM = dict(path=str(OLD/'fifth-exit-capture-v1/ARMED.json'),sha256='bad3f576549546651cffd9d3cd2f1fc5a0c91896240cf2fbac5b2883c75377c8')
SUCCESS = '7ad2d189f7e94e70a38c781354912448'


def move(value):
    return (value.replace(OLD.name,BASE.name)
            .replace('162-fifth-replay-20261128-v3','162-sixth-replay-20261128-v1')
            .replace('horizon-162-fifth-replay-v3','horizon-162-sixth-replay-v1')
            .replace('hold-162-fifth','hold-162-sixth'))


def source():
    repo = HERE.parents[1]
    command = ['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    paths=[str((HERE/n).relative_to(repo)) for n in ('sixth162_operator.py','second_interval.py','third_inputs.py','third_interval.py')]
    rev=subprocess.check_output([*command,'log','-1','--format=%H','HEAD','--',*paths],text=True).strip()
    subprocess.run([*command,'merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
    for path in paths:
        need(subprocess.check_output([*command,'show',rev+':'+path])==(repo/path).read_bytes(),'unpublished '+path)
    return rev


def predecessor():
    pair,info=bind(PAIR),bind(PRIOR)
    scope=bind(info['scope'])
    read=runpy.run_path(str(OLD_OP/'status162.py'))
    held,grant=bind(pair['fifth_held']),bind(pair['fifth_grant'])
    collection=reference(OLD/'fifth-exit-capture-v1/COLLECTION.json')
    outcome=bind(collection)
    final=bind(outcome['pid1_exit'])
    end=bind(outcome['custody'])
    native=final['properties']
    expected=bind(scope['terminal']['terminal_witness'])
    need(pair['previous_scope']==info['scope'] and pair['prior_native_bank']==scope['terminal']['terminal_witness']
         and final['armed']==ARM and final['actor']==held and final['bindings']['release']==pair['fifth_grant']
         and outcome['custody']==reference(OLD/'split-v1/TERMINAL.json') and end['held']==grant['held']==pair['fifth_held']
         and end['grant']==pair['fifth_grant'] and held['producer_invocation_id']==grant['iid']==pair['fifth_iid']==IID
         and native['Id']==info['unit']==held['producer_unit'] and native['InvocationID']==IID
         and (native['Result'],native['ExecMainStatus'],native['ExecMainCode'],native['ActiveState'])==('success','0','1','inactive')
         and outcome['private_checkpoint_matched'] and end['pid1']==read['native_end'](read['api'](),held)
         and scope['last_slot']==pair['first']-1==SLOTS[0] and scope['first_slot']==70_011_989 and
         end['complete_epoch'] is False and not end['canonical_writes'] and end['resource_credit_bytes']==0,
         'fifth issuer, native exit or custody differs from the predecessor')
    validate_previous(end,expected,SLOTS[0])
    image = PRIVATE/OLD.name/'mutable.ext4'
    st=image.lstat()
    need(image.resolve(strict=True)==image and str(image)==end['image_path'] and stat.S_ISREG(st.st_mode) and st.st_uid==0 and
         st.st_nlink==1 and not st.st_mode&0o222 and held['mounts']['image']==end['image']==[st.st_dev,st.st_ino,st.st_size]
         and end['archive']['typed_manifest']['worker_executable_sha256']==scope['capped_worker']['sha256'] and
         (end['archive']['typed_manifest']['output_slot_start'],end['archive']['typed_manifest']['output_slot_count'])==(70_011_989,7052)
         and not subprocess.check_output(['losetup','-j',str(image)]).strip() and not read['api']().CGROUP.exists(),
         'unsecured or undrained fifth private image')
    for unit in (read['api']().TIMER,read['api']().TIMER.replace('.timer','.service')):
        status=read['api']().manager(unit)
        need(status['ActiveState'] in ('inactive','failed') and not status['Job'],'fifth guard is still present')
    return pair,info,scope,expected,held,grant,collection,outcome['custody']


def inputs(pair,info,scope,initial):
    sources=bind(RESIDENT);coverage=bind(COVER)
    need(sources['scope']==info['scope'] and sources['node']==scope['node'] and sources['worker']==scope['capped_worker']
         and len(sources['originals'])==10 and coverage['range']==[SLOTS[0]+1,SLOTS[1]]
         and coverage['encoded_positions']==6400 and coverage['skip_positions']==534 and coverage['indexed_bytes']==2255439348,
         'different sixth original ranges')
    for row in sources['originals']:
        path=Path(row['source']);s=path.lstat()
        need(path.resolve(strict=True)==path and stat.S_ISREG(s.st_mode) and
             [s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns]==row['identity'],'changed resident original '+str(path))
    reads={k:reference(INPUT/(k.upper()+'_READ_COMPLETE.json')) for k in ('bootstrap','terminal')}
    names=[Path(pair[k]['name']).name for k in reads]
    terminal=reference(INPUT/'bank/TERMINAL_BANK_WITNESS.json')
    end=bind(terminal)
    for key,wi,slot,generation,size,name in zip(reads,(initial,end),SLOTS,(1634787217054710,1634787218491363),
                                               (1800139250,1797528105),names,strict=True):
        validate_source(pair[key],wi,slot,generation,size,name)
        read=bind(reads[key]);book=bind(read['booking']);pid1=read['pid1']
        need(read['source']==pair[key] and read['exit']==0 and book['fits'] and book['source_pair']==PAIR
             and book['exclusive_lock_through_exit'] and book['unit']==pid1['UNIT'] and pid1['_PID']=='1' and pid1['_UID']=='0'
             and pid1['MESSAGE_ID']==SUCCESS and min(book['margin'].values())>=0
             and (key!='terminal' or (end['invocation_id']==pid1['INVOCATION_ID'] and read['receipt']==terminal and
                  end['schema']=='horizon-162-sixth-independent-v156-bank-v1' and not end['payload_stored'] and end['version']=='1.2.0')),
             'different acquired '+key)
    snap,custody=local_bootstrap(pair['bootstrap'],initial,inputs=INPUT,slot=SLOTS[0],generation=1634787217054710,size=1800139250)
    need(custody==bind(reads['bootstrap'])['receipt'],'different bootstrap read result')
    proof=bind(STATIC);build=bind(NATIVE)
    need(proof['seal']==reference(BASE/'static-v1/deployment-seal-receipt.json') and
         bind(reference(BASE/'static-v1/SOURCE.json'))['source_commit']==BUILD and
         build['pid1']['MESSAGE_ID']==SUCCESS and bind(build['booking'])['fits'] and
         [(c['name'],c['exit']) for c in proof['cases']]==[('exact',0),('foreign-unit',1),('previous-unit',1),('other-root',1),('oversize',1),('low-floor',1)]
         and not proof['production_started'], 'different qualified sixth gate or guard')
    return names,reads,snap,custody,terminal,end,proof


def members(info,scope_ref,proof,witness):
    previous=bind(info['provider'])
    need(previous['destination']==str(OLD_OP) and info['provider']['sha256']=='c458ce416ff43d2f16d870592bab7de6ed9a4df6d899efd994fe90ac34b8f992','foreign fifth operator')
    out={}
    for m in previous['members']:
        name=m['name']
        if not name.endswith('.py'):
            continue
        src=OLD_OP/name
        need(reference(src)['sha256']==m['sha256'],'changed predecessor operator '+name)
        text=move(src.read_text()).replace('operator-54-v3',PKG.name)
        if name=='layout.py':
            text=exact(exact(text,info['scope']['sha256'],scope_ref['sha256']),info['guard']['sha256'],proof['guard']['sha256'])
        elif name=='terminal_bank.py':
            old=info['terminal']['terminal_witness']
            text=exact(exact(text,old['path'],witness['path']),old['sha256'],witness['sha256'])
            text=exact(text,'TARGET = 70019040','TARGET = 70025974')
        elif name=='close.py':
            text=exact(exact(text,'(70011989,7052)','(70019041,6934)'),'manifest["bootstrap"]["slot"] == 70011988','manifest["bootstrap"]["slot"] == 70019040')
            text=exact(exact(text,'manifest["terminal"]["slot"] == 70019040','manifest["terminal"]["slot"] == 70025974'),
                       'checkpoint slot=70019040 ','checkpoint slot=70025974 ')
            text=text.replace('fifth manifest','sixth manifest').replace('fifth interval','sixth interval')
        elif name=='status162.py':
            text=exact(text,'FIELD = "current_private162_fifth_third"','FIELD = "'+FIELD+'"')
            text=exact(text,'fifth162_third_provider.json','sixth162_provider.json')
            text=exact(text,'preceding = fleet.get("current_private162_fourth_hourly")','preceding = fleet.get("current_private162_fifth_third")')
            text=exact(text,'51a6bb9ffc6940d691d01dfce97aff7a',IID).replace('fourth 162 replay or custody changed','fifth 162 replay or custody changed')
        elif name=='launch.py':
            text=text.replace('fifth162_third_',KEY+'_').replace('fifth_162_third_accounting',ACCOUNT).replace('fifth_162_predecessor','sixth_162_predecessor')
            text=text.replace('different fourth interval custody','different fifth interval custody')
        elif name=='fifth162_gate_census.py':
            text=text.replace('fifth162_third_price.py','sixth162_price.py')
        elif name!='held162_outcome.py':
            raise ValueError('unrecognized predecessor operator '+name)
        compile(text,name,'exec')
        out[name]=text.encode()
    return out


def prepare():
    rev=source()
    p,info,old,initial,held,grant,collector,custody5=predecessor()
    names,reads,snap,custody,terminal,end,proof=inputs(p,info,old,initial)
    api=runpy.run_path(str(OLD_OP/'layout.py'))
    save=api['save']
    nr=save(NAMES,('\n'.join(names)+'\n').encode(),0o444)
    rows=successor_profile(old,names,snap,proof,SLOTS,OLD,BASE,ALIAS,NAMES,'hold-162-sixth',move)
    retain=('node','capped_worker','producer_ram','guard_ram','producer_cpu_micros','guard_cpu_micros','tmpfs_bytes',
            'control_bytes','mutable_image_bytes','unreleased_predecessor','postguard_predecessor','failed_fifth_terminal','closed_retry','kernel_qualification')
    sc=dict({k:old[k] for k in retain},schema='horizon-private-162-sixth-native-contract-v1',source_commit=SCOPE_REVISION,native_source=BUILD,
            first_slot=p['first'],last_slot=p['last'],position_count=p['positions'],profile=rows,previous=custody5,
            previous_interface=PRIOR,previous_held=p['fifth_held'],previous_grant=p['fifth_grant'],previous_lease=reference(OLD/'split-v1/LEASE.json'),
            previous_collection=collector,checkpoint_names=nr,input_pair=PAIR,original_slot_coverage=COVER,original_inodes=RESIDENT,
            input_verifications=list(reads.values()),gate_deployment=proof['seal'],guard_deployment=proof['seal'],native_guard_validation=STATIC,
            first_hourly_gate=proof['hold'],first_hourly_guard=proof['guard'],
            bootstrap=dict(verified_local_custody=custody,witness=p['prior_native_bank'],bank_hash=initial['bank']['bank_hash'],
                           account_hash=initial['accounts_hash'],archive_sha256=initial['raw_archive_readback']['sha256'],generation=1634787217054710),
            terminal=dict(terminal_witness=terminal,bank_hash=end['bank']['bank_hash'],accounts_hash=end['accounts_hash'],generation=1634787218491363),
            canonical_publication_authorized=False)
    need(grant['profile']==bind(sc['previous_lease'])['profile']==api['profile'](36),'unpaid sixth profile')
    need(sc==bind(SCOPE),'sixth scope bytes or projections changed')
    sr=SCOPE
    stage=BASE/'sixth-operator-source-v2';stage.mkdir(mode=0o700,exist_ok=True)
    entries={}
    for name,body in members(info,sr,proof,terminal).items():
        save(stage/name,body)
        entries[name]=(stage/name,0o444)
    origin=stage/'ORIGIN.json'
    save(origin,dict(revision=rev,previous=info['provider'],previous_collection=collector,scope=sr,verified_static=STATIC))
    entries[origin.name]=(origin,0o444)
    deployed=seal(entries,PKG,save,plan_root=BASE)
    layout=runpy.run_path(str(PKG/'layout.py'))
    need(layout['scope']()==sc and layout['sources']()==rows['readonly_projections'] and layout['profile'](36)==grant['profile'],
         'different sealed sixth projection')
    terminal_reader=runpy.run_path(str(PKG/'terminal_bank.py'))
    observer=runpy.run_path(str(PKG/'status162.py'))
    guard=bind(proof['cases'][0]['plan'])
    need(layout['UNIT']==terminal_reader['UNIT']==observer['api']().UNIT==UNIT
         and guard==layout['guard_plan'](guard['invocation_id'],guard['minimum_free_bytes'])
         and layout['TIMER']==UNIT.replace('qualify-','guard-').replace('.service','.timer')
         and layout['GROUP']=='/system.slice/'+UNIT and layout['CGROUP']==Path('/sys/fs/cgroup/system.slice')/UNIT
         and layout['PKG']==observer['PKG']==PKG and observer['FIELD']==FIELD and terminal_reader['TARGET']==SLOTS[1]
         and terminal_reader['WITNESS']==Path(terminal['path']), 'unmatched sixth producer, guard, census or terminal source')
    return save(INTERFACE_FILE,dict(operator_revision=rev,provider=deployed,scope=sr,reader=reference(PKG/'status162.py'),unit=UNIT,field=FIELD,
            first_slot=p['first'],last_slot=p['last'],previous=custody5,previous_interface=PRIOR,previous_held=p['fifth_held'],
            previous_grant=p['fifth_grant'],previous_lease=sc['previous_lease'],previous_collection=collector,
            kernel_qualification=sc['kernel_qualification'],gate=proof['hold'],guard=proof['guard'],guard_validation=STATIC,
            bootstrap=sc['bootstrap'],terminal=sc['terminal']),0o400)


if __name__=='__main__':
    import json
    print(json.dumps(prepare()),flush=True)
