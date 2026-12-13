"""Pure receipt joins for the E264 source compiler under the exact E231 V4 cohort."""
from pathlib import Path
import copy
import re

V=Path('/var/lib/jetstreamer')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
D='scripts/horizon_foundation_delivery247_20261124/'
PRIVATE='cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
PUBLISHED_BASE='69a3067292a6c99dc0501e988fa10505caa20d77'
SOURCE_COMMIT='2ed310cb66db457fecdc6a9ca924bb3dc04b2568'
SOURCE='tools/horizon257-source-profile/src/bin/epoch264_114156709_retained_v3_source.rs'
SOURCE_SHA='51c65cfb962ef2324ef0b32b196a379fa20d63bdb48e34b814a0e51ce7c5d6f9'
STEM='horizon231-99958116-controls-v1023-dec13-v4-'
E231=V/'horizon231-99958116-retained-runtime-dec12-v1'
LAUNCHER=V/'horizon231-99958116-retained-launcher-dec13-v4'
KIT=V/'horizon264-114156709-retained-v3-source-build-dec13-v2'
CLOSE=V/'horizon264-114156709-retained-v3-source-close-dec13-v1'
UNITS={'compile':'qa-foundation-264-114156709-retained-v3-source-build-dec13-v2.service',
       'close':'qa-foundation-264-114156709-retained-v3-source-close-dec13-v1.service'}
PREPARED={'path':str(A/'231-99958116-controls-v1023-dec13-v4/prepared-kits.json'),'sha256':'834c666256042cbbc58567c762fb37b40c02b0599afa2b97992b656a6971dcb2'}
REVIEW={'path':str(A/'231-99958116-controls-v1023-dec13-v4/joint-review.json'),'sha256':'66a9d000f888bcb186633d07928d3beed96db265e19a5ed62b8f65d779acddb3'}
SEALED={'path':str(A/'231-99958116-controls-v1023-dec13-v4/sealed-kits.json'),'sha256':'72680c1d35583496dfe3c34d795a2bd905f700139765858593bc3fe110a30330'}
PREVIOUS={'path':'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1027/completion.json','sha256':'d180901deea5d97280378803a36b16aec3d16cc2651ccd6f150c00c9f82c578c'}
REG264={'path':str(V/'horizon264-114149276-retained-disk-v3/cadence-registration.json'),'sha256':'e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e'}
ROLES=('native','collector','fleet')
BUILDS={role:dict(path=str(V/(STEM+role)/'accepted-build.json'),sha256=digest) for role,digest in zip(ROLES,(
 '1ee01be8afc44f8d73ce0c068a2134b729401429740604bb3f8cd69aeba45883',
 '1915ce4e788344a65ada7e0bbb3a8112baf186a88d1f2ba16ef76036f897359f',
 '649e384b130e8983fa82ed5f49620687f7f87e80197999e24a3c603ebe47292d'))}
RELEASE_SHA='7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6'
RELEASE=dict(path=str(E231/('dispatch-release-'+RELEASE_SHA+'.json')),sha256=RELEASE_SHA)
NATIVE_RELEASE=dict(path=str(V/(STEM+'native')/'native-roster-release.json'),sha256='f6c93bf185ed7e9cdbdce03a4ed8aa4cb64a7352c4195b5680771fd4f14fc92e')
DENIAL=dict(path=str(V/'horizon262-foundation-roster-231-99958116-launch-1797130914513896412/failure.json'),sha256='674a36c990581fb58af4f171db0408e84a6dafceb2cf152408c2d9f70659d872')
HANDOFF=dict(path=str(E231/'qualified-controls-handoff.json'),sha256='fbfb3bee3aadf1024016821aaba84aacd5b5dc51ab20317e693194077a4d226c')
PROFILE231=dict(path=str(E231/'profile.json'),sha256='591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313')
UNIT231='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
WIDTH=V/'horizon231-99958116-retained-producer-width-dec13-v2'
WIDTH_PACKAGE=D+'epoch231_99958116_producer_width_v2/'
AFTER_TRIGGER_SHA='c9026b798dd7cf9ab182ea5a5add562f723beca8874689613209f3357e81ae79'
WIDTH_PARSER_SHA='e36c283be31f3edeec89c9de270590fe70be902aa98e79fe39bd8f202f17585b'
WIDTH_RELEASE=dict(path=str(E231/'producer-release-42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958.json'),sha256='42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958')
WIDTH_BUILDS={role:dict(path=str(V/('horizon231-99958116-width-v1028-dec13-v1-'+role)/'accepted-build.json'),sha256=digest) for role,digest in zip(('native','fleet'),('ba96d60e7fadcc16ea0d596316752f616e1782cd8454b00972b83ad18d6dcbbf','3c2e964e9136205503b6c9458bfc1c4a57791005d809f6fa88a4d4d3a07c145c'))}


def pin(path,sha):
    assert Path(path).is_absolute() and re.fullmatch('[a-f0-9]{64}',sha)
    return {'path':str(path),'sha256':sha}


def binding(value):
    assert set(value)=={'path','sha256'}
    return pin(value['path'],value['sha256'])


def selected_cpus(values):
    assert len(values)==2 and values==sorted(set(values))
    assert all(type(v) is int and 0<=v<64 for v in values)
    return values


def same(a,b):
    import json
    assert json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)


def receipt_chain(row,role,read,drain_ref):
    binding(row);base=V/(STEM+role)
    assert row['path']==str(base/'accepted-build.json')
    b=read(row)
    assert b['source_revision']==PRIVATE and b['tests_passed'] is True and b['publication_authorized'] is False
    assert re.fullmatch('[a-f0-9]{32}',b['invocation_id']) and b['pid1_success'].startswith('s=')
    assert b['launch']['path']==str(base/'launch.json') and b['native_build']['path']==str(base/'output/build.json')
    launch=read(b['launch']);built=read(b['native_build']);admission=read(launch['admission'])
    assert launch['admission']['path']==str(base/'admission.json')
    assert built['admission']==launch['admission'] and launch['owner']['InvocationID']==b['invocation_id']
    assert built['invocation_id']==b['invocation_id']
    assert admission['unit']=='qa-foundation-'+base.name.removeprefix('horizon')+'.service'
    assert admission['publication_authorized'] is False
    assert len(b['additional_exact_tests'])=={'native':207,'collector':331,'fleet':69}[role]
    for name,out in b['additional_exact_tests'].items():
        assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
    drain=read(drain_ref)
    assert drain_ref['path']==str(base/'verified-drain.json')
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['invocation_id']==b['invocation_id'] and drain['pid1_success']==b['pid1_success']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    return b


def cohort(spec,read):
    assert spec['schema']=='foundation-264-source-compiler-v4-inputs-v1'
    assert spec['mode'] in UNITS and spec['publication_authorized'] is False
    selected_cpus(spec['cpus'])
    assert spec['ram_bytes']==((1<<30) if spec['mode']=='compile' else (512<<20))
    assert spec['persistent_bytes']==128<<20 and spec['duration_seconds']==120
    report_ref=binding(spec['report']);match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v(\d+)/completion\.json',report_ref['path'])
    assert match and int(match[1])>=1028,'Requires a completed V1028+ report with the active E231 V4 cohort'
    report=read(report_ref);config=read(report['configuration']);fleet=read(report['fleet'])
    assert Path(report['configuration']['path']).parent==Path(report_ref['path']).parent
    assert Path(report['fleet']['path']).parent==Path(report_ref['path']).parent
    assert fleet['schema']=='jetstreamer-horizon-campaign-fleet-v1' and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert fleet['publication_authorized'] is False
    prior=config['previous_completion']
    seen=set()
    for _ in range(64):
        if prior==PREVIOUS:break
        binding(prior);assert prior['path'] not in seen;seen.add(prior['path'])
        older=read(prior);prior=read(older['configuration'])['previous_completion']
    else:raise AssertionError('report predecessor does not reach accepted v1027')
    predecessor=read(PREVIOUS)
    assert report_ref!=PREVIOUS and predecessor['controls']['native']!=report['controls']['native']
    builds=report['controls'];assert set(builds)==set(ROLES)
    for role in ROLES:assert config[role+'_acceptance']==builds[role]
    assert builds==BUILDS
    packet=config['after231_dispatches']
    assert packet['builds']==builds and packet['review']['builds']==builds
    accepted={role:receipt_chain(builds[role],role,read,packet['review']['drains'][role]) for role in ROLES}
    prepared=read(PREPARED);sealed=read(SEALED);review=read(REVIEW)
    assert review['build']==PRIVATE and review['active_inputs']==878 and review['published_paths']==991
    assert len(review['aliases'])==13 and review['preflight']==prepared['native']['preflight']
    for role in ROLES:
        assert prepared[role]['source_revision']==PRIVATE and sealed[role]['sealed'] is True
        assert prepared[role]['kit']==sealed[role]['kit']==str(V/(STEM+role))
        assert prepared[role]['plan']==sealed[role]['plan']
        for test in prepared[role]['additional_tests']:
            output=accepted[role]['additional_exact_tests'][test['name']]
            assert output.splitlines().count('test '+test['name']+' ... ok')==1
            assert '1 passed; 0 failed; 0 ignored' in output and 'running 0 tests' not in output
    release_ref=binding(spec['dispatch_release']);assert release_ref==RELEASE
    release=read(release_ref)
    assert release_ref['path']==str(E231/('dispatch-release-'+release_ref['sha256']+'.json'))
    assert release['schema']=='foundation-231-99958116-retained-dispatch-release-v1'
    assert release['native_builds']==dict(roster=builds['native'],collector=builds['collector'],fleet=builds['fleet'])
    assert release['roster']==accepted['native']['artifact'] and release['fleet']==accepted['fleet']['artifact']
    assert release['retained231_99958116']['collector']==accepted['collector']['artifact']
    assert release['publication_authorized'] is release['admission_issued'] is False
    assert release['retained231_99958116']['preflight']==review['preflight']
    assert release['retained231_99958116']['launcher']['path']==str(LAUNCHER/'launch.py')
    assert len(release['operator_hashes'])==16 and 'terminal_dispatch.py' in release['operator_hashes']
    assert release['operator_hashes']['projection_v3.py']=='3a9d2cf65a43c329376b7c4965f266012fc45bfbef59843df2cfe7e2b675e9ea'
    native_release_ref=binding(spec['native_release']);assert native_release_ref==NATIVE_RELEASE
    native_release=read(native_release_ref)
    assert native_release_ref['path']==str(V/(STEM+'native')/'native-roster-release.json')
    assert native_release['build']==builds['native'] and native_release['roster']==release['roster']
    assert native_release['source_revision']==PRIVATE and native_release['producer_admitted'] is native_release['publication_authorized'] is False
    registration_ref=spec['registration231'];registration=None
    assert (registration_ref is None)==(spec['denial231'] is not None)
    assert packet['registrations'] in ({},{'231':registration_ref})
    if registration_ref is None:
        assert spec['denial231']==DENIAL and read(DENIAL)==dict(admission_issued=False,error='exactly 8 native CPUs required')
        handoff=read(HANDOFF)
        assert handoff['release']==RELEASE and handoff['native_builds']==release['native_builds']
        assert handoff['producer_admitted'] is handoff['publication_authorized'] is False
        assert not packet['registrations'] and '231' not in packet['receipts']
    else:
        binding(registration_ref);registration=read(registration_ref)
        assert registration_ref['path']==str(E231/'cadence-registration.json')
        assert registration['epoch']==231 and registration['kind']=='epoch231-private-hourly-checkpoint'
        assert registration['unit']==UNIT231 and registration['profile']==PROFILE231
        assert registration['dispatch_release']==release_ref and registration['canonical_epoch_publication_authorized'] is False
        iid=registration['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and registration['main_pid']>1
        producer_ref=binding(registration['producer_control_release']);producer=read(producer_ref)
        assert producer_ref['path']==str(E231/('producer-release-'+producer_ref['sha256']+'.json'))
        assert producer['schema']=='foundation-231-99958116-width-producer-release-v1'
        assert producer['verification_release']==RELEASE and producer['original_collector']==BUILDS['collector']
        assert producer['source_revision']=='e52553e48fd3be46d680eee16fdfed5a1753b62f'
        admission=read(registration['admission'])
        assert admission['dispatch_release']==RELEASE and admission['producer_control_release']==producer_ref
        assert admission['profile']==PROFILE231 and admission['admitted'] is True
        if packet['registrations']:
            assert packet['receipts']['231']['registration']==registration_ref and packet['receipts']['231']['release']==release_ref
            assert config['live_diagnostics']['231']==registration_ref
        else:
            # Exact later enrollment is checked again against the fresh native census.
            assert read(DENIAL)==dict(admission_issued=False,error='exactly 8 native CPUs required')
    assert set(release['joint_dispatches'])=={'212','264','266'}
    for epoch,row in release['joint_dispatches'].items():
        assert set(row) in ({'scope','installation'},{'scope','installation','terminal'})
        actual=(packet['review']['terminal_refs'][epoch] if 'terminal' in row else packet['receipts'][epoch])
        assert actual['scope']==row['scope'] and actual['installation']==row['installation']
        if 'terminal' in row:
            # Keep the already admitted original worker generation; never turn a
            # terminal proof into an unused/new dispatcher installation.
            assert row['terminal']==actual['launch'] and row['terminal']['path'].endswith('/launch.json')
            terminal_launch=read(row['terminal']);admission=read(terminal_launch['admission'])
            assert terminal_launch['terminal']==admission['terminal']
            if epoch=='264':assert admission['closure']['registration']==REG264
        else:
            assert '-retained-after231-dispatch-v4/' in row['scope']['path']
            scope=read(row['scope'])
            assert scope['private']==PRIVATE and all(scope[k]==builds[k] for k in ROLES)
            assert scope['actor']['sha256']=='ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da'
    active=[r for r in fleet['active'] if r.get('epoch')==231 and r.get('producer',{}).get('Id')==UNIT231]
    if packet['registrations']:
        assert len(active)==1 and active[0]['launch_receipt']==registration_ref['path']
        assert active[0]['launch_receipt_sha256']==registration_ref['sha256']
        assert active[0]['producer']['InvocationID']==registration['invocation_id'] and active[0]['producer']['ActiveState']=='active'
    else:assert not active
    return dict(builds=builds,release=release,native_release=native_release,registration=registration,
                report=report,config=config,fleet=fleet,compiler_plan=PREPARED,sealed=SEALED)
