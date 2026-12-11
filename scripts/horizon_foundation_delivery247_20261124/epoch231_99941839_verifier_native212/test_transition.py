"""Metadata-only tests; no actual process/service/resource observations or transition."""
import ast
import copy
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'transition.py'))


class TransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope=T['bound'](T['ref'](T['S']/'dispatch-scope.json'))
        cls.release=T['bound'](T['OLD_RELEASE'])
        cls.native,cls.collector,cls.proof=T['checked_builds']()
        cls.installation=T['ref'](T['S']/'installation.json')

    def documents(self):
        return T['derive'](self.scope,self.release,self.native,self.collector,self.installation)

    def prepared(self):
        return dict(documents=self.documents(),old_release=T['OLD_RELEASE'],registration=T['REGISTRATION'],
            native_release=T['NATIVE_RELEASE'],native_acceptance=T['NATIVE'],collector_acceptance=T['COLLECTOR'],
            unused_verified=False,unit_started=False)

    def test_genuine_derivative_changes_only_native_and_collector(self):
        d=self.documents();restored=copy.deepcopy(d['release'])
        for key in ['roster','native_builds','retained231_99941839']:
            restored[key]=copy.deepcopy(self.release[key])
        del restored['verification_donor_predecessor'];del restored['verification_only_donor_transition']
        self.assertEqual(restored,self.release)
        self.assertEqual(d['release']['native_builds']['fleet'],self.release['native_builds']['fleet'])
        self.assertEqual(d['release']['operator_revision'],self.release['operator_revision'])
        lane=copy.deepcopy(d['release']['retained231_99941839']);lane['collector']=self.release['retained231_99941839']['collector']
        self.assertEqual(lane,self.release['retained231_99941839'])
        scope=copy.deepcopy(d['scope']);scope['verification_roster']=self.scope['verification_roster'];scope['roster_release']=self.scope['roster_release']
        self.assertEqual(scope,self.scope)
        self.assertEqual(d['templates'][T['COLLECT']],(T['S']/T['COLLECT']).read_text())
        self.assertEqual(d['templates'][T['DISPATCH']].replace(d['scope_ref']['sha256'],T['SCOPE_SHA']),(T['S']/T['DISPATCH']).read_text())
        self.assertEqual(T['digest'](T['encoded'](d['release'])),d['release_ref']['sha256'])
        self.assertEqual(T['digest'](T['encoded'](d['scope'])),d['scope_ref']['sha256'])
        self.assertEqual(len(self.proof['collector231_selectors']),8)
        self.assertEqual(len(self.proof['verified_drains']),2)

    def test_production_document_validator_rejects_drift(self):
        good=self.prepared();T['validate_documents'](good,self.documents())
        mutations=[(('documents','scope','actor','sha256'),'0'*64),
            (('documents','scope','reader','sha256'),'0'*64),(('documents','scope','producer'),'foreign'),
            (('documents','scope','verifier_cpus'),[8]),(('documents','scope','guarded_replay_profile','sha256'),'0'*64),
            (('documents','release','native_builds','collector'),self.release['native_builds']['collector']),
            (('documents','release','roster'),self.release['roster']),
            (('documents','release','verification_donor_predecessor','sha256'),'0'*64),
            (('documents','release','boot_id'),'foreign'),(('native_acceptance','sha256'),'0'*64),
            (('registration','sha256'),'0'*64),(('unit_started',),True),(('unused_verified',),True)]
        for keys,value in mutations:
            row=copy.deepcopy(good);target=row
            for key in keys[:-1]:target=target[key]
            target[keys[-1]]=value
            with self.subTest(keys=keys),self.assertRaises(AssertionError):T['validate_documents'](row,self.documents())

    def test_sealer_plan_rejects_destination_member_source_hash_mode_drift(self):
        stage=Path('/synthetic-stage');d=self.documents()
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(T['STAGING']),members=T['plan_members'](stage,d))
        T['validate_plan'](plan,stage,d)
        for key,value in [('source','/foreign'),('sha256','0'*64),('name','foreign'),('mode',0o600)]:
            bad=copy.deepcopy(plan);bad['members'][0][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):T['validate_plan'](bad,stage,d)
        for key,value in [('destination','/foreign'),('members',plan['members'][:-1])]:
            bad=copy.deepcopy(plan);bad[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):T['validate_plan'](bad,stage,d)

    def test_actual_build_drain_binding_and_negatives(self):
        for build in [self.native,self.collector]:
            launch=T['bound'](build['launch']);drain=T['bound'](T['ref'](Path(build['launch']['path']).parent/'verified-drain.json'))
            T['validate_build_drain'](build,launch,drain)
            for key,value in [('invocation_id','0'*32),('physically_drained',False),('publication_authorized',True),('pid1_success','s=foreign'),('unit','foreign')]:
                bad=copy.deepcopy(drain);bad[key]=value
                with self.subTest(key=key),self.assertRaises(AssertionError):T['validate_build_drain'](build,launch,bad)
            for key in ['launch','build']:
                bad=copy.deepcopy(drain);bad[key]['sha256']='0'*64
                with self.subTest(key=key),self.assertRaises(AssertionError):T['validate_build_drain'](build,launch,bad)

    def test_unused_handler_predicate_rejects_every_active_identity(self):
        rows={name:dict(ActiveState='inactive',MainPID='0',ControlPID='0',InvocationID='',ControlGroup='',Job='') for name in [T['DISPATCH'],T['COLLECT'],T['VERIFY']]}
        T['inactive_rows'](rows)
        for name in rows:
            for field,value in [('ActiveState','active'),('MainPID','1'),('ControlPID','1'),('InvocationID','a'*32),('ControlGroup','/foreign'),('Job','1')]:
                bad=copy.deepcopy(rows);bad[name][field]=value
                with self.subTest(name=name,field=field),self.assertRaises(AssertionError):T['inactive_rows'](bad)
        bad=copy.deepcopy(rows);bad['foreign']=bad.pop(T['VERIFY'])
        with self.assertRaises(AssertionError):T['inactive_rows'](bad)

    def test_loaded_argv_and_overrides_fail_closed(self):
        for name,body in self.documents()['templates'].items():
            command=next(line[len('ExecStart='):] for line in body.splitlines() if line.startswith('ExecStart='))
            good=dict(LoadState='loaded',FragmentPath=str(T['S']/name),DropInPaths='',ExecStart=f'{{ path=/usr/bin/python3 ; argv[]={command} ; ignore_errors=no ; }}',ExecStartPre='',ExecStartPost='',ExecStop='',ExecStopPost='')
            T['validate_loaded'](good,name,body)
            for key,value in [('LoadState','error'),('FragmentPath','/foreign'),('DropInPaths','/foreign'),('ExecStartPre','foreign'),('ExecStartPost','foreign'),('ExecStop','foreign'),('ExecStopPost','foreign'),('ExecStart',good['ExecStart'].replace(' -IB ',' -I ')),('ExecStart',good['ExecStart']+good['ExecStart'])]:
                bad=dict(good);bad[key]=value
                with self.subTest(name=name,key=key),self.assertRaises(AssertionError):T['validate_loaded'](bad,name,body)

    def test_omitted_exec_arrays_require_exact_bus_proof(self):
        name=T['DISPATCH'];body=self.documents()['templates'][name]
        command=next(line[len('ExecStart='):] for line in body.splitlines() if line.startswith('ExecStart='))
        row=dict(LoadState='loaded',FragmentPath=str(T['S']/name),DropInPaths='',ExecStart=f'{{ path=/usr/bin/python3 ; argv[]={command} ; ignore_errors=no ; }}')
        h={'props':lambda *_:dict(row)}
        def query(name,fields):return name,{f:('(sasbttttuii)',0) for f in fields}
        got=T['loaded_properties'](h,name,query);T['validate_loaded'](got,name,body)
        for field in ['ExecStartPre','ExecStartPost','ExecStop','ExecStopPost']:
            for value in [('',0),('(sasbttttuii)',1),('foreign',0)]:
                def bad(name,fields,field=field,value=value):
                    unit,rows=query(name,fields);rows[field]=value;return unit,rows
                with self.subTest(field=field,value=value),self.assertRaises(AssertionError):T['loaded_properties'](h,name,bad)
        with self.assertRaises(AssertionError):T['loaded_properties'](h,name,lambda n,fs:('foreign',query(n,fs)[1]))
        with self.assertRaises(AssertionError):T['loaded_properties'](h,name,lambda n,fs:(n,{}))
        foreign={'props':lambda *_:{k:v for k,v in row.items() if k!='ExecStart'}}
        with self.assertRaises(AssertionError):T['loaded_properties'](foreign,name,query)

    def test_original_inventory_and_snapshot_identity(self):
        original=T['snapshot'](T['S'])
        self.assertEqual({name:row['sha256'] for name,row in original.items()},T['ORIGINAL_HASHES'])
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);file=base/'actor';file.write_text('immutable');file.chmod(0o400)
            before=T['snapshot'](base)
            file.chmod(0o600)
            with self.assertRaises(AssertionError):T['snapshot'](base)
            file.chmod(0o400);self.assertNotEqual(before,T['snapshot'](base))
            alias=base/'alias';alias.symlink_to(file)
            with self.assertRaises(AssertionError):T['snapshot'](base)

    def test_no_consumer_checker_synthetic_fd_map_mount_and_inode_aliases(self):
        check=runpy.run_path(str(T['DONOR']))['reject_verifier_consumers']
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);old=base/'verifier';old.mkdir();actor=old/'actor';actor.write_text('bytes')
            proc=base/'proc';process=proc/'123';(process/'fd').mkdir(parents=True)
            (process/'maps').write_text('');(process/'mountinfo').write_text('')
            self.assertTrue(check(old,proc)['filesystem_consumers_absent'])
            for name in ['fd/8','cwd','root','exe']:
                for target in [str(actor),str(actor)+' (deleted)',str(old)]:
                    link=process/name;link.symlink_to(target)
                    with self.subTest(name=name,target=target),self.assertRaises(AssertionError):check(old,proc)
                    link.unlink()
            alias=base/'alias';os.link(actor,alias);(process/'fd/8').symlink_to(alias)
            with self.assertRaises(AssertionError):check(old,proc)
            (process/'fd/8').unlink();alias.unlink()
            info=actor.stat();device=f'{os.major(info.st_dev):x}:{os.minor(info.st_dev):x}'
            for inode,path in [(info.st_ino,'/foreign'),(0,str(actor)),(0,str(actor)+' (deleted)')]:
                (process/'maps').write_text(f'0000-1000 r--p 0000 {device} {inode} {path}\n')
                with self.assertRaises(AssertionError):check(old,proc)
            (process/'maps').write_text('')
            for root,mount in [(str(old),'/foreign'),('/foreign',str(old))]:
                (process/'mountinfo').write_text(f'1 2 {device} {root} {mount} rw - ext4 /device rw\n')
                with self.assertRaises(AssertionError):check(old,proc)

    def test_journal_covers_pid1_and_no_service_start_in_transition(self):
        for name in [T['DISPATCH'],T['COLLECT'],T['VERIFY']]:
            command=T['journal_command'](name)
            self.assertIn('_SYSTEMD_UNIT='+name,command);self.assertIn('UNIT='+name,command);self.assertIn('+',command)
            self.assertNotIn('-b',command)
        source=(HERE/'transition.py').read_text();tree=ast.parse(source)
        systemctl=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.List) and node.elts and isinstance(node.elts[0],ast.Constant) and node.elts[0].value=='systemctl':
                systemctl.append(ast.literal_eval(node))
        self.assertEqual(systemctl,[['systemctl','daemon-reload']])
        for forbidden in ['systemd-run','census','--full-fit','--admit']:
            self.assertFalse(any(isinstance(n,ast.Constant) and n.value==forbidden for n in ast.walk(tree)))


if __name__=='__main__':unittest.main()
