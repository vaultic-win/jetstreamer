"""Compile the staged E253 owner from the accepted E264 native and fleet recipes."""
from pathlib import Path
import ast
import copy
import json
import re
import runpy
import stat

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.with_name('epoch264_114156709_production')
DONOR_DIR=HERE.with_name('epoch264_114156709_membership_compilers_v3')
QDIR=HERE.with_name('epoch212_91692166_parent_after264_v3')
Q=runpy.run_path(str(QDIR/'qualified_release.py'))
L=runpy.run_path(str(DONOR_DIR/'compiler_plan.py'))
K,C=L['K'],L['C']
sha,encode,pin,once,merge,additional=[L[n] for n in ('sha','encode','pin','once','merge','additional')]
ROLES,ALL=L['ROLES'],L['ALL']
LINKS=Q['arguments'](*Q['CONTROLS'])
DONOR,RESTORED=Q['PRIVATE'],Q['RESTORED']
NATIVE,DRAIN,RELEASE,PLAN=[LINKS[n] for n in ('native','native_drain','release','plan')]
PROJECTOR,SEALER_SHA,FILES=L['PROJECTOR'],L['SEALER_SHA'],L['FILES']
V=K['V']
AUDIT=K['AUDIT']/'253-staged-controls-dec13-v3'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation253-staged-v3-private-dec13')
PREFIX='horizon253-staged-controls-dec13-v3-'
LEGACY=L['AUDIT']
PINS={k:pin(LEGACY/(k+'.json'),v) for k,v in {
    'contract':'ac3f001ed34f52f122d626fb0c18dbbb56c32599668a4d5b3b23db19d1c98932',
    'prepared-kits':'41a9c3e9635680e4ad1d41d4a954d4e5b8c60db63118e7f9d7893dec55a211b0',
    'sealed-kits':'364a7ca1e663bef5686f5f7156e3a2e00781bb9dff55fc61689aca8fde5378e6'}.items()}
MODULE=L['N']+'.rs'
LEAF=L['N']+'/publication253_staged_v3.rs'
ALIAS=L['N']+'_publication253_staged_v3.rs'
COUNTS={'native':(354,256),'collector':(159,381),'fleet':(724,75)}
SELECTOR='native262::foundation_roster::publication253_staged_v3::tests::'
PARENT=Q['PARENT']
PARENT_SEAL=pin(PARENT/'deployment-seal-receipt.json','bbdd82ef83a0b2df89c7ce9a13491afbd9d1e67c706b1d2110b91413990c5442')
REPORT_HELPERS=('qualified_release.py','incident.py','epoch227.py','source_proof.py','account_controller.py')


def kit(role):
    assert role in ROLES
    return V/(PREFIX+role)


def unit(role):
    return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'


def prior():
    history,prepared,sealed=(C['bound'](PINS[k]) for k in ('contract','prepared-kits','sealed-kits'))
    assert history['private']==DONOR and history['restored']==RESTORED
    assert history['compiler_started'] is history['publication_authorized'] is False
    assert set(prepared)==set(sealed)==set(ROLES) and set(history['history'])==set(ALL)
    for role,row in prepared.items():
        assert sealed[role]==dict(row,seal=sealed[role]['seal'],sealed=True)
        assert row['source_revision']==DONOR and row['published_revision']==RESTORED
        assert row['kit']==str(L['kit'](role)) and row['unit']==L['unit'](role)
        assert row['admission_release']==L['RELEASE'] and row['worktree']==str(L['TREE'])
        assert row['cpus']==[8,9,10,11] and row['siblings']==[72,73,74,75]
        assert row['memory_bytes']==6<<30 and row['evidence_bytes']==128<<20
        assert row['maximum_seconds']==(240 if role=='fleet' else 180)
        assert len(merge(row['compiled_depfiles']))==Q['COUNTS'][role][0]
        assert merge(row['compiled_depfiles'])[MODULE]==C['bound'](LINKS[role])['source_hashes'][MODULE]
    return history,prepared,sealed


def static_bytes(reference):
    p=Path(reference['path'])
    assert p.parent.parent==LEGACY and p.parent.name in ROLES and p.name in FILES
    s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1
    assert not s.st_mode&0o222 and s.st_size<=16<<20
    data=p.read_bytes()
    assert sha(data)==reference['sha256']
    return data


def donor_files(role,row):
    assert role in ROLES
    assert row['plan']['path']==str(LEGACY/role/'deployment-plan.json')
    assert row['seal']['path']==str(L['kit'](role)/'deployment-seal-receipt.json')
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


def expected_maps(role,prior_maps,mapping):
    assert role in ROLES
    previous=merge(prior_maps)
    assert LEAF not in previous and ALIAS not in previous
    assert {n for n in previous if mapping[n]!=previous[n]}=={MODULE}
    assert previous[MODULE]=='5370e8c3b325047e4962029f8a1f5903775ad4d211457060d50cefcb223a807d'
    assert {n for n,d in prior_maps.items() if MODULE in d}==(
        {'libhorizon_singleton211_launch.d','roster-tests.d'} if role=='native' else {'libhorizon_singleton211_launch.d'})
    result=copy.deepcopy(prior_maps)
    for row in result.values():
        if MODULE in row:
            row[MODULE]=mapping[MODULE]
            row[LEAF]=mapping[LEAF]
    assert len(merge(result))==COUNTS[role][0]
    return result


def tests(role,overlay):
    assert role in ROLES
    rows=overlay['selectors']
    selectors=overlay['required_tests']
    assert [row['selector'] for row in rows]==selectors and len(set(selectors))==len(rows)==18
    assert all(type(row['ignored']) is bool and set(row)=={'selector','ignored'} for row in rows)
    assert all(re.fullmatch(SELECTOR+'[A-Za-z_0-9]+',n) for n in selectors)
    assert [row['selector'] for row in rows if row['ignored']]==[SELECTOR+'retained_history_matches_actual_sealed_metadata']
    return [dict(name=row['selector'],ignored=row['ignored']) for row in rows] if role=='native' else []


def helper_refs():
    seal=C['bound'](PARENT_SEAL)
    assert seal['destination']==str(PARENT) and seal['sealer_sha256']==SEALER_SHA
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    members={m['name']:m['sha256'] for m in seal['members']}
    assert len(members)==len(seal['members'])==28
    for n in REPORT_HELPERS:
        source=(QDIR/n) if n not in Q['PAIRS'] else Q['source'](n)
        assert sha(source.read_bytes())==members[n]
    return {n:pin(PARENT/n,members[n]) for n in REPORT_HELPERS}


def admission(role,data):
    """Preserve the donor fit. Bind the current registered E264 and incident evidence."""
    source=data.decode()
    for old,new in ((L['kit'](role).name,kit(role).name),(L['unit'](role),unit(role)),
                    ('264-114156709-membership-v3-'+role+'-compile-','253-staged-v3-'+role+'-compile-')):
        source=once(source,old,new)
    first=source.index("        selected=configuration['after227_controls']")
    last=source.index('        observer=json.loads',first)
    old=source[first:last]
    assert repr(L['RELEASE']) in old and 'receipt[\'controls\']' in old
    code="""        def immutable(item):
            path=Path(item['path'])
            st=path.lstat()
            assert path.resolve(strict=True)==path and path.is_file() and st.st_uid==0 and st.st_nlink==1
            assert not st.st_mode&0o222 and st.st_size<=32<<20
            raw=path.read_bytes()
            assert hashlib.sha256(raw).hexdigest()==item['sha256']
            return raw
        def metadata(item):
            assert Path(item['path']).suffix=='.json'
            return json.loads(immutable(item))
        seal=metadata(PARENT_SEAL)
        helpers=REPORT_HELPERS
        assert seal['destination']==str(Path(helpers['qualified_release.py']['path']).parent)
        members={m['name']:m['sha256'] for m in seal['members']}
        for name,item in helpers.items():
            assert members[name]==item['sha256']
            immutable(item)
        q=runpy.run_path(helpers['qualified_release.py']['path'])
        links=q['arguments'](*q['CONTROLS'])
        assert links['release']==ref(RELEASE)
        assert q['candidate'](links,metadata)==release
        assert configuration['after264_controls']['registration']==links['registration']
        assert receipt['controls']==q['builds'](links)
        q['report'](basis['completion'],links,metadata)
        q['stage264'](basis,links['registration'],metadata)
        incident=q['INCIDENT']
        incident['census_absent'](basis)
        incident['no_interrupted_owners'](metadata(incident['INCIDENT']),props,
            lambda name:(Path('/sys/fs/cgroup/system.slice')/name).exists())
""".replace('PARENT_SEAL',repr(PARENT_SEAL)).replace('REPORT_HELPERS',repr(helper_refs()))
    source=once(source,old,code)
    for key in ('path','sha256'):
        source=once(source,L['RELEASE'][key],RELEASE[key])
    assert "CPUS={8,9,10,11}" in source and PROJECTOR in source
    assert "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)" in source
    assert 'time_window(observer,now,DURATION)' in source and 'check_fitted(basis,fit,now,CPUS,RAM,DISK)' in source
    ast.parse(source)
    return source.encode()


def build(role,original,revision,mapping,rows,expected):
    assert role in ROLES and re.fullmatch('[0-9a-f]{40}',revision) and revision!=DONOR
    source=original['build.py'].decode()
    prior=json.loads(original['sources.json'])
    assert prior['source_revision']==DONOR
    assert prior['sources'].keys()<=mapping.keys()
    assert {n for n in prior['sources'] if prior['sources'][n]!=mapping[n]}=={MODULE}
    assert len(prior['commands'])==3 and len(prior['dependency_hashes'])==34
    updated=copy.deepcopy(prior)
    updated.update(sources=mapping,source_revision=revision,
        commands=[[s.replace(str(L['TREE']),str(TREE)) for s in command] for command in prior['commands']])
    assert all(sum(str(TREE) in arg for arg in cmd)==1 for cmd in updated['commands'])
    assert all(row['name'] not in source for row in rows)
    assert len({row['name'] for row in rows})==len(rows)
    for old,new in ((str(L['kit'](role)),str(kit(role))),(L['unit'](role),unit(role)),
                    (str(L['TREE']),str(TREE)),(DONOR,revision),(K['coverage'](prior['sources']),K['coverage'](mapping))):
        source=once(source,old,new)
    line,=[s for s in source.splitlines() if s.startswith('expected_joint=')]
    source=once(source,line,'expected_joint='+repr({k:sorted(v) for k,v in sorted(expected.items())}))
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
    assert not new.intersection(inherited) and len(inherited)==Q['COUNTS'][role][1]
    assert set(result['additional_exact_tests'])==set(inherited)|new
    assert len(result['additional_exact_tests'])==COUNTS[role][1]
    for name,output in result['additional_exact_tests'].items():
        assert output.splitlines().count('running 1 test')==1
        assert output.splitlines().count('test '+name+' ... ok')==1
        assert '0 failed; 0 ignored' in output and 'FAILED' not in output


def registry(old,native_ref,native,release,rows,revision):
    assert old['source_revision']==old['native_source_revision']==DONOR
    assert old['native_acceptance']==NATIVE and old['native_release']==RELEASE
    assert old['compiled_input_count']==353 and len(native['source_hashes'])==354
    assert old['fleet_test_execution_claimed'] is False
    assert release==pin(kit('native')/'native-roster-release.json',release['sha256'])
    assert native_ref==pin(kit('native')/'accepted-build.json',native_ref['sha256'])
    assert native['source_revision']==revision and native['tests_passed'] is True
    assert native['publication_authorized'] is False and native['pid1_success']
    assert len(old['selectors'])==199 and len(rows)==18
    required=old['selectors']+[r['name'] for r in rows]
    assert len(required)==len(set(required))==217
    for name in required:
        output=native['additional_exact_tests'][name]
        assert output.splitlines().count('test '+name+' ... ok')==1
        assert '1 passed; 0 failed; 0 ignored' in output and 'FAILED' not in output
    return dict(old,source_revision=revision,native_source_revision=revision,native_acceptance=native_ref,
        native_launch=native['launch'],native_release=release,selectors=required,compiled_input_count=354)
