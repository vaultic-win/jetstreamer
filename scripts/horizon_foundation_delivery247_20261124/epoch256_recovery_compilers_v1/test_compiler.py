"""Metadata-only checks. Run as an authorized reader with python3 -IB."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import runpy
import unittest
from unittest.mock import patch
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualify.py'))
P=Q['K']
S=P['S']
CAPTURE=dict(path='/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-retained-inert-1797165327762822932/roster.json',
             sha256='d9842132674dd2060600670f8e9e4b9b7cf431fcb63dace2c499fcd765cd226c')
V5B='0b375774fa5d00826619b18d6c5d859b1a6565b0'


def memory(files,name):
    """Import metadata routines directly from the reviewed bytes, never a build recipe."""
    here=Path('/metadata-only')
    def load(location,**kwargs):
        path=Path(location)
        assert path.parent==here and path.name in files and not kwargs
        assert path.name not in ('build.py','admit.py')
        env=dict(__file__=str(path),__name__='offline_unittest')
        exec(compile(files[path.name],str(path),'exec'),env)
        if env.get('runpy') is runpy:env['runpy']=SimpleNamespace(run_path=load)
        return env
    original=Path.read_bytes
    def read(path):
        return files[path.name] if path.parent==here else original(path)
    resolve=Path.resolve
    def local(path,strict=False):
        return path if path.parent==here and path.name in files else resolve(path,strict=strict)
    with patch.object(runpy,'run_path',load), patch.object(Path,'read_bytes',read),patch.object(Path,'resolve',local):
        return load(here/name)


class OwnerTests(unittest.TestCase):
    def test_admission_and_launch(self):
        files=P['helpers']()
        directory=P['CURRENT'].name.replace('_v5_','_v5b_')
        path=P['CURRENT'].with_name(directory).relative_to(P['TOP'])
        files['test_current266.py']=P['git']('show',V5B+':'+str(path/'test_current266.py'))
        # Exercise the historical owner test only with its original helper.
        files['current266.py']=P['git']('show',V5B+':'+str(path/'current266.py'))
        t=memory(files,'test_current266.py')
        m=t['M']
        read,_=t['reader']()
        actual=read(CAPTURE)
        _,a,b=t['census'](read)
        m['live_owners'](actual,a,b,read)
        name=m['H']['VERIFIER']
        self.assertEqual(actual['verification_handoffs'],{name:m['ADMISSION264']})
        refs=m['A']['arguments'](*Q['ACTIVE'])
        m['B']['stage253'](actual,dict(m['A']['OLD'],staged=refs['staged']),read)
        for bad in (m['LAUNCH264'],m['REG'],dict(m['ADMISSION264'],sha256='0'*64)):
            with self.assertRaises(AssertionError):
                m['live_owners'](dict(actual,verification_handoffs={name:bad}),a,b,read)
        def foreign(ref):
            value=read(ref)
            return dict(value,admission=m['REG']) if ref==m['LAUNCH264'] else value
        with self.assertRaises(AssertionError):m['live_owners'](actual,a,b,foreign)
        for peer in (m['UNIT'],m['A']['UNIT'],name):
            changed=deepcopy(actual)
            changed['owners'][peer]['systemd']['InvocationID']='0'*32
            with self.assertRaises(AssertionError):m['live_owners'](changed,a,b,read)


    def closed_fixture(self):
        files=P['helpers']()
        self.assertEqual(P['sha'](files['current266.py']),P['CLOSED_SHA'])
        directory=P['CURRENT'].name.replace('_v5_','_v5b_')
        path=P['CURRENT'].with_name(directory).relative_to(P['TOP'])
        files['test_current266.py']=P['git']('show',V5B+':'+str(path/'test_current266.py'))
        t=memory(files,'test_current266.py')
        m=t['M']
        read,seen=t['reader']()
        return t,m,read,seen

    def test_closed_report_and_deadline(self):
        t,m,_,_=self.closed_fixture()
        # Exercise the actual compiler receipt reader, including root custody,
        # file-size bounds and immutable modes on the approved V1046 graph.
        strict=memory(P['helpers'](),'metadata.py')['bound']
        seen=set()
        def read(ref):
            row=strict(ref)
            seen.add(ref['path'])
            return row
        doc=read(m['V1046'])
        cfg,obs=(read(doc[k]) for k in ('configuration','observer'))
        old,_=t['originals'](read)
        activation=m['binding'](old)
        watcher=cfg['joint_91692166']['review']['212']['watcher']
        peer212=m['A']['launch'](old['activation'],read,watcher)
        args=[m['V1046'],activation,read(m['QUAL'])['scope_bindings'],
              dict(proof=cfg['joint_115174703']['review']['proof']),
              peer212,m['launch266'](read),m['peers'](read),read,
              m['Q']['timestamp'](obs['recorded_at_utc'])]
        verified=m['report_fields'](*args)
        self.assertEqual(len(seen),104)
        self.assertEqual(verified['version'],1046)
        self.assertEqual(verified['sampled_at_utc'],'2026-12-13T12:49:34Z')
        self.assertEqual(verified['deadline'],'2026-12-13T13:19:34Z')
        self.assertEqual(args[1]['closed264'],m['CLOSURE264'])
        self.assertEqual(args[1]['activation'],m['A']['arguments'](*Q['ACTIVE']))
        for target in (m['H']['VERIFIER'],m['H']['COLLECTOR'],m['H']['DISPATCH']):
            sample=read(doc['fleet'])
            sample['unit_census'][target]['ActiveState']='active'
            with self.assertRaises(AssertionError):m['sampled_closed264'](sample,read)
        for value in (m['HISTORY'],t['REPORT1045'],dict(args[0],sha256='0'*64)):
            with self.assertRaises(AssertionError):m['report_fields'](value,*args[1:])
        with self.assertRaises(AssertionError):
            m['report_fields'](*args[:-1],m['Q']['timestamp'](verified['deadline']))

    def test_closure_evidence_and_bad_bindings(self):
        _,m,read,_=self.closed_fixture()
        self.assertEqual(m['verification264'](read),m['CLOSURE264'])
        for target,field,bad in [('VERIFY264','completion',m['REG']),
                                 ('RECONCILED264','collector_invocation',m['VERIFY_IID']),
                                 ('RECONCILED264','overlap',0),
                                 ('LAUNCH264','admission',m['LAUNCH264']),
                                 ('COMPLETE264','strict_overlap_verified',False),
                                 ('FULL264','full_poh_verified',False),
                                 ('STRICT264','strict_overlap_accepted',False),
                                 ('STRICT264','positions',20739),
                                 ('STRICT264','raw_write_end_exclusive',183047151722)]:
            def modified(ref):
                row=read(ref)
                if ref==m[target]:row[field]=bad
                return row
            with self.subTest(target=target,field=field),self.assertRaises(AssertionError):
                m['verification264'](modified)

    def test_stale_capture_fails_and_closed_owner_fixture(self):
        t,m,read,_=self.closed_fixture()
        # This is the donor's synthetic dictionary, never a live census.
        example,a,b=t['census'](read)
        name=m['H']['VERIFIER']
        with self.assertRaises(AssertionError):m['live_owners'](read(CAPTURE),a,b,read)
        del example['owners'][name]
        example['verification_handoffs']={}
        m['live_owners'](example,a,b,read)
        for unit in m['H']['ABSENT']:
            bad=deepcopy(example)
            bad['owners'][unit]={}
            with self.assertRaises(AssertionError):m['live_owners'](bad,a,b,read)
        for ref in (m['ADMISSION264'],m['LAUNCH264']):
            bad=dict(example,verification_handoffs={name:ref})
            with self.assertRaises(AssertionError):m['live_owners'](bad,a,b,read)
        for peer in (m['UNIT'],m['A']['UNIT']):
            bad=deepcopy(example)
            bad['owners'][peer]['systemd']['InvocationID']='0'*32
            with self.assertRaises(AssertionError):m['live_owners'](bad,a,b,read)


class CompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.files,cls.policy=Q['review'](S['RESTORED'])
        cls.donor=S['previous'](P['read'])
        cls.bodies={r:P['read'](cls.donor[r]) for r in ('native','collector','fleet')}
        cls.bodies['helper']=P['read'](S['PRIOR_HELPER'])

    def test_exact_input_union(self):
        self.assertEqual(len(self.files),86)
        self.assertEqual(len(self.policy['aliases']),18)
        self.assertEqual(self.policy['static_rows_sha256'],S['digest'](self.rows))
        builds={'collector':self.bodies['collector']}
        for role in ('native','fleet'):
            m=self.rows[role]['compiled_depfiles']
            paths=S['merge'](m)
            extra={n:paths[n] for n in S['ADDED']|S['CHANGED']}
            S['compare'](role,m,self.bodies[role],extra)
            with self.assertRaises(AssertionError):
                S['compare'](role,m,self.bodies[role],dict(extra,foreign='0'*64))
            builds[role]=dict(source_hashes=paths)
        proof=S['exact_sources'](self.policy,builds,P['git'],S['RESTORED'])
        self.assertEqual((proof['compiled_unique'],proof['published_paths']),(929,1027))
        bad=dict(self.policy,aliases={})
        with self.assertRaises((KeyError,AssertionError)):S['exact_sources'](bad,builds,P['git'],S['RESTORED'])

    def test_commands_and_seals(self):
        for role in S['ROLES']:
            row=self.rows[role]
            files={name:self.files[role+'/'+name] for name in row['members']}
            self.assertEqual(len(files),27)
            self.assertEqual(P['sha'](files['current266.py']),P['CLOSED_SHA'])
            self.assertEqual({k:P['sha'](v) for k,v in files.items()},row['members'])
            description=json.loads(files['sources.json'])
            self.assertEqual(len(description['commands']),2 if role=='helper' else 3)
            self.assertEqual(len(description['dependency_hashes']),9 if role=='helper' else 34)
            self.assertEqual(len(row['additional_tests']),dict(native=23,fleet=0,helper=16)[role])
            self.assertEqual(row['cpus'],[52,53,54,55])
            self.assertEqual(row['siblings'],[116,117,118,119])
            plan=json.loads(self.files[role+'/deployment-plan.json'])
            receipt=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=row['kit'],
                sealer_sha256=S['SEALER'],plan_sha256=row['plan']['sha256'],
                publication_authorized=False,remote_mutations=False,r2_mutations=False,replay_launch_authorized=False,
                members=[dict(m,mode='0444',bytes=len(files[m['name']])) for m in plan['members']])
            record=dict(row,sealed=True,seal=S['pin'](S['kit'](role)/'deployment-seal-receipt.json','a'*64))
            def read(ref):
                return receipt if ref==record['seal'] else plan
            self.assertEqual(set(S['seal'](role,row,record,read)),set(files))
            for item in (receipt['members'][0],plan['members'][0]):item['sha256']='f'*64
            with self.assertRaises(AssertionError):S['seal'](role,row,record,read)

    def test_original_acceptance_shapes(self):
        for role,accepted in self.bodies.items():
            if role=='collector':continue
            fields=('launch','native_build','pid1_success')
            proof={k:v for k,v in accepted.items() if k not in fields}
            args=(accepted['inputs'],*[accepted[k] for k in fields])
            self.assertEqual(S['accept'](role,proof,*args),accepted)
            for bad in (dict(proof,tests_passed=False),dict(proof,suite='running 0 tests'),
                        dict(proof,invocation_id='0'*32),dict(proof,publication_authorized=True)):
                with self.assertRaises(AssertionError):S['accept'](role,bad,*args)
            for name,output in accepted['additional_exact_tests'].items():S['passed'](output,name)

    def test_serial_admission(self):
        for roles in (['helper'],['native','fleet'],list(S['ROLES'])):
            self.assertEqual(Q['sequence'](roles),roles)
        for bad in ([],['native','helper'],['helper','fleet'],['fleet','fleet']):
            with self.assertRaises(AssertionError):Q['sequence'](bad)

    def test_end_to_end_metadata_only(self):
        # These records exist only in this test's Python dictionary. Nothing
        # resembling an admission or compiler result is written to disk.
        memory={}
        prior=self.donor
        def put(path,doc):
            ref=S['pin'](path,S['digest'](doc))
            memory[ref['path']]=doc
            return ref
        def read(ref):
            if ref['path'] in memory:
                item=memory[ref['path']]
                self.assertEqual(ref['sha256'],S['digest'](item))
                return item
            self.assertIn(ref,[S['PRIOR_REF'],S['PRIOR_HELPER'],S['PRIOR_POLICY'],
                                *[prior[r] for r in ('native','fleet','collector','registry')]])
            return P['read'](ref)
        base=S['BASE_DIR']
        b=dict(collector=prior['collector'],drains=dict(collector=prior['drains']['collector']),
               source_policy=put(base/'source-policy.json',self.policy),donor_controls=S['PRIOR_REF'],
               prepared=put(base/'prepared-kits.json',self.rows))
        sealed={}
        flags=dict(remote_mutations=False,r2_mutations=False,publication_authorized=False,replay_launch_authorized=False)
        for role in S['ROLES']:
            row=self.rows[role];directory=S['kit'](role)
            name=row['unit']
            plan=json.loads(self.files[role+'/deployment-plan.json'])
            self.assertEqual(put(base/role/'deployment-plan.json',plan),row['plan'])
            seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(directory),
                      plan_sha256=row['plan']['sha256'],sealer_sha256=S['SEALER'],**flags,
                      members=[dict(m,mode='0444',bytes=len(self.files[role+'/'+m['name']])) for m in plan['members']])
            sealed[role]=dict(row,seal=put(directory/'deployment-seal-receipt.json',seal),sealed=True)
            spec=json.loads(self.files[role+'/sources.json'])
            source=put(directory/'sources.json',spec)
            admission=put(directory/'admission.json',dict(unit=name,source=source,publication_authorized=False,
                private_tmpfs_bytes=1<<30,duration_seconds=row['maximum_seconds'],deployment_plan=row['plan'],
                fit=dict(cpus=S['CPUS'],siblings=S['SIBLINGS'],ram_bytes=S['RAM'],persistent_bytes=row['evidence_bytes']),
                actor=S['pin'](directory/'build.py',row['members']['build.py']),roster_release=prior['roster_release'],
                fleet_acceptance=prior['fleet'],control_pair=dict(scope_bindings=prior,report='synthetic'),
                completed_report='synthetic'))
            iid=S['digest'](role)[:32];cursor='s=synthetic-'+role
            launch=put(directory/'launch.json',dict(admission=admission,owner=dict(
                    AllowedCPUs='52-55',MainPID='42',ControlGroup='/system.slice/'+name,InvocationID=iid,
                    MemoryMax=str(S['RAM']),MemorySwapMax='0')))
            tests={} if role=='helper' else dict(self.bodies[role]['additional_exact_tests'])
            for case in row['additional_tests']:
                key=case['name']
                tests[key]='running 1 test\ntest '+key+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
            proof=dict(inputs=source,artifact=S['pin'](directory/'output'/S['NAMES'][role],S['digest']([role,'dummy'])),
                additional_exact_tests=tests,per_depfile_source_hashes=row['compiled_depfiles'],
                source_hashes=S['merge'](row['compiled_depfiles']),source_revision=row['source_revision'],
                tests_passed=True,publication_authorized=False,invocation_id=iid,admission=admission,
                suite='test result: ok. 16 passed; 0 failed; 0 ignored;')
            if role=='fleet':proof['native_registry_test_prerequisite']=b['registry']
            if role=='helper':proof.update(schema='foundation-epoch256-write-helper-build-v1',
                recipe=spec['recipe'],donor=spec['donor'],manifest_sha256=S['MANIFEST_SHA'])
            output=put(directory/'output/build.json',proof)
            result=S['accept'](role,proof,source,launch,output,cursor)
            b[role]=put(directory/'accepted-build.json',result)
            drain=dict(unit=name,invocation_id=iid,physically_drained=True,pid1_success=cursor,
                       build=output,launch=launch,publication_authorized=False)
            b['drains'][role]=put(directory/'verified-drain.json',drain)
            if role=='native':
                b['roster_release']=put(directory/'native-roster-release.json',Q['release_record'](b[role],result))
                b['registry']=put(S['kit']('fleet')/'native-registry-tests.json',S['registry'](read(prior['registry']),
                    prior,b[role],result,b['roster_release'],row['additional_tests']))
                self.assertEqual(len(read(b['registry'])['selectors']),266)
            if role=='helper':
                root=S['HELPER']
                actor=S['pin'](root/S['NAMES'][role],proof['artifact']['sha256'])
                install=put(root/'deployment-seal-receipt.json',dict(destination=str(root),sealer_sha256=S['SEALER'],
                    members=[dict(name=S['NAMES'][role],mode='0555',sha256=actor['sha256'],bytes=1,source=proof['artifact']['path'])],
                    schema='jetstreamer-sealed-deployment-receipt-v1',**flags))
                deployed=put(root/'output/build.json',dict(proof,artifact=actor,installation=install,
                    compiler_acceptance=b[role],build_output=output,schema='foundation-epoch256-deployed-write-helper-build-v1'))
                custody=put(root/'verified-drain.json',dict(drain,build=deployed,compiler_drain=b['drains'][role]))
                b['access']=put(root/'accepted-build.json',dict(result,artifact=actor,installation=install,build=deployed,
                     compiler_acceptance=b[role],drain=custody,schema='foundation-epoch256-write-helper-acceptance-v1'))
        b['sealed']=put(base/'sealed-kits.json',sealed)
        qualified=put(base/'qualified-controls.json',dict(schema=S['SCHEMA'],private=S['PRIVATE'],
            restored=S['RESTORED'],scope_bindings=b,publication_authorized=False,admission_issued=False))
        scope=dict(b,qualified=qualified,private=S['PRIVATE'],restored=S['RESTORED'],published=S['RESTORED'])
        builds={r:read(b[r]) for r in ('native','collector','fleet')}
        release=read(b['roster_release'])
        actual=S['verify'](scope,builds,release,read,P['git'],S['RESTORED'])
        self.assertEqual(actual['compiled_unique'],929)
        for bad in ('native','helper','collector','registry','access','qualified'):
            with self.assertRaises(AssertionError):
                S['verify'](dict(scope,**{bad:b['fleet']}),builds,release,read,P['git'],S['RESTORED'])
        for field,value in (('unit','foreign.service'),('physically_drained',False),('invocation_id','a'*32)):
            changed=dict(b,drains=dict(b['drains']))
            path=b['drains']['helper']['path']
            old=memory[path]
            changed['drains']['helper']=put(path,dict(old,**{field:value}))
            with self.assertRaises(AssertionError):S['validate_controls'](changed,read,P['git'],S['RESTORED'])
            memory[path]=old

if __name__=='__main__':unittest.main()
