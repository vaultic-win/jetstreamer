"""Pure transformations of the sealed E264 v1 native and fleet compiler inputs."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import re
import runpy
import stat

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.with_name('epoch264_114156709_production')
K=runpy.run_path(str(ORIGINAL/'compiler_plan.py'))
C=K['C']
V=K['V']
sha=C['sha']
encode=C['encode']
pin=C['pin']
once=K['once']
ROLES=('native','fleet')
ALL=('native','collector','fleet')
RELEASE=K['RELEASE']
AUDIT=K['AUDIT']/'264-114156709-membership-controls-dec13-v3'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation264-membership-actor-v4-private-dec13')
PREFIX='horizon264-114156709-membership-controls-dec13-v3-'
PLAN=C['STATE']/'controls-plan.json'
LEGACY=K['NEW_AUDIT']
PINS={k:pin(LEGACY/(k+'.json'),v) for k,v in {
    'contract':'d9051953adcd6f2ed7a2c1c039a4a721852847a1c9e40a7bb705d853cac9d401',
    'prepared-kits':'45b9e669b7ef05f1b51c85d874fb85aec57b79e7a55fb9edaa8905a824514173',
    'sealed-kits':'b014258ba8324f345dc2b9253a22103179335c123797799df5360d570934b0a5'}.items()}
NATIVE=pin(K['kit']('native')/'accepted-build.json','31311105a3617028f02ca9f8e94525ab968c3793b57f5fc8c35db9b6b4009543')
DRAIN=pin(K['kit']('native')/'verified-drain.json','40565f68689dec0c1c4fa1890a77745c8e0438874cb659257163233a678ca846')
LEGACY_RELEASE=pin(K['kit']('native')/'native-roster-release.json','8f3fdad6da629a50f85a2c5be02162dcc8cfc34666c568e73314e51b185ac762')
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
DONOR='ca2f33677d20add4bfa7078834d1251d1aec7707'
RESTORED='30a5134deb67e1504bfa009a3577687717b51eea'
N='tools/singleton211-launch/src/native262/foundation_roster'
ACTOR='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py'
ORIGINAL_ACTOR='7ea3a935d5ad841e46dcd797b8cb007e49dfd764c89c51fe1ab3b849ead370be'
CHANGED={N+'.rs',N+'/focused.rs',ACTOR}
COUNTS={'native':(353,234),'collector':(159,381),'fleet':(723,75)}
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
FILES={'build.py','admit.py','sources.json','account_controller.py'}


def kit(role):
    assert role in ROLES
    return V/(PREFIX+role)


def unit(role):
    return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'


def static_bytes(reference):
    p=Path(reference['path'])
    assert p.parent.parent==LEGACY and p.parent.name in ROLES and p.name in FILES
    s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1
    assert not s.st_mode&0o222 and s.st_size<=16<<20
    data=p.read_bytes()
    assert sha(data)==reference['sha256']
    return data


def prior():
    """Small pinned manifests only. Does not open artifacts, toolchains or dependencies."""
    history,prepared,sealed=(C['bound'](PINS[k]) for k in ('contract','prepared-kits','sealed-kits'))
    assert history['private']==DONOR and history['restored']==RESTORED
    assert history['compiler_started'] is history['publication_authorized'] is False
    assert set(prepared)==set(sealed)==set(history['history'])==set(ALL)
    for role,row in prepared.items():
        assert sealed[role]==dict(row,seal=sealed[role]['seal'],sealed=True)
        assert row['source_revision']==DONOR and row['published_revision']==RESTORED
        assert row['kit']==str(K['kit'](role)) and row['unit']==K['unit'](role)
        assert row['admission_release']==RELEASE and row['worktree']==K['TREE']
        assert row['cpus']==[8,9,10,11] and row['siblings']==[72,73,74,75]
        assert row['memory_bytes']==6<<30 and row['evidence_bytes']==128<<20
        assert row['maximum_seconds']==(240 if role=='fleet' else 180)
        assert len(merge(row['compiled_depfiles']))==COUNTS[role][0]
        assert (CHANGED & merge(row['compiled_depfiles']).keys())==(set() if role=='collector' else CHANGED)
    return history,prepared,sealed


def donor_files(role,row):
    assert role in ROLES
    assert row['plan']['path']==str(LEGACY/role/'deployment-plan.json')
    assert row['seal']['path']==str(K['kit'](role)/'deployment-seal-receipt.json')
    source=C['bound'](row['plan'])
    seal=C['bound'](row['seal'])
    assert source['destination']==seal['destination']==row['kit']
    assert seal['plan_sha256']==row['plan']['sha256'] and seal['sealer_sha256']==SEALER_SHA
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert len(source['members'])==len(seal['members'])==len(FILES)
    members={v['name']:v['sha256'] for v in seal['members']}
    assert members.keys()==FILES
    data={}
    for m in source['members']:
        name=m['name']
        assert m['mode']==0o444 and m['source']==str(LEGACY/role/name)
        assert m['sha256']==members[name]
        data[name]=static_bytes(pin(m['source'],m['sha256']))
    assert sha(data['account_controller.py'])==PROJECTOR
    return data


def merge(maps):
    union={}
    for values in maps.values():
        for path,digest in values.items():
            assert union.setdefault(path,digest)==digest,path
    return union


def expected_maps(role,prior_maps,mapping):
    assert role in ROLES
    previous=merge(prior_maps)
    assert {n for n in previous if mapping[n]!=previous[n]}==CHANGED
    result={name:{k:mapping[k] for k in row} for name,row in prior_maps.items()}
    assert len(merge(result))==COUNTS[role][0]
    return result


def tests(role,overlay):
    assert role in ROLES
    selectors=overlay['required_tests']
    assert len(set(selectors))==len(selectors)==4
    assert all(re.fullmatch('native262::foundation_roster::[A-Za-z_0-9:]+',name) for name in selectors)
    return [dict(name=name,ignored=False) for name in selectors] if role=='native' else []


def admission(role,data):
    """Keep identical post-incident accounting, report checks and systemd limits."""
    source=data.decode()
    for old,new in ((K['kit'](role).name,kit(role).name),(K['unit'](role),unit(role)),
        ('264-114156709-v1-'+role+'-compile-','264-114156709-membership-v3-'+role+'-compile-')):
        source=once(source,old,new)
    assert 'CPUS={8,9,10,11}' in source and RELEASE['sha256'] in source
    assert "selected=configuration['after227_controls']" in source
    assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
    assert 'time_window(observer,now,DURATION)' in source and 'check_fitted(basis,fit,now,CPUS,RAM,DISK)' in source
    ast.parse(source)
    return source.encode()


def additional(rows):
    lines=[]
    for row in rows:
        name=row['name']
        flags=['--exact',name,'--test-threads=1']+(['--ignored'] if row['ignored'] else [])
        lines.extend(['output=run(tests,*'+repr(flags)+')',
            'assert '+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",
            'additional_tests['+repr(name)+']=output'])
    return ''.join(line+'\n' for line in lines)


def build(role,original,revision,mapping,rows):
    assert role in ROLES and re.fullmatch('[0-9a-f]{40}',revision) and revision!=DONOR
    source=original['build.py'].decode()
    prior=json.loads(original['sources.json'])
    assert prior['source_revision']==DONOR
    assert prior['sources'].keys()<=mapping.keys()
    assert {n for n in prior['sources'] if prior['sources'][n]!=mapping[n]}==CHANGED
    assert len(prior['commands'])==3 and len(prior['dependency_hashes'])==34
    updated=copy.deepcopy(prior)
    updated.update(sources=mapping,source_revision=revision,
        commands=[[s.replace(K['TREE'],str(TREE)) for s in command] for command in prior['commands']])
    assert all(sum(str(TREE) in arg for arg in cmd)==1 for cmd in updated['commands'])
    assert all(row['name'] not in source for row in rows)
    assert len({row['name'] for row in rows})==len(rows)
    for old,new in ((str(K['kit'](role)),str(kit(role))),(K['unit'](role),unit(role)),
                    (K['TREE'],str(TREE)),(DONOR,revision),(K['coverage'](prior['sources']),K['coverage'](mapping))):
        source=once(source,old,new)
    source=once(source,'\ncompiled={}\n','\n'+additional(rows)+'compiled={}\n')
    ast.parse(source)
    assert updated['dependency_hashes']==prior['dependency_hashes']
    return {'build.py':source.encode(),'admit.py':admission(role,original['admit.py']),
            'sources.json':encode(updated),'account_controller.py':original['account_controller.py']}


def acceptance(role,result,prepared,donor):
    assert result['tests_passed'] is True and result['publication_authorized'] is False
    assert result['source_revision']==prepared['source_revision']
    assert result['per_depfile_source_hashes']==prepared['compiled_depfiles']
    assert result['source_hashes']==merge(prepared['compiled_depfiles'])
    inherited=donor['additional_exact_tests']
    new={x['name'] for x in prepared['additional_tests']}
    assert not new.intersection(inherited) and len(inherited)==COUNTS[role][1]
    assert set(result['additional_exact_tests'])==set(inherited)|new
    assert len(result['additional_exact_tests'])=={'native':238,'fleet':75}[role]
    for name,output in result['additional_exact_tests'].items():
        assert output.splitlines().count('running 1 test')==1
        assert output.splitlines().count('test '+name+' ... ok')==1
        assert '0 failed; 0 ignored' in output and 'FAILED' not in output


def registry(old,native_ref,native,release,rows,revision):
    assert old['source_revision']==old['native_source_revision']==DONOR
    assert old['native_acceptance']==NATIVE and old['native_release']==LEGACY_RELEASE
    assert old['compiled_input_count']==len(native['source_hashes'])==353
    assert old['fleet_test_execution_claimed'] is False
    assert release==pin(kit('native')/'native-roster-release.json',release['sha256'])
    assert native_ref==pin(kit('native')/'accepted-build.json',native_ref['sha256'])
    assert native['source_revision']==revision and native['tests_passed'] is True
    assert native['publication_authorized'] is False and native['pid1_success']
    assert len(old['selectors'])==195 and len(rows)==4
    required=old['selectors']+[r['name'] for r in rows]
    assert len(required)==len(set(required))==199
    for name in required:
        output=native['additional_exact_tests'][name]
        assert output.splitlines().count('test '+name+' ... ok')==1
        assert '1 passed; 0 failed; 0 ignored' in output and 'FAILED' not in output
    return dict(old,source_revision=revision,native_source_revision=revision,native_acceptance=native_ref,
        native_launch=native['launch'],native_release=release,selectors=required)


def public_inputs(contract,prior,maps):
    assert set(maps)==set(ALL)
    private=merge(maps)
    assert len(private)==898
    aliases=contract['source_overlay']['paths']
    restored=dict(prior['source_overlay']['retained'])
    for path,digest in private.items():
        if path in aliases:
            assert aliases[path]['compiled_sha256']==digest
            path=aliases[path]['compiled_copy']
        assert restored.setdefault(path,digest)==digest
    assert len(restored)==964
    for path,digest in contract['source_overlay']['retained_aliases'].items():
        assert restored.setdefault(path,digest)==digest
    assert len(restored)==966 and ACTOR not in restored
    assert private[ACTOR]!=ORIGINAL_ACTOR
    restored[ACTOR]=ORIGINAL_ACTOR
    assert len(restored)==967
    return private,restored
