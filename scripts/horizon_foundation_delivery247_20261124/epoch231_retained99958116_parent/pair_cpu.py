"""Authenticate both corrected E266 builds against the exact previous pair."""
import json
from pathlib import Path
import re

if not __debug__:
    raise SystemExit('Assertions must be enabled')

BUILD='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
RESTORED='b47db3371b050db77234799b50048669f68208fb'
BASE='c47415978a0e65cf104d683c74f27959b8718373'
PREFIX='scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_cpuquote_v2/'
EXTRAS={
    PREFIX+'source-relocations.json':'6d88a2fca7e981817b1e86f315e44210c2d910276f82ea8631c1f8d1f2c307ab',
    PREFIX+'new-selectors.json':'224e4faa6690b503be31e0e44149113b0144bf71e506baa5c9816133a3005556',
    PREFIX+'donor-contract.json':'749c3f35707945ea89764991cc2ae8b35a65db30ef02d63207e1d870c31fe2c6',
}
STEM='horizon266-115161723-controls-cpuquote-v1004-dec12-v2-'
V=Path('/var/lib/jetstreamer')
MODULE='tools/singleton211-launch/src/native262/foundation_roster.rs'
DISK=MODULE[:-3]+'/disk230.rs'
CHANGED={
    MODULE:'20476dae3a1e58f7a6db5498c931e2f1642ad8848c431da57f7d46367162a9bb',
    DISK:'334ce44f105142cec11de45ef3b22e14108510796884a96a09a43286e03531b5',
}
COPIES={p:p[:-3]+'_cpuquote266_115161723_v2.rs' for p in CHANGED}
TESTS={
    'native262::foundation_roster::roster_tests::retained_266_115161723_production_cpu_quote_and_guard_route_are_exact',
    'native262::foundation_roster::disk230::tests::retained_266_115161723_active_service_affinity_preserves_the_exact_six_cores',
}


def arguments(native,fleet,release):
    result={}
    for role,digest in (('native',native),('fleet',fleet),('release',release)):
        assert re.fullmatch('[a-f0-9]{64}',digest) and int(digest,16)
        directory=V/(STEM+('fleet' if role=='fleet' else 'native'))
        path=directory/('native-roster-release.json' if role=='release' else 'accepted-build.json')
        result[role]=dict(path=str(path),sha256=digest)
    assert len({native,fleet,release})==3
    return result


def bindings(pair):
    result=arguments(pair['controls']['native']['sha256'],pair['controls']['fleet']['sha256'],
                     pair['native_release']['sha256'])
    assert pair['controls']['native']==pair['handoff']==result['native']
    assert pair['controls']['fleet']==result['fleet'] and pair['native_release']==result['release']
    return result


def overlay(mapping):
    return {p:CHANGED.get(p,digest) for p,digest in mapping.items()}


def compare(Q,N,role,prior,actual):
    assert role in {'native','fleet'}
    assert prior['source_revision']==N.BUILD and actual['source_revision']==BUILD
    assert set(CHANGED)<=prior['source_hashes'].keys()
    assert all(prior['source_hashes'][p]==N.CHANGED[p]!=h for p,h in CHANGED.items())
    assert actual['source_hashes']==overlay(prior['source_hashes'])
    assert actual['per_depfile_source_hashes']=={n:overlay(values) for n,values in prior['per_depfile_source_hashes'].items()}
    depfiles=actual['per_depfile_source_hashes']
    assert set(actual['source_hashes'])=={p for values in depfiles.values() for p in values}
    assert all(actual['source_hashes'][p]==h for m in depfiles.values() for p,h in m.items())
    assert len(actual['source_hashes'])=={'native':311,'fleet':684}[role]
    expected=set(prior['additional_exact_tests'])|(TESTS if role=='native' else set())
    assert set(actual['additional_exact_tests'])==expected
    assert len(expected)=={'native':138,'fleet':53}[role]
    Q.selector_outputs(actual)


def registry(Q,refs,release,selected,previous,gate,gate_ref):
    n,f=selected['native'],selected['fleet']
    assert Q.release_fields(release,refs['release'],n,f,gate)==BUILD
    assert release['build']==refs['native'] and gate_ref==f['native_registry_test_prerequisite']
    assert gate_ref['path']==str(V/(STEM+'fleet')/'native-registry-tests.json')
    names=sorted(set(previous['selectors'])|TESTS)
    assert len(names)==99 and set(names)<=n['additional_exact_tests'].keys()
    assert gate==dict(previous,native_release=refs['release'],native_acceptance=refs['native'],
        native_launch=n['launch'],native_source_revision=BUILD,source_revision=BUILD,
        compiled_input_count=311,selectors=names,fleet_test_execution_claimed=False)


def source(Q,N,tip):
    # The correction forks the first private E266 build. Its public child restores
    # all five canonical modules. The parent must merge that child with BASE.
    assert Q.git('rev-parse',BUILD+'^').decode().strip()==N.BUILD
    assert Q.git('rev-parse',RESTORED+'^').decode().strip()==BUILD
    assert Q.git('diff','--name-only',BUILD,RESTORED).decode().splitlines()==sorted(N.CHANGED)
    assert Q.git('diff','--name-only','--diff-filter=M',N.BUILD,BUILD).decode().splitlines()==sorted(CHANGED)
    assert MODULE==N.MODULE and set(CHANGED)<N.CHANGED.keys()
    assert not set(COPIES.values())&set(N.COPIES.values())
    def raw(p):
        return Q.git('show',BUILD+':'+p)
    assert json.loads(raw(PREFIX+'source-relocations.json'))==COPIES
    assert set(json.loads(raw(PREFIX+'new-selectors.json')))==TESTS
    donors=json.loads(raw(PREFIX+'donor-contract.json'))
    assert donors['registry']==N.REGISTRY
    for role in ('native','fleet'):
        assert donors[role]['accepted-build.json']==N.ACCEPTED[role]
    original={}
    for acceptance in Q.ACCEPTED.values():
        for p,digest in Q.bound(acceptance)['source_hashes'].items():
            assert original.setdefault(p,digest)==digest
    assert len(original)==823
    original.update({Q.SIBLING:Q.OVERLAY,Q.ACTOR:Q.PUB})
    original.update(N.ADDED)
    original.update({N.COPIES[p]:v for p,v in N.CHANGED.items()})
    assert len(original)==834
    current=original|{COPIES[p]:v for p,v in CHANGED.items()}
    assert len(current)==836
    proof=current|EXTRAS|{N.MAP:N.MAP_SHA}
    Q.blobs(BUILD,proof|N.CHANGED|CHANGED)
    for commit in (RESTORED,tip):
        Q.blobs(commit,proof)
    native=raw(MODULE).decode()
    disk=raw(DISK).decode()
    for item in ('retained266_115161723::UNIT => Some(retained266_115161723::CPUS)',
                 'fixed_266_producer_cpus(scope.replay.unit)) => cpus',
                 'check_first_hourly_placement(scope, scope.all_cpus)?;',
                 'six_cpu_hourly_producer(scope.replay.unit)', 'else if sampled_ext4_guard(guard)'):
        assert item in native,item
    assert 'retained266_115161723::UNIT' in native.split('fn six_cpu_hourly_producer(',1)[1].split('}',1)[0]
    assert 'retained266_115161723::GUARD' in native.split('fn sampled_ext4_guard(',1)[1].split('}',1)[0]
    assert 'checked_ext4_owner_affinity(scope, &owner)?;' in disk
    assert 'retained266_115161723::live_startup(&startup, &profile, invocation, pid, mount_ns)?;' in disk
    assert 'live::finite_owner(&owner, scope.unit, invocation, scope.producer_memory)?;' in disk
    assert 'focused::Focused::verify_live_readonly_inputs(&profile, pid)?;' in disk
    assert Q.git('show',N.BUILD+':'+N.HANDOFF)==raw(N.HANDOFF)
    return dict(revision=BUILD,restoration=RESTORED,minimum=BASE,restored_inputs=len(current),
                copies=COPIES,changed=CHANGED,reviewed=EXTRAS,exact_native_tests=sorted(TESTS))


def controls(Q,N,tip,refs):
    assert refs==arguments(*(refs[k]['sha256'] for k in ('native','fleet','release')))
    for rev in BASE,RESTORED:
        Q.git('merge-base','--is-ancestor',rev,tip)
    base=N.controls(Q,tip)
    proof=source(Q,N,tip)
    selected={}
    ledger={('initial266_'+name if name in {'native','fleet'} else name):row for name,row in base['ledger'].items()}
    for role in ('native','fleet'):
        r=refs[role]
        b=selected[role]=Q.build_proof(role,r)
        compare(Q,N,role,Q.bound(N.ACCEPTED[role]),b)
        assert b==Q.bound(b['native_build'])|{k:b[k] for k in ('launch','native_build','pid1_success')}
        ledger[role]=dict(accepted=r,drain=Q.ref(Path(r['path']).with_name('verified-drain.json')),
                          owner=b['invocation_id'],artifact=b['artifact'],tests=len(b['additional_exact_tests']),
                          compiled_inputs=len(b['source_hashes']))
    assert len(ledger)==len({row['owner'] for row in ledger.values()})==9
    assert selected['native']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']==selected['fleet']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']
    gate_ref=selected['fleet']['native_registry_test_prerequisite']
    registry(Q,refs,Q.bound(refs['release']),selected,Q.bound(N.REGISTRY),Q.bound(gate_ref),gate_ref)
    extra=base['retained_evidence']+[N.NATIVE,N.REGISTRY,*N.ACCEPTED.values(),ledger['native']['drain'],ledger['fleet']['drain']]
    result=base|dict(controls=base['controls']|{r:refs[r] for r in selected},
                     artifacts=base['artifacts']|{r:b['artifact'] for r,b in selected.items()},
                     native_release=refs['release'],handoff=refs['native'],registry=gate_ref,
                     ledger=ledger,cpu_correction=proof,retained_evidence=extra)
    assert bindings(result)==refs
    return result
