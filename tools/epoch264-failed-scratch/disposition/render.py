"""Generate the distinct, bounded single-shard writer from the accepted check-only kit."""
from pathlib import Path
import ast
import hashlib
import runpy

HERE=Path(__file__).resolve().parent
def one(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)
def prefix(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
P=dict(one=one,prefix=prefix)
D=runpy.run_path(str(HERE/'decision.py'));OLD=D['CHECK_KIT']
C=runpy.run_path(str(OLD/'common.py'))
KIT=Path('/var/lib/jetstreamer/horizon264-114149276-original-shard-disposition-dec12-v2')
TESTS=('transaction::tests::interrupted_move_reuses_same_parked_inode_without_accepting_an_absence',
       'transaction::tests::substituted_contents_or_dual_membership_stays_intact',
       'transaction::tests::beneath_rejects_symlink_and_parent_traversal','transaction::disposable_batch_recovery',
       'sandbox::tests::writable_scope_requires_the_single_canonical_ext4_mount_and_readonly_parent',
       'transaction::private_parking_resume_binds_identity_and_without_intent_rejects_absence')
TESTS += ('sandbox::tests::unpacked_scope_refused_before_any_open','disposition_tests::move_identity_changes_only_ctime')
one=P['one']
def section(s,a,b,replacement):
    return one(s,s[s.index(a):s.index(b,s.index(a))],replacement)
def render():
    check=D['previous'](C);m=C['bound'](check['manifest'])
    assert check['manifest']['sha256']=='c3dd3cc2631fdf38952e94f9333d965b5265571c308c0980039fd25d78c8e1d6'
    out={}
    for n,h in m['member_hashes'].items():
        p=OLD/n;assert C['sha'](p)==h
        s=p.read_text()
        if n!='authority.py':
            s=s.replace(OLD.name,KIT.name).replace('epoch264-shard-ledger-check','epoch264-shard-disposition').replace('epoch264_shard_ledger_check','epoch264_shard_disposition')
        out[n]=s
    raw=(HERE.parents[1]/'epoch230-failed-scratch/src/retire.rs').read_text()
    assert hashlib.sha256(raw.encode()).hexdigest()=='84f6b6f82be11fbcc84d6400a3c39930af630ca7acb080b54b2953aeadc84caa'
    txn=raw[:raw.index('pub(super) fn check(')]+P['prefix'](raw,'fn exists(','fn quarantine(')+P['prefix'](raw,'fn move_one(','fn original_inventory(')+P['prefix'](raw,"type Pair<'a>",'pub(super) fn apply(')
    txn=txn.replace('foundation-230','foundation-264').replace('epoch230','epoch264').replace('99689371','114149276')
    txn=one(txn,'    fn new(i: usize) -> Result<Self> {','    fn new(i: usize) -> Result<Self> {\n        ensure!(i < 4, \"numeric transaction store only\");')
    out['transaction.rs']=txn+(HERE/'transaction.rs').read_text()+raw[raw.index('#[cfg(test)]\nmod tests'):].replace('foundation-230','foundation-264')+(HERE/'fixture.rs').read_text()
    out['sandbox.rs']=(HERE/'sandbox.rs').read_text()
    out['decision.py']=(HERE/'decision.py').read_text()
    current_names=('current_controls.py','current_joint.py','current_capacity.py','current_delivery253.py','current_post253.py')
    for name in current_names:out[name]=(HERE/name).read_text()
    main=one(out['main.rs'],'mod checked;', 'mod checked;\nmod transaction;\nmod sandbox;')
    main=one(main,'const STATE: &str =', 'const OUT: &str = \"/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1\";\nconst STATE: &str =')
    main=one(main,'    fn regular(&self) -> bool {', '    fn after_move(&self, previous: &Self) -> bool {\n        let mut expected=previous.clone(); expected.ctime=self.ctime; self==&expected\n    }\n    fn regular(&self) -> bool {')
    main=one(main,'fn target(i: usize) -> Result<(File, File, File)> {','fn target(i: usize) -> Result<(File, File, File)> {\n    ensure!(i < 4, \"numeric target only\");')
    main+=(HERE/'identity_tests.rs').read_text()
    out['main.rs']=one(main,'let dir = beneath(&work, Path::new(rel), libc::O_DIRECTORY, true)?;','let dir = sandbox::exact_target(&work,rel,i)?;')
    scan=out['scan.rs']
    scan=one(scan,'== "qa-foundation-264-114149276-original-shard-ledger-check-dec12-v8.service"','== sandbox::unit()?')
    scan=one(scan,'    fn verify(&self, b: &str) -> Result<()> {','''    #[cfg(test)]
    fn verify(&self,b:&str)->Result<()> { self.verify_namespace(0,b) }
    fn verify_namespace(&self,ns:u64,b:&str)->Result<()> {''')
    scan=one(scan,'        for (dev, src, dst) in mount_rows(b)? {','''        for (dev, src, dst) in mount_rows(b)? {
            if sandbox::mount_exception(ns,b,&self.target,&src,&dst,&dev,&self.fs_target){ continue; }''')
    scan=one(scan,'        self.seen_ns.insert(ns);','        sandbox::task(ns,p)?;\n        self.seen_ns.insert(ns);')
    scan=one(scan,'a.verify(text)?;', 'a.verify_namespace(ns,text)?;')
    scan=one(scan,'    let mut count = 0;', '    let (own_path,own_sha)=sandbox::fragment()?;ensure!(allow.insert(own_path,own_sha).is_none(),"fragment conflict");\n    let mut count = 0;')
    out['scan.rs']=scan
    drv=out['driver.rs'];drv=section(drv,'pub(super) fn main() -> Result<()> {','#[cfg(test)]\nmod tests', (HERE/'entry.rs').read_text()+'\n')
    drv=one(drv,'ad["phase"] == "check"','ad["phase"] == plan["phase"]')
    out['driver.rs']=one(drv,'ad["unit"] == "qa-foundation-264-114149276-original-shard-ledger-check-dec12-v8.service"','ad["unit"] == sandbox::unit()?')
    co=out['common.py'].replace("foundation-264-original-checked-shards-build-v1","foundation-264-original-shard-disposition-build-v1")
    co=one(co,'PHASES = ("build","check")',f"""TESTS += {TESTS!r}
SOURCES += ("sandbox.rs","transaction.rs")
CONTROLS += ("decision.py","current_controls.py","current_joint.py","current_capacity.py","current_delivery253.py","current_post253.py")
def valid_phase(phase):return phase=="build" or bool(re.fullmatch(r"apply-[0-3]-[0-9a-f]{{16}}",phase))
""")
    co=one(co,"assert phase in PHASES","assert valid_phase(phase)")
    co=one(co,"original-shard-ledger-'+phase+'-dec12-v8.service","original-shard-disposition-'+phase+'-dec12-v2.service")
    co=one(co,"if t in ('evidence::genuine_failed_evidence',","if t in ('transaction::disposable_batch_recovery','evidence::genuine_failed_evidence',")
    out['common.py']=co
    ad=out['admit.py'].replace("choices=C['PHASES']","type=str").replace("phase=='check'","phase!='build'").replace('--check-authorities','--owner-decision').replace('check_authorities','owner_decision')
    ad=one(ad,"review.update(C['runpy'].run_path(str(kit/'authority.py'))['verify'](C,row(a.owner_decision),review))","review.update(C['runpy'].run_path(str(kit/'decision.py'))['validate'](C,phase,row(a.owner_decision),review,row(a.report)))\n        review['schema']='foundation-264-original-shard-disposition-plan-v1'")
    assert 'duration=240' in ad
    ad=one(ad,"options[options.index(writable)]=writable+' '+", "target=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1/scratch/.historical-runtime/jetstreamer-historical-parent-fBrgWG/jetstreamer-historical-v1.7.15-O6Zqm7/accounts-state')/str(review['shard'])\n            options[options.index(writable)]=writable+' '+str(target)+' '+")
    ad=ad.replace('CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_SYS_PTRACE')
    ad=one(ad,"launch=C['write'](folder/'launch.json',dict(admission=", """fragment=None
        if phase!='build':
            path=Path('/run/systemd/transient')/unit
            assert C['props'](unit,['FragmentPath','Transient','DropInPaths'])==dict(FragmentPath=str(path),Transient='yes',DropInPaths='')
            fragment=C['ref'](path)
        launch=C['write'](folder/'launch.json',dict(service_fragment=fragment,admission=""")
    out['admit.py']=ad.replace('check-plan.json','apply-plan.json').replace("str(kit/'delivery.py')","str(kit/'current_controls.py')")
    inp=out['inputs.py'].replace("phase=='check'","phase!='build'").replace("((1<<19) if","(((1<<19)|(1<<1)) if")
    out['inputs.py']=one(inp,"phase in ('build','check')","(phase=='build' or re.fullmatch(r'apply-[0-3]-[0-9a-f]{16}',phase))")
    ac=one(out['actor.py'],"phase in C['PHASES']","C['valid_phase'](phase)").replace("'check',plan['path']","'apply',plan['path']").replace('check-plan.json','apply-plan.json')
    ac=one(ac,"        row=capture([str(artifact),'apply'", "        env['INVOCATION_ID']=iid\n        row=capture([str(artifact),'apply'")
    ac=one(ac,'        evidence.update(checked_evidence=data,','''        assert data['shard']==C['bound'](plan)['shard'] and data['unit']==unit
        evidence.update(disposition_authorized=True,bytes_retired=data['transaction']['this_attempt_unlinked_leaf_allocated_bytes'],
                        transaction_result=data,''')
    out['actor.py']=ac
    f=out['finish.py'].replace("((1<<19) if phase=='check'","(((1<<19)|(1<<1)) if phase!='build'").replace("if phase=='check'","if phase!='build'")
    f=one(f," and result['bytes_retired']==0 and result['disposition_authorized'] is False"," and result['disposition_authorized']==(phase!='build')")
    f=section(f,"        plan=launch['check_plan'];","    for n,(row,cmd)",'''        plan=launch['check_plan'];assert plan==result['check_plan']==C['ref'](d/'apply-plan.json')
        commands=[[b['artifact']['path'],'apply',plan['path'],plan['sha256']]]
        data=json.loads((out/'00.stdout').read_bytes())
        assert data==result['transaction_result'] and data['schema']=='foundation-264-original-shard-disposition-result-v1'
        scope=C['bound'](plan);i=scope['shard'];txn=data['transaction'];done=txn['complete']
        dec=runpy.run_path(str(kit/'decision.py'));checked=dec['previous'](C)['checked_evidence']['checked_ledgers'][str(i)]
        assert data['plan']==plan and data['unit']==name and data['boot_id']==boot and data['owner_decision']==scope['owner_decision']
        assert data['checked_acceptance']==dec['CHECK'] and data['retained_input_bytes_rehashed']==26961723602
        for key in ('preflight','post_park'):assert txn[key]['scanned_groups']>0
        original=runpy.run_path(str(kit/'authority.py'))
        assert done==C['bound'](C['ref'](original['OUT']/f'scope-{i}-complete.json'))
        assert done['iid']==original['IID']==data['failed_invocation'] and done['scope']==checked['scope']==data['scope']
        assert done['files']==checked['candidate_files'] and done['ledger']==checked['ledger']['sha256']
        assert result['bytes_retired']==txn['this_attempt_unlinked_leaf_allocated_bytes']
        assert 0<=result['bytes_retired']<=done['retired_leaf_allocated_bytes']==checked['leaf_allocated_bytes']
        assert not txn['prior_completion'] or result['bytes_retired']==0
        assert data['publication_authorized'] is done['publication_authorized'] is False
''')
    f=one(f,"physical_drain=state,bytes_retired=0,","physical_drain=state,bytes_retired=result['bytes_retired'],")
    f=one(f,"disposition_authorized=False,publication_authorized=False)","disposition_authorized=result['disposition_authorized'],publication_authorized=False)")
    f=one(f,"accepted.update(checked_evidence=result['checked_evidence'],","accepted.update(transaction_result=data,disposition_identity=[done['iid'],done['scope'],done['ledger']],")
    f=one(f,"    if phase=='build':\n        commands=m['recipe']['commands']","    assert result['publication_authorized'] is False\n    if phase=='build':\n        assert result['bytes_retired']==0\n        commands=m['recipe']['commands']")
    out['finish.py']=f
    out['placement.py']=one(out['placement.py'],"delivery = runpy.run_path(str(C['KIT']/'delivery.py'))\n    return delivery['placement'](C,check,release_ref,report_ref)","current = runpy.run_path(str(C['KIT']/'current_controls.py'))\n    return current['selections'](C,release_ref,report_ref)")
    out['fit.py']=one(out['fit.py'],'assert release_ref == RELEASE and cpu == {18, 19}',"assert cpu == {18, 19}\n    # The selected release must already be authenticated by current_controls.\n    current=runpy.run_path(str(Path(__file__).resolve().parent/'current_controls.py'))\n    assert release_ref['path'].endswith('/native-roster-release.json')\n    assert release_ref == current['RELEASE5'] or release_ref['path']=='/var/lib/jetstreamer/horizon253-delivery-controls-v1017-dec12-v1-native/native-roster-release.json'")
    for n,s in out.items():
        if n.endswith('.py'):ast.parse(s)
    return m,out
