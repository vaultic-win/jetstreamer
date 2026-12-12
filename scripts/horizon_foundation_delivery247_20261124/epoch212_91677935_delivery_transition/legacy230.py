"""Historical E230 proof, with the three E212 control files retained by exact inode.

This is a source-level adaptation of the digest-pinned v999 reader. It never
changes the historical module, globals, or receipts. The read-only tests reverse
the three path checks and the two corresponding reads and compare both bodies.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy

if not __debug__:
    raise SystemExit('Assertions must be enabled')

LEGACY=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-retained212-v999-dec12-v1')
OP=LEGACY/'operator/transition.py'
OP_DIGEST='691aa1a9ef1698ebe9eefcfb91b01caf48522b38ea94e51685659a0ff516119c'
ORIGINAL=dict(path=str(LEGACY/'230/installed.json'),sha256='a8662886bd645a01663f77344085f0e938f64e5b7b4118367671134859cb7927')
SUMMARY_DIGEST='df8970cdf27a129b66907966e08e7d2670548b045ba8798c936b5759ce88b7f5'


def fields(result):
    moves,rows=result
    return dict(moves=[dict(before=dict(key),after=v) for key,v in sorted(moves.items())],evidence=rows)


def history(policy, location):
    model,state,runtime,archive,dest,stage=policy.paths(212)
    assert location in (state,archive)
    old={n:policy.relocated(row,location) for n,row in model['members'].items()}
    def original(name):
        expected=model['members'][name]['ref']
        assert expected['path']==str(state/name) and old[name]['sha256']==expected['sha256']
        return expected

    assert policy.ref(OP)==policy.pin(OP,OP_DIGEST)
    legacy=runpy.run_path(str(OP))
    C=legacy['C']
    assert C.VERIFY==state and C.RUNTIME==runtime and C.REV==policy.BASE
    generation=legacy['generation']
    validate_prepared=legacy['validate_prepared']
    check_history=legacy['check_history']
    COLLECTORS=C.COLLECTORS
    CONTROLS=C.CONTROLS
    DONOR_RELEASE=C.DONOR_RELEASE
    KIT=C.KIT
    PREFLIGHT=C.PREFLIGHT
    PREPARED=C.PREPARED
    PROFILE=C.PROFILE
    PROJECT=C.PROJECT
    READER=C.READER
    REV=C.REV
    RUNTIME=C.RUNTIME
    STRICT231=C.STRICT231
    V=C.V
    VERIFY=C.VERIFY
    bound=C.bound
    catalog_bytes=C.catalog_bytes
    check_build=C.check_build
    expected=C.expected
    git=C.git
    handoff_bindings=C.handoff_bindings
    merge_checked=C.merge_checked
    pin=C.pin
    raw_doc=C.raw_doc
    ref=C.ref
    sha=C.sha
    source_check=C.source_check
    support=C.support
    tip=C.tip
    retained_refs=old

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
        assert approved['installation']==original('installation.json')
        assert approved['verification_seal']==original('deployment-seal-receipt.json')
        assert approved['scope']==original('dispatch-scope.json')
        release_sha=approved['release']['sha256']
        assert re.fullmatch('[a-f0-9]{64}',release_sha)
        assert approved['release']==pin(RUNTIME/f'dispatch-release-{release_sha}.json',release_sha)
        release=bound(approved['release'])
        installation=bound(retained_refs['installation.json'])
        scope=bound(retained_refs['dispatch-scope.json'])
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

    def mapping(epoch,installed):
        """Supply the v999 mapping format, plus explicit evidence for the new donor.

        Always require the exact root-supplied receipt. Never discover a replacement
        owner, launch or newer source revision during historical reporting.
        """
        model,state,runtime,archive,dest,stage=C.paths(epoch)
        assert installed['path']==str(stage/'installed.json')
        proof=C.bound(installed)
        assert proof['prepared']['path']==str(stage/'prepared.json')
        d=C.bound(proof['prepared'])
        pair=proof['pair']
        assert pair==accepted_pair(pair['handoff']['sha256'],historical=pair['checked_source'])
        old,new,raw=generation(epoch,pair,archive)
        validate_prepared(epoch,d,pair,old,new,raw,archive,state)
        check_history(epoch,old,proof)
        assert proof['old_installation']==C.ref(archive/'installation.json')
        assert proof['old_scope']==C.ref(archive/'dispatch-scope.json')
        assert proof['new_seal']==C.ref(state/'deployment-seal-receipt.json')
        for key in 'installation','release','scope':
            assert proof[key]==d[key]==C.ref(d[key]['path'])
        moves={}
        for name,row in model['members'].items():
            target=C.relocated(row,archive)
            former=row['ref']
            if name not in d['staged'] or d['staged'][name]['ref']['sha256']!=former['sha256']:
                moves[tuple(sorted(former.items()))]=target
            else:
                assert C.ref(state/name)==former
        evidence=[installed,proof['prepared'],proof['old_installation'],proof['old_scope'],
                  proof['installation'],proof['scope'],proof['release'],proof['new_seal'],pair['native_release'],pair['handoff'],*pair['controls'].values()]
        return moves,evidence
    result=mapping(230,ORIGINAL)
    assert policy.sha(policy.raw_doc(fields(result)))==SUMMARY_DIGEST
    if location==state:
        assert result==legacy['mapping'](230,ORIGINAL)
    return result
