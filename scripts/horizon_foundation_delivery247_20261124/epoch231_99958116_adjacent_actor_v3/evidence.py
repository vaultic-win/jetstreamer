"""Re-read both real guarded results. Only the complete actor verdict can qualify startup."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'inputs.py'))
C,N,M,H,V,I,R=(X[k] for k in ('C','N','M','H','V','I','R'))
P=runpy.run_path(str(HERE/'prepare.py'))
L=runpy.run_path(str(HERE/'lifecycle.py'))
S=runpy.run_path(str(HERE/'startup.py'))
VIEW,REHEARSAL=C['PHASES']


def target(phase):
    assert phase==REHEARSAL
    return C['KITS'][phase]/('verified-drain.json' if phase==VIEW else 'accepted-actor.json')


def event(row,unit,iid):
    assert row['_PID']=='1' and row['_UID']=='0' and row['UNIT']==unit and row['INVOCATION_ID']==iid
    assert row['MESSAGE'].endswith('Deactivated successfully.') and row['_BOOT_ID']==C['BOOT'].replace('-','')
    assert row['__CURSOR'].startswith('s=')


def proof_fields(proof,s,attempt):
    phase=s['phase']
    iid,pid=attempt['invocation_id'],attempt['pid']
    private=attempt['private_mount_namespace']
    H['validate_proof'](proof,s,attempt['scope_sha256'],iid,pid,private)
    assert proof['guarded_token']==attempt['guarded_token'] and proof['node_exec_binding']==s['node_exec_binding']
    V['scratch_policy'](proof['scratch_mount'],96<<30)
    node=s['node_exec_binding']
    old,new=proof['node_exec_mount_before'],proof['node_exec_mount']
    H['file_mounts']([node],[old],False)
    N['validate_exec_mount'](node,new)
    stable=lambda row:{k:v for k,v in row.items() if k not in ('flags','optional')}
    assert stable(old)==stable(new)
    assert old['mount_id'] not in {r['mount_id'] for r in proof['before']+proof['after']}
    assert len(proof['after'])==len(proof['before'])==(18 if phase==VIEW else 20)
    assert all('noexec' in r['flags'] for r in proof['after'])


def closure(phase,closed,iid,pid,token):
    L['closure_policy'](closed,iid,pid,phase)
    assert closed['rows']==closed['after_guard']==R['ABSENT']
    timer=token['guard_timer']
    assert closed['actual_guard_deadline_usec']==timer['next_elapse_monotonic_usec']
    assert all(timer[k]==v for k,v in closed['armed_at_producer_drain'].items())
    assert 8_000_000<=timer['next_elapse_monotonic_usec']-timer['observed_monotonic_usec']<=11_000_000
    name=C['GUARDS'][phase].removesuffix('.service')+'.timer'
    escaped=''.join(c if c.isalnum() and c.isascii() else '_'+format(ord(c),'02x') for c in name)
    argv=['/usr/bin/busctl','get-property','org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/'+escaped,
          'org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic']
    assert timer['typed_deadline_query']==closed['pre_stop_timer']['typed_deadline_query']==argv
    assert sorted(closed['armed_at_producer_drain'])==['ActiveState','Id','InvocationID','Unit']
    assert timer['observed_monotonic_usec']<=closed['pre_stop_timer']['observed_monotonic_usec']
    assert closed['pre_stop_timer']['observed_monotonic_usec']<=closed['final_stop_started_monotonic_usec']


def fit_policy(pricing,request):
    budget=C['budget'](request['phase'])
    assert request['phase']==REHEARSAL
    assert request['release']==P['J']['module']()['RELEASE']
    assert pricing['control_pair']['activation']==request['activation']
    assert pricing['budget']==request['budget']==budget
    pair,fit=pricing['control_pair'],pricing['fit']
    X['A']['REPAIR']['report_fields'](pair,request['report'])
    assert pricing['census']!=X['A']['REPAIR']['OLD_ROSTER']
    assert pricing['controller_placement']==dict(before_and_after_price=list(range(128)),
         pinned_after_price=budget['cpus'],ram_bytes=512<<20,swap_bytes=0,
         fitter=X['A']['REPAIR']['FITTER'],fit_without_exclusions=True)
    assert pair['scope_bindings']['roster_release']==request['release']
    assert all(pair['scope_bindings'][k]==v for k,v in request['active_controls'].items())
    assert pair['peer264']['closed']==request['admission_controller']['verified264']
    assert pair['publication_authorized'] is False and fit['registered_controller_227'] is None
    assert fit['cpus']==budget['cpus'] and fit['siblings']==budget['siblings']
    assert fit['ram_bytes']==budget['ram_bytes'] and fit['persistent_bytes']==budget['home_bytes']
    assert {'hard_ram','available_ram','disk'}<=set(fit['margins']) and min(fit['margins'].values())>=0
    assert pricing['minimum_free_bytes']>0 and M['digest'](pricing['census']['sha256'])


def check(ref,phase,current,p,node,read=M['bound'],raw=M['stable']):
    kit=C['KITS'][phase]
    d=read(C['exact'](ref,target(phase)))
    pin=current['profile']
    C['accepted'](phase,d,pin,node)
    assert d['guarded_profile']==p['lifecycle']
    request=read(C['exact'](d['request'],kit/'request.json'))
    assert request['phase']==phase and request['schema']=='foundation-231-99958116-retry-guarded-exec-request-v3'
    for key in ('operator_hashes','history','parent_confirmation','negative','eof','scope_confirmation',
                'profile','image_plan','production_sources','active_controls','prerequisite_hashes',
                'release','rejection_source','admission_controller'):
        assert current[key]==request[key]
    assert d['previous_actor']==request['previous_actor']==current['previous_actor']==C['ORIGINAL_ACCEPTED']
    assert d['parent_view']==request['parent_view']==current['parent_view']==C['VIEW_VERIFIED']
    assert request['activation']==current['activation']
    assert request['parent_route']==d['parent_route']==current['parent_route']
    assert request['prerequisite_hashes']==X['PREREQUISITES']
    assert request['parent_confirmation']==C['CONFIRMED']
    assert request['negative']==p['workerless_fixture'] and request['eof']==p['zero_frame_eof_fixture']
    assert set(request['operator_hashes'])==set(X['paths'](Path('/')))
    assert request['production_sources']=={name:request['operator_hashes'][name] for name in C['ACTOR_FILES']}
    assert len(request['helpers'])==24
    assert request['helpers']==read(C['ORIGINAL_REQUEST'])['helpers']|{name:v[1] for name,v in P['J']['HELPERS'].items()}
    assert request['helpers']==current['helpers']
    assert not set(request['helpers'])&set(request['operator_hashes'])
    seal='deployment-seal-receipt.json'
    runtime=d['runtime_seals']
    assert set(runtime)=={'metadata','production'}
    ctl_members=request['operator_hashes']|request['helpers']|{'request.json':d['request']['sha256']}
    meta={Path(request[k]['path']).name:request[k]['sha256'] for k in ('profile','rejection_source','image_plan')}
    for binding,root,expected in ((d['controller_seal'],kit,ctl_members),(runtime['metadata'],C['STATE'],meta),
                                  (runtime['production'],C['ACTORS'],request['production_sources']),
                                  (d['image_seal'],C['STATE']/'images',{'jetstreamer-node':C['NODE_SHA']})):
        doc=read(C['exact'](binding,root/seal))
        P['seal_fields'](doc,root,expected)
    assert doc['plan_sha256']==request['image_plan']['sha256']
    assert read(C['exact'](request['image_plan'],C['STATE']/'image-plan.json'))==P['image'](p)
    assert read(pin)==p
    assert d['parent_view']==request['parent_view'] and d['rejection_source']==current['rejection_source']
    assert d['scope_confirmation']==current['scope_confirmation']==C['EVIDENCE']
    assert request['replay_admitted'] is request['publication_authorized'] is False
    assert d['producer_absence']==R['ABSENT']
    assert d['production_sources']==request['production_sources']
    assert d['actor']['sha256']==request['operator_hashes']['view.py' if phase==VIEW else 'startup.py']
    assert d['retained_root']['path']==str(kit/'consumed-fixture-root')
    scope=read(C['exact'](d['scope'],kit/'admitted/startup.json'))
    assert C['sha'](C['encode'](scope))==d['scope']['sha256']
    assert scope['production_profile']==pin and scope['node_exec_binding']==node and scope['actor']==d['actor']
    assert scope['parent_view']==d['parent_view'] and scope['admission']==d['admission']
    assert scope['rejection_source']==request['rejection_source'] and scope['production_sources']==request['production_sources']
    a=S['authorize'](phase,scope,p,read)
    assert a['full_roster_fit']==d['fit'] and a['accepted_observation']==request['report']
    assert a['native_release']==request['release'] and a['request']==d['request']
    assert a['root_identity']==[d['retained_root']['device'],d['retained_root']['inode']]
    pricing=read(C['exact'](d['fit'],kit/'admitted/full-roster-fit.json'))
    fit_policy(pricing,request)
    j=P['J']['module']()
    pair=pricing['control_pair']
    j['archived'](pair,request['report'],request['activation'],read)
    assert a['native_census']==pricing['census']
    assert read(C['exact'](a['producer_absence'],kit/'admitted/producer-absence.json'))==d['producer_absence']
    source=read(C['exact'](a['source_containment'],kit/'admitted/source-containment.json'))
    P['J']['fields'](j,request['report'],pair,request['activation'],source['current_tip'],read)
    assert M['digest'](source['current_tip'],40) and M['digest'](request['revision'],40)
    assert source==dict(revision=request['revision'],current_tip=source['current_tip'],
        operator_hashes=request['operator_hashes'],production_sources=request['production_sources'],
        runtime_seals=runtime,parent_confirmation=C['EVIDENCE'],verified264=request['admission_controller']['verified264'],
        publication_authorized=False)
    assert len(a['root_identity'])==2 and all(type(v) is int and v>0 for v in a['root_identity'])
    iid,pid=d['invocation_id'],d['pid']
    assert type(pid) is int and pid>1 and d['guard_invocation']!=iid
    assert M['digest'](d['guard_invocation'],32)
    assert d['owner']==dict(Id=d['unit'],InvocationID=iid,MainPID=str(pid),ActiveState='active',
        AllowedCPUs='16' if phase==VIEW else '16-19',MemoryMax=str(C['budget'](phase)['producer_memory_bytes']),
        MemorySwapMax='0',ControlGroup='/system.slice/'+d['unit'])
    event(d['producer_pid1'],d['unit'],iid)
    event(d['initial_guard_pid1'],d['guard_unit'],d['guard_invocation'])
    journal=read(C['exact'](d['guard_journal'],kit/'guard-pid1.json'))
    assert all(row['_PID']=='1' and row['UNIT']==d['guard_unit'] for row in journal)
    assert {row['INVOCATION_ID'] for row in journal if row.get('INVOCATION_ID')}=={d['guard_invocation']}
    assert [row for row in journal if row.get('MESSAGE','').endswith('Deactivated successfully.')]==[d['initial_guard_pid1']]
    assert d['initial_guard_pid1']['__CURSOR']!=d['producer_pid1']['__CURSOR']
    observed=read(C['exact'](d['attempt'],kit/'stdout'))
    assert observed['schema']=='foundation-231-parent-parser-attempt-v2'
    assert observed['scope_sha256']==d['scope']['sha256']
    for key in ('unit','invocation_id','pid','profile','actor','phase','node_exec_binding','bootstrap_proof','guarded_token','private_mount_namespace'):
        assert observed[key]==d[key]
    assert observed['same_pid_exec_attempted'] is observed['privileges_dropped'] is observed['source_mounts_noexec'] is True
    assert observed['worker_started'] is observed['replay_started'] is observed['publication_authorized'] is False
    assert observed['argv']==scope['argv']==[node['path'],C['PROBE']]
    assert d['stderr']==C['ref'](kit/'stderr',C['sha'](C['STDERR']))
    assert raw(d['stderr']['path'])==C['STDERR']
    proof=read(C['exact'](d['bootstrap_proof'],kit/'bootstrap-proof'/(iid+'.json')))
    proof_fields(proof,scope,observed)
    token=read(C['exact'](d['guarded_token'],kit/'tokens'/iid/'guard-admission.json'))
    plan=read(C['exact'](d['guard_plan'],kit/'guard-plan.json'))
    sample_ref=C['exact'](d['guard_sample'],kit/'guard'/('sample-'+d['guard_invocation']+'.json'))
    sample=read(sample_ref)
    assert sample['guard_invocation_id']==d['guard_invocation']
    assert token['guard_sample_readable']['sha256']==sample_ref['sha256']
    assert token['guard_plan_readable']['sha256']==d['guard_plan']['sha256']
    assert sample==read(token['guard_sample_readable']) and plan==read(token['guard_plan_readable'])
    assert plan==C['guard_plan'](phase,iid,pricing['minimum_free_bytes'])
    R['T']['validate_sample'](sample,dict(invocation=iid,pid=pid),d['unit'],d['guard_plan'],C['GUARD'])
    S['guard_token'](phase,token,sample,plan,scope,iid,pid,token['guard_timer']['observed_monotonic_usec'])
    final=read(C['exact'](d['physical_closure'],kit/'physical-closure.json'))
    closure(phase,final,iid,pid,token)
    assert read(C['exact'](d['terminal'],kit/'terminal.json'))==final['retained_terminal']
    return d
