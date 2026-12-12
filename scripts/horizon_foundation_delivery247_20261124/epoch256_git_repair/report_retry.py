"""Append to the pinned E256 report adapter. Only the caller supplies metadata."""
FAILED_IID = '65956c0ba37e47dfa167a0e83d3ebc34'
BOOT256 = '6d947943ee2d44eaa0b5bf86f46c9f1f'
RETRY_BUILD = '236aa4f287185563a5aa6edabde2c2b2ae2070d1'
RETRY_ROOT = V/'horizon256-git-identity-controls-v1004-dec12-v1-native'
RETRY_BIN = RETRY_ROOT/'output/horizon-native262-foundation-roster'
LEDGER = V/'horizon256-git-failure-retention-dec12-v1'
ARCHIVED = STATE.with_name(STATE.name+'-retained-failed-65956c0b')
FAILURE = pin('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/'
              '256-delivery-git-failure-65956c0b-v1003-dec12-v1/failed-drain.json',
              '5614e0c5e276daec210336cb9d0aa4c4f4511cba55822561900ad8dfa7b902b8')
PRIOR_CUT = pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1004/completion.json',
                '25805be2526f45136a919f22abdb7e4e2dc5997fdc2f257643698d27530c919c')
DONOR = pin(V/'horizon266-115161723-controls-production-v1003-dec12-v1-native/accepted-build.json',
            '44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63')
RETRY_FILES = {
    ADDED:'8f96b858ce68bd96204ad036862914b487197b2a7512c5a4a5b2a45ae2a47468',
    'scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/main.rs':
        '1ebba837e5f1c2a406290ff7767060c2325b58012b194fde9d722443c3b57870',
    'scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/paths.rs':
        '51ccfbd63a5a135a308f9f8f15eadb964a928b7add0ac266778e68cfcbd66767',
}
RETRY_TESTS = {'native262::foundation_roster::publication256::retry::tests::'+n for n in (
    'allows_only_new_service_identity','requires_working_reader_login','rejects_bad_socket_spellings',
    'binds_original_failure','rejects_partial_retry_proof','only_exact_retry_sources','rejects_lost_test_or_wrong_map')}
OLD_MEMBERS = {
    'admission.json':('ac9e03b5c4d64d80ab8fff97072e80604f3045a3b6ad996379c14458344d8612',73544655),
    'launch.json':('6bbed7cd1bf501775af0997fab52a865f3aa65b65e3bf5927e7570f8bbf9f365',73544663),
    'pipeline-claim.json':('39d84542f9bde0acd9fec1d0a616c9a674922be23c26a2640554025ace5311ab',73544664),
    'operation.log':('66134144b68debd9bde3e19e82bf32a71cdabc9df98787715a8b756e8375bde4',73544658),
}
OLD_REFS = {name:pin(STATE/name,h) for name,(h,_) in OLD_MEMBERS.items() if name.endswith('.json')}
OLD_CLAIM = OLD_REFS['pipeline-claim.json']
MOVED_REFS = {name:pin(ARCHIVED/name,r['sha256']) for name,r in OLD_REFS.items()}


def handoff_packet(previous, requested, bound):
    """A completed delivery can only advance. Replacement needs the exact old failure."""
    if previous['claim'] == requested['claim']:
        assert all(requested[k] == v for k,v in previous.items())
        return
    assert previous == {'claim':OLD_CLAIM}
    assert requested['claim'] == pin(STATE/'pipeline-claim.json',requested['claim']['sha256'])
    failed = bound(FAILURE)
    assert failed['pipeline_claim'] == OLD_CLAIM and failed['invocation_id'] == FAILED_IID
    assert failed['physically_drained'] is True and failed['delivery_completed'] is False
    assert digest(bound(requested['claim'])['invocation_id'],32) != FAILED_IID
    # The normal configuration loader runs checked() on every merged configuration.


def retry_build(auth, bound):
    assert auth['schema'] == 'foundation-epoch256-delivery-git-qualification-v1'
    assert auth['publication_authorized'] is False and auth['original_failure'] == FAILURE
    assert auth['roster_donor'] == DONOR and auth['private_revision'] == RETRY_BUILD
    assert auth['release']['path'] == str(RETRY_ROOT/'native-roster-release.json')
    assert auth['build']['path'] == str(RETRY_ROOT/'accepted-build.json')
    assert auth['actor'] == pin(RETRY_BIN,auth['actor']['sha256'])
    rel, build, donor = map(bound,(auth['release'],auth['build'],DONOR))
    assert rel['schema'] == 'foundation-private-verification-roster-release-v1'
    assert rel['producer_admitted'] is False and rel['publication_authorized'] is False
    assert rel['build'] == auth['build'] and rel['roster'] == build['artifact'] == auth['actor']
    assert rel['source_revision'] == build['source_revision'] == RETRY_BUILD
    assert build['pid1_success'] and build['tests_passed'] is True and build['publication_authorized'] is False
    assert donor['source_hashes'][ADDED] == SOURCE
    assert build['source_hashes'] == donor['source_hashes'] | RETRY_FILES
    assert build['per_depfile_source_hashes'] == {
        k:(v | RETRY_FILES if ADDED in v else v) for k,v in donor['per_depfile_source_hashes'].items()}
    tests = build['additional_exact_tests']
    assert set(tests) == set(donor['additional_exact_tests']) | RETRY_TESTS
    for name,text in tests.items():
        assert 'test '+name+' ... ok' in text.splitlines() and '1 passed; 0 failed' in text


def retry_history(auth, bound):
    retained = auth['retained']
    assert retained['path'] == str(LEDGER/'retained.json')
    r, failed = bound(retained), bound(FAILURE)
    assert r['schema'] == 'foundation-epoch256-git-failure-retention-v1'
    assert r['launch_issued'] is False and r['publication_authorized'] is False
    assert r['intent']['path'] == str(LEDGER/'intent.json')
    intent = bound(r['intent'])
    assert intent['prior_observation'] == PRIOR_CUT
    assert r['failure'] == intent['failure'] == FAILURE
    for k in ('actor','release'):
        assert r[k] == auth[k] == intent['qualification'][k]
    assert intent['owner'] == r['owner']
    assert intent['state'] == r['state'] and r['state']['device'] == 66305
    assert failed['pipeline_claim'] == OLD_CLAIM and failed['invocation_id'] == FAILED_IID
    assert failed['boot_id'] == BOOT256 and failed['physically_drained'] is True
    assert failed['delivery_completed'] is False and failed['delivery_receipts'] == []
    assert failed['identities_unchanged'] is True and failed['remote_pair'] == 'missing'
    assert failed['publication_authorized'] is False and failed['retirement_authorized'] is False
    owner = r['owner']
    assert all(failed['owner'][k] == v for k,v in owner.items())
    assert owner['ExecMainExitTimestampMonotonic'] == failed['owner']['ExecMainExitTimestampMonotonic']
    expect = dict(Id=UNIT,InvocationID=FAILED_IID,ExecMainPID='3195117',ExecMainStatus='1',
                  ActiveState='failed',SubState='failed',Result='exit-code',NRestarts='0',
                  MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert all(owner[k]==v for k,v in expect.items())
    members = r['state']['members']
    assert members.keys() == OLD_MEMBERS.keys()
    for name,(h,ino) in OLD_MEMBERS.items():
        row = members[name]
        assert row['prior'] == pin(STATE/name,h) and row['retained'] == pin(ARCHIVED/name,h)
        identity = row['identity']
        mode = 0o600 if name=='operation.log' else 0o400
        assert len(identity)==10 and identity[:2]==[66305,ino] and identity[3:6]==[0,stat.S_IFREG|mode,1]
    # The original operational log stays private. Retention attests its hash and inode.
    original = {k:bound(ref) for k,ref in MOVED_REFS.items()}
    old = original['pipeline-claim.json']
    assert old['epoch']==256 and old['unit']==UNIT and old['invocation_id']==FAILED_IID
    assert old['evidence']==[OLD_REFS['admission.json'],OLD_REFS['launch.json']]
    assert original['launch.json']['admission']==old['evidence'][0]
    assert original['admission.json']['handoff']==failed['handoff']
    return old, [FAILURE,retained,r['intent'],*MOVED_REFS.values()]


def retry_checked(docs, bound):
    claim, launch, admission = (docs[k] for k in ('claim','launch','admission'))
    if claim['invocation_id']==FAILED_IID:
        assert docs['proofs'][0]==OLD_CLAIM and claim['evidence']==[OLD_REFS['admission.json'],OLD_REFS['launch.json']]
        return
    assert docs['proofs'][0]!=OLD_CLAIM
    assert all(ref not in OLD_REFS.values() for ref in claim['evidence'])
    q, auth = admission['qualification'], admission['reader_identity']
    assert q['release']['sha256']=='c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634'
    assert q['native']['sha256']=='c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf'
    assert q['fleet']['sha256']=='08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a'
    assert q['dispatcher']['sha256']=='abdd80a091dc2efc7f3b788d54f3e9e40d8aab0c2d3f5993bbdd19ffbce50efd'
    assert digest(q['published_head'],40) == auth['published_head']
    original = auth['original_qualification']
    assert re.fullmatch(str(V)+'/horizon262-foundation-roster-256-delivery256-check-[0-9]+-[0-9]+/qualification.json',original['path'])
    assert bound(original)==q
    retry_build(auth,bound)
    old, history = retry_history(auth,bound)
    preflight = launch['reader_preflight']
    assert preflight['path']==str(STATE/'identity/proof.json')
    trial = bound(preflight)
    assert trial['schema']=='foundation-epoch256-git-prestart-v1'
    assert trial['invocation_id']==claim['invocation_id'] and trial['service']==UNIT
    assert trial['admission']==claim['evidence'][0] and trial['boot_id']==BOOT256
    assert trial['actor']==auth['actor'] and trial['original_prestart']==q['dispatcher']
    assert trial['published_head']==q['published_head'] and trial['reader']==READER
    assert trial['reader_plan']==pin(PLAN,PLAN_SHA) and trial['scopes']==28
    assert trial['actual_fetch'] is True and trial['archive_bytes_read_by_probe']==0
    assert trial['git_uid']==trial['git_gid']==1000 and trial['publication_authorized'] is False
    agent = trial['agent']
    assert agent==auth['agent'] and agent['uid']==1000 and stat.S_ISSOCK(agent['mode']) and not agent['mode']&0o022
    assert all(type(agent[k]) is int and agent[k]>0 for k in ('device','inode','parent_inode','parent_device'))
    digest(agent['path_digest'])
    assert 0<=trial['measured_seconds']-admission['inventory_seconds']<=45
    assert 0<=launch['started_seconds']-trial['measured_seconds']<=30
    docs['failed_claim'] = old
    docs['proofs'].extend([*history,preflight,original,auth['release'],auth['build'],DONOR])


def retry_plan(plan, docs):
    """Modify only the new plan. All original documents remain immutable."""
    if 'failed_claim' not in docs:
        return
    rows = plan['pipeline_claims']
    old, new = docs['failed_claim'], docs['claim']
    idx, = [i for i,r in enumerate(rows) if r['unit']==UNIT or r['epoch']==256]
    evidence = plan['gates']['256']['evidence']
    if rows[idx]==new:
        assert all(p in evidence for p in [*MOVED_REFS.values(),*docs['proofs'][:3]])
        assert not any(p in evidence for p in OLD_REFS.values())
        return
    assert rows[idx]==old and old['invocation_id']==FAILED_IID
    for name,ref in OLD_REFS.items():
        assert [p for p in evidence if p['path']==ref['path']]==[ref]
        assert MOVED_REFS[name] not in evidence
    remap = {r['path']:MOVED_REFS[name] for name,r in OLD_REFS.items()}
    plan['gates']['256']['evidence'] = [remap.get(r['path'],r) for r in evidence]
    rows[idx] = new


def original_packet(err, requested_sha, bound, ref):
    """The wrapper checks historical references without replacing their original bytes."""
    current = pin(STATE/'pipeline-claim.json', requested_sha)
    assert ref(current['path']) == current
    assert err['pipeline_claim']==OLD_CLAIM
    assert err['admission']==OLD_REFS['admission.json'] and err['launch']==OLD_REFS['launch.json']
    old_refs = OLD_REFS if current==OLD_CLAIM else MOVED_REFS
    for r in old_refs.values():
        assert ref(r['path'])==r
    old = bound(old_refs['pipeline-claim.json'])
    assert old['invocation_id']==FAILED_IID and old['evidence']==[err['admission'],err['launch']]
    if current!=OLD_CLAIM:
        handoff_packet({'claim':OLD_CLAIM}, {'claim':current}, bound)
    return old_refs
