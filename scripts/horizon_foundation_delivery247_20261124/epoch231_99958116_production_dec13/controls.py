"""Bind the exact E231 control triple, checked-out operators, and idle verification package."""
from pathlib import Path
import hashlib
import os
import re
import runpy
import stat

if not __debug__:raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operator.py'))
I,C,STATE,VERIFY=(O[k] for k in ('I','C','STATE','VERIFY'))
CACHE=runpy.run_path(str(HERE/'source_cache.py'))
FILES=runpy.run_path(str(HERE/'prepare_deployment.py'))
ref,read=I['ref'],I['read']
ROLES=('native','collector','fleet')


def exact_seal(reference,body,folder,wanted,identity=I['identity'],reference_of=ref):
    C['exact'](reference,folder/'deployment-seal-receipt.json')
    assert body['schema']=='jetstreamer-sealed-deployment-receipt-v1' and body['destination']==str(folder)
    assert body['sealer_sha256']==C['SEALER_SHA']
    assert all(body[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    byname={r['name']:r for r in body['members']}
    assert len(body['members'])==len(wanted) and byname.keys()==wanted.keys()
    for name,(digest,mode) in wanted.items():
        assert name==Path(name).name and name not in ('.','..')
        item=byname[name]
        assert (item['mode'],item['sha256'])==(format(mode,'04o'),digest)
        path=folder/name
        info=identity(path)
        assert (info['uid'],info['gid'],info['mode'])==(0,0,mode)
        assert info['size']==item['bytes']>0 and reference_of(path)==C['ref'](path,digest)
        assert info==identity(path)
    return reference


def package(revision,current):
    assert HERE==O['OPERATOR']
    committed=FILES['operator_files'](revision,current,CACHE['git'])
    names={name:(C['sha'](raw),0o444) for name,raw in committed.items()}
    assert {p.name for p in HERE.glob('*.py')}==names.keys()
    seal=ref(HERE/'deployment-seal-receipt.json')
    exact_seal(seal,read(seal),HERE,names)
    return seal,{name:digest for name,(digest,mode) in names.items()}


def compiler_drains(scope,builds,reader=read,reference=ref,success=I['success'],closed=I['closed']):
    assert set(builds)==set(scope['drains'])==set(ROLES)
    cursors={}
    for role in ROLES:
        b=builds[role]
        row=reader(scope['drains'][role])
        iid=b['invocation_id']
        service='qa-foundation-'+Path(scope[role]['path']).parent.name.removeprefix('horizon')+'.service'
        assert row['unit']==service and row['invocation_id']==iid and row['physically_drained'] is True
        assert row['pid1_success']==b['pid1_success']==success(service,iid,C['BOOT'])['__CURSOR']
        assert b['artifact']==reference(b['artifact']['path']) and b['tests_passed'] is True
        assert b['publication_authorized'] is False and closed(service)
        cursors[role]=dict(unit=service,invocation_id=iid,cursor=row['pid1_success'],drain=scope['drains'][role])
    assert len({r['invocation_id'] for r in cursors.values()})==3
    return cursors


def preflight():
    installation=ref(STATE/'preflight-installation.json')
    installed=read(installation)
    assert installed['same_inodes'] is installed['existing_runtime_untouched'] is True
    assert installed['publication_authorized'] is installed['admission_issued'] is False
    t=read(O['PREFLIGHT'])
    assert installed['files']=={'preflight.json':O['PREFLIGHT'],'fresh-terminal-metadata.json':t['terminal_metadata']}
    assert t['profile']==C['PROFILE'] and t['production_namespace_qualification']==O['ACCEPTED']
    assert t['production_actor']==O['ACTOR'] and t['publication_authorized'] is t['replay_admitted'] is False
    metadata=read(C['exact'](t['terminal_metadata'],STATE/'fresh-terminal-metadata.json'))
    assert metadata['matched'] is metadata['metadata_only'] is True and metadata['observed']==metadata['expected']
    assert metadata['observed']['generation']=='1633715442173132'
    for key in ('parent_confirmation','workerless_fixture','zero_frame_eof_fixture','namespace_scope',
                'predecessor_terminal','predecessor_composite'):
        read(t[key])
    return installation


def current_controls(qualified,revision):
    assert HERE==O['OPERATOR']
    head=CACHE['tip']()
    seal,hashes=package(revision,head)
    gate=runpy.run_path(str(HERE/'source_gate.py'))
    gate['exact'](qualified,gate['BASE']/'qualified-controls.json')
    packet=read(qualified)
    scope=packet['scope_bindings']
    fast=CACHE['batched'](CACHE['corpus'](scope,read,head))
    result=gate['qualified'](qualified,read,fast,head)
    assert result['contract']['preflight']==O['PREFLIGHT']
    assert result['contract']['production_actor_qualification']==O['ACCEPTED']
    builds=result['builds']
    drains=compiler_drains(scope,builds)
    source=O['ACTOR_PATH']
    actor=builds['native']['source_hashes'][source]
    alias=O['ACTOR_ALIAS']
    policy=read(scope['source_policy'])
    assert alias==policy['aliases'][source]
    assert policy['published'][source]==O['ORIGINAL_ACTOR_SHA']
    assert policy['published'][alias]==actor==O['JOINT_ACTOR_SHA']
    assert builds['fleet']['source_hashes'][source]==actor
    for rev in (revision,head):
        assert hashlib.sha256(fast('show',rev+':'+alias)).hexdigest()==actor
        assert hashlib.sha256(fast('show',rev+':'+source)).hexdigest()==O['ORIGINAL_ACTOR_SHA']
    peer=runpy.run_path(str(HERE/'peer227.py'))
    transition=peer['installed'](I,qualified,result['contract']['compiler_controls'],builds['native'],
                                 hashes['source_gate.py'],hashes['source_cache.py'])
    assert result['release']['roster']==builds['native']['artifact']
    assert all(b['source_revision']==packet['private'] for b in builds.values())
    policy_ref=C['ref'](STATE/'control-source-policy.json',scope['source_policy']['sha256'])
    issuance=dict(schema=O['RELEASE'],boot_id=C['BOOT'],operator_revision=revision,
        operator_seal=seal,operator_hashes=hashes,source_revision=packet['private'],source_policy=policy_ref,
        qualified_controls=qualified,native_release=scope['roster_release'],control_drains=drains,
        compiler_controls=result['contract']['compiler_controls'],contract=scope['contract'],transition227=transition,
        native_builds={'roster' if k=='native' else k:scope[k] for k in ROLES},roster=builds['native']['artifact'],
        fleet=builds['fleet']['artifact'],preflight_installation=preflight(),
        retained231_99958116=dict(profile=C['PROFILE'],preflight=O['PREFLIGHT'],production_actor_qualification=O['ACCEPTED'],
            mount_helper=C['ref'](C['ACTORS']/'mount_namespace.py',C['MOUNT_SHA']),launcher=ref(HERE/'launch.py'),
            verification_actor_sha256=actor,collector=builds['collector']['artifact']),
        admission_issued=False,publication_authorized=False)
    assert CACHE['tip']()==head==result['proof']['checked_tip']
    return issuance,scope['source_policy'],dict(result['proof'],qualified=qualified,native_release=scope['roster_release'],
        operator_revision=revision,operator_seal=seal,contract=gate['EXPECTED_CONTRACT'],source_policy=policy_ref)


def verifier(release_ref,release):
    installation=ref(VERIFY/'installation.json')
    installed=read(installation)
    assert installed['admission_issued'] is installed['publication_authorized'] is False
    assert installed['source_revision']==release['operator_revision']
    scope_ref=C['exact'](installed['scope'],VERIFY/'dispatch-scope.json')
    scope=read(scope_ref)
    assert scope['schema']=='foundation-epoch231-99958116-private-verification-scope-retry-v3'
    assert scope['actor']==installed['actor']==ref(VERIFY/'verify-private.py')
    assert scope['actor']['sha256']==release['retained231_99958116']['verification_actor_sha256']
    assert scope['actor_source']==O['ACTOR_ALIAS'] and scope['actor_revision']==installed['source_revision']
    assert scope['roster_release']==release_ref and scope['verification_roster']==release['native_builds']['roster']
    assert scope['guarded_replay_profile']==C['PROFILE'] and scope['producer']==O['UNIT']
    assert scope['publication_authorized'] is False and not os.path.lexists(VERIFY/'admission.json')
    v=runpy.run_path(str(VERIFY/'verify-private.py'))
    assert scope['projectors']==v['PROJECTORS']
    assert scope['handback_unit']==O['DISPATCH'] and scope['collection_unit']==O['COLLECTION']
    assert scope['timeout_seconds']==7200 and scope['memory_bytes']==16<<30
    assert scope['verifier_cpus']==[16,17,18,19] and scope['admin_cpu']==27
    assert scope['full_positions']==C['POSITIONS'] and scope['strict_positions']==C['OVERLAP_POSITIONS']
    assert scope['checkpoint_slots']==C['CHECKPOINTS'] and scope['raw_write_range']==C['RAW_RANGE']
    rendered=runpy.run_path(str(HERE/'prepare_verification.py'))['render'](scope_ref['sha256'])
    assert rendered.keys()==installed['units'].keys()
    names={n:(h,0o444) for n,h in scope['projectors'].items()}
    names.update({'verify-private.py':(scope['actor']['sha256'],0o400),'dispatch-scope.json':(scope_ref['sha256'],0o400)})
    for name,body in rendered.items():
        target=VERIFY/name
        digest=C['sha'](body.encode())
        names[name]=(digest,0o444)
        assert installed['units'][name]==C['ref'](target,digest)
        path=Path('/run/systemd/system')/name
        assert path.is_symlink() and path.resolve(strict=True)==target
        props=I['props'](name,['LoadState','ActiveState','Job','FragmentPath','DropInPaths','ExecStart',
                               'MainPID','ControlPID','MemoryMax','MemorySwapMax','AllowedCPUs'])
        assert Path(props['FragmentPath']).resolve(strict=True)==target
        assert props['LoadState']=='loaded' and props['ActiveState']=='inactive' and not props['Job'] and not props['DropInPaths']
        assert props['MainPID']==props['ControlPID']=='0' and props['AllowedCPUs']=='27'
        assert props['MemoryMax']==str(1<<30) and props['MemorySwapMax']=='0'
        assert scope['actor']['path'] in props['ExecStart']
        if name==O['DISPATCH']:assert scope_ref['sha256'] in props['ExecStart']
    seal=ref(VERIFY/'deployment-seal-receipt.json')
    exact_seal(seal,read(seal),VERIFY,names)
    return dict(installation=installation,scope=scope_ref,seal=seal)


def producer_release(digest):
    assert __debug__ and HERE==O['OPERATOR'] and not os.geteuid()
    reference=C['ref'](STATE/f'dispatch-release-{digest}.json',digest)
    release=read(reference)
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==release['boot_id']==C['BOOT']
    expected,policy_ref,proof=current_controls(release['qualified_controls'],release['operator_revision'])
    assert expected==release and read(release['source_policy'])==read(policy_ref)
    proof['verification']=verifier(reference,release)
    return reference,release,proof


def previous(quote,release):
    """Run the frozen admission checks from this exact compiler generation."""
    contract=read(release['contract'])
    assert contract['compiler_controls']==release['compiler_controls']
    row=contract['roles']['native']
    folder=Path(release['native_builds']['roster']['path']).parent
    assert row['kit']==str(folder) and 'current227.py' in row['member_hashes']
    for name,digest in row['member_hashes'].items():
        if not name.endswith('.py'):continue
        file=folder/name
        info=I['identity'](file)
        assert file.parent==folder and info['mode']==0o444 and info['uid']==info['gid']==0
        assert ref(file)==C['ref'](file,digest)
    active=runpy.run_path(str(folder/'current227.py'))
    b=active['checked'](release['compiler_controls'])
    active['recorded'](b)
    registration=b['activation']['registration']
    claim=active['claim227'](read(registration),read)
    active['census_active'](quote,claim,registration)
    Y,K,J,H=(active[k] for k in ('Y','K','J','I'))
    props=I['props']
    K['drained264'](props)
    J['drained'](props,os.path.lexists,J['historical_failure'](read))
    H['no_interrupted_owners'](read(H['INCIDENT']),props,
        lambda unit: (Path('/sys/fs/cgroup/system.slice')/unit).exists())
    delivery=Y['delivery'](b['prior'],read(b['prior']['qualified'])['scope_bindings'],read)
    assert delivery and delivery['claim']==b['prior']['claim']
    Y['charged256'](quote,delivery)
    assert set(quote['verification_handoffs'])<=quote['owners'].keys()
    assert not any('verification-dispatch-' in unit for unit in quote['owners'])
    return dict(registration227=registration,controller227=claim['controller_launch'],
                delivery256=delivery['claim'],current227=ref(folder/'current227.py'))


def confirm_current(reference,release,proof,quote):
    assert CACHE['tip']()==proof['checked_tip']
    assert read(reference)==release and release['source_policy']==proof['source_policy']
    peer=runpy.run_path(str(HERE/'peer227.py'))
    assert peer['installed'](I,release['qualified_controls'],release['compiler_controls'],
            read(release['native_builds']['roster']),release['operator_hashes']['source_gate.py'],
            release['operator_hashes']['source_cache.py'])==release['transition227']
    assert quote['active_diagnostic_227_registration']==release['compiler_controls']['activation']['registration']
    assert quote.get('active_hourly_231_registration') is None
    assert package(release['operator_revision'],proof['checked_tip'])==(release['operator_seal'],release['operator_hashes'])
    assert verifier(reference,release)==proof['verification']
    assert ref(release['source_policy']['path'])==release['source_policy']
    assert ref(release['native_release']['path'])==proof['native_release']
    for image in (release['roster'],release['fleet'],release['retained231_99958116']['collector']):
        assert ref(image['path'])==image
    observation=read(quote['completion'])
    assert observation['fleet']==quote['fleet'] and observation['observer']==quote['observer']
    assert quote['epoch']==231 and quote['focused_231_quote']['preflight']==O['PREFLIGHT']
    proof['incumbents']=previous(quote,release)
    assert quote['admission_issued'] is quote['candidate_held'] is quote['publication_authorized'] is False
    assert CACHE['tip']()==proof['checked_tip']
