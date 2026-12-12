"""Pure metadata regressions; no host observations, payload scans or service work."""
import copy
import json
from pathlib import Path
import runpy
import stat
from types import SimpleNamespace
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'verify_private.py'))
P=runpy.run_path(str(HERE/'prepare_verification.py'))
I=runpy.run_path(str(HERE/'install_verification.py'))


def checkpoint(slot=98217355,cursor=112109474228):
    return dict(slot=slot,bank_hash='1'*32,accounts_hash='2'*32,last_blockhash='3'*32,capitalization=8,
        transaction_count=4,tick_height=11,slot_complete=True,write_count=0,next_write_version=cursor)


def terminal():
    return dict(schema='foundation-epoch227-checkpoint-98257605-terminal-v1',epoch=227,unit=A['PRODUCER'],
        invocation_id=A['INVOCATION'],launch=A['LAUNCH'],exit_status=0,producer_drained=True,guard_drained=True,
        terminal_checkpoint_verified=True,protective_stop=None,publication_authorized=False,
        terminal_accounts_hash=A['ACCOUNTS'],terminal_blockhash=A['LAST_HASH'],private_output=dict(path=str(A['ARCHIVE']),sha256='a'*64))


def manifest():
    start=checkpoint();end=checkpoint(A['LAST'],A['RAW_NEXT']+10)
    end.update(accounts_hash=A['ACCOUNTS'],last_blockhash=A['LAST_HASH'],write_count=9)
    return dict(epoch=227,output_slot_start=A['FIRST'],output_slot_count=A['POSITIONS'],archive_sha256='a'*64,
        worker_executable_sha256='b'*64,bootstrap_archive_sha256=None,
        runtime=dict(runtime_profile='solana-v1.6.25',runtime_admission='candidate',genesis_hash=A['GENESIS']),
        bootstrap=start,terminal=end,emitted_raw_write_versions=dict(start=A['RAW_FIRST'],end=end['next_write_version']))


class VerificationTests(unittest.TestCase):
    def test_combined_controls_require_the_exact_unit_and_matching_drain(self):
        check=P['combined_compiler']
        for kind in ('native','collector','fleet'):
            root='/var/lib/jetstreamer/horizon264-114149276-controls-dec12-v2-'+kind
            unit='qa-foundation-264-114149276-controls-dec12-v2-'+kind+'.service'
            def member(name):return dict(path=root+'/'+name,sha256='a'*64)
            reference=member('accepted-build.json');iid='1'*32
            launch=dict(admission=member('admission.json'))
            accepted=dict(launch=member('launch.json'),native_build=member('output/build.json'),pid1_success='cursor')
            drain=dict(unit=unit,launch=accepted['launch'],build=accepted['native_build'],invocation_id=iid,
                       physically_drained=True,pid1_success='cursor',publication_authorized=False)
            check(kind,reference,accepted,launch,iid,unit,drain)
            for field,value in [('unit','other.service'),('launch',member('other.json')),('build',member('other/build.json')),
                               ('invocation_id','2'*32),('physically_drained',False),('pid1_success','other'),('publication_authorized',True)]:
                with self.subTest(kind=kind,field=field),self.assertRaises(AssertionError):
                    check(kind,reference,accepted,launch,iid,unit,drain|{field:value})
            with self.assertRaises(AssertionError):check(kind,member('other/accepted-build.json'),accepted,launch,iid,unit,drain)
            with self.assertRaises(AssertionError):check('other',reference,accepted,launch,iid,unit,drain)
            with self.assertRaises(AssertionError):check(kind,reference,accepted,launch,iid,unit.replace('controls','build'),drain)

    def rejects(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):fn(*args)

    def test_terminal_requires_exact_actual_producer_success(self):
        good=terminal();A['validate_terminal'](good)
        mutations={'invocation_id':'1'*32,'exit_status':1,'producer_drained':False,'guard_drained':False,
            'terminal_checkpoint_verified':False,'protective_stop':{},'terminal_accounts_hash':'foreign',
            'terminal_blockhash':'foreign','publication_authorized':True,'unit':'foreign.service'}
        for key,value in mutations.items():
            bad=copy.deepcopy(good);bad[key]=value
            with self.subTest(key=key):self.rejects(A['validate_terminal'],bad)
        bad=copy.deepcopy(good);bad['launch']['sha256']='d'*64
        self.rejects(A['validate_terminal'],bad)

    def test_manifest_preserves_raw_cursor_and_all_ten_bootstrap_fields(self):
        good=manifest();profile={'worker':{'sha256':'b'*64}};prior={'bootstrap':copy.deepcopy(good['bootstrap'])}
        A['validate_manifest'](good,terminal(),profile,prior)
        for field in A['FIELDS']:
            bad=copy.deepcopy(good);bad['bootstrap'].pop(field)
            with self.subTest(missing=field):self.rejects(A['validate_manifest'],bad,terminal(),profile,prior)
            bad=copy.deepcopy(good);value=bad['bootstrap'][field]
            bad['bootstrap'][field]=False if isinstance(value,bool) else (value+1 if isinstance(value,int) else '4'*32)
            with self.subTest(drift=field):self.rejects(A['validate_manifest'],bad,terminal(),profile,prior)
        bad=copy.deepcopy(good);bad['emitted_raw_write_versions']['start']-=3158681
        self.rejects(A['validate_manifest'],bad,terminal(),profile,prior)
        bad=copy.deepcopy(good);bad['terminal']['next_write_version']-=3158681
        self.rejects(A['validate_manifest'],bad,terminal(),profile,prior)
        for field,value in [('output_slot_count',32214),('worker_executable_sha256','c'*64),('archive_sha256','d'*64)]:
            bad=copy.deepcopy(good);bad[field]=value
            self.rejects(A['validate_manifest'],bad,terminal(),profile,prior)

    def test_all_five_identity_fields_use_production_predicate(self):
        good=dict(device=1,inode=2,bytes=3,ctime_ns=4,mtime_ns=5)
        A['same_identity'](good,good)
        for field in good:
            bad=dict(good);bad[field]+=1
            self.rejects(A['same_identity'],bad,good)
            bad=dict(good);del bad[field]
            self.rejects(A['same_identity'],good,bad)

    def test_real_output_contract_keeps_manifest_0600(self):
        directory=SimpleNamespace(st_mode=stat.S_IFDIR|0o555,st_uid=0)
        archive=SimpleNamespace(st_mode=stat.S_IFREG|0o400,st_uid=0,st_nlink=1,st_size=900)
        meta=SimpleNamespace(st_mode=stat.S_IFREG|0o600,st_uid=1000,st_gid=1000,st_nlink=1)
        A['output_custody'](directory,archive,meta)
        for index,field,value in [(0,'st_mode',stat.S_IFDIR|0o755),(1,'st_uid',1000),(1,'st_nlink',2),
                (1,'st_mode',stat.S_IFREG|0o600),(1,'st_size',A['ARCHIVE_CAP']+1),(2,'st_mode',stat.S_IFREG|0o644),
                (2,'st_gid',0),(2,'st_uid',0),(2,'st_nlink',2)]:
            rows=copy.deepcopy([directory,archive,meta]);setattr(rows[index],field,value)
            self.rejects(A['output_custody'],*rows)

    def test_poh_requires_complete_counts_and_one_canonical_terminal(self):
        positions, blocks, skips = (A[key] for key in ("POSITIONS", "BLOCKS", "SKIPS"))
        end, digest = A["LAST"], A["LAST_HASH"]
        text = "\n".join([
            f"full PoH verify: epoch=227 slot_start={A['FIRST']} slot_count={positions} buckets=315 threads=2",
            f"  slots (blk+skipped): {positions:,}",
            f"  slot frames visited: {positions:,}",
            f"  blocks:              {blocks:,}",
            f"  skipped slots:       {skips:,}",
            f"  blockhash chain intact across all {blocks:,} blocks",
            f"  PoH recompute: {blocks:,} OK, 0 mismatched",
            f"  chain anchor:        slot={A['BOOTSTRAP']} blockhash={A['ANCHOR']}",
            "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
            f"CANONICAL TERMINAL OK: expected slot={end} blockhash={digest}, actual=Some(ChainPoint {{ slot: {end}, blockhash: {digest} }})",
        ])
        A["exact_poh"](text)
        for old, new in (
            (f"{positions:,}", f"{A['PRIOR_POSITIONS']:,}"), (f"{blocks:,}", f"{A['PRIOR_BLOCKS']:,}"),
            (f"{skips:,}", f"{A['PRIOR_SKIPS']:,}"), ("0 mismatched", "1 mismatched"),
            (A["ANCHOR"], "foreign"), ("from the anchor.", "internally."),
            ("across all", "across some"), ("threads=2", "threads=1"),
            (f"expected slot={end}", f"expected slot={end-1}"),
            (f"slot: {end}", f"slot: {end-1}"), (f"blockhash: {digest}", "blockhash: foreign"),
        ):
            with self.subTest(field=old):
                self.assertIn(old, text)
                self.rejects(A["exact_poh"], text.replace(old, new))
        for bad in (text + "\n" + text, text.split(", actual=")[0],
                    text + "\nCANONICAL TERMINAL FAIL: other", text + "\nRESULT: FAIL"):
            self.rejects(A["exact_poh"], bad)

    def test_pid1_requires_exact_recorded_boot_not_null_equality(self):
        row=dict(_PID='1',_UID='0',UNIT=A['phase']('poh')['unit'],INVOCATION_ID='a'*32,_BOOT_ID='b'*32,
            MESSAGE_ID=A['SUCCESS'],__CURSOR='recorded-cursor')
        args=(row['UNIT'],'a'*32,'b'*32)
        A['pid1_fields'](row,*args)
        for field,value in [('_PID','99'),('_UID','1000'),('UNIT','foreign'),('INVOCATION_ID',None),
                ('_BOOT_ID','c'*32),('MESSAGE_ID','39f53479d3a045ac8e11786248231fbf'),('__CURSOR','')]:
            bad=dict(row);bad[field]=value;self.rejects(A['pid1_fields'],bad,*args)
        self.rejects(A['pid1_fields'],row,row['UNIT'],'','')

    def test_scope_and_units_have_only_exit_ordered_handoffs(self):
        release=dict(accepted_controls={'native':dict(path='/native',sha256='a'*64)},reader=dict(path='/reader',sha256='b'*64),comparator=dict(path='/compare',sha256='c'*64))
        for name in ('poh','strict'):
            phase=A['phase'](name)
            scope=P['make_scope'](phase,'d'*64,dict(path='/release',sha256='e'*64),release,'f'*32)
            A['scope_fields'](scope,phase)
            for field,value in [('normalization_authorized',True),('producer_boot_id',''),('verifier_cpus',[12,13]),
                    ('controller_invocation','a'*32),('producer_launch',dict(path='/foreign',sha256='b'*64))]:
                bad=copy.deepcopy(scope);bad[field]=value;self.rejects(A['scope_fields'],bad,phase)
            units=P['render_units'](phase,'f'*64)
            self.assertTrue(all('PathChanged=' not in text for text in units.values()))
            self.assertTrue(all('AllowedCPUs=27\n' in text and 'MemorySwapMax=0' in text for text in units.values()))
            if name=='poh':self.assertIn('OnSuccess='+A['phase']('strict')['dispatch'],units[phase['collect']])
            else:self.assertNotIn('OnSuccess=',units[phase['collect']])
            self.rejects(P['render_units'],phase,'bad')

    def test_comparison_plan_requires_actual_complete_poh_drain(self):
        closed=dict(terminal=dict(path=str(A['TERMINAL']),sha256='a'*64),boot_id='b'*32)
        proof=dict(completion=dict(path=str(A['COMPLETION']),sha256='c'*64),drain=dict(path=str(A['POH']/'verified-drain.json'),sha256='d'*64))
        plan=A['comparison_plan'](closed,proof)
        self.assertEqual(plan['verification_drain_sha256'],'d'*64)
        self.assertEqual(plan['producer_invocation'],A['INVOCATION'])
        self.assertEqual(plan['launch_sha256'],A['LAUNCH']['sha256'])
        self.assertFalse(plan['publication_authorized'])
        self.rejects(A['comparison_plan'],closed,{'completion':proof['completion']})

    def test_deferred_fit_preserves_charge_and_only_exact_current_predecessor(self):
        owner=dict(Id=A['CONTROLLER'],ActiveState='active',Job='',InvocationID=A['CONTROLLER_IID'],MainPID='44',
            ControlGroup='/system.slice/'+A['CONTROLLER'],AllowedCPUs='27',MemoryMax=str(512<<20),MemorySwapMax='0')
        launch=dict(main_pid=33,process_start_ticks=55)
        saved=dict(owner={k:v for k,v in owner.items() if k not in ('Id','Job')},process_start_ticks=66)
        census=dict(active_diagnostic_227_registration=A['LAUNCH'],owners={A['PRODUCER']:dict(systemd=dict(InvocationID=A['INVOCATION'],MainPID='33',AllowedCPUs='16-19,28-31'),process_start_ticks=55)},
            capacity=dict(checkpoint_227_controller_memory_bytes=512<<20,required_hard_memory_bytes=999999999),checkpoint_227_controllers=[owner])
        got=I['controller_projection'](census,launch,saved,owner,66)
        self.assertEqual(got['capacity'],census['capacity']);self.assertNotIn(A['CONTROLLER'],census['owners'])
        def cpus(text):
            result=set()
            for part in text.split(','):
                a,_,b=part.partition('-');result.update(range(int(a),int(b or a)+1))
            return result
        I['deferred_cpu_policy'](got['owners'],{},cpus)
        for edit in ('wrong_iid','missing_charge','wrong_cpu','wrong_ticks','foreign_owner','smt_owner'):
            bad=copy.deepcopy(census);now=copy.deepcopy(owner);ticks=66
            if edit=='wrong_iid':now['InvocationID']='a'*32;bad['checkpoint_227_controllers']=[now]
            elif edit=='missing_charge':bad['capacity']['checkpoint_227_controller_memory_bytes']=0
            elif edit=='wrong_cpu':now['AllowedCPUs']='26';bad['checkpoint_227_controllers']=[now]
            elif edit=='wrong_ticks':ticks+=1
            else:
                got2=copy.deepcopy(got);got2['owners']['foreign.service']=dict(systemd=dict(AllowedCPUs='28' if edit=='foreign_owner' else '91',InvocationID='c'*32))
                self.rejects(I['deferred_cpu_policy'],got2['owners'],{},cpus);continue
            self.rejects(I['controller_projection'],bad,launch,saved,now,ticks)


if __name__=='__main__':unittest.main()
