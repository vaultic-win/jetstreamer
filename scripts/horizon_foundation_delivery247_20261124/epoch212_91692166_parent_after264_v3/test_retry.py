"""Offline checks for isolation, interrupted invocations and stale owner rejection."""
from pathlib import Path
import copy
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
FIRST=HERE.parent/'epoch212_91692166_parent'
M=runpy.run_path(str(HERE/'common.py'))
E=M['INCIDENT']
Q=runpy.run_path(str(HERE/'qualified_release.py'))
C=runpy.run_path(str(HERE/'contract.py'))
R=runpy.run_path(str(HERE/'launch.py'))
REJECT=(AssertionError,ValueError,KeyError,TypeError)


def metadata(r):
    p=Path(r['path'])
    assert p.suffix=='.json' and p.stat().st_size<=4<<20
    return M['bound'](r)


class Retry(unittest.TestCase):
    def test_genuine_first_attempt_and_no_success(self):
        proof=E['history'](metadata)
        self.assertEqual(proof['original_iid'],'f2e5d8235ae049518a26567d52c054e7')
        self.assertEqual(proof['replacement_iid'],'6df08ea80cb1423aaf282f593b5cd177')
        self.assertFalse(proof['compiler_success_claimed'])
        self.assertFalse(proof['failed_target_reused'])
        self.assertEqual(E['DONOR'],M['CACHE_DONOR'])
        original=metadata(E['INCIDENT'])['epochs']
        for key,(_,reference,unit) in Q['REPLAYS'].items():
            self.assertEqual((original[key]['registration'],original[key]['unit']),(reference,unit))

    def test_joins_reject_foreign_replacements_and_claims(self):
        saved={k:metadata(E[k]) for k in ('INCIDENT','GUARDS','ADMISSION','LAUNCH','CUSTODY')}
        def changed(reference,path,value):
            data=copy.deepcopy(saved[reference])
            obj=data
            for name in path[:-1]:obj=obj[name]
            obj[path[-1]]=value
            def reader(row):
                return data if row==E[reference] else metadata(row)
            with self.subTest(reference=reference,path=path), self.assertRaises(REJECT):
                E['history'](reader)
        for k,value in (('verification_accepted',True),('reclaimed_bytes',1),('boot_id','other'),
                        ('upgrade_command','systemctl restart'),('all_interrupted_drained',False)):
            changed('INCIDENT',[k],value)
        for label in E['REGISTRY']:
            for suffix,value in ((['original_iid'],'1'*32),(['replacement_iid'],'2'*32),
                     (['exit_properties','MainPID'],'7'),(['exit_properties','ExecMainStatus'],'0'),
                     (['original_stop',0,'_PID'],'2'),(['replacement_exit',0,'_BOOT_ID'],'3'*32),
                     (['physically_drained'],False),(['publication_authorized'],True)):
                changed('INCIDENT',['epochs',label,*suffix],value)
        for label in E['DISPATCHES']:
            changed('INCIDENT',['epochs',label,'timer_exit','ActiveState'],'active')
            changed('INCIDENT',['epochs',label,'guard_exit','ControlGroup'],'/system.slice/busy')
            changed('INCIDENT',['epochs',label,'dispatch','exit_properties','Result'],'success')
        for label in ('229','231'):
            changed('GUARDS',['guards',label,'producer','MainPID'],'3')
            changed('INCIDENT',['epochs',label,'watcher','replacement_iid'],'0'*32)
        changed('INCIDENT',['epochs','227','controller','exit_properties','MainPID'],'4')
        changed('LAUNCH',['owner','InvocationID'],E['REPLACEMENT'])
        changed('ADMISSION',['revision'],'a'*40)
        changed('ADMISSION',['target_image'],str(M['IMAGE']))
        changed('ADMISSION',['target_custody'],E['CUSTODY'])
        changed('CUSTODY',['image','inode'],111)
        changed('CUSTODY',['original_image','inode'],111)

    def test_replacement_paths_and_custody_isolated(self):
        original=runpy.run_path(str(FIRST/'common.py'))
        for k in ('SCOPE','VERIFY_SCOPE','UNIT','KIT','CONTROL','IMAGE','CUSTODY_REF','IMAGE_UUID'):
            self.assertNotEqual(M[k],original[k],k)
        for k in ('WORKER','CAPABILITY','PREFIX','CUSTODY','COMPILER_DONOR','CACHE_DONOR',
                  'SEED_IMAGE','SEED_UUID','LAST_PARENT','CPUS','EVIDENCE','MEMORY','MAXIMUM','CUSTODY_ALLOWANCE'):
            self.assertEqual(M[k],original[k],k)
        self.assertEqual(M['IMAGE'],E['NEXT_IMAGE'])
        self.assertEqual(M['CONTROL'],Q['PARENT'])
        self.assertEqual(M['CUSTODY_REF'],E['NEXT_IMAGE'].parent/'custody.json')
        for n in ('cache_writer.py','parent-link.py','retained_protocol.py','evidence.py','auxiliary.py',
                  'source_watches.py','cargo_readback.py','epoch-hashes.txt','custody.py','prepare-230.py'):
            self.assertEqual((HERE/n).read_bytes(),(FIRST/n).read_bytes(),n)
        old=json.loads((FIRST/'recipe-template.json').read_bytes())
        current=json.loads((HERE/'recipe-template.json').read_bytes())
        self.assertEqual(old,json.loads(json.dumps(current).replace(str(M['KIT']),str(E['OLD']))))
        self.assertTrue(C['recipe_fields'](current,True))
        with self.assertRaises(AssertionError):C['recipe_fields'](old,True)
        self.assertEqual(len(R['MEMBERS']),26)
        self.assertIn('incident.py',R['MEMBERS'])
        self.assertIn('epoch227.py',R['MEMBERS'])
        proof=E['history'](metadata)
        clone=dict(path=str(M['IMAGE']),device=66305,inode=800,filesystem_uuid=M['IMAGE_UUID'])
        E['independent'](clone,'8'*32,proof)
        for key,value in [('path',str(original['IMAGE'])),('path',str(original['SEED_IMAGE'])),
                          ('filesystem_uuid',original['IMAGE_UUID']),('filesystem_uuid',original['SEED_UUID']),
                          ('device',1),('inode',0),('inode',93884189),('inode',4084181)]:
            with self.subTest(field=key),self.assertRaises(REJECT):
                E['independent'](clone|{key:value},'8'*32,proof)
        for iid in (E['OLD_COPY_IID'],'0'*32,''):
            with self.assertRaises(REJECT):E['independent'](clone,iid,proof)

    def test_no_live_owner_credit(self):
        doc=dict(owners={},verification_handoffs={},periodic_guards={},checkpoint_227_controllers=[],
                 capacity=dict(active_delivery_253_evidence_bytes=0,checkpoint_227_controller_memory_bytes=0))
        E['census_absent'](doc)
        for name in E['INTERRUPTED']:
            for k,v in (('owners',{name:{}}),('verification_handoffs',{name:{}}),
                        ('periodic_guards',{'test':dict(unit=name)})):
                with self.subTest(unit=name,field=k),self.assertRaises(REJECT):
                    E['census_absent'](doc|{k:v})
        for k in ('active_diagnostic_227_registration','active_diagnostic_229_registration',
                  'active_hourly_231_registration','active_delivery_253_launch','checkpoint_227_controllers'):
            with self.subTest(field=k),self.assertRaises(REJECT):E['census_absent'](doc|{k:[1]})
        for k in doc['capacity']:
            with self.assertRaises(REJECT):E['census_absent'](doc|dict(capacity=doc['capacity']|{k:1}))

    def test_no_interrupted_pid_in_a_fresh_fit(self):
        incident=metadata(E['INCIDENT'])
        units=E['inactive_expected'](incident)
        rows={name:dict(Id=name,ActiveState='inactive',MainPID='0',ControlPID='0',
                      ControlGroup='',Job='',InvocationID=units.get(name,'')) for name in E['INTERRUPTED']}
        for name in units:
            if units[name]:rows[name]['ActiveState']='failed'
        def check(exists=lambda unit:False):
            E['no_interrupted_owners'](incident,lambda u,keys:{k:rows[u][k] for k in keys},exists)
        check()
        for name in E['INTERRUPTED']:
            for key,value in [('ActiveState','active'),('Job','1')]+([] if name.endswith('.timer')
                   else [('ControlGroup','/a'),('ControlPID','99'),('MainPID','1')]):
                old=rows[name][key]
                rows[name][key]=value
                with self.subTest(unit=name,field=key),self.assertRaises(AssertionError):check()
                rows[name][key]=old
            if name in units:
                rows[name]['InvocationID']='f'*32
                with self.assertRaises(AssertionError):check()
                rows[name]['InvocationID']=units[name]
            if name.endswith('.service'):
                with self.assertRaises(AssertionError):check(lambda unit:unit==name)
        check()

    def test_pre_incident_cut_and_fake_post_cut_rejected(self):
        old=metadata(E['CUT'])
        with self.assertRaises(REJECT):E['report_incident'](old,metadata)
        observer=dict(path='/synthetic/obs.json',sha256='b'*64)
        fleet=dict(path='/synthetic/fleet.json',sha256='c'*64)
        configuration=dict(path='/synthetic/config.json',sha256='a'*64)
        new=old|dict(observer=observer,fleet=fleet,configuration=configuration)
        stamp='2026-12-13T06:54:18Z'
        logs=metadata(E['INCIDENT'])['epochs']
        census={row['unit']:row['exit_properties'] for row in logs.values()}
        additions={k:[E['INCIDENT'],row['registration']]+([E['GUARDS']] if k in E['WATCHERS'] else []) for k,row in logs.items()}
        diagnostics=[dict(range=k+'-'+k,status='unavailable',producer_unit=logs[k]['unit'],
                    expected_producer_invocation_id=logs[k]['original_iid']) for k in E['WATCHERS']]
        sample=dict(sampled_at_utc=stamp,active=[],publication_authorized=False,unit_census=census)
        def read(r):
            if r==observer:return dict(recorded_at_utc=stamp,diagnostic_replays=diagnostics,replays=[])
            if r==configuration:return dict(evidence_additions=additions)
            if r==fleet:return sample
            return metadata(r)
        self.assertEqual(E['report_incident'](new,read),E['history'](metadata))
        for k,v in [('active',[dict(epoch=227)]),('active',None),('publication_authorized',True),
                    ('sampled_at_utc','2026-12-13T06:54:19Z')]:
            old_value=sample[k]
            sample[k]=v
            with self.assertRaises(REJECT):E['report_incident'](new,read)
            sample[k]=old_value
        for row,k,v in [(additions,'227',[]),(additions,'212',[E['INCIDENT']]),
                        (diagnostics[1],'status','active'),(diagnostics[0],'expected_producer_invocation_id','8'*32),
                        (census[E['OLD_UNIT']],'InvocationID',E['ORIGINAL']),(census[E['OLD_UNIT']],'MainPID','9')]:
            original=row[k]
            row[k]=v
            with self.assertRaises(REJECT):E['report_incident'](new,read)
            row[k]=original
        sample['sampled_at_utc']=stamp='2026-12-13T06:24:18Z'
        with self.assertRaises(REJECT):E['report_incident'](new,read)


if __name__=='__main__':
    unittest.main()
