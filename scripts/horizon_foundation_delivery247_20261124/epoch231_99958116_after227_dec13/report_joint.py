"""Joint E231/E229 reporting metadata. Import does not observe or publish anything."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import os
import re
import runpy

if not __debug__:raise RuntimeError("assertions required")
if 'PEERS' not in globals():
    HERE=Path(__file__).resolve().parent
    def module(folder,name):return runpy.run_path(str(HERE.with_name(folder)/name))
    PEERS={'231':runpy.run_path(str(HERE/'peer231.py')),
           '229':module('epoch229_99001853_postincident_enrollment_v5','peer229.py')}
    BRIDGE=module('epoch231_99958116_production_dec13','peer227.py')
    CACHE=module('epoch231_99958116_production_dec13','source_cache.py')
    E227=module('epoch227_98265248_reporting_v7','report.py')

KEY='retained231_229_after227_dec13'
ROLES=('native','collector','fleet')
WORKER='scripts/horizon_foundation_delivery247_20261124/'
GATE=WORKER+'epoch229_99001853_postincident_enrollment_v5/source_gate.py'
VERIFY_SOURCES={'231':WORKER+'epoch231_99958116_enrollment_dec13/verify_private.py',
                '229':WORKER+'epoch229_99001853_postincident_enrollment_v5/verify_private.py'}
SOURCE_CACHE=WORKER+'epoch231_99958116_production_dec13/source_cache.py'
QUALIFIED=PEERS['231']['QUALIFIED']
assert QUALIFIED==PEERS['229']['QUALIFIED']
UNITS={e:[f'qa-foundation-{e}-{slot}-retained-private-verification-{tag}.service',
           f'foundation-{e}-{slot}-retained-verification-dispatch-{tag}.service',
           f'foundation-{e}-{slot}-retained-verification-collect-{tag}.service']
       for e,slot,tag in (('231',99958116,'dec13-v2'),('229',99001853,'v5'))}
UNITS['229'].append('foundation-229-99001853-retained-strict-prefix-v5.service')
NOTES=('phase_notes','waiting_notes','closed_progress','operator_work')
once,exact,pin=(E227[k] for k in ('once','exact','pin'))


def activation(qualified,transition,registrations):
    """A successful dispatcher transition can precede the first new replay."""
    assert set(registrations) in (set(),{'231'},{'231','229'})
    occupied=set()
    for e,values in registrations.items():
        assert set(values)=={'registration','watcher'}
        for name,key in (('registration','REG'),('watcher','WATCH')):
            r=exact(values[name],PEERS[e][key])
            assert r['path'] not in occupied
            occupied.add(r['path'])
    return dict(schema='foundation-231-229-joint-after227-report-activation-v1',
                qualified=exact(qualified,QUALIFIED),transition=exact(transition,BRIDGE['INSTALL']),
                registrations=deepcopy(registrations),publication_authorized=False)


def explicit(a):
    assert a==activation(a['qualified'],a['transition'],a['registrations'])
    return a


def registered(c,e):
    return KEY in c and str(e) in c[KEY]['activation']['registrations']


def recorded(c,exists=os.path.lexists):
    assert bool(exists(BRIDGE['INSTALL']))==(KEY in c)
    for e,p in PEERS.items():
        for k in ('REG','WATCH'):
            assert bool(exists(p[k]))==registered(c,e),('actual registration and watcher required',e,k)


def authenticate(a,read,ref,git,tip):
    transition=read(a['transition'])
    revision=transition['operator_revision']
    assert all(re.fullmatch('[0-9a-f]{40}',v) and int(v,16) for v in (revision,tip))
    git('merge-base','--is-ancestor',revision,tip)
    path=BRIDGE['INSTALL'].parent/'source_gate.py'
    binding=ref(path)
    raw=path.read_bytes()
    assert binding==pin(path,sha256(raw).hexdigest())
    for rev in (revision,tip):
        assert git('show',rev+':'+GATE)==raw
        assert sha256(git('show',rev+':'+SOURCE_CACHE)).hexdigest()=='1cf0842082ad7dfac6455151d785c564d6bb53cbbc1df0db1e3ad1fa693af9e7'
    gate=dict(__file__=str(path),__name__='review_only_joint_gate')
    exec(compile(raw,str(path),'exec'),gate)
    x=read(a['qualified'])['scope_bindings']
    fast=CACHE['batched'](CACHE['corpus'](x,read,tip),git)
    result=gate['qualified'](a['qualified'],read,fast,tip)
    accepted=result['builds']
    intent=BRIDGE['metadata'](a['transition'],transition,read,a['qualified'],result['contract']['compiler_controls'],
            accepted['native'],binding['sha256'],'1cf0842082ad7dfac6455151d785c564d6bb53cbbc1df0db1e3ad1fa693af9e7')
    refs=[]
    for phase,entry in intent['links'].items():
        sr=transition['scopes'][phase];scope=read(sr)
        BRIDGE['checked_link'](entry['retained_path'],entry['previous'])
        for field,side in [('handback_unit','replacement'),('collection_unit','collector')]:
            BRIDGE['checked_link'](BRIDGE['SYSTEM']/scope[field],entry[side])
        once(refs,[sr,transition['seals'][phase],scope['actor'],scope['gate'],scope['cache'],
                   scope['worker_scope'],scope['worker_actor'],*scope['old_members']])
    assert ref(path)==binding and result['proof']['checked_tip']==tip
    return result,refs


def new_claim(e,link,read,qualified):
    entry=PEERS[e]
    registration,watcher=link['registration'],link['watcher']
    row=entry['claim'](read(exact(registration,entry['REG'])),read)
    watched=entry['watcher'](row,registration,watcher,read)
    assert row['qualified_controls']==qualified and row['profile']==entry['PROFILE']
    release=read(row['dispatch_release'])
    x=read(qualified)['scope_bindings']
    assert release['native_builds']==dict(roster=x['native'],collector=x['collector'],fleet=x['fleet'])
    assert release['native_release']==x['roster_release']
    evidence=[registration,watcher,row['profile'],row['admission'],row['dispatch_release'],row['guard_plan'],
              row['active_guard'],row['guard_release_fit'],row['launch_token']]
    return dict(registration=registration,watcher=watcher,claim=row,manager=watched['watcher'],evidence=evidence)


def verification(e,entry,qualified,read,ref):
    p=PEERS[e]
    if e=='231':
        installation=read(entry['watcher'])['private_verification_installed']
        exact(installation,p['VERIFY']/'installation.json')
    else:
        installation=ref(p['STATE']/'verification-installation.json')
    inst=read(installation)
    assert inst['admission_issued'] is inst['publication_authorized'] is False
    scope=exact(inst['scope'],p['VERIFY']/'dispatch-scope.json')
    release=entry['claim']['dispatch_release']
    proof=[installation,scope]
    doc=read(scope)
    assert doc['producer']==p['UNIT'] and doc['guarded_replay_profile']==p['PROFILE']
    assert doc['actor']==inst['actor']==ref(p['VERIFY']/'verify-private.py')
    assert doc['handback_unit']==UNITS[e][1] and doc['collection_unit']==UNITS[e][2]
    assert doc['publication_authorized'] is False
    assert doc['verification_roster']==read(qualified)['scope_bindings']['native']
    if e=='231':
        assert doc['roster_release']==release
    else:
        assert inst['qualified_controls']==qualified and inst['release']==release
        assert inst['schema']=='foundation-229-v5-private-verification-installation'
        verifier=exact(inst['verification_release'],p['VERIFY']/'verification-release.json')
        assert doc['roster_release']==verifier and inst['strict_automatic'] is False
        assert read(verifier)['producer_release']==release and read(verifier)['actor']==doc['actor']
        binding=ref(p['STATE']/'producer-binding.json')
        assert read(binding)==dict(schema='foundation-229-v5-verification-producer-binding',
            registration=entry['registration'],producer_invocation=entry['claim']['invocation_id'],
            verification_release=verifier,publication_authorized=False)
        proof+=[verifier,binding]
    return dict(installation=installation,scope=scope,evidence=proof)


def review(a,read,ref,git,tip,authenticate=authenticate):
    explicit(a)
    result,refs=authenticate(a,read,ref,git,tip)
    x=read(a['qualified'])['scope_bindings']
    transition=read(a['transition'])
    controls=result['contract']['compiler_controls']
    assert controls['activation']['installation']==transition['old_installation']
    assert x['retained227_controls']==controls['activation']['qualified']
    assert result['proof']['checked_tip']==tip and not result['proof']['publication_authorized']
    builds={r:x[r] for r in ROLES}
    for k in ROLES:
        build=result['builds'][k]
        assert read(builds[k])==build and build['tests_passed'] is True
        assert ref(build['artifact']['path'])==build['artifact']
        drain=read(x['drains'][k])
        assert drain['invocation_id']==build['invocation_id']
        assert drain['physically_drained'] is True and drain['pid1_success']==build['pid1_success']
    shared=once([a['qualified'],a['transition']],[*builds.values(),x['roster_release'],x['source_policy'],
        x['contract'],*x['drains'].values(),transition['old_installation'],transition['intent'],
        *transition['units'].values(),*refs])
    claims={}
    iids=set()
    for e,link in a['registrations'].items():
        entry=new_claim(e,link,read,a['qualified'])
        entry['verification']=verification(e,entry,a['qualified'],read,ref)
        verifier=read(entry['verification']['scope'])['actor']
        for role in ('native','fleet'):
            assert result['builds'][role]['source_hashes'][VERIFY_SOURCES[e]]==verifier['sha256']
        assert VERIFY_SOURCES[e] not in result['builds']['collector']['source_hashes']
        assert read(entry['watcher'])['artifact']==result['builds']['collector']['artifact']
        once(entry['evidence'],[*entry['verification']['evidence'],verifier])
        for iid in (entry['claim']['invocation_id'],entry['manager']['InvocationID']):
            assert iid not in iids
            iids.add(iid)
        claims[e]=entry
    for item in shared+[r for row in claims.values() for r in row['evidence']]:
        assert ref(item['path'])==item
    return dict(qualified=a['qualified'],transition=a['transition'],scopes=transition['scopes'],
                original227=controls['activation'],proof=result['proof'],builds=builds,tip=tip,
                artifacts={k:result['builds'][k]['artifact'] for k in ROLES},
                release=x['roster_release'],shared=shared,claims=claims,publication_authorized=False)


def install(c,a,checked):
    assert KEY not in c and E227['registered'](c)
    explicit(a)
    assert checked['original227']==c[E227['KEY']]['activation']
    assert checked['qualified']==a['qualified'] and checked['transition']==a['transition']
    assert set(checked['claims'])==set(a['registrations'])
    assert checked['publication_authorized'] is False
    fields=('live_diagnostics','verification_states','evidence_additions',*NOTES)
    old={k:deepcopy(c[k]) for k in fields if k in c}
    old['controls']={k:c[k+'_acceptance'] for k in ROLES}
    assert old['controls']==c[E227['KEY']]['review']['builds']
    out=deepcopy(c)
    out[KEY]=dict(previous=old,activation=deepcopy(a),review=deepcopy(checked))
    out.update({k+'_acceptance':checked['builds'][k] for k in ROLES})
    for e in ('212','227','229','231','264','266'):
        refs=out['evidence_additions'].setdefault(e,[])
        once(refs,checked['shared'])
        if e not in checked['claims']:continue
        claim=checked['claims'][e]
        once(refs,claim['evidence'])
        assert a['registrations'][e]=={k:claim[k] for k in ('registration','watcher')}
        assert claim['registration']!=out['live_diagnostics'][e]
        out['live_diagnostics'][e]=claim['registration']
        out['verification_states'][e]=str(PEERS[e]['VERIFY'])
        for f in NOTES:
            if f in out:out[f].pop(e,None)
    assert prior(out)==c
    return out


def prior(c):
    if KEY not in c:return c
    out=deepcopy(c)
    record=out.pop(KEY)
    old,checked=record['previous'],record['review']
    assert {r:out[r+'_acceptance'] for r in ROLES}==checked['builds']
    assert old['controls']==out[E227['KEY']]['review']['builds']
    out.update({r+'_acceptance':old['controls'][r] for r in ROLES})
    for field in ('live_diagnostics','verification_states','evidence_additions',*NOTES):
        if field in old:out[field]=old[field]
    return out


def configure(c,previous,tip,read):
    if KEY not in c:return previous
    checked=c[KEY]['review']
    assert checked['proof']['checked_tip']==checked['tip']==tip
    builds={k:read(v) for k,v in checked['builds'].items()}
    private=checked['proof']['private']
    assert all(v['source_revision']==private for v in builds.values())
    return dict(native_revision=private,collector_revision=private,fleet_revision=private,current_tip=tip,
        **{k+'_inputs':len(v['source_hashes']) for k,v in builds.items()},all_native_inputs_match_fleet_revision=True,
        all_compiled_inputs_match_current_tip=True,all_compiled_inputs_at_same_paths=False,
        **{k+'_acceptance':v for k,v in checked['builds'].items()},original_227_source_equivalence=previous,
        exact_module_relocation=checked['proof'],qualified_controls=checked['qualified'])


def gate(c,plan):
    if KEY not in c:return
    review=c[KEY]['review']
    for e in ('212','227','229','231','264','266'):
        once(plan['gates'][e]['evidence'],review['shared'])
    for e,claim in review['claims'].items():
        p=PEERS[e]
        row,=[x for x in plan['diagnostics'] if x['epoch']==int(e)]
        assert row['launch_receipt']==claim['registration']
        assert row['unit']==p['UNIT'] and row['invocation_id']==claim['claim']['invocation_id']
        g=plan['gates'][e];once(g['evidence'],claim['evidence'])
        assert g['state'] in ('staged-admissible','blocked-qualification','failed-needs-repair')
        if g['state']=='staged-admissible':
            if e=='231':
                g['next_action']='Check replay through slot 99,958,116, full PoH for 38,742 positions and strict overlap for 30,675 positions.'
            else:
                g['next_action']='Check replay through slot 99,001,853, full PoH for 23,385 positions and strict predecessor overlap.'
        else:g['next_action']='Reconcile the producer exit and guard drain, then require independent PoH and strict overlap evidence.'
        once(plan['tracked_units'],[p['UNIT'],p['WATCHER'],*UNITS[e]])


def fleet(c,plan,observed,result):
    """Cross-check current units before exposing any reduced historical membership view."""
    if KEY not in c:return
    checked=c[KEY]['review']
    assert result['sampled_at_utc']==observed['recorded_at_utc'] and result['publication_authorized'] is False
    for e,current in checked['claims'].items():
        epoch=int(e);p=PEERS[e];r=current['claim']
        launch=current['registration']
        assert launch==c['live_diagnostics'][e]==c[KEY]['activation']['registrations'][e]['registration']
        assert c['verification_states'][e]==str(p['VERIFY'])
        row,=[x for x in plan['diagnostics'] if x['epoch']==epoch]
        status,=[x for x in result['diagnostics'] if x['epoch']==epoch]
        sample,=[x for x in observed['diagnostic_replays'] if x['range']==e+'-'+e]
        assert row['launch_receipt']==launch==pin(status['launch_receipt'],status['launch_receipt_sha256'])
        assert row['unit']==r['unit']==sample['producer_unit']==p['UNIT']
        assert row['invocation_id']==r['invocation_id']==sample['expected_producer_invocation_id']==status['launch_invocation_id']
        active=[x for x in result['active'] if x['epoch']==epoch]
        assert status['live'] is bool(active)
        if active:
            item,=active
            assert sample['status']=='observed' and sample['observation']['invocation_binding_stable'] is True
            assert item['phase']=='diagnostic-qualification' and item['ordinary_replay_claim'] is False
            assert item['scope_first_epoch']==item['scope_last_epoch']==epoch and item['scratch_path']==str(p['ROOT'])
            assert pin(item['launch_receipt'],item['launch_receipt_sha256'])==launch
            unit=item['producer']
            assert unit==result['unit_census'][p['UNIT']]
            assert (unit['Id'],unit['InvocationID'],unit['MainPID'])==(p['UNIT'],r['invocation_id'],str(r['main_pid']))
            assert [unit[k] for k in ('ActiveState','SubState','NRestarts')]==['active','running','0']
        else:assert sample['status']=='unavailable'
        assert all(v in plan['gates'][e]['evidence'] for v in checked['shared']+current['evidence'])


def historical(c,result):
    """Only remove explicitly replaced active epochs from earlier membership checks."""
    if KEY not in c:return result
    return dict(result,active=[row for row in result['active'] if not registered(c,row['epoch'])])


def joint_base(report,read):
    """Return the E227 membership view and evidence. The actual cut and resource data stay intact."""
    doc=read(report)
    config,observed,result=(read(doc[k]) for k in ('configuration','observer','fleet'))
    assert (result['observer_receipt'],result['observer_sha256'])==(doc['observer']['path'],doc['observer']['sha256'])
    assert doc['controls']=={k:config[k+'_acceptance'] for k in ROLES}
    plan=read(pin(result['plan'],result['plan_sha256']))
    actual=dict(completion=doc,configuration=config,observer=observed,fleet=result)
    if KEY not in config:return actual,None
    record=config[KEY];a=explicit(record['activation']);checked=record['review']
    old=prior(config)
    assert install(old,a,checked)==config
    bindings=read(a['qualified'])['scope_bindings']
    assert checked['builds']==doc['controls']=={k:bindings[k] for k in ROLES}
    assert checked['release']==bindings['roster_release']
    assert read(a['transition'])['qualified_controls']==a['qualified']
    assert read(a['transition'])['old_installation']==checked['original227']['installation']
    for e,references in a['registrations'].items():
        entry=new_claim(e,references,read,a['qualified'])
        stored=checked['claims'][e]
        assert all(entry[k]==stored[k] for k in ('claim','watcher','registration','manager'))
        assert all(item in stored['evidence'] for item in entry['evidence'])
    fleet(config,plan,observed,result)
    subset=historical(config,result)
    E227['fleet'](old,plan,observed,subset)
    return dict(actual,configuration=old,fleet=subset),dict(activation=a,review=checked,report=report,
        controls=doc['controls'],sampled_at_utc=result['sampled_at_utc'],publication_authorized=False)


def measurements(c,rows,read):
    if KEY not in c:return
    checked=c[KEY]['review']
    for e in (212,227,264,266):
        row=rows[e]
        history={k:row[k] for k in ('qualified_cut_controls','current_roster_release','qualified_control_plan') if k in row}
        row.update(before_joint231_229_controls=history,qualified_cut_controls=checked['builds'],
            current_roster_release=checked['release'],qualified_control_plan=checked['qualified'])
    row=rows[227]
    assert row['verification_installation']==checked['original227']['installation']
    row.update(verification_dispatch_transition=checked['transition'],verification_dispatch_scopes=checked['scopes'])
    for e,entry in checked['claims'].items():
        p=PEERS[e];row=rows[int(e)]
        if 'interrupted_checkpoint' in row:
            history=row['interrupted_checkpoint']
        else:history={k:row.pop(k) for k in ('registration','profile','verification_installation','verification_scopes',
            'automatic_verifier_installed','failed_peer_incident','interrupted_verifier_credited') if k in row}
        assert row.get('launch',entry['registration'])==entry['registration']
        row.update(interrupted_checkpoint=history,registration=entry['registration'],launch=entry['registration'],
            profile=p['PROFILE'],preflight=p['PREFLIGHT'],worker=entry['claim']['worker'],
            terminal_watcher=entry['watcher'],guard_plan=entry['claim']['guard_plan'],
            automatic_verifier_installed=True,verification_installation=entry['verification']['installation'],
            verifier_scope=entry['verification']['scope'],qualified_cut_controls=checked['builds'],
            current_roster_release=checked['release'],qualified_control_plan=checked['qualified'],
            replay_dispatch_release=entry['claim']['dispatch_release'],
            full_poh_positions=38742 if e=='231' else 23385,strict_overlap_positions=30675 if e=='231' else 15636,
            strict_automatic=e=='231',
            interrupted_registration=c[KEY]['previous']['live_diagnostics'][e],publication_authorized=False)


def current(e,row):
    key=str(e)
    if key not in PEERS:return False
    p=PEERS[key]
    return row.get('unit')==p['UNIT'] or row.get('profile')==p['PROFILE'] or row.get('run_root')==str(p['ROOT'])


def historical_claim(c,e,record,observed):
    """Prove the exact older receipt and the new observation independently."""
    if not registered(c,e):return False
    e=str(e)
    assert record==c[KEY]['previous']['live_diagnostics'][e]
    row=c[KEY]['review']['claims'][e]
    assert row['registration']==observed['launch_receipt']==c['live_diagnostics'][e]!=record
    assert observed['epoch']==int(e)
    assert observed['unit']==row['claim']['unit']==PEERS[e]['UNIT']
    assert observed['invocation_id']==row['claim']['invocation_id']
    return True


def prior_bindings(c,bindings):
    """Historic operator notes concern the interrupted owners only."""
    if KEY not in c:return bindings
    result=deepcopy(bindings)
    for e,r in c[KEY]['review']['claims'].items():
        assert result['live_diagnostics'][e]==r['registration']
        assert result['verification_states'][e]==str(PEERS[e]['VERIFY'])
        for k in NOTES:
            if k in result:result[k].pop(e,None)
    return result


def current_rows(c,rows):
    """Isolate the actual invocation before earlier writers annotate their historical chain."""
    if KEY not in c:return {}
    current={}
    for e,entry in c[KEY]['review']['claims'].items():
        key=int(e)
        row=rows[key]
        assert row.get('launch',entry['registration'])==entry['registration']
        if 'registration' in row:assert row['registration']==entry['registration']
        current[key]=row
        rows[key]={}
    return current


def restore_rows(c,rows,current,read):
    if KEY not in c:
        assert not current
        return
    assert set(current)==set(map(int,c[KEY]['review']['claims']))
    for key,actual in current.items():
        history=rows[key]
        assert history['registration']==c[KEY]['previous']['live_diagnostics'][str(key)]
        assert history['interrupted_verifier_credited'] is False and history['failed_peer_incident']
        assert 'interrupted_checkpoint' not in actual
        rows[key]=dict(actual,interrupted_checkpoint=history)
    measurements(c,rows,read)


def dispatch227(phase,registration,scope_ref,scope,dispatch_ref,doc,iid,closed,ref,read):
    """Reporting follows the new dispatcher while the old, sealed worker keeps its own scope."""
    directory=BRIDGE['NEW'](BRIDGE['NAMES'][phase])
    installation=ref(BRIDGE['INSTALL'])
    installed=read(installation)
    assert installed['schema']=='foundation-epoch227-98265248-dispatch-installed-after231-229-dec13-v1'
    assert installed['worker_unchanged'] is installed['collector_unchanged'] is True
    assert installed['admission_issued'] is installed['publication_authorized'] is False
    assert dispatch_ref==ref(directory/f'dispatch-{iid}.json')
    assert doc['installation']==installation and doc['closure']==closed
    assert doc['scope']==installed['scopes'][phase]==ref(directory/'dispatch-scope.json')
    new=read(doc['scope'])
    assert new['installation']==installed['old_installation']
    assert read(new['installation'])['scopes'][phase]==scope_ref==new['worker_scope']
    assert new['actor']==doc['actor']==pin(directory/'verify-private.py',BRIDGE['ACTOR'])
    assert doc['actor']==ref(directory/'verify-private.py')
    assert new['producer_launch']==registration==scope['producer_launch']
    assert new['worker_actor']==scope['actor'] and scope['actor']['sha256']==BRIDGE['OLD']
    assert new['phase']==scope['phase']==phase and new['publication_authorized'] is False
    assert new['qualified_controls']==installed['qualified_controls']==ref(QUALIFIED)
    assert new['native_release']==installed['native_release']==read(new['qualified_controls'])['scope_bindings']['roster_release']


def closed_terminal(e,row,registration,terminal):
    p=PEERS[str(e)]
    assert terminal['launch']==registration==exact(registration,p['REG'])
    assert terminal['invocation_id']==row['invocation_id']
    assert terminal['unit']==row['unit']==p['UNIT'] and terminal['epoch']==int(e)
    assert terminal['publication_authorized'] is False
    assert terminal['producer_drained'] is terminal['guard_drained'] is True
    if terminal['state']=='checkpoint-verified':
        assert terminal['last_slot']==row['terminal_slot'] and terminal['failure'] is None
    else:
        assert terminal['state']=='failed-needs-repair' and terminal['failure']


def verifier_launch(e,claim,launch,terminal,verify,ref,read):
    p=PEERS[str(e)]
    assert verify==p['VERIFY'] and launch['owner']['Id']==UNITS[str(e)][0]
    assert launch['terminal']==terminal==ref(p['STATE']/'terminal.json')
    iid=launch['owner']['InvocationID']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16) and iid!=claim['invocation_id']
    assert launch['admission']==ref(verify/'admission.json')
    admission=read(launch['admission'])
    assert admission['terminal']==terminal and admission['publication_authorized'] is False
    assert admission['scope']==ref(verify/'dispatch-scope.json')
    scope=read(admission['scope'])
    assert scope['guarded_replay_profile']==p['PROFILE'] and admission['actor']==scope['actor']
    assert admission['actor']==ref(verify/'verify-private.py') and admission['verifier']==scope['reader']
    assert scope['verifier_cpus']==([16,17,18,19] if str(e)=='231' else [0,1])
    assert read(terminal)['invocation_id']==claim['invocation_id']
    assert read(terminal)['launch']==ref(p['REG'])
