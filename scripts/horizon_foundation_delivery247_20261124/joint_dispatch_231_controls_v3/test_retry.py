"""Offline checks against the exact V1 and V2 failures and V3 public source graph."""
import ast
import json
from pathlib import Path
import runpy
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
r=NS(**runpy.run_path(str(HERE/'review.py')))
a=NS(**runpy.run_path(str(HERE.parent/'epoch231_99958116_enrollment_v3'/'verify_private.py')))

class Retry(unittest.TestCase):
    def test_real_first_failure(self):
        f=r.pinned(Path(r.FAILURE['path']),r.FAILURE['sha256'])
        l,c,s,z=(r.pinned(Path(f[k]['path']),f[k]['sha256']) for k in ('launch','admission','sealed_kits','seal'))
        r.check_failure(f,l,c,s,z)
        for obj,key,value in ((f,'suite','test result: ok'), (f,'failed_tests',f['failed_tests'][:3]),
              (f['failed_tests'][0],'diagnostic',['wrong']), (f,'empty_output',False),
              (f,'acceptance_issued',True),(f,'physically_drained',False),(f['manager'],'MainPID','4'),
              (l['owner'],'InvocationID','0'*32),(c,'actor',c['source']),(s['collector'],'sealed',False),
              (s['native'],'seal',s['collector']['seal']),(z,'plan_sha256','0'*64)):
            with self.subTest(key=key),patch.dict(obj,{key:value}),self.assertRaises(AssertionError):
                r.check_failure(f,l,c,s,z)
        self.assertTrue(r.TESTS<=r.donor('native')[0]['additional_exact_tests'].keys())

    def test_exact_executable_bindings(self):
        raw=r.blob(r.BUILD,r.dispatch['ROOT_V3']+'verify_private.py')
        self.assertEqual(r.sha(raw),r.dispatch['ADDED'][a.ACTOR_SOURCE])
        self.assertEqual(set(a.MAPPED_PATHS),r.aliases().keys())
        self.assertEqual(len(a.MAPPED_PATHS),13)
        previous=r.blob(r.earlier['BUILD'],r.dispatch['ROOT231']+'verify_private.py')
        def funcs(body):
            return {n.name:ast.dump(n) for n in ast.parse(body).body if isinstance(n,ast.FunctionDef)}
        left,right=funcs(previous),funcs(raw)
        self.assertEqual(left.keys(),right.keys())
        self.assertEqual({k for k in left if left[k]!=right[k]}, {'compare_published_sources','dispatch'})
        self.assertEqual(left['dispatch'].replace('epoch231_99958116_enrollment/verify_private.py',a.ACTOR_SOURCE.split('/')[-2]+'/verify_private.py'),right['dispatch'])

    def test_real_private_and_restored_map(self):
        paths=r.aliases()
        rows={k:v['compiled_sha256'] for k,v in paths.items()}
        rows.update({r.ACTOR:r.ACTOR_SHA,a.ACTOR_SOURCE:r.dispatch['ADDED'][a.ACTOR_SOURCE]})
        b=dict(source_revision=r.BUILD,source_hashes=rows)
        self.assertTrue(a.compare_published_sources(r.call,b,r.MERGED))
        for path in (*r.MODULES.values(),r.REG,a.ACTOR_SOURCE):
            def corrupt(*args):
                if args==('show',r.MERGED+':'+str(path)):return b'foreign'
                return r.call(*args)
            with self.subTest(path=path),self.assertRaises(AssertionError):
                a.compare_published_sources(corrupt,b,r.MERGED)

    def test_unchanged_99_and_three_watchers(self):
        prefix=r.dispatch['NATIVE']
        src=r.blob(r.BUILD,prefix+'focused.rs')
        self.assertEqual(src,r.blob(r.earlier['BUILD'],prefix+'focused.rs'))
        table=src.split(b'static FIRST_HOURLY:',1)[1].split(b'\n];',1)[0]
        units=[line.split(b'terminal_unit: ',1)[1].split(b',',1)[0] for line in table.splitlines() if b'terminal_unit: ' in line]
        self.assertEqual(len(units),99)
        self.assertEqual(len(set(units)),99)
        union=r.blob(r.BUILD,prefix[:-1]+'.rs')
        for stop in [99941839,99950049,99958116]:
            name=f'RETAINED_{stop}_231_WATCHER'.encode()
            self.assertNotIn(name,table)
            self.assertEqual(union.count(b'chain(std::iter::once(&focused::'+name+b'))'),1)
        for slot,path in r.MODULES.items():
            v1,v2=[r.blob(rev,path).decode() for rev in (r.earlier['BUILD'],r.BUILD)]
            r.repaired_test(slot,v1,v2)
            for token in [' + 3);','latest.terminal_cpu, 27','RETAINED_99958116_231_WATCHER','focused::RETAINED_99941839_231.unit','controls.iter().filter']:
                with self.subTest(change=token),self.assertRaises(AssertionError):
                    r.repaired_test(slot,v1,v2.replace(token,'removed'))


    def test_actual_collector_refusal(self):
        f=r.pinned(Path(r.SECOND_FAILURE['path']),r.SECOND_FAILURE['sha256'])
        cmd=r.pinned(Path(f['failed_command']['path']),f['failed_command']['sha256'])
        stdout=r.read(Path(f['stdout']['path']),f['stdout']['sha256']).decode()
        r.check_collector(f,cmd,stdout)
        for row,k,v in ((f,'fleet_started',True),(cmd,'argv',cmd['argv'][:-1]),(f,'acceptance_issued',True),
                        (f['manager'],'InvocationID','0'*32),(cmd,'timed_out',True),(f,'physically_drained',False)):
            with self.subTest(k=k),patch.dict(row,{k:v}),self.assertRaises(AssertionError):
                r.check_collector(f,cmd,stdout)

    def test_collector_declared_module_and_seven_exact_flags(self):
        old=r.second['dispatch']['required_tests'](r.call,r.second['BUILD'])
        curr=r.dispatch['required_tests'](r.call,r.BUILD)
        src='tools/horizon266-overlap-compare/src/'
        parent=r.blob(r.BUILD,src+'terminal_retained230_next.rs').decode()
        child=r.blob(r.BUILD,src+'terminal/hourly231_retained_99958116_poh.rs').decode()
        r.check_selectors(old,curr,parent,child)
        for row,impl in ((curr,parent.replace('mod retained231_99958116_poh;', 'mod renamed;')),(old,parent)):
            with self.assertRaises(AssertionError):
                r.check_selectors(old,row,impl,child)
        for item in curr['collector'][1:]:
            name=item['name'].split('::')[-1]
            with self.subTest(name=name),self.assertRaises(AssertionError):
                r.check_selectors(old,curr,parent,child.replace('fn '+name+'()', 'fn foreign()'))
            with patch.dict(item,ignored=not item['ignored']),self.assertRaises(AssertionError):
                r.check_selectors(old,curr,parent,child)

    def test_dispatch_native_body_reads_correct_actor_path(self):
        source=r.blob(r.BUILD,r.REG).decode()
        token='joint_dispatch_212_264_266_v3/dispatch.py'
        self.assertEqual(source.count(token),4)
        self.assertIn(token,r.actor.decode())
        self.assertNotIn('joint_dispatch_212_264_266_v2/dispatch.py',source)

if __name__=='__main__':unittest.main()
