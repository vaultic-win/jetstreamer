"""Pinned diagnostic scope and actual build/result validation. Import does no host work."""
from pathlib import Path
import hashlib
import json
import re
import stat
BASE=Path('/var/lib/jetstreamer')
BUILD=BASE/'horizon264266-compact-diagnosis-build-dec13-v1'
KITS=dict(build=BUILD, **{'264':BASE/'horizon264-114163221-compact-diagnosis-dec13-v1',
                       '266':BASE/'horizon266-115181040-compact-diagnosis-dec13-v1'})
UNITS={op:'qa-foundation-'+dest.name.removeprefix('horizon')+'.service' for op,dest in KITS.items()}
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124/epoch264266_pre_gcs_compact')
OPERATOR=PACKAGE.with_name('epoch264266_compact_diagnosis')
RUST='tools/horizon257-source-profile/src/bin/epoch264266_compact_diagnosis.rs'
SOURCE_SHA='37a60cc97edb544a6459eebd0b08285a8d0145568258de5982737355fba327a2'
POLICY={'pins.json': '1c7bddff59dbae296145ad8aa29cca420d468d4e3ed269e8a57758bfbc786236'}
INPUT_SHA='ba4e11ae53e7de9604f66905bd949a828d79b33390c9bc6545211fe3219b4ad2'
DIAG_SHA='e413c2687a926f42fbfa71f575f01ad1e9c87cbf96a4ba9ac70603200336189b'
CAPTURES={'264': {'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114163221-metadata-v1047-dec13-v1/rpc-only/capture.json', 'sha256': 'a88fb2f7178d3c506899b7d5740f74c2aa35b71a322533d2a0ef9579080c202d'}, '266': {'path': '/home/ubuntu/.jetstreamer-private/266-next-115181040-metadata-dec13-v1/finalized-census.json', 'sha256': 'ca7463d2ba6c17f6b97bc7fc6fc215c504b1ca8813f5cec4fdfaf6b8241388c0'}}
SELECTORS=tuple('tests::'+n for n in ('xxhash_reference_vectors','compiled_pins','compact_present_and_absent','malformed_compact_rejected','raw_bounds_and_skip','exact_public_page','wrong_commitment_or_id_rejected','duplicate_unsorted_or_outside_slots_rejected'))

SELECTORS+=tuple('diagnostic_tests::'+n for n in ('pinned_actual_nine_disagreements','diagnostic_authorities_fail_closed','trace_rejects_wrong_epoch_and_truncation'))

def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(st):
    # Reading an old file can change its access time.
    return (st.st_dev, st.st_ino, st.st_size, st.st_uid, st.st_gid, st.st_mode, st.st_nlink,
            st.st_mtime_ns, st.st_ctime_ns)


def stable(path, limit, *, uid=None, mode=None):
    path = Path(path)
    st = path.lstat()
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= limit
    assert uid is None or st.st_uid == uid
    assert mode is None or stat.S_IMODE(st.st_mode) == mode
    data = path.read_bytes()
    assert len(data) == st.st_size and identity(path.lstat()) == identity(st)
    return data


def require_tests(row, text):
    names = row['required_selectors']
    assert type(row['required_passed']) is int and len(set(names)) == len(names) == row['required_passed']
    ignored = row['required_ignored']
    assert text.count('test result: ok.') == 1
    assert f'test result: ok. {len(names)} passed; 0 failed; {ignored} ignored;' in text
    passed = [s[5:-7] for s in text.splitlines() if s.startswith('test ') and s.endswith(' ... ok')]
    assert sorted(passed) == sorted(names)


def package(tree):
    folder=Path(tree)/PACKAGE
    for name,expected in POLICY.items():
        assert digest(stable(folder/name,1<<20))==expected
    assert digest(stable(Path(tree)/RUST,1<<20))==SOURCE_SHA
    assert digest(stable(Path(tree)/OPERATOR/'compiler-inputs.json',1<<20))==INPUT_SHA
    assert digest(stable(Path(tree)/OPERATOR/'evidence.json',1<<20))==DIAG_SHA
    return folder


def pins(tree):
    return json.loads(stable(package(tree)/'pins.json',1<<20))


def input_refs(row, indexes=True):
    refs=[row['capture'],row['closure']]
    refs.extend(v[k] for v in row['pages']+row['edges'] for k in ('request','response'))
    if indexes:
        refs.extend({k:v[k] for k in ('path','sha256')} for v in (row['raw'],row['compact']))
    assert len({r['path'] for r in refs})==len(refs)
    assert all('cid-to-offset' not in r['path'] and not r['path'].endswith(('.jet','.tar.zst')) for r in refs)
    return refs


def rpc_review(tree):
    q=pins(tree)
    assert CAPTURES=={e:r['capture'] for e,r in q['epochs'].items()}
    docs={}; evidence={}
    for epoch,row in q['epochs'].items():
        hashes={}; total=0; loaded={}
        for ref in input_refs(row,False):
            raw=stable(ref['path'],1<<20)
            assert digest(raw)==ref['sha256']
            total+=len(raw);assert total<32<<20
            loaded[ref['path']]=json.loads(raw);hashes[ref['path']]=ref['sha256']
        closure=loaded[row['closure']['path']]
        assert closure['epoch']==int(epoch) and closure['verified_positions']==row['seam']-row['first']+1
        assert closure['publication_authorized'] is False
        position=row['seam']+1; slots=[]
        for page in row['pages']:
            a,b=(loaded[page[k]['path']] for k in ('request','response'))
            assert page['first']==position and position<=page['last']<=row['last']
            assert a['method']=='getBlocks' and a['params']==[position,page['last'],{'commitment':'finalized'}]
            assert a['jsonrpc']==b['jsonrpc']=='2.0' and a['id']==b['id'] and 'error' not in b
            got=b['result'];assert got==sorted(set(got)) and all(type(s) is int and position<=s<=page['last'] for s in got)
            slots.extend(got);position=page['last']+1
        assert position==row['last']+1 and len(slots)==row['new_blocks']
        assert row['last']-row['seam']-len(slots)==row['new_skips'] and slots==sorted(set(slots))
        edges={}
        for edge in row['edges']:
            a,b=(loaded[edge[k]['path']] for k in ('request','response'))
            assert a['method']=='getBlock' and a['params']==[edge['slot'],dict(commitment='finalized',maxSupportedTransactionVersion=0,rewards=False,transactionDetails='none')]
            assert a['id']==b['id'] and 'error' not in b and len(b['result'])==5
            edges[edge['slot']]=b['result']
        first,last=slots[0],slots[-1];assert last==row['last']
        for child,parent in ((first,row['seam']),(last,slots[-2])):
            assert edges[child]['parentSlot']==parent and edges[child]['previousBlockhash']==edges[parent]['blockhash']
        docs[epoch]=loaded
        evidence[epoch]=dict(capture=row['capture'],closure=row['closure'],metadata_hashes=hashes,
                            files=len(hashes),bytes=total,finalized_blocks=len(slots),source_qualified=False)
    evidence['accepted_diagnostics']=history(tree)
    return docs,evidence


def recipes(tree):
    tree=Path(tree);package(tree)
    raw=stable(tree/OPERATOR/'compiler-inputs.json',1<<20)
    assert digest(raw)==INPUT_SHA
    donor=json.loads(raw);prefix=donor['prefix'];out=BUILD/'output'
    assert prefix[0]==donor['rustc']['path'] and '--edition=2024' in prefix
    native=str(tree/RUST)
    commands=[dict(phase='test-compile',argv=prefix+[native,'--test','--emit=link,dep-info','-o',str(out/'compare-tests')]),
              dict(phase='tests',argv=[str(out/'compare-tests'),'--test-threads=1'],required_passed=11,required_ignored=1,required_selectors=list(SELECTORS)),
              dict(phase='genuine-prior-tests',argv=[str(out/'compare-tests'),'--test-threads=1','--ignored','--exact','diagnostic_tests::genuine_accepted_comparisons_and_closure'],required_passed=1,required_ignored=0,required_selectors=['diagnostic_tests::genuine_accepted_comparisons_and_closure']),
              dict(phase='source-compile',argv=prefix+[native,'--emit=link,dep-info','-o',str(out/'compare')])]
    build=dict(commands=commands,cwd=str(tree/PACKAGE),source=dict(path=native,sha256=SOURCE_SHA),
               pins=dict(path=str(tree/PACKAGE/'pins.json'),sha256=POLICY['pins.json']),**donor)
    return dict(build=build,**{e:dict(phase='compare',epoch=int(e),argv=[str(out/'compare'),e,str(KITS[e]/'output/diagnostic.json')]) for e in ('264','266')})


def evidence(tree):
    raw=stable(Path(tree)/OPERATOR/'evidence.json',1<<20);assert digest(raw)==DIAG_SHA
    return json.loads(raw)


def history(tree):
    spec=evidence(tree);refs=[spec['build']]
    for row in spec['epochs'].values():
        refs.extend(row[k] for k in ('acceptance','drain','comparison','launch','source','build'))
        refs.extend(row['prior_source_records'])
    hashes={}
    for ref in refs:
        raw=stable(ref['path'],2<<20);assert digest(raw)==ref['sha256'];hashes[ref['path']]=ref['sha256']
    for epoch,row in spec['epochs'].items():
        accepted=json.loads(stable(row['acceptance']['path'],1<<20))
        compared=json.loads(stable(row['comparison']['path'],1<<20))
        assert accepted['invocation_id']==row['invocation_id'] and accepted['proposal']==row['comparison']
        assert accepted['compiler_acceptance']==spec['build'] and accepted['physically_drained'] is True
        assert compared['disagreements']==row['expected_disagreements']
    return hashes


def require_packet(packet,epoch,tree):
    row=evidence(tree)['epochs'][str(epoch)]
    assert packet['schema']=='foundation-264266-compact-collision-diagnostic-v1' and packet['epoch']==epoch
    assert packet['evidence_sha256']==DIAG_SHA and packet['original_comparison']==row['comparison']
    assert packet['original_acceptance']==row['acceptance'] and packet['original_disagreements']==row['expected_disagreements']
    assert packet['original_comparison_reproduced'] is True
    assert packet['collision_search_range']==[epoch*432000,(epoch+1)*432000-1] and packet['collision_search_positions']==432000
    assert packet['classification']=='unclassified' and packet['snapshot_or_archive_payload_bytes_read']==0
    assert packet['cid_index']==row['cid_index'] and 0<packet['cid_index_bytes_read']<=1<<20
    for k in ('source_qualified','normalization_authorized','correction_authorized','replay_admitted','publication_authorized','authenticated_gcs','car_payload_verified','whole_cid_index_hashed'):
        assert packet[k] is False,k
    assert packet['candidate_count']==len(packet['candidates'])==len(row['expected_disagreements'])
    requested=set()
    for actual,expected in zip(packet['candidates'],row['expected_disagreements'],strict=True):
        assert actual['candidate']==expected and actual['classification']=='unclassified' and actual['correction_authorized'] is False
        primary=actual['slot_index_trace'];keyed=actual['cid_index_trace']
        assert primary['query_slot']==expected['slot'] and primary['matched']['cid_hex']==expected['compact_cid_hex']
        assert keyed['query_cid_hex']==expected['compact_cid_hex'] and keyed['payload_read'] is keyed['whole_index_hashed'] is False
        assert keyed['section']['offset']>0 and keyed['section']['length']>0
        assert keyed['section']['end_exclusive']==keyed['section']['offset']+keyed['section']['length']
        keys=[]
        for alternate in actual['same_cid_query_keys_in_full_epoch']:
            slot=alternate['query_slot'];keys.append(slot);requested.add(slot)
            assert type(slot) is int and epoch*432000<=slot<(epoch+1)*432000
            assert alternate['trace']['query_slot']==slot and alternate['trace']['matched']['cid_hex']==expected['compact_cid_hex']
            assert alternate['independent_finality_required'] is True and alternate['original_car_frame_verified'] is False
        assert keys==sorted(set(keys)) and expected['slot'] in keys
    assert packet['independent_finality_slots']==sorted(requested)


def readback(tree,output,epoch):
    assert output==KITS[str(epoch)]/'output'
    assert {p.name for p in output.iterdir()} in ({'diagnostic.json'},{'diagnostic.json','build.json'})
    path=output/'diagnostic.json'
    raw=stable(path,32<<20,uid=0,mode=0o400)
    packet=json.loads(raw);require_packet(packet,epoch,tree)
    return dict(path=str(path),sha256=digest(raw))


def accepted_build(control,spec):
    assert control['mode']=='build' and control['unit']==UNITS['build']
    assert control['schema']=='foundation-264266-collision-source-bounded-v1'
    assert control['source_sha256']==SOURCE_SHA and control['rpc']==CAPTURES
    assert control['tests_passed'] is control['physically_drained'] is True
    assert control['authenticated_gcs_checked'] is control['original_index_comparison'] is False
    assert control['proposal'] is control['compiler_acceptance'] is None
    for k in ('source_qualified','publication_authorized','replay_admitted','normalization_authorized'):assert control[k] is False
    assert control['artifact']['path']==str(BUILD/'output/compare')
    assert control['commands']==spec['recipes']['build']['commands']
    assert control['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{32}',control['invocation_id']) and int(control['invocation_id'],16)
    assert set(control['depfiles'])=={'compare.d','compare-tests.d'}
    assert control['normal_test_count']==11 and control['ignored_selected_count']==1
    for command,result in zip(control['commands'],control['command_results'],strict=True):
        assert command['phase']==result['phase'] and command['argv']==result['argv'] and result['exit_code']==0
        if 'required_passed' in command:require_tests(command,result['stdout'])
