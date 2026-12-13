"""Pinned diagnostic scope and actual build/result validation. Import does no host work."""
from pathlib import Path
import hashlib
import json
import re
import stat
BASE=Path('/var/lib/jetstreamer')
BUILD=BASE/'horizon264266-alternate-finality-build-dec13-v2'
KITS=dict(build=BUILD, **{'264':BASE/'horizon264-114163221-alternate-finality-dec13-v2',
                       '266':BASE/'horizon266-115181040-alternate-finality-dec13-v2'})
UNITS={op:'qa-foundation-'+dest.name.removeprefix('horizon')+'.service' for op,dest in KITS.items()}
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124/epoch264266_pre_gcs_compact')
OPERATOR=PACKAGE.with_name('epoch264266_alternate_native_v2')
RUST='tools/horizon257-source-profile/src/bin/epoch264266_alternate_finality_v2.rs'
SOURCE_SHA='13e4a5670b972da22e9d9be09115ad5ae78dccbf1a3fc3b1a33ee981aefb8b88'
POLICY={'pins.json': '1c7bddff59dbae296145ad8aa29cca420d468d4e3ed269e8a57758bfbc786236'}
RECOVERY={'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/alternate_headers.py': 'a038b33f3193e69dac34709801741e5a3e9cca0afbbb70cebc3c664e3fe11c07', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/original_alternate_headers.py': 'fc0ba3df38857752e28c6e304cd73d42b4d13247f73192ed9e2da07744e4f5db', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/collector.py': '4c6ee29e5bf6f6bb81d0adb997cd6a8fab4535a2192af40057262bc1fdcb7658', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/owner.py': '53da11e60b644989c303cc152daff119a9fe24aa4a41acf7066417b66d32a4a7', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/recovery-policy.json': '7fc186828378c29345e79fc5ec1674a1c1fbf8d034130858def92f2781fa06ae', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/fit.py': 'a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/role229.py': 'd0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/contract.py': 'd778f8d83235fbcc30c71b3e15c68a9062d80cda152e4d9621f8cc0d27cbfdf1', 'scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_recovery/prepare_collector.py': '0c6778d8a99587ef78b61387703ae61684232887abbb2fc78babf98ed00f6d56'}
INPUT_SHA='ba4e11ae53e7de9604f66905bd949a828d79b33390c9bc6545211fe3219b4ad2'
BASIS_SHA='e8c5605597d892fc189945516d6eeaf4d57b720284af311c4407b9d3c46d29e5'
DIAG_SHA='e413c2687a926f42fbfa71f575f01ad1e9c87cbf96a4ba9ac70603200336189b'
CAPTURES={'264': {'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114163221-metadata-v1047-dec13-v1/rpc-only/capture.json', 'sha256': 'a88fb2f7178d3c506899b7d5740f74c2aa35b71a322533d2a0ef9579080c202d'}, '266': {'path': '/home/ubuntu/.jetstreamer-private/266-next-115181040-metadata-dec13-v1/finalized-census.json', 'sha256': 'ca7463d2ba6c17f6b97bc7fc6fc215c504b1ca8813f5cec4fdfaf6b8241388c0'}}
SELECTORS=tuple('tests::'+n for n in ('xxhash_reference_vectors','compiled_pins','compact_present_and_absent','malformed_compact_rejected','raw_bounds_and_skip','exact_public_page','wrong_commitment_or_id_rejected','duplicate_unsorted_or_outside_slots_rejected'))

SELECTORS+=tuple('diagnostic_tests::'+n for n in ('pinned_actual_nine_disagreements','diagnostic_authorities_fail_closed','trace_rejects_wrong_epoch_and_truncation'))

SELECTORS+=tuple('finality_tests::'+n for n in ('compiled_nine_exact_pairs','collision_policy_rejects_widened_or_changed_pair','finalized_alternate_requires_real_parent_and_page','request_scope_never_fetches_payload','owner_pid1_and_physical_drain_are_required','actual_attempt_bytes_spacing_and_retry_after'))

SELECTORS+=tuple('recovery_tests::'+n for n in ('recovered_capture_requires_distinct_collector_and_failed_old_exit','recovered_capture_rejects_missing_proof_flags_and_references','v2_manifests_bind_exact_new_actor_and_paths'))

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
    assert digest(stable(Path(tree)/OPERATOR/'native-basis.json',1<<20))==BASIS_SHA
    for path,sha in RECOVERY.items():assert digest(stable(Path(tree)/path,1<<20))==sha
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
              dict(phase='tests',argv=[str(out/'compare-tests'),'--test-threads=1'],required_passed=20,required_ignored=2,required_selectors=list(SELECTORS)),
              dict(phase='genuine-prior-tests',argv=[str(out/'compare-tests'),'--test-threads=1','--ignored','--exact','diagnostic_tests::genuine_accepted_comparisons_and_closure'],required_passed=1,required_ignored=0,required_selectors=['diagnostic_tests::genuine_accepted_comparisons_and_closure']),
              dict(phase='genuine-finality-metadata',argv=[str(out/'compare-tests'),'--test-threads=1','--ignored','--exact','finality_tests::genuine_diagnostic_and_candidate_metadata'],required_passed=1,required_ignored=0,required_selectors=['finality_tests::genuine_diagnostic_and_candidate_metadata']),
              dict(phase='source-compile',argv=prefix+[native,'--emit=link,dep-info','-o',str(out/'compare')])]
    build=dict(commands=commands,cwd=str(tree/PACKAGE),source=dict(path=native,sha256=SOURCE_SHA),
               pins=dict(path=str(tree/PACKAGE/'pins.json'),sha256=POLICY['pins.json']),**donor)
    return dict(build=build,**{e:dict(phase='compare',epoch=int(e),argv_prefix=[str(out/'compare'),e],output=str(KITS[e]/'output/finality.json')) for e in ('264','266')})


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
    basis=json.loads(stable(Path(tree)/OPERATOR/'native-basis.json',1<<20));scope=basis['epochs'][str(epoch)]
    assert packet['schema']=='foundation-264266-alternate-finality-proof-v2' and packet['epoch']==epoch and packet['basis_sha256']==BASIS_SHA
    assert packet['diagnostic']==scope['controls']['packet'] and packet['diagnostic_reproduced_exactly'] is True
    assert packet['classification']=='exact-truncated-slot-hash-collision'
    for k in ('source_qualified','correction_authorized','normalization_authorized','replay_admitted','publication_authorized','authenticated_gcs','car_payload_verified','original_index_mutated'):
        assert packet[k] is False
    assert packet['snapshot_or_archive_payload_bytes_read']==0
    scope_pins=pins(tree)['epochs'][str(epoch)];old=evidence(tree)['epochs'][str(epoch)]
    assert (packet['first'],packet['last'])==(scope_pins['first'],scope_pins['last'])
    assert packet['positions_rechecked']==packet['last']-packet['first']+1
    assert packet['original_comparison']==old['comparison'] and packet['original_disagreements']==old['expected_disagreements']
    assert [row['gap'] for row in packet['exclusions']]==[p['gap'] for p in scope['pairs']]
    for row,pair in zip(packet['exclusions'],scope['pairs'],strict=True):
        assert row==dict(gap=pair['gap'],alternate=pair['alternate'],cid=pair['cid'],hashes=pair['hashes'],bucket=pair['bucket'],truncated=pair['truncated'],row=pair['row'],original_raw=pair['raw'],cid_section=pair['section'],original_car_frame_verified=False)
    assert set(packet['independent_finality'])==({'264'} if epoch==264 else {'266a','266b'})


def alternate_module(tree,batch):
    path=Path(tree)/OPERATOR.parent/'epoch264266_alternate_recovery'/('original_alternate_headers.py' if batch=='264' else 'alternate_headers.py')
    basis=json.loads(stable(Path(tree)/OPERATOR/'native-basis.json',1<<20))
    assert digest(stable(path,1<<20))==basis['batches'][batch]['manifest']['actor_sha256']
    import runpy
    module=runpy.run_path(str(path));return module['select'].__globals__


def recovered_plan(tree,entry):
    import runpy
    basis=json.loads(stable(Path(tree)/OPERATOR/'native-basis.json',1<<20))['recovery264']
    root=Path(tree)/OPERATOR.parent/'epoch264266_alternate_recovery'
    assert digest(stable(root/'collector.py',1<<20))==basis['manifest']['actor_sha256']
    c=runpy.run_path(str(root/'collector.py'));o=runpy.run_path(str(root/'owner.py'))
    assert c['policy']()==basis['policy'] and c['release']()==basis['release_sha256']
    assert set(entry)=={'alternate','owner','collection','prior_owners'} and entry['prior_owners']==[]
    assert entry['alternate']==basis['policy']['references']['retrieval.json']
    assert entry['owner']['path']==basis['policy']['collector_owner']
    assert entry['collection']['path']==basis['policy']['kit']+'/output/collection.json'
    result=c['read'](entry['collection']);owner=c['read'](entry['owner'])
    checked=c['inspect']();assert all(result[k]==v for k,v in checked.items())
    assert owner['schema']=='foundation-264-alternate-collector-exit-v2' and owner['batch']=='264'
    assert owner['report']==entry['collection'] and owner['invocation_id']==result['invocation_id']
    assert owner['original_invocation']==basis['policy']['original_invocation']!=result['invocation_id']
    assert owner['collector_pid_drained'] is owner['cgroup_drained'] is True
    assert owner['original_capture_accepted'] is False and owner['original_capture_exit_code']==1
    assert owner['failed_capture']==result['failed_capture'] and owner['retrieval']==entry['alternate']
    assert owner['summary']==result['summary'] and owner['pid1_success']==owner['pid1_event']['__CURSOR']
    assert owner['namespace_drained']==dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
    launch=c['read'](owner['launch']);exited=c['read'](owner['exit'])
    assert exited['launch']==owner['launch']
    o['validate'](result,launch,exited,c['read'](result['admission']),c['read'](result['permit']),owner['pid1_event'],entry['collection'])
    return checked


def validate_plans(tree,plans):
    assert set(plans)<= {'264','266'}
    for epoch,plan in plans.items():
        assert plan['schema']=='foundation-264266-alternate-native-plan-v2' and plan['epoch']==int(epoch)
        assert set(plan['batches'])==({'264'} if epoch=='264' else {'266a','266b'})
        for batch,entry in plan['batches'].items():
            if batch=='264':
                recovered_plan(tree,entry);continue
            q=alternate_module(tree,batch);q['select'](batch);q['root_proof']()
            assert set(entry)=={'alternate','owner','prior_owners'}
            assert entry['alternate']['path']==str(q['ROOT']/'retrieval.json')
            assert entry['owner']['path']==str(q['BASE']/('queue-audit-20261210.vrXfEf6g/'+batch+'-alternate-finality-owner-dec13-v2/drain.json'))
            receipt=q['old_file'](entry['alternate'],1000);owner=q['old_file'](entry['owner'])
            checked=q['check'](q['release'](),receipt['invocation_id'],entry['alternate']['sha256'])
            assert owner['schema']=='foundation-264266-alternate-headers-exit-v2' and owner['batch']==batch
            assert owner['report']==entry['alternate'] and owner['invocation_id']==receipt['invocation_id']
            assert owner['summary']==checked['summary'] and owner['original_pid_drained'] is owner['cgroup_drained'] is True and owner['pid1_success'].startswith('s=')
            older=[iid for iid in receipt['invocation_order'] if iid!=receipt['invocation_id']]
            assert len(entry['prior_owners'])==len(older)
            for reference,iid in zip(entry['prior_owners'],older,strict=True):
                record=q['old_file'](reference)
                assert record['schema']=='foundation-264266-alternate-partial-exit-v1' and record['batch']==batch
                assert record['invocation_id']==iid and record['release_sha256']==q['release']()
                assert record['original_pid_drained'] is record['cgroup_drained'] is True and record['pid1_event'].startswith('s=')
    return plans


def plans(tree,reference):
    raw=stable(reference['path'],1<<20,uid=0,mode=0o400);assert digest(raw)==reference['sha256']
    return validate_plans(tree,json.loads(raw))


def readback(tree,output,epoch):
    assert output==KITS[str(epoch)]/'output'
    assert {p.name for p in output.iterdir()} in ({'finality.json'},{'finality.json','build.json'})
    path=output/'finality.json'
    raw=stable(path,32<<20,uid=0,mode=0o400)
    packet=json.loads(raw);require_packet(packet,epoch,tree)
    source=KITS[str(epoch)]/'sources.json';body=stable(source,1<<20,uid=0,mode=0o444);spec=json.loads(body)
    assert packet['plan_reference']==dict(path=str(source),sha256=digest(body))
    assert packet['plan']==spec['finality_plans'][str(epoch)]
    return dict(path=str(path),sha256=digest(raw))


def accepted_build(control,spec):
    assert control['mode']=='build' and control['unit']==UNITS['build']
    assert control['schema']=='foundation-264266-alternate-source-bounded-v2'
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
    assert control['normal_test_count']==20 and control['ignored_selected_count']==2
    for command,result in zip(control['commands'],control['command_results'],strict=True):
        assert command['phase']==result['phase'] and command['argv']==result['argv'] and result['exit_code']==0
        if 'required_passed' in command:require_tests(command,result['stdout'])
