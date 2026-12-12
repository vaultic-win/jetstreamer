"""Bind historical E229 custody to new E266 admission without rewriting any earlier controls."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import hashlib
import re
import runpy

if not __debug__:
    raise SystemExit('Assertions required')

G = 1 << 30
HERE = Path(__file__).resolve().parent
ROOT = Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-parent-cpu-v1006-dec12')
BASE = '0116e18d201ddc70d2de00217a7fc558f0d75b60'
PREVIOUS = 'eece0db5a9e37f21f3a9ace51049432a004273ce'
PARENT = '108779e52cb5431fd73ebc32edea3ca6bd8c5d8a'
WORKER = 'ffe2287530c296d20b54636eb51386ebc1df1948'
SCRIPTS = 'scripts/horizon_foundation_delivery247_20261124/'
OLD = SCRIPTS+'epoch229_98989675_parent'
PREVIOUS_REL = OLD+'_to_266'
REL = PREVIOUS_REL+'_cpu'
PAIRS = {
    'cpu266.py': (SCRIPTS+'epoch212_91677935_to_266_cpu/cpu266.py',
                  'f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45'),
    'delivery_pair.py': (SCRIPTS+'epoch212_91677935_delivery_transition/delivery_pair.py',
                         '3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553'),
    'controls266.py': (SCRIPTS+'epoch212_91677935_to_266/controls266.py',
                       '0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723'),
}
CHANGED = {'launch.py','verify-drain.py','confirm.py','admission266.py'}
KEPT = {'qualification.py','bridge.json','retained_protocol.py','artifact_custody.py','common.py',
        'custody.py','build.py','parent-link.py','fit.py','recipe.json','worker-recipe.json',
        'parent-sources.json','source_watches.py'}
MEMBERS = KEPT | CHANGED | PAIRS.keys()


def source(name):
    assert name in MEMBERS
    if name in PAIRS:
        return PAIRS[name][0]
    return (REL if name in CHANGED else OLD)+'/'+name


def module(name, digest):
    path = ROOT/source(name) if HERE==ROOT/REL else HERE/name
    assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(path))


M = module('common.py','6852d212baefd90390273967c83bc3ac94361f1a623489c790ce2f485aaa9cf3')
Q = M['Q']
X,D,N = (SimpleNamespace(**module(name,digest)) for name,(_,digest) in PAIRS.items())
assert HERE in (ROOT/REL,M['CONTROL']) and M['REL']==OLD
assert Q['SOURCE']==M['REV']=='2c41352a89e42f26d0ee0a344e36763aa760de70'
assert Q['ACCEPTED']==D.ACCEPTED
COPY = N.pin(M['CUSTODY_REF'],'c29786a38f9892ea9a6f270a65742bd859bb355e2a574ce48e342d1b9c939bb6')
DRAIN = N.pin(M['WORKER_KIT']/'worker-drain.json','a561e4262d5cc350255b4c9460ffda8901d535aacfdc5b6e32ee2556f757d626')
WORKER_REPORT = N.pin(Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1003/completion.json',
                      '2422a99398189af5de52e3b72b148d0b511fc1cd4311c33d0dc0778cb3e153c8')
COPY_REPORT = N.pin(Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1004/completion.json',
                    '25805be2526f45136a919f22abdb7e4e2dc5997fdc2f257643698d27530c919c')
REFS = X.arguments('445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5',
                   'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f',
                   '97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3')
SELECTED = [REFS['release'],REFS['fleet']]
ACCEPTED = {role:REFS[role] for role in ('native','fleet')} | {'collector':D.ACCEPTED['collector']}


def selection(args):
    pair = M['selection'](args)
    assert pair==SELECTED, 'Use the exact E266 release and its accepted fleet together'
    return pair


def sources(tip,revision):
    """Check the unchanged copy operator and core separately from this later admission."""
    originals = M['sources'](tip,PARENT)
    assert originals==Q['bound'](COPY)['operator_sources'] and len(originals)==27
    M['ensure_checkout'](ROOT,revision)
    M['ensure_checkout'](Q['REPO'],WORKER)
    assert Q['git']('rev-parse',revision+'^').decode().strip()==BASE
    Q['git']('merge-base','--is-ancestor',revision,tip)
    Q['git']('merge-base','--is-ancestor',WORKER,tip)
    paths = sorted((ROOT/REL).iterdir())
    overlay = {str(p.relative_to(ROOT)):M['ref'](p)['sha256'] for p in paths}
    assert all(p.is_file() for p in paths)
    assert set(Q['git']('diff','--name-only',BASE,revision).decode().splitlines())==set(overlay)
    assert not Q['git']('diff','--diff-filter=a','--name-only',BASE,revision)
    worker = Q['bound'](Q['bound'](Q['bound'](DRAIN)['admission'])['binding'])
    assert worker['operator_revision']==WORKER and worker['worker_revision']==M['REV']
    assert len(worker['operator_sources'])==18
    Q['blobs'](WORKER,worker['operator_sources'])
    prior = originals | worker['operator_sources'] | dict(PAIRS.values())
    previous={str(p.relative_to(ROOT)):M['ref'](p)['sha256'] for p in (ROOT/PREVIOUS_REL).iterdir()}
    assert len(previous)==7 and all(p.is_file() for p in (ROOT/PREVIOUS_REL).iterdir())
    Q['git']('merge-base','--is-ancestor',PREVIOUS,BASE)
    Q['blobs'](PREVIOUS,previous)
    for name in ('prepare.py','launch.py','verify-drain.py','confirm.py'):
        assert overlay[REL+'/'+name]==previous[PREVIOUS_REL+'/'+name]
    prior.update(previous)
    Q['blobs'](BASE,prior)
    combined = prior | overlay
    for rev in (revision,tip):
        Q['blobs'](rev,combined)
    for path,digest in combined.items():
        assert M['ref'](ROOT/path)['sha256']==digest
    assert M['ref'](ROOT/OLD/'qualification.py')['sha256']==worker['operator_sources'][Q['REL']+'/qualification.py']
    return originals, combined


def recorded_worker(copy_record, worker):
    """Recover the admitted worker and its original report from immutable receipts."""
    d = Q['bound'](DRAIN)
    a = Q['bound'](d['admission'])
    static = Q['bound'](a['binding'])
    post = Q['bound'](d['postexit_fit'])
    assert static['operator_revision']==WORKER and static['worker_revision']==M['REV']
    assert static['controls']==a['controls'] and static['native_release']==D.RELEASE
    assert static['accepted_controls']==D.ACCEPTED
    assert a['report_completion']==WORKER_REPORT
    assert a['source_revision']==M['REV'] and a['published_revision']==static['checked_tip']==N.BASE
    assert a['selected_pair']==copy_record['selected_pair']==[D.NATIVE,D.FLEET]
    assert a['native_release']==copy_record['release']==D.NATIVE
    assert a['accepted_controls']==copy_record['qualified_controls']['accepted']
    assert a['qualified_controls'] | {'published_tip':N.CURRENT} == post['qualified_controls']==copy_record['qualified_controls']
    assert a['qualified_controls']['published_tip']==N.BASE
    assert copy_record['report']==COPY_REPORT
    assert copy_record['operator_revision']==PARENT
    assert worker==copy_record['worker_binding'] and worker['worker_drain']==DRAIN
    assert worker['worker']==d['worker'] and worker['worker_invocation']==d['invocation_id']
    assert worker['worker_receipt']==d['receipt'] and worker['worker_admission']==d['admission']
    assert worker['worker_launch']==d['launch']
    assert worker['worker_revision']==M['REV'] and worker['twenty_five_native_fixtures_passed'] is True
    assert len(worker['native_tests'])==25
    for item,receipt in ((a,WORKER_REPORT),(post,WORKER_REPORT),(copy_record,COPY_REPORT)):
        census=Q['bound'](item['native_census'])
        cap=Q['bound'](receipt)
        stamp=census['recorded_unix_seconds']
        assert census['completion']==receipt and census['observer']==cap['observer'] and census['fleet']==cap['fleet']
        M['clock'](Q['report'](receipt,a['accepted_controls'],stamp),0,stamp)
    return static


def controls(tip, selected, copy_record, worker, originals):
    """Check all nine build histories, with the original E212 collector preserved."""
    assert selected==SELECTED and copy_record==Q['bound'](COPY)
    assert originals==copy_record['operator_sources']
    recorded_worker(copy_record,worker)
    M['validate_credentials'](copy_record,worker,PARENT,originals)
    proof = X.controls(D,N,tip,REFS)
    assert proof['controls']==ACCEPTED and proof['native_release']==REFS['release']
    for kind,record in N.ACCEPTED.items():
        old = Q['build_proof'](kind,record,Q['physical_success'])
        assert old['artifact']==proof['ledger']['initial266_'+kind]['artifact']
        checked = Q['build_proof'](kind,REFS[kind],Q['physical_success'])
        assert checked['artifact']==proof['artifacts'][kind]
    result = dict(accepted=ACCEPTED,release=REFS['release'],published_tip=tip,source_revision=X.BUILD,
                  checked_prior_inputs=823,delivery_pair=True,retained_266=True,
                  qualification=proof,copy_release=D.NATIVE,original_custody=COPY)
    return result,Q['bound'](REFS['release'])


def historical(record,current,revision):
    """A later compatible tip may advance while a compiler or its readback runs."""
    then,now=record['published_tip'],current['published_tip']
    assert record==current | dict(published_tip=then,qualification=current['qualification'] | dict(checked_source=then))
    for start,end in ((revision,then),(then,now)):
        Q['git']('merge-base','--is-ancestor',start,end)
    if then!=now:
        assert X.controls(D,N,then,REFS)==record['qualification']
    return True


def report_fields(reference,completion,observer,fleet,now):
    deadline=Q['report_fields'](reference,completion,observer,fleet,ACCEPTED,now)
    version=int(Path(reference['path']).parent.name.rsplit('-v',1)[1])
    assert version>=1006
    stamp=lambda x:datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
    assert stamp(observer['recorded_at_utc'])>=stamp('2026-12-12T15:53:56Z')
    M['clock'](deadline,0,now)
    return deadline


def report(reference,now=None):
    c=Q['bound'](reference)
    obs=Q['bound'](c['observer'])
    if now is None:
        now=datetime.fromisoformat(obs['recorded_at_utc'].replace('Z','+00:00')).timestamp()
    return report_fields(reference,c,obs,Q['bound'](c['fleet']),now)


def check_fit(census,fit,completion,ram,disk):
    """Require an intact active E266 replay chain or its complete absence.

    The registered native census checks command lines, guard executable,
    mounts, artifact identity, process continuity and the six physical cores.
    Check those scoped identities again without reading a second host view.
    """
    owners=census['owners']
    active=N.PRODUCER in owners
    guard=census['periodic_guards'].get('266')
    registration=census.get('active_hourly_266_registration')
    assert (guard is not None)==(registration is not None)==active
    assert (N.WATCHER in owners)==active
    assert sum(row['unit']==N.GUARD for row in census['periodic_guards'].values())==int(active)
    if active:
        assert not set(owners).intersection(N.VERIFIERS)
        assert registration['path']==str(N.RUNTIME/'cadence-registration.json')
        assert re.fullmatch('[0-9a-f]{64}',registration['sha256']) and int(registration['sha256'],16)
        assert guard['unit']==N.GUARD and guard['timer']==N.GUARD.removesuffix('.service')+'.timer'
        assert re.fullmatch('[0-9a-f]{32}',guard['timer_invocation_id']) and int(guard['timer_invocation_id'],16)
        assert guard['executable']==Q['bound'](N.PROFILE)['guard']
        assert guard['maximum_root_physical_bytes']==160*G
        for name,cpus,limit in ((N.PRODUCER,'56-61',192*G),(N.WATCHER,'63',2*G)):
            record=owners[name]
            unit=record['systemd']
            assert unit['Id']==name and unit['AllowedCPUs']==cpus
            assert unit['MemoryMax']==str(limit) and unit['MemorySwapMax']=='0'
            assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+name
            assert int(unit['MainPID'])>1 and record['process_start_ticks']>0
            assert re.fullmatch('[0-9a-f]{32}',unit['InvocationID']) and int(unit['InvocationID'],16)
            if name==N.PRODUCER:
                for field in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
                    assert guard['producer'][field]==unit[field]
    return charges(census,fit,completion,ram,disk)


def charges(census,fit,completion,ram,disk):
    """Cross-check the native reservation and the exact shared fitter's charged roster."""
    c=Q['bound'](completion)
    assert census['completion']==completion and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    owners=census['owners']
    controllers=census['checkpoint_227_controllers']
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in controllers})
    assert (fit['registered_controller_227'] is not None)==bool(controllers)
    assert fit['guards']==sorted(g['unit'] for g in census['periodic_guards'].values())
    reserve=cap['combined_host_and_periodic_memory_reserve_bytes']
    hard=growth=reserve
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    assert cap.get('active_delivery_256_evidence_bytes',0)==(G if D.PUBLISHER in owners else 0)
    assert bool(census.get('active_delivery_256_launch'))==(D.PUBLISHER in owners)
    if N.PRODUCER in owners:
        assert census['periodic_guards']['266']['unit']==N.GUARD
    assert not set(fit['auxiliary']) & {D.PUBLISHER,N.PRODUCER,N.WATCHER,*N.VERIFIERS}
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras
    assert fit['cpus']==[0,1,2,3] and fit['siblings']==[64,65,66,67]
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit


def binding_fields(binding,selected):
    assert binding['selected_pair']==selected==SELECTED
    assert binding['release']==REFS['release'] and binding['qualified_controls']['accepted']==ACCEPTED
    assert binding['remote_tip_verified']==binding['qualified_controls']['published_tip']
    assert binding['released_custody']==COPY and binding['worker_drain']==DRAIN
    assert binding['operator_revision']==PARENT and binding['parent_revision']==M['REV']
    assert binding['operator_sources']==Q['bound'](COPY)['operator_sources']
    assert binding['worker_binding']==Q['bound'](COPY)['worker_binding']
    assert binding['copy_pid1_success_cursor']
    assert binding['maximum_seconds']==1200 and binding['postexit_allowance_seconds']==180
    assert set(binding['controls'])==MEMBERS
    for name,item in binding['controls'].items():
        assert item==N.pin(M['CONTROL']/name,binding['admission_sources'][source(name)])
        if name in KEPT:
            assert item['sha256']==binding['operator_sources'][source(name)]
    return True


def compiler_history(binding,admission,current):
    assert admission['admission_revision']==binding['admission_revision']
    assert admission['binding']==M['ref'](M['CONTROL']/'roster-binding.json')
    assert admission['released_custody']==COPY and admission['worker_drain']==DRAIN
    assert admission['selected_pair']==SELECTED and admission['roster_release']==REFS['release']
    historical(admission['qualified_controls'],current,binding['admission_revision'])
    completion=admission['report_completion']
    report(completion)
    disk=M['IMAGE_BYTES']-Q['bound'](COPY)['image']['allocated_bytes']+M['EVIDENCE']
    check_fit(Q['bound'](admission['census']),admission['fit'],completion,M['MEMORY'],disk)


def confirmed_history(binding,drain,post):
    """Only confirm an already closed, independently read back parent."""
    binding_fields(binding,SELECTED)
    tip=Q['origin']()
    assert sources(tip,binding['admission_revision'])==(binding['operator_sources'],binding['admission_sources'])
    custody,cursor=M['copied'](COPY)
    assert cursor==binding['copy_pid1_success_cursor']==drain['copy_pid1_success_cursor']
    assert drain['released_copy']==COPY and drain['admission']==Q['bound'](drain['launch'])['admission']
    current,_=controls(tip,SELECTED,custody,binding['worker_binding'],binding['operator_sources'])
    historical(binding['qualified_controls'],current,binding['admission_revision'])
    compiler_history(binding,Q['bound'](drain['admission']),current)
    historical(post['release'],current,binding['admission_revision'])
    report(post['report'])
    check_fit(Q['bound'](post['census']),post['fit'],post['report'],G,M['EVIDENCE'])
