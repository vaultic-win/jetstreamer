"""Exercise the new parent recipe and clone receipt checks using source and synthetic records."""
import ast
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
    record=dict(schema='foundation-227-98265248-private-cache-copy-v1',donor=M['CACHE_DONOR'],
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
        with patch.dict(f.__globals__,current_boot=lambda:H['BOOT']):
            self.assertEqual(f(data,H['PARENT'],donor),data)
            for group,key,bad in [('image','inode',6275088),('image','filesystem_uuid',M['SEED_UUID']),
                ('original_image','allocated_bytes',5494366208),('original_image','links',2),
                ('image','bytes',11<<30),('fit','cpus',[0,1,2,3]),('fit','siblings',[64,65,66,67]),
                ('consumer_check','loops',1),('consumer_check','matching_consumers',2),
                ('fit','ram_bytes',0),('fit','margins',{'disk':-1})]:
                item=deepcopy(data);item[group][key]=bad
                with self.assertRaises(AssertionError):f(item,H['PARENT'],donor)
            for key,bad in [('source_revision','a'*40),('donor',{}),('replay_admitted',True),
                            ('publication_authorized',True),('original_sha256','2'*64),('release',{})]:
                with self.assertRaises(AssertionError):f(dict(data,**{key:bad}),H['PARENT'],donor)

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
