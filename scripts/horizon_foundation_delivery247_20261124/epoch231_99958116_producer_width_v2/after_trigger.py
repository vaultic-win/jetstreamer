"""Revalidate the existing release after E264's installed dispatcher has run.

A consumed dispatcher is historical evidence only. The new producer still
requires an independent census under the cycle lock and a guarded startup.
"""
from pathlib import Path
import hashlib, re, runpy

HANDOFF = 'fbfb3bee3aadf1024016821aaba84aacd5b5dc51ab20317e693194077a4d226c'
LAUNCHER = '32dc9fd907b50094d9b3f7f851ce084ad2d009b18927fd3e681a799d8f3c2524'
ACTOR = 'ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da'
TRIGGER = '6d691d1cbfd948199d772e748822423b'
WORKER = '1f0b9c2e96ae4369badddcd31ab389c1'
PRODUCER = 'b89da0d1590444719e8a5f9fd574f6a4'
BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
PINS = {
    'installed': ('NEW','verified-installation.json','fa83d9ec4da812e0fb7f605877df1a3171da8dd7924ea355e946714b2e87f2db'),
    'dispatch': ('NEW','dispatch-'+TRIGGER+'.json','052743b7fe265d2125f692094066a2f910c2a80e424797c1fd46b24949c18ac1'),
    'admission': ('STATE','admission.json','79f0a434abf7a53628964c4bf058c3cc2a69733899447dcae22b23c32c07baca'),
    'launch': ('STATE','launch.json','ef72b33d7e5042085c31b5cbac8265ca2f4c319682f3486822716113c73ac24f'),
    'poh': ('STATE','poh-completion.json','ac0cd34906c1431ca0c4634e4106b79a658f8f5a5fe8032af84c358a5d8b2731'),
    'terminal': ('RUNTIME','terminal.json','703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab'),
    'exit': ('RUNTIME','exit/pid1-exit.json','0afb8137ea092a1463dfc7ef350631628cae118ddd998ab12336e1352590d264')
}

def evidence(scope, scope_ref, installed_ref, refs, values):
    i,d,a,l,p,t,x=(values[k] for k in PINS)
    assert scope_ref['sha256']=='78af6f3549767509ee9f7eae890e420144094fa450805edae89c1d2dbd5fc772'
    assert scope['actor']['sha256']==ACTOR
    assert i['installation']==installed_ref and i['scope']==d['scope']==a['joint_scope']==scope_ref
    assert i['switched'] is i['original_files_unchanged'] is i['original_link_retained'] is True
    assert i['unit_started_by_operator'] is i['admission_issued'] is False
    assert all(row['publication_authorized'] is False for row in (i,d,a,p,t))
    assert d['actor']==scope['actor'] and d['closure']==a['closure']
    closure=a['closure']
    assert closure['registration']==scope['registration']==t['launch']==x['launch']
    assert closure['watcher']==scope['watcher']
    assert closure['terminal']==a['terminal']==l['terminal']==p['terminal']==refs['terminal']
    assert t['boot_id']==x['boot_id']==BOOT and t['pid1_exit']==refs['exit']
    assert t['producer_pid']==x['producer_pid']==252497
    assert t['invocation_id']==p['producer_invocation']==x['producer_invocation']==PRODUCER
    assert t['unit']==scope['producer'] and t['producer_drained'] is t['guard_drained'] is True
    assert t['state']=='checkpoint-verified' and t['epoch']==264 and t['last_slot']==114149276
    assert t['recorded_positions']==p['positions']==20740
    assert a['scope']==scope['worker_scope'] and a['dispatch']==refs['dispatch']
    assert a['verifier']==scope['reader']==p['reader']
    assert a['fit']['roster_release']==scope['roster_release']
    assert a['fit']['verification_roster']==scope['native'] and a['fit']['fleet']==scope['fleet']
    assert a['fit']['cpus']==[28,29] and a['fit']['memory_bytes']==5<<30 and min(a['fit']['margins'].values())>=0
    assert l['admission']==refs['admission'] and p['launch']==refs['launch']
    assert p['verifier_invocation']==WORKER and p['full_poh_verified'] is True
    assert (p['blocks'],p['skipped_slots'])==(19700,1040)
    assert p['archive']==t['private_output']['archive'] and p['manifest']==t['private_output']['manifest']
    for owner,unit,iid,pid,affinity,ram in (
            (d['owner'],scope['handback_unit'],TRIGGER,766414,'35',1),
            (l['owner'],scope['verifier_unit'],WORKER,767151,'28-29',5)):
        assert owner==dict(Id=unit,ControlGroup='/system.slice/'+unit,ActiveState='active',
            InvocationID=iid,MainPID=str(pid),AllowedCPUs=affinity,MemoryMax=str(ram<<30),MemorySwapMax='0')

def consumed(m,h,scope,scope_ref,installed_ref):
    assert m['EPOCH']=='264' and m['PRODUCER_IID']==PRODUCER
    checked=m['checked'];state=m['STATE']
    refs={k:checked(m[root]/name,digest) for k,(root,name,digest) in PINS.items()}
    values={k:h['bound'](r) for k,r in refs.items()}
    evidence(scope,scope_ref,installed_ref,refs,values)
    assert values['admission']['actor']==checked(state/'verify-private.py',m['ORIGINAL_FILES']['verify-private.py'])
    for kind in ('stderr','stdout'):
        assert values['poh'][kind]==checked(state/(WORKER+'.'+kind),values['poh'][kind]['sha256'])
    for base,files in ((state,m['ORIGINAL_FILES']),(m['PREVIOUS'],m['BEFORE'])):
        for name,digest in files.items():
            checked(base/name,digest)
        names={p.name for p in base.iterdir()}
        if base!=state:
            assert names==set(files)
            continue
        required=set(files)|{name for root,name,_ in PINS.values() if root=='STATE'}|{WORKER+'.stderr',WORKER+'.stdout'}
        # These receipts may be added while we qualify. No capacity is freed here.
        later=['strict-overlap.json','completion.json','verified-drain.json']
        assert any(names==required|set(later[:n]) for n in range(4))
        for name in later:
            if name in names:
                checked(base/name,h['reference'](base/name)['sha256'])
    for unit,iid in ((scope['producer'],PRODUCER),('epoch264-114149276-retained-disk-terminal-v3.service',m['WATCHER_IID'])):
        assert h['clean_success'](unit,iid,BOOT)==values['admission']['closure']['pid1_success'][unit]
        h['drained'](unit)
    assert h['clean_success'](scope['handback_unit'],TRIGGER,BOOT).startswith('s=')
    h['drained'](scope['handback_unit'])


def prior(m, v, h, scope_ref, joint, installed_ref):
    EPOCH=m['EPOCH']
    STATE=m['STATE']
    ORIGINAL_FILES=m['ORIGINAL_FILES']
    RUNTIME=m['RUNTIME']
    REGISTRATION=m['REGISTRATION']
    WATCH=m['WATCH']
    PRODUCER_IID=m['PRODUCER_IID']
    WATCHER_IID=m['WATCHER_IID']
    DISPATCH=m['DISPATCH']
    COLLECTION=m['COLLECTION']
    CPUS=m['CPUS']
    ORIGINAL=m['ORIGINAL']
    RELEASE=m['RELEASE']
    L=m['L']
    ref=m['ref']
    checked=m['checked']
    check_predecessor=m['check_predecessor']
    consumed(m,h,joint,scope_ref,installed_ref)
    check_predecessor(h)
    scope = checked(STATE / "dispatch-scope.json", ORIGINAL_FILES["dispatch-scope.json"])
    old = h["bound"](scope)
    reg = h["bound"](ref(RUNTIME / "cadence-registration.json", REGISTRATION))
    watcher = h["bound"](ref(RUNTIME / "terminal-watcher.json", WATCH))
    assert old["producer"] == v["PRODUCER"] == reg["unit"]
    assert reg["invocation_id"] == PRODUCER_IID and watcher["watcher"]["InvocationID"] == WATCHER_IID
    assert watcher["watcher"]["OnSuccess"] == old["handback_unit"] == DISPATCH
    assert old["collection_unit"] == COLLECTION and old["verifier_cpus"] == CPUS
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    install_ref = ref(STATE / "installation.json", ORIGINAL_FILES["installation.json"])
    # E266 records the sealed scope; E212 and E264 record the installation.
    original_binding = scope if EPOCH == "266" else install_ref
    assert watcher["private_verification_installed"] == original_binding
    install = h["bound"](install_ref)
    assert install["scope"] == scope and install["actor"] == old["actor"]
    assert install["units"] == {k: ref(STATE / k, ORIGINAL_FILES[k]) for k in (DISPATCH, COLLECTION)}
    assert install["source_revision"] == old["actor_revision"]
    assert install["admission_issued"] is install["publication_authorized"] is False
    if EPOCH == "264":
        assert "private_verification_installed" not in reg and "dispatch_release" not in reg
    else:
        assert reg["private_verification_installed"] == original_binding and reg["dispatch_release"] == old["roster_release"]
    assert old["actor"] == ref(STATE / "verify-private.py", ORIGINAL_FILES["verify-private.py"])
    assert old["actor_source"] == ORIGINAL and old["publication_authorized"] is False
    assert old["guarded_replay_profile"] == reg["profile"] == h["reference"](RUNTIME / "profile.json")
    assert old["roster_release"] == ref(RUNTIME / f"dispatch-release-{RELEASE}.json", RELEASE)
    release = h["bound"](old["roster_release"])
    assert release["native_builds"]["collector"]["sha256"] == L["collector"]
    assert release[L["old_role"]]["collector"] == watcher["artifact"]
    assert release[L["old_role"]]["profile"] == reg["profile"]
    assert release["boot_id"] and old["schema"] == f"foundation-epoch{EPOCH}-{reg['target_slot']}-private-verification-scope-v1"
    assert old["reader"]["sha256"] == "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    assert release["native_builds"]["roster"] == old["verification_roster"]
    assert release["publication_authorized"] is False
    return old, release

def qualify(m, v, h, scope, gate, row):
    PRIOR_ACCEPTED=m['PRIOR_ACCEPTED']
    PRIOR_BUILD=m['PRIOR_BUILD']
    validate_controls=m['validate_controls']
    validate_sources=m['validate_sources']

    old, initial_release = prior(m, v, h, row['scope'], scope, row['installation'])
    assert initial_release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    builds = {k:h["bound"](scope[k]) for k in PRIOR_ACCEPTED}
    release = h["bound"](scope["roster_release"])
    validate_controls(scope, builds, release, old)
    previous = {k:h["bound"](scope["previous"][k]) for k in PRIOR_ACCEPTED}
    original_release = h["bound"](scope["previous_release"])
    assert original_release["source_revision"] == PRIOR_BUILD and original_release["build"] == scope["previous"]["native"]
    tip = v["git"]("rev-parse", "origin/account-updates").decode().strip()
    validate_sources(gate, builds, previous, scope["private"], scope["published"], tip, scope["actor"]["sha256"])
    for build in builds.values():
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
    return release["roster"], old

def verify_release(original_controls,reference,r):
    HERE=original_controls['HERE']
    T=original_controls['T']
    C=original_controls['C']
    STATE=original_controls['STATE']
    V=original_controls['V']
    VERIFY=original_controls['VERIFY']
    JOINT_SOURCE=original_controls['JOINT_SOURCE']
    ENROLLMENT=original_controls['ENROLLMENT']
    PACKAGE=original_controls['PACKAGE']
    PRIVATE=original_controls['PRIVATE']
    CONTROL_ROOT=original_controls['CONTROL_ROOT']
    common=original_controls['common']
    build_chain=original_controls['build_chain']
    assert reference==C['ref'](STATE/'dispatch-release-7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6.json','7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6')
    assert hashlib.sha256((HERE/'controls.py').read_bytes()).hexdigest()==LAUNCHER
    assert r['operator_hashes']['controls.py']==LAUNCHER
    h=common()
    assert r['schema']=='foundation-231-99958116-retained-dispatch-release-v1'
    assert r['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert r['publication_authorized'] is r['admission_issued'] is False
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    revision=r['operator_revision'];assert re.fullmatch('[a-f0-9]{40}',revision)
    h['git']('merge-base','--is-ancestor',revision,tip)
    assert set(r['operator_hashes'])==set(T['OPERATOR_FILES'])
    for name,digest in r['operator_hashes'].items():
        path=HERE/name
        assert path.is_relative_to(HERE) and '..' not in Path(name).parts
        assert h['reference'](path)['sha256']==digest
        assert h['git']('show',revision+':'+PACKAGE+name)==path.read_bytes()==h['git']('show',tip+':'+PACKAGE+name)
    builds={name:h['bound'](proof) for name,proof in r['native_builds'].items()}
    assert set(builds)=={'roster','collector','fleet'}
    native=builds['roster'];collector=builds['collector'];fleet=builds['fleet']
    for role,b in builds.items():
        kind='native' if role=='roster' else role
        assert r['native_builds'][role]['path']==str(V/(CONTROL_ROOT+kind)/'accepted-build.json')
        assert b['source_revision']==PRIVATE and b['tests_passed'] and not b['publication_authorized']
        assert b['artifact']==h['reference'](b['artifact']['path'])
        build_chain(h,r['native_builds'][role],b,r['boot_id'],kind)
    assert r['roster']==native['artifact'] and r['fleet']==fleet['artifact']
    assert r['retained231_99958116']['collector']==collector['artifact']
    assert r['retained231_99958116']['profile']==C['PROFILE']
    assert r['retained231_99958116']['launcher']==h['reference'](HERE/'launch.py')
    actor_sha=native['source_hashes'][JOINT_SOURCE]
    assert fleet['source_hashes'][JOINT_SOURCE]==actor_sha
    assert hashlib.sha256(h['git']('show',tip+':'+JOINT_SOURCE)).hexdigest()==actor_sha
    assert set(r['joint_dispatches'])=={'212','264','266'}
    for epoch,row in r['joint_dispatches'].items():
        assert set(row)=={'scope','installation'}
        path=Path(row['scope']['path']);assert path.name=='dispatch-scope.json'
        data=h['bound'](row['scope']);actor=data['actor']
        assert actor['sha256']==actor_sha and actor['path']==str(path.with_name('verify-private.py'))
        assert h['reference'](actor['path'])==actor
        module=runpy.run_path(actor['path'],init_globals={'EPOCH':epoch})
        assert path.parent==module['NEW'] and data['private']==PRIVATE
        assert all(data[k]==r['native_builds']['roster' if k=='native' else k] for k in ('native','collector','fleet'))
        gate=module['checked'](module['NEW']/'source-gate.py',module['GATE'])
        original=module['original']();helper=original['helper']()
        if epoch=='264':
            roster,_=qualify(module,original,helper,data,runpy.run_path(gate['path']),row)
        else:
            roster,_=module['qualify'](original,helper,data,runpy.run_path(gate['path']))
        assert roster==r['roster']
        module['installed'](original,helper,row['scope'])
        assert row['installation']==helper['reference'](module['NEW']/'installation.json')
    installed=h['bound'](h['reference'](VERIFY/'installation.json'))
    scope=h['bound'](installed['scope'])
    assert scope['roster_release']==reference and scope['guarded_replay_profile']==C['PROFILE']
    assert scope['verification_roster']==r['native_builds']['roster']
    assert scope['actor']==installed['actor']==h['reference'](VERIFY/'verify-private.py')
    assert native['source_hashes'][ENROLLMENT]==scope['actor']['sha256']
    assert scope['handback_unit']==T['DISPATCH'] and scope['collection_unit']==T['COLLECTION']
    assert not scope['publication_authorized']
    for name in (T['DISPATCH'],T['COLLECTION']):
        row=h['props'](name,'LoadState,ActiveState,Job,FragmentPath,DropInPaths,ExecStart')
        assert row['LoadState']=='loaded' and row['ActiveState']=='inactive' and not row['Job'] and not row['DropInPaths']
        assert Path(row['FragmentPath']).resolve()==VERIFY/name and h['reference'](VERIFY/name)==installed['units'][name]
        assert scope['actor']['path'] in row['ExecStart']
        if name==T['DISPATCH']:assert installed['scope']['sha256'] in row['ExecStart']
    proof=h['bound'](C['ref'](STATE/'qualified-controls-handoff.json',HANDOFF))
    assert proof['release']==reference and proof['native_builds']==r['native_builds']
    assert proof['installation']==h['reference'](VERIFY/'installation.json') and proof['scope']==installed['scope']
    assert proof['producer_admitted'] is proof['publication_authorized'] is False
    assert proof['check']['static_scope_verified'] is True and proof['check']['worker_started'] is False
    return reference,r
