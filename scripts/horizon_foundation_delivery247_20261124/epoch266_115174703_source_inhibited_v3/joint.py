"""Admit only against a genuine failed-inert E212, E264 and staged E253 generation."""
import hashlib, json, os, stat
from pathlib import Path
import re
import runpy
import time

HERE = Path(__file__).resolve().parent
LOCAL = HERE.name == 'epoch266_115174703_source_inhibited_v3'
GATES = HERE.with_name('epoch264_114156709_after212_dispatch_v1') if LOCAL else HERE
PREVIOUS = HERE.with_name('epoch212_91692166_namespace_retry_v2') if LOCAL else HERE
TR = runpy.run_path(str(GATES/'transition_runner.py'))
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
KEYS = ('qualified','dispatch','handoff')
PATHS = (S['BASE_DIR']/'qualified-controls.json', TR['NEW']/'verified-installation.json',
         STATE/'qualified-controls-handoff.json')
ACTUAL = ('d61e435c657f5e401d17c63ccd50aa9764eafa5c601c292fc81ea1f7e42bce5b',
          'fec98ababc3740d399396835f76faaef3efc69303a42e43190bee699fc7e98e6',
          '9b5df99f1d4e22c50de3dd6a3ebb58945e29a24ce2fc429f5e9ccab8e5879bc4')
FAILED = pin(STATE/'failed-startup.json','029178b7c95f7c201fb706023839a315747ef2d542a9d3fa2501d4adf79b0d6a')
ADMISSION = pin(STATE/'admission.json','a2f4738c71286e933ce76bf1cb7958f97d83eb68979aac1bbeb54926aee4033b')
RUNNER = pin(STATE/'runner-plan.json','9cdd729fc182419c704f6558feb01058a6d996947710e71fa976913cb51785e6')
PREV = pin(V/'horizon212-91685157-retained-disk-dec12-v1/cadence-registration.json',
           'b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce')
PREV_VERIFY = V/'horizon212-91685157-retained-private-verification-v1'
PREV_DRAIN = pin(PREV_VERIFY/'verified-drain.json','5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b')
FAIL_ROOT=S['BASE_DIR'].parent/'212-91692166-boot-failure-v1039-dec13-v1'
PROOF=pin(FAIL_ROOT/'failure.json','4d93ec500a1e6c8db3aa3a10b96e4eac9b6e3a30c7e69a1c38fb71db51595f46')
PID1=pin(FAIL_ROOT/'pid1.jsonl','df962b55211aaa050927101b1fcf434e87a9f6c1dcc90a5b71e8ff6b49055690')
TRACE=pin(FAIL_ROOT/'failure.jsonl','9c7816d5ed29545a65e64125102e6581c69810962d0fcb296b2960adccaa18b4')
SCOPE='foundation212-91692166-retained-disk-startup-v1.scope'
IID = 'bcb86734f1ec4934bb6cd2bdb0bdc839'
GUARD = 'horizon-212-91692166-retained-disk-protective-v1'
IDLE = (TERMINAL, VERIFIER, VERIFIER.replace('dispatch','collect'),
        'qa-foundation-212-91692166-retained-private-verification-v1.service', GUARD+'.service')
ABSENT = ('cadence-registration.json','terminal-watcher.json','startup-release.json',
          'startup-ready-attested.json','startup-remount-attested.json','guard-plan.json',
          'guard-release-fit.json','worker-execution-proof.json','launch-token.json')


def arguments(qualified, dispatch, handoff, completion253=None):
    values = [qualified,dispatch,handoff]
    assert tuple(values) == ACTUAL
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


def failed_inert(hand,read):
    assert read(FAILED)==dict(publication_authorized=False,reason="TimeoutError('epoch 212 inert startup produced no readiness')")
    issue, runner, profile = read(ADMISSION), read(RUNNER), read(PROFILE)
    assert issue['admitted'] is True and issue['publication_authorized'] is False
    assert issue['epoch']==212 and (issue['first_slot'],issue['last_slot'])==(91635542,91692166)
    assert issue['dispatch_release']==hand['release'] and issue['private_verification_installed']==hand['installation']
    assert issue['profile']==runner['profile']==PROFILE and issue['preflight']==PREFLIGHT
    assert issue['minimum_free_bytes']==runner['minimum_free_bytes']>0
    assert runner['unit']==UNIT and runner['boot_id']==I['BOOT']
    assert runner['guard']==profile['guard'] and runner['argv']==profile['argv']
    return dict(failed_startup=FAILED,admission=ADMISSION,runner_plan=RUNNER)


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
    assert hand['source_revision']==OPERATOR
    return hand, failed_inert(hand,read)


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


def activation(config, refs, binds, result, transition, hand, failure):
    joint = config['joint_91692166']
    builds = {r:binds[r] for r in S['ROLES']}
    assert joint['activation']==dict(builds=builds,release=binds['roster_release'],registration=None,**{k:refs[k] for k in KEYS})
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
    live=rv['212']
    assert config['live_diagnostics']['212']==live['prior']==PREV and live['prior_drain']==PREV_DRAIN
    assert config['verification_states']['212']==str(PREV_VERIFY)
    assert live['registration'] is None and 'watcher' not in live and 'invocation' not in live
    assert (live['handoff'],live['profile'],live['preflight'])==(refs['handoff'],PROFILE,PREFLIGHT)
    assert live['release']==hand['release'] and live['installation']==hand['installation']
    assert live['scope']==hand['scope'] and live['operator_revision']==OPERATOR
    blocked = live['startup_failure']
    assert all(blocked[k]==v for k,v in failure.items())
    assert blocked['ready_observed'] is blocked['replay_credit'] is blocked['publication_authorized'] is False
    assert blocked['artifact']==pin(STATE/'assets/disk_startup.py','adf015b5f8a72235b0c03894f996f72ff13568a43599aca2dacb4a29d94a02c8')
    assert set(blocked['checked_source_mismatches'])=={'mount_namespace','worker_exec_probe'}
    assert all(r in live['evidence'] for r in [*SEALS,refs['handoff'],*failure.values()])
    for e in ('212','253','264'):
        assert all(r in config['evidence_additions'][e] for r in shared+rv[e]['evidence'])
    return tip


def report_fields(report, refs, binds, result, transition, hand, failure, read, now):
    version = report_lineage(report,read)
    completed = read(report)
    observer, fleet, config = (read(completed[k]) for k in ('observer','fleet','configuration'))
    tip = activation(config,refs,binds,result,transition,hand,failure)
    assert not any(x.get('producer_unit')==UNIT for x in observer['diagnostic_replays'])
    assert all(not x['live'] and pin(x['launch_receipt'],x['launch_receipt_sha256'])==PREV
               for x in fleet['diagnostics'] if x['epoch']==212)
    staged = refs['staged']
    row = B['sample'](fleet,staged,read)
    B['configured253'](config,staged,row,read)
    assert sorted(r['epoch'] for r in fleet['active'])==([253,264] if row else [264])
    incident = I['report_incident'](completed,read,OLD['registration'],row)
    deadline = Q['report_fields'](report,OLD,completed,observer,fleet,config,read,now,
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
    historical_failure(read)
    hand, failure = handoff212(refs,binds,result,read,ref,tip)
    verified = report_fields(report,refs,binds,result,transition,hand,failure,read,time.time())
    D.git('merge-base','--is-ancestor',transition['installed_tip'],verified['reviewed_tip'])
    D.git('merge-base','--is-ancestor',verified['reviewed_tip'],tip)
    assert Q['origin']()==tip
    return dict(verified,report=report,activation=refs,original=prior,staged253=staged,
                scope_bindings=binds,proof=result['proof'],roster=result['release']['roster'],
                inhibited_212=failure,drain_212=PROOF,failed_invocation=IID,publication_authorized=False)


def events212(link):
    p=Path(link['path'])
    st=p.lstat()
    assert p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and st.st_nlink==1
    assert stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o400 and 0<st.st_size<16384
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==link['sha256'] and st==p.lstat()
    return [json.loads(line) for line in raw.splitlines()]


def historical_failure(read):
    f=read(PROOF)
    assert f['schema']=='foundation-epoch212-91692166-retained-bootstrap-failure-v1'
    assert f['boot']==I['BOOT'] and f['unit']==UNIT and f['invocation_id']==IID
    assert f['exit_status']==1 and f['main_pid']==1879581 and f['physically_drained'] is True
    assert f['guard_released'] is f['replay_credit'] is f['worker_started'] is f['publication_authorized'] is False
    assert f['failed_at']=='disk_startup.py:300' and f['traceback']==TRACE and f['pid1']==PID1
    for link in [FAILED,ADMISSION,RUNNER,SEALS[1],pin(PATHS[2],ACTUAL[2])]:
        assert link in f['evidence'].values()
    events=[dict(x,message=x['MESSAGE']) for x in events212(PID1)]
    assert len(events)==4 and RUNNER['sha256'] in events[1]['MESSAGE']
    trace=events212(TRACE)
    assert all(t['_BOOT_ID']==I['BOOT'].replace('-','') and t['_SYSTEMD_UNIT']==UNIT and
               t['_SYSTEMD_INVOCATION_ID']==IID and t['_PID']==str(f['main_pid']) for t in trace)
    assert trace[-1]['MESSAGE']=='AssertionError' and f['expected_mount_helper'] in trace[-3]['MESSAGE']
    before,after=f['drain']
    assert before['at_ns']<after['at_ns'] and before['states']==after['states']
    assert before['cgroups_absent'] is after['cgroups_absent'] is True
    assert set(before['states'])=={UNIT,SCOPE,*IDLE,GUARD+'.timer'}
    def captured(name,keys):
        row=dict(before['states'][name],Id=name)
        return {k:row[k] for k in keys}
    drained(captured,lambda p:False,events)
    return events


def drained(props,exists,events):
    row=props(UNIT,['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID',
                    'Result','ExecMainCode','ExecMainStatus'])
    I['failed'](row,UNIT,IID,events)
    assert not exists(Path('/sys/fs/cgroup/system.slice')/UNIT)
    for name in IDLE:
        idle=props(name,['Id','ActiveState','MainPID','ControlPID','ControlGroup','Job'])
        I['idle'](idle,name)
        assert idle['ActiveState']=='inactive'
        assert not exists(Path('/sys/fs/cgroup/system.slice')/name)
    assert props(SCOPE,['Id','ActiveState','ControlGroup','Job'])==dict(Id=SCOPE,ActiveState='inactive',ControlGroup='',Job='')
    assert not exists(Path('/sys/fs/cgroup/system.slice')/SCOPE)
    timer=GUARD+'.timer'
    assert props(timer,['Id','ActiveState','Job'])==dict(Id=timer,ActiveState='inactive',Job='')
    assert not any(exists(STATE/k) for k in ABSENT)
    assert not any(exists(VERIFY/k) for k in ('admission.json','launch.json','verified-drain.json'))


def current212(census, refs, pair, read, props):
    assert 'registration' not in refs and pair['failed_invocation']==IID
    assert pair['inhibited_212']==failed_inert(read(refs['handoff']),read)
    assert not census.get('active_hourly_212_registration')
    forbidden={UNIT,*IDLE,GUARD+'.timer'}
    assert not forbidden.intersection(census['owners'])
    assert not forbidden.intersection(census['verification_handoffs'])
    assert not forbidden.intersection(row['unit'] for row in census['periodic_guards'].values())
    assert pair['drain_212']==PROOF
    drained(props,os.path.lexists,historical_failure(read))


def fresh(census, now):
    assert 0<=now-census['recorded_unix_seconds']<90


def check_fit(census, fit, report, read, cpus, ram, disk, pair, props):
    fresh(census,time.time())
    refs = pair['activation']
    links = dict(OLD,staged=refs['staged'])
    assert pair['report']==report and pair['scope_bindings']['roster_release']==read(refs['qualified'])['scope_bindings']['roster_release']
    assert read(pair['scope_bindings']['roster_release'])['roster']==pair['roster']
    current212(census,refs,pair,read,props)
    Q['stage264'](census,OLD['registration'],read)
    B['stage253'](census,links,read)
    I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    assert fit['registered_controller_227'] is None
    P['reconcile'](census,fit,report,read,cpus,ram,disk)
    fresh(census,time.time())
    return fit
