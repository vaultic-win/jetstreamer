"""No service, real filesystem evidence or process observations."""
import ast
from copy import deepcopy
import hashlib
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'active212.py'))
H=HERE.with_name('epoch264_114156709_after212_dispatch_v2')
T=runpy.run_path(str(HERE.with_name('epoch212_91692166_joint_compilers_v2')/'test_flat.py'))
KEYS=G['KEYS']
SHA=[s*64 for s in '1234']
REFS=G['arguments'](*SHA)
U,W,GUARD=[G[k] for k in ('UNIT','TERMINAL','GUARD')]


def fixture():
    def owner(unit,cpu,pid,ram):
        return dict(process_start_ticks=799,systemd=dict(Id=unit,MainPID=str(pid),ControlGroup='/system.slice/'+unit,
             ActiveState='active',SubState='running',NRestarts='0',MemoryMax=str(ram<<30),MemorySwapMax='0',
             AllowedCPUs=cpu,InvocationID=str(pid)[0]*32))
    owners={U:owner(U,'20-23',4321,144),W:owner(W,'25',5432,2)}
    g=dict(unit=GUARD+'.service',timer=GUARD+'.timer',timer_invocation_id='7'*32,plan='guard',
           retained_guard_sample='original',producer=deepcopy(owners[U]['systemd']),
           latest_guard_sample=G['pin'](G['STATE']/'guard-receipts'/('sample-'+'a'*32+'.json'),'c'*64))
    c=dict(owners=owners,periodic_guards={'212':g},active_hourly_212_registration=REFS['registration'])
    live=dict(registration=REFS['registration'],timer='7'*32,invocation='4'*32,pid=4321,ticks=799,
              watcher_manager=deepcopy(owners[W]['systemd']),guard='guard',first_guard='original')
    return c,live


class Active(unittest.TestCase):
    def test_exact_bindings(self):
        G['check_refs'](REFS)
        for x in ['0'*64,'1'*64,G['J']['ACTUAL'][0],None]:
            with self.assertRaises(AssertionError):G['arguments'](*SHA[:3],x)
        for k in KEYS:
            with self.assertRaises(AssertionError):G['check_refs'](dict(REFS,**{k:dict(REFS[k],path='foreign')}))

    def test_flat(self):
        files={**T['K']['helpers'](),**{p.name:p.read_bytes() for p in HERE.glob('*.py') if p.name=='active212.py' or p.name.startswith('retry_')}}
        g=T['load_virtual'](Path('/mock'),files,'active212.py')
        self.assertEqual(g['arguments'](*SHA),REFS)
        self.assertEqual(g['TR']['PREVIOUS_REF'],G['TR']['PREVIOUS_REF'])
        self.assertEqual(g['TR']['OLD_GATE']['NEW'],G['J']['TR']['NEW'])
        self.assertEqual(g['P']['CPUS'],{8,9,10,11})
        g['live_owner'](*fixture())

    def test_operators(self):
        for k in ('source_gate','dispatch','account_controller','account_controller_v1'):
            self.assertEqual((HERE/f'retry_{k}.py').read_bytes(),(H/f'{k}.py').read_bytes())
        code=(H/'transition_runner.py').read_bytes()
        self.assertEqual(hashlib.sha256(code).hexdigest(),G['WRITER'])
        original={n.name:ast.dump(n) for n in ast.parse(code).body if isinstance(n,ast.FunctionDef)}
        flat=(HERE/'retry_transition.py').read_text().replace("('retry_'+name)","name")
        flat=flat.replace('"retry_dispatch.py"','"dispatch.py"').replace('"retry_source_gate.py"','"source_gate.py"')
        flat=flat.replace(repr(G['WRITER']),'sha(Path(__file__).read_bytes())')
        actual={n.name:ast.dump(n) for n in ast.parse(flat).body if isinstance(n,ast.FunctionDef)}
        self.assertEqual(actual,{k:original[k] for k in actual})
        self.assertNotIn('install',actual)

    def test_live_owner(self):
        G['live_owner'](*fixture())
        for k in ('ticks','pid','timer','invocation','registration','guard','first_guard'):
            c,a=fixture()
            with self.assertRaises(AssertionError):G['live_owner'](c,dict(a,**{k:0}))
        for unit in (U,W):
            for k in ('MemoryMax','MemorySwapMax','MainPID','InvocationID','AllowedCPUs','ControlGroup','ActiveState'):
                c,a=fixture()
                c['owners'][unit]['systemd'][k]='33'
                with self.assertRaises(AssertionError):G['live_owner'](c,a)

    def test_fleet_subset(self):
        c,a=fixture()
        m=c['owners'][U]['systemd']
        r=REFS['registration']
        row=dict(epoch=212,launch_receipt=r['path'],launch_receipt_sha256=r['sha256'],producer=m)
        fleet=dict(active=[dict(epoch=253),row,dict(epoch=264)],unit_census={U:m})
        obs=dict(diagnostic_replays=[dict(range='212-212',producer_unit=U,expected_producer_invocation_id='4'*32,status='observed')])
        before=deepcopy(fleet)
        left=G['sampled_owner'](fleet,obs,a)
        self.assertEqual([r['epoch'] for r in left['active']],[253,264])
        self.assertEqual(before,fleet)
        row['launch_receipt_sha256']='b'*64
        with self.assertRaises(AssertionError):G['sampled_owner'](fleet,obs,a)


if __name__=='__main__':unittest.main()
