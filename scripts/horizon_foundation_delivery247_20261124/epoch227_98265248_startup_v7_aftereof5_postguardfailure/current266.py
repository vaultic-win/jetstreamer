"""E266 V2 controls after the verified E264 full and strict comparison."""
from pathlib import Path
import hashlib,json,os,re,runpy,time
HERE=Path(__file__).resolve().parent
if HERE.name=='epoch231_closed264_v1046':
 HERE=HERE.with_name('epoch227_98265248_startup_v5b_aftereof5_post264failure')
A=runpy.run_path(str(HERE/'active212.py'))
G=runpy.run_path(str(HERE/'current266_gate.py'))
J,B,P,Q,I,H,D=(A[k] for k in ('J','B','P','Q','I','H','D'))
pin=G['pin'];V=G['V'];ROLES=G['ROLES']
STATE=V/'horizon266-115174703-retained-disk-dec13-v1'
UNIT='horizon-qualify-266-115174703-retained-disk-v1.service'
WATCHER='epoch266-115174703-retained-disk-terminal-v1.service'
GUARD='horizon-266-115174703-retained-disk-protective-v1'
PROFILE=pin(STATE/'profile.json','8572c18eabef0ea3a95a92e8dd5987792148fcd46078ac41520053b23dcd5c48')
REG=pin(STATE/'cadence-registration.json','46f11120373478f81d0bf9d85520e7219208b27887f9e965ddfbfeed81a7c91a')
WATCH=pin(STATE/'terminal-watcher.json','3de9f9cb65966f08aba970628d4a3b9f1f5d4bc54cfe3df7d263aa6de8bbce9e')
HAND=pin(STATE/'qualified-controls-handoff.json','ea26dd1a4d132bec126a1919489f72f8b5c4dc6ab829b076c792a1bf7089ac97')
QUAL=pin(G['BASE_DIR']/'qualified-controls.json','6036d43ed74675502f1399205855e5a37b81cff37fb19e128ff54bc00c31f76a')
BUILDS={k:pin(G['kit'](k)/'accepted-build.json',v) for k,v in zip(ROLES,(
 '351a09e7863fcba509043f4c70219b86fcde191535f6eb0847d8eb474563b726',
 '727c1fc18d470ae0887ef3e0611b1ca8c21467f20af9f4731ae286129690f9a8',
 '40ebfc65cb738facbd856d53cb9bf118403df35963de213c271f93f84de6a526'))}
RELEASE=pin(G['kit']('native')/'native-roster-release.json','151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30')
PEERS={str(e):pin(V/f'horizon{e}-{last}-retained-after266-dispatch-dec13-v1/verified-installation.json',sha)
 for e,last,sha in ((212,91692166,'0df630111b77910d712698c55dfb99d15c27d0e440cdf001ab191dcdb0961879'),
                   (264,114156709,'30114100ff4ca1dbfeed4d97b619815a9dfa52dc489b1904cb868a708575a8b9'))}
LAUNCH264=pin(H['W']/'launch.json','470cb7a538c4f3b38238a67dc7be60280c5927ca3c9667758959904e0de78c85')
ADMISSION264=pin(H['W']/'admission.json','ff96179a03b1e33ab1d4cc75a58bc0765ed20de68eece1e74f1ae57a08eb4002')
DRAIN264=pin(G['AUDIT']/'264-114156709-repaired-dispatch-v1044/dispatch-drain.json','6409aac8400584a157d5cb0a78f5847f87abf82699e6e296ae9a785258059823')
HISTORY=pin(A['DIAG']/'horizon-foundation-seven-lane-v1044/completion.json','f32e25915a8006719b40c7cdb33c293769e6c07f7c3b1c007ffe02fdb57b0802')

V1046=pin(A['DIAG']/'horizon-foundation-seven-lane-v1046/completion.json','d37bc8773dfba80e81b2dedd2e62ddd893619e18e50c87bf5ba6625b1371e76c')
VERIFY_IID='d63aed966ac84b7cb26d015953b58764'
VERIFY264=pin(H['W']/'verified-drain.json','0805c1cbf2aa62004a2da6123e4f9df7c539dfc44d983e0918407bdce1379cb5')
COMPLETE264=pin(H['W']/'completion.json','a984c74d0dafa2bd3d8c4f380c4fa8cb269ff1eff0a845a23ab98e5de5e66dce')
FULL264=pin(H['W']/'poh-completion.json','25b5f0d6ce765fc17e5cd08dbb32de07bc149b35f3771b785259134d02c6482a')
STRICT264=pin(H['W']/'strict-overlap.json','f26bf41023e82241a5774abe655cba479d2944122c49e78b83346b4ae4d8b169')
COLLECT_IID='9fed495ec18e42138f783bc36b708e08'
RECONCILED264=pin(G['AUDIT']/'264-strict-collector-closure-v1046.json','d75bd6a030a2af9968c63e11fd36550e417e5949bacffab7982a1ba46781745e')
CLOSURE264=dict(reconciliation=RECONCILED264,drain=VERIFY264,completion=COMPLETE264,full=FULL264,strict=STRICT264)
VERIFIER_CURSOR='s=d048fb8ccd4e4326a91b8c5edb351816;i=f8ca97;b=6d947943ee2d44eaa0b5bf86f46c9f1f;m=4517df6422;t=66283595337fb;x=32e0c2fab7bfa87d'


def reconciled264(row):
 assert row['schema']=='foundation-strict-collector-reconciliation-v1' and row['epoch']==264
 assert row['verification']==VERIFY264 and row['terminal']==H['TERMINAL']
 assert row['full_poh']==FULL264 and row['strict']==STRICT264 and row['publication_authorized'] is False
 assert (row['verified_positions'],row['overlap'])==(28173,20740)
 assert row['worker_invocation']==VERIFY_IID and row['collector_invocation']==COLLECT_IID
 assert row['boot']==H['BOOT']==I['BOOT'].replace('-','')
 worker,start,echo,end=(row[k] for k in ('worker_success','collector_start','collector_record','collector_end'))
 assert worker['__CURSOR']==VERIFIER_CURSOR
 for key in ('__MONOTONIC_TIMESTAMP','__REALTIME_TIMESTAMP','__SEQNUM'):
  assert 0<int(worker[key])<int(start[key])<int(echo[key])<int(end[key])
 assert len({m['__SEQNUM_ID'] for m in (worker,start,echo,end)})==1
 for msg,unit,iid in [(worker,H['VERIFIER'],VERIFY_IID),(start,H['COLLECTOR'],COLLECT_IID),(end,H['COLLECTOR'],COLLECT_IID)]:
  assert (msg['UNIT'],msg['INVOCATION_ID'],msg['_PID'],msg['_BOOT_ID'])==(unit,iid,'1',H['BOOT'])
  assert msg['__CURSOR'].startswith('s=')
 assert start['MESSAGE'].startswith('Started ') and all(m['MESSAGE'].endswith('Deactivated successfully.') for m in (worker,end))
 assert echo['_SYSTEMD_INVOCATION_ID']==COLLECT_IID and echo['_BOOT_ID']==H['BOOT']
 assert echo['_PID']=='2608775' and json.loads(echo['MESSAGE'])==VERIFY264
 assert row['completed_at']=='2026-12-13T12:49:01.164676+00:00'
 for state,unit in [(row['worker_state'],H['VERIFIER']),(row['collector_state'],H['COLLECTOR'])]:
  H['drained'](state,unit)
  assert state['ActiveState']=='inactive' and state['Result']=='success' and state['ExecMainStatus']=='0'
 return end['__CURSOR']


def verification264(read):
 reconciled264(read(RECONCILED264))
 d,c,f,s=(read(r) for r in (VERIFY264,COMPLETE264,FULL264,STRICT264))
 assert d==dict(completion=COMPLETE264,launch=LAUNCH264,pid1_success_cursor=VERIFIER_CURSOR,
                verifier_invocation=VERIFY_IID,guarded_producer_closed=True,publication_authorized=False)
 assert c==dict(f,schema='foundation-epoch264-114156709-independent-private-full-and-overlap-v1',
                full_poh=FULL264,strict_overlap=STRICT264,strict_overlap_verified=True,overlap_positions=20740)
 assert f['schema']=='foundation-epoch264-114156709-independent-private-poh-v1'
 assert f['launch']==LAUNCH264 and read(LAUNCH264)['admission']==ADMISSION264
 assert f['terminal']==s['successor']==H['TERMINAL']
 assert f['producer_invocation']==s['successor_invocation']==H['PRODUCER_IID']
 assert f['verifier_invocation']==VERIFY_IID and f['full_poh_verified'] is True
 assert (f['positions'],f['blocks'],f['skipped_slots'])==(28173,26800,1373)
 out=read(H['TERMINAL'])['private_output']
 assert f['archive']==s['successor_archive']==out['archive'] and f['manifest']==out['manifest']
 assert f['reader']==pin(V/'horizon296-current-reader-build-v1/output/verify_archive',
                       '123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a')
 assert s['schema']=='foundation-epoch264-114156709-strict-retained-overlap-v1'
 assert s['epoch']==264 and s['strict_overlap_accepted'] is True and s['successor_full_poh']==FULL264
 assert (s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(114128537,114149276,20740,19700,1040)
 assert (s['raw_write_start'],s['raw_write_end_exclusive'])==(182944945730,183047151723)
 assert s['normalized_sha256']=='0fec2b7bd976106fc2044cc033577ad179c3bb50ba2647ecf669da87e463a987'
 assert s['predecessor']==pin(V/'horizon264-114149276-retained-disk-v3/terminal.json',
                             '703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab')
 assert all(row['publication_authorized'] is False for row in (d,c,f,s))
 return CLOSURE264


def sampled_closed264(fleet,read):
 verification264(read)
 for unit,iid in ((H['VERIFIER'],VERIFY_IID),(H['DISPATCH'],'77d2067d3b48424a9a92d25878550741'),(H['COLLECTOR'],COLLECT_IID)):
  manager=fleet['unit_census'][unit]
  assert manager['Id']==unit and manager['InvocationID'] in (iid,'')
  assert manager['ActiveState']=='inactive' and manager['Result']=='success'
  assert manager['MainPID']==manager['ExecMainStatus']=='0' and not manager['ControlGroup']


def packet():
 return dict(builds=BUILDS,release=RELEASE,qualified=QUAL,handoff=HAND,registration=REG,
             peers={e:dict(transition=r) for e,r in PEERS.items()})

def binding(previous):
 assert previous['schema']=='foundation-227-eof5-joint-controls-binding-v2'
 refs=previous['activation'];A['check_refs'](refs)
 assert refs['qualified']==G['PRIOR_REF'] and previous['release']==G['PRIOR_RELEASE']
 return dict(schema='foundation-227-v5-current266-controls-binding-v1',activation=refs,current=packet(),
             release=RELEASE,history=HISTORY,verifier264=LAUNCH264,closed264=CLOSURE264,watcher266=WATCH)

def checked(b):
 assert b==binding(dict(schema='foundation-227-eof5-joint-controls-binding-v2',activation=b['activation'],release=G['PRIOR_RELEASE']))
 return b

def batched_git(compiled,published,tip):
 cache={}
 for revision,mapping in ((G['PRIVATE'],compiled),(tip,published)):
  names=sorted(mapping)
  for offset in range(0,len(names),32):
   rows=names[offset:offset+32]
   assert all(not Path(p).is_absolute() and '..' not in Path(p).parts and not any(c in p for c in '\r\n:\0') for p in rows)
   raw=''.join(revision+':'+p+'\n' for p in rows).encode()
   data=D.git('cat-file','--batch',raw=raw);index=0
   for p in rows:
    end=data.index(b'\n',index);oid,kind,count=data[index:end].split();start=end+1;end=start+int(count)
    assert re.fullmatch(b'[0-9a-f]{40}',oid) and kind==b'blob' and data[end:end+1]==b'\n'
    blob=data[start:end]
    assert hashlib.sha1(b'blob '+count+b'\0'+blob,usedforsecurity=False).hexdigest().encode()==oid
    assert hashlib.sha256(blob).hexdigest()==mapping[p]
    cache[revision+':'+p]=blob;index=end+1
   assert index==len(data)
 def git(*args):
  if len(args)==2 and args[0]=='show':return cache[args[1]]
  return D.git(*args)
 return git

def controls(read,ref,success,tip):
 q=read(QUAL);binds=q['scope_bindings']
 assert q==dict(schema=G['SCHEMA'],private=G['PRIVATE'],restored=G['RESTORED'],scope_bindings=binds,admission_issued=False,publication_authorized=False)
 assert binds['roster_release']==RELEASE and {k:binds[k] for k in ROLES}==BUILDS
 assert binds['donor_controls']==G['PRIOR_REF']
 policy=read(binds['source_policy']);builds={k:read(BUILDS[k]) for k in ROLES}
 result=G['validate_controls'](binds,read,batched_git(G['merge']({k:x['source_hashes'] for k,x in builds.items()}),policy['published'],tip),tip)
 assert len(read(binds['registry'])['selectors'])==243
 assert result['proof']['compiled_unique']==926 and result['proof']['published_paths']==1022
 for k,build in result['builds'].items():
  drain=read(binds['drains'][k]);assert ref(build['artifact']['path'])==build['artifact']
  success(drain['unit'],drain['invocation_id'],drain['pid1_success'],I['BOOT'])
 return binds,result

def peers(read):
 result={}
 for e,r in PEERS.items():
  doc=read(r);scope=read(doc['scope']);installed=read(doc['installation']);seal=read(doc['seal'])
  assert doc['switched'] is doc['original_files_unchanged'] is doc['original_link_retained'] is True
  assert doc['admission_issued'] is doc['publication_authorized'] is doc['unit_started_by_operator'] is False
  assert doc['before']==doc['after'] and installed['scope']==doc['scope']
  assert {k:scope[k] for k in G['KEYS']}==read(QUAL)['scope_bindings'] and scope['roster_release']==RELEASE
  assert all(scope[k]==v for k,v in BUILDS.items()) and scope['worker_scope']==doc['worker_scope']
  assert scope['registration']==doc['registration'] and scope['watcher']==doc['watcher']
  assert seal['destination']==str(Path(r['path']).parent) and seal['sealer_sha256']==G['SEALER']
  assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
  assert scope['worker_collector']!=scope['collector'] and installed['actor']==scope['actor']
  result[e]=dict(reference=r,scope=doc['scope'],worker_scope=doc['worker_scope'],watcher=doc['watcher'],registration=doc['registration'])
 history=H['evidence'](read)
 a,l=read(ADMISSION264),read(LAUNCH264);d=read(a['dispatch']);s=read(result['264']['scope'])
 assert l['admission']==ADMISSION264 and l['terminal']==a['terminal']==H['TERMINAL']
 assert a['joint_scope']==d['scope']==result['264']['scope'] and a['scope']==s['worker_scope']
 assert a['actor']==s['worker_actor'] and d['actor']==s['actor'] and a['closure']==d['closure']
 assert a['closure']['registration']==H['REG'] and a['closure']['watcher']==H['WATCH']
 assert a['closure']['pid1_success']==history['pid1_success']
 assert d['owner']['InvocationID']=='77d2067d3b48424a9a92d25878550741'
 assert a['fit']['verification_roster']==BUILDS['native'] and a['fit']['fleet']==BUILDS['fleet'] and a['fit']['roster_release']==RELEASE
 assert a['fit']['worker_collector']==s['worker_collector'] and a['fit']['memory_bytes']==16<<30
 assert a['publication_authorized'] is d['publication_authorized'] is False
 owner=l['owner']
 assert owner['Id']==H['VERIFIER'] and owner['InvocationID']=='d63aed966ac84b7cb26d015953b58764' and owner['MainPID']=='2421329'
 assert owner['AllowedCPUs']=='28-29' and owner['MemoryMax']==str(16<<30) and owner['MemorySwapMax']=='0'
 closed=read(DRAIN264)
 assert closed['schema']=='foundation-264-after266-verification-dispatch-drain-v1'
 assert closed['controls']==QUAL and closed['installation']==PEERS['264'] and closed['launch']==LAUNCH264
 assert closed['admission']==ADMISSION264 and closed['dispatch']==a['dispatch'] and closed['terminal']==H['TERMINAL']
 assert closed['unit']==H['DISPATCH'] and closed['invocation_id']==d['owner']['InvocationID'] and closed['boot']==I['BOOT']
 assert closed['physically_drained'] is closed['dispatch_success'] is closed['verifier_started'] is True
 assert closed['full_verification_credited'] is closed['publication_authorized'] is False
 assert len(closed['managers'])==2
 for manager in closed['managers']:
  assert manager==dict(ActiveState='inactive',ControlGroup='',ControlPID='0',InvocationID='',Job='',MainPID='0',Result='success')
 return dict(peers=result,launch=LAUNCH264,admission=ADMISSION264,history=history,dispatcher_drain=DRAIN264,closed=verification264(read))

def launch266(read):
 c,w,h=read(REG),read(WATCH),read(HAND)
 assert c['unit']==UNIT and c['profile']==PROFILE and c['invocation_id']=='cec0bc6cd31440a1830a7b1211e1f574'
 assert (c['main_pid'],c['process_start_ticks'])==(2463791,29432443)
 assert (c['epoch'],c['bootstrap_slot'],c['first_replay_slot'],c['terminal_slot'])==(266,115133733,115133734,115174703)
 assert c['launched'] is c['entry_replay_requested'] is True
 assert c['canonical_epoch_publication_authorized'] is c['remote_mutations'] is c['r2_mutations'] is False
 p=read(PROFILE);a,g,r,f,t,s=[read(c[k]) for k in ('admission','guard_plan','runner_plan','guard_release_fit','launch_token','active_guard')]
 assert p['producer_ram_bytes']==224<<30 and p['properties']['MemoryMax']==str(224<<30)
 assert p['disk_bytes_whole_tree']==272<<30 and p['placement_home_bytes']==(282<<30)+(128<<20)
 assert h['native_builds']==dict(roster=BUILDS['native'],collector=BUILDS['collector'],fleet=BUILDS['fleet'])
 assert a['dispatch_release']==c['dispatch_release']==h['release']
 assert read(h['release'])['qualified_controls']==QUAL and a['admitted'] is True
 assert c['private_verification_installed']==a['private_verification_installed']==h['scope']
 assert read(h['installation'])['scope']==h['scope']
 assert g['unit']==r['unit']==t['unit']==UNIT and r['profile']==PROFILE and r['boot_id']==I['BOOT']
 assert g['invocation_id']==f['invocation_id']==t['invocation_id']==c['invocation_id']
 assert f['guard_plan']==t['guard_plan']==c['guard_plan'] and t['admission']==c['admission']
 assert s['plan_sha256']==c['guard_plan']['sha256'] and s['producer_invocation_id']==c['invocation_id']
 assert s['producer']['pid']==c['main_pid'] and s['producer_stop_enabled'] is True and s['trip_reason'] is None and len(s['workers'])==1
 assert s['root_physical_observation']['exceeds_budget'] is False
 assert w['unit']==WATCHER and w['registration']==REG and w['artifact']==read(BUILDS['collector'])['artifact']
 assert w['private_verification_installed']==h['scope'] and w['publication_authorized'] is False
 assert w['watcher']['InvocationID']=='0abc75bee6e647d590f281c79f6b994e' and w['watcher']['AllowedCPUs']=='63'
 return dict(registration=REG,watcher=WATCH,invocation=c['invocation_id'],pid=c['main_pid'],ticks=c['process_start_ticks'],
             watcher_manager=w['watcher'],guard=c['guard_plan'],first_guard=c['active_guard'],timer=t['guard_timer_invocation'])

def sampled266(fleet,obs,live):
 row,=[r for r in fleet['active'] if r['epoch']==266]
 assert pin(row['launch_receipt'],row['launch_receipt_sha256'])==REG
 m=row['producer'];assert m==fleet['unit_census'][UNIT]
 assert m['Id']==UNIT and m['InvocationID']==live['invocation'] and m['MainPID']==str(live['pid'])
 assert (m['ActiveState'],m['SubState'],m['NRestarts'])==('active','running','0')
 o,=[r for r in obs['diagnostic_replays'] if r['range']=='266-266']
 assert o['producer_unit']==UNIT and o['expected_producer_invocation_id']==live['invocation'] and o['status']=='observed'
 assert o['observation']['invocation_binding_stable'] is True
 return dict(fleet,active=[r for r in fleet['active'] if r is not row])

def report_fields(report,b,binds,result,live212,live266,peer,read,now):
 checked(b);v=J['report_lineage'](report,read);assert v>=1046
 doc=read(report);cfg,obs,fleet=[read(doc[k]) for k in ('configuration','observer','fleet')]
 current=cfg['joint_115174703'];assert current['activation']==packet()
 rv=current['review'];tip=rv['tip'];assert rv['proof']==dict(result['proof'],checked_tip=tip)
 assert rv['controls']==BUILDS and rv['artifacts']=={k:read(r)['artifact'] for k,r in BUILDS.items()}
 assert rv['counts']==dict(native=371,collector=173,fleet=741)
 assert cfg['live_diagnostics']['266']==REG and cfg['verification_states']['266']==str(V/'horizon266-115174703-retained-private-verification-v1')
 for e in ('212','264'):
  row=rv[e];p=peer['peers'][e]
  for k in ('registration','scope','worker_scope','watcher'):assert row[k]==p[k]
  assert row['transition']==p['reference']
 row=rv['264'];assert row['verifier_dispatch']['admission']==ADMISSION264 and cfg['after264_evidence']['receipts']['264']['verifier_launch']==LAUNCH264
 assert peer['closed']==CLOSURE264
 sampled_closed264(fleet,read)
 assert H['stamp'](read(RECONCILED264)['completed_at'])<=H['stamp'](obs['recorded_at_utc'])
 for k in ('registration','watcher','invocation'):assert rv['266'][k]==live266[k]
 for e in ('212','264','266'):
  assert all(r in cfg['evidence_additions'][e] for r in rv['shared']+rv[e]['evidence'])
 old=read(b['activation']['qualified'])['scope_bindings']
 assert A['activation'](cfg,b['activation'],old,live212,read)==tip
 subset=sampled266(A['sampled_owner'](fleet,obs,live212),obs,live266)
 staged=B['sample'](fleet,b['activation']['staged'],read)
 B['configured253'](cfg,b['activation']['staged'],staged,read)
 assert sorted(r['epoch'] for r in fleet['active'])==([212,253,266] if staged else [212,266])
 closed=H['report_owner'](H['REG'],read(H['REG']),subset,obs,cfg,read,staged)
 incident=I['report_incident'](doc,lambda r:subset if r==doc['fleet'] else read(r),H['REG'],staged,closed)
 deadline=Q['report_fields'](report,A['OLD'],doc,obs,subset,cfg,read,now,BUILDS,staged,closed)
 # The historical report is required as provenance, never used for the current fit.
 link=report
 for version in range(v,1044,-1):
  if version==1046:assert link==V1046
  link=read(read(link)['configuration'])['previous_completion']
 assert link==HISTORY
 return dict(version=v,deadline=deadline,reviewed_tip=tip,sampled_at_utc=obs['recorded_at_utc'],incident=incident)

def validate(b,report,root,read,ref,success):
 checked(b);refs=b['activation']
 prior=Q['current_sources'](root,A['OLD'],read,ref,success);tip=prior['checked_source']
 staged=B['controls253'](refs['staged'],read,success,tip,ref)
 old=A['previous'](refs);oc=J['exact_controls'](old,read,ref,success,tip)
 old_hand,failed=J['handoff212'](old,*oc[:2],read,ref,tip);J['historical_failure'](read)
 ab,ar,transition=A['exact_controls'](refs,read,ref,success,tip)
 A['handoff212'](refs,ab,ar,read,ref,tip)
 live212=A['launch'](refs,read,read(PEERS['212'])['watcher'])
 binds,result=controls(read,ref,success,tip);peer=peers(read);live266=launch266(read)
 success(H['VERIFIER'],VERIFY_IID,VERIFIER_CURSOR,I['BOOT'])
 success(H['COLLECTOR'],COLLECT_IID,reconciled264(read(RECONCILED264)),I['BOOT'])
 verified=report_fields(report,b,binds,result,live212,live266,peer,read,time.time())
 D.git('merge-base','--is-ancestor',verified['reviewed_tip'],tip);assert Q['origin']()==tip
 return dict(verified,report=report,activation=b,scope_bindings=binds,roster=result['release']['roster'],proof=result['proof'],
             original=prior,staged253=staged,active212=live212,active266=live266,peer264=peer,
             inhibited_212=failed,drain_212=J['PROOF'],failed_invocation=J['IID'],publication_authorized=False)

def owner(census,unit,iid,pid,cpus,ram,ticks=None):
 row=census['owners'][unit];m=row['systemd']
 assert m['Id']==unit and m['ActiveState']=='active' and m['ControlGroup']=='/system.slice/'+unit
 assert m['InvocationID']==iid and m['MainPID']==str(pid) and m['MemoryMax']==str(ram) and m['MemorySwapMax']=='0'
 assert P['mask'](m['AllowedCPUs'])==set(cpus) and row['process_start_ticks']>0
 if ticks is not None:assert row['process_start_ticks']==ticks

def live_owners(census,live212,live266,read):
 A['live_owner'](census,live212)
 assert census['active_hourly_266_registration']==REG
 owner(census,UNIT,live266['invocation'],live266['pid'],range(56,62),224<<30,live266['ticks'])
 w=live266['watcher_manager'];owner(census,WATCHER,w['InvocationID'],w['MainPID'],[63],2<<30)
 g=census['periodic_guards']['266']
 assert g['unit']==GUARD+'.service' and g['timer']==GUARD+'.timer' and g['timer_invocation_id']==live266['timer']
 assert g['plan']==live266['guard'] and g['retained_guard_sample']==live266['first_guard']
 assert g['producer']['Id']==UNIT and g['producer']['InvocationID']==live266['invocation'] and g['producer']['MainPID']==str(live266['pid'])
 latest=Path(g['latest_guard_sample']['path']);assert latest.parent==STATE/'guard-receipts' and re.fullmatch(r'sample-[0-9a-f]{32}\.json',latest.name)
 assert verification264(read)==CLOSURE264
 H['no_owners'](census)
 assert not census['verification_handoffs']


def drained264(props,exists=os.path.lexists):
 fields=['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID','Result','ExecMainStatus']
 for unit,iid in ((H['PRODUCER'],H['PRODUCER_IID']),(H['WATCHER'],H['WATCHER_IID']),
                  (H['GUARD']+'.service',H['GUARD_IID']),
                  (H['DISPATCH'],'77d2067d3b48424a9a92d25878550741'),(H['COLLECTOR'],COLLECT_IID),(H['VERIFIER'],VERIFY_IID)):
  m=props(unit,fields)
  H['drained'](m,unit,None)
  assert m['InvocationID'] in (iid,'')
  if unit!=H['GUARD']+'.service':assert m['ActiveState']=='inactive' and m['Result']=='success' and m['ExecMainStatus']=='0'
  assert not exists('/sys/fs/cgroup/system.slice/'+unit)
 assert props(H['GUARD']+'.timer',['Id','ActiveState','Job'])==dict(Id=H['GUARD']+'.timer',ActiveState='inactive',Job='')

def check_fit(census,fit,report,read,cpus,ram,disk,pair,props):
 J['fresh'](census,time.time());b=checked(pair['activation'])
 assert pair['report']==report and pair['scope_bindings']==read(QUAL)['scope_bindings']
 assert read(RELEASE)['roster']==pair['roster']
 assert pair['active266']==launch266(read) and pair['peer264']==peers(read)
 live_owners(census,pair['active212'],pair['active266'],read)
 drained264(props)
 B['stage253'](census,dict(A['OLD'],staged=b['activation']['staged']),read)
 J['drained'](props,os.path.lexists,J['historical_failure'](read))
 I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
 # Actual native census stays intact. The original fitter charges every owner.
 P['reconcile'](census,fit,report,read,cpus,ram,disk)
 assert fit['registered_controller_227'] is None
 J['fresh'](census,time.time());return fit

def archived(pair,report,b,read):
 checked(b);assert pair['activation']==b and pair['report']==report and pair['publication_authorized'] is False
 assert pair['scope_bindings']==read(QUAL)['scope_bindings'] and pair['roster']==read(RELEASE)['roster']
 peer=peers(read);live266=launch266(read)
 assert pair['peer264']==peer and pair['active266']==live266
 result=dict(proof=pair['proof'])
 checked_report=report_fields(report,b,pair['scope_bindings'],result,pair['active212'],live266,peer,read,Q['timestamp'](pair['sampled_at_utc']))
 assert all(pair[k]==v for k,v in checked_report.items())
 return b
