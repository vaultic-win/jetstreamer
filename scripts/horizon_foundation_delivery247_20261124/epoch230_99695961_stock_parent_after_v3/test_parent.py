"""In-memory packaging and synthetic rejection tests. No host or service inspection."""
from pathlib import Path
from unittest.mock import patch
import ast
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'prepare.py'))
H,D,W,I=(Q[k] for k in ('H','D','W','I'))
O=runpy.run_path(str(Q['PRIOR']/'admit.py'))
G=1<<30
M=1<<20
hash1='1'*64
hash2='2'*64


def load(controls,kit):
    def flat(path):
        p=Path(path)
        assert p.parent==controls,p
        module={'__file__':str(p),'__name__':'<test>'}
        exec(compile(kit[p.name],str(p),'exec'),module)
        return dict(module)
    with patch.object(runpy,'run_path',flat),patch.object(Path,'resolve',lambda p,**kwargs:p):
        actor=flat(controls/'admit.py')
        worker=flat(controls/'entry.py')
    return actor,worker


def funcs(raw):
    return {f.name:ast.dump(f) for f in ast.parse(raw).body if isinstance(f,ast.FunctionDef)}


class Parent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C,rev,cls.files,cls.kit,cls.cat=Q['successor']()
        cls.old=Q['Q']['metadata']()[2]
        cls.d,cls.entry=load(cls.C['CONTROL'],cls.kit)
        cls.worker=W['source'](rev)[1]

    def test_reproduced_parent(self):
        self.assertEqual(H['digest']({k:Q['digest'](v) for k,v in self.old.items()}),H['CLONE_MEMBERS'])
        self.assertEqual(set(self.kit)-set(self.old),{'lineage.py'})
        self.assertEqual({n for n,x in self.old.items() if x!=self.kit[n]},
                         {'catalog.json','entry.py','admit.py','contract.py'})
        old=json.loads(self.old['catalog.json'])
        diff={k for k,v in old.items() if self.cat[k]!=v}
        self.assertEqual(diff,{'units','released_worker'})
        self.assertEqual(old['units']['clone'],self.cat['units']['clone'])
        self.assertEqual(self.cat['released_worker'],str(H['ACCEPTANCE']))
        self.assertEqual(self.C['probes'](self.cat),O['C']['probes'](old))
        self.assertEqual(len(old['argv']),2)
        self.assertEqual(len(self.cat['tests']),21)
        self.assertEqual(len(self.C['probes'](self.cat)),4)
        self.assertEqual(self.cat['source']['files'],2731)
        self.assertEqual(len(json.loads(self.kit['registry.json'])),1171)
        self.assertEqual(self.cat['features'],[])
        for name in ('admit.py','catalog.json','fit.py','compiler.py','entry.py','parent-link.py'):
            with self.assertRaises(AssertionError):D['kit'](self.old|{name:self.old[name]+b' '})

    def test_no_copy_or_stale_units(self):
        for control in (self.d['C'],self.entry['C'],self.d['A']['C'],self.d['R']['C']):
            self.assertEqual(control['IMAGE'],H['PRIOR']/'clone/volume/target.raw')
            self.assertEqual(control['IMAGE_UUID'],O['C']['IMAGE_UUID'])
            self.assertEqual(control['ACCEPTANCE'],H['ACCEPTANCE'])
            self.assertEqual(control['ROLES'],('compiler','readback'))
            self.assertEqual(control['EXPECTED'],H['NEW_CATALOG'])
            self.assertEqual(control['state']('clone')/'accepted.json',H['CLONE'])
            for fn in ('unit','budget'):
                with self.assertRaises(AssertionError):control[fn]('clone')
            for r in control['ROLES']:
                self.assertNotEqual(control['unit'](r),O['C']['unit'](r))
                self.assertEqual(control['unit'](r),self.cat['units'][r])
                self.assertNotEqual(control['state'](r),O['C']['state'](r))
        self.assertNotIn(b"['copy']",self.kit['entry.py'])
        self.assertNotIn(b"['mkdir'](C['IMAGE'].parent)",self.kit['admit.py'])
        self.assertNotIn(b"'ReadWritePaths='+str(C['IMAGE'].parent)",self.kit['admit.py'])
        with self.assertRaises(AssertionError):self.d['prerequisites']('clone',None,None)

    def test_limits_and_fit(self):
        a=self.d
        for r,allocation,seconds,svc,disk,threshold in (
          ('compiler',5*G,1200,28*G,7*G+256*M,1380),('readback',0,180,G,256*M,270)):
            b=a['configure'](r,allocation)
            self.assertEqual(b,O['configure'](r,allocation))
            self.assertEqual((b['duration'],b['ram'],b['persistent']),(seconds,svc+256*M,disk))
            self.assertEqual(a['P']['C']['RAM'],b['ram'])
            self.assertEqual(a['P']['C']['ROOT'],self.C['ROOT'])
            self.assertEqual(a['P']['ROLE']['REFS'],O['P']['ROLE']['REFS'])
            props=[v.replace(str(O['C']['state']('compiler')),str(self.C['state']('compiler'))) for v in O['properties'](r)]
            self.assertEqual(a['properties'](r),props)
            self.assertIn('AllowedCPUs=12-15',props)
            self.assertIn('MemorySwapMax=0',props)
            self.assertIn('RuntimeMaxSec='+str(seconds),props)
            for mod in (a['C'],a['P']['C']):
                mod['window'](2000,2000-threshold-0.1)
                with self.assertRaises(AssertionError):mod['window'](2000,2000-threshold)
        for invalid in (0,-G,13*G,True):
            with self.assertRaises(AssertionError):a['configure']('compiler',invalid)

    def test_original_validation_logic(self):
        source=funcs(self.old['admit.py'])
        final=funcs(self.kit['admit.py'])
        for name in ('lease','manager','inert','command','runtime','actor','still_current','checked_budget',
                     'output_proof','configure'):
            self.assertEqual(final[name],source[name])
        changed=funcs(self.kit['contract.py'])
        previous=funcs(self.old['contract.py'])
        for name in ('publication_check','packages','git_manifest','tools','checkout','results','proof','worker_kit'):
            self.assertEqual(changed[name],previous[name])

    def test_unissued(self):
        wanted=[H['old_unit'](r) for r in ('compiler','readback')]
        absent=lambda v:self.assertEqual(v,wanted)
        with patch('os.path.lexists',return_value=False):
            H['unissued'](dict(absent_units=absent))
        for r in ('compiler','readback'):
            with patch('os.path.lexists',lambda p:p.name==r):
                with self.assertRaises(AssertionError):H['unissued'](dict(absent_units=absent))

    def clone_model(self):
        c=self.C
        donor=dict(drain={'path':'donor','sha256':hash1},inventory=dict(files_checked=1986))
        image=c['SEED_FIELDS']|dict(path=str(c['IMAGE']),inode=7777)
        return dict(schema='foundation-e230-stock-parent-accepted-v1',role='clone',unit=H['old_unit']('clone'),
             physical_drain=True,pid1_success_cursor='cursor',catalog=H['OLD_CATALOG'],source=c['BUILD'],
             operator=H['ORIGINAL'],worker=None,prior_clone=None,prior_compiler=None,policy=c['POLICY'],
             parent_qualified=False,image=image,iid='1'*32,
             binding=c['pin'](H['PRIOR']/'controls/binding.json',H['CLONE_BINDING']),
             seal=c['pin'](H['PRIOR']/'controls/deployment-seal-receipt.json',H['CLONE_SEAL']),
             result=dict(image=image,uuid=c['IMAGE_UUID'],donor=donor['drain'],inventory=donor['inventory'])),donor

    def test_clone_provenance(self):
        doc,donor=self.clone_model()
        point=lambda row:H['clone_point'](self.C,row,donor)
        self.assertEqual(point(doc),doc['image'])
        for key,value in [('physical_drain',False),('catalog',H['NEW_CATALOG']),('unit',H['old_unit']('compiler')),
                          ('seal',{}),('operator','1'*40),('worker',{}),('pid1_success_cursor',''),('parent_qualified',True),
                          ('image',doc['image']|{'inode':999}),('binding',{}),('iid','0'*32)]:
            with self.assertRaises(AssertionError):point(doc|{key:value})
        for key,value in [('uuid',self.C['SEED_UUID']),('donor',{}),('inventory',{})]:
            with self.assertRaises(AssertionError):point(doc|dict(result=doc['result']|{key:value}))

    def test_original_issuer_verify_only(self):
        doc,donor=self.clone_model()
        ref=self.C['pin'](H['CLONE'],hash2)
        original=(dict(donor=donor),doc['binding'],doc['seal'])
        calls=[]
        def receipt(r,kit,*,finish):
            self.assertEqual(kit,original)
            calls.append((r,finish))
            return ref
        def load_actor(p):
            self.assertEqual(Path(p),H['PRIOR']/'controls/admit.py')
            return dict(control=lambda:original,receipt=receipt)
        clone=H['clone']
        io=dict(ref=lambda p:ref,read=lambda r:doc)
        with patch.dict(clone.__globals__,prior_controls=lambda *_:original,unissued=lambda _:None),patch.object(runpy,'run_path',load_actor):
            self.assertEqual(clone(io,self.C,ref,donor),doc['image'])
            for r in (ref|{'path':str(self.C['ROOT']/'clone/accepted.json')},ref|{'sha256':hash1}):
                with self.assertRaises(AssertionError):clone(io,self.C,r,donor)
        self.assertEqual(calls,[('clone',False)])

    def worker_model(self):
        c=self.C
        failed=dict(iid=H['FAILED_IID'],physical_drain=True,accepted=False,refs=dict(drain=dict(sha256=H['FAILED_DRAIN'])))
        clock=dict(failure=failed)
        binding=dict(operator_revision='3'*40,original=dict(binding=c['WORKER_BINDING'],seal=c['WORKER_SEAL']),prerequisites=clock)
        proof=dict(leaf_sha256=H['TRACE'],count=10,without_token=9,signed_keys=W['T']['KEY_HASH'],
                   synthetic_store=W['T']['EXPECTED'],historical_cause_proven=False)
        row=dict(schema='foundation-e230-stock-worker-accepted-v3',role='worker',unit=H['WORKER_UNIT'],
            tests_executed_by_unit=H['WORKER_UNIT'],role_contract=self.worker,backend=c['BACKEND'],
            source_revision=c['BUILD'],operator=binding['operator_revision'],tests_passed=True,parent_qualified=False,
            accepted_tests=self.worker['tests'],original=binding['original'],clock=clock,previous_failure=failed,
            invocation_id='a'*32,synthetic_trace=proof,policy=c['POLICY'],evidence=W['PRE']['E']['CONTEXT'],
            drain={},artifact=dict(binary={},seal={},identity={}))
        return row,c['pin'](H['ACCEPTANCE'],hash1),(binding,{},{}),proof

    def test_actual_contract_on_model(self):
        row,ref,kit,proof=self.worker_model()
        point=lambda r:H['worker_point'](self.C,r,ref,kit,proof)
        self.assertEqual(point(row)['synthetic_trace'],proof)
        self.assertFalse(point(row)['synthetic_trace']['historical_cause_proven'])
        for key,value in [('tests_executed_by_unit',H['FAILED_UNIT']),('unit',H['FAILED_UNIT']),
                       ('schema','foundation-e230-stock-worker-accepted-v1'),('accepted_tests',self.worker['tests'][:-1]),
                       ('invocation_id',H['FAILED_IID']),('role_contract',self.worker|{'argv':self.worker['argv'][:-1]}),
                       ('synthetic_trace',proof|{'leaf_sha256':hash2}),('synthetic_trace',proof|{'historical_cause_proven':True}),
                       ('clock',{}),('previous_failure',{}),('tests_passed',False),('parent_qualified',True)]:
            with self.assertRaises(AssertionError):point(row|{key:value})
        for key,value in [('original_vote',[99695961,0,0]),('original_custom',1),('traces',{})]:
            with self.assertRaises(AssertionError):point(row|dict(evidence=row['evidence']|{key:value}))
        with self.assertRaises(AssertionError):
            H['worker_point'](self.C,row,ref|{'path':str(O['C']['ACCEPTANCE'])},kit,proof)

    def test_v3_issuer_only(self):
        doc,ref,kit,proof=self.worker_model()
        calls=[]
        def accepted(role,control,*,finish):
            self.assertEqual(control,kit)
            calls.append((role,finish))
            return ref
        def load_actor(p):
            self.assertEqual(Path(p),H['WORKER']/'controls/admit.py')
            return dict(C=dict(LIMIT=1200,CUSTODY=180,unit=lambda r:H['WORKER_UNIT'],CONTROL=H['WORKER']/'controls',
                           envelope=lambda *_:kit),accepted=accepted,T=W['T'],E=W['PRE']['E'])
        io=dict(ref=lambda p:ref,read=lambda r:doc)
        worker=H['worker']
        with patch.dict(worker.__globals__,worker_controls=lambda *_:kit),patch.object(runpy,'run_path',load_actor):
            self.assertEqual(worker(io,self.C,ref)['synthetic_trace'],proof)
            with self.assertRaises(AssertionError):worker(io,self.C,ref|dict(sha256=hash2))
        self.assertEqual(calls,[('worker',False)])

    def test_readback_uses_post_build_allocation(self):
        # Real actor logic is called, with only the external issuer and disk reads replaced.
        func=self.d['prerequisites']
        parent_io=self.d['I']
        row,ref,kit,proof=self.worker_model()
        worker=H['worker_point'](self.C,row,ref,kit,proof)
        clone,donor=self.clone_model()
        target=self.C['pin'](H['CLONE'],hash2)
        compiler_ref=self.C['pin'](self.C['state']('compiler')/'accepted.json','3'*64)
        before=clone['image']
        after=before|dict(allocated_bytes=before['allocated_bytes']+4096,mtime_ns=before['mtime_ns']+100)
        previous=dict(prior_clone=target,worker=worker,image=after)
        issued=[]
        def verify(role,kit):
            issued.append(role)
            return compiler_ref
        def read(reference):
            self.assertEqual(reference,compiler_ref)
            return previous
        def validate_original(io,c,r,d):
            self.assertEqual(r,target)
            self.assertEqual(d,donor)
            return before
        def validate_worker(io,r):
            self.assertEqual(r,ref)
            return worker
        with patch.dict(func.__globals__,receipt=verify),patch.dict(parent_io,read=read),\
             patch.dict(self.d['C'],worker=validate_worker),patch.dict(self.d['H'],clone=validate_original):
            kit=(dict(donor=donor),{}, {})
            stage=func('compiler',kit,(hash1,hash2))
            self.assertEqual(stage['image'],before)
            self.assertEqual(stage['budget']['persistent'],12*G+256*M-before['allocated_bytes'])
            final=func('readback',kit,(hash1,hash2))
            self.assertEqual(final['image'],after)
            self.assertEqual(final['clone'],target)
            self.assertEqual(final['worker'],worker)
            self.assertEqual(final['compiler'],compiler_ref)
            self.assertEqual(issued,['compiler'])
            self.assertEqual(final['budget']['persistent'],256*M)
            for args in [(hash1,hash1),(hash2,hash2)]:
                with self.assertRaises(AssertionError):func('readback',kit,args)

    @unittest.skipUnless(os.environ.get('CLOSED_PARENT')=='1','Only approved original binding, seal and admission source')
    def test_three_original_metadata_files(self):
        root=H['PRIOR']/'controls'
        binding=I['read'](self.C['pin'](root/'binding.json',H['CLONE_BINDING']))
        seal=I['read'](self.C['pin'](root/'deployment-seal-receipt.json',H['CLONE_SEAL']))
        H['prior_documents'](binding,seal)
        self.assertEqual(I['ref'](root/'admit.py'),self.C['pin'](root/'admit.py',binding['members']['admit.py']))
        self.assertEqual(binding['members'],{k:Q['digest'](v) for k,v in self.old.items()})
        for field in ('source_files','members'):
            with self.assertRaises(AssertionError):H['prior_documents'](binding|{field:{}},seal)
        with self.assertRaises(AssertionError):H['prior_documents'](binding,seal|{'members':seal['members'][:-1]})


if __name__=='__main__':unittest.main()
