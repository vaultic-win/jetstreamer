"""Bounded native and fleet recipes for the E264 dispatcher alongside the staged E253 owner."""
import ast
import copy
import json
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
GATE=HERE.with_name('epoch264_114156709_after253_dispatch_v1')
BRIDGE=HERE.with_name('epoch212_91692166_namespace')
DONOR_DIR=HERE.with_name('epoch253_staged_compilers_v3')
G=runpy.run_path(str(DONOR_DIR/'operators.py'))
P=G['K']
B=runpy.run_path(str(BRIDGE/'staged253.py'))
S=runpy.run_path(str(GATE/'source_gate.py'))
Q,V,ROLES=B['Q'],B['V'],B['ROLES']
C,ORIGINAL,QDIR=P['C'],P['ORIGINAL'],P['QDIR']
sha,encode,pin,merge,once,additional=(P[n] for n in ('sha','encode','pin','merge','once','additional'))
coverage=P['K']['coverage']
PROJECTOR,SEALER_SHA=P['PROJECTOR'],P['SEALER_SHA']
REVISIONS=(S['BASE'],S['PRIVATE'],S['RESTORED'])
DONOR=S['DONOR']
ROOT_REVISION='271b0a5fbdfbfdd7ca00844288ed73cfa108f722'
OWNER_FIX='a0ee06c71916e5016b3facef649afb9963295431'
CONTRACT=pin(B['AUDIT']/'contract.json','5b78d288a6f4d2ae4ca5fece88618dd2da20462065e8459d124957a2a7b23ff6')
STAGED_TIP='b331af58a8932fd8ecf36b64ab40495c6a7d62fb'
DIGESTS=(
    'd4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465',
    'c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678',
    'dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5',
    'aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4',
    '57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a',
    '8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0',
)
CLAIM='1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044'
LINKS=B['arguments'](B['ORIGINAL'],DIGESTS,CLAIM)
PAIR=LINKS['staged']
RELEASE,NATIVE=PAIR['release'],PAIR['native']
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation264-after253-v3-private-dec13')
AUDIT=B['AUDIT'].parent/'264-114156709-after253-controls-dec13-v1'
PREFIX=S['PREFIX']
ROUTE,ACTOR=S['ROUTE'],S['ACTOR']
COUNTS={'native':(355,258),'fleet':(725,75),'collector':(159,381)}
HELPERS=('qualified_release.py','incident.py','source_proof.py','epoch227.py','account_controller.py','staged253.py')
FILES={'admit.py','build.py','sources.json',*HELPERS}
assert len(FILES)==9 and P['PREFIX']==S['STAGED'] and B['PRIVATE']==DONOR


def kit(role):
    assert role in ROLES
    return V/(PREFIX+role)


def unit(role):
    return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'


def controls(values,claim,completed=None):
    assert tuple(values)==DIGESTS and claim==CLAIM
    refs=B['arguments'](B['ORIGINAL'],values,claim,completed)
    assert B['checked'](refs)==refs
    return refs


def helpers():
    result={n:(BRIDGE/n).read_bytes() for n in HELPERS}
    assert sha(result['account_controller.py'])==PROJECTOR
    return result


def tests(role,overlay):
    assert role in ROLES
    assert overlay['required_tests']==S['NEW_TESTS'] and len(set(S['NEW_TESTS']))==2
    assert overlay['selectors']==[dict(selector=n,ignored=False) for n in S['NEW_TESTS']]
    return [dict(name=n,ignored=False) for n in S['NEW_TESTS']] if role=='native' else []


def expected_maps(role,prior,mapping):
    assert role in ROLES
    old=merge(prior)
    assert ACTOR not in old and {n for n in old if mapping[n]!=old[n]}=={ROUTE}
    assert {dep for dep,row in prior.items() if ROUTE in row}==(
        {B['LIB'],'roster-tests.d'} if role=='native' else {B['LIB']})
    result=S['maps'](prior,'next')
    changed=merge(result)
    assert len(changed)==COUNTS[role][0] and changed.items()<=mapping.items()
    assert changed.keys()-old.keys()=={ACTOR}
    assert changed[S['ORIGINAL']]==Q['VERIFY_ACTOR']['sha256']
    return result


def identifiers(role):
    return ((P['kit'](role).name,kit(role).name),(P['unit'](role),unit(role)),
            ('253-staged-v3-'+role+'-compile-','264-114156709-after253-v1-'+role+'-compile-'),
            (P['RELEASE']['path'],RELEASE['path']),(P['RELEASE']['sha256'],RELEASE['sha256']))


def admission(role,data,files):
    """Retain the locked fitter, projector, original owner checks and deadline."""
    source=data.decode()
    for before,after in identifiers(role):
        source=once(source,before,after)
    first=source.index('        seal=metadata(')
    end=source.index("        incident['no_interrupted_owners']",first)
    assert repr(P['PARENT_SEAL']) in source[first:end]
    bundle={n:sha(files[n]) for n in HELPERS}
    replacement="""        helpers=HELPER_HASHES
        seal=json.loads((KIT/'deployment-seal-receipt.json').read_bytes())
        assert seal['destination']==str(KIT) and seal['sealer_sha256']==SEALER_DIGEST
        assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
        members={row['name']:row['sha256'] for row in seal['members']}
        assert len(members)==len(seal['members'])==9
        assert set(members)==set(helpers)|{'build.py','admit.py','sources.json'}
        for name,digest in members.items():
            immutable(dict(path=str(KIT/name),sha256=digest))
        assert helpers.items()<=members.items()
        import sys
        assert not sys.argv[1:] or (len(sys.argv)==3 and sys.argv[1]=='--completion253')
        bridge=runpy.run_path(str(KIT/'staged253.py'))
        links=bridge['arguments'](bridge['ORIGINAL'],PAIR_DIGESTS,CLAIM_DIGEST,
            sys.argv[2] if len(sys.argv)==3 else None)
        selected=links['staged']
        q=bridge['Q']
        assert selected['release']==ref(RELEASE)
        checked=bridge['controls253'](selected,metadata)
        assert checked['roster']==release['roster'] and checked['release']==selected['release']
        assert configuration['after264_controls']['registration']==links['registration']
        bridge['report'](basis['completion'],links,metadata)
        q['stage264'](basis,links['registration'],metadata)
        bridge['stage253'](basis,links,metadata)
        incident=q['INCIDENT']
        incident['census_absent'](basis)
""".replace('HELPER_HASHES',repr(bundle)).replace('SEALER_DIGEST',repr(SEALER_SHA))
    replacement=replacement.replace('PAIR_DIGESTS',repr(DIGESTS)).replace('CLAIM_DIGEST',repr(CLAIM))
    source=once(source,source[first:end],replacement)
    line='        fit["activation"]["report_deadline_unix"]=time_window(observer,now,DURATION)'
    source=once(source,line,line+'\n        fit["activation"]["staged253"]=selected')
    assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
    assert "check_fitted(basis,fit,now,CPUS,RAM,DISK)" in source
    assert 'CPUS={8,9,10,11}' in source and PROJECTOR in source
    ast.parse(source)
    return source.encode()


def dep_line(expected):
    return 'expected_joint='+repr({k:sorted(v) for k,v in sorted(expected.items())})


def build(role,original,mapping,rows,expected):
    prior=json.loads(original['sources.json'])
    assert prior['source_revision']==DONOR
    assert prior['sources'].keys()<=mapping.keys()
    assert {n for n,v in prior['sources'].items() if v!=mapping[n]}=={ROUTE}
    assert ACTOR not in prior['sources'] and ACTOR in mapping
    assert len(prior['commands'])==3 and len(prior['dependency_hashes'])==34
    updated=copy.deepcopy(prior)
    updated.update(sources=mapping,source_revision=S['PRIVATE'],
        commands=[[s.replace(str(P['TREE']),str(TREE)) for s in command] for command in prior['commands']])
    assert all(sum(str(TREE) in arg for arg in cmd)==1 for cmd in updated['commands'])
    source=original['build.py'].decode()
    assert all(row['name'] not in source for row in rows)
    for a,b in ((str(P['kit'](role)),str(kit(role))),(P['unit'](role),unit(role)),
                (str(P['TREE']),str(TREE)),(DONOR,S['PRIVATE']),(coverage(prior['sources']),coverage(mapping))):
        source=once(source,a,b)
    old,=[line for line in source.splitlines() if line.startswith('expected_joint=')]
    source=once(source,old,dep_line(expected))
    source=once(source,'\ncompiled={}\n','\n'+additional(rows)+'compiled={}\n')
    ast.parse(source)
    files=helpers()
    assert files['account_controller.py']==original['account_controller.py']
    return {'build.py':source.encode(),'admit.py':admission(role,original['admit.py'],files),
            'sources.json':encode(updated),**files}


def acceptance(role,result,row,donor,cursor):
    assert result['source_revision']==row['source_revision']==S['PRIVATE']
    assert result['per_depfile_source_hashes']==row['compiled_depfiles']
    assert result['inputs']==pin(kit(role)/'sources.json',result['inputs']['sha256'])
    assert result['artifact']==pin(kit(role)/'output'/B['ARTIFACT'][role],result['artifact']['sha256'])
    assert result['invocation_id']!=donor['invocation_id'] and int(result['invocation_id'],16)
    assert result['artifact']['sha256']!=donor['artifact']['sha256']
    assert '0 failed;' in result['suite'] and 'FAILED' not in result['suite']
    assert cursor.startswith("s=") and result.get("pid1_success",cursor)==cursor
    S["fields"](role,dict(result,pid1_success=cursor),donor,"next")


def registry(old,native_ref,native,release,rows,revision):
    assert old['source_revision']==old['native_source_revision']==DONOR
    assert old['native_acceptance']==NATIVE and old['native_release']==RELEASE
    assert old['compiled_input_count']==354 and len(native['source_hashes'])==355
    assert old['fleet_test_execution_claimed'] is False
    assert release==pin(kit('native')/'native-roster-release.json',release['sha256'])
    assert native_ref==pin(kit('native')/'accepted-build.json',native_ref['sha256'])
    assert native['source_revision']==revision==S['PRIVATE'] and native['tests_passed'] is True
    assert native['publication_authorized'] is False and native['pid1_success'].startswith('s=')
    assert len(old['selectors'])==217 and rows==[dict(name=n,ignored=False) for n in S['NEW_TESTS']]
    required=old['selectors']+S['NEW_TESTS']
    assert len(required)==len(set(required))==219
    for name in required:
        S['passed'](native['additional_exact_tests'][name],name)
    return dict(old,source_revision=revision,native_source_revision=revision,native_acceptance=native_ref,
        native_launch=native['launch'],native_release=release,selectors=required,compiled_input_count=355)
