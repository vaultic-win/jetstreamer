"""Admit only against a genuine post-launch E212, E264 and staged E253 generation."""
import hashlib
from pathlib import Path
import re
import runpy
import time

HERE = Path(__file__).resolve().parent
LOCAL = HERE.name == 'epoch266_115174703_source_qualification'
GATES = HERE.with_name('epoch264_114156709_after212_dispatch_v1') if LOCAL else HERE
PREVIOUS = HERE.with_name('epoch212_91692166_namespace') if LOCAL else HERE
TR = runpy.run_path(str(GATES/'transition.py'))
S = TR['GATE']
B = runpy.run_path(str(PREVIOUS/'staged253.py'))
P = runpy.run_path(str(HERE/'pricing.py'))
Q, I, D = B['Q'], B['I'], B['D']
pin, exact, hex_id = S['pin'], S['exact'], S['hex_id']
OLD = B['ORIGINAL']
assert OLD['registration'] == TR['REGISTRATION']
V, DIAG = Q['V'], Q['OBSERVATIONS']
STATE = V/'horizon212-91692166-retained-disk-dec13-v1'
VERIFY = V/'horizon212-91692166-retained-private-verification-v1'
OPERATOR = '05bd20fe92506bcf37acbc37790ff4843416637c'
UNIT = 'horizon-qualify-212-91692166-retained-disk-v1.service'
TERMINAL = 'epoch212-91692166-retained-disk-terminal-v1.service'
VERIFIER = 'foundation-212-91692166-retained-verification-dispatch-v1.service'
PROFILE = pin(STATE/'profile.json','4d09c3bbb8f2334102dcdcf4930365d0372f80d1b042707178f0740b949301f8')
PREFLIGHT = pin(STATE/'preflight.json','58037abbb1d3b7261ab9ee843c27ff8221b4fec96ac763dde013467503d17d61')
SEALS = [pin(root/'deployment-seal-receipt.json',sha) for root,sha in (
    (STATE,'4391e11c66b80a99c72813d5b68c8388047db0529e6ccce998d00378bdf86929'),
    (STATE/'assets','73a0266e1a999572b448bc43d78c124cb5eae4ef38a15fc93e0636fcdd8cc075'))]
ANCHOR = pin(DIAG/'horizon-foundation-seven-lane-v1039/completion.json',
             '470ca449930a374e6c41f440717d50f8a63345f8d946e174613a6ce32dad1789')
EARLIER = pin(DIAG/'horizon-foundation-seven-lane-v1038/completion.json',
              'bb0fa4febfb00dfa91e65bbd331ac45ea8c1bd0b886863cba1352231ffec8632')
DIGESTS=(
    'd4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465',
    'c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678',
    'dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5',
    'aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4',
    '57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a',
    '8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0',
)
CLAIM='1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044'
CLAIM_IID = 'c3bb745e256642c9a1d7aa581ce7c88f'
KEYS = ('qualified','dispatch','handoff','registration')
PATHS = (S['BASE_DIR']/'qualified-controls.json', TR['NEW']/'verified-installation.json',
         STATE/'qualified-controls-handoff.json', STATE/'cadence-registration.json')


def arguments(qualified, dispatch, handoff, registration, completion253=None):
    values = [qualified,dispatch,handoff,registration]
    assert len(set(values)) == len(values)
    links = B['arguments'](OLD,DIGESTS,CLAIM,completion253)
    B['checked'](links)
    return dict({k:pin(p,v) for k,p,v in zip(KEYS,PATHS,values,strict=True)}, staged=links['staged'])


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
    assert binds['contract']==pin(S['BASE_DIR']/'contract.json','031490dde7b91014a526d31fa2292872dd54c632f19818c826961e05a271817a')
    assert binds['prepared']==pin(S['BASE_DIR']/'prepared-kits.json','5eca0bf060141c5f9015516e8956e00b7d8d2bfc9142f6b14a40c68b9f0a9f2d')
    assert binds['donor_controls']==pin(S['DONOR_DIR']/'qualified-controls.json','71d9fd2b1d830211d3fe334ff2a425b6f9ef1d2b22441eee0e7b227086d5389c')
    assert policy['staged']=={k:v for k,v in refs['staged'].items() if k!='completion'}
    compiled = S['merge']({r:read(exact(binds[r],S['kit'](r)/'accepted-build.json'))['source_hashes']
                            for r in S['ROLES']})
    assert len(compiled)==909 and len(policy['published'])==989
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
    return binds, result, transition


def registration_fields(reg):
    assert reg['schema']=='jetstreamer-historical-performance-launch-receipt-v1'
    assert reg['kind']=='epoch212-private-91692166-retained-disk-window'
    assert reg['unit']==UNIT and reg['epoch']==212 and reg['profile']==PROFILE
    assert reg['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v1'
    assert (reg['bootstrap_slot'],reg['first_replay_slot'],reg['target_slot'],reg['terminal_slot'])==(
        91635541,91635542,91692166,91692166)
    assert reg['launched'] is reg['entry_replay_requested'] is True
    assert reg['canonical_epoch_publication_authorized'] is reg['remote_mutations'] is reg['r2_mutations'] is False
    hex_id(reg['invocation_id'],32)
    assert type(reg['main_pid']) is int and reg['main_pid']>1
    assert type(reg['process_start_ticks']) is int and reg['process_start_ticks']>0
    assert reg['evidence']['units']==[dict(unit=UNIT,invocation_id=reg['invocation_id'],main_pid=reg['main_pid'],
        load_state='loaded',active_state='active',sub_state='running',restarts=0,result='success')]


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
    section = release['retained212_91692166']
    assert section['profile']==PROFILE and section['preflight']==PREFLIGHT
    assert section['launcher']==ref(STATE/'launch.py')
    for k, image in (('native',release['roster']),('fleet',release['fleet']),('collector',section['collector'])):
        assert image==result['builds'][k]['artifact']
    assert section['startup']==pin(STATE/'assets/disk_startup.py','adf015b5f8a72235b0c03894f996f72ff13568a43599aca2dacb4a29d94a02c8')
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
    reg = read(refs['registration'])
    registration_fields(reg)
    assert reg['dispatch_release']==hand['release'] and reg['private_verification_installed']==hand['installation']
    a = read(exact(reg['admission'],STATE/'admission.json'))
    assert a['admitted'] is True and a['publication_authorized'] is False
    assert a['dispatch_release']==hand['release'] and a['profile']==PROFILE and a['preflight']==PREFLIGHT
    assert a['private_verification_installed']==hand['installation']
    assert (a['first_slot'],a['last_slot'])==(reg['first_replay_slot'],reg['target_slot'])
    assert read(exact(reg['guard_plan'],STATE/'guard-plan.json'))['unit']==UNIT
    assert read(exact(reg['runner_plan'],STATE/'runner-plan.json'))['boot_id']==I['BOOT']
    token = read(reg['launch_token'])
    assert token['admission']==reg['admission'] and token['invocation_id']==reg['invocation_id']
    assert token['guard_plan']==reg['guard_plan'] and token['unit']==UNIT
    guard = read(exact(reg['guard_release_fit'],STATE/'guard-release-fit.json'))
    assert guard['invocation_id']==reg['invocation_id'] and guard['guard_plan']==reg['guard_plan']
    assert guard['publication_authorized'] is False
    startup = read(exact(guard['startup_release'],STATE/'startup-release.json'))
    ready = read(exact(startup['verified_ready'],STATE/'startup-ready-attested.json'))
    mount = read(exact(startup['verified_remount'],STATE/'startup-remount-attested.json'))
    worker = read(exact(startup['worker_execution_proof'],STATE/'worker-execution-proof.json'))
    assert ready['unit']==worker['unit']==UNIT
    assert ready['main_pid_start_ticks']==reg['process_start_ticks'] and ready['privileges_dropped'] is True
    assert ready['main_pid']==worker['producer_pid']==reg['main_pid']
    assert ready['producer_invocation_id']==reg['invocation_id']==worker['producer_invocation']
    assert worker['guard_release']==startup['published_sample'] and worker['copy_mount']==mount['exec_child']
    assert worker['copy']['sha256']==reg['worker']['sha256']
    assert worker['child_reaped'] is True and worker['initialize_request_sent'] is worker['replay_requested'] is False
    assert worker['returncode']==worker['stdin_bytes_sent']==worker['stdout_bytes']==worker['stderr_bytes']==0
    watcher = ref(STATE/'terminal-watcher.json')
    record = read(watcher)
    assert record['unit']==TERMINAL and record['registration']==refs['registration']
    assert record['artifact']==section['collector'] and record['private_verification_installed']==hand['installation']
    assert record['publication_authorized'] is False and record['watcher']['OnSuccess']==VERIFIER
    assert record['watcher']['ActiveState']=='active' and record['watcher']['AllowedCPUs']=='25'
    hex_id(record['watcher']['InvocationID'],32)
    return reg, watcher, record


def active212(registration, reg, observer, fleet):
    registration_fields(reg)
    row, = [r for r in fleet['active'] if r['epoch']==212]
    assert row['phase']=='diagnostic-qualification' and row['ordinary_replay_claim'] is False
    assert row['scope_first_epoch']==row['scope_last_epoch']==212 and row['scratch_path']==reg['run_root']
    assert registration==pin(row['launch_receipt'],row['launch_receipt_sha256'])
    producer = row['producer']
    assert producer==fleet['unit_census'][UNIT] and producer['Id']==UNIT
    assert producer['InvocationID']==reg['invocation_id'] and producer['MainPID']==str(reg['main_pid'])
    assert (producer['ActiveState'],producer['SubState'],producer['NRestarts'])==('active','running','0')
    item, = [o for o in observer['diagnostic_replays'] if o['range']=='212-212']
    assert item['producer_unit']==UNIT and item['expected_producer_invocation_id']==reg['invocation_id']
    assert item['status']=='observed' and item['observation']['invocation_binding_stable'] is True
    claim, = [d for d in fleet['diagnostics'] if d['epoch']==212]
    assert claim['live'] is True and claim['launch_invocation_id']==reg['invocation_id']
    assert pin(claim['launch_receipt'],claim['launch_receipt_sha256'])==registration
    return row


def report_lineage(report, read):
    """Require consecutive completed observations back through the real staged-delivery cut."""
    path = Path(report['path'])
    match = re.fullmatch('horizon-foundation-seven-lane-v([1-9][0-9]+)',path.parent.name)
    assert match and path==DIAG/path.parent.name/'completion.json'
    current = int(match[1])
    assert current>=1040
    ref = report
    for version in range(current,1038,-1):
        root = DIAG/('horizon-foundation-seven-lane-v'+str(version))
        doc = read(exact(ref,root/'completion.json'))
        cfg = read(exact(doc['configuration'],root/'reporting-config.json'))
        obs = read(exact(doc['observer'],DIAG/('horizon-resume-observer-20261120-v'+str(version)+'.json')))
        exact(doc['fleet'],root/'fleet.json')
        assert doc['controls']=={r:cfg[r+'_acceptance'] for r in S['ROLES']}
        if version==1039:
            assert ref==ANCHOR and cfg['previous_completion']==EARLIER
            assert doc['controls']==B['expected'](B['arguments'](OLD,DIGESTS,CLAIM)['staged'])
            assert doc['fleet']['sha256']=='aab79effe934ac45df63affe1b6afa95fb73244147ff10ddea49201e1e8af356'
            assert cfg['staged_delivery253']==dict(claim=B['arguments'](OLD,DIGESTS,CLAIM)['staged']['claim'])
            assert obs['cadence']['next_routine_observation_not_before_utc']=='2026-12-13T09:37:05Z'
            break
        ref = cfg['previous_completion']
        prior = read(exact(ref,DIAG/('horizon-foundation-seven-lane-v'+str(version-1))/'completion.json'))
        assert cfg['previous_fleet']==prior['fleet']
        cadence = obs['cadence']
        assert pin(cadence['previous_sample'],cadence['previous_sample_sha256'])==prior['observer']
        last = read(prior['observer'])['recorded_at_utc']
        assert cadence['previous_sample_recorded_at_utc']==last
        assert Q['timestamp'](obs['recorded_at_utc'])>=Q['timestamp'](last)+1800
        assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced'] is True
    return current


def activation(config, refs, binds, result, transition, reg, watcher):
    joint = config['joint_91692166']
    builds = {r:binds[r] for r in S['ROLES']}
    assert joint['activation']==dict(builds=builds,release=binds['roster_release'],**{k:refs[k] for k in KEYS})
    rv = joint['review']
    tip = hex_id(rv['tip'],40)
    assert rv['proof']==dict(result['proof'],checked_tip=tip)
    assert rv['artifacts']=={k:b['artifact'] for k,b in result['builds'].items()}
    assert tip==config['after264_evidence']['review']['tip']==config['staged_controls253']['review']['tip']
    shared = [refs['qualified'],binds['roster_release'],*[binds[k] for k in (
        'registry','source_policy','prepared','sealed','contract','donor_controls')]]
    for role, build in result['builds'].items():
        entry = rv['controls'][role]
        assert entry==dict(acceptance=binds[role],drain=binds['drains'][role],build=build['native_build'],launch=build['launch'])
        shared.extend([entry[k] for k in ('acceptance','drain','build','launch')])
    assert len(shared)==len(rv['shared']) and all(r in rv['shared'] for r in shared)
    assert rv['264']['installed'] is True and rv['264']['report']==transition
    assert rv['264']['verified_installation']==refs['dispatch']
    assert rv['264']['worker_scope']==TR['ORIGINAL'] and rv['264']['worker_collector']==OLD['collector']
    assert rv['253']['original_controls']==B['expected'](refs['staged'])
    shipment = config['staged_delivery253']
    assert shipment==config['staged_controls253']['activation']['shipment'] and shipment['claim']==refs['staged']['claim']
    assert len(shipment)==len(rv['253']['evidence']) and all(v in rv['253']['evidence'] for v in shipment.values())
    assert config['live_diagnostics']['212']==rv['212']['registration']==refs['registration']
    assert config['verification_states']['212']==str(VERIFY)
    live = rv['212']
    assert (live['handoff'],live['profile'],live['preflight'],live['watcher'])==(refs['handoff'],PROFILE,PREFLIGHT,watcher)
    assert live['release']==reg['dispatch_release'] and live['installation']==reg['private_verification_installed']
    assert live['invocation']==reg['invocation_id']
    assert all(r in live['evidence'] for r in [*SEALS,refs['handoff'],refs['registration'],watcher])
    for e in ('212','253','264'):
        assert all(r in config['evidence_additions'][e] for r in shared+rv[e]['evidence'])
    return tip


def report_fields(report, refs, binds, result, transition, reg, watcher, read, now):
    version = report_lineage(report,read)
    completed = read(report)
    observer, fleet, config = (read(completed[k]) for k in ('observer','fleet','configuration'))
    tip = activation(config,refs,binds,result,transition,reg,watcher)
    active = active212(refs['registration'],reg,observer,fleet)
    staged = refs['staged']
    row = B['sample'](fleet,staged,read)
    B['configured253'](config,staged,row,read)
    assert sorted(r['epoch'] for r in fleet['active'])==([212,253,264] if row else [212,264])
    # The earlier proof expects exactly E264 and the staged delivery. Only after proving
    # E212 separately, give that earlier checker its original slice of the same report.
    prior = dict(fleet,active=[r for r in fleet['active'] if r is not active])
    def previous_view(r):
        return prior if r==completed['fleet'] else read(r)
    incident = I['report_incident'](completed,previous_view,OLD['registration'],row)
    deadline = Q['report_fields'](report,OLD,completed,observer,prior,config,read,now,
                                   {k:binds[k] for k in S['ROLES']},row)
    return dict(version=version,deadline=deadline,reviewed_tip=tip,incident=incident,
                sampled_at_utc=observer['recorded_at_utc'])


def validate(refs, report, tree, read, ref, success):
    assert refs==arguments(*[refs[k]['sha256'] for k in KEYS],refs['staged'].get('completion',{}).get('sha256'))
    prior = Q['current_sources'](tree,OLD,read,ref,success)
    tip = prior['checked_source']
    staged = B['controls253'](refs['staged'],read,success,tip,ref)
    launch = B['delivery'](refs['staged'],read)
    assert launch['owner']['InvocationID']==CLAIM_IID
    if 'completion' in refs['staged']:
        success(B['UNIT'],CLAIM_IID,read(refs['staged']['completion'])['pid1_success'],I['BOOT'])
    binds, result, transition = exact_controls(refs,read,ref,success,tip)
    reg, watcher, handler = handoff212(refs,binds,result,read,ref,tip)
    verified = report_fields(report,refs,binds,result,transition,reg,watcher,read,time.time())
    D.git('merge-base','--is-ancestor',transition['installed_tip'],verified['reviewed_tip'])
    D.git('merge-base','--is-ancestor',verified['reviewed_tip'],tip)
    assert Q['origin']()==tip
    return dict(verified,report=report,activation=refs,original=prior,staged253=staged,
                scope_bindings=binds,proof=result['proof'],roster=result['release']['roster'],
                watcher=watcher,watcher_invocation=handler['watcher']['InvocationID'],
                producer_invocation=reg['invocation_id'],publication_authorized=False)


def current212(census, refs, pair, read):
    assert census['active_hourly_212_registration']==refs['registration']
    reg = read(refs['registration'])
    registration_fields(reg)
    assert reg['invocation_id']==pair['producer_invocation']
    watch = read(pair['watcher'])
    assert watch['registration']==refs['registration'] and watch['watcher']['InvocationID']==pair['watcher_invocation']
    for name, owner in ((UNIT,dict(InvocationID=reg['invocation_id'],MainPID=str(reg['main_pid']))),
                        (TERMINAL,watch['watcher'])):
        actual = census['owners'][name]
        row = actual['systemd']
        assert row['Id']==name and row['ControlGroup']=='/system.slice/'+name
        assert row['ActiveState']=='active' and row['MainPID']==owner['MainPID']
        assert row['InvocationID']==owner['InvocationID']
        assert actual['process_start_ticks']>0
        if name==UNIT:
            assert actual['process_start_ticks']==reg['process_start_ticks']
        else:
            assert row['AllowedCPUs']==owner['AllowedCPUs']=='25'
    assert VERIFIER not in census['owners']


def fresh(census, now):
    assert 0<=now-census['recorded_unix_seconds']<90


def check_fit(census, fit, report, read, cpus, ram, disk, pair, props):
    fresh(census,time.time())
    refs = pair['activation']
    links = dict(OLD,staged=refs['staged'])
    assert pair['report']==report and pair['scope_bindings']['roster_release']==read(refs['qualified'])['scope_bindings']['roster_release']
    assert read(pair['scope_bindings']['roster_release'])['roster']==pair['roster']
    current212(census,refs,pair,read)
    Q['stage264'](census,OLD['registration'],read)
    B['stage253'](census,links,read)
    I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    assert fit['registered_controller_227'] is None
    P['reconcile'](census,fit,report,read,cpus,ram,disk)
    fresh(census,time.time())
    return fit
