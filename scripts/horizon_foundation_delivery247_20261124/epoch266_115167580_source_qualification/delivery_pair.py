"""Bind the actual accepted pair, preserved historical inputs and exact published source."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess

if not __debug__:
    raise SystemExit('Assertions must be enabled')

V = Path('/var/lib/jetstreamer')
HERE = Path(__file__).resolve().parent
REPO = Path('/home/ubuntu/workspace/jetstreamer')
E212 = 'horizon212-91677935-controls-retained-v998-dec12-v1-'
OLD = '34e5dca041e304b1cd86156b13f59461df7dcf13'
RELEASE = dict(path=str(V/(E212+'native')/'native-roster-release.json'),
               sha256='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111')
ACCEPTED = {k: dict(path=str(V/(E212+k)/'accepted-build.json'),sha256=h) for k,h in {
    'native':'b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f',
    'fleet':'0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d',
    'collector':'c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1',
}.items()}
MODULE = 'tools/singleton211-launch/src/native262/foundation_roster.rs'
SIBLING = MODULE[:-3]+'_delivery256.rs'
ACTOR = MODULE[:-3]+'/publication256.rs'
ADDITIONAL = {'native262::foundation_roster::publication256::tests::'+s for s in (
    'exact_sync', 'exact_reader', 'committed_only', 'correct_sample', 'publisher_only',
    'missing_only', 'exact_capacity', 'matched_playback', 'whole_readback', 'current_build')}
def sha(data):
    return hashlib.sha256(data).hexdigest()


def ref(path):
    p = Path(path)
    before = p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(before.st_mode), p
    with p.open('rb') as f:
        assert os.path.samestat(before,os.fstat(f.fileno()))
        value = hashlib.file_digest(f,'sha256').hexdigest()
        for name in ('st_dev','st_ino','st_size','st_mode','st_uid','st_gid','st_nlink','st_ctime_ns','st_mtime_ns'):
            assert getattr(before,name)==getattr(os.fstat(f.fileno()),name)==getattr(p.lstat(),name),p
    return dict(path=str(p),sha256=value)


def file(binding):
    p = Path(binding['path'])
    s = p.lstat()
    assert 0<s.st_size<=2<<20,p
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222,p
    assert ref(p)==binding,p
    return p


def bound(binding):
    data = file(binding).read_bytes()
    assert sha(data)==binding['sha256']
    return json.loads(data)


def git(*args, request=None):
    return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-c','safe.directory='+str(REPO),
                                  '-C',str(REPO),*args],input=request,timeout=120)


def blobs(revision,mapping):
    assert re.fullmatch('[0-9a-f]{40}',revision) and mapping
    assert all(not Path(p).is_absolute() and '..' not in Path(p).parts and '\n' not in p for p in mapping)
    if len(mapping)>64:
        names=sorted(mapping)
        for i in range(0,len(names),64):
            blobs(revision,{p:mapping[p] for p in names[i:i+64]})
        return
    request = ''.join(revision+':'+p+'\n' for p in mapping).encode()
    f = BytesIO(git('cat-file','--batch',request=request))
    for p,digest in mapping.items():
        oid,kind,n = f.readline().split()
        assert kind==b'blob' and sha(f.read(int(n)))==digest,p
        assert f.read(1)==b'\n'
    assert f.read()==b''


def selector_outputs(build):
    checks=build['additional_exact_tests']
    assert checks
    for name,output in checks.items():
        lines=output.splitlines()
        assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1,name
        results=[s for s in lines if s.startswith('test result:')]
        assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;'),name


def build_proof(kind,acceptance):
    directory=Path(acceptance['path']).parent
    assert directory.parent==V and acceptance['path']==str(directory/'accepted-build.json')
    b=bound(acceptance)
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    selector_outputs(b)
    binaries={'native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2','collector':'horizon266-overlap-compare'}
    assert Path(b['artifact']['path'])==directory/'output'/binaries[kind]
    assert b['launch']==ref(directory/'launch.json') and b['native_build']==ref(directory/'output/build.json')
    launch=bound(b['launch'])
    assert launch['admission']==ref(directory/'admission.json')
    admission=bound(launch['admission'])
    build=bound(b['native_build'])
    drain=bound(ref(directory/'verified-drain.json'))
    unit=admission['unit']
    assert unit=='qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    own=launch['owner']
    assert own['ControlGroup']=='/system.slice/'+unit and int(own['MainPID'])>1
    iid=b['invocation_id']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert iid==drain['invocation_id']==own['InvocationID']==build['invocation_id'] and drain['unit']==unit
    assert drain['pid1_success']==b['pid1_success'] and b['pid1_success']
    assert build['artifact']==b['artifact'] and build['admission']==launch['admission']
    if kind!='collector':
        assert b['admission']==launch['admission'] and b['inputs']==ref(directory/'sources.json')
        assert bound(b['inputs'])['source_revision']==b['source_revision']
        assert all(b[k]==build[k] for k in ('artifact','invocation_id','admission','additional_exact_tests',
            'source_revision','source_hashes','per_depfile_source_hashes','publication_authorized','tests_passed'))
    else:
        assert acceptance==ACCEPTED['collector']
        assert build['compiled_checkout']==build['final_checkout']==b['source_revision']
        assert b['source_hashes']==build['source_inputs'] and b['compiled_depfiles']==build['per_depfile_source_inputs']
        assert b['additional_exact_tests']==build['additional_exact_tests']
    assert build['publication_authorized'] is False
    return b


def upgraded(kind,prior,current,module,actor):
    def overlay(source):
        assert not ({ACTOR,SIBLING}&set(source))
        if MODULE not in source:
            return source
        assert source[MODULE]!=module
        return source|{MODULE:module,ACTOR:actor}
    assert all(re.fullmatch('[a-f0-9]{64}',s) and int(s,16) for s in (module,actor))
    assert current['source_hashes']==overlay(prior['source_hashes'])
    assert current['per_depfile_source_hashes']=={
        p:overlay(v) for p,v in prior['per_depfile_source_hashes'].items()}
    required=set(prior['additional_exact_tests'])|(ADDITIONAL if kind=='native' else set())
    assert set(current['additional_exact_tests'])==required
    selector_outputs(current)


def release_fields(release,proof,native,fleet,registry):
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['roster']==native['artifact'] and release['build']==registry['native_acceptance']
    assert registry['native_release']==proof and registry['native_launch']==native['launch']
    rev=release['source_revision']
    assert native['source_revision']==fleet['source_revision']==registry['native_source_revision']==rev
    assert re.fullmatch('[0-9a-f]{40}',rev)
    return rev



BUILD='942e723942b96ee09881835a1b1b261c1e42f555'
RESTORED='46180d737216cfd17579085dbfc3d75ed58dc8b6'
CURRENT='cc88ba81b69bb2f6897c405ce7c1908e5b0c9e61'
CHECK=dict(path=str(V/'horizon262-foundation-roster-256-delivery256-check-3138498-212998884180/qualification.json'),
           sha256='592ce80df602f32732743e7f04609ce990d481b65dfd40d5d3e250db93f74e9d')
DELIVERY=V/'horizon256-delivery-controls-v1002-dec12-v1-native'
NATIVE=dict(path=str(DELIVERY/'native-roster-release.json'),
            sha256='c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634')
FLEET=dict(path=str(V/'horizon256-delivery-controls-v1002-dec12-v1-fleet/accepted-build.json'),
           sha256='08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a')
READER=dict(path=str(V/'horizon296-current-reader-build-v1/output/build.json'),
            sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff')
CATALOG=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json')
EXPECTED='94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5'
LEGACY='a66761cef700270927ac9bca0452201220c31f9ce5143fa5e1a9d43d8493aead'
OVERLAY='830eff05362ad6b0e8e598769981ee6af40af777c01ea296ca043df84dbc3865'
PUB='8a54a92abcba72e0e8a7205221c589e0c53c6d4257b92108adec84371657d1c9'
PUBLISHER='horizon-upload-256-current-reader-v1.service'
STANDALONE='scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/'
HANDOFF=MODULE[:-3]+'/verification_handoff.rs'
PROFILE='30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1'
PREFLIGHT='9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe'


def delivery_bindings(check, release, native, fleet, registry):
    assert check['publication_authorized'] is False
    assert check['release']==NATIVE and check['fleet']==FLEET
    assert check['native']==release['build'] and check['dispatcher']==release['roster']
    assert check['native']['path']==str(DELIVERY/'accepted-build.json')
    assert check['overlay']==SIBLING and check['overlay_sha256']==OVERLAY
    assert check['published_head']=='b5fd56094b681c47890fe541ced0861fbdd6b151'
    assert release_fields(release,NATIVE,native,fleet,registry)==check['build_revision']==BUILD
    assert registry['compiled_input_count']==len(native['source_hashes'])==307
    assert registry['source_revision']==BUILD
    names=registry['selectors']
    assert len(names)==len(set(names))==88
    assert ADDITIONAL<=set(names)<=native['additional_exact_tests'].keys()
    assert all(s in names for s in native['additional_exact_tests'] if '91677935' in s)


def readers(check,prep,plan,reader,acceptance,reader_end,upload,upload_end,edge):
    assert prep['reader_plan']==check['reader_plan'] and prep['epoch']==256
    assert prep['proposed_cpu_count']==4 and prep['proposed_memory_bytes']==32<<30
    assert prep['reader_qualification']==plan['qualification']
    assert prep['uploader_qualification']==check['uploader_build']==upload_end['build']
    assert upload_end['artifact']==upload['artifact']==check['uploader']
    assert upload['revision']=='324499d0f0d1e8b8c01dfb59b3c97269423aa728'
    assert upload['artifact']['sha256']=='b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254'
    assert reader_end['build']==READER and READER in acceptance['source_build_evidence']
    assert prep['reader_release'] in acceptance['source_build_evidence']
    assert upload_end['pid1_success_cursor'] and reader_end['pid1_success_cursor']
    assert reader_end['synthetic_full_and_plugin_verification_passed'] is True
    assert acceptance['full_and_plugin_capabilities_accepted'] is acceptance['source_artifact_correspondence_accepted'] is True
    assert all(b['publication_authorized'] is False for b in (prep,reader,reader_end,upload,upload_end))
    assert plan['reader_commit']==reader['revision']==acceptance['reader_commit']=='0b621998bc359a3c3264c3e321c7efafd0741675'
    assert plan['threads']==4 and plan['epoch_expectations']=={'256':prep['independent_boundary']}
    assert (edge['epoch'],edge['parent_slot'],edge['terminal_slot'])==(256,110591999,111023999)
    assert edge['parent_blockhash']=='C5JbQaJUgp8eEJayZ7eEDTgU6SWfqYcWxuvryhrCQWtM'
    assert edge['terminal_blockhash']=='5Uc2CPBVr6UDC8YTswQED5qB8PPbwghuXutxJ7LRdsrp'
    assert plan['pipeline']==reader['artifacts']['horizon_pipeline']==acceptance['pipeline']
    assert plan['pipeline']['sha256']=='fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0'
    assert plan['full_verifier']==reader['artifacts']['verify_archive']==acceptance['full_verifier']
    assert plan['full_verifier']['sha256']=='123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a'


def reader_proof(check,tip):
    prep=bound(check['preparation'])
    plan=bound(check['reader_plan'])
    reader=bound(READER)
    acceptance=bound(plan['qualification'])
    readers(check,prep,plan,reader,acceptance,bound(prep['reader_release']),
            bound(check['uploader_build']),bound(prep['uploader_release']),bound(prep['independent_boundary']))
    # Legacy comparison is separately digest-pinned. The roster never reads payloads here.
    assert CATALOG.resolve()==CATALOG and CATALOG.stat().st_size<16384
    raw=CATALOG.read_bytes()
    assert sha(raw)==EXPECTED
    catalog=json.loads(raw)
    assert catalog['reader']==reader['revision'] and len(catalog['compared_paths'])==28
    assert not git('diff','--name-only',reader['revision'],tip,'--',*catalog['compared_paths'])
    assert len(reader['compiled_sources'])==77
    blobs(reader['revision'],reader['compiled_sources'])
    blobs(tip,reader['compiled_sources'])
    return dict(reader=plan['full_verifier'],reader_build=READER,reader_release=prep['reader_release'],
                reader_plan=check['reader_plan'],reader_qualification=plan['qualification'],
                pipeline=plan['pipeline'],uploader=check['uploader'],uploader_build=check['uploader_build'],
                uploader_release=prep['uploader_release'],preparation=check['preparation'],
                boundary=prep['independent_boundary'],reader_path_count=77,reader_diff_path_count=28)


def pins(controls):
    active=controls['native']['source_hashes']
    fleet=controls['fleet']['source_hashes']
    collector=controls['collector']['source_hashes']
    fixed=(STANDALONE+'verified_prefix.rs',STANDALONE+'verified-prefix-example.json',
           STANDALONE.replace('_retained/','_source/')+'source-prospect.json')
    for path in fixed:
        assert active[path]==collector[path]==fleet[path]
    for path in (MODULE,ACTOR,HANDOFF,STANDALONE+'verify_private.py',
                 MODULE[:-3]+'/retained212_91677935.rs',MODULE[:-3]+'/focused.rs'):
        assert active[path]==fleet[path]
    assert active[MODULE]==OVERLAY and active[ACTOR]==PUB and SIBLING not in active
    assert 'jetstreamer-r2/src/fleet/focused_foundation.rs' in fleet
    for stem in ('main_retained212','terminal_retained212','terminal/hourly212_91677935','terminal/hourly_retained212'):
        assert 'tools/horizon266-overlap-compare/src/'+stem+'.rs' in collector
    assert [len(m) for m in (active,fleet,collector)]==[307,680,123]
    selectors={k:sorted(s for s in b['additional_exact_tests'] if '91677935' in s) for k,b in controls.items()}
    assert {k:len(n) for k,n in selectors.items()}==dict(native=5,fleet=2,collector=8)
    return selectors


def relocation(previous,chosen,tip,check):
    retained={}
    for b in previous.values():
        assert b['source_revision']==OLD
        for path,digest in b['source_hashes'].items():
            assert retained.setdefault(path,digest)==digest,path
    assert len(retained)==823 and retained[MODULE]==LEGACY
    assert git('rev-parse',RESTORED+'^').strip().decode()==BUILD
    assert git('diff','--name-only',BUILD,RESTORED).decode().splitlines()==[MODULE]
    chain=[OLD,BUILD,RESTORED,check['published_head'],CURRENT,tip]
    for anchor,descendant in zip(chain,chain[1:]):
        git('merge-base','--is-ancestor',anchor,descendant)
    for name in ('native','fleet'):
        upgraded(name,previous[name],chosen[name],OVERLAY,PUB)
    assert chosen['collector']==previous['collector']
    blobs(OLD,retained)
    blobs(BUILD,retained|{MODULE:OVERLAY,SIBLING:OVERLAY,ACTOR:PUB})
    # Both canonical and relocated module are exact at restoration and application.
    for revision in dict.fromkeys(chain[2:]):
        blobs(revision,retained|{SIBLING:OVERLAY,ACTOR:PUB})
    return dict(build_revision=BUILD,restoration_revision=RESTORED,original_revision=OLD,
                published_head=check['published_head'],minimum_revision=CURRENT,
                canonical=MODULE,canonical_sha256=LEGACY,delivery_copy=SIBLING,delivery_sha256=OVERLAY,
                publisher=ACTOR,publisher_sha256=PUB,prior_unique_inputs=823,restored_unique_inputs=825)


def controls(tip):
    check=bound(CHECK)
    release=bound(NATIVE)
    refs=dict(native=release['build'],fleet=FLEET,collector=ACCEPTED['collector'])
    previous={k:build_proof(k,item) for k,item in ACCEPTED.items()}
    chosen={k:build_proof(k,refs[k]) for k in ('native','fleet')}
    chosen['collector']=previous['collector']
    registry_ref=chosen['fleet']['native_registry_test_prerequisite']
    assert registry_ref==ref(Path(FLEET['path']).with_name('native-registry-tests.json'))
    delivery_bindings(check,release,chosen['native'],chosen['fleet'],bound(registry_ref))
    selectors=pins(chosen)
    proof=relocation(previous,chosen,tip,check)
    artifacts={k:b['artifact'] for k,b in chosen.items()}
    ledger={}
    for name,b in (chosen|{'old_native':previous['native'],'old_fleet':previous['fleet']}).items():
        accepted=ACCEPTED[name.removeprefix('old_')] if name.startswith('old_') else refs[name]
        drain=ref(Path(accepted['path']).with_name('verified-drain.json'))
        ledger[name]=dict(drain=drain,accepted=accepted,owner=b['invocation_id'],artifact=b['artifact'],
                          tests=len(b['additional_exact_tests']),compiled_inputs=len(b['source_hashes']))
    return dict(controls=refs,artifacts=artifacts,ledger=ledger,native_release=NATIVE,
                handoff=CHECK,registry=registry_ref,relocation=proof,selectors=selectors,
                delivery_selectors=sorted(ADDITIONAL),checked_source=tip,**reader_proof(check,tip))
