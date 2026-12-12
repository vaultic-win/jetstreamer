"""Passive checks for the two installed automatic dispatchers and the E212 census.

All source comparison is against the local published Git reference. No process,
unit or kernel observations, artifact scans or payload reads are needed.
"""
from pathlib import Path
import copy
import hashlib
import json
import re
import stat
import subprocess

if not __debug__:
    raise SystemExit('Assertions must be enabled')

HERE=Path(__file__).resolve().parent
REPO=Path('/home/ubuntu/workspace/jetstreamer')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
V=Path('/var/lib/jetstreamer')
KIT=A/'controls-retained-v998-dec12-v1'
CONTROLS=V/'horizon212-91677935-controls-retained-v998-dec12-v1-native'
BASE='48e3ba8738abc5c39997f20d71fbb4e1d33263cf'
REV='34e5dca041e304b1cd86156b13f59461df7dcf13'
MODULE='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
TAG='retained230_99689371_retry'
HISTORIC=A/'unused-230-99689371-verifier-to-fifth-v995-dec12-v1/fifth/installed.json'
FROZEN='24821895494e1829218ba64129ec1f7afbdfbc885989d9c3ebc06165b39e36b7'
OLD={'native':'73e4512ba655f509cbb0c7f3b655a61c969be8cc410c10c05f2f9ea565e4a8db',
     'fleet':'ffa8b3fcc42cb0083c1d614155a1349e69f8311376504f8974d965776bc39770'}
COLLECTORS={229:'42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e',
            230:'b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f'}
SUFFIX='-retained212-v999-dec12-v1'
RUNTIME=V/'horizon212-91677935-retained-disk-dec12-v1'
VERIFY=V/'horizon212-91677935-retained-private-verification-v1'
PREPARED='781a680148b67bc884de682e48648ebeb7011d87bd6152a78780bd869d8952fd'
READER=dict(path=str(V/'horizon296-current-reader-build-v1/output/build.json'),
            sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff')
def catalog_bytes():
    catalog=A/'296-reader-post-resume-comparison.json'
    assert catalog.resolve()==catalog and catalog.stat().st_size<16384
    raw=catalog.read_bytes()
    assert sha(raw)=='94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5'
    return raw


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(p,digest):
    return dict(path=str(p),sha256=digest)


def raw_doc(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()


def entry(p):
    p=Path(p)
    s=p.lstat()
    assert s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1 and p.resolve()==p
    assert stat.S_ISREG(s.st_mode) and 0<s.st_size<1<<20,p
    ref=pin(p,sha(p.read_bytes()))
    assert p.lstat()==s
    return dict(ref=ref,device=s.st_dev,inode=s.st_ino,mode=stat.S_IMODE(s.st_mode),
                gid=s.st_gid,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)


def ref(p):
    return entry(p)['ref']


def bound(r):
    p=Path(r['path'])
    assert ref(p)==r,p
    raw=p.read_bytes()
    assert sha(raw)==r['sha256']
    return json.loads(raw)


def git(*argv,stdin=None):
    return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-c','safe.directory='+str(REPO),
                                   '-C',str(REPO),*argv],input=stdin,timeout=90)


def tip():
    rev=git('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[a-f0-9]{40}',rev)
    git('merge-base','--is-ancestor',REV,rev)
    return rev


def prior(epoch):
    assert epoch in (229,230)
    content=(HERE/'prior.json').read_bytes()
    assert sha(content)==FROZEN
    return json.loads(content)[str(epoch)]


def relocated(before,root):
    moved=entry(root/Path(before['ref']['path']).name)
    assert moved['ref']['sha256']==before['ref']['sha256'] and moved|dict(ref=before['ref'])==before
    return moved['ref']


def source_check(revision,expected):
    names=sorted(expected)
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts and '\n' not in n for n in names)
    for start in range(0,len(names),32):
        portion=names[start:start+32]
        payload=''.join(f'{revision}:{name}\n' for name in portion).encode()
        raw=git('cat-file','--batch',stdin=payload)
        pos=0
        for name in portion:
            off=raw.index(b'\n',pos)
            header=raw[pos:off].split()
            assert len(header)==3 and header[1]==b'blob',name
            pos=off+1
            end=pos+int(header[-1])
            assert sha(raw[pos:end])==expected[name] and raw[end:end+1]==b'\n',name
            pos=end+1
        assert pos==len(raw)


def merge_checked(target,source):
    for path,digest in source.items():
        assert target.setdefault(path,digest)==digest,path


def paths(epoch):
    model=prior(epoch)
    state=Path(model['package'])
    return (model,state,Path(model['runtime']),V/(state.name+'-retained'+SUFFIX),
            V/(state.name+'-staged'+SUFFIX),A/('unused-verifier-to'+SUFFIX)/str(epoch))


def preserved(model):
    for row in model['protected']:
        assert entry(row['ref']['path'])==row
    return model['protected']


def current_lane(epoch,pair,location=None):
    model,state,runtime,archive,_,_=paths(epoch)
    preserved(model)
    location=state if location is None else Path(location)
    observed={name:relocated(item,location) for name,item in model['members'].items()}
    original={name:item['ref'] for name,item in model['members'].items()}
    installed=bound(observed['installation.json'])
    scope=bound(observed['dispatch-scope.json'])
    release=bound(observed['verification-release.json'] if epoch==229 else scope['roster_release'])
    assert scope['actor']==original['verify-private.py']
    registration=ref(runtime/'cadence-registration.json')
    claim=bound(registration)
    watcher=bound(ref(runtime/'terminal-watcher.json'))
    assert watcher['registration']==registration and watcher['watcher']['InvocationID']==model['watcher_iid']
    profile=bound(claim['profile'])
    assert claim['invocation_id']==model['producer_iid'] and claim['launched']
    assert claim['unit']==scope['producer']==profile['unit'] and watcher['unit']==profile['terminal_unit']
    assert claim['profile']==scope['guarded_replay_profile'] and profile['epoch']==epoch
    assert watcher['publication_authorized'] is claim['canonical_epoch_publication_authorized'] is False
    assert scope['reader']==pair['reader'] and scope['publication_authorized'] is release['publication_authorized'] is False
    assert scope['verification_roster']==release['native_builds']['roster']
    for role,key in [('native','roster'),('fleet','fleet')]:
        legacy=release['native_builds'][key]
        assert legacy['sha256']==OLD[role] and bound(legacy)['artifact']==release[key]
        assert bound(legacy)['source_revision']==BASE
        for rec in legacy,pair['controls'][role]:
            assert bound(rec)['source_hashes'][scope['actor_source']]==scope['actor']['sha256']
    collector=release['native_builds']['collector']
    assert collector['sha256']==COLLECTORS[epoch]
    assert bound(collector)['artifact']==watcher['artifact'] and bound(collector)['tests_passed']
    assert watcher['artifact']==(release if epoch==229 else release[TAG])['collector']
    source=scope['actor_source']
    for rev in (scope['actor_revision'],BASE,REV,pair['checked_source']):
        git('merge-base','--is-ancestor',rev,pair['checked_source'])
        assert sha(git('show',rev+':'+source))==scope['actor']['sha256']
    previous=git('show',BASE+':'+MODULE)
    current=git('show',REV+':'+MODULE)
    worker=('qa-foundation-229-98994104-bank98989414-private-verification-v1.service' if epoch==229
            else 'qa-foundation-230-99689371-retained-private-verification-v2.service')
    for unit in scope['handback_unit'],scope['collection_unit'],worker,source:
        assert unit.encode() in previous and unit.encode() in current
    for unit in ('foundation-212-91677935-retained-verification-dispatch-v1.service',
                 'qa-foundation-212-91677935-retained-private-verification-v1.service',
                 'foundation-212-91677935-retained-verification-collect-v1.service',
                 'foundation-231-99950049-strict-recovery-dispatch-v1.service',
                 'qa-foundation-231-99950049-strict-recovery-v1.service',
                 'foundation-231-99950049-strict-recovery-collect-v1.service'):
        assert unit.encode() not in previous and unit.encode() in current
    assert installed['units']=={u:original[u] for u in (scope['handback_unit'],scope['collection_unit'])}
    if epoch==229:
        assert original['installation.json']['sha256']=='773e13f39bdaed8982368d52e2fd81e1cf14f612960ddd344f24099fc41f2c94'
        assert installed['watcher_onsuccess']==original['terminal-onsuccess.conf']
        assert installed['standing_fit']==original['standing-fit.json'] and installed['prepared']==original['prepared.json']
        assert bound(observed['standing-fit.json'])['prepared']==bound(observed['prepared.json'])['scope']==original['dispatch-scope.json']
        assert installed['automatic_full_poh_installed'] and not installed['verifier_admitted']
        assert installed['watcher']==ref(runtime/'terminal-watcher.json')
        assert release['registration']==registration and release['producer_invocation']==claim['invocation_id']
        assert bound(release['producer_release'])['fifth229_98994104']['profile']==claim['profile']
        assert scope['roster_release']==original['verification-release.json']
        assert (location/'terminal-onsuccess.conf').read_text()=='[Unit]\nOnSuccess='+scope['handback_unit']+'\n'
        assert profile['strict_overlap_required']['positions']==7741 and profile['expected_positions']==15636
        assert len(bound(collector)['source_hashes'])==119
    else:
        receipt=pin(HISTORIC,'c877b99c0fb3bb23d14b997636ac8432c1f1efba59b09fc63440901cbcbfd327')
        history=bound(receipt)
        prepared=bound(history['prepared'])
        assert history['installation']==original['installation.json'] and history['scope']==original['dispatch-scope.json']
        assert history['release']==scope['roster_release'] and history['registration']==registration
        assert history['watcher']==ref(runtime/'terminal-watcher.json')
        assert watcher['private_verification_installed']==installed['prior_installation']==prepared['old_installation']
        assert watcher['watcher']['OnSuccess']==scope['handback_unit']
        assert history['old_retained_scope']==ref(Path(history['old_directory'])/'dispatch-scope.json')
        assert ref(Path(history['old_directory'])/'installation.json')['sha256']==installed['prior_installation']['sha256']
        assert profile['strict_overlap_required']['positions']==15540 and profile['expected_positions']==23727
        assert len(bound(collector)['source_hashes'])==112
    return dict(original=original,installed=installed,scope=scope,release=release,watcher=watcher,
                claim=claim,profile=profile,worker=worker,location=location)


def candidate(epoch,pair,old):
    model,state,runtime,archive,_,_=paths(epoch)
    prev=old['scope']['roster_release']
    if epoch==229:
        prev=pin(archive/'verification-release.json',prev['sha256'])
    release=copy.deepcopy(old['release'])
    release.update(roster=pair['artifacts']['native'],fleet=pair['artifacts']['fleet'],
                   verification_donor_predecessor=prev)
    release['native_builds'].update(roster=pair['controls']['native'],fleet=pair['controls']['fleet'])
    release['source_revision' if epoch==229 else 'operator_revision']=REV
    digest=sha(raw_doc(release))
    target=state/'verification-release.json' if epoch==229 else runtime/f'dispatch-release-{digest}.json'
    scope=old['scope']|dict(verification_roster=pair['controls']['native'],roster_release=pin(target,digest))
    scope_ref=pin(state/'dispatch-scope.json',sha(raw_doc(scope)))
    dis=scope['handback_unit']
    old_sha=old['original']['dispatch-scope.json']['sha256'].encode()
    body=(old['location']/dis).read_bytes()
    assert body.count(old_sha)==1 and body.endswith(b'dispatch '+old_sha+b'\n')
    updated=body.replace(old_sha,scope_ref['sha256'].encode())
    units=old['installed']['units']|{dis:pin(state/dis,sha(updated))}
    # A historical quote cannot authorize a new verifier admission.
    ins=dict(actor=scope['actor'],scope=scope_ref,verification_release=scope['roster_release'],
             units=units,source_revision=REV,donor_transition=True,publication_authorized=False,
             admission_issued=False,verifier_admitted=False,verifier_requires_fresh_postclosure_fit=True,
             producer_release_unchanged=True,watcher=ref(runtime/'terminal-watcher.json'),
             prior_installation=pin(archive/'installation.json',old['original']['installation.json']['sha256']))
    if epoch==229:
        ins.update(watcher_onsuccess=old['installed']['watcher_onsuccess'],automatic_full_poh_installed=True,
                   previous_standing_fit=pin(archive/'standing-fit.json',old['original']['standing-fit.json']['sha256']),
                   previous_prepared=pin(archive/'prepared.json',old['original']['prepared.json']['sha256']))
    else:
        ins.update(prior_transition=ref(HISTORIC))
    generation=dict(scope=scope,release=release,installation=ins,dispatch=updated.decode())
    validate_candidate(epoch,pair,old,generation)
    return generation


def validate_candidate(epoch,pair,old,new):
    model,state,runtime,archive,_,_=paths(epoch)
    assert set(new)=={'scope','release','installation','dispatch'}
    scope,release,install=(new[k] for k in ('scope','release','installation'))
    oldscope=old['scope']
    assert scope==oldscope|dict(roster_release=scope['roster_release'],verification_roster=pair['controls']['native'])
    assert set(scope)==set(oldscope)
    digest=sha(raw_doc(release))
    assert scope['roster_release']==pin(state/'verification-release.json' if epoch==229 else
                                      runtime/f'dispatch-release-{digest}.json',digest)
    previous=pin(archive/'verification-release.json',oldscope['roster_release']['sha256']) if epoch==229 else oldscope['roster_release']
    assert release==old['release']|dict(
        roster=pair['artifacts']['native'],fleet=pair['artifacts']['fleet'],verification_donor_predecessor=previous,
        native_builds=dict(roster=pair['controls']['native'],fleet=pair['controls']['fleet'],
                           collector=old['release']['native_builds']['collector']))|{'source_revision' if epoch==229 else 'operator_revision':REV}
    assert install['scope']==pin(state/'dispatch-scope.json',sha(raw_doc(scope)))
    assert install['verification_release']==scope['roster_release'] and install['actor']==oldscope['actor']
    assert install['verifier_requires_fresh_postclosure_fit'] and install['producer_release_unchanged']
    assert install['admission_issued'] is install['publication_authorized'] is install['verifier_admitted'] is False
    assert install['prior_installation']==pin(archive/'installation.json',old['original']['installation.json']['sha256'])
    dis=scope['handback_unit']
    assert install['units']==old['installed']['units']|{dis:pin(state/dis,sha(new['dispatch'].encode()))}
    assert new['dispatch'].replace(install['scope']['sha256'],old['original']['dispatch-scope.json']['sha256'])==(old['location']/dis).read_text()
    assert new['dispatch'].count(install['scope']['sha256'])==1
    assert install['source_revision']==REV and install['donor_transition'] is True
    assert install['watcher']==ref(runtime/'terminal-watcher.json')
    common={'actor','scope','verification_release','units','source_revision','donor_transition',
            'publication_authorized','admission_issued','verifier_admitted','verifier_requires_fresh_postclosure_fit',
            'producer_release_unchanged','watcher','prior_installation'}
    if epoch==229:
        assert set(install)==common|{'watcher_onsuccess','automatic_full_poh_installed','previous_standing_fit','previous_prepared'}
        assert install['watcher_onsuccess']==old['original']['terminal-onsuccess.conf']
        assert install['automatic_full_poh_installed'] is True
        for key,name in (('previous_standing_fit','standing-fit.json'),('previous_prepared','prepared.json')):
            assert install[key]==pin(archive/name,old['original'][name]['sha256'])
    else:
        assert set(install)==common|{'prior_transition'} and install['prior_transition']==ref(HISTORIC)


def members(epoch,old,generation):
    """Only three E230 files and four E229 files change in the new package."""
    scope=generation['scope']
    unchanged=['verify-private.py',scope['collection_unit']]
    if epoch==229:unchanged.append('terminal-onsuccess.conf')
    payload={name:(old['location']/name).read_bytes() for name in unchanged}
    assert all(sha(data)==old['original'][name]['sha256'] for name,data in payload.items())
    payload['dispatch-scope.json']=raw_doc(scope)
    payload['installation.json']=raw_doc(generation['installation'])
    payload[scope['handback_unit']]=generation['dispatch'].encode()
    if epoch==229:payload['verification-release.json']=raw_doc(generation['release'])
    return payload



EXPECTED='b4fe112b5160e73a90ee08f9a97e3c45fe31b1b2d999d4927ae5d1e3cee2f17b'
PROJECT='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
PROFILE='30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1'
PREFLIGHT='9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe'
DONOR_RELEASE=pin(V/'horizon231-99950049-controls-strict-v997-dec12-v1-native/native-roster-release.json',
                  'b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783')
FIFTH_STRICT='native262::foundation_roster::strict229_fifth::tests::strict229_plan_requires_private_exact_bounds'
FIFTH_HANDOFF='native262::foundation_roster::verification_handoff::tests::fifth229_verifier_is_separate_and_reuses_only_drained_replay_cores'
STRICT231='native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact'


def expected():
    b=(HERE/'expected.json').read_bytes()
    assert sha(b)==EXPECTED
    data=json.loads(b)
    assert data['source_revision']==REV and data['production_kit_sha256']==PREPARED
    assert data['original_revision']==BASE
    return data


SUPPORT='263fe5cdd5af2ad72573e0092755b931abba9a39ce6c8b6f522c85478f596173'
def support():
    raw=(HERE/'support.json').read_bytes()
    assert sha(raw)==SUPPORT
    rows=json.loads(raw)
    assert len(rows)==14 and len({x['ref']['path'] for x in rows})==14
    assert all(entry(x['ref']['path'])==x for x in rows)
    return [x['ref'] for x in rows]


def successful_tests(tests,prior_tests,extra):
    assert set(tests)==set(prior_tests)|set(extra)
    for name,log in tests.items():
        assert 'test '+name+' ... ok' in log.splitlines(),name
        assert '1 passed; 0 failed; 0 ignored;' in log,name


def check_build(role,check,build,actual,launch,admission,drain,kit,previous):
    iid=launch['owner']['InvocationID']
    assert re.fullmatch('[a-f0-9]{32}',iid)
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert drain['launch']==build['launch'] and drain['build']==build['native_build']
    assert drain['invocation_id']==iid==actual['invocation_id'] and drain['pid1_success']==build['pid1_success']
    assert drain['unit']==admission['unit']==kit['unit'] and actual['admission']==launch['admission']
    assert actual['publication_authorized'] is build['publication_authorized'] is False
    assert build['tests_passed'] is True and build['artifact']==actual['artifact']
    assert build['source_revision']==kit['source_revision']==REV
    if role=='collector':
        assert actual['compiled_checkout']==actual['final_checkout']==REV
        assert build['source_hashes']==actual['source_inputs']
        assert build['compiled_depfiles']==actual['per_depfile_source_inputs']
    else:
        assert actual['source_revision']==REV and actual['tests_passed']
        assert build['source_hashes']==actual['source_hashes']
        assert build['per_depfile_source_hashes']==actual['per_depfile_source_hashes']
    assert len(build['source_hashes'])==check['source_count']
    assert sha(raw_doc(build['source_hashes']))==check['source_map_sha256']
    tests=build['additional_exact_tests']
    assert tests==actual['additional_exact_tests']
    assert [x['name'] for x in kit['additional_tests']]==check['additional_selectors']
    successful_tests(tests,previous['additional_exact_tests'],check['additional_selectors'])
    if role=='native':assert {FIFTH_STRICT,FIFTH_HANDOFF,STRICT231}<=tests.keys()


def handoff_bindings(handoff,release,installation,scope):
    assert handoff['producer_admitted'] is handoff['publication_authorized'] is False
    assert handoff['source_revision']==release['operator_revision']==installation['source_revision']==REV
    assert handoff['check']['startup_scope_verified'] and not handoff['check']['worker_started']
    assert handoff['check']['admission_issued'] is False
    assert release['publication_authorized'] is release['admission_issued'] is False
    assert release['schema']=='foundation-epoch212-91677935-retained-dispatch-release-v1'
    assert installation['publication_authorized'] is installation['admission_issued'] is False
    assert scope['publication_authorized'] is False
    assert handoff['native_builds']==release['native_builds'] and set(release['native_builds'])=={'roster','collector','fleet'}
    assert scope['guarded_replay_profile']==release['retained212_91677935']['profile']==pin(RUNTIME/'profile.json',PROFILE)
    assert release['retained212_91677935']['preflight']==pin(RUNTIME/'preflight.json',PREFLIGHT)
    assert handoff['release']==scope['roster_release']
    assert handoff['scope']==installation['scope'] and installation['actor']==scope['actor']
    assert scope['verification_roster']==release['native_builds']['roster']
    assert scope['actor_revision']==REV and scope['verifier_cpus']==[20,21]
    assert scope['producer']=='horizon-qualify-212-91677935-retained-disk-v1.service'


def accepted_pair(handoff_sha,*,historical=None):
    """Authenticate the three E212 builds, keeping each predecessor collector unchanged."""
    assert re.fullmatch('[0-9a-f]{64}',handoff_sha)
    current=tip() if historical is None else historical
    assert re.fullmatch('[0-9a-f]{40}',current)
    git('merge-base','--is-ancestor',REV,current)
    summary=expected()
    helpers=support()
    handoff=pin(RUNTIME/'qualified-controls-handoff.json',handoff_sha)
    approved=bound(handoff)
    assert approved['installation']==ref(VERIFY/'installation.json')
    assert approved['verification_seal']==ref(VERIFY/'deployment-seal-receipt.json')
    assert approved['scope']==ref(VERIFY/'dispatch-scope.json')
    release_sha=approved['release']['sha256']
    assert re.fullmatch('[a-f0-9]{64}',release_sha)
    assert approved['release']==pin(RUNTIME/f'dispatch-release-{release_sha}.json',release_sha)
    release=bound(approved['release'])
    installation=bound(approved['installation'])
    scope=bound(approved['scope'])
    handoff_bindings(approved,release,installation,scope)
    assert ref(RUNTIME/'profile.json')==pin(RUNTIME/'profile.json',PROFILE)
    assert ref(RUNTIME/'preflight.json')==pin(RUNTIME/'preflight.json',PREFLIGHT)
    assert scope['actor']==ref(VERIFY/'verify-private.py')
    assert scope['actor_source']=='scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verify_private.py'
    prepared=pin(KIT/'prepared-kits.json',PREPARED)
    fixed=bound(prepared)
    packet=ref(KIT/'sealed-kits.json')
    kits=bound(packet)
    assert set(fixed)==set(kits)=={'native','collector','fleet'}
    native=ref(CONTROLS/'native-roster-release.json')
    delivery=bound(native)
    assert delivery==dict(schema='foundation-private-verification-roster-release-v1',build=approved['native_builds']['roster'],
                          roster=release['roster'],source_revision=REV,producer_admitted=False,publication_authorized=False)
    compiled={}
    images={}
    refs={}
    ledger={}
    for role,label in [('native','roster'),('collector','collector'),('fleet','fleet')]:
        kit=kits[role]
        assert {k:v for k,v in kit.items() if k not in ('seal','sealed')}==fixed[role]
        assert kit['sealed'] is True
        check=summary['expected'][role]
        assert kit['donor_acceptance']==check['donor_acceptance']
        previous=bound(kit['donor_acceptance'])
        root=Path(kit['kit'])
        assert root==V/('horizon212-91677935-controls-retained-v998-dec12-v1-'+role)
        assert kit['seal']==ref(root/'deployment-seal-receipt.json')
        seal=bound(kit['seal'])
        assert seal['destination']==str(root) and seal['plan_sha256']==kit['plan']['sha256']
        plan=bound(kit['plan'])
        assert plan['destination']==str(root)
        files={row['name']:pin(root/row['name'],row['sha256']) for row in plan['members']}
        assert set(files)=={'admit.py','build.py','sources.json','account_controller.py'}
        assert files['account_controller.py']['sha256']==PROJECT
        accepted=approved['native_builds'][label]
        assert accepted==ref(root/'accepted-build.json')
        build=bound(accepted)
        assert build['launch']==ref(root/'launch.json') and build['native_build']==ref(root/'output/build.json')
        actual=bound(build['native_build'])
        launch=bound(build['launch'])
        admission=bound(launch['admission'])
        assert admission['actor']==files['build.py'] and admission['source']==files['sources.json']
        assert admission['roster_release']==DONOR_RELEASE and not admission['publication_authorized']
        drain_ref=ref(root/'verified-drain.json')
        drain=bound(drain_ref)
        check_build(role,check,build,actual,launch,admission,drain,kit,previous)
        if role=='fleet':
            gate=bound(build['native_registry_test_prerequisite'])
            assert gate['native_release']==native and gate['native_acceptance']==refs['native']
            assert gate['native_launch']==bound(refs['native'])['launch']
            selectors=gate['selectors']
            assert len(set(selectors))==len(selectors)==78
            assert STRICT231 in selectors and set(summary['expected']['native']['additional_selectors'])<=set(selectors)
            assert set(selectors)<=bound(refs['native'])['additional_exact_tests'].keys()
        if role!='collector':
            assert build['source_hashes'][scope['actor_source']]==scope['actor']['sha256']
            for lane in summary['lanes'].values():
                assert build['source_hashes'][lane['actor_source']]==lane['actor']['sha256']
        assert build['artifact']==(release['retained212_91677935'] if role=='collector' else release)[label]
        refs[role]=accepted
        images[role]=build['artifact']
        ledger[role]=dict(drain=drain_ref,owner=drain['invocation_id'],accepted=accepted,
                          tests=len(build['additional_exact_tests']),source_count=len(build['source_hashes']))
        merge_checked(compiled,build['source_hashes'])
    for e in (229,230):
        r=summary['lanes'][str(e)]['collector']
        assert r['sha256']==COLLECTORS[e]
        old=bound(r)
        assert old['tests_passed'] and not old['publication_authorized']
        git('merge-base','--is-ancestor',old['source_revision'],current)
        merge_checked(compiled,old['source_hashes'])
    reader=bound(READER)
    merge_checked(compiled,reader['compiled_sources'])
    assert len(compiled)==summary['expected_union_count'] and sha(raw_doc(compiled))==summary['expected_union_sha256']
    source_check(REV,compiled)
    if current!=REV:source_check(current,compiled)
    catalog=json.loads(catalog_bytes())
    assert reader['revision']==catalog['reader']
    assert not git('diff','--name-only',reader['revision'],current,'--',*catalog['compared_paths'])
    if historical is None:assert tip()==current
    return dict(handoff=handoff,support=helpers,controls=refs,native_release=native,release=approved['release'],packet=packet,ledger=ledger,
                artifacts=images,reader=reader['artifacts']['verify_archive'],checked_source=current,checked_count=len(compiled))
