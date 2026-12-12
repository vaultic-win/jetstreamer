"""Qualify only the reviewed E212 source maps and actual completed control pair."""
import ast
import hashlib
import json
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.parent/'check/prepare.py'))
OLD=P['ACTIVATION']
V=Path('/var/lib/jetstreamer')
UNION='horizon212-91677935-controls-retained-v998-dec12-v1'
KIT={k:V/(UNION+'-'+k) for k in ('native','fleet','collector')}
EXPECTED_SOURCE='34e5dca041e304b1cd86156b13f59461df7dcf13'
COUNTS={'native':306,'fleet':679}
MAP_SHA={'native':'dc408fcd2a2639b55d0c441f1752aa3177f04e4aa7f979f1235a0f06e1d4d977',
         'fleet':'6afef2a9c3b3efefa410d1e46a4bcd5906e40e66b124bdc0ddafa92b30955f2a'}
SELECTORS={'native':(117,'e2eb63ef0848828e9020a439e285084aadf2d9559b97570b08c172c69f51fcc0'),
           'fleet':(51,'4fb924745e02c374bcf3e85ad81422b93b6a9b340261f776e2b3a338a35e8573')}
REGISTRY_SHA='c70b49cdc217ef21a050bea3e64ad13e47b67a779392c2361dd3ac913e86b1ec'
IGNORE={'native':{3,4},'fleet':{1},'collector':{7}}
MINIMUM=1000
SCHEMA='foundation-264-e212-checked-controls-activation-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def valid_digest(value):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) and int(value,16)


def binding(row,path):
    assert set(row)=={'path','sha256'} and str(path)==row['path']
    valid_digest(row['sha256'])


def paths(packet,native,fleet,report):
    binding(native,KIT['native']/'native-roster-release.json')
    binding(fleet,KIT['fleet']/'accepted-build.json')
    m=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',report['path'])
    assert m and int(m[1])>=MINIMUM
    binding(report,report['path'])
    p=Path(packet['path'])
    assert p.name=='sealed-kits.json' and '..' not in p.parts
    assert p.is_relative_to('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
    binding(packet,p)
    assert native['sha256']!=OLD['RELEASE']['sha256'] and fleet['sha256']!=OLD['ACCEPTED']['fleet']
    assert len({row['sha256'] for row in (packet,native,fleet,report)})==4


def packet_fields(rows,revision):
    assert set(rows)==set(KIT)
    assert re.fullmatch('[0-9a-f]{40}',revision) and int(revision,16)
    for kind,path in KIT.items():
        row=rows[kind]
        assert row['kit']==str(path) and row['unit']=='qa-foundation-'+path.name.removeprefix('horizon')+'.service'
        assert row['source_revision']==revision and row['sealed'] is True
        assert row['maximum_seconds']==(240 if kind=='fleet' else 180)
        binding(row['seal'],path/'deployment-seal-receipt.json')
        expected=OLD['ACCEPTED'].get(kind,'42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e')
        donor=OLD['UNION'] if kind!='collector' else 'horizon229-98989414-controls-fifth-v995-dec12-v2'
        binding(row['donor_acceptance'],V/(donor+'-'+kind)/'accepted-build.json')
        assert row['donor_acceptance']['sha256']==expected
        tests=row['additional_tests']
        assert len(tests)==len({t['name'] for t in tests})==dict(native=5,fleet=2,collector=8)[kind]
        for i,t in enumerate(tests):
            assert set(t)=={'name','ignored'} and t['ignored'] is (i in IGNORE[kind])
            assert '91677935' in t['name']


def exact_sources(kind,source_hashes):
    assert len(source_hashes)==COUNTS[kind] and digest(source_hashes)==MAP_SHA[kind]


def exact_registry(names):
    assert len(names)==len(set(names))==78 and digest(sorted(names))==REGISTRY_SHA


def exact_tests(kind,names):
    assert (len(names),digest(sorted(names)))==SELECTORS[kind]


def retained_pair(rows,builds,prior,old_registry,registry):
    for kind in COUNTS:
        b=builds[kind]
        names=set(prior[kind]['additional_exact_tests'])|{v['name'] for v in rows[kind]['additional_tests']}
        assert set(b['additional_exact_tests'])==names
        exact_tests(kind,names)
        exact_sources(kind,b['source_hashes'])
        for selector,text in b['additional_exact_tests'].items():
            lines=text.splitlines()
            assert lines.count('running 1 test')==lines.count('test '+selector+' ... ok')==1
            results=[line for line in lines if line.startswith('test result:')]
            assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
    exact_registry(registry['selectors'])
    assert registry['compiled_input_count']==306 and registry['fleet_test_execution_claimed'] is False
    assert set(registry['selectors'])==set(old_registry['selectors'])|{v['name'] for v in rows['native']['additional_tests']}
    assert set(registry['selectors'])<=set(builds['native']['additional_exact_tests'])


def validate(a):
    assert a['schema']==SCHEMA and a['union']==UNION and a['minimum_report_version']==MINIMUM
    assert a['reviewed_revision']==EXPECTED_SOURCE and re.fullmatch('[0-9a-f]{40}',a['revision']) and int(a['revision'],16)
    assert a['source_counts']==COUNTS and a['source_maps']==MAP_SHA
    assert a['publication_authorized'] is False and a['complete_actual_builds'] is True
    for name in ('acceptances','inputs','drains','selectors'):
        assert set(a[name])==set(COUNTS)
        for k in COUNTS:
            v=a[name][k]
            if name=='selectors':
                assert tuple(v)==SELECTORS[k]
            else:
                valid_digest(v)
    for field,old in [('acceptances',OLD['ACCEPTED']),('inputs',OLD['INPUTS']),('drains',OLD['DRAINS'])]:
        assert len(set(a[field].values()))==2
        for kind in COUNTS:
            assert a[field][kind]!=old[kind]
    paths(a['packet'],a['release'],dict(path=str(KIT['fleet']/'accepted-build.json'),sha256=a['acceptances']['fleet']),a['accepted_report'])
    binding(a['registry'],KIT['fleet']/'native-registry-tests.json')
    exact_registry(a['registry_selectors'])


def qualified_source(original,a):
    # Preserve the proven release reader. Change only the control bindings and
    # require this pair's exact source maps, registry and completed report.
    validate(a)
    replacements=dict(UNION=UNION,REVISION=a['revision'],RELEASE=a['release'],
        ACCEPTED=a['acceptances'],INPUTS=a['inputs'],DRAINS=a['drains'],SELECTORS=SELECTORS)
    lines=original.splitlines(keepends=True)
    nodes=[n for n in ast.parse(original).body if isinstance(n,ast.Assign) and len(n.targets)==1 and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id in replacements]
    assert len(nodes)==len(replacements)
    for n in reversed(nodes):
        k=n.targets[0].id
        lines[n.lineno-1:n.end_lineno]=[k+' = '+repr(replacements[k])+'\n']
    s=''.join(lines)
    one=P['one']
    s=one(s,'int(match[1]) >= 996','int(match[1]) >= '+str(MINIMUM))
    s=one(s,"    assert build['source_revision'] == REVISION and build['source_hashes']",
          "    assert build['source_revision'] == REVISION and len(build['source_hashes']) == "+repr(COUNTS)+"[kind]\n"
          "    assert hashlib.sha256(json.dumps(build['source_hashes'],sort_keys=True,separators=(',',':')).encode()).hexdigest() == "+repr(MAP_SHA)+"[kind]")
    s=one(s,"    assert registry['native_source_revision'] == REVISION",
          "    assert registry['native_source_revision'] == registry['source_revision'] == REVISION\n"
          "    assert registry_ref == "+repr(a['registry'])+"\n"
          "    assert sorted(registry['selectors']) == "+repr(sorted(a['registry_selectors']))+"\n"
          "    assert registry['compiled_input_count'] == 306 and registry['fleet_test_execution_claimed'] is False")
    ast.parse(s)
    return s


def authenticate(C,packet,native,fleet,report,head,tip):
    # Only root preparation calls this. No deployment or host action on import.
    paths(packet,native,fleet,report)
    rows=C['bound'](packet)
    revision=rows['native']['source_revision']
    packet_fields(rows,revision)
    for earlier,later in [(EXPECTED_SOURCE,revision),(revision,head),(head,tip)]:
        C['git'](P['TREE'],'merge-base','--is-ancestor',earlier,later)
    helper=runpy.run_path(str(OLD['SOURCE']/'prepare.py'))
    release,refs,records,builds=helper['controls'](packet,native,fleet)
    assert release['source_revision']==revision
    prior={k:C['bound'](rows[k]['donor_acceptance']) for k in COUNTS}
    registry_ref=builds['fleet']['native_registry_test_prerequisite']
    registry=C['bound'](registry_ref)
    retained_pair(rows,builds,prior,C['bound'](OLD['REGISTRY']),registry)
    unique=set()
    for kind in COUNTS:
        b=builds[kind]
        assert b['source_revision']==revision
        for rev in (revision,tip):
            helper['A']['exact_sources'](rev,b['source_hashes'])
        unique.update(b['source_hashes'])
        descriptor=C['bound'](b['inputs'])
        assert descriptor['source_revision']==revision and b['inputs']['path']==str(KIT[kind]/'sources.json')
        assert all(descriptor['sources'][name]==sha for name,sha in b['source_hashes'].items())
    assert len(unique)==709
    a=dict(schema=SCHEMA,revision=revision,reviewed_revision=EXPECTED_SOURCE,union=UNION,packet=packet,release=native,
           acceptances={k:refs[k]['sha256'] for k in COUNTS},inputs={k:builds[k]['inputs']['sha256'] for k in COUNTS},
           drains={k:records[k]['drain']['sha256'] for k in COUNTS},selectors=SELECTORS,registry=registry_ref,
           registry_selectors=sorted(registry['selectors']),source_counts=COUNTS,source_maps=MAP_SHA,
           minimum_report_version=MINIMUM,accepted_report=report,complete_actual_builds=True,publication_authorized=False)
    validate(a)
    q={}
    exec(qualified_source((OLD['BASE']/'qualified_release.py').read_text(),a),q)
    place=runpy.run_path(str(HERE.parent/'review_placement_v997/placement.py'))
    check=lambda unit,iid,cursor,boot:place['success'](C,unit,iid,cursor,boot)
    q['native'](native,C['bound'],C['ref'],check)
    q['report'](report,native,C['bound'],C['ref'],check)
    assert C['bound'](report)['controls']==refs
    return a
