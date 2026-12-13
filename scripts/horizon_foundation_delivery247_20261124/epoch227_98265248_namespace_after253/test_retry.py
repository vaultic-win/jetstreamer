"""Closed-receipt and source regressions only. No executable, mount or process inspection."""
import ast
from copy import deepcopy
from pathlib import Path
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
F=runpy.run_path(str(HERE/'fixture.py'))
S=F['SELECTOR']
A=S['alias']
H=A['H']
C=S['C']
L=S['lineage']
P=S['publication']
Q=runpy.run_path(str(ROOT/P['B']['SOURCE']/'staged253.py'))
V,H2=A['VISIBLE'],A['HOST']
CAP=S['CAP']
PIN=C['pin']
REPORT=PIN('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1037/completion.json',
 '052ca242a227263619ba31abafffcf2f9bb0e1df27d682ec3983dfee06cdd63c')


def read(ref):
    assert Path(ref['path']).suffix=='.json'
    return C['bound'](ref)


def replace(ref,key,new):
    return lambda r:dict(read(r),**{key:new}) if r==ref else read(r)


def change(blob,path,value):
    result=deepcopy(blob)
    item=result
    for k in path[:-1]:
        item=item[k]
    item[path[-1]]=value
    return result


def mount(anchor,target,number,flags):
    dev=H['ORIGINAL']['device']
    return dict(mount_id=number,parent_id=5,device=f'{os.major(dev)}:{os.minor(dev)}',root=str(anchor),
        target=str(target),flags=flags,optional=[],filesystem='ext4',source='/dev/test')


def views():
    original={k:dict(H['ORIGINAL'],inode=i,mount_id=101,unique_mount_id=1101)
        for k,i in zip(A['DIRS'],(81835248,81835249,81835252),strict=True)}
    fresh={k:dict(row,inode=90000017+i,birth=[1800000001,35]) for i,(k,row) in enumerate(original.items())}
    producer={k:dict(row,mount_id=102,unique_mount_id=1102) for k,row in fresh.items()}
    anchor=dict(visible=str(V),backing=str(H2),host_namespace=dict(device=4,inode=1000),
        source=str(H2),host_mount=mount('/','/',101,['rw']),original_host=original,backing_host=fresh)
    return [anchor,producer,dict(device=4,inode=1001),
        [mount('/home','/home',201,['ro']),mount(H2,V,102,['rw','noexec'])]]


class Metadata(unittest.TestCase):
    def test_original_bindings(self):
        prior=L['prior'](read)
        guard=L['guard'](read)
        self.assertFalse(prior['history']['checkpoint_credit'])
        self.assertEqual(guard['guard'],L['GUARD'])
        self.assertEqual(len(read(L['ACCEPTED'])['selected_tests']),11)
        self.assertEqual(read(L['DRAIN'])['invocation_id'],L['BUILD_IID'])
        for r,key in ((L['ACCEPTED'],'source_revision'),(L['ACCEPTED'],'guard'),
                    (L['ACCEPTED'],'selected_tests'),(L['DRAIN'],'invocation_id'),
                    (L['DRAIN'],'manager'),(L['DRAIN'],'cgroup_gone')):
            with self.subTest(key=key),self.assertRaises((AssertionError,TypeError)):
                L['guard'](replace(r,key,None))
        for r,key in ((L['STARTUP'],'worker'),(L['NEG'],'kernel_worker_execve_errno'),
                  (L['POS'],'stdin_bytes_sent'),(L['SCOPE'],'argv'),(H['TERMINAL'],'exit_status'),
                  (H['PLAN'],'worker_root'),(H['TERMINAL'],'private_output')):
            with self.subTest(key=key),self.assertRaises(AssertionError):
                L['prior'](replace(r,key,None))

    def test_actual_metadata_reconstruction(self):
        old=read(L['SCOPE'])
        p=read(L['PARENT'])
        meta=read(L['STARTUP'])
        worker=read(C['WORKER_ACCEPTANCE'])
        src=dict(prior=L['prior'](read),guard_qualification=L['guard'](read),
                 native_release=C['NATIVE'],fit_helper=C['FIT'],
                 runner=PIN(C['KIT']/'fixture.py',P['digest']((HERE/'fixture.py').read_bytes())),
                 parent_verified_drain=L['PARENT'],worker_acceptance=C['WORKER_ACCEPTANCE'],
                 worker_ledger=worker['source_manifest'],worker_bytes=old['resources']['worker_copy_bytes'])
        stamps={r['path']:{k:r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')} for r in old['bindings']}
        cap=dict(old['expected_capability'],worker_path=p['worker']['path'])
        scope=C['scope_document'](src,p,cap,C['held_rows'](stamps.__getitem__))
        self.assertTrue(C['scope_fields'](scope,src,p,cap,stamps.__getitem__))
        self.assertTrue(L['preserved'](src,scope,read))
        self.assertEqual(scope['bindings'],old['bindings'])
        for k in L['CHECKS']:
            with self.subTest(key=k),self.assertRaises(AssertionError):
                L['preserved'](src,dict(scope,**{k:None}),read)
        self.assertEqual(scope['argv'],meta['argv'])
        self.assertEqual(scope['environment'],meta['environment'])
        self.assertNotEqual(src['native_release'],old['source']['native_release'])
        self.assertEqual(scope['node'],old['node'])
        self.assertEqual(scope['worker'],old['worker'])
        self.assertTrue(all(r['kind']!='bootstrap' or r['size']==10_215_888_051 for r in scope['bindings']))

    def test_actual_inputs_and_private_settings(self):
        scope=read(L['SCOPE'])
        opts=F['private_properties'](scope)
        self.assertIn('PrivateMounts=yes',opts)
        self.assertIn('ProtectHome=read-only',opts)
        self.assertIn(f'BindPaths={H2}:{V}:norbind',opts)
        self.assertEqual([x for x in opts if x.startswith('ReadWritePaths=')],[f'ReadWritePaths={V}'])
        self.assertEqual(len(F['readonly_bind_assignment'](scope).split()),8)
        embedded=[r for r in scope['bindings'] if r['destination']!=r['path']]
        self.assertEqual(len(embedded),4)
        for row in embedded:
            path=A['backing_target'](row['destination'])
            self.assertTrue(path.is_relative_to(H2/'ledger'))
            self.assertFalse(path.is_relative_to(V))
        for bad in [V,V/'ledger',V/'output/file',V/'ledger/../output','/etc/passwd',H2/'ledger/x']:
            with self.subTest(path=bad),self.assertRaises(AssertionError):A['backing_target'](bad)
        self.assertEqual((A['HOST'],A['RUN'],A['KIT'],A['EOF']),(C['HOST'],C['RUN'],C['KIT'],C['EOF']))
        self.assertNotEqual(C['KIT'],C['EXEC'])
        self.assertNotEqual(C['HOST'],C['ROOT'])
        self.assertEqual(C['UNIT'],F['UNIT'])
        for k,a in [('UNIT','PROBE'),('CODE','KIT'),('KIT','EOF'),('RUN','RUN')]:
            self.assertEqual(F['common'][k],C[a])

    def test_private_alias_fields(self):
        args=views()
        proof=A['compare'](*args)
        self.assertTrue(A['replay'](args[0],proof))
        for path,value in [((0,'source'),str(V)),((0,'visible'),str(H2)),((0,'backing'),str(V)),
              ((0,'original_host','','inode'),1),((0,'original_host','state','inode'),1),
              ((0,'original_host','output','birth'),[1,2]),((0,'backing_host','','inode'),81835248),
              ((0,'host_mount','filesystem'),'tmpfs'),((0,'host_mount','mount_id'),102),
              ((1,'output','inode'),177),((1,'state','birth'),[1,0]),((1,'','device'),3),
              ((1,'output','mount_id'),110),((1,'','unique_mount_id'),1101),
              ((2,'inode'),1000),((3,0,'flags'),['rw']),((3,1,'root'),str(V)),
              ((3,1,'flags'),['ro','noexec']),((3,1,'flags'),['rw']),
              ((3,1,'optional'),['shared:34']),((3,1,'source'),'/dev/other'),((3,1,'mount_id'),205)]:
            with self.subTest(path=path),self.assertRaises(AssertionError):
                A['compare'](*change(args,path,value))
        for src,dst in [(H2,'/tmp/other'),(H2,V/'output'),(H2/'receipts',H2/'receipts'),(H2,V)]:
            with self.subTest(target=dst),self.assertRaises((AssertionError,ValueError)):
                A['compare'](*args[:3],args[3]+[mount(src,dst,213,['rw','noexec'])])

    def test_namespace_sources(self):
        blobs={n:(ROOT/n).read_bytes() for n in P['sources']()}
        files=P['render'](blobs)
        self.assertEqual(len(files),27)
        self.assertNotIn('node',files)
        self.assertNotIn('worker',files)
        for name in P['B']['ORIGINAL']:
            raw=blobs[P['B']['SOURCE']/name]
            if name=='reconcile.py':
                self.assertEqual(files[name],raw.replace(b'CPUS={20,21}',b'CPUS={38,39,40,41}'))
            else:
                self.assertEqual(files[name],raw)
            with self.subTest(name=name),self.assertRaises(AssertionError):
                P['render'](blobs|{P['B']['SOURCE']/name:raw+b' '})
        for path in HERE.glob('*.py'):
            ast.parse(path.read_bytes())
        self.assertNotIn('alias',F['launch'].__code__.co_varnames)
        self.assertFalse(set(F['launch'].__code__.co_names)&{'rename','replace','unlink','rmtree'})

    def test_root_rechecks_all_seven(self):
        rows=read(L['SCOPE'])['bindings']
        proof=[]
        for n,row in enumerate(rows):
            identity={k:row[k] for k in ('device','inode','size','mtime_ns','ctime_ns')}
            m=mount(row['path'],row['destination'],n+41,['ro','noexec'])
            m['device']=f"{os.major(row['device'])}:{os.minor(row['device'])}"
            proof.append(dict(identity=identity,mount=m))
        self.assertTrue(A['held_fields'](rows,proof))
        for i in range(7):
            for path,v in [(('identity','ctime_ns'),0),(('identity','inode'),2),
                           (('mount','flags'),['ro']),(('mount','flags'),['ro','rw','noexec']),
                           (('mount','target'),'/tmp/other')]:
                with self.subTest(i=i,field=path),self.assertRaises(AssertionError):
                    A['held_fields'](rows,change(proof,(i,*path),v))

    def test_current_controls(self):
        refs=CAP['packet'](Q,read)
        pair=refs['staged']
        self.assertEqual(Q['delivery'](pair,read)['owner']['InvocationID'],CAP['INV'])
        self.assertEqual(C['NATIVE'],pair['release'])
        self.assertEqual(C['FIT']['sha256'],'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
        self.assertEqual(CAP['DISK'],{180:(12<<30)+(144<<20),90:144<<20})
        self.assertEqual(CAP['RAM'],3<<30)
        self.assertEqual(CAP['CPUS'],{38,39,40,41})
        at=Q['Q']['timestamp'](read(read(REPORT)['observer'])['recorded_at_utc'])
        for sec in (90,180):
            self.assertEqual(CAP['check_report'](Q,REPORT,read,refs,at,sec),at+1800)
            with self.assertRaises(AssertionError):CAP['check_report'](Q,REPORT,read,refs,at+1800-sec-90,sec)


if __name__=='__main__':
    unittest.main()
