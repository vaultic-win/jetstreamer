"""Read approved E266 small receipts and simulate the two flat packages in memory."""
import ast, copy, hashlib, json, runpy, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
I=P['I']
C=I['CONTRACT']
G=I['GATE']
BAD=(AssertionError,ValueError,KeyError)

def virtual(kit,files):
    def read(path):
        assert path.parent==kit,path
        return files[path.name]
    def load(name):
        frame=dict(__file__=str(name),__name__='offline')
        exec(compile(read(Path(name)),str(name),'exec'),frame)
        return frame
    with patch.object(Path,'read_bytes',read),patch.object(Path,'resolve',lambda p,**kw:p),patch('runpy.run_path',load),patch('subprocess.run',side_effect=AssertionError),patch('subprocess.check_output',side_effect=AssertionError):
        gate=load(kit/'admission_gate.py')
        return gate['ops']()

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('subprocess.run',side_effect=AssertionError),patch('subprocess.check_output',side_effect=AssertionError):
            cls.kits=P['render'](C['source_report'],C['source_revision'],P['TREE'])

    def test_exact_imports(self):
        for kit,files in self.kits.values():
            ops=virtual(kit,files)
            j=ops['controls']
            self.assertEqual(j.P['CPUS'],{60,61})
            self.assertEqual(j.B['LAUNCH_IID'],'c3bb745e256642c9a1d7aa581ce7c88f')
            self.assertEqual(j.arguments(*j.ACTUAL),I['bound'](C['admission'])['controls'])
            self.assertEqual(j.IID,'bcb86734f1ec4934bb6cd2bdb0bdc839')
            self.assertEqual(ops['KIT'],Path(C['acceptance']['path']).parent)
            self.assertEqual(ops['FIT']['PROJECT_SHA'],C['source_members']['account_controller.py'])

    def test_mutate_all_sixteen_control_operators(self):
        for kit,files in self.kits.values():
            rows=json.loads(files['package.json'])['source_members']
            G['operator_members'](rows)
            for name in C['control_sources']:
                for key in ('source_path','sha256'):
                    m=copy.deepcopy(rows)
                    m[name][key]='a'*64
                    with self.subTest(name=name,key=key),self.assertRaises(BAD):G['operator_members'](m)

    def test_reject_relabelled_bindings(self):
        r=G['request'](C['source_report'])
        for name in ('qualified','dispatch','handoff','fleet','native','release','report'):
            change=copy.deepcopy(r)
            change[name]['sha256']='a'*64
            with self.subTest(name=name),self.assertRaises(BAD):I['control_metadata'](dict(controls=change))
        for value in ('','0'*64,'a'*63,'A'*64):
            with self.assertRaises(BAD):G['request'](C['source_report'],value)

    def test_boundaries_and_stale_fit(self):
        j=virtual(*self.kits['eof'])['controls']
        basis=dict(recorded_unix_seconds=1000)
        j.fresh(basis,1089)
        for num in (999,1090):
            with self.assertRaises(BAD):j.fresh(basis,num)
        pair=dict(deadline='1970-01-01T01:00:00Z')
        self.assertEqual(G['deadline'](pair,3419),3600)
        with self.assertRaises(BAD):G['deadline'](pair,3420)

    def test_five_phases_require_actual_execution(self):
        for kind in ('skip','argv','result','phase','ignore','metadata','fake'):
            def reader(ref):
                doc=I['bound'](ref)
                if ref in (C['acceptance'],C['build']):
                    rows=doc['command_results']
                    if kind=='skip':rows.pop(2)
                    if kind=='argv':rows[2]['argv'].remove('--ignored')
                    if kind=='result':rows[2]['exit_code']=1
                    if kind=='phase':rows[2]['phase']='tests'
                    if kind=='ignore':doc['test_output']=rows[1]['stdout']=doc['test_output'].replace('13 passed','12 passed')
                    if kind=='metadata':doc['actual_metadata_test_output']=rows[2]['stdout']=''
                    if kind=='fake':doc['actual_source_validation_output']=rows[4]['stdout']=''
                return doc
            with self.subTest(kind=kind),self.assertRaises(BAD):I['N']['source_qualification'](reader)

    def test_boot_scope_not_pid1_read_from_dropped_actor(self):
        for kit,files in self.kits.values():
            for filename in ('fixture.py','mount_namespace.py'):
                f=ast.parse(files[filename])
                for node in f.body:
                    if isinstance(node,ast.FunctionDef) and node.name in ('inside','bootstrap'):
                        self.assertNotIn('/proc/1/',ast.unparse(node))
            body=files['fixture.py'].decode()
            self.assertIn("host_namespace=helper['namespace_identity']('/proc/1/ns/mnt')",body)
            self.assertIn("guard_cursor=closed(GUARD,sample['guard_invocation_id'],gate)",body)
            self.assertIn("producer_cursor=closed(UNIT,owner['InvocationID'],gate)",body)
            self.assertIn("gate['prestart'](controls,basis)",body)
    def test_reconcile_smt_and_held_owner_charges(self):
     J=vars(virtual(*self.kits['workerless'])['controls'])
     reg=J['UNIT'];units=[reg,J['Q']['UNIT'],J['B']['UNIT']]
     owners={u:dict(systemd=dict(Id=u,MemoryMax='100',MemorySwapMax='0',AllowedCPUs=cpu),memory_current_bytes=10)
             for u,cpu in zip(units,['20-23','28-31','48-51'],strict=True)}
     c=dict(observer=1,fleet=2)
     cap=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,protected_226_suffix_state='verified-closed',
              combined_host_and_periodic_memory_reserve_bytes=10,checkpoint_227_controller_memory_bytes=0,
              required_hard_memory_bytes=310,required_remaining_memory_bytes=280,host_total_memory_bytes=800,
              available_memory_bytes=600,available_disk_bytes=500,required_disk_bytes=300)
     basis=dict(c,schema='foundation-active-capacity-census-v1',completion=1,owners=owners,verification_handoffs={},
      periodic_guards={'212':dict(unit='guard212'),'264':dict(unit='guard264')},capacity=cap,
      publication_authorized=False,admission_issued=False,remote_mutations=False,r2_mutations=False,candidate_held=False,
      checkpoint_227_controllers=[])
     fit=dict(owners=sorted(units),guards=['guard212','guard264'],held_mounts={'held':dict(active=False,application_ram_bytes=30)},
      cpus=[60,61],siblings=[124,125],auxiliary={},held_and_auxiliary_ram_bytes=30,registered_controller_227=None,
      ram_bytes=50,persistent_bytes=40,extra_266_disk=10,margins=dict(hard_ram=410,available_ram=240,disk=150))
     def check(b,f):
         def offline(path):
             assert Path(path)==self.kits['workerless'][0]/'incident.py'
             return J['I']
         with patch('runpy.run_path',offline):
             J['P']['reconcile'](b,f,1,lambda _:c,{60,61},50,40)
     check(basis,fit)
     for key,value in [('owners',sorted(units[:2])),('guards',['guard264']),('held_and_auxiliary_ram_bytes',0),
                       ('siblings',[124]),('margins',dict(fit['margins'],hard_ram=440))]:
      with self.assertRaises(BAD):check(basis,dict(fit,**{key:value}))
     for cpu in ['60','61','124','125','123-126']:
      bad=copy.deepcopy(basis);bad['owners'][reg]['systemd']['AllowedCPUs']=cpu
      with self.assertRaises(BAD):check(bad,fit)

if __name__=='__main__':unittest.main()
