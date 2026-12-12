"""Authenticate a completed E231 control pair before generating any new binding."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import re

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
SOURCE = TREE/'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery'
BASE = TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_parent'
REVISION = '34c471534839083b35c1d3f97d33b0af18bd6371'
PACKET_SHA = '767fe004569578c88ed88dbef2ede86960c0292fb1d3ed0345c473493f2532b5'
PACKET = dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-next-99950049/controls-strict-v997-dec12-v1/sealed-kits.json',sha256=PACKET_SHA)
UNION = 'horizon231-99950049-controls-strict-v997-dec12-v1'
RELEASE = dict(path='/var/lib/jetstreamer/'+UNION+'-native/native-roster-release.json',sha256='b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783')
ACCEPTED = dict(native='f238e976bd4acd9c4334f6317905ef55622ecde8eaeca0f7e2c8b3f7494edc6d',fleet='7c273964244c3fb610e23b912a0897708972848d245276b52d6991504fafa7e3')
INPUTS = dict(native='5fda44565a1d9e1fa0283f29d51d86c065ee5cd3fa5b0cd81bd0baf9e4c6dca6',fleet='21f05b74c1eb0fe5e776c1847cea0d7dad060e0749f85c090d3a8f2947dfd96c')
DRAINS = dict(native='f5d12c742b143c41b298bf2d65685f640e6a8334ae21a5ddae96d819572da21f',fleet='5efc0432a86634dafb8e3a7fe098be179f9d33bf9074f712d9ca1e392b35cea7')
REGISTRY = dict(path='/var/lib/jetstreamer/'+UNION+'-fleet/native-registry-tests.json',sha256='bdff272b220d837b6a3bd9123d442b93fb6d9bf47dfdfc4842b9c76ce08c2347')
NATIVE_TEST = 'native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact'
COUNTS = dict(native=301, fleet=674)
PROJECTOR = '/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2-native/account_controller.py'


def selector_sets(builds, prior, registry, old_registry):
    for kind, count in [('native', 112), ('fleet', 49)]:
        expected = set(prior[kind]['additional_exact_tests']) | ({NATIVE_TEST} if kind == 'native' else set())
        assert len(expected) == count and set(builds[kind]['additional_exact_tests']) == expected
        for name in expected:
            lines = builds[kind]['additional_exact_tests'][name].splitlines()
            assert lines.count('running 1 test') == lines.count('test '+name+' ... ok') == 1
            results = [v for v in lines if v.startswith('test result:')]
            assert len(results) == 1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
    expected = set(old_registry['selectors']) | {NATIVE_TEST}
    assert len(expected) == 73 and len(registry['selectors']) == 73
    assert set(registry['selectors']) == expected <= set(builds['native']['additional_exact_tests'])
    assert registry['fleet_test_execution_claimed'] is False
    assert registry['compiled_input_count'] == 301


def validate(value):
    assert value['schema'] == 'foundation-264-e231-controls-activation-v1'
    assert value['revision'] == REVISION and value['packet'] == PACKET
    assert value['union']==UNION and value['release']==RELEASE and value['registry']==REGISTRY
    assert value['acceptances']==ACCEPTED and value['inputs']==INPUTS and value['drains']==DRAINS
    assert value['source_counts'] == COUNTS and value['minimum_report_version'] == 998
    assert value['complete_actual_builds'] is True and value['publication_authorized'] is False
    assert len(value['registry_selectors']) == len(set(value['registry_selectors'])) == 73
    assert NATIVE_TEST in value['registry_selectors']
    assert set(value['acceptances']) == set(value['inputs']) == set(value['drains']) == set(value['selectors']) == set(COUNTS)
    for kind, count in [('native', 112), ('fleet', 49)]:
        assert value['selectors'][kind][0] == count
        for digest in (value['acceptances'][kind], value['inputs'][kind], value['drains'][kind], value['selectors'][kind][1]):
            assert isinstance(digest, str) and len(digest) == 64 and set(digest) <= set('0123456789abcdef') and int(digest, 16)
    for name in ('release', 'registry', 'packet', 'accepted_report'):
        row=value[name]; assert set(row)=={'path','sha256'} and Path(row['path']).is_absolute()
        assert len(row['sha256'])==64 and set(row['sha256'])<=set('0123456789abcdef') and int(row['sha256'],16)
    assert value['release']['path'] == '/var/lib/jetstreamer/'+value['union']+'-native/native-roster-release.json'
    assert value['registry']['path'] == '/var/lib/jetstreamer/'+value['union']+'-fleet/native-registry-tests.json'
    assert re.fullmatch(r'horizon231-[a-zA-Z0-9-]+',value['union'])
    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',value['accepted_report']['path'])
    assert match and int(match[1])>=998
    return value


def qualified_source(original, value):
    validate(value)
    replacements = dict(UNION=value['union'], REVISION=REVISION, RELEASE=value['release'], ACCEPTED=value['acceptances'],
                        INPUTS=value['inputs'], DRAINS=value['drains'], SELECTORS={k:tuple(v) for k,v in value['selectors'].items()})
    lines=original.splitlines(keepends=True)
    selected=[n for n in ast.parse(original).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in replacements]
    assert len(selected)==len(replacements)
    for node in reversed(selected):
        name=node.targets[0].id;lines[node.lineno-1:node.end_lineno]=[name+' = '+repr(replacements[name])+'\n']
    body=''.join(lines)
    def once(old,new):
        nonlocal body
        assert body.count(old)==1;body=body.replace(old,new)
    once('int(match[1]) >= 996','int(match[1]) >= 998')
    once("    assert build['source_revision'] == REVISION and build['source_hashes']", "    assert build['source_revision'] == REVISION and len(build['source_hashes']) == "+repr(COUNTS)+"[kind]")
    once("    assert registry['native_source_revision'] == REVISION", "    assert registry['native_source_revision'] == REVISION\n    assert registry_ref == "+repr(value['registry'])+"\n    assert sorted(registry['selectors']) == "+repr(sorted(value['registry_selectors']))+"\n    assert registry['compiled_input_count'] == 301 and registry['fleet_test_execution_claimed'] is False")
    ast.parse(body);return body


def authenticate(C, packet_ref, native_ref, fleet_ref, report_ref):
    # Called only by the root's future preparation, never by source tests.
    assert packet_ref == PACKET and native_ref==RELEASE
    assert fleet_ref==dict(path='/var/lib/jetstreamer/'+UNION+'-fleet/accepted-build.json',sha256=ACCEPTED['fleet'])
    controls=runpy.run_path(str(SOURCE/'prepare.py'))
    native,refs,records,builds=controls['controls'](packet_ref,native_ref,fleet_ref)
    assert native['source_revision'] == REVISION
    packet=C['bound'](packet_ref)
    for kind,build in builds.items():
        assert build['source_revision']==REVISION and len(build['source_hashes'])==COUNTS[kind]
        assert packet[kind]['source_revision']==REVISION
    old=runpy.run_path(str(BASE/'qualified_release.py'))
    prior={k:C['bound'](dict(path=str(old['VAR']/(old['UNION']+'-'+k)/'accepted-build.json'),sha256=old['ACCEPTED'][k])) for k in COUNTS}
    registry_ref=builds['fleet']['native_registry_test_prerequisite'];registry=C['bound'](registry_ref)
    old_registry=C['bound'](prior['fleet']['native_registry_test_prerequisite'])
    selector_sets(builds,prior,registry,old_registry)
    union=Path(native_ref['path']).parent.name.removesuffix('-native')
    assert Path(fleet_ref['path']).parent.name == union+'-fleet'
    value=dict(schema='foundation-264-e231-controls-activation-v1',revision=REVISION,packet=packet_ref,union=union,
        release=native_ref,acceptances={k:refs[k]['sha256'] for k in COUNTS},
        inputs={k:builds[k]['inputs']['sha256'] for k in COUNTS},drains={k:records[k]['drain']['sha256'] for k in COUNTS},
        selectors={k:(len(builds[k]['additional_exact_tests']),hashlib.sha256(json.dumps(sorted(builds[k]['additional_exact_tests']),separators=(',',':')).encode()).hexdigest()) for k in COUNTS},
        registry=registry_ref,registry_selectors=sorted(registry['selectors']),source_counts=COUNTS,minimum_report_version=998,
        accepted_report=report_ref,complete_actual_builds=True,publication_authorized=False)
    validate(value)
    Q={};exec(compile(qualified_source((BASE/'qualified_release.py').read_text(),value),'qualified_release.py','exec'),Q)
    placement=runpy.run_path(str(HERE/'placement.py'))
    check=lambda unit,iid,cursor,boot:placement['success'](C,unit,iid,cursor,boot)
    Q['native'](native_ref,C['bound'],C['ref'],check)
    Q['report'](report_ref,native_ref,C['bound'],C['ref'],check)
    assert C['bound'](report_ref)['controls']==dict(native=refs['native'],fleet=refs['fleet'])
    return value
