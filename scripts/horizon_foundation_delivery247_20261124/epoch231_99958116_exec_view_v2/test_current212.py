"""Exact approved control metadata and synthetic current-owner rejection tests."""
from pathlib import Path
import copy,runpy,unittest
HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/'operator_io.py'));X=runpy.run_path(str(HERE/'current212.py'))
C=dict(bound=I['read'],ref=I['ref'],sha=lambda p:I['ref'](p)['sha256'])

class Current212(unittest.TestCase):
    def test_actual_qualified_three_role_metadata(self):
        _,builds,union,release=X['actual_builds'](C)
        self.assertEqual(len(union),863)
        self.assertEqual(release['build'],X['ACCEPTANCES']['native'])
        self.assertEqual([len(builds[r]['source_hashes']) for r in ('native','collector','fleet')],[329,145,702])
        self.assertEqual([len(builds[r]['additional_exact_tests']) for r in ('native','collector','fleet')],[185,317,64])
    def test_actual_post_cut_lineage(self):
        r=X['lineage'](C)
        self.assertEqual(r['invocation_id'],X['IID'])
        self.assertFalse(C['bound'](X['HANDOFF'])['producer_admitted'])
        self.assertTrue(r['launched'])
    def test_missing_or_changed_compiler_closure_rejected(self):
        original=C['bound'](X['DRAINS']['native'])
        for key,value in [('physically_drained',False),('pid1_success','s=wrong'),('invocation_id','0'*32),('publication_authorized',True)]:
            def reader(ref):return dict(original,**{key:value}) if ref==X['DRAINS']['native'] else C['bound'](ref)
            with self.subTest(key=key),self.assertRaises(AssertionError):X['actual_builds'](dict(C,bound=reader))
    def test_new_212_owner_guard_watcher_are_all_charged(self):
        r=X['lineage'](C)
        def owner(name,cpus,ram,pid,iid):return dict(Id=name,AllowedCPUs=cpus,MemoryMax=str(ram<<30),MemorySwapMax='0',MainPID=str(pid),InvocationID=iid,ActiveState='active')
        producer=owner(X['UNIT'],'20-23',144,r['main_pid'],r['invocation_id']);watcher=owner(X['WATCHER'],'25',2,123,'a'*32)
        census=dict(owners={X['UNIT']:dict(systemd=producer,process_start_ticks=r['process_start_ticks']),X['WATCHER']:dict(systemd=watcher)},periodic_guards={'212':dict(unit=X['GUARD']+'.service',timer=X['GUARD']+'.timer',maximum_root_physical_bytes=160<<30,producer=copy.deepcopy(producer),executable=X['ref'](X['V']/'horizon229-98947168-scratch96-guard-v1/guard','12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'))},active_hourly_212_registration=X['REGISTRATION'],verification_handoffs={})
        X['live212'](census,r)
        changes=[(['owners',X['UNIT'],'systemd','InvocationID'],'b'*32),(['owners',X['UNIT'],'systemd','AllowedCPUs'],'20-25'),(['owners',X['UNIT'],'systemd','MemoryMax'],str(192<<30)),(['owners',X['UNIT'],'process_start_ticks'],1),(['owners',X['WATCHER'],'systemd','AllowedCPUs'],'27'),(['periodic_guards','212','maximum_root_physical_bytes'],0),(['periodic_guards','212','producer','InvocationID'],'c'*32),(['active_hourly_212_registration','sha256'],'f'*64)]
        for path,value in changes:
            doc=copy.deepcopy(census);dest=doc
            for key in path[:-1]:dest=dest[key]
            dest[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):X['live212'](doc,r)
        for where,key in [('owners',X['UNIT']),('owners',X['WATCHER']),('periodic_guards','212')]:
            doc=copy.deepcopy(census);del doc[where][key]
            with self.assertRaises(KeyError):X['live212'](doc,r)
    def test_historical_report_is_not_rewritten(self):
        text=(HERE/'current212.py').read_text()
        self.assertIn("predecessor=old['selections'](C,OLD_RELEASE,report_ref)",text)
        self.assertIn("old['fresh'](C,census,selection['predecessor'],fit)",text)
        self.assertIn("assert selections(C,selection['release'],selection['report'])==selection",text)
        self.assertNotIn("cfg['native_acceptance']=",text)
        self.assertIn("for rev in (RESTORED,tip):",text)

if __name__=='__main__':unittest.main()
