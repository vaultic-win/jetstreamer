"""Compare exact local source blobs and named compiler metadata. No live commands."""
import argparse
import hashlib
import json
import re
import runpy
import stat
from pathlib import Path

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
DONOR=HERE.parent/'epoch256_delivery_controls/review.py'
QUAL=HERE/'qualification.json'
RESTORED='b74d0fb494480831d4b111d9c2bfb97feae306b3'
REG='tools/singleton211-launch/src/native262/foundation_roster.rs'
REG_COPY=REG[:-3]+'_delivery256.rs'
MODULE='jetstreamer-r2/src/status_fallback_ready.rs'
COPY=MODULE[:-3]+'_periodic256.rs'
NEW=MODULE[:-3]+'/periodic256.rs'
OLD_STATUS='160081de5e189cd32ee2d66029788bfb99f44d5a9850b826c2c1e29c47f8bac6'
PRIVATE_STATUS='c99d54422da26137a179218779c49bc8a286cf5756ddcf6e433d11598d723b8c'
OLD_REG='a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead'
PRIVATE_REG='830eff05362ad6b0e8e598769981ee6af40af777c01ea296ca043df84dbc3865'
NEW_SHA='2835d54fd83d16cf280f731b73d4800581da12058641504e635a2fac0d8782ba'
OLD_296='808003c9d39fac338296898e632e228bd9a171c8df890b40289dd272ad2b0d5c'
ACTUAL_296='status_fallback_ready::periodic296::tests::actual_periodic296_ready_plan_binds_original_receipts'

def digest(data):
    return hashlib.sha256(data).hexdigest()

if not __debug__:
    raise RuntimeError('metadata checks require assertions')
assert digest(DONOR.read_bytes())=='fbe3dcfe11d4f74f872fb1f86f8bba4d031011c13f953cad08a080931dc39ac2'
assert digest(QUAL.read_bytes())=='f7a5cf9c710869e1f75f27958124fbd90cbeb0433965efc9bfdd9f714f5f7203'
Q=json.loads(QUAL.read_bytes())
R=runpy.run_path(str(DONOR))
git,blobs=R['git'],R['blobs']
NEW_TESTS={n['name']:n['ignored'] for n in Q['new_exact_tests']}
BASE,REV=Q['base'],Q['revision']

def bound(ref):
    assert set(ref)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',ref['sha256'])
    path=Path(ref['path'])
    assert path.is_absolute() and path.resolve()==path
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
    assert 0 < st.st_size <= 8<<20
    data=path.read_bytes()
    assert digest(data)==ref['sha256'] and len(data)==st.st_size
    now=path.lstat()
    assert (st.st_dev,st.st_ino,st.st_ctime_ns)==(now.st_dev,now.st_ino,now.st_ctime_ns)
    return data

def raw(role):
    return bound(Q['accepted'][role])

def doc(role):
    return json.loads(raw(role))

def exact(out,name):
    lines=out.splitlines()
    assert lines.count('running 1 test')==1 and lines.count(f'test {name} ... ok')==1
    assert sum(l.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for l in lines)==1

def tests(row,changed):
    old=Q['retained_tests']
    must=set(old['additional_exact_tests'])
    assert ACTUAL_296 in must and len(must)==51
    if changed:
        must.update(NEW_TESTS)
    assert set(row['additional_exact_tests'])==must
    for name,text in row['additional_exact_tests'].items():
        exact(text,name)
    for key in ('suite','periodic296_status_tests','exact_test','trace_exact_test'):
        names=set(old[key])
        if key=='periodic296_status_tests' and changed:
            names.update(name for name,ignored in NEW_TESTS.items() if not ignored)
        lines=row[key].splitlines()
        assert {l[5:-7] for l in lines if l.startswith('test ') and l.endswith(' ... ok')}==names
        assert sum(l.startswith(f'test result: ok. {len(names)} passed; 0 failed;') for l in lines)==1

def predict(old):
    assert NEW not in old and COPY not in old and REG_COPY not in old
    if MODULE not in old:
        return old.copy()
    assert old[MODULE]==OLD_STATUS
    return {**old,MODULE:PRIVATE_STATUS,NEW:NEW_SHA}

def compare_maps(prior,actual):
    assert actual['source_revision']==REV and actual['tests_passed'] is True
    assert actual['publication_authorized'] is False
    assert actual['source_hashes']==predict(prior['source_hashes'])
    expected={k:predict(v) for k,v in prior['per_depfile_source_hashes'].items()}
    assert actual['per_depfile_source_hashes']==expected
    assert {k:len(v) for k,v in expected.items()}==Q['expected_depfile_sizes']
    assert len(actual['source_hashes'])==Q['expected_compiled_sources']
    tests(actual,True)

def validate_mappings(donor,build,published):
    assert donor[REG]==PRIVATE_REG and donor[MODULE]==OLD_STATUS
    assert donor['jetstreamer-r2/src/status_fallback_ready/periodic296.rs']==OLD_296
    assert build==predict(donor)
    public={**donor,REG:OLD_REG,REG_COPY:PRIVATE_REG,COPY:PRIVATE_STATUS,NEW:NEW_SHA}
    assert published==public
    for name,sha in build.items():
        assert published[{MODULE:COPY,REG:REG_COPY}.get(name,name)]==sha

def review(tip=RESTORED,tree=TREE,checkout=False):
    assert re.fullmatch('[0-9a-f]{40}',tip)
    for parent,child in ((Q['donor_revision'],BASE),(BASE,REV),(REV,RESTORED),(RESTORED,tip)):
        git(tree,'merge-base','--is-ancestor',parent,child)
    assert set(git(tree,'diff','--no-renames','--name-only',BASE,REV).decode().splitlines())=={REG,MODULE,NEW,COPY}
    assert not git(tree,'diff','--name-only','--diff-filter=MDRT','--no-renames',BASE,RESTORED)
    fleet,native,release,registry=map(doc,('fleet','native','release','registry'))
    for item in (fleet,native):
        assert item['tests_passed'] is True and item['publication_authorized'] is False
        assert item['source_revision']==Q['donor_revision'] and item['pid1_success']
    tests(fleet,False)
    assert release['roster']==native['artifact']
    assert release['build']==registry['native_acceptance']==Q['accepted']['native']
    assert registry['native_release']==Q['accepted']['release'] and registry['native_launch']==native['launch']
    assert fleet['native_registry_test_prerequisite']==Q['accepted']['registry']
    assert registry['source_revision']==registry['native_source_revision']==Q['donor_revision']
    assert registry['compiled_input_count']==len(native['source_hashes'])==307
    assert registry['fleet_test_execution_claimed'] is False
    assert len(set(registry['selectors']))==len(registry['selectors'])==Q['registry_selectors']==88
    for name in registry['selectors']:
        exact(native['additional_exact_tests'][name],name)
    before={}
    for src in (fleet,native):
        for name,sha in src['source_hashes'].items():
            assert before.setdefault(name,sha)==sha
    assert blobs(tree,Q['donor_revision'],before)==before
    private=blobs(tree,REV,set(before)|{NEW},checkout=checkout)
    public=blobs(tree,tip,set(before)|{NEW,REG_COPY,COPY})
    validate_mappings(before,private,public)
    assert blobs(tree,REV,[REG_COPY,COPY],checkout=checkout)=={REG_COPY:PRIVATE_REG,COPY:PRIVATE_STATUS}
    reader=doc('reader')['compiled_sources']
    assert len(reader)==77 and blobs(tree,REV,reader,checkout=checkout)==reader==blobs(tree,tip,reader)
    scope=git(tree,'show',REV+':jetstreamer-r2/src/current_reader.rs').decode()
    section=scope.split('const PUBLISHED_READER_PATHS: &[&str] = &[',1)[1].split('];',1)[0]
    paths=re.findall(r'"([^"]+)"',section)
    assert len(paths)==28
    for rev in REV,tip:
        assert not git(tree,'diff','--name-only','--no-renames',BASE,rev,'--',*paths)
    if checkout:
        assert git(tree,'rev-parse','HEAD').decode().strip()==REV and not git(tree,'status','--porcelain')
    desc=doc('description')
    assert desc['source_revision']==Q['donor_revision'] and fleet['inputs']==Q['accepted']['description']
    for k in ('commands','compiler','dependency_hashes','additional_env'):
        assert desc[k]==Q[k]
    assert len(desc['commands'])==3 and len(desc['dependency_hashes'])==34
    assert len(fleet['source_hashes'])==680 and len(predict(fleet['source_hashes']))==681
    for key,values in fleet['per_depfile_source_hashes'].items():
        predicted=predict(values)
        assert len(predicted)==Q['expected_depfile_sizes'][key]
        assert all(private[n]==v for n,v in predicted.items())
    program=git(tree,'show',REV+':'+NEW).decode()
    selectors=re.findall(r'#\[test\]\s*(#\[ignore.*\]\s*)?fn\s+(\w+)',program)
    assert {'status_fallback_ready::periodic256::tests::'+name:bool(skip) for skip,name in selectors}==NEW_TESTS
    assert len(NEW_TESTS)==6 and sum(NEW_TESTS.values())==1
    return dict(build=REV,published=tip,all_controls=len(before),reader_paths=len(reader),reader_scopes=len(paths),
        native_paths=307,fleet_paths=680,predicted_fleet_paths=681,predicted_depfiles=Q['expected_depfile_sizes'],
        exact_relocations={REG:REG_COPY,MODULE:COPY},retained_exact=51,proposed_extra=6,
        build_started_by_review=False,live_tests_run_by_review=False,cleanup_performed_by_review=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tip',default=RESTORED)
    p.add_argument('--private-tree',type=Path)
    p.add_argument('--accepted-build',nargs=2,metavar=('PATH','SHA'))
    args=p.parse_args()
    report=review(args.tip,args.private_tree or TREE,args.private_tree is not None)
    if args.accepted_build:
        path,sha=args.accepted_build
        proof=json.loads(bound(dict(path=path,sha256=sha)))
        assert proof['pid1_success']
        compare_maps(doc('fleet'),proof)
        report['qualified_maps_and_selectors_match']=True
    print(json.dumps(report,sort_keys=True))
