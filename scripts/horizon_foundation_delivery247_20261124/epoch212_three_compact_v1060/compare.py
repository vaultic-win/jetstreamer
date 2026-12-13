"""SHA-bound diagnostic inputs. No source qualification, replay or correction."""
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
BUILD=BASE/'horizon212-after91692166-three-compact-diagnostic-dec13-v1'
KITS={'diagnose':BUILD}
UNITS={'diagnose':'qa-foundation-212-after91692166-three-compact-diagnostic-dec13-v1.service'}
PRIOR_SHA='c1d242880f04e0f20a2793e8aa4afc32c6dab5576a065d3210c2ba896f85c7ff'
CAPTURE_SHA='452c05d019d77ce957fef5ef2d18929a0c750fb7156d28fa91da05c7da273fa2'
RUST='tools/horizon257-source-profile/src/bin/epoch212_three_compact_v1060.rs'
SOURCE_SHA='41b0f0d5ed31f3c103060d7a4f1ba3d9acc57e582748a993cb91f405bc5a47ad'


def load_source(path,expected):
    assert path.resolve(strict=True)==path and path.is_file() and path.lstat().st_size<=1<<20
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected
    fields={'__file__':str(path),'__name__':'checked_import'}
    exec(compile(raw,str(path),'exec'),fields)
    return fields


PRIOR=load_source(HERE/'prior_compare.py' if HERE==BUILD else HERE.with_name('epoch212_after91692166_compare')/'compare.py',PRIOR_SHA)
CAP=load_source(HERE/'capture.py',CAPTURE_SHA)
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


def recipes(tree,headers):
    assert headers==pin(CAP['ROOT']/'retrieval.json',headers['sha256'])
    old=PRIOR['recipes'](tree)['build']
    body=stable(Path(tree)/RUST,1<<20)
    assert digest(body)==SOURCE_SHA
    normal=['tests::'+s for s in re.findall(r'#\[test\]\s+fn (\w+)\(',body.decode())]
    ignored=['tests::'+s for s in re.findall(r'#\[test\]\s+#\[ignore[^\]]*\]\s+fn (\w+)\(',body.decode())]
    testc,regular,prior,sourcec=old['commands']
    assert normal==regular['required_selectors']+['tests::'+k for k in (
        'refusal_requires_exact_unmodified_difference','missing_header_is_not_a_linked_gap',
        'alternate_keys_do_not_grant_any_authority','distinguish_same_cid_from_same_row')]
    assert ignored==prior['required_selectors']+['tests::genuine_comparison_failed_and_drained']
    assert len(set(normal+ignored))==body.count(b'#[test]')==20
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
    for phase,selector in zip(('prior-closure-test','failed-comparison-test'),ignored,strict=True):
        commands.append(dict(phase=phase,argv=tests+['--ignored','--exact',selector],required_passed=1,
                             required_ignored=0,required_selectors=[selector]))
    commands+=[compilation(sourcec,'source'),dict(phase='diagnose',argv=[str(out/'source'),'diagnose',
               str(Path(tree)/PACKAGE/'basis.json'),headers['sha256'],str(out/'diagnostic.json')])]
    keep=('rustc','dependencies','donor_recipe','cwd','basis','historical_scope','build')
    return dict(build=dict({k:old[k] for k in keep},commands=commands,source=pin(Path(tree)/RUST,SOURCE_SHA),
                schema='foundation-e212-three-compact-diagnostic-recipe-v1',source_qualified=False,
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


def readback(tree,output,headers):
    assert output==BUILD/'output'
    rpc,_=rpc_review(tree)
    review,replies=header_review(headers,rpc)
    basis=json.loads(stable(package(tree)/'basis.json',1<<20))
    p=output/'diagnostic.json'
    raw=stable(p,16<<20,uid=0,mode=0o400)
    packet=json.loads(raw)
    assert packet['basis']==pin(Path(tree)/PACKAGE/'basis.json',POLICY['basis.json'])
    require_packet(packet,basis,rpc,headers,review,replies,combined(tree,basis,rpc))
    return pin(p,digest(raw))


def accepted_build(control,spec):
    assert control['mode']=='diagnose' and control['unit']==UNITS['diagnose']
    assert control['schema']=='foundation-e212-three-compact-bounded-v1'
    assert control['source_sha256']==SOURCE_SHA and control['rpc']==RPC
    assert control['original_failure']==FAILURES and control['headers']==spec['headers']
    assert control['tests_passed'] is control['physically_drained'] is control['diagnostic_completed'] is True
    assert control['proposal']==pin(BUILD/'output/diagnostic.json',control['proposal']['sha256'])
    no_authority(control)
    assert control['artifact']==pin(BUILD/'output/source',control['artifact']['sha256'])
    assert control['commands']==spec['recipes']['build']['commands']
    assert control['pid1_success'].startswith('s=')
    assert re.fullmatch('[0-9a-f]{32}',control['invocation_id']) and int(control['invocation_id'],16)
    assert set(control['depfiles'])=={'source.d','source-tests.d'}
    assert control['normal_test_count']==18 and control['ignored_selected_count']==2
    for command,result in zip(control['commands'],control['command_results'],strict=True):
        assert command['phase']==result['phase'] and command['argv']==result['argv']
        assert result['exit_code']==0
        if 'required_passed' in command:
            require_tests(command,result['stdout'])
    assert json.loads(control['command_results'][-1]['stdout'])==control['proposal']
