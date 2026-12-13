"""Authenticate original peer verification/closure without changing their producer paths."""
from pathlib import Path
import re

def pin(r,path):
 assert r==dict(path=str(path),sha256=r['sha256']) and re.fullmatch('[0-9a-f]{64}',r['sha256']) and int(r['sha256'],16)
 return r

def inactive(row,failed=False):
 assert row['MainPID']==row['ControlPID']=='0' and row['ControlGroup']==row['Job']==''
 assert row['ActiveState'] in (('inactive','failed') if failed else ('inactive',))

def archived_manager(manager,unit,iid,boot,event,rows):
 """Use the boot's only PID 1 invocation when systemd has collected a transient unit."""
 inactive(manager)
 assert manager['Id']==unit and manager['InvocationID']==''
 assert manager['Result']=='success' and manager['ExecMainStatus']=='0'
 assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16) and re.fullmatch('[a-f0-9]{32}',boot)
 assert 2<=len(rows)<=4 and all(type(r) is dict for r in rows)
 assert len({r['__CURSOR'] for r in rows})==len(rows)
 assert all(r['_PID']=='1' and r['_UID']=='0' and r['_BOOT_ID']==boot and r['UNIT']==unit and r['INVOCATION_ID']==iid for r in rows)
 assert all(r['__CURSOR'].startswith('s=') and r.get('EXIT_STATUS') in (None,'0') and r.get('JOB_RESULT') in (None,'done') for r in rows)
 times=[int(r['__MONOTONIC_TIMESTAMP']) for r in rows]
 assert times==sorted(times) and times[0]>0 and times[-1]>times[0]
 offset=int(rows[0]['MESSAGE'].startswith('Starting '+unit+' - '))
 assert rows[offset]['MESSAGE'].startswith('Started '+unit+' - ') and rows[offset]['JOB_RESULT']=='done'
 assert len(rows) in (offset+2,offset+3)
 done=rows[offset+1]
 assert done==event and done['MESSAGE']==unit+': Deactivated successfully.'
 if len(rows)==offset+3:assert rows[-1]['MESSAGE'].startswith(unit+': Consumed ')
 return True

def dispatch_drain(reference,base,admitted,read):
 d=read(reference);dispatch=read(admitted['dispatch']);owner=dispatch['owner']
 assert d['schema']=='foundation-227-v7-peer-dispatch-closure-v1'
 assert dispatch['scope']==base['dispatch_scope'] and dispatch['actor']==base['dispatch_actor'] and dispatch['publication_authorized'] is False
 assert d['unit']==base['dispatcher'] and d['invocation_id']==owner['InvocationID'] and d['dispatch']==admitted['dispatch']
 inactive(d['manager']);assert d['manager']['Id']==base['dispatcher']
 if d['manager']['InvocationID']=='':
  assert archived_manager(d['manager'],base['dispatcher'],owner['InvocationID'],d['boot_id'],d['pid1_success'],d['boot_journal'])
 else:
  assert d['manager']['InvocationID']==owner['InvocationID'] and 'boot_journal' not in d
 assert d['manager']['Result']=='success' and d['manager']['ExecMainStatus']=='0'
 assert d['physical_absence']==dict(cgroup=True,invocation_processes=True)
 assert d['physically_drained'] is True and d['publication_authorized'] is False
 e=d['pid1_success'];assert e['_PID']=='1' and e['_UID']=='0' and e['UNIT']==base['dispatcher'] and e['INVOCATION_ID']==owner['InvocationID']
 assert e['_BOOT_ID']==d['boot_id'] and e['__CURSOR'].startswith('s=') and e['MESSAGE']==base['dispatcher']+': Deactivated successfully.'
 return d

def original_started(epoch,base,record,read,ref):
 assert record['schema']=='foundation-227-v7-original-peer-disposition-v1' and record['epoch']==int(epoch)
 assert record['publication_authorized'] is False and record['registration']==base['registration'] and record['worker_scope']==base['worker_scope']
 reg=read(base['registration']);scope=read(base['worker_scope'])
 assert scope['actor']==base['actor']==ref(base['actor']['path']) and scope['producer']==base['producer']
 assert reg['unit']==base['producer'] and reg['invocation_id']==base['producer_invocation']
 state=Path(base['worker_scope']['path']).parent
 launch_ref=pin(record['launch'],state/'launch.json');launch=read(launch_ref)
 admission_ref=pin(launch['admission'],state/'admission.json');admitted=read(admission_ref)
 terminal=read(pin(admitted['terminal'],Path(base['terminal_path'])))
 assert launch['terminal']==admitted['terminal'] and terminal['launch']==base['registration'] and terminal['invocation_id']==base['producer_invocation']
 assert scope['guarded_replay_profile']==reg['profile']
 if 'profile' in terminal:assert terminal['profile']==reg['profile']
 assert terminal['schema']==f"foundation-epoch{epoch}-{base['last']}-retained-disk-terminal-v1"
 assert terminal['epoch']==int(epoch) and terminal['unit']==base['producer']
 assert terminal['state']=='checkpoint-verified' and terminal['failure'] is None
 assert terminal['producer_drained'] is terminal['guard_drained'] is True and terminal['publication_authorized'] is False
 assert terminal['recorded_positions']==base['counts'][0]
 assert (terminal['bootstrap_slot'],terminal['first_recorded_slot'],terminal['last_slot'])==(base['bootstrap'],base['first'],base['last'])
 exit=read(terminal['pid1_exit']);assert exit['boot_id']==terminal['boot_id'] and exit['properties']==terminal['producer']
 inactive(terminal['producer']);inactive(terminal['guard'],True)
 assert terminal['producer']['Id']==base['producer'] and terminal['producer']['InvocationID']==base['producer_invocation']
 assert terminal['producer']['Result']=='success' and terminal['producer']['ExecMainStatus']=='0'
 assert terminal['guard']['Id']==base['guard']+'.service' and terminal['timer']['Id']==base['guard']+'.timer'
 assert terminal['timer']['InvocationID']==''
 if terminal['guard']['ActiveState']=='failed':assert terminal['guard']['Result']=='exit-code' and terminal['guard']['ExecMainStatus']=='1'
 assert terminal['timer']['ActiveState']=='inactive' and terminal['timer']['Job']==''
 assert admitted['scope']==base['worker_scope']
 if epoch=='212':assert admitted['joint_scope']==base['dispatch_scope']
 dispatched=read(admitted['dispatch'])
 assert dispatched['scope']==base['dispatch_scope'] and dispatched['actor']==base['dispatch_actor']
 assert dispatched['closure']==admitted['closure'] and dispatched['publication_authorized'] is False
 assert admitted['actor']==base['actor'] and admitted['verifier']==base['reader'] and admitted['publication_authorized'] is False
 assert admitted['closure']['registration']==base['registration'] and admitted['closure']['watcher']==base['watcher'] and admitted['closure']['terminal']==admitted['terminal']
 assert set(admitted['fit']['margins'])=={'disk','hard_ram','available_ram'} and min(admitted['fit']['margins'].values())>=0
 success=admitted['closure']['pid1_success'];assert set(success)=={base['producer'],base['watcher_unit']}
 assert all(isinstance(v,str) and v.startswith('s=') for v in success.values())
 owner=launch['owner'];iid=owner['InvocationID'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16) and int(owner['MainPID'])>1
 assert owner['ControlGroup']=='/system.slice/'+base['worker'] and owner['MemorySwapMax']=='0' and owner['MemoryMax']==str(5<<30)
 assert owner['AllowedCPUs']=='-'.join(str(x) for x in (base['verifier_cpus'][0],base['verifier_cpus'][-1]))
 dispatch_drain(record['dispatcher_drain'],base,admitted,read)
 evidence=[record['launch'],admission_ref,admitted['terminal'],terminal['pid1_exit'],record['dispatcher_drain'],base['registration'],base['worker_scope']]
 return dict(epoch=int(epoch),mode='verification-started',verifier_invocation=iid,producer_drained=True,guard_drained=True,dispatcher_drained=True,
  evidence=evidence,publication_authorized=False),launch_ref,launch,terminal

def closed(epoch,base,record,read,ref):
 row,launch_ref,launch,terminal=original_started(epoch,base,record,read,ref)
 state=Path(base['worker_scope']['path']).parent
 drain_ref=pin(record['verified_drain'],state/'verified-drain.json');drain=read(drain_ref)
 completion_ref=pin(drain['completion'],state/'completion.json');completion=read(completion_ref)
 assert drain['launch']==launch_ref and drain['verifier_invocation']==launch['owner']['InvocationID'] and drain['guarded_producer_closed'] is True and drain['publication_authorized'] is False
 if 'worker_boot_journal' in record or 'worker_manager' in record:
  journal=record['worker_boot_journal']
  done,=[r for r in journal if r['__CURSOR']==drain['pid1_success_cursor']]
  assert archived_manager(record['worker_manager'],base['worker'],launch['owner']['InvocationID'],terminal['boot_id'],done,journal)
 assert drain['pid1_success_cursor'].startswith('s=') and completion['launch']==launch_ref
 assert completion['producer_invocation']==base['producer_invocation'] and completion['verifier_invocation']==row['verifier_invocation']
 assert completion['schema']==f"foundation-epoch{epoch}-{base['last']}-independent-private-full-and-overlap-v1"
 assert completion['terminal']==launch['terminal'] and completion['reader']==base['reader']
 assert completion['full_poh_verified'] is completion['strict_overlap_verified'] is True and completion['publication_authorized'] is False
 assert (completion['positions'],completion['blocks'],completion['skipped_slots'],completion['overlap_positions'])==tuple(base['counts'])
 assert completion['archive']==terminal['private_output']['archive'] and completion['manifest']==terminal['private_output']['manifest']
 full=read(pin(completion['full_poh'],state/'poh-completion.json'));strict=read(pin(completion['strict_overlap'],state/'strict-overlap.json'))
 assert full['schema']==f"foundation-epoch{epoch}-{base['last']}-independent-private-poh-v1"
 assert completion==dict(full,schema=completion['schema'],full_poh=completion['full_poh'],strict_overlap=completion['strict_overlap'],strict_overlap_verified=True,overlap_positions=base['counts'][3])
 assert full['launch']==launch_ref and full['full_poh_verified'] is True and full['verifier_invocation']==row['verifier_invocation']
 assert strict['schema']==f"foundation-epoch{epoch}-{base['last']}-strict-retained-overlap-v1"
 assert strict['epoch']==int(epoch) and strict['successor']==launch['terminal'] and strict['successor_invocation']==base['producer_invocation']
 assert strict['successor_archive']==completion['archive'] and strict['positions']==base['counts'][3]
 assert strict['strict_overlap_accepted'] is True and strict['successor_full_poh']==completion['full_poh'] and strict['publication_authorized'] is False
 return dict(row,mode='verified-closed',full_verified=True,strict_verified=True,verifier_drained=True,evidence=row['evidence']+[drain_ref,completion_ref,completion['full_poh'],completion['strict_overlap']])

def validate(bindings,refs,read,ref,tip,contract):
 assert set(refs)=={'212','264','266'}
 expected=contract['closed264'];assert refs['264']==expected
 d=read(expected['drain']);f=read(expected['full']);s=read(expected['strict']);c=read(expected['completion']);r=read(expected['reconciliation'])
 assert d['guarded_producer_closed'] is f['full_poh_verified'] is s['strict_overlap_accepted'] is c['strict_overlap_verified'] is True
 assert c['full_poh']==expected['full'] and c['strict_overlap']==expected['strict'] and r['verification']==expected['drain']
 assert r['full_poh']==expected['full'] and r['strict']==expected['strict'] and r['collector_invocation']=='9fed495ec18e42138f783bc36b708e08'
 rows={'264':dict(epoch=264,mode='verified-closed',full_verified=True,strict_verified=True,producer_drained=True,guard_drained=True,verifier_drained=True,collector_drained=True,evidence=list(expected.values()),publication_authorized=False)}
 for epoch in ('212','266'):
  record=read(refs[epoch]);mode=record['mode']
  assert mode in ('verification-started','verified-closed'), 'An active original producer needs a separately qualified successor dispatcher before E227 launch'
  base=contract['peer_baselines'][epoch]
  rows[epoch]=original_started(epoch,base,record,read,ref)[0] if mode=='verification-started' else closed(epoch,base,record,read,ref)
  rows[epoch]['evidence'].append(refs[epoch])
 return dict(schema='foundation-227-98265248-after266-peer-proof-v1',scope_bindings=bindings,source_tip=tip,peers=rows,publication_authorized=False,admission_issued=False)
