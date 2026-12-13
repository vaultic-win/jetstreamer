"""Exercise the new parent recipe and clone receipt checks using source and synthetic records."""
import ast
import hashlib
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
H,Q,M,C=(P[k] for k in ('H','Q','M','C'))
R=runpy.run_path(str(H['OP']/H['SOURCE']/'retained/recipes.py'))


def worker():
    return {k:dict(C['TEMPLATE'][k],sha256=d*64) for k,d in (('worker','a'),('worker_acceptance','b'))}


def clone():
    metadata=dict(device=66305,mode=0o100600,uid=0,gid=0,links=1,bytes=12<<30,allocated_bytes=5576830976,
                  mtime_ns=1,ctime_ns=1)
    donor=dict(boot_id=H['BOOT'],target_image_postexit_allocated_bytes=5576830976,invocation='a'*32,
               cargo_artifact_readback=dict(unique_final_paths=1981))
    metadata.update(allocated_bytes=5688086528,mtime_ns=1797048083542190176,ctime_ns=1797048083542190176)
    record=dict(writer_readback={'all_declared_files_verified':True},scope=M['COPY_SCOPE'],scope_iid='c'*32,affinity_applied_after_fit=True,schema='foundation-227-98265248-private-cache-copy-v1',donor=M['CACHE_DONOR'],
        donor_invocation=donor['invocation'],boot_id=H['BOOT'],compiler_donor=M['COMPILER_DONOR'],
        original_image=dict(metadata,path=str(M['SEED_IMAGE']),inode=6275088,filesystem_uuid=M['SEED_UUID']),
        image=dict(metadata,path=str(M['IMAGE']),inode=6275089,filesystem_uuid=M['IMAGE_UUID']),
        fresh_uuid=True,source_revision=M['REV'],release=M['NATIVE_RELEASE'],capture_actor=M['ref'](HERE/'custody.py'),
        capture_common=M['ref'](HERE/'common.py'),seed_actor=M['ref'](HERE/'seed_cache.py'),donor_readback=donor['cargo_artifact_readback'],
        original_sha256='1'*64,clone_sha256_before_uuid_change='1'*64,
        fit=dict(cpus=sorted(M['CPUS']),siblings=[102,103,104,105],margins={'disk':1},persistent_bytes=(12<<30)+(16<<20),ram_bytes=1<<30),
        unmounted_filesystem_check='fixture',consumer_check=dict(matching_consumers=0,loops=0),
        publication_authorized=False,replay_admitted=False)
    return record,donor


class Parent(unittest.TestCase):
    def test_exact_vectors(self):
        recipe=P['recipe_body'](worker())
        template=R['parent_template']()
        self.assertEqual(recipe['argv'],dict(release=template['argv']['release'],test=template['argv']['harness']))
        self.assertEqual(recipe['tests'],template['tests'])
        self.assertEqual(recipe['ignored_tests'],template['ignored'])
        self.assertEqual(recipe['link_wrapper'],template['link_wrapper'])
        self.assertEqual(recipe['static_rocksdb'],template['static_rocksdb'])
        self.assertEqual(recipe['proposal']['cpus'],[38,39,40,41])
        self.assertEqual(recipe['environment'],template['environment']|dict(JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256='a'*64))
        self.assertEqual((recipe['window']['positions'],recipe['window']['strict_overlap_positions']),(47893,40250))

    def test_foreign_vector(self):
        base=P['recipe_body'](worker())
        for key,bad in [('resolved_features',[]),('ignored_tests',[]),('argv',{}),('window',{}),('worker',dict(base['worker'],sha256='0'*64))]:
            with self.assertRaises(AssertionError): C['recipe_fields'](dict(base,**{key:bad}))

    def test_exact_cadence(self):
        deadline='2026-12-13T00:42:19Z'
        stamp=datetime.fromisoformat(deadline).timestamp()
        check=dict(next_routine_not_before_utc=deadline,maximum_seconds=1200)
        M['check_window'](check,stamp-1381)
        for n in (1380,0,-1,1801):
            with self.assertRaises(AssertionError):M['check_window'](check,stamp-n)

    def test_source_reference_and_capability(self):
        packet=json.loads((HERE.parent/'source-preparation.json').read_bytes())
        self.assertTrue(C['source_fields'](M['SOURCE'],packet))
        self.assertEqual(Q['ref'](HERE.parent/'source-preparation.json')['sha256'],M['SOURCE']['sha256'])
        for name,filename in [('checkpoint_names',H['SOURCE']/'checkpoint-names-retained.txt'),
                              ('predecessor_segment',H['INCLUDES']/'retained_98265248-predecessor.json')]:
            self.assertEqual(C['TEMPLATE'][name]['sha256'],Q['ref'](H['OP']/filename)['sha256'])
        self.assertEqual(len(packet['observed_checkpoints']),6)
        self.assertEqual(packet['observed_checkpoints']['98257605']['next_write_version'],112232703399)
        packet['observed_checkpoints']['98257605']['next_write_version']+=1
        with self.assertRaises(AssertionError): C['source_fields'](M['SOURCE'],packet)

    def test_custody_mutations(self):
        data,donor=clone()
        f=M['released_fields']
        with patch.dict(f.__globals__,current_boot=lambda:H['BOOT'],FOLDER=HERE.parent,writer_proof=lambda d:{'all_declared_files_verified':True}):
            self.assertEqual(f(data,H['PARENT'],donor),data)
            for group,key,bad in [('image','inode',6275088),('image','filesystem_uuid',M['SEED_UUID']),
                ('original_image','allocated_bytes',5494366208),('original_image','links',2),('original_image','ctime_ns',1),('original_image','allocated_bytes',5576830976),
                ('image','bytes',11<<30),('fit','cpus',[0,1,2,3]),('fit','siblings',[64,65,66,67]),
                ('consumer_check','loops',1),('consumer_check','matching_consumers',2),
                ('fit','ram_bytes',0),('fit','margins',{'disk':-1})]:
                item=deepcopy(data);item[group][key]=bad
                with self.assertRaises(AssertionError):f(item,H['PARENT'],donor)
            for key,bad in [('writer_readback',{}),('scope','foreign'),('scope_iid','0'*32),('affinity_applied_after_fit',False),('source_revision','a'*40),('donor',{}),('replay_admitted',True),
                            ('publication_authorized',True),('original_sha256','2'*64),('release',{})]:
                with self.assertRaises(AssertionError):f(dict(data,**{key:bad}),H['PARENT'],donor)

    @patch('os.cpu_count',return_value=128)
    def test_scope_rejects_pre_fit_affinity(self,_):
        sf=runpy.run_path(str(HERE/'seed_cache.py'))['scope_fields']
        scope='foundation227-98265248-cache-copy-v3.scope'
        d=dict(ActiveState='active',ControlGroup='/system.slice/'+scope,RuntimeMaxUSec='5min',AllowedCPUs='',
               MemoryMax=str(1<<30),MemorySwapMax='0',InvocationID='1'*32)
        for pinned,mask in [(False,set(range(128))),(True,{38,39,40,41})]:
            self.assertEqual(sf(d,mask,pinned),d['InvocationID'])
            for field,bad in [('AllowedCPUs','38-41'),('InvocationID','0'*32),('ActiveState','inactive'),
                              ('ControlGroup','foreign'),('MemoryMax','1'),('MemorySwapMax','1'),('RuntimeMaxUSec','6min')]:
                with self.assertRaises(AssertionError):sf(dict(d,**{field:bad}),mask,pinned)
            with self.assertRaises(AssertionError):sf(d,mask,not pinned)

    def test_copy_exit_matches_the_same_successful_scope(self):
        record,_=clone()
        f=M['copy_exit']
        clean=dict(ActiveState='inactive',ControlGroup='',Job='')
        event=dict(_PID='1',_UID='0',UNIT=M['COPY_SCOPE'],INVOCATION_ID=record['scope_iid'],
                   MESSAGE=M['COPY_SCOPE']+': Deactivated successfully.',_BOOT_ID=H['BOOT'].replace('-',''))
        event['__CURSOR']='test-cursor'
        def check(value=event,state=clean,live=False):
            with patch.dict(f.__globals__,current_boot=lambda:H['BOOT'],
                            props=lambda *_:state,run=lambda *_:json.dumps(value)),patch.object(Path,'exists',return_value=live):
                return f(record)
        self.assertEqual(check(),'test-cursor')
        for key,bad in [('_PID','10'),('_UID','1000'),('UNIT','foreign'),('INVOCATION_ID','b'*32),
                        ('MESSAGE','failed'),('_BOOT_ID','0'*32),('__CURSOR','')]:
            with self.assertRaises(AssertionError):check(dict(event,**{key:bad}))
        with self.assertRaises(AssertionError):check(state=dict(clean,ActiveState='active'))
        with self.assertRaises(AssertionError):check(live=True)

    def test_last_writer_artifacts(self):
        module=runpy.run_path(str(HERE/'donor.py'))
        exe='/work/target/release/jetstreamer-node'
        sample={'reason':'compiler-artifact','package_id':'a','target':{'name':'a'},'features':[],
            'filenames':['/work/target/deps/test'],'fresh':True}
        node=dict(sample,package_id='path+'+(module['ROOT']/'jetstreamer-node').as_uri()+'#0.9.0',
            target={'name':'jetstreamer-node','kind':['bin']},features=module['FEATURES'],fresh=False,
            executable=exe,filenames=[exe],profile={'test':False})
        rows=[sample]*961+[node]
        end={'reason':'build-finished','success':True}
        manifest=[dict(package=e['package_id'],features=e['features'],fresh=e['fresh'],
            filenames=[dict(image_relative_path=e['filenames'][0][6:],sha256='1'*64)]) for e in rows]
        def check(events,records,sha=None):
            data=b'\n'.join(json.dumps(e).encode() for e in events)
            files={}
            module['writer_manifest']('release',data,sha or hashlib.sha256(data).hexdigest(),records,exe,files)
            return files
        self.assertEqual(len(check(rows+[end],manifest)),2)
        for events,records,digest in [
                (rows+[end,end],manifest,None),(rows+[end],manifest,'2'*64),
                (rows+[end],manifest[:-1],None),(rows+[end],[dict(manifest[0],fresh=False),*manifest[1:]],None),
                (rows[:-1]+[dict(node,profile={'test':True}),end],manifest,None),
                (rows[:-1]+[dict(node,executable='/work/other'),end],manifest,None),
                (rows+[end],[dict(manifest[0],filenames=[dict(manifest[0]['filenames'][0],sha256='3'*64)]),*manifest[1:]],None)]:
            with self.assertRaises(AssertionError):check(events,records,digest)

    def test_last_writer_only_after_fit(self):
        t=(HERE/'seed_cache.py').read_text()
        self.assertIn("last['writer_readback'](latest,build,writer,rd,M)",t)
        self.assertLess(t.index('verified,proof=original_evidence(d)'),t.index('staging=Path('))
        self.assertIn('writer_readback=verified',t)
        self.assertIn("donor_readback=d['cargo_artifact_readback']",t)
        self.assertNotIn('previous=True',t)

    def test_no_pre_fit_self_pin(self):
        actor=(HERE/'seed_cache.py').read_text()
        self.assertEqual(actor.count('os.sched_setaffinity('),1)
        self.assertLess(actor.index("fit=fitter['live']("),actor.index('os.sched_setaffinity('))
        self.assertLess(actor.index('os.sched_setaffinity('),actor.index('proof=original_evidence('))
        self.assertEqual(actor.count('assert confirm_scope(pinned=True)==scope_iid'),2)
        command=(HERE/'README.md').read_text().split('--unit=foundation227-98265248-cache-copy-v3.scope')[1].split('```')[0]
        self.assertNotIn('AllowedCPUs=',command)
        self.assertNotIn('CPUAffinity=',command)
        for path,fit in [(HERE.parent/'worker/admit.py','fit=live('),(HERE/'launch.py',"fit=fitter['live'](")]:
            body=path.read_text()
            self.assertNotIn('sched_setaffinity',body)
            self.assertLess(body.index(fit),body.index('AllowedCPUs='))
            self.assertLess(body.index(fit),body.index('CPUAffinity='))

    def test_sealed_operator_names(self):
        actual=set(H['files']('parent'))|P['DYNAMIC']
        self.assertEqual(actual,runpy.run_path(str(HERE/'launch.py'))['MEMBERS'])
        for n,src in H['files']('parent').items():
            self.assertTrue((H['OP']/src).is_file(),n)
        self.assertEqual(M['NATIVE_RELEASE'],Q['RELEASE'])
        self.assertEqual(H['PARENT'],M['COMPILER_DONOR'])
        self.assertEqual(M['CACHE_DONOR'],M['COMPILER_DONOR'])
        self.assertNotEqual(M['SEED_IMAGE'],M['IMAGE'])
        self.assertNotEqual(M['IMAGE_UUID'],M['SEED_UUID'])
        self.assertEqual(Q['ref'](HERE/'parent-link.py')['sha256'],C['TEMPLATE']['link_wrapper']['sha256'])
        for n in HERE.glob('*.py'):ast.parse(n.read_text(),filename=str(n))

    def test_approved_protocol_alias_only(self):
        check=runpy.run_path(str(HERE/'retained_protocol.py'))
        old=Path('/example/old')
        alias=str(old/check['ALIAS'])
        root=M['REPO']
        make=lambda rel:('/work/target/release/jetstreamer-node: '+rel+'\n').encode()
        args=dict(original_include_path=alias)
        self.assertEqual(check['normalize_depfile'](make(alias),root,args),make(str(root/check['SCHEMA'])))
        for name in ('/foreign/file',alias+' '+alias,alias+' /foreign/file',str(root/check['SCHEMA'])):
            with self.assertRaises(AssertionError):check['normalize_depfile'](make(name),root,args)


if __name__=='__main__':
    unittest.main()
