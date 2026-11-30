"""Record the fourth held epoch 170 exit and bind its successor to the qualified physical guard."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import control_live169_retry170 as lifecycle
import fourth_retry73794079_packages as previous
from after_ram170_drain import CGROUP, LOCK, properties
from following_prepare import ROOT, need, read, reference, save
from physical170_guard_build import BASE, FOURTH, IID, OUT, PREVIOUS, RECIPE

CONTROL = BASE/'retry-v5'
OWNER = dict(path=str(FOURTH/'SUCCESSOR_ACTOR.json'),sha256='552d62849b80ebb064ab2d1732d027dbcd40bd7432eb8be2760404ed62b73e69')
START = dict(path=str(FOURTH/'SUCCESSOR_START_INTENT.json'),sha256='e8d0cf118caadf27ac1d79aed8eeca47ce491d1cc628503390745ce2add0b489')
CLOSE = FOURTH/f'ROOT_UNARMED_DRAIN_{IID}.json'


def qualified_guard():
    guard=OUT/'tools-v1'
    package=reference(guard/'deployment-seal-receipt.json')
    contents=read(package)
    need(contents['destination']==str(guard), 'foreign physical guard package')
    rows={r['name']:r for r in contents['members']}
    for name in ('guard','COMPLETE.json','BUILD.json','SCOPE_TESTS.json'):
        p=guard/name
        st=p.lstat()
        need(p.resolve(strict=True)==p and st.st_uid==0 and st.st_nlink==1 and not st.st_mode & 0o222
             and st.st_size==rows[name]['bytes'] and reference(p)['sha256']==rows[name]['sha256'], 'different physical guard '+name)
    build=read(reference(guard/'BUILD.json'))
    qa=read(reference(guard/'SCOPE_TESTS.json'))
    end=read(reference(guard/'COMPLETE.json'))
    need(end['tests']['sha256']==rows['SCOPE_TESTS.json']['sha256']
         and end['build']['sha256']==qa['build']['sha256']==rows['BUILD.json']['sha256']
         and qa['previous']==PREVIOUS and build['previous_recipe']==RECIPE
         and build['guard']['sha256']==rows['guard']['sha256'] and build['invocation']==end['native_exit']['INVOCATION_ID']
         and {r['name']:r['exit'] for r in qa['cases']}==
         {'exact':0,'missing-inventory':1,'wrong-digest':1,'other-root':1,'wrong-cap':1,'wrong-floor':1},
         'different physical guard qualification')
    return dict(guard_seal=package,guard_sha=rows['guard']['sha256'],physical_guard_qualification=reference(guard/'SCOPE_TESTS.json'))


def close():
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if CLOSE.exists():
            pin=reference(CLOSE); doc=read(pin)
            need(doc['owner']==OWNER and doc['scope']==previous.SCOPE and doc['refused_plan']==PREVIOUS
                 and doc['start']==START and doc['prior_drain']==previous.fourth.DRAIN
                 and doc['native_terminal']['INVOCATION_ID']==IID and doc['guard_never_armed'], 'different fourth closure')
            return pin
        scope=read(previous.SCOPE)
        fleet=reference(max(ROOT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns))
        events,terminal,log=lifecycle.expired_owner(previous.SCOPE,OWNER,fleet)
        actor,intent,plan=map(read,(OWNER,START,PREVIOUS))
        price,=FOURTH.glob('HELD_PRICE_*.json')
        fit=read(reference(price))
        need(actor['interface']==intent['interface']==previous.SCOPE and intent['prior_drain']==previous.fourth.DRAIN
             and scope['plan_path']==PREVIOUS['path'] and plan['invocation_id']==IID==actor['producer_invocation_id']
             and fit['fits'] and fit['retained170_booking']==OWNER and plan['minimum_free_bytes']==fit['selected_guard_floor']
             and read(intent['price'])['fits'], 'different fourth booking or plan')
        units=[properties(scope[key],'Id,ActiveState,SubState,Job,Result,InvocationID,MainPID,ControlPID,ControlGroup')
               for key in ('expected_producer_unit','expected_guard_unit','expected_guard_timer')]
        need(units[0]['InvocationID']==IID and units[0]['ActiveState']=='failed'
             and all(not row['Job'] and not row.get('ControlGroup') and row.get('MainPID','0')==row.get('ControlPID','0')=='0' for row in units)
             and all(row['ActiveState']=='inactive' and not row['InvocationID'] for row in units[1:])
             and not any((CGROUP/row['Id']).exists() for row in units[:2])
             and not any(FOURTH.glob('POST_GUARD_PRICE_*.json')) and not any((Path(scope['run'])/'ledger').glob('epoch-170*.jet*')),
             'fourth attempt has a native owner, release or output')
        receipts=Path(scope['guard_receipts'])
        need(not (receipts/'stop-intent.json').exists() and all(json.loads(p.read_bytes()).get('producer_invocation_id')!=IID
             for p in receipts.glob('sample-*.json')), 'fourth guard ran')
        guard=Path(scope['guard_seal']['path']).with_name('guard')
        need(reference(guard)['sha256']==scope['guard_sha'], 'fourth guard changed')
        p=subprocess.run([str(guard),PREVIOUS['path'],'--plan-sha256',PREVIOUS['sha256'],'--self-sha256',scope['guard_sha'],'--validate-plan-only'],
                         capture_output=True,text=True,timeout=20)
        need(p.returncode==1 and p.stderr.strip()=='invalid bounded checkpoint guard scope','different fourth native refusal')
        return save(CLOSE,dict(schema='horizon-170-unarmed-native-drain-v1',owner=OWNER,scope=previous.SCOPE,start=START,
            prior_drain=previous.fourth.DRAIN,fleet=fleet,log=log,native_terminal=terminal,pid1=events,units=units,refused_plan=PREVIOUS,
            held_price=reference(price),old_guard=reference(guard),validation_exit=p.returncode,validation_stderr=p.stderr,
            permit_absent=True,guard_never_armed=True,native_cgroups_drained=True,resource_credit_bytes=0))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('close','inputs','namespace'))
    args=cli.parse_args()
    need(os.geteuid()==0 and __debug__,'use the native controller')
    os.umask(0o022)
    print(json.dumps(close() if args.action=='close' else lifecycle.next_namespace(args.action=='namespace',after_guard_refusal=True),indent=2),flush=True)

