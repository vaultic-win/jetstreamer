"""Authenticate E212's original verifier, its retained controls and the E256 delivery overlay."""
from pathlib import Path
from types import SimpleNamespace
import copy
import hashlib
import json
import re
import runpy
import stat

if not __debug__:
    raise SystemExit('Assertions must be enabled')
HERE=Path(__file__).resolve().parent
PINS='3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553'
assert hashlib.sha256((HERE/'delivery_pair.py').read_bytes()).hexdigest()==PINS
Q=SimpleNamespace(**runpy.run_path(str(HERE/'delivery_pair.py')))
REPO,V,git=Q.REPO,Q.V,Q.git
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
SUFFIX='-delivery256-v1002-dec12-v1'
TAG='retained212_91677935'
BASE=Q.OLD
REV=Q.BUILD
FROZEN='f264915dcd1f4f45b648bce61fc8b7312be03d1e30d53175545d080b4ad3daa9'
WORKER='qa-foundation-212-91677935-retained-private-verification-v1.service'
PRODUCER='horizon-qualify-212-91677935-retained-disk-v1.service'
WATCHER='epoch212-91677935-retained-disk-terminal-v1.service'
def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(p,digest):
    return dict(path=str(p),sha256=digest)


def raw_doc(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()


def entry(p):
    p=Path(p)
    s=p.lstat()
    assert s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1 and p.resolve()==p
    assert stat.S_ISREG(s.st_mode) and 0<s.st_size<1<<20,p
    ref=pin(p,sha(p.read_bytes()))
    after=p.lstat()
    assert all(getattr(s,f)==getattr(after,f) for f in (
        'st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid'))
    return dict(ref=ref,device=s.st_dev,inode=s.st_ino,mode=stat.S_IMODE(s.st_mode),
                gid=s.st_gid,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)


def ref(p):
    return entry(p)['ref']


def bound(r):
    p=Path(r['path'])
    assert ref(p)==r,p
    raw=p.read_bytes()
    assert sha(raw)==r['sha256']
    return json.loads(raw)


def tip():
    rev=git('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[a-f0-9]{40}',rev)
    git('merge-base','--is-ancestor',Q.CURRENT,rev)
    return rev


def prior(epoch):
    assert epoch==212
    content=(HERE/'prior.json').read_bytes()
    assert sha(content)==FROZEN
    return json.loads(content)


def relocated(before,root):
    moved=entry(root/Path(before['ref']['path']).name)
    assert moved['ref']['sha256']==before['ref']['sha256'] and moved|dict(ref=before['ref'])==before
    return moved['ref']


def paths(epoch):
    model=prior(epoch)
    state=Path(model['package'])
    return (model,state,Path(model['runtime']),V/(state.name+'-retained'+SUFFIX),
            V/(state.name+'-staged'+SUFFIX),A/('unused-verifier-to'+SUFFIX)/str(epoch))


def preserved(model):
    for row in model['protected']+model['support']:
        assert entry(row['ref']['path'])==row
    return model['protected']



def accepted_pair(handoff_sha,*,historical=None):
    assert handoff_sha==Q.CHECK['sha256']
    revision=tip() if historical is None else historical
    assert re.fullmatch('[a-f0-9]{40}',revision)
    pair=Q.controls(revision)
    if historical is None:assert tip()==revision
    return pair


def routes(pair):
    """Recheck the accepted production consumers, private verifier and auxiliary owner route."""
    def source(name):
        return git('show',REV+':'+name).decode()
    for name in (Q.MODULE[:-3]+'/retained212_91677935.rs',
                 'jetstreamer-r2/src/fleet/focused_foundation.rs',
                 'tools/horizon266-overlap-compare/src/terminal/hourly_retained212.rs'):
        text=source(name)
        assert Q.PROFILE in text and Q.PREFLIGHT in text,name
    assert Q.PROFILE in source('tools/horizon266-overlap-compare/src/terminal/hourly212_91677935.rs')
    native=source(Q.MODULE)
    assert sha(native.encode())==Q.OVERLAY
    for item in (
        '["horizon-", "foundation-", "archive-", "jetstreamer-"]',
        'before.contains(publication256::UNIT)', 'publication256::active(n)',
        'let (hard, growth_memory) = recorded.values().try_fold(',
        'capacity::add(hard, cap)?', 'cap.checked_sub(*current)',
        '(publication256::UNIT, active_publication_256.as_ref())',
        'publication256::release_observation(n, rows)?',
        'publication256::reconcile_fleet(n, &mut admission_fleet, active_publication_256.as_ref())?',
        'recorded.insert(unit.to_owned(), (aux.owner.clone(), aux.memory, aux.ticks))',
        'publication256::EXCLUSIVE','replay296::verify_cpu_group(publication256::CPUS, &cores)?',
        'live::same_owner(owner, &after)?','*start_ticks == process_ticks(',
        'active_publication_256.as_ref().map_or(0, |_| publication256::EVIDENCE)',
        'capacity::add(delivery_256_disk, delivery_258_disk)?','"active_delivery_256_evidence_bytes"',
        '"systemd":owner,"memory_current_bytes":memory,"process_start_ticks":ticks'):
        assert item in native,item
    fields=re.search(r'const OWNER_FIELDS: &str = "([^"]+)";',native)[1].split(',')
    expected='Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax'
    assert set(expected.split(','))<=set(fields)
    publisher=source(Q.ACTOR)
    assert sha(publisher.encode())==Q.PUB
    for key in ('pipeline','reader','reader_build','preparation','reader_plan','uploader','uploader_build'):
        assert pair[key]['path'] in publisher and pair[key]['sha256'] in publisher,key
    for item in (Q.PUBLISHER,'const MEMORY: u64 = 32 << 30;', 'const CPUS: &str = "48-51";',
                 'const EXCLUSIVE: &str = "48-51,112-115";', 'const EVIDENCE: u64 = 1 << 30;',
                 'let _source = lock_source()?;', 'record["process_start_ticks"] == ticks',
                 'live::same_owner(&record["owner"], &owner)?;', 'publisher_sample(&rows[i], &peer.owner)?;',
                 'let proof = readback(&launch, &b)?;', 'publisher_gone(n)?;', 'rows.remove(i);'):
        assert item in publisher,item
    # The pipeline claim is an auxiliary delivery process. The fleet emits a
    # single exact owner and explicitly denies any ordinary replay credit.
    fleet_path='jetstreamer-r2/src/fleet.rs'
    fleet=source(fleet_path)
    assert bound(pair['controls']['fleet'])['source_hashes'][fleet_path]==sha(fleet.encode())
    for fragment in ('"upload-readback" => "horizon-upload-"','for claim in &plan.pipeline_claims {',
                     'let current = &before[&claim.unit];','"ordinary_replay_claim":false',
                     '"expected_invocation_id":claim.invocation_id','"phase":claim.phase,"unit":current',
                     'register_live_pipeline_stage(&mut live_pipeline_stages, claim)?'):
        assert fragment in fleet,fragment
    helpers=prior(212)['support']
    assembly=Path(helpers[3]['ref']['path']).read_text()
    assert 'OWNER = "'+expected+'"' in assembly and '"horizon-"' in assembly
    assert Q.PUBLISHER not in assembly and 'assert unit in known_support' in assembly
    assert 'assert before == current' in assembly
    assert 'assert owners[unit] == {key: row["systemd"][key] for key in owners[unit]}' in assembly
    return dict(publisher=Q.PUBLISHER,field_projection=expected,cpus=[48,49,50,51],siblings=[112,113,114,115],
                hard_ram=32<<30,receipt_disk=1<<30,roster_owned=True,unregistered_support_allowed=False)


def extent(claim,profile,watcher):
    assert (claim['epoch'],claim['bootstrap_slot'],claim['first_replay_slot'],claim['terminal_slot'],
            claim['target_slot'])==(212,91635541,91635542,91677935,91677935)
    assert (profile['first_slot'],profile['last_slot'],profile['expected_positions'],
            profile['expected_poh_blocks'])==(91635542,91677935,42394,37000)
    assert tuple(profile['new_'+k] for k in ('positions','blocks','skips'))==(6886,6000,886)
    overlap=profile['strict_overlap_required']
    assert tuple(overlap[k] for k in ('first','last','positions','blocks','skips','raw_write_start',
                                       'raw_write_end_exclusive'))==(91635542,91671049,35508,31000,4508,92024232604,92103290853)
    assert set(profile['checkpoint_obligations'])=={'91635541','91642648','91649763','91656907','91664048','91671049'}
    assert profile['expected_terminal_accounts_hash']=='3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe'
    assert profile['expected_terminal_blockhash']=='7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B'
    assert profile['node']['path']==claim['node_path'] and profile['worker']==claim['worker']
    assert profile['exclusive_cpus']==[20,21,22,23,24,25,84,85,86,87,88,89]
    assert profile['guard_cpu']==24 and profile['terminal_cpu']==25
    assert profile['producer_ram_bytes']==144<<30 and profile['terminal_ram_bytes']==2<<30
    assert watcher['watcher']['AllowedCPUs']=='25' and watcher['watcher']['MemoryMax']==str(2<<30)
    assert watcher['watcher']['MemorySwapMax']=='0' and watcher['watcher']['ActiveState']=='active'


def current_lane(epoch,pair,location=None):
    model,state,runtime,archive,_,_=paths(epoch)
    preserved(model)
    location=state if location is None else Path(location)
    observed={name:relocated(item,location) for name,item in model['members'].items()}
    original={name:item['ref'] for name,item in model['members'].items()}
    installed=bound(observed['installation.json'])
    scope=bound(observed['dispatch-scope.json'])
    release=bound(scope['roster_release'])
    assert scope['actor']==original['verify-private.py'] and scope['actor_revision']==BASE
    assert scope['actor_source']==Q.STANDALONE+'verify_private.py'
    assert installed['scope']==original['dispatch-scope.json'] and installed['actor']==scope['actor']
    assert installed['publication_authorized'] is installed['admission_issued'] is False
    assert installed['source_revision']==release['operator_revision']==BASE
    assert original['dispatch-scope.json']['sha256']=='d83e4c59e91ae7b83ea794d654dfc9dde0fdb3da268f20e72f5871f3993ab290'
    assert original['installation.json']['sha256']=='ba699af5cd17b648a9dc27734222d7e6f58978a843d810a5fd5e3e689bea36cf'
    assert scope['roster_release']['sha256']=='09327c736434858afed82438372e80d7ec9516bae2c15817788c1f6b56766bdb'
    assert scope['producer']==PRODUCER and scope['verifier_cpus']==[20,21]
    assert scope['verification_roster']==release['native_builds']['roster']==Q.ACCEPTED['native']
    assert scope['reader']==pair['reader'] and scope['publication_authorized'] is release['publication_authorized'] is False
    assert release['admission_issued'] is False and release['schema']=='foundation-epoch212-91677935-retained-dispatch-release-v1'
    handoff=bound(ref(runtime/'qualified-controls-handoff.json'))
    assert handoff['verification_seal']==original['deployment-seal-receipt.json']
    assert handoff['installation']==original['installation.json'] and handoff['scope']==original['dispatch-scope.json']
    assert handoff['release']==scope['roster_release'] and handoff['native_builds']==release['native_builds']
    assert handoff['check']['startup_scope_verified'] and not handoff['check']['worker_started']
    registration=ref(runtime/'cadence-registration.json')
    claim=bound(registration)
    watcher=bound(ref(runtime/'terminal-watcher.json'))
    assert watcher['registration']==registration and watcher['watcher']['InvocationID']==model['watcher_iid']
    assert watcher['private_verification_installed']==original['installation.json']
    assert watcher['watcher']['OnSuccess']==scope['handback_unit'] and watcher['unit']==WATCHER
    assert claim['invocation_id']==model['producer_iid'] and claim['launched'] is True
    assert claim['main_pid']==3102512 and claim['process_start_ticks']==21099190
    assert claim['unit']==scope['producer'] and claim['profile']==scope['guarded_replay_profile']==pin(runtime/'profile.json',Q.PROFILE)
    profile=bound(claim['profile'])
    assert profile['unit']==PRODUCER and profile['terminal_unit']==WATCHER
    assert watcher['publication_authorized'] is claim['canonical_epoch_publication_authorized'] is False
    assert release[TAG]['profile']==claim['profile'] and release[TAG]['preflight']==pin(runtime/'preflight.json',Q.PREFLIGHT)
    assert release[TAG]['launcher']==ref(runtime/'launch.py') and release[TAG]['startup']==ref(runtime/'assets/disk_startup.py')
    assert bound(release[TAG]['preflight'])['profile']==claim['profile']
    extent(claim,profile,watcher)
    token=bound(claim['launch_token'])
    fit=bound(claim['guard_release_fit'])
    startup=bound(fit['startup_release'])
    assert fit['invocation_id']==token['invocation_id']==claim['invocation_id']
    assert startup['guard_plan']==claim['guard_plan']==token['guard_plan']==fit['guard_plan']==ref(runtime/'guard-plan.json')
    assert token['unit']==PRODUCER and token['admission']==claim['admission']==ref(runtime/'admission.json')
    assert startup['timer']['InvocationID']==token['guard_timer_invocation']
    assert startup['producer']['main_pid_start_ticks']==claim['process_start_ticks']
    assert startup['published_sample']['sha256']==startup['source_sample']['sha256']
    assert bound(startup['published_sample'])['producer_invocation_id']==claim['invocation_id']
    guard=bound(claim['active_guard'])
    assert guard['plan_sha256']==claim['guard_plan']['sha256'] and guard['producer_invocation_id']==model['producer_iid']
    assert guard['producer']['pid']==claim['main_pid'] and guard['trip_reason'] is None
    for role,key in [('native','roster'),('fleet','fleet')]:
        legacy=release['native_builds'][key]
        assert legacy==Q.ACCEPTED[role] and bound(legacy)['artifact']==release[key]
        for record in legacy,pair['controls'][role]:
            assert bound(record)['source_hashes'][scope['actor_source']]==scope['actor']['sha256']
    collector=release['native_builds']['collector']
    assert collector==Q.ACCEPTED['collector']==pair['controls']['collector']
    assert release[TAG]['collector']==pair['artifacts']['collector']==watcher['artifact']==bound(collector)['artifact']
    assert len(bound(collector)['source_hashes'])==123
    verifier=git('show',REV+':'+Q.HANDOFF)
    assert verifier==git('show',BASE+':'+Q.HANDOFF)
    for word in (scope['handback_unit'],scope['collection_unit'],WORKER,scope['actor_source'],state.name,runtime.name):
        assert word.encode() in verifier,word
    for rev in (BASE,REV,pair['checked_source']):
        assert sha(git('show',rev+':'+scope['actor_source']))==scope['actor']['sha256']
        for name in ('launch.py','prepare_verification.py','account_controller.py'):
            assert sha(git('show',rev+':'+Q.STANDALONE+name))==ref(runtime/name)['sha256']
    assert installed['units']=={u:original[u] for u in (scope['handback_unit'],scope['collection_unit'])}
    return dict(original=original,installed=installed,scope=scope,release=release,watcher=watcher,
                claim=claim,profile=profile,worker=WORKER,location=location,timer=startup['timer'],
                routes=routes(pair))



def candidate(epoch,pair,old):
    model,state,runtime,archive,_,_=paths(epoch)
    prev=old['scope']['roster_release']
    release=copy.deepcopy(old['release'])
    release.update(roster=pair['artifacts']['native'],fleet=pair['artifacts']['fleet'],
                   verification_donor_predecessor=prev)
    release['native_builds'].update(roster=pair['controls']['native'],fleet=pair['controls']['fleet'])
    release.update(verification_roster_revision=REV,verification_roster_qualification=pair['handoff'],
                   verification_roster_release=pair['native_release'])
    digest=sha(raw_doc(release))
    target=runtime/f'dispatch-release-{digest}.json'
    scope=old['scope']|dict(verification_roster=pair['controls']['native'],roster_release=pin(target,digest))
    scope_ref=pin(state/'dispatch-scope.json',sha(raw_doc(scope)))
    dis=scope['handback_unit']
    old_sha=old['original']['dispatch-scope.json']['sha256'].encode()
    body=(old['location']/dis).read_bytes()
    assert body.count(old_sha)==1 and body.endswith(b'dispatch '+old_sha+b'\n')
    updated=body.replace(old_sha,scope_ref['sha256'].encode())
    units=old['installed']['units']|{dis:pin(state/dis,sha(updated))}
    # A historical quote cannot authorize a new verifier admission.
    ins=dict(actor=scope['actor'],scope=scope_ref,verification_release=scope['roster_release'],
             units=units,source_revision=REV,donor_transition=True,publication_authorized=False,
             admission_issued=False,verifier_admitted=False,verifier_requires_fresh_postclosure_fit=True,
             producer_release_unchanged=True,watcher=ref(runtime/'terminal-watcher.json'),
             prior_installation=pin(archive/'installation.json',old['original']['installation.json']['sha256']))
    ins.update(automatic_full_poh_installed=True,strict_overlap_required=True,
               qualification=pair['handoff'],producer_release=prev)
    generation=dict(scope=scope,release=release,installation=ins,dispatch=updated.decode())
    validate_candidate(epoch,pair,old,generation)
    return generation


def validate_candidate(epoch,pair,old,new):
    model,state,runtime,archive,_,_=paths(epoch)
    assert set(new)=={'scope','release','installation','dispatch'}
    scope,release,install=(new[k] for k in ('scope','release','installation'))
    oldscope=old['scope']
    assert scope==oldscope|dict(roster_release=scope['roster_release'],verification_roster=pair['controls']['native'])
    assert set(scope)==set(oldscope)
    digest=sha(raw_doc(release))
    assert scope['roster_release']==pin(runtime/f'dispatch-release-{digest}.json',digest)
    previous=oldscope['roster_release']
    assert release==old['release']|dict(
        roster=pair['artifacts']['native'],fleet=pair['artifacts']['fleet'],verification_donor_predecessor=previous,
        native_builds=dict(roster=pair['controls']['native'],fleet=pair['controls']['fleet'],
                           collector=old['release']['native_builds']['collector']),
        verification_roster_revision=REV,verification_roster_qualification=pair['handoff'],
        verification_roster_release=pair['native_release'])
    assert install['scope']==pin(state/'dispatch-scope.json',sha(raw_doc(scope)))
    assert install['verification_release']==scope['roster_release'] and install['actor']==oldscope['actor']
    assert install['verifier_requires_fresh_postclosure_fit'] and install['producer_release_unchanged']
    assert install['admission_issued'] is install['publication_authorized'] is install['verifier_admitted'] is False
    assert install['prior_installation']==pin(archive/'installation.json',old['original']['installation.json']['sha256'])
    dis=scope['handback_unit']
    assert install['units']==old['installed']['units']|{dis:pin(state/dis,sha(new['dispatch'].encode()))}
    assert new['dispatch'].replace(install['scope']['sha256'],old['original']['dispatch-scope.json']['sha256'])==(old['location']/dis).read_text()
    assert new['dispatch'].count(install['scope']['sha256'])==1
    assert install['source_revision']==REV and install['donor_transition'] is True
    assert install['watcher']==ref(runtime/'terminal-watcher.json')
    common={'actor','scope','verification_release','units','source_revision','donor_transition',
            'publication_authorized','admission_issued','verifier_admitted','verifier_requires_fresh_postclosure_fit',
            'producer_release_unchanged','watcher','prior_installation'}
    assert set(install)==common|{'automatic_full_poh_installed','strict_overlap_required','qualification','producer_release'}
    assert install['automatic_full_poh_installed'] is install['strict_overlap_required'] is True
    assert install['qualification']==pair['handoff'] and install['producer_release']==previous


def members(epoch,old,generation):
    """The installation, scope and dispatch unit form the only three changes."""
    scope=generation['scope']
    unchanged=['verify-private.py',scope['collection_unit']]
    payload={name:(old['location']/name).read_bytes() for name in unchanged}
    assert all(sha(data)==old['original'][name]['sha256'] for name,data in payload.items())
    payload['dispatch-scope.json']=raw_doc(scope)
    payload['installation.json']=raw_doc(generation['installation'])
    payload[scope['handback_unit']]=generation['dispatch'].encode()
    return payload
