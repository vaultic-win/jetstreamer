"""Offline E212 collision and finality comparison. No replay, transfer or publication."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import stat

if not __debug__:
    raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
BASE=Path('/var/lib/jetstreamer')
BUILD=BASE/'horizon212-after91692166-alternate-finality-dec13-v1'
KITS={'verify':BUILD}
UNITS={'verify':'qa-foundation-212-after91692166-alternate-finality-dec13-v1.service'}
PRIOR_SHA='c1d242880f04e0f20a2793e8aa4afc32c6dab5576a065d3210c2ba896f85c7ff'
CAPTURE_SHA='452c05d019d77ce957fef5ef2d18929a0c750fb7156d28fa91da05c7da273fa2'
RUST='tools/horizon257-source-profile/src/bin/epoch212_alternate_finality_v1062.rs'
SOURCE_SHA='ddd1849e5bd03e1370b7d4081cd8d74f0b270351fbaf7a200b488f2fbb4b85ec'
ALT_SHA='f92cb1307c053fbbe5712bfbf99f5694e9a92c0cc7148acbcff1ef0393401def'
DIAGNOSTIC_SHA='41b0f0d5ed31f3c103060d7a4f1ba3d9acc57e582748a993cb91f405bc5a47ad'
EDGE_SHA='229544ee70af42efdd722f3ced5ae0a212819888832f9d41d4b2ccf98cf393e8'
RELEASE='0e64c3d412e7709f45ab1596a9d9670e1d0806ab5279e05d59be005edd9cddf8'
RESULT='three-exact-compact-lookup-collisions'


def load_source(path,expected):
    assert path.resolve(strict=True)==path and path.is_file() and path.lstat().st_size<=1<<20
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected
    fields={'__file__':str(path),'__name__':'checked_import'}
    exec(compile(raw,str(path),'exec'),fields)
    return fields


PRIOR=load_source(HERE/'prior_compare.py' if HERE==BUILD else HERE.with_name('epoch212_after91692166_compare')/'compare.py',PRIOR_SHA)
CAP=load_source(HERE/'capture.py' if HERE==BUILD else HERE.with_name('epoch212_three_compact_v1060')/'capture.py',CAPTURE_SHA)
ALT=load_source(HERE/'alternate_headers.py',ALT_SHA)
assert ALT['release']()==RELEASE and CAP['ROOT']==ALT['OLD']
DIAGNOSTIC=ALT['PINS']

PACKAGE,POLICY,RPC,SUMMARY=(PRIOR[n] for n in ('PACKAGE','POLICY','RPC','SUMMARY'))
identity,stable,digest,package,rpc_review,require_tests=(PRIOR[n] for n in ('identity','stable','digest','package','rpc_review','require_tests'))
assert RPC==CAP['CAPTURE']
ORIGINAL=PRIOR['BUILD']
FAILED=PRIOR['COMPARE']
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
UNIT=PRIOR['UNITS']['compare']
IID=CAP['IID']
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
GAPS=[edge[1] for edge in CAP['EDGES']]
PRIOR_SLOTS=[91638123,91647491,91659980,91686820]
ERROR=f'Error: unexpected compact-only slots {PRIOR_SLOTS+GAPS}; require separate diagnostic and finality\n'
FALSE=('source_accepted','source_qualified','correction_authorized','publication_authorized',
       'replay_admitted','payload_read','whole_cid_index_hashed','normalization_authorized','authenticated_gcs_checked')


def pin(path,sha):
    assert re.fullmatch('[0-9a-f]{64}',sha) and int(sha,16)
    return dict(path=str(path),sha256=sha)


FAILURES=dict(
    accepted_build=pin(ORIGINAL/'accepted-build.json','9139b31490b4090b24c176293ff51150c11aa74d66186d265a0d697c69dce9e8'),
    build_drain=pin(ORIGINAL/'verified-drain.json','0d94177e9aec889e0a9f4880fc20d2715d62da790dd7ba503fb1ff98c2e97379'),
    admission=pin(FAILED/'admission.json','098dd3d517ee4f47a7869e014271cbeda464e73108060fdf0ad8d0749bed7334'),
    launch=pin(FAILED/'launch.json','c704a3ec3bfb2367324ebc0db59b312d25dd394ee9528beccd1745614564357d'),
    exit=pin(FAILED/'exit.json','689f9d42b0f859dd1393120a50e0c4a01c6fd6a00187e950182cee000d3a2431'),
    failed_command=pin(FAILED/'output/failed-command.json','0eb8a260204d74adfe5461614505494e332b8c94a27922f0cc5bfad948eb9f03'),
    drain=pin(AUDIT/'212-after91692166-compare-failure-v1060-dec13-v1.json','b11854966c1e54da641e5b98354a459fcdf33c7e66186d8b5a1e488e426807ed'))


def refusal(doc):
    build=doc['accepted_build']
    assert build['verified_drain']==FAILURES['build_drain']
    assert build['source_revision']=='8f52a13c34258197d2012d53ea99ae11d848bcc8' and build['rpc']==RPC
    assert build['invocation_id']=='aec5a46319af43d399cd6ac59add0fad'
    assert build['normal_test_count']==14 and build['ignored_selected_count']==1 and build['tests_passed'] is True
    assert build['artifact']==pin(ORIGINAL/'output/source','2a9fd4a0397edcc8619ebcd9b4628021ae458bd573e84f06efaafeae7b808a57')
    assert build['source_qualified'] is build['publication_authorized'] is build['replay_admitted'] is False
    assert build['physically_drained'] is True and build['pid1_success'].startswith('s=')
    for key in ('launch','build','unit','invocation_id','pid1_success','physically_drained'):
        assert build[key]==doc['build_drain'][key]
    admission,launch,exit_record,failed,drain=(doc[k] for k in ('admission','launch','exit','failed_command','drain'))
    assert all(entry['unit']==UNIT for entry in (admission,launch,exit_record,failed,drain))
    assert admission['compiler_acceptance']==FAILURES['accepted_build']
    assert admission['rpc']==failed['rpc']==RPC
    assert drain['schema']=='foundation-212-after91692166-three-compact-failure-v1'
    assert admission['boot']==drain['boot']==BOOT
    assert drain['start_ticks']==launch['start_ticks']==32483170
    assert drain['unclassified']==GAPS and drain['comparison_accepted'] is False and drain['physical_drain'] is True
    for key in ('source_qualified','publication_authorized','replay_admitted'):
        assert admission[key] is drain[key] is failed[key] is False
    for key in ('admission','launch','exit','failed_command'):
        assert drain[key]==FAILURES[key]
    assert launch['admission']==failed['admission']==exit_record['admission']==FAILURES['admission']
    assert exit_record['launch']==FAILURES['launch'] and exit_record['exit']==1
    assert drain['invocation_id']==failed['invocation_id']==launch['owner']['InvocationID']==IID
    assert launch['owner']['MainPID']==drain['owner']['ExecMainPID']=='2284068'
    basis=Path('/home/ubuntu/.jetstreamer-private/foundation212-after91692166-v1060-dec13-root')/PACKAGE/'basis.json'
    args=[build['artifact']['path'],'compare',str(basis),'91720454',RPC['sha256'],str(FAILED/'output')]
    assert failed['command']==dict(argv=args,phase='original-index-comparison',exit_code=1,stdout=ERROR)
    expected=dict(Id=UNIT,InvocationID=IID,MainPID='0',ControlPID='0',ControlGroup='',Job='',
                  ActiveState='failed',SubState='failed',ExecMainStatus='1',Result='exit-code',NRestarts='0')
    assert all(drain['owner'][k]==v for k,v in expected.items())
    previous=0
    for row,mid in zip(drain['journal'],['39f53479d3a045ac8e11786248231fbf','98e322203f7a4ed290d09fe03c09fe15','d9b373ed55a64feb8242e02dbe79a49c'],strict=True):
        assert row['MESSAGE_ID']==mid and row['INVOCATION_ID']==IID and row['UNIT']==UNIT and row['_BOOT_ID']==BOOT
        assert row['__CURSOR'].startswith('s=') and int(row['__MONOTONIC_TIMESTAMP'])>previous
        previous=int(row['__MONOTONIC_TIMESTAMP'])
    assert drain['journal'][1]['EXIT_STATUS']=='1' and drain['journal'][1]['EXIT_CODE']=='exited'
    assert drain['journal'][2]['UNIT_RESULT']=='exit-code'


def header_review(headers,rpc):
    base=CAP['ROOT']
    assert headers==pin(base/'retrieval.json',headers['sha256'])
    meta=base.lstat()
    assert base.resolve(strict=True)==base and meta.st_uid==1000 and stat.S_ISDIR(meta.st_mode)
    assert stat.S_IMODE(meta.st_mode)==0o700
    sizes={}
    def get(ref,name):
        path=base/name
        data=stable(path,64<<10,uid=1000,mode=0o400)
        assert ref==pin(path,digest(data)) and name not in sizes
        sizes[name]=len(data)
        return json.loads(data)
    evidence=get(headers,'retrieval.json')
    replies=header_manifest(rpc,evidence,get)
    assert len(sizes)==25 and sum(sizes.values())<=2<<20
    assert identity(base.lstat())==identity(meta)
    return evidence,replies


def header_manifest(rpc,evidence,get):
    assert evidence['schema']=='foundation-e212-three-compact-finalized-headers-v1'
    assert evidence['endpoint']==CAP['RPC'] and evidence['comparison_invocation']==IID and evidence['original_rpc']==RPC
    assert evidence['classification']=='unclassified'
    assert all(evidence[k] is False for k in ('source_accepted','correction_authorized','replay_admitted','publication_authorized','payload_read'))
    CAP['pairs'](rpc)
    replies={}
    for query in CAP['queries']():
        tag=query['id']
        row=evidence['records'][tag]
        assert get(row['request'],tag+'.request.json')==query
        replies[tag]=get(row['response'],tag+'.response.json')
    assert set(replies)==set(evidence['records'])
    assert CAP['summary'](replies)==evidence['summary']
    return replies


def recipes(tree,alternate):
    r=alternate['retrieval']
    assert r==pin(ALT['ROOT']/'retrieval.json',r['sha256'])
    drain=alternate['drain']
    drain_name(drain)
    assert digest(stable(Path(tree)/Path(RUST).with_name('epoch212_three_compact_v1060.rs'),1<<20))==DIAGNOSTIC_SHA
    old=PRIOR['recipes'](tree)['build']
    body=stable(Path(tree)/RUST,1<<20)
    assert digest(body)==SOURCE_SHA
    normal=['tests::'+s for s in re.findall(r'#\[test\]\s+fn (\w+)\(',body.decode())]
    ignored=['tests::'+s for s in re.findall(r'#\[test\]\s+#\[ignore[^\]]*\]\s+fn (\w+)\(',body.decode())]
    testc,regular,prior,sourcec=old['commands']
    assert normal==regular['required_selectors']+['tests::'+k for k in (
        'refusal_requires_exact_unmodified_difference','missing_header_is_not_a_linked_gap',
        'alternate_keys_do_not_grant_any_authority','distinguish_same_cid_from_same_row',
        'finalized_alternate_requires_linked_parent_and_unbroken_page',
        'finalized_prefix_alternate_cannot_change_height_or_page',
        'alternate_response_binds_exact_parent_query_raw_bytes_and_time',
        'alternate_owner_must_have_genuine_invocation_and_drain',
        'reproduced_diagnostic_relocates_only_identical_basis_bytes')]
    assert ignored==prior['required_selectors']+[
        'tests::genuine_comparison_failed_and_drained',
        'tests::actual_three_collision_rows_reject_key_trace_extent_and_gap_drift']
    assert len(set(normal+ignored))==body.count(b'#[test]')==26
    out=BUILD/'output'
    def compilation(command,binary):
        argv=command['argv'].copy()
        assert argv.count(old['source']['path'])==1 and argv[-1]==str(ORIGINAL/'output'/binary)
        argv[argv.index(old['source']['path'])]=str(Path(tree)/RUST)
        argv[-1]=str(out/binary)
        return dict(command,argv=argv)
    tests=[str(out/'source-tests'),'--test-threads=1']
    commands=[compilation(testc,'source-tests'),
              dict(regular,argv=tests,required_passed=len(normal),required_ignored=len(ignored),required_selectors=normal)]
    for phase,selector in zip(('prior-closure-test','failed-comparison-test','diagnostic-collisions-test'),ignored,strict=True):
        commands.append(dict(phase=phase,argv=tests+['--ignored','--exact',selector],required_passed=1,
                             required_ignored=0,required_selectors=[selector]))
    commands+=[compilation(sourcec,'source'),dict(phase='verify',argv=[str(out/'source'),'verify',
               str(Path(tree)/PACKAGE/'basis.json'),r['sha256'],drain['path'],drain['sha256'],str(out)])]
    keep=('rustc','dependencies','donor_recipe','cwd','basis','historical_scope','build')
    return dict(build=dict({k:old[k] for k in keep},commands=commands,source=pin(Path(tree)/RUST,SOURCE_SHA),
                schema='foundation-e212-alternate-finality-recipe-v1',source_qualified=False,
                publication_authorized=False,replay_admitted=False,reserved=False))


def trace(value,key,position=None):
    """Recompute layout, path and terminal row from the recorded bytes, without rereading an index."""
    n=36 if position is not None else 9
    if n==36:
        assert value['query_slot']==position and value['key_hex']==position.to_bytes(8,'little').hex()
        query=bytes.fromhex(value['key_hex'])
    else:
        assert value['query_cid_hex']==key and value['index_size']==7736993734
        assert value['whole_index_hashed'] is value['payload_read'] is False
        query=bytes.fromhex(key)
    head=bytes.fromhex(value['header_hex'])
    le=lambda b:int.from_bytes(b,'little')
    assert head[:8]==b'compiszd' and head[24]==1 and len(head)==12+le(head[8:12]) and le(head[12:20])==n
    bucket=value['bucket_number']
    assert 0<=bucket<value['bucket_count']==le(head[20:24])
    assert value['bucket_directory_offset']==len(head)+16*bucket
    d=bytes.fromhex(value['bucket_descriptor_hex'])
    assert len(d)==16 and d[9]==0 and 1<=d[8]==value['hash_width_bytes']<=8
    width=d[8]
    assert value['hash_preimage_hex']==(d[:4]+bytes(28)+query).hex()
    target=value['truncated_hash']
    assert 0<=value['full_hash']<1<<64 and target==value['full_hash']% (1<<(width*8))
    first,count,stride=le(d[10:16]),le(d[4:8]),width+n
    assert first>=len(head)+16*value['bucket_count']
    assert first+count*stride<=(14609503 if n==36 else 7736993734)
    steps=value['steps']
    assert 0<len(steps)<=64
    index=0
    for step in steps:
        assert step['tree_index']==index<count
        at=step['file_offset']
        assert at==first+index*stride
        row=bytes.fromhex(step['row_hex'])
        assert len(row)==stride
        stored=le(row[:width])
        assert stored==step['stored_truncated_hash']
        assert (stored==target)==(step is steps[-1])
        index=2*index+1+int(stored<target)
    if n==36:
        assert row[width:].hex()==key and re.fullmatch('01711220[0-9a-f]{64}',key)
        assert value['matched']==dict(cid_hex=key,row_hex=row.hex(),row_offset=at)
    else:
        start,length=le(row[width:width+6]),le(row[width+6:])
        assert start>0 and length>0 and value['section']==dict(offset=start,length=length,
                end_exclusive=start+length,matched_row_offset=at)


def require_rows(packet,summary,finalized):
    rows=packet['candidates']
    assert [r['query_slot'] for r in rows]==GAPS and packet['candidate_count']==len(rows)
    required=set()
    for row,observation,(left,gap,right,height) in zip(rows,summary,CAP['EDGES'],strict=True):
        assert row['candidate_absent_from_finalized_census'] is True and gap not in finalized
        assert row['classification']=='unclassified' and row['raw_payload_read'] is False
        assert row['nearby_finalized']==dict(previous_finalized_slot=left,next_finalized_slot=right,previous_block_height=height)
        assert row['independent_header_observation']==observation and observation['candidate']==gap
        a=row['slot_index_trace']
        key=a['matched']['cid_hex']
        trace(a,key,gap)
        trace(row['cid_index_trace'],key)
        paths=row['same_cid_query_keys_in_full_epoch']
        positions=[x['query_slot'] for x in paths]
        assert positions==sorted(set(positions)) and gap in positions
        for alt in paths:
            pos=alt['query_slot']
            assert type(pos) is int and 212*432000<=pos<213*432000
            trace(alt,key,pos)
            assert alt['in_requested_replay_range'] is (91635542<=pos<=91720454)
            assert alt['recorded_finalized_in_bound_capture_or_prefix'] is (pos in finalized)
            assert alt['same_row'] is (alt['matched']==a['matched'])
            assert alt['same_bucket_descriptor'] is all(alt[k]==a[k] for k in ('bucket_number','bucket_descriptor_hex'))
            assert alt['distinct_full_hash'] is (alt['full_hash']!=a['full_hash'])
            assert alt['same_truncated_hash'] is all(alt[k]==a[k] for k in ('hash_width_bytes','truncated_hash'))
            if pos==gap:
                assert all(alt[k]==v for k,v in a.items())
            else:
                required.add(pos)
    assert packet['alternate_slots_requiring_independent_finality']==sorted(required)


def no_authority(packet):
    assert all(packet[key] is False for key in FALSE)
    assert packet['classification']=='unclassified'
    assert not {'all_exclusions','normalized_slots','qualified_source','corrected_source'}.intersection(packet)


def require_packet(packet,basis,rpc,headers,review,replies,finalized):
    assert packet['schema']=='foundation-e212-three-compact-diagnostic-v1'
    no_authority(packet)
    assert 'source' not in packet
    assert packet['epoch']==212 and packet['range']==[91635542,91720454] and packet['new_bounds']==[91692167,91720454]
    assert packet['rpc']==RPC and packet['rpc_summary']==rpc['summary']==SUMMARY
    for k in ('new_blocks','new_skips','new_positions','full_blocks','full_skips','full_positions'):
        assert packet[k]==SUMMARY[k]
    assert len(finalized)==74100 and packet['combined_bitmap_sha256']==PRIOR['BITS']
    assert packet['headers']=={k:r['result'] for k,r in rpc['boundaries'].items()}
    assert packet['profile']==basis['references']['profile'] and packet['registration']==basis['references']['launch']
    assert packet['closed_predecessor']==basis['references']
    assert packet['held_inputs']==basis['prior']['held_inputs']
    assert packet['existing_exclusions']==basis['prefix']['exclusions']==PRIOR_SLOTS
    assert packet['prior_compact_correction']==basis['prefix']['compact_correction']
    assert packet['new_compact_only_slots']==GAPS and packet['all_compact_only_slots']==PRIOR_SLOTS+GAPS
    assert packet['complete_candidate_set'] is True and packet['collision_search_positions']==432000
    assert packet['collision_search_range']==[212*432000,213*432000-1]
    links={k:v for k,v in FAILURES.items() if k!='build_drain'}
    assert packet['original_refusal']==dict(links,invocation_id=IID,failure=ERROR)
    assert packet['independent_headers']==dict(retrieval=headers,observations=review['summary'],raw_responses=replies)
    for ref in [RPC,packet['basis'],headers,*FAILURES.values(),*basis['references'].values(),basis['prefix']['finalized_bitmap'],
                basis['prefix']['manifest'],basis['prior']['held_inputs'][2],
                basis['prior']['bootstrap_custody'],basis['prior']['bootstrap_bank_witness']]:
        assert packet['source_refs'].get(ref['path'])==ref['sha256']
    for row in [*rpc['pages'],*rpc['boundaries'].values(),*review['records'].values()]:
        for kind in ('request','response'):
            assert packet['source_refs'][row[kind]['path']]==row[kind]['sha256']
    require_rows(packet,review['summary'],finalized)


def combined(tree,basis,rpc):
    old=package(tree).with_name('epoch212_91692166_retained_retry_v2')/'finalized.bits'
    prefix=stable(old,7079)
    assert digest(prefix)==basis['prefix']['finalized_bitmap']['sha256']
    bits=bytearray(prefix).ljust(10615,b'\0')
    for slot in rpc['finalized_slots']:
        i,j=divmod(slot-91635542,8)
        bits[i]|=1<<j
    assert digest(bits)==PRIOR['BITS']
    return {91635542+i for i in range(84913) if bits[i//8] & (1<<(i%8))}


def diagnostic_review(tree):
    ALT['root_proof']()
    headers=DIAGNOSTIC['headers']
    assert headers==pin(CAP['ROOT']/'retrieval.json',EDGE_SHA)
    rpc,_=rpc_review(tree)
    h,res=header_review(headers,rpc)
    basis=json.loads(stable(package(tree)/'basis.json',1<<20))
    old=ALT['old_file'](DIAGNOSTIC['packet'])
    require_packet(old,basis,rpc,headers,h,res,combined(tree,basis,rpc))
    assert old['basis']['sha256']==POLICY['basis.json']
    assert all(a['expected_pair'] is a['bridge'] is True and a['error_code']==-32009 and a['header_returned'] is False
               for a in h['summary'])
    return old


def drain_name(drain):
    p=Path(drain['path'])
    assert p.name=='drain.json' and p.parent.parent==AUDIT and p.parent.name.startswith('212-alternate-finality-')
    assert drain==pin(p,drain['sha256'])


def owner_proof(owner,receipt,checked):
    assert owner['schema']=='foundation-212-headers-exit-v1'
    assert owner['report']==receipt==checked['retrieval'] and owner['summary']==checked['summary']
    assert owner['original_pid_drained'] is owner['cgroup_drained'] is True and owner['pid1_success'].startswith('s=')
    assert owner['invocation_id']==ALT['iid'](checked['invocation_id']) and checked['release_sha256']==RELEASE


def alternate_review(receipt,drain):
    drain_name(drain)
    assert receipt==pin(ALT['ROOT']/'retrieval.json',receipt['sha256'])
    owner=ALT['old_file'](drain)
    checked=ALT['check'](RELEASE,owner['invocation_id'],receipt['sha256'])
    owner_proof(owner,receipt,checked)
    return dict(retrieval=receipt,drain=drain,invocation_id=checked['invocation_id'],
                summary=checked['summary'],records=checked['records'])


def evidence_bindings(packet,old,alternate):
    assert packet['classification']==RESULT and all(packet[k] is False for k in FALSE)
    assert packet['car_payload_decoded'] is False and packet['diagnostic_reproduced'] is True
    assert packet['prior_diagnostic']==DIAGNOSTIC and packet['original_refusal']==old['original_refusal']
    assert packet['alternate_finality']==alternate
    assert packet['collision_search_range']==old['collision_search_range']==[91584000,92015999]
    assert packet['collision_search_positions']==old['collision_search_positions']==432000
    assert packet['prior_exclusions_preserved'] is True and packet['prior_exclusions']==PRIOR_SLOTS
    assert packet['all_exclusions']==PRIOR_SLOTS+GAPS
    assert packet['compact_only_new']==GAPS and packet['unresolved_compact_candidates']==[]
    edges=alternate['summary']
    assert [e['slot'] for e in edges]==ALT['SLOTS']
    for t in [*DIAGNOSTIC.values(),*FAILURES.values(),alternate['retrieval'],alternate['drain'],*alternate['records']]:
        assert packet['source_refs'][t['path']]==t['sha256']
    for path,value in old['source_refs'].items():
        if path!=old['basis']['path']:
            assert packet['source_refs'][path]==value
    proofs=[]
    for row in old['candidates']:
        gap=row['query_slot']
        assert gap in GAPS
        other=ALT['PAIRS'][gap]
        t=row['slot_index_trace']
        both=row['same_cid_query_keys_in_full_epoch']
        assert [v['query_slot'] for v in both]==sorted([gap,other])
        b,=[v for v in both if v['query_slot']==other]
        assert t['hash_width_bytes']==b['hash_width_bytes']==3 and t['full_hash']!=b['full_hash']
        assert t['hash_preimage_hex']!=b['hash_preimage_hex']
        assert all(t[k]==b[k] for k in ('bucket_number','bucket_descriptor_hex','steps','matched','truncated_hash'))
        assert t['full_hash']&0xffffff==b['full_hash']&0xffffff==t['truncated_hash']
        edge,=[v for v in edges if v['slot']==other]
        assert edge['bridge'] is True and edge['page'].index(other)==edge['page'].index(edge['parent'])+1
        assert row['independent_header_observation']['bridge'] is True
        proofs.append(dict(query_slot=gap,matching_key=other,bucket=t['bucket_number'],row=t['matched']['row_offset'],
            full_hashes=[t['full_hash'],b['full_hash']],truncated_hash=t['truncated_hash'],width_bytes=3,
            cid_hex=t['matched']['cid_hex'],section=row['cid_index_trace']['section'],
            independent_gap=row['independent_header_observation'],independent_alternate=edge,payload_read=False))
    assert packet['independent_collision_proofs']==proofs


def comparison_packet(packet, basis, rpc):
    assert packet['schema'] == 'foundation-212-after91692166-alternate-finality-comparison-v1'
    for key in ('source_qualified', 'authenticated_gcs_checked', 'successor_native_ready',
                'successor_full_poh_verified', 'successor_strict_overlap_verified',
                'replay_admitted', 'publication_authorized', 'raw_write_translation'):
        assert packet[key] is False, key
    assert {'objects', 'gcs_not_before_unix', 'rpc', 'source', 'closure_binding'}.isdisjoint(packet)
    for key in ('original_index_full_presence_verified', 'original_suffix_sections_verified',
                'held_input_identities_rechecked', 'predecessor_full_poh_verified',
                'predecessor_strict_overlap_verified', 'predecessor_collector_reconciled',
                'predecessor_pid1_and_physical_closure_verified', 'strict_all_record_fields_required'):
        assert packet[key] is True, key
    assert packet['epoch'] == 212 and packet['bootstrap_slot'] == 91635541
    assert (packet['first_slot'],packet['last_slot'])==(91635542,91720454)
    assert packet['profile']==basis['references']['profile'] and packet['registration']==basis['references']['launch']
    assert packet['held_bootstrap']==basis['prior']['bootstrap_custody']
    assert packet['held_bank']==basis['prior']['bootstrap_bank_witness']
    assert packet['source_bounds'] == [91635542, 91720454] and packet['new_bounds'] == [91692167, 91720454]
    assert packet['capture'] == RPC and packet['rpc_summary'] == rpc['summary'] == SUMMARY
    assert packet['summary'] == dict(SUMMARY, index_comparison_pending=False)
    for k in ('new_blocks','new_skips','new_positions','full_blocks','full_skips','full_positions'):
        assert packet[k] == SUMMARY[k]
    assert packet['headers'] == {s: b['result'] for s, b in rpc['boundaries'].items()}
    assert packet['target_blockhash'] == SUMMARY['terminal_blockhash']
    assert packet['prior_exclusions'] == basis['prefix']['exclusions'] == PRIOR_SLOTS
    assert packet['all_exclusions'] == PRIOR_SLOTS+GAPS
    assert packet['compact_only_new'] == GAPS and packet['unresolved_compact_candidates'] == []
    assert packet['compact_correction'] == basis['prefix']['compact_correction']
    assert packet['checkpoint_obligations'] == basis['prefix']['checkpoint_obligations']
    assert packet['prior_failed_guard_after_exit'] == basis['prior']['guard_after_producer']
    assert packet['held_inputs'] == basis['prior']['held_inputs']
    closed=packet['closed_predecessor']
    for key,source in [('terminal','terminal'),('full_poh','full_poh'),('strict_overlap','strict'),
        ('completion','verification_completion'),('drain','verification'),('collector','collector_closure'),
        ('launch','verification_launch'),('admission','verification_admission')]:
        assert closed[key]==basis['references'][source]
    for receipt in [*basis['references'].values(),packet['capture'],closed['pid1_exit'],closed['watcher'],
                    basis['prefix']['finalized_bitmap'],basis['prefix']['checkpoint_names'],
                    basis['prefix']['source_rows'],basis['prefix']['manifest'],basis['prior']['held_inputs'][2],
                    basis['prior']['bootstrap_custody'],basis['prior']['bootstrap_bank_witness']]:
        assert packet['source_refs'][receipt['path']]==receipt['sha256']
    assert packet['verified_archive'] == basis['prefix']['archive']
    assert packet['verified_manifest'] == basis['prefix']['manifest']
    assert type(packet['snapshot_payload_bytes_to_transfer']) is int and packet['snapshot_payload_bytes_to_transfer']==0
    assert (packet['future_strict_positions'],packet['future_strict_blocks'],packet['future_strict_skips']) == (56625,49400,7225)
    assert packet['future_strict_raw_range'] == dict(start=92024232604,end_exclusive=92150856689)
    future = packet['new_checkpoint_requirements']
    assert set(future) == set(SUMMARY['checkpoint_block_counts'])
    for slot, row in future.items():
        obj = basis['gcs_metadata_candidates']['checkpoint-' + slot]
        assert obj['name'] == f"91583512/hourly/snapshot-{slot}-{row['accounts_hash']}.tar.zst"
        header = packet['headers'][slot]
        assert row == dict(slot=int(slot),accounts_hash=row['accounts_hash'],last_blockhash=header['blockhash'],
                           block_height=header['blockHeight'],native_ten_field_tuple_observed=False)
    assert packet['terminal_accounts_hash'] == future['91720454']['accounts_hash']
    assert packet['finalized_bitmap'] == dict(path=str(BUILD/'output/finalized.bits'),sha256=PRIOR['BITS'])
    assert packet['checkpoint_names'] == dict(path=str(BUILD/'output/epoch-hashes.txt'),sha256=PRIOR['NAMES'])
    assert packet['source_rows']['path'] == str(BUILD/'output/compact-candidates.json')
    assert re.fullmatch('[a-f0-9]{64}',packet['source_rows']['sha256']) and int(packet['source_rows']['sha256'],16)
    for record in [*rpc['pages'],*rpc['boundaries'].values()]:
        for part in ('request','response'):
            receipt=record[part]
            assert packet['source_refs'][receipt['path']]==receipt['sha256']


def readback(tree,output,alternate):
    assert output==BUILD/'output'
    rpc,_=rpc_review(tree)
    basis=json.loads(stable(package(tree)/'basis.json',1<<20))
    old=diagnostic_review(tree)
    assert alternate==alternate_review(alternate['retrieval'],alternate['drain'])
    p=output/'original-comparison.json'
    raw=stable(p,1<<20,uid=0,mode=0o400)
    packet=json.loads(raw)
    evidence_bindings(packet,old,alternate)
    comparison_packet(packet,basis,rpc)
    assert packet['basis']==pin(Path(tree)/PACKAGE/'basis.json',POLICY['basis.json'])
    assert packet['source_refs'][packet['basis']['path']]==POLICY['basis.json']
    for key in ('finalized_bitmap','checkpoint_names','source_rows'):
        item=packet[key]
        data=stable(item['path'],16<<20,uid=0,mode=0o400)
        assert digest(data)==item['sha256']
        if key=='source_rows':
            PRIOR['require_sections'](packet,rpc,json.loads(data))
    return pin(p,digest(raw))


def accepted_build(control,spec):
    assert control['mode']=='verify' and control['unit']==UNITS['verify']
    assert control['schema']=='foundation-e212-alternate-finality-bounded-v1'
    assert control['source_sha256']==SOURCE_SHA and control['rpc']==RPC
    assert control['original_failure']==FAILURES and control['headers']==spec['headers']
    assert control['tests_passed'] is control['physically_drained'] is control['comparison_completed'] is True
    assert control['proposal']==pin(BUILD/'output/original-comparison.json',control['proposal']['sha256'])
    assert control['prior_diagnostic']==DIAGNOSTIC and control['alternate']==spec['alternate']
    assert control['classification']==RESULT and all(control[k] is False for k in FALSE)
    assert control['artifact']==pin(BUILD/'output/source',control['artifact']['sha256'])
    assert control['commands']==spec['recipes']['build']['commands']
    assert control['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{32}',control['invocation_id']) and int(control['invocation_id'],16)
    assert set(control['depfiles'])=={'source.d','source-tests.d'}
    assert control['normal_test_count']==23 and control['ignored_selected_count']==3
    for command,result in zip(control['commands'],control['command_results'],strict=True):
        assert command['phase']==result['phase'] and command['argv']==result['argv']
        assert result['exit_code']==0
        if 'required_passed' in command:
            require_tests(command,result['stdout'])
    assert json.loads(control['command_results'][-1]['stdout'])==control['proposal']
