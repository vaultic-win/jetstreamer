"""Inert recipe + exact V5b adapter. No build, lock, service, observation or staging operation."""
from pathlib import Path
import hashlib,json,re,runpy
HERE=Path(__file__).resolve().parent
PINS_SHA='1c7bddff59dbae296145ad8aa29cca420d468d4e3ed269e8a57758bfbc786236'
NATIVE=HERE.parents[2]/'tools/horizon257-source-profile/src/bin/epoch264266_pre_gcs_compact.rs'
SELECTORS=tuple('tests::'+n for n in ('xxhash_reference_vectors','compiled_pins','compact_present_and_absent','malformed_compact_rejected','raw_bounds_and_skip','exact_public_page','wrong_commitment_or_id_rejected','duplicate_unsorted_or_outside_slots_rejected'))

def sha(b):return hashlib.sha256(b).hexdigest()
def pins():
    raw=(HERE/'pins.json').read_bytes();assert sha(raw)==PINS_SHA;return json.loads(raw)
def document(ref):
    path=Path(ref['path']);assert path.is_absolute() and '..' not in path.parts and path.suffix=='.json'
    assert re.fullmatch('[0-9a-f]{64}',ref['sha256']) and path.stat().st_size<32<<20
    raw=path.read_bytes();assert sha(raw)==ref['sha256'];return json.loads(raw)
def modules(epoch):
    assert epoch in (264,266)
    return runpy.run_path(str(HERE/f'pricing{epoch}.py'))
def observed(epoch,completion,reader=document):
    return modules(epoch)['report'](completion,reader)
def recipe(epoch,completion,output,revision,reader=document):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    q=pins();row=q['epochs'][str(epoch)];context=observed(epoch,completion,reader)
    assert context['qualified']==q['current_controls']
    M=modules(epoch);assert M['RELEASE']==q['native_release']
    cfg=M['C'];out=Path(output)
    assert out==cfg['ROOT']/'output'
    donor=reader(q['donor_recipe']);old=donor['source']['path'];a=donor['commands'][0]['argv'];assert a.count(old)==1
    prefix=a[:a.index(old)];assert prefix[0]==donor['rustc']['path'] and '--edition=2024' in prefix
    test=str(out/'compare-tests');exe=str(out/'compare');result=str(out/'comparison.json')
    files=[HERE/'pins.json',HERE/'contract.py',HERE/'qualification.py',HERE/f'pricing{epoch}.py',NATIVE]
    refs=[row['capture'],row['closure'],row['raw'],row['compact']]
    for item in row['pages']+row['edges']:refs.extend((item['request'],item['response']))
    # These exact paths include index metadata only, never the huge CID->offset file or a snapshot.
    assert all('cid-to-offset' not in r['path'] and not r['path'].endswith(('.jet','.tar.zst')) for r in refs)
    commands=[dict(phase='test-compile',argv=prefix+[str(NATIVE),'--test','--emit=link,dep-info','-o',test]),
      dict(phase='tests',argv=[test,'--test-threads=1'],required_passed=8,required_selectors=list(SELECTORS)),
      dict(phase='compile',argv=prefix+[str(NATIVE),'--emit=link,dep-info','-o',exe]),
      dict(phase='actual-comparison',argv=[exe,str(epoch),result])]
    return dict(schema='foundation-264266-pre-gcs-qualification-recipe-v1',epoch=epoch,
      source_revision=revision,source_publication_still_required=True,accepted_observation=context,
      qualified_controls=q['current_controls'],native_release=q['native_release'],
      source_files={str(p):sha(p.read_bytes()) for p in files},
      donor_recipe=q['donor_recipe'],rustc=donor['rustc'],dependencies=donor['dependencies'],
      commands=commands,read_only_inputs=refs,result_path=result,
      proposed_resources=dict(cpus=cfg['CPUS'],excluded_siblings=row['excluded_siblings'],
        ram_bytes=cfg['RAM'],swap_bytes=0,private_tmpfs_bytes=cfg['WORK'],private_tmpfs_included=True,
        evidence_bytes=cfg['DISK'],seconds=cfg['LIMIT'],report_headroom_seconds=cfg['CUSTODY'],reserved=False),
      root_gate=dict(pricing_source=dict(path=str(HERE/f'pricing{epoch}.py'),sha256=sha((HERE/f'pricing{epoch}.py').read_bytes())),
        required_calls=['checked_controls(I)','report(completion,I.read)','fresh_census via accepted native release',
                        'live(I, unmodified_census, report, checked_controls_result)'],
        all_original_owners_and_26gib_held_ram_charged=True,run_under_existing_cycle_lock=True,
        source_and_artifact_seal_required=True,real_prestart_guard_and_pid1_permit_required=True),
      qualified=False,comparison_executed=False,source_qualified=False,authenticated_gcs=False,
      replay_admitted=False,publication_authorized=False,fit_issued=False)

def validate(plan,build,pid1,drain,result):
    """Pure matching of genuine parent-authenticated evidence; never issues acceptance."""
    assert plan['schema']=='foundation-264266-pre-gcs-qualification-recipe-v1'
    for k in ('commands','source_files','source_revision','donor_recipe','rustc','dependencies','accepted_observation','qualified_controls','native_release'):
        assert build[k]==plan[k],k
    q=build['results'];assert len(q)==4
    assert all(x['phase']==p['phase'] and x['argv']==p['argv'] and x['exit_code']==0 for x,p in zip(q,plan['commands'],strict=True))
    assert re.search(r'^test result: ok[.] 8 passed; 0 failed; 0 ignored;',q[1]['stdout'],re.M)
    for t in SELECTORS:assert len(re.findall(r'^test '+re.escape(t)+r' \.\.\. ok$',q[1]['stdout'],re.M))==1,t
    iid=build['invocation_id'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert pid1['_PID']=='1' and pid1['INVOCATION_ID']==iid and pid1['UNIT']==build['unit']
    assert pid1['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448' and pid1['__CURSOR'].startswith('s=')
    assert drain['Id']==build['unit'] and drain['InvocationID']==iid and drain['MainPID']==drain['ControlPID']=='0'
    assert drain['ControlGroup']==drain['Job']=='' and drain['ActiveState']=='inactive' and drain['Result']=='success' and drain['ExecMainStatus']=='0'
    assert set(build['depfiles'])=={'compare.d','compare-tests.d'}
    assert result['schema']=='foundation-264266-pre-gcs-compact-comparison-v1' and result['epoch']==plan['epoch'] and result['source_pins_sha256']==PINS_SHA
    row=pins()['epochs'][str(plan['epoch'])]
    for k in ('first','seam','last'):assert result[k]==row[k]
    assert result['capture']==row['capture'] and result['closed_predecessor']==row['closure']
    assert result['finalized_blocks']==row['new_blocks'] and result['snapshot_or_archive_payload_bytes_read']==0
    assert all(result[k] is False for k in ('authenticated_gcs','source_qualified','normalization_authorized','replay_admitted','publication_authorized','fresh_fit','live_custody_rechecked'))
    assert isinstance(result['disagreements'],list)
    return dict(evidence_matches=True,operational_receipt=False,source_qualified=False,correction_authorized=False)
