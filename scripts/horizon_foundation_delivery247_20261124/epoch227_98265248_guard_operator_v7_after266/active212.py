"""Authenticate E212's distinct active retry, retaining the failed first launch and all owners."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import time

if not __debug__:
    raise RuntimeError('Assertions must be enabled')

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'post264.py'))
LOCAL=HERE.name=='epoch266_115174703_after212_controls'
J=runpy.run_path(str((HERE.with_name('epoch266_115174703_source_inhibited_v3') if LOCAL else HERE)/'joint.py'))
TR=runpy.run_path(str(HERE.with_name('epoch264_114156709_after212_dispatch_v2')/'transition_runner.py'
                      if LOCAL else HERE/'retry_transition.py'))
S=TR['GATE']
B,P,Q,I,D,OLD,V,DIAG=(J[k] for k in ('B','P','Q','I','D','OLD','V','DIAG'))
pin,exact,hex_id=(S[k] for k in ('pin','exact','hex_id'))
STATE=V/'horizon212-91692166-retained-disk-dec13-v2'
VERIFY=V/'horizon212-91692166-retained-private-verification-v2'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2')
OPERATOR='da88478f5ffc3e5d175349cff8c372e5d25c7776'
PUBLISHED='988471172819056f4a9212a34295b48549abe345'
UNIT='horizon-qualify-212-91692166-retained-disk-v2.service'
GUARD='horizon-212-91692166-retained-disk-protective-v2'
TERMINAL='epoch212-91692166-retained-disk-terminal-v2.service'
VERIFIER='foundation-212-91692166-retained-verification-dispatch-v2.service'
PROFILE=pin(STATE/'profile.json','7ccac78193418352a88366e050bcd837da1054f904002a1e39d1ea6fefb17bcb')
PREFLIGHT=pin(STATE/'preflight.json','971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1')
SEALS=[pin(root/'deployment-seal-receipt.json',sha) for root,sha in (
    (STATE,'99bc79811e885c915898b8b40944edcf5e345552d4ff5ea2b963da2ef63b720e'),
    (STATE/'assets','c67212db13104594a663d365ce4f5bc145893dcbd66e6061dada8bb4563e63aa'))]
FIRST=pin(DIAG/'horizon-foundation-seven-lane-v1041/completion.json','d7cde615bae896413cf83789c95a75e9567f88a9acfa84ecd9441145b3aaf10c')
CUT=pin(DIAG/'horizon-foundation-seven-lane-v1041/reporting-config.json','f67cb825bfb78072e092ad1fc2d0f058fe90ec84676ca81f6889d5c6e6227dcb')
KEYS=('qualified','dispatch','handoff','registration')
PATHS=(S['BASE_DIR']/'qualified-controls.json',TR['NEW']/'verified-installation.json',
       STATE/'qualified-controls-handoff.json',STATE/'cadence-registration.json')
WRITER='499bc5036605ce6109bcc3924a938da5d7c84bcb335eb0e1a2b84a3fb1823767'
assert S['PRIVATE']=='179b28a3591c21442e273c7aae15e14e0b5d82cb'
assert S['PRIOR_REF']==pin(J['PATHS'][0],J['ACTUAL'][0])
assert TR['PREVIOUS_REF']==pin(J['PATHS'][1],J['ACTUAL'][1])
assert TR['ORIGINAL']==J['TR']['ORIGINAL'] and TR['REGISTRATION']==OLD['registration']


def arguments(qualified,dispatch,handoff,registration,completion253=None):
    values=(qualified,dispatch,handoff,registration)
    assert len(set(values))==len(values) and set(values).isdisjoint(J['ACTUAL'])
    stages=J['arguments'](*J['ACTUAL'],completion253)['staged']
    return dict({k:pin(p,v) for k,p,v in zip(KEYS,PATHS,values,strict=True)},staged=stages)


def previous(refs):
    return J['arguments'](*J['ACTUAL'],refs['staged'].get('completion',{}).get('sha256'))


def check_refs(refs):
    assert refs==arguments(*[refs[k]['sha256'] for k in KEYS],refs['staged'].get('completion',{}).get('sha256'))


def batch_git(private, current, tip, git):
    """Scope one immutable raw Git read to this check. Every requested byte is authenticated."""
    cache = {}
    for revision, mapping in ((S['PRIVATE'],private),(hex_id(tip,40),current)):
        names = sorted(mapping)
        for offset in range(0,len(names),32):
            rows = names[offset:offset+32]
            assert all(Path(p).as_posix()==p and not Path(p).is_absolute() and '..' not in Path(p).parts
                       and not any(c in p for c in '\r\n:\0') for p in rows)
            raw = ''.join(revision+':'+p+'\n' for p in rows).encode()
            data = git('cat-file','--batch',raw=raw)
            index = 0
            for p in rows:
                end = data.index(b'\n',index)
                oid,kind,count = data[index:end].split()
                assert re.fullmatch(b'[0-9a-f]{40}',oid) and kind==b'blob' and count.isdigit()
                start = end+1
                end = start+int(count)
                assert data[end:end+1]==b'\n'
                blob = data[start:end]
                assert hashlib.sha1(b'blob '+count+b'\0'+blob,usedforsecurity=False).hexdigest().encode()==oid
                assert hashlib.sha256(blob).hexdigest()==mapping[p]
                cache[revision+':'+p] = blob
                index = end+1
            assert index==len(data)
    def lookup(*args):
        if len(args)==2 and args[0]=='show':
            return cache[args[1]]
        return git(*args)
    return lookup


def exact_controls(refs, read, ref, success, tip):
    doc = read(refs['qualified'])
    binds = doc['scope_bindings']
    assert doc == dict(schema=S['SCHEMA'],private=S['PRIVATE'],restored=S['RESTORED'],
                       scope_bindings=binds,admission_issued=False,publication_authorized=False)
    assert set(binds)==S['KEYS'] and binds['source_policy']==pin(S['BASE_DIR']/'source-policy.json',S['POLICY_SHA'])
    policy = read(binds['source_policy'])
    assert binds['contract']==pin(S['BASE_DIR']/'contract.json','609c1e99f88e6ad8d5eb6e2fe3c24f3f6d4075a7d317c2f0a06f0e852472b2c1')
    assert binds['prepared']==pin(S['BASE_DIR']/'prepared-kits.json','f92b4760403a169c79bcc8534b7cd70581599220b5eae0f8114931040d8fe11c')
    assert binds['donor_controls']==pin(S['DONOR_DIR']/'qualified-controls.json','d61e435c657f5e401d17c63ccd50aa9764eafa5c601c292fc81ea1f7e42bce5b')
    assert policy['staged']=={k:v for k,v in refs['staged'].items() if k!='completion'}
    compiled = S['merge']({r:read(exact(binds[r],S['kit'](r)/'accepted-build.json'))['source_hashes']
                            for r in S['ROLES']})
    assert len(compiled)==918 and len(policy['published'])==1005 and len(policy['aliases'])==18
    result = S['validate_controls'](binds,read,batch_git(compiled,policy['published'],tip,D.git),tip)
    history = read(binds['contract'])['history']
    for role, build in result['builds'].items():
        for record,drain_ref in ((build,binds['drains'][role]),(read(history[role]['acceptance']),history[role]['drain'])):
            drain = read(drain_ref)
            assert drain['invocation_id']==record['invocation_id'] and drain['pid1_success']==record['pid1_success']
            assert drain['physically_drained'] is True and drain['publication_authorized'] is False
            assert ref(record['artifact']['path'])==record['artifact']
            success(drain['unit'],drain['invocation_id'],drain['pid1_success'],I['BOOT'])
    transition = TR['evidence'](dict(bound=read,reference=ref),refs['dispatch']['sha256'])
    assert transition['controls']==binds
    actual = transition['additive_references']
    assert actual['verified_installation']==refs['dispatch'] and actual['qualified_controls']==refs['qualified']
    assert actual['registration']==OLD['registration'] and actual['worker_collector']==OLD['collector']
    D.git('merge-base','--is-ancestor',OPERATOR,tip)
    D.git('merge-base','--is-ancestor',transition['installed_tip'],tip)
    D.git('merge-base','--is-ancestor',PUBLISHED,tip)
    assert hashlib.sha256(D.git('show',transition['installed_tip']+':'+TR['PACKAGE']+'transition_runner.py')).hexdigest()==WRITER
    return binds, result, transition


def handoff212(refs, binds, result, read, ref, tip):
    for link in SEALS:
        seal = read(link)
        assert seal['destination']==str(Path(link['path']).parent) and seal['sealer_sha256']==S['SEALER']
        assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    hand = read(refs['handoff'])
    assert hand['producer_admitted'] is hand['publication_authorized'] is False
    check = hand['check']
    assert check['startup_scope_verified'] is True and check['worker_started'] is check['admission_issued'] is False
    release = read(exact(hand['release'],STATE/('dispatch-release-'+hand['release']['sha256']+'.json')))
    assert release['qualified_controls']==refs['qualified'] and release['controls_source_gate']==ref(STATE/'source_gate.py')
    assert release['boot_id']==I['BOOT'] and release['admission_issued'] is release['publication_authorized'] is False
    assert release['operator_revision']==hand['source_revision']
    D.git('merge-base','--is-ancestor',hex_id(hand['source_revision'],40),tip)
    assert release['native_builds']==hand['native_builds']==dict(roster=binds['native'],collector=binds['collector'],fleet=binds['fleet'])
    section = release['retained212_91692166_v2']
    assert section['profile']==PROFILE and section['preflight']==PREFLIGHT
    assert section['launcher']==ref(STATE/'launch.py')
    for k, image in (('native',release['roster']),('fleet',release['fleet']),('collector',section['collector'])):
        assert image==result['builds'][k]['artifact']
    assert section['startup']==pin(STATE/'assets/disk_startup.py','fcf10082ca70fa73f82626d91a143b2e2c99419c8b6f84892bf78c75430ffa39')
    assert section['startup']==ref(STATE/'assets/disk_startup.py')
    scope = read(exact(hand['scope'],VERIFY/'dispatch-scope.json'))
    installed = read(exact(hand['installation'],VERIFY/'installation.json'))
    sealed = read(exact(hand['verification_seal'],VERIFY/'deployment-seal-receipt.json'))
    assert installed['scope']==hand['scope'] and installed['actor']==scope['actor']==ref(VERIFY/'verify-private.py')
    assert installed['admission_issued'] is installed['publication_authorized'] is scope['publication_authorized'] is False
    assert scope['verification_roster']==binds['native'] and scope['roster_release']==hand['release']
    assert scope['producer']==UNIT and scope['verifier_cpus']==[20,21] and scope['guarded_replay_profile']==PROFILE
    assert sealed['sealer_sha256']==S['SEALER'] and sealed['destination']==str(VERIFY)
    assert sealed['publication_authorized'] is sealed['replay_launch_authorized'] is False
    assert len(sealed['members'])==4 and VERIFIER in installed['units']
    assert all(ref(VERIFY/k)==v for k,v in installed['units'].items())
    read(PROFILE)
    read(PREFLIGHT)
    assert hand['installation']==ref(VERIFY/'installation.json')
    D.git('merge-base','--is-ancestor',OPERATOR,hand['source_revision'])
    assert section['launcher']['sha256']=='36a4f96f29ac16927cd103c2e9327b0cdfe553ee9fc5738c45b36dde874556a7'
    assert scope['actor']['sha256']=='c98b30022afed680f3bb0140ce44ff7f9f2fe6fd730148aaf4aa25aced9ffe43'
    assert release['controls_source_gate']['sha256']=='c6ff012b85755f06d15cfaeb364bb89a7fc0382a28ccd1a5e16570143c7cf2df'
    assert check['mounts']==6 and check['held_inputs']==len(read(PROFILE)['readonly_bindings'])
    assert [len(read(link)['members']) for link in SEALS]==[13,6]
    return hand


def launch(refs,read,watch):
    c=read(refs['registration'])
    hand=read(refs['handoff'])
    assert c['schema']=='jetstreamer-historical-performance-launch-receipt-v1'
    assert c['kind']=='epoch212-private-91692166-retained-disk-retry-window'
    assert (c['epoch'],c['bootstrap_slot'],c['first_replay_slot'],c['target_slot'],c['terminal_slot'])==(212,91635541,91635542,91692166,91692166)
    assert c['unit']==UNIT and c['run_root']==str(ROOT) and c['profile']==PROFILE
    assert c['launched'] is c['entry_replay_requested'] is True
    assert c['canonical_epoch_publication_authorized'] is c['remote_mutations'] is c['r2_mutations'] is False
    iid,pid,ticks=hex_id(c['invocation_id'],32),c['main_pid'],c['process_start_ticks']
    assert iid!=J['IID'] and type(pid) is type(ticks) is int and pid>1 and ticks>0
    assert c['evidence']==dict(units=[dict(unit=UNIT,invocation_id=iid,main_pid=pid,load_state='loaded',
        active_state='active',sub_state='running',restarts=0,result='success')])
    profile=read(PROFILE)
    assert profile['worker']==c['worker'] and profile['node']['path']==c['node_path']
    assert profile['bootstrap_custody']==c['bootstrap_custody']
    for k,n in dict(admission='admission.json',guard_plan='guard-plan.json',runner_plan='runner-plan.json',
                    guard_release_fit='guard-release-fit.json',launch_token=f'tokens/{iid}/guard-admission.json').items():
        exact(c[k],STATE/n)
    a,g,r,f,t,s=[read(c[k]) for k in ('admission','guard_plan','runner_plan','guard_release_fit','launch_token','active_guard')]
    assert a['dispatch_release']==c['dispatch_release']==hand['release']
    assert a['private_verification_installed']==c['private_verification_installed']==hand['installation']
    assert a['admitted'] is True and a['publication_authorized'] is f['publication_authorized'] is False
    assert (a['epoch'],a['first_slot'],a['last_slot'])==(212,91635542,91692166)
    assert a['profile']==r['profile']==PROFILE and a['preflight']==PREFLIGHT and r['boot_id']==I['BOOT']
    assert r['unit']==t['unit']==g['unit']==UNIT and g['worker_root']==r['run_root']==str(ROOT)
    assert r['guard']==profile['guard'] and r['argv']==profile['argv']
    assert r['minimum_free_bytes']==g['minimum_free_bytes']==a['minimum_free_bytes']>0
    assert g['maximum_root_physical_bytes']==r['maximum_root_physical_bytes']==profile['disk_bytes_whole_tree']
    assert f['guard_plan']==t['guard_plan']==c['guard_plan'] and t['admission']==c['admission']
    assert f['roster']==a['roster'] and t['invocation_id']==g['invocation_id']==f['invocation_id']==iid
    exact(c['active_guard'],STATE/'guard-receipts'/('sample-'+hex_id(s['guard_invocation_id'],32)+'.json'))
    assert s['producer_invocation_id']==s['producer']['invocation_id']==iid and s['producer']['pid']==pid
    assert s['producer_stop_enabled'] is True and s['trip_reason'] is None and len(s['workers'])==1
    assert s['plan_sha256']==c['guard_plan']['sha256'] and s['guard_sha256']==profile['guard']['sha256']
    held=read(exact(f['startup_release'],STATE/'startup-release.json'))
    assert held['timer']['InvocationID']==hex_id(t['guard_timer_invocation'],32)
    ready=read(exact(held['verified_ready'],STATE/'startup-ready-attested.json'))
    assert ready['runner_sha256']=='fcf10082ca70fa73f82626d91a143b2e2c99419c8b6f84892bf78c75430ffa39'
    helpers={Path(m['name']).stem:m['sha256'] for m in read(SEALS[1])['members'] if m['name']!='disk_startup.py'}
    assert ready['asset_hashes']==helpers and len(helpers)==5
    m=read(exact(held['verified_remount'],STATE/'startup-remount-attested.json'))
    x=read(exact(held['worker_execution_proof'],STATE/'worker-execution-proof.json'))
    assert x['producer_mount_namespace']==m['private_mount_namespace'] and x['copy_mount']==m['exec_child']
    assert x['copy']['sha256']==profile['worker']['sha256'] and x['guard_release']==held['published_sample']
    assert x['child_reaped'] is True and x['initialize_request_sent'] is x['replay_requested'] is False
    assert x['returncode']==x['stdin_bytes_sent']==x['stdout_bytes']==x['stderr_bytes']==0
    approved=read(exact(held['worker_execution_approval'],STATE/'startup'/iid/'worker-execution-approved.json'))
    assert approved==dict(schema='foundation-212-worker-execution-approval-v1',unit=UNIT,producer_invocation=iid,
        runner_plan_sha256=c['runner_plan']['sha256'],source_proof=held['worker_execution_source'],approved=True)
    w=read(exact(watch,STATE/'terminal-watcher.json'))
    assert w['unit']==TERMINAL and w['registration']==refs['registration']
    assert w['artifact']==read(hand['native_builds']['collector'])['artifact']
    assert w['private_verification_installed']==hand['installation'] and w['publication_authorized'] is False
    owner=w['watcher']
    assert owner['ActiveState']=='active' and owner['AllowedCPUs']=='25' and owner['OnSuccess']==VERIFIER
    assert owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
    assert int(owner['MainPID'])>1 and hex_id(owner['InvocationID'],32)!=iid
    return dict(registration=refs['registration'],watcher=watch,invocation=iid,pid=pid,ticks=ticks,
                watcher_manager=owner,guard=c['guard_plan'],timer=t['guard_timer_invocation'],first_guard=c['active_guard'],
                startup=f['startup_release'],worker=held['worker_execution_proof'])


def sampled_owner(fleet,observer,live):
    row,=[r for r in fleet['active'] if r['epoch']==212]
    assert pin(row['launch_receipt'],row['launch_receipt_sha256'])==live['registration']
    manager=row['producer']
    assert manager==fleet['unit_census'][UNIT] and manager['Id']==UNIT and manager['ActiveState']=='active'
    assert manager['InvocationID']==live['invocation'] and manager['MainPID']==str(live['pid'])
    assert manager['SubState']=='running' and manager['NRestarts']=='0'
    checked,=[r for r in observer['diagnostic_replays'] if r['range']=='212-212']
    assert checked['producer_unit']==UNIT and checked['expected_producer_invocation_id']==live['invocation']
    assert checked['status']=='observed'
    # Keep the authenticated full census. The original E264-only projection receives its own lane list.
    return dict(fleet,active=[r for r in fleet['active'] if r is not row])


def activation(cfg,refs,binds,live,read):
    joint=cfg['joint_91692166']
    assert joint['activation']==dict(builds={k:binds[k] for k in S['ROLES']},release=binds['roster_release'],
                                    **{k:refs[k] for k in KEYS})
    rv=joint['review']
    first=rv['first_attempt']
    prev=read(CUT)['joint_91692166']
    assert first['cut']==CUT and first['activation']==prev['activation']
    assert first['startup_failure']==prev['review']['212']['startup_failure'] and first['failure']==J['PROOF']
    assert first['publication_authorized'] is first['replay_credit'] is False
    assert rv['264']['verified_installation']==refs['dispatch'] and rv['264']['worker_scope']==TR['ORIGINAL']
    assert rv['264']['installed'] is True and rv['264']['worker_collector']==OLD['collector']
    assert rv['253']['original_controls']==B['expected'](refs['staged'])
    assert cfg['live_diagnostics']['212']==refs['registration'] and cfg['verification_states']['212']==str(VERIFY)
    row=rv['212']
    assert (row['profile'],row['preflight'],row['handoff'])==(PROFILE,PREFLIGHT,refs['handoff'])
    assert row['prior']==J['PREV'] and row['prior_drain']==J['PREV_DRAIN']
    assert all(row[k]==live[k] for k in ('registration','watcher','invocation'))
    assert all(row[k]==read(refs['handoff'])[k] for k in ('release','installation','scope'))
    assert all(x in row['evidence'] for x in (CUT,J['PROOF'],*SEALS,live['watcher'],live['registration']))
    for e in ('212','253','264'):
        assert all(r in cfg['evidence_additions'][e] for r in rv['shared']+rv[e]['evidence'])
    assert rv['tip']==cfg['after264_evidence']['review']['tip']==cfg['staged_controls253']['review']['tip']
    return hex_id(rv['tip'],40)


def report_fields(report,refs,binds,result,transition,live,read,now,prior):
    version=J['report_lineage'](report,read)
    assert version>=1044 and read(FIRST)['configuration']==CUT
    if version==1041:
        assert report==FIRST
        return J['report_fields'](report,previous(refs),*prior,read,now)
    doc=read(report)
    cfg,observer,fleet=[read(doc[k]) for k in ('configuration','observer','fleet')]
    link=report
    for _ in range(version-1041):
        link=read(read(link)['configuration'])['previous_completion']
    assert link==FIRST
    tip=activation(cfg,refs,binds,live,read)
    review=cfg['joint_91692166']['review']
    assert review['proof']==dict(result['proof'],checked_tip=tip)
    assert review['264']['report']==transition and review['artifacts']=={k:b['artifact'] for k,b in result['builds'].items()}
    subset=sampled_owner(fleet,observer,live)
    row=B['sample'](fleet,refs['staged'],read)
    B['configured253'](cfg,refs['staged'],row,read)
    assert sorted(r['epoch'] for r in fleet['active'])==([212,253] if row else [212])
    closed264=H['report_owner'](OLD['registration'],read(OLD['registration']),subset,observer,cfg,read,row)
    incident=I['report_incident'](doc,lambda r:subset if r==doc['fleet'] else read(r),OLD['registration'],row,closed264)
    deadline=Q['report_fields'](report,OLD,doc,observer,subset,cfg,read,now,{k:binds[k] for k in S['ROLES']},row,closed264)
    return dict(version=version,deadline=deadline,reviewed_tip=tip,incident=incident,sampled_at_utc=observer['recorded_at_utc'],closed264=closed264)


def validate(refs,report,tree,read,ref,success):
    check_refs(refs)
    prior=Q['current_sources'](tree,OLD,read,ref,success)
    tip=prior['checked_source']
    staged=B['controls253'](refs['staged'],read,success,tip,ref)
    assert B['delivery'](refs['staged'],read)['owner']['InvocationID']==J['CLAIM_IID']
    if 'completion' in refs['staged']:
        success(B['UNIT'],J['CLAIM_IID'],read(refs['staged']['completion'])['pid1_success'],I['BOOT'])
    old=previous(refs)
    old_controls=J['exact_controls'](old,read,ref,success,tip)
    old_hand,failed=J['handoff212'](old,*old_controls[:2],read,ref,tip)
    J['historical_failure'](read)
    binds,result,transition=exact_controls(refs,read,ref,success,tip)
    assert binds['donor_controls']==old['qualified']
    handoff212(refs,binds,result,read,ref,tip)
    live=launch(refs,read,ref(STATE/'terminal-watcher.json'))
    verified=report_fields(report,refs,binds,result,transition,live,read,time.time(),(*old_controls,old_hand,failed))
    used=old_controls[2] if verified['version']==1041 else transition
    D.git('merge-base','--is-ancestor',used['installed_tip'],verified['reviewed_tip'])
    D.git('merge-base','--is-ancestor',verified['reviewed_tip'],tip)
    assert Q['origin']()==tip
    return dict(verified,report=report,activation=refs,original=prior,staged253=staged,
                scope_bindings=binds,proof=result['proof'],roster=result['release']['roster'],
                inhibited_212=failed,drain_212=J['PROOF'],failed_invocation=J['IID'],
                active212=live,publication_authorized=False)


def earlier(pair,refs,read):
    assert pair['failed_invocation']==J['IID'] and pair['drain_212']==J['PROOF']
    assert pair['inhibited_212']==J['failed_inert'](read(previous(refs)['handoff']),read)
    assert pair['publication_authorized'] is False


def live_owner(census,live):
    assert census['active_hourly_212_registration']==live['registration']
    producer=census['owners'][UNIT]
    watcher=census['owners'][TERMINAL]
    assert producer['process_start_ticks']==live['ticks']>0
    assert watcher['process_start_ticks']>0
    w=live['watcher_manager']
    for name,owner,iid,pid,cpus,ram in (
        (UNIT,producer,live['invocation'],str(live['pid']),{20,21,22,23},144<<30),
        (TERMINAL,watcher,w['InvocationID'],w['MainPID'],{25},2<<30)):
        m=owner['systemd']
        assert m['Id']==name and m['ActiveState']=='active' and m['ControlGroup']=='/system.slice/'+name
        assert m['InvocationID']==iid and m['MainPID']==pid
        assert m['MemoryMax']==str(ram) and m['MemorySwapMax']=='0' and P['mask'](m['AllowedCPUs'])==cpus
    g=census['periodic_guards']['212']
    assert g['unit']==GUARD+'.service' and g['timer']==GUARD+'.timer' and g['timer_invocation_id']==live['timer']
    assert g['plan']==live['guard'] and g['retained_guard_sample']==live['first_guard']
    assert g['producer']['Id']==UNIT and g['producer']['InvocationID']==live['invocation']
    assert g['producer']['MainPID']==str(live['pid'])
    latest=g['latest_guard_sample']
    p=Path(latest['path'])
    assert p.parent==STATE/'guard-receipts' and re.fullmatch(r'sample-[0-9a-f]{32}\.json',p.name)
    exact(latest,p)


def check_fit(census,fit,report,read,cpus,ram,disk,pair,props):
    J['fresh'](census,time.time())
    refs=pair['activation']
    check_refs(refs)
    binds=pair['scope_bindings']
    assert pair['report']==report and binds==read(refs['qualified'])['scope_bindings']
    assert read(binds['roster_release'])['roster']==pair['roster']
    earlier(pair,refs,read)
    forbidden={J['UNIT'],*J['IDLE'],J['GUARD']+'.timer'}
    assert forbidden.isdisjoint(census['owners']) and forbidden.isdisjoint(census['verification_handoffs'])
    assert forbidden.isdisjoint(row['unit'] for row in census['periodic_guards'].values())
    J['drained'](props,os.path.lexists,J['historical_failure'](read))
    active=pair['active212']
    assert active==launch(refs,read,active['watcher'])
    live_owner(census,active)
    H['live'](census,pair['closed264'],read,props)
    B['stage253'](census,dict(OLD,staged=refs['staged']),read)
    I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    assert fit['registered_controller_227'] is None
    P['reconcile'](census,fit,report,read,cpus,ram,disk)
    J['fresh'](census,time.time())
    return fit


def archived(pair,report,refs,read):
    check_refs(refs)
    assert pair['activation']==refs and pair['report']==report
    binds=read(refs['qualified'])['scope_bindings']
    assert pair['scope_bindings']==binds and pair['roster']==read(binds['roster_release'])['roster']
    earlier(pair,refs,read)
    J['historical_failure'](read)
    v=J['report_lineage'](report,read)
    assert v==pair['version'] and v>=1044
    doc=read(report)
    cfg,obs=read(doc['configuration']),read(doc['observer'])
    assert cfg['staged_delivery253']==cfg['staged_controls253']['activation']['shipment']
    assert cfg['staged_delivery253']['claim']==refs['staged']['claim']
    live=pair['active212']
    assert live==launch(refs,read,live['watcher'])
    if v==1041:
        assert report==FIRST and doc['configuration']==CUT
        old=cfg['joint_91692166']['activation']
        assert old['registration'] is None and all(old[k]==previous(refs)[k] for k in J['KEYS'])
        assert all(cfg['joint_91692166']['review']['212']['startup_failure'][k]==x for k,x in pair['inhibited_212'].items())
    else:
        assert activation(cfg,refs,binds,live,read)==pair['reviewed_tip']
        subset=sampled_owner(read(doc['fleet']),obs,live)
        staged=B['sample'](read(doc['fleet']),refs['staged'],read)
        assert pair['closed264']==H['report_owner'](OLD['registration'],read(OLD['registration']),subset,obs,cfg,read,staged)
    assert obs['recorded_at_utc']==pair['sampled_at_utc']
    assert obs['cadence']['next_routine_observation_not_before_utc']==pair['deadline']
    assert Q['timestamp'](pair['deadline'])==Q['timestamp'](pair['sampled_at_utc'])+1800
    return refs
