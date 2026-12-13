"""Offline regression tests. The optional metadata test opens only approved JSON receipts."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import ast,json,os,runpy,sys,unittest
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'admit.py'))
Q=runpy.run_path(str(HERE/'prepare.py'))
C,A,P,R,I=(D[k] for k in ('C','A','P','R','I'))
W,T,CC=(R[k] for k in ('W','R','CC'))
G=1<<30
M=1<<20
git=Q['git']
sha=C['digest']
enc=C['encode']


def catalog():
    files=C['git_manifest'](git)
    cat=C['catalogue']((HERE.with_name('epoch212_91677935_parent')/'recipe-template.json').read_bytes(),
        files,(HERE.with_name('epoch230_99698428_retained_v3')/'epoch-hashes.txt').read_bytes())
    return files,cat


def manager(r):
    unit=C['unit'](r)
    return dict(Id=unit,MainPID='901',ControlPID='0',ControlGroup='/system.slice/'+unit,ActiveState='active',
        SubState='running',Result='success',NRestarts='0',NoNewPrivileges='yes',MemoryMax=str(C['LIMITS'][r][0]),
        MemorySwapMax='0',TasksMax='160',AllowedCPUs='12-15',InvocationID='a'*32,Restart='no',KillMode='control-group',
        LoadState='loaded',Job='')


class Parent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.cat=catalog()

    def test_whole_tree(self):
        scope=C['scope'](self.files)
        self.assertEqual(self.cat['source'],scope)
        self.assertEqual(scope,dict(files=2731,bytes=79505453,sha256='ef47287c40f01bcd5a1ab749516a3b5da45287559bdf1f771da875adc78a5b93'))
        self.assertEqual(sha(enc(self.cat)),C['EXPECTED'])
        expected=C['bridge'](C['WORKER_REV'],git)
        table={x['file']:x['sha256'] for x in self.files}
        self.assertEqual({p:table[p] for p in expected},expected)
        self.assertEqual(len([p for p in expected if p.startswith('jetstreamer-node/')]),2)
        self.assertEqual(len(expected),9)
        locked=git('show',C['BUILD']+':Cargo.lock')
        self.assertEqual(sha(enc(C['packages'](locked))),C['REGISTRY'])
        with self.assertRaises(AssertionError):C['packages'](locked+b' ')

    def test_every_selector(self):
        read=lambda name:git('show',C['BUILD']+':jetstreamer-node/src/'+name+'.rs').decode()
        for t in self.cat['tests']:
            first=t.split('::')[0]
            code=read('main' if first=='early_snapshot_tests' else first)
            marker='#[test]\n    fn '+t.split('::')[-1]+'('
            self.assertEqual(code.count(marker),1,t)
            self.assertIn('mod '+t.split('::')[-2]+' {',code.split(marker)[0])
        self.assertEqual(len(self.cat['tests']),21)
        self.assertEqual(self.cat['features'],[])
        for argv in self.cat['argv']:
            self.assertTrue({'--release','--frozen','--no-default-features','-j2'}<=set(argv))
            self.assertNotIn('--features',argv)
        self.assertEqual(self.cat['environment']['CARGO_BUILD_JOBS'],'2')
        self.assertTrue(self.cat['package'].endswith('/jetstreamer-node#0.8.1'))
        self.assertFalse(any(k.startswith('JETSTREAMER_') for k in self.cat['environment']))

    def test_probe_boundaries(self):
        probes=C['probes'](self.cat)
        self.assertEqual([x[2] for x in probes],[0,2,2,1])
        name,args,rc,markers=probes[-1]
        self.assertEqual(name,'bounded')
        self.assertIn('solana-v1.6.20-epochs-216-232-checkpoint-candidate',markers)
        self.assertIn('--qualification-end-slot=99698428',args)
        self.assertIn('is candidate-only',markers)
        self.assertTrue(all('worker' not in arg for arg in args))
        record=dict(argv=args,exit_code=rc,stdout=' '.join(markers),stderr='')
        C['proof'](record,args,rc,markers)
        for bad in [dict(exit_code=0),dict(exit_code=True),dict(argv=args+['--other']),dict(stdout=C['BACKEND']),dict(stdout='x'*65537)]:
            with self.assertRaises(AssertionError):C['proof'](record|bad,args,rc,markers)

    def test_transcript_rejections(self):
        runs={}
        for name in C['TESTS']:
            body='running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 12 filtered out\n'
            runs[name]=dict(argv=['harness',name,'--exact','--test-threads=1'],exit_code=0,stdout=body,stderr='')
        probes={n:dict(argv=['node',*args],exit_code=code,stdout=' '.join(mark),stderr='')
                for n,args,code,mark in C['probes'](self.cat)}
        self.assertTrue(C['results'](self.cat,runs,probes,'harness','node'))
        for bad in ('0 passed','1 ignored','running 0 tests','test foreign ... ok'):
            altered=deepcopy(runs)
            old='1 passed' if bad=='0 passed' else '0 ignored' if bad=='1 ignored' else 'running 1 test'
            altered[name]['stdout']=body.replace(old,bad)
            with self.assertRaises(AssertionError):C['results'](self.cat,altered,probes,'harness','node')
        with self.assertRaises(AssertionError):C['results'](self.cat,runs,{},'harness','node')

    def test_debits(self):
        allocated=C['SEED_FIELDS']['allocated_bytes']
        expected={'clone':(G,12*G+256*M,360,90),'compiler':(28*G,12*G+256*M-allocated,1200,180),
            'readback':(G,256*M,180,90)}
        for role,(ram,disk,duration,extra) in expected.items():
            budget=D['configure'](role,allocated if role=='compiler' else 0)
            self.assertEqual(budget,dict(ram=ram+256*M,service=ram,persistent=disk,duration=duration,headroom=extra))
            self.assertEqual(P['C']['RAM'],ram+256*M)
            self.assertEqual(P['C']['PHYSICAL'],{12,13,14,15,76,77,78,79})
            threshold=2800-duration-extra
            for gate in (C['window'],P['C']['window']):
                gate(2800,threshold-0.001)
                with self.assertRaises(AssertionError):gate(2800,threshold)
                with self.assertRaises(AssertionError):gate(2800,999)
            cap=dict(deadline=2800,sample=1000)
            P['fresh'](dict(recorded_unix_seconds=threshold-20),cap,threshold-1)
            with self.assertRaises(AssertionError):P['fresh'](dict(recorded_unix_seconds=1000),cap,1090)
        for role,val in [('compiler',0),('clone',1),('readback',-1),('compiler',12*G+1),('compiler',True)]:
            with self.assertRaises(AssertionError):C['budget'](role,val)

    def test_capability_and_manager(self):
        for role in C['ROLES']:
            D['configure'](role,G if role=='compiler' else 0)
            row=manager(role)
            D['manager'](role,row)
            for k,bad in [('Id','bad'),('MainPID','1'),('InvocationID','0'*32),('AllowedCPUs','13-15'),('MemoryMax','1'),
                          ('NRestarts','1'),('Restart','always'),('Job','1'),('ControlPID','1'),('MemorySwapMax','1')]:
                with self.assertRaises(AssertionError):D['manager'](role,row|{k:bad})
            limit=C['LIMITS'][role][2]
            self.assertEqual(D['runtime'](role,lambda *a:'t '+str(limit*1_000_000)),limit*1_000_000)
            with self.assertRaises(AssertionError):D['runtime'](role,lambda *a:'t 1440000000')
            props=D['properties'](role)
            self.assertTrue({'PrivateNetwork=yes','PrivateDevices=yes','ProtectSystem=strict','ProtectHome=read-only',
                'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','MemorySwapMax=0','AllowedCPUs=12-15','RuntimeMaxSec='+str(limit)}<=set(props))
            self.assertEqual(sum(x.startswith('ReadWritePaths=') for x in props),dict(clone=1,compiler=2,readback=0)[role])
            self.assertFalse(any(str(C['SEED']) in x for x in props))
            self.assertEqual(any(x.startswith('MountImages=') for x in props),role=='compiler')

    def test_cargo_inventory(self):
        other=dict(reason='compiler-artifact',package_id='registry+https://example#dep@0.1.0',features=[],
            target=dict(name='dep'),filenames=['/work/target/release/deps/libdep.rlib'],fresh=True,executable=None)
        for test in (True,False):
            path='/work/target/release/deps/jetstreamer_node-'+'a'*16 if test else str(CC['NODE'])
            node=other|dict(package_id=C['PACKAGE'],target=dict(name='jetstreamer-node',src_path=str(C['Y']/'jetstreamer-node/src/main.rs')),
                filenames=[path],executable=path,fresh=False,profile=dict(test=test))
            finish=dict(reason='build-finished',success=True)
            rows=[other]*900+[node,finish]
            self.assertEqual(CC['stream'](rows,self.cat,test)[0],Path(path))
            for change in [dict(features=['extra']),dict(fresh=True),dict(profile=dict(test=not test)),dict(filenames=['/tmp/foreign'])]:
                with self.assertRaises(AssertionError):CC['stream']([other]*900+[node|change,finish],self.cat,test)
            with self.assertRaises(AssertionError):CC['stream']([node,finish],self.cat,test)

    def test_donor_identity(self):
        seed=C['SEED_FIELDS']
        image=seed|dict(path=str(C['IMAGE']),inode=seed['inode']+1)
        proof=dict(seed=seed,donor=A['D']['DONOR'],copy_only=True,image=image,inventory=dict(before_uuid=C['PRODUCTS']),clean_check='all clean',
            uuid=C['IMAGE_UUID'],before_uuid_sha256=C['SEED_SHA'])
        accepted=dict(inventory=proof['inventory'])
        self.assertEqual(A['check_copy'](proof,accepted),image)
        for change in [dict(links=2),dict(allocated_bytes=0),dict(bytes=G),dict(inode=seed['inode']),dict(mode=0o100644),dict(path=str(C['SEED']))]:
            with self.assertRaises(AssertionError):A['check_copy'](proof|dict(image=image|change),accepted)
        for change in [dict(uuid=C['SEED_UUID']),dict(copy_only=False),dict(before_uuid_sha256='0'*64)]:
            with self.assertRaises(AssertionError):A['check_copy'](proof|change,accepted)

    def test_exact_watches(self):
        revision=C['BUILD']
        body=''.join('cargo:rerun-if-changed='+name+'\n' for name in sorted(W['EMITTED']))
        env='cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+revision+'\n'
        W['verify_build_output']((body+env).encode(),revision)
        for wrong in (body,env,body+env+env,body+env+'cargo:rerun-if-changed=../other'):
            with self.assertRaises(AssertionError):W['verify_build_output'](wrong.encode(),revision)
        table={f['file']:f for f in self.files}
        names=[*W['WATCHES'],T['ALIAS'],'Cargo.lock']
        dep=lambda files:('/work/target/release/jetstreamer-node: '+' '.join(str(C['Y']/f) for f in files)).encode()
        self.assertIn(T['SCHEMA'],W['depfile_paths'](dep(names),C['Y'],table))
        for bad in (names[1:],names+['Cargo.lock'],names+['unexpected']):
            with self.assertRaises(AssertionError):W['depfile_paths'](dep(bad),C['Y'],table)

    def test_only_one_alias(self):
        old=str(A['D']['ROOT']/T['ALIAS'])
        prefix='/work/target/release/jetstreamer-node: '
        ref=dict(original_include_path=old)
        valid=T['normalize_depfile']((prefix+old).encode(),C['Y'],ref)
        self.assertEqual(valid,(prefix+str(C['Y']/T['SCHEMA'])+'\n').encode())
        for invalid in (old+' '+old,old+' /other',old+'/..',old+' '+str(C['Y']/T['SCHEMA'])):
            with self.assertRaises(AssertionError):T['normalize_depfile']((prefix+invalid).encode(),C['Y'],ref)

    def test_debugfs_inventory(self):
        self.assertEqual(R['debugfs']('target/build.out')[-1],str(C['IMAGE']))
        for p in ('/etc/passwd','target/../foreign','bad"','bad\n','target//path'):
            with self.assertRaises(AssertionError):R['debugfs'](p)

    def test_operator_source(self):
        for name,expected in C['CLOCK_FILES'].items():
            self.assertEqual(sha((HERE.with_name('epoch230_99695961_stock_after229_v1063')/name).read_bytes()),expected)
        self.assertEqual(sha((C['OLD']/'admit.py').read_bytes()),C['WORKER_SHA'])
        self.assertFalse(any(C['POLICY'].values()))
        for p in HERE.glob('*.py'):ast.parse(p.read_bytes())

    def test_original_closure_helpers(self):
        def funcs(p):return {n.name:ast.dump(n) for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
        old=funcs(Q['Q']/'clone.py')|funcs(Q['Q']/'custody.py')
        actual=funcs(HERE/'cache.py')
        for name in ('is_image_stat','mount_can_expose_image','no_consumers','products','readback'):
            self.assertEqual(old[name],actual[name])

    def test_flat_parent_import(self):
        # Assemble module text in memory only. Never open an installed runtime path.
        tree={p.name:p.read_bytes() for p in HERE.glob('*.py')}
        family=HERE.with_name('epoch230_99695961_stock_after229_v1063')
        for name in ('fit.py','role229.py','peer229.py'):tree[name]=(family/name).read_bytes()
        tree['worker_contract.py']=(C['OLD']/'contract.py').read_bytes()
        tree['operator_io.py']=Path(I['__file__']).read_bytes()
        tree['donor.py']=(Q['Q']/'donor.py').read_bytes()
        def load(filename):
            f=Path(filename)
            self.assertEqual(f.parent,C['CONTROL'])
            scope={'__file__':str(f),'__name__':'<metadata>'}
            exec(compile(tree[f.name],str(f),'exec'),scope)
            return dict(scope)
        with patch.object(runpy,'run_path',load),patch.object(Path,'resolve',lambda p,**kwargs:p):
            sealed=load(C['CONTROL']/'admit.py')
            self.assertEqual(sealed['HERE'],C['CONTROL'])
            for role in C['ROLES']:
                b=sealed['configure'](role,G if role=='compiler' else 0)
                self.assertEqual(sealed['P']['C']['RAM'],b['ram'])
                self.assertEqual(sealed['P']['C']['ROOT'],C['ROOT'])
                self.assertEqual(sealed['P']['ROLE']['REFS'],P['ROLE']['REFS'])

    @unittest.skipUnless(os.environ.get('CLOSED_E231')=='1','requires approved original and linked E231 metadata')
    def test_donor_metadata(self):
        value=A['metadata'](A['bound'])
        self.assertEqual(value['inventory']['files_checked'],1986)
        self.assertEqual(value['seed'],C['SEED_FIELDS'])
        self.assertEqual(value['products'],C['PRODUCTS'])


if __name__=='__main__':unittest.main()
