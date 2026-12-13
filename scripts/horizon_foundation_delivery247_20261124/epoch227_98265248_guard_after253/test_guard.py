"""In-memory tests over immutable source and closed JSON. No binaries, system or admission calls."""
from datetime import datetime
import ast
from pathlib import Path
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'common.py'))
E,B,H=C['E'],C['BRIDGE'],C['HISTORY']
M=runpy.run_path(str(HERE/'capacity.py'))
OLD=C['BASE']
PIN=C['pin']
R1037=PIN('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1037/completion.json',
 '052ca242a227263619ba31abafffcf2f9bb0e1df27d682ec3983dfee06cdd63c')


def read(r):
    assert Path(r['path']).suffix=='.json'
    return C['bound'](r)


def edit(r,**values):
    return lambda p: {**read(p),**values} if p==r else read(p)


def raw():
    return {k:(ROOT/k).read_bytes() for k in OLD['source_hashes']}


def render(blobs):
    return E['render'](blobs,OLD['source_hashes'],OLD['rendered_sha256'])


def donor_path():
    for root in [ROOT,Path('/home/ubuntu/.jetstreamer-private/foundation212-namespace-v1036-dec13')]:
        p=root/B['SOURCE']
        if p.is_dir():
            return p
    raise AssertionError('exact companion checkout is required')


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code=render(raw())
        cls.prereqs=read(C['PREREQS'])
        cls.active=read(H['DONOR'])
        cls.modules={n:(donor_path()/n).read_bytes() for n in B['ORIGINAL']}
        cls.helper=B['render'](cls.modules,C['CPUS'])
        cls.q=runpy.run_path(str(donor_path()/'staged253.py'))
        cls.refs=M['packet'](cls.q,read)

    def test_original_accepted_guard(self):
        C['prior'](check_binaries=False)
        self.assertEqual(self.active['source_hashes'],OLD['rendered_sha256'])
        self.assertEqual(self.active['commands'],C['commands'](E['D']['KIT']))
        self.assertEqual(self.active['source_inputs'],OLD['source_hashes'])
        for k,v in self.active['commands'].items():
            moved=[s.replace(str(E['D']['KIT']),str(E['KIT'])) for s in v]
            self.assertEqual(C['commands']()[k],moved)
        self.assertEqual(len(self.active['dependencies']),6)

    def test_original_drift(self):
        r=H['DONOR']
        validate=lambda reader:C['PREVIOUS']['previous'](reader,OLD,E,H,C['PREREQS'],C['suite'],C['commands'])
        for key in ('invocation_id','source_hashes','commands','compiler','dependencies','guard','selected_tests','pid1_success_cursor'):
            with self.subTest(key=key),self.assertRaises((AssertionError,TypeError)):
                validate(edit(r,**{key:None}))
        for k in ('cgroup_gone','pid1_success','manager','launch'):
            with self.subTest(key=k),self.assertRaises(AssertionError):
                validate(edit(self.active['verified_drain'],**{k:None}))

    def test_source_and_exact_selectors(self):
        self.assertEqual({n:C['sha'](v) for n,v in self.code.items()},C['METHOD']['rendered_sha256'])
        diff={n for n,v in self.code.items() if C['sha'](v)!=OLD['rendered_sha256'][n]}
        self.assertEqual(diff,{E['ENTRY'],E['SPLIT']})
        self.assertEqual(len(C['TESTS']),11)
        for n in C['TESTS']:
            self.assertEqual(self.code[E['SPLIT']].decode().count('fn '+n.split('::')[-1]+'()'),1)
        old=self.active['full_test_output']
        C['suite'](old,False)
        with self.assertRaises(AssertionError):C['suite'](old,True)
        mock=old.replace('87 passed','91 passed')+'\n'+''.join('test '+n+' ... ok\n' for n in E['NEW_TESTS'])
        C['suite'](mock,True)
        for n in C['TESTS']:
            with self.subTest(name=n),self.assertRaises(AssertionError):
                C['suite'](mock.replace(n,n+'_other'),True)

    def test_modified_inputs(self):
        for name,data in raw().items():
            with self.subTest(name=name),self.assertRaises(AssertionError):
                render({**raw(),name:data+b' '})
        with self.assertRaises(AssertionError):render(dict(raw(),extra=b'0'))

    def test_retry_roots(self):
        self.assertEqual(E['ROOT'].name,'qualification-227-v1625-retained-98265248-v2')
        self.assertEqual(E['PRODUCER'],'horizon-qualify-227-v1625-checkpoint-retained-98265248-v2.service')
        self.assertEqual(E['VISIBLE'],H['VISIBLE'])
        self.assertEqual(E['D']['PRODUCER'],H['UNIT'])
        p=self.code[E['SPLIT']].decode()
        for required in (str(E['VISIBLE']),str(E['ROOT']),str(E['FIXTURE']),str(E['RUNTIME']),
            'descriptor_pin(&output_fd)?.backing() == scope.home_output.backing()',
            'private.backing() == *pin','private.unique_mount_id != host.unique_mount_id',
            'visible.strip_prefix("/")?', 'check_alias(&mount_table','retry_worker_root'):
            self.assertIn(required,p)
        entry=self.code[E['ENTRY']].decode()
        self.assertIn('split227::retry_worker_root(&unit.cgroup, worker_root)?',entry)
        self.assertIn(H['UNIT'],entry)
        self.assertIn(E['PRODUCER'],entry)

    def test_incident(self):
        proof=H['check'](read)
        self.assertEqual(proof['original_invocation'],H['IID'])
        self.assertFalse(proof['checkpoint_credit'])
        self.assertFalse(proof['retirement_authorized'])
        for r,k,v in ((H['INCIDENT'],'reclaimed_bytes',1),(H['TERMINAL'],'terminal_checkpoint_verified',True),
            (H['TERMINAL'],'exit_status',0),(H['TERMINAL'],'private_output',{}),(H['TERMINAL'],'producer_drained',False),
            (H['LAUNCH'],'guard_plan',H['PROFILE']),(H['LAUNCH'],'run_root',str(E['ROOT'])),
            (H['LAUNCH'],'invocation_id',H['FAILED']),(H['PLAN'],'worker_root',str(E['ROOT'])),
            (H['PROFILE'],'guard_acceptance',H['PLAN'])):
            with self.subTest(key=k),self.assertRaises(AssertionError):H['check'](edit(r,**{k:v}))

    def test_budget(self):
        b=C['BUDGET']
        C['envelope'](b,self.prereqs)
        for k in ('archive_cap_bytes','home_cap_bytes','bootstrap_bytes','guard_memory_bytes','run_root','unit',
                  'scratch_bytes','scratch_trip_bytes','producer_memory_bytes','producer_cpus','excluded_siblings','visible_root'):
            with self.subTest(field=k),self.assertRaises(AssertionError):C['envelope'](dict(b,**{k:None}),self.prereqs)

    def test_compiler_paths(self):
        runner=runpy.run_path(str(HERE/'qualify.py'))
        build=runpy.run_path(str(HERE/'build.py'))
        for k in ('CPUS','UNIT','RAM','KIT'):
            self.assertEqual(build[k],runner[k])
            self.assertEqual(build[k],C[k])
        self.assertEqual((runner['CPUS'],runner['RAM'],runner['TMP'],runner['DISK'],runner['DURATION']),
            ({38,39},4<<30,512<<20,128<<20,180))
        self.assertEqual(len(C['SEALED']),22)
        for n in C['PREPARED']:
            path=HERE/n
            if path.suffix=='.py':ast.parse(path.read_bytes())
            else:self.assertTrue(path.is_file())
        recipe=C['recipe'](ROOT,'2'*40,PIN(C['KIT']/'source-publication.json','1'*64))
        self.assertEqual(recipe['donor_acceptance'],H['DONOR'])
        self.assertEqual(recipe['prior_failure'],H['check'](read))
        self.assertEqual(recipe['selected_test_commands'],[['/tmp/guard-tests',n,'--exact','--test-threads=1'] for n in C['TESTS']])
        self.assertTrue(all(Path(v['path']).parent==E['KIT'] for v in recipe['sources'].values()))

    def test_linked_sources(self):
        self.assertEqual([k for k,v in self.helper.items() if v!=self.modules[k]],['reconcile.py'])
        self.assertEqual(self.helper['reconcile.py'].replace(b'CPUS={38,39}',b'CPUS={20,21}'),self.modules['reconcile.py'])
        for n in B['ORIGINAL']:
            with self.subTest(module=n),self.assertRaises(AssertionError):
                B['render']({**self.modules,n:self.modules[n]+b' '},C['CPUS'])
        for cpus in ({1},{38,40},{38,39,102}):
            with self.subTest(cpus=cpus),self.assertRaises(AssertionError):B['render'](self.modules,cpus)

    def test_real_staged_owner_and_controls(self):
        p=self.refs['staged'];q=self.q
        verified=q['delivery'](p,read)
        self.assertEqual(verified['owner']['InvocationID'],M['INV'])
        self.assertEqual(verified['owner']['MemoryMax'],str(32<<30))
        for k in ('native','fleet'):
            a=read(p[k])
            self.assertEqual(q['receipt'](k,p,a,read,None),a['invocation_id'])
            q['sealed253'](k,a,read)
        self.assertEqual(read(p['release'])['roster']['sha256'],M['NATIVE_SHA'])
        self.assertEqual(len(read(p['registry'])['selectors']),217)
        for k,v in [('unit','wrong'),('invocation_id','a'*32),('evidence',[])]:
            with self.subTest(k=k),self.assertRaises(AssertionError):
                M['packet'](q,edit(p['claim'],**{k:v}))

    def test_saved_1037_and_headroom(self):
        q=self.q['Q'];c=read(R1037)
        obs=read(c['observer'])
        at=q['timestamp'](obs['recorded_at_utc'])
        deadline=q['report_fields'](R1037,self.q['ORIGINAL'],c,obs,read(c['fleet']),read(c['configuration']),read,at)
        self.assertEqual(M['deadline'](deadline,at,180),at+1800)
        self.assertEqual(M['deadline'](deadline,at+1529,180),at+1800)
        for ts in (at-1,at+1530,at+1801):
            with self.subTest(ts=ts),self.assertRaises(AssertionError):M['deadline'](deadline,ts,180)


if __name__=='__main__':unittest.main()
