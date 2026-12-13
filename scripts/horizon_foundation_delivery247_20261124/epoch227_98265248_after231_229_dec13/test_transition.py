"""Synthetic E227 transitions and an offline inverse against the genuine retained source."""
from pathlib import Path
from copy import deepcopy
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'transition.py'))
D,V,A,pin,sha=(T[k] for k in ('D','V','A','pin','sha'))
R=runpy.run_path(str(HERE/'registry.py'))


def prepared(name):
    p=V['phase'](name)
    state=D['folders'](name)[1]
    scope=pin(p['state']/'dispatch-scope.json','a'*64)
    services=A['render_units'](p,scope['sha256'])
    source={D['ACTOR']:(HERE/'dispatch.py').read_bytes(),D['GATE']:b'gate\n',D['CACHE']:b'cache\n'}
    new_scope=dict(actor=pin(state/'verify-private.py',sha(source[D['ACTOR']])),
                   gate=pin(state/'source_gate.py',sha(source[D['GATE']])),
                   cache=pin(state/'source_cache.py',sha(source[D['CACHE']])))
    service=services[p['dispatch']].encode()
    rows,plan=T['package'](p,scope,new_scope,Path('/stage'),source,service)
    seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(state),sealer_sha256=A['SEALER_SHA'],
              plan_sha256=sha(T['encode'](plan)),members=[dict(x,mode=format(x['mode'],'04o'),bytes=len(rows[x['name']][0])) for x in plan['members']],
              remote_mutations=False,r2_mutations=False,publication_authorized=False,replay_launch_authorized=False)
    return p,scope,service,rows,plan,seal


class Test(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((KeyError,AssertionError,TypeError,ValueError)):f(*args)
    def test_registry_edit_only(self):
        path=HERE.with_name('epoch231_99958116_enrollment_dec13')
        render=runpy.run_path(str(path/'render.py'))
        values,_=render['render'](runpy.run_path(str(path/'preflight.py'))['PREFLIGHT'])
        src=values[render['N']['VERIFY']]
        reg,actor,content,test=R['render'](src)
        self.assertEqual(actor,D['ACTOR'])
        self.assertEqual(sha(content.encode()),T['ACTOR_SHA'])
        self.assertEqual(test,dict(name=D['TEST'],ignored=False))
        self.assertEqual(reg.count(D['ACTOR']),2)
        self.reject(R['render'],reg)
        self.reject(R['render'],src.replace('fn after227v7(', 'fn foreign('))
    def test_both_phases_and_old_workers(self):
        for name in D['PHASES']:
            p,scope,prev,rows,plan,_=prepared(name)
            actor=str(D['folders'](name)[1]/'verify-private.py')
            self.assertEqual(D['stage'](actor),name)
            for wrong in (str(p['state']/'verify-private.py'),actor.replace('/verify','/../verify'),'./'+actor,actor+'x'):
                self.reject(D['stage'],wrong)
            new=rows[p['dispatch']][0].decode()
            self.assertEqual(new.count('ExecStart='),1)
            self.assertTrue(new.endswith('ExecStart=/usr/bin/python3 -IB '+actor+' dispatch '+sha(rows['dispatch-scope.json'][0])+'\n'))
            self.assertEqual([line for line in new.splitlines() if not line.startswith(('ExecStart=','ReadOnlyPaths='))],
                     [line for line in prev.decode().splitlines() if not line.startswith(('ExecStart=','ReadOnlyPaths='))])
            self.assertEqual(len(rows),5)
            self.assertNotIn(p['collect'],rows)
            for key in ('MemoryMax=1G','AllowedCPUs=45','RuntimeMaxSec=240','PrivateNetwork=yes','dispatch '+scope['sha256']):
                self.reject(T['render_service'],p,prev.replace(key.encode(),b'changed'),scope,'b'*64)
    def test_worker_command_identical(self):
        for name in D['PHASES']:
            p=V['phase'](name)
            worker=dict(actor=pin(p['state']/'verify-private.py',D['OLD_SHA']))
            admitted=pin(p['state']/'admission.json','a'*64)
            original=(Path(V['__file__'])).read_text()
            start=original.index("        opts=['AllowedCPUs=38-39'")
            code=original[start:original.index("    return dict(admission=",start)]
            argv=[]
            exec('if True:\n'+code,dict(V,p=p,scope=worker,admitted=admitted,run=lambda *args,**kw:argv.extend(args)))
            self.assertEqual(D['worker_command'](V,p,worker,admitted),argv)
            self.assertEqual(argv[-3:], [worker['actor']['path'],'verify',admitted['sha256']])
    def test_seal_rejects_member_drift(self):
        for name in D['PHASES']:
            _,_,_,rows,plan,seal=prepared(name)
            self.assertTrue(T['checked_seal'](seal,plan,rows))
            for key in ('publication_authorized','remote_mutations','r2_mutations','sealer_sha256','destination','plan_sha256'):
                self.reject(T['checked_seal'],dict(seal,**{key:'wrong'}),plan,rows)
            for key in ('mode','bytes','sha256','source','name'):
                bad=deepcopy(seal);bad['members'][0][key]='wrong'
                self.reject(T['checked_seal'],bad,plan,rows)
    def test_exchange_preserves_both_links(self):
        old=dict(device=8,inode=98,target='/old')
        new=dict(device=8,inode=20,target='/new')
        self.assertEqual(T['order'](old,new,old,new),'pending')
        self.assertEqual(T['order'](old,new,new,old),'exchanged')
        for k in old:
            self.reject(T['order'],old,new,new,dict(old,**{k:'foreign'}))
            self.reject(T['order'],old,new,dict(new,**{k:'foreign'}),old)
        for x in (dict(new,device=9),dict(new,inode=98),dict(new,target='/old')):
            self.reject(T['order'],old,x,old,x)
    def test_guard_must_be_current(self):
        reg=dict(main_pid=101,invocation_id='a'*32,guard_plan=pin('/plan','7'*64))
        owner=dict(invocation_id='a'*32,pid=101,cgroup='/system.slice/'+V['PRODUCER'],restarts=0,active='active',
                   sub='running',load_state='loaded',result='success')
        profile=dict(guard=pin('/guard','8'*64))
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',guard_sha256='8'*64,producer_stop_enabled=True,
            plan='/plan',plan_sha256='7'*64,producer=owner,producer_invocation_id='a'*32,worker_observation_error=None,
            root_physical_observation_error=None,trip_reason=None,root_physical_observation=dict(exceeds_budget=False),
            recorded_unix_seconds=100)
        T['healthy'](sample,reg,profile,100)
        for k in sample:
            self.reject(T['healthy'],dict(sample,**{k:'foreign'}),reg,profile,100)
        for t in (99,125):self.reject(T['healthy'],sample,reg,profile,t)


if __name__=='__main__':unittest.main()
