"""Foundation E264 independent review support. No approval, service change, census, proof or disposition."""
import argparse, hashlib, json, os, re, runpy, stat, subprocess, time
from pathlib import Path
P=Path('/home/ubuntu/.jetstreamer-private')
A=P/'queue-audit-20261210.vrXfEf6g'
Q=Path(__file__).resolve().parents[1]
PREP=runpy.run_path(str(Q/'review_retry_v1001/prepare.py'))
E212=PREP['A']
HISTORY=PREP['F']
K=PREP['K']
CHECK=K.parent/'horizon264-114149276-original-shard-ledger-dec12-v4'
HEADROOM=870
D=Path('/home/ubuntu/.codex/diagnostics')
LIMIT=4<<20
IID='51bc42829c2a405aaee31939f6417dc9'
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
UNITS=['horizon-qualify-264-114149276-retained-disk-v1.service','horizon-264-114149276-retained-disk-protective-v1.service','horizon-264-114149276-retained-disk-protective-v1.timer','epoch264-114149276-retained-disk-terminal-v1.service','foundation-264-114149276-retained-verification-dispatch-v1.service','qa-foundation-264-114149276-retained-private-verification-v1.service','foundation-264-114149276-retained-verification-collect-v1.service']
PROPS='Id,Names,LoadState,ActiveState,SubState,Job,InvocationID,FragmentPath,DropInPaths,UnitFileState,Triggers,TriggeredBy,Requires,Wants,UpheldBy,PartOf,OnSuccess,OnFailure,Restart,MainPID,ControlPID,ControlGroup,EnvironmentFiles,RequiredBy,WantedBy,BoundBy,ConsistsOf,RequisiteOf,Before,After,ExecMainCode,ExecMainStatus'
def ref(p,h):return dict(path=str(p),sha256=h)
def sha(b):return hashlib.sha256(b).hexdigest()
def bound(r):
 p=Path(r['path'])
 assert p.is_absolute() and p.suffix=='.json' and p.resolve(strict=True)==p
 assert any(p.is_relative_to(root) for root in (A,D,Path('/var/lib/jetstreamer')))
 s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not s.st_uid and not s.st_mode&0o222 and s.st_size<=LIMIT
 b=p.read_bytes()
 assert len(b)==s.st_size and sha(b)==r['sha256'] and p.lstat()==s
 return json.loads(b)
def save(d,n,x):
 b=(json.dumps(x,indent=2,sort_keys=True)+'\n').encode()
 assert len(b)<=LIMIT
 p=d/(n+'.json')
 with p.open('xb') as f:
  os.fchmod(f.fileno(),0o400);f.write(b);f.flush();os.fsync(f.fileno())
 return ref(p,sha(b))
def lineage():
 p=Q/'independent_review/lineage.py'
 s=p.read_bytes();assert sha(s)=='c432c7bca73ff3f8c0e468505ef9bb3307d7c9b0699ea70c1947405a2d6195e7'
 ns={'__name__':'metadata'};exec(compile(s,str(p),'exec'),ns)
 g=ns['graph']();assert g['failed_iid']==IID and g['classifier_boot']==BOOT and g['common_input_bytes']==26961723602
 assert [v['scope'] for v in g['selected_temporary_shards']]==['accounts-state/'+str(i) for i in range(4)]
 return g
def metadata():
 g=lineage()
 b=bound(BUILD)
 m=bound(b['manifest'])
 assert b['manifest']['path']==str(K/'manifest.json')
 assert m['prior_failure']==HISTORY['evidence']() and m['prior_proof_reused'] is False
 E212['validate'](m['controls_activation'])
 assert b['tests_passed']==m['recipe']['tests'] and len(b['tests_passed'])==(19 if K==PREP['K'] else 24)
 assert b['unit']==('qa-foundation-264-114149276-original-reference-build-dec12-v3.service' if K==PREP['K'] else 'qa-foundation-264-114149276-original-shard-ledger-build-dec12-v4.service')
 assert b['result']['path']==str(K/'output/build/result.json')
 done=bound(b['result']); AD=done['admission']
 assert AD['path']==str(K/'control/build/admission.json')
 a=bound(AD)
 assert b['boot_id']==BOOT and b['manifest']==a['manifest']==done['manifest'] and b['phase']=='build'
 assert b['physical_drain']==dict(ActiveState='inactive',ControlPID='0',MainPID='0',ControlGroup='',Job='')
 assert b['pid1_success']['INVOCATION_ID']==b['invocation_id']==done['invocation_id'] and b['pid1_success']['_PID']=='1'
 assert b['pid1_success']['MESSAGE']==b['unit']+': Deactivated successfully.' and b['pid1_success']['UNIT']==b['unit']
 assert b['publication_authorized'] is b['disposition_authorized'] is False and b['bytes_retired']==0
 s=a['selection']
 assert s==done['selection'] and s['release']==m['native_release']==m['controls_activation']['release']
 assert s['compiled_source_count']==709 and a['fit']['cpus']==[0,1] and a['fit']['siblings']==[64,65]
 assert {k:s[t]['sha256'] for k,t in [('native','build'),('fleet','fleet_acceptance')]}==m['controls_activation']['acceptances']
 c=bound(a['census']); f=a['fit'];o={u:v['systemd']['InvocationID'] for u,v in c['owners'].items()}
 for u,v in f['auxiliary'].items():assert o.setdefault(u,v['InvocationID'])==v['InvocationID']
 if f.get('registered_controller_227'):o['qa-227-checkpoint-98257605-retained-controller-v1.service']=f['registered_controller_227']['owner']['InvocationID']
 assert o and all(re.fullmatch('[0-9a-f]{32}',iid) for iid in o.values())
 return g,dict(owner_invocations=o,timers={v["timer"]:v["timer_invocation_id"] for v in c["periodic_guards"].values()},guards=f['guards'],held_mounts=f['held_mounts'],source_census=a['census'],source_admission=AD,review_build=BUILD,native_release=s['release'],controls=dict(native=s['build'],fleet=s['fleet_acceptance']),historical_only=True)
def query(argv,missing=False):
 import resource
 def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
 import tempfile
 print(int(time.time()),'Reviewing E264 service reachability',argv[-2:],flush=True)
 with tempfile.TemporaryFile(dir=OUT) as f:
  z=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=f,stderr=f,timeout=(60 if 'list-unit-files' in argv else 15),preexec_fn=cap,env={'PATH':'/usr/sbin:/usr/bin','LC_ALL':'C','SYSTEMD_COLORS':'0','SYSTEMD_PAGER':'cat'})
  f.seek(0);b=f.read(LIMIT+1)
 assert len(b)<LIMIT and (z.returncode==0 or missing and z.returncode==4 and b'LoadState=not-found' in b),(argv,z.returncode)
 return dict(command=argv,exit=z.returncode,at=int(time.time()),sha256=sha(b),rows=b.decode().splitlines())
def inspect_managers(prefix,m):
 rows={}
 for name,iid in (m['owner_invocations']|m['timers']).items():
  assert re.fullmatch('[a-zA-Z0-9_.@-]+',name)
  x=query(prefix+['show','--all','--property='+PROPS,name],True)
  props=dict(line.split('=',1) for line in x['rows'])
  assert props['Id']==name
  rows[name]=dict(expected_iid=iid,observed=props,match=props['ActiveState']=='active' and props['InvocationID']==iid and not props['Job'])
 return rows
def linked(units):
 links=[]
 for name,v in units.items():
  if not v.get('FragmentPath'): continue
  src=Path(v['FragmentPath']);canonical=src.resolve(strict=True)
  assert canonical.name==name and any(canonical.is_relative_to(p) for p in ['/etc/systemd','/usr/lib/systemd','/run/systemd','/var/lib/jetstreamer'])
  s=canonical.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_size<=1<<20 and not s.st_mode&0o022
  data=canonical.read_bytes()
  assert len(data)==s.st_size and canonical.lstat()==s and src.resolve(strict=True)==canonical
  signals=['qualification-264-114149276-retained-v1','horizon264-114149276-retained-disk-v1','accounts-state',*UNITS]
  links.append(dict(fragment=str(src),unit=name,path=str(canonical),sha256=sha(data),mentions=[n for n in signals if n.encode() in data]))
 return links
def validate(t,r,now):
 assert t['schema']==r['schema'] and set(t)==set(r)
 for k in ['boot_id','current_report','native_release','invocation_id','retirement_authorized','publication_authorized','selected_shards','reviewed_classifications','reviewed_unix_seconds','expires_unix_seconds']:
  assert json.dumps(t[k],sort_keys=True)==json.dumps(r[k],sort_keys=True),k
 assert r['reviewed_unix_seconds']<=now<r['expires_unix_seconds']-HEADROOM
 assert isinstance(r['reviewer'],str) and r['reviewer'].strip()
 assert r['owner_invocations'] and all(re.fullmatch('[0-9a-f]{32}',v) for v in r['owner_invocations'].values())
 assert set(r['inventory'])==set(t['inventory'])
 refs=set()
 for name,cat in r['inventory'].items():
  assert cat['conclusion']=='no-selected-shard-consumer' and cat['unresolved']==[],name
  sources=cat['sources'];assert sources and all(a in sources for a in t['inventory'][name]['sources'])
  assert isinstance(cat['entries'],list) and len(cat['entries'])<=16384
  for v in cat['entries']:
   assert v['identity'].strip() and v['basis'].strip() and v['relationship'] in ('historical-readonly-metadata','inactive-no-trigger','disjoint-current-owner','no-candidate-reference')
   assert type(v['source_index']) is int and 0<=v['source_index']<len(sources)
  for sr in sources:
   key=sr['path'],sr['sha256']
   if key not in refs:bound(sr);refs.add(key)
 assert len(refs)<=128
 for u in r['inactive_original_definitions']:
  assert u['unit'] in UNITS and Path(u['path']).name==u['unit'] and u['no_queued_or_indirect_activation'] is True and re.fullmatch('[a-f0-9]{64}',u['sha256'])

def capture(report):
 start=int(time.time())
 assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT
 g,m=metadata(); r=bound(report);assert r['controls']==m['controls']
 assert re.fullmatch(str(D)+'/horizon-foundation-seven-lane-v[0-9]+/completion.json',report['path']) and int(Path(report['path']).parent.name.split('-v')[-1])>=1001
 fleet=bound(r['fleet']);assert fleet['observer_sha256']==r['observer']['sha256']
 from datetime import datetime
 cut=int(datetime.fromisoformat(fleet['sampled_at_utc']).timestamp())
 assert cut<=start<cut+1800-HEADROOM,'insufficient observation headroom'
 os.mkdir(OUT,0o700)
 sources={n:save(OUT,n,v) for n,v in [('lineage',g),('prior-owners',m)]}
 sys=['/usr/bin/systemctl','--system','--no-pager','--plain','--full']
 user=['/usr/sbin/runuser','-u','ubuntu','--','/usr/bin/env','XDG_RUNTIME_DIR=/run/user/1000','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus','/usr/bin/systemctl','--user','--no-pager','--plain','--full']
 q={}
 for name,prefix in [('system',sys),('user1000',user)]:
  for verb in ['list-units','list-unit-files','list-jobs','list-timers','list-sockets','list-paths']:
   q[name+'-'+verb]=query(prefix+['--no-legend',verb,'--all'])
 units={}
 for u in UNITS:
  x=query(sys+['show','--all','--property='+PROPS,u],True);q[u]=x
  obj=dict(v.split('=',1) for v in x['rows']);assert obj['Id']==u
  units[u]=obj
  if obj['LoadState']=='loaded':q[u+'-reverse']=query(sys+['list-dependencies','--reverse','--all',u])
 assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT
 sources['owner_checks']=save(OUT,'owner-checks',dict(prior_owners_and_timers=inspect_managers(sys,m),complete_current_owner_view_verified=False))
 sources['activation']=save(OUT,'activation',dict(boot_id=BOOT,started=start,queries=q,system=units,links=linked(units),finished=int(time.time())))
 sources['report']=report
 sources['retry_source']=save(OUT,'retry-source',retry())
 review=template(g,m,sources,start,cut)
 print(json.dumps(dict(template=save(OUT,'template',review),evidence=sources,approval=False),indent=2))
def retry():
 p=Q/'independent_review/source_review.py';assert sha(p.read_bytes())=='f01c838a84d75a1b6ac834ec67d61ec20a4869f5343a8ada1ed556e87ceeb6b9'
 return runpy.run_path(str(p))['review']()['retry']
def template(g,m,s,t,cut):
 cats=['system_and_user_services_jobs_timers_paths_sockets','on_success_failure_templates_generators_and_environment','gent_queue_retry_and_scheduled_registrations','sealed_prepared_launches_and_delayed_prehooks','native_owner_guard_auxiliary_and_retained_mounts','kernel_handles_namespaces_and_message_queues','reproduction_and_failed_generation_metadata']
 src=[['activation','lineage'],['activation','lineage'],[],['retry_source','lineage'],['prior-owners','report','owner_checks','activation'],['lineage'],['lineage']]
 checks=['both managers, registered jobs and indirect triggers','all aliases, templates, generators, wrappers, environment, watchers','current owner local schedule and application queues','actual staged launches, delayed actions and retry roots','current IIDs, guards, auxiliaries and mount owners against historical list','transport, pending descriptor transfers and queue routes','failed generation, seven retained inputs and four classifications']
 inv={k:dict(sources=[s[n] for n in ss],entries=[],conclusion=None,unresolved=[check]) for k,ss,check in zip(cats,src,checks,strict=True)}
 return dict(schema='foundation-264-original-independent-staging-review-v2',reviewer=None,boot_id=BOOT,invocation_id=IID,current_report=s['report'],native_release=m['native_release'],selected_shards=list(range(4)),reviewed_classifications=[dict(shard=x['shard'],acceptance=x['acceptance']) for x in g['selected_temporary_shards']],owner_invocations=None,inventory=inv,reviewed_unix_seconds=t,expires_unix_seconds=min(cut,t)+1800,retirement_authorized=False,publication_authorized=False,inactive_original_definitions=[])
if __name__=='__main__':
 assert __debug__ and os.geteuid()==0
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build-sha',required=True);p.add_argument('--role',choices=('proof','check'),required=True);p.add_argument('--validate',nargs=3);p.add_argument('--report',nargs=2);p.add_argument('--folder');a=p.parse_args()
 assert bool(a.validate) != bool(a.report)
 if a.role=='check':
  K=CHECK
  HEADROOM=330
 assert re.fullmatch('[0-9a-f]{64}',a.build_sha) and int(a.build_sha,16)
 BUILD=ref(K/'control/build/accepted.json',a.build_sha)
 if a.validate:
  folder,th,rh=a.validate;assert re.fullmatch('original-264-review-staging-v[0-9]+-dec12-v[0-9]+',folder)
  t=bound(ref(A/folder/'template.json',th));r=bound(ref(A/folder/'independent-staging.json',rh))
  g,m=metadata()
  assert t['native_release']==m['native_release'] and bound(t['current_report'])['controls']==m['controls']
  assert any(bound(item).get('review_build')==BUILD for item in t['inventory']['native_owner_guard_auxiliary_and_retained_mounts']['sources'])
  validate(t,r,int(time.time()));print('Schema and evidence references valid. Independent controller decision remains required.')
 else:
  assert a.folder and re.fullmatch('original-264-review-staging-v[0-9]+-dec12-v[0-9]+',a.folder)
  OUT=A/a.folder;capture(ref(*a.report))
