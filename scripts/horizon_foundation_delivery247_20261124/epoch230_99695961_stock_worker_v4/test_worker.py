"""Pure source and metadata tests with no kernel, system manager, payload or compiler invocation."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import ast
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
C,T,I,P,E,J=(A[n] for n in ('C','T','I','P','E','ISO'))
X=C['X']
V3=runpy.run_path(str(C['V3']/'admit.py'))
OLD=runpy.run_path(str(C['V3']/'test_worker.py'))
STATUS='Uid: 1000 1000 1000 1000\nGid: 1000 1000 1000 1000\nNoNewPrivs: 1\n'+''.join(k+': 0\n' for k in J['FIELDS'])
TRACE=f"5 2 0:246 / {T['BASE']} rw,nosuid,nodev,noexec - tmpfs tmpfs rw,noswap,size=1024k"
WORK='6 2 0:247 / /work rw,nosuid,nodev - tmpfs tmpfs rw,noswap,size=20971520k'
TABLE=TRACE+'\n'+WORK


def fixture():
    mount=OLD['model']()[0]['mount']
    owner=dict(InvocationID='3'*32,Id=C['unit']('fixture'),MainPID='120')
    host=dict(**J['HOST'],mount_id=2,namespace=dict(device=5,inode=1))
    proof=dict(identity=J['identity'](STATUS),table=J['table'](TABLE,T),initially_empty=True,work_empty=True)
    permit=dict(isolation=proof,trace_mount=mount,host_mount=host,owner=owner,unit=owner['Id'],
                private_namespace=mount['namespace'],authorized=125)
    admission=dict(role='fixture',fixture=None,host_mount=host,boot=P['BOOT'],binding='b',seal='s',pricing=A['binding']('replay'))
    entry=C['pin'](C['state']('fixture')/'admission.json','4'*64)
    mark=J['fixture_result'](T|dict(snapshot=lambda *a:None),entry,permit,mount)
    return mark,admission,entry,permit,owner


def flat():
    kit=Q['generated']()|{n:(HERE/n).read_bytes() for n in C['DIRECT']}
    controls={C['CONTROL']/n:raw for n,raw in kit.items()}
    for name in ('contract.py','evidence.py','pricing.py','admit.py','build.py'):
        controls[C['ORIGINAL']/name]=(C['ACTIVE']/name).read_bytes()
    controls[C['ORIGINAL']/'operator_io.py']=Path(I['__file__']).read_bytes()
    for name in ('window.py','contract.py','role229.py','peer229.py','fit.py'):
        controls[C['PREV']/name]=(C['PREVIOUS']/name).read_bytes()
    return controls


def funcs(path):
    source=path.read_bytes()
    if path==C['V3']/'admit.py':
        # The V3 plan used the receipt's string mode. Only the plan token may differ.
        assert source.count(b"mode='0555'")==1
        source=source.replace(b"mode='0555'",b"mode=0o555")
    return {f.name:ast.dump(f) for f in ast.parse(source).body if isinstance(f,ast.FunctionDef)}


class Tests(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(J['identity'](STATUS)['uid'],1000)
        for k in J['FIELDS']:
            with self.assertRaises(AssertionError):J['identity'](STATUS.replace(k+': 0',k+': 40'))
        for k in ('Uid: 1000','Gid: 1000','NoNewPrivs: 1'):
            with self.assertRaises(AssertionError):J['identity'](STATUS.replace(k,k.split(':')[0]+': 0'))

    def test_end_to_end_mount(self):
        self.assertEqual(J['table'](TABLE,T)['work_mount_id'],6)
        for p in J['BAD']:
            for target in (TRACE,WORK):
                with self.assertRaisesRegex(AssertionError,'propagation fields'):
                    J['table'](TABLE.replace(target,target.replace(' - ',' '+p+'72 - ')),T)
        for bad in [TRACE,WORK,TABLE.replace('0:247','0:246'),TABLE.replace('6 2','5 2'),TABLE.replace(' - tmpfs',' - ext4'),
                    TABLE.replace('noswap','swap'),TABLE.replace('nodev','dev'),TABLE.replace('noexec','exec'),
                    TABLE+'\n'+WORK.replace('6 2','7 2').replace('/work','/other'),
                    TABLE+'\n'+TRACE.replace('5 2','9 2').replace(str(T['BASE']),'/alias'),
                    TABLE+'\n7 2 0:66 / /work/x ro - tmpfs tmpfs rw']:
            with self.assertRaises((AssertionError,ValueError)):J['table'](bad,T)

    def test_disjoint_host(self):
        row,a,_,_,_=fixture()
        proof,m,h=row['proof'],row['mount'],a['host_mount']
        self.assertTrue(J['verify'](proof,m,h))
        for key in ('mount_id','device','inode','namespace'):
            with self.assertRaises(AssertionError):J['verify'](proof,m,h|{key:m[key]})
        for f in ('initially_empty','work_empty'):
            with self.assertRaises(AssertionError):J['verify'](proof|{f:False},m,h)
        for key,value in [('propagation','slave'),('aliases',1),('work_device',m['dev']),('work_mount_id',m['mount_id'])]:
            with self.assertRaises(AssertionError):J['verify'](proof|dict(table=proof['table']|{key:value}),m,h)

    def test_receipt(self):
        m,a,r,p,o=fixture()
        verify=A['fixture_marker']
        verify(m,a,r,p,o)
        for key,val in [('compiler_started',True),('empty_trace',False),('invocation_id','4'*32),('payload_opened',True),
                        ('publication_authorized',True),('replay_admitted',True),('worker_output',1),('proof',{})]:
            with self.assertRaises(AssertionError):verify(m|{key:val},a,r,p,o)
        with self.assertRaises(AssertionError):verify(m,a,r,p,o|dict(InvocationID='5'*32))
        with self.assertRaises(AssertionError):verify(m,a|dict(fixture=r),r,p,o)

    def test_fixture_drain(self):
        m,a,r,p,o=fixture()
        folder=C['state']('fixture')
        records={'exit.json':dict(unit=o['Id'],exit=0,admission=r,output='output',stderr='stderr.log')}
        cursor={'__REALTIME_TIMESTAMP':'136000000','__CURSOR':'pid1fixture'}
        def save(path,doc,*owner):
            assert path.name not in records
            records[path.name]=doc
            return path.name
        data=dict(matching_mounts=[],consumers=[],namespace_handles=[],namespace_pids=[])
        io=dict(success=lambda *args:cursor,closed=lambda u:u==o['Id'],ref=lambda p:p.name,
                read=lambda r:records[r],save=save,identity=lambda p:dict(uid=0,gid=1000,mode=0o440),
                no_consumers=lambda *args:data)
        def issue(finish):
            return A['accept_fixture'](r,a,'permit',p,o,dict(deadline=200),'output',m,finish)
        with patch.dict(I,io),patch.dict(J,host=lambda t:a['host_mount']),patch.object(Path,'exists',return_value=False),patch('os.path.lexists',return_value=False):
            self.assertEqual(issue(True),'accepted.json')
            self.assertEqual(issue(False),'accepted.json')
            self.assertEqual(records['accepted.json']['drain'],'verified-drain.json')
            records['verified-drain.json']['namespace_scan']['consumers'].append('foreign')
            with self.assertRaises(AssertionError):issue(False)
            with patch.dict(I,closed=lambda _:False):
                with self.assertRaises(AssertionError):issue(False)

    def test_properties(self):
        self.assertEqual(A['properties']('worker'),V3['properties']()+['PrivateMounts=yes','MountFlags=private'])
        self.assertEqual(A['properties']('fixture'),[x.replace('RuntimeMaxSec=1200','RuntimeMaxSec=90') for x in A['properties']('worker')])
        self.assertEqual(C['RAM'],(24<<30)+(256<<20))
        self.assertEqual(C['PHYSICAL'],{12,13,14,15,76,77,78,79})
        for role,limit in [('fixture',90),('worker',1200)]:
            self.assertEqual(A['runtime'](C['unit'](role),lambda *_:'t '+str(limit*10**6)),limit*10**6)
            with self.assertRaises(AssertionError):A['runtime'](C['unit'](role),lambda *_:'t 0')
            self.assertNotIn(C['unit'](role),(X['UNIT'],C['F']['UNIT']))

    def test_retained_worker_mode_contract(self):
        folder=Path('/offline')
        dest=folder/'retained'
        binary=C['pin'](folder/'worker','1'*64)
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),
                  members=[dict(name=C['WORKER'],source=binary['path'],sha256=binary['sha256'],mode=0o555)])
        member=dict(name=C['WORKER'],mode='0555',sha256=binary['sha256'],bytes=17)
        receipt=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(dest),
                     sealer_sha256=C['SEALER_HASH'],plan_sha256='2'*64,members=[member],
                     replay_launch_authorized=False,publication_authorized=False,remote_mutations=False,r2_mutations=False)
        records={folder/'handback-plan.json':plan,dest/'deployment-seal-receipt.json':receipt}
        refs={C['SEALER']:C['pin'](C['SEALER'],C['SEALER_HASH']),dest/C['WORKER']:C['pin'](dest/C['WORKER'],'1'*64),
              folder/'handback-plan.json':C['pin'](folder/'handback-plan.json','2'*64),
              dest/'deployment-seal-receipt.json':C['pin'](dest/'deployment-seal-receipt.json','3'*64)}
        io=dict(ref=refs.__getitem__,read=lambda r:records[Path(r['path'])],
                identity=lambda p:dict(uid=0,gid=0,mode=0o555,size=17))
        files=[dest/C['WORKER'],dest/'deployment-seal-receipt.json',dest/'SHA256SUMS']
        with patch.dict(I,io),patch.object(Path,'iterdir',return_value=files),patch('subprocess.run') as run:
            self.assertEqual(A['retain'](folder,binary,False)['binary'],refs[dest/C['WORKER']])
            with patch.dict(plan['members'][0],mode='0555'):
                with self.assertRaises(AssertionError):A['retain'](folder,binary,False)
            with patch.dict(member,mode=0o555):
                with self.assertRaises(AssertionError):A['retain'](folder,binary,False)
            run.assert_not_called()

    def test_original_code(self):
        for op,names in [('build.py',('fs','qualified','writable_environment')),
                         ('admit.py',('manager','inert','check_result','split','retain','lease'))]:
            new,old=funcs(HERE/op),funcs(C['V3']/op)
            for name in names:self.assertEqual(new[name],old[name])
        body=funcs(HERE/'build.py')['fixture']
        for forbidden in ('qualified','materialize','subprocess','writable_environment','cargo','retained'):
            self.assertNotIn(forbidden,body)
        self.assertEqual(C['GENERATED']['trace.py'],X['FILES']['trace.py'])

    def test_flat_sources(self):
        controls=flat()
        def load(p):
            filename=Path(p)
            scope={'__file__':str(filename),'__name__':'<metadata>'}
            exec(compile(controls[filename],str(filename),'exec'),scope)
            return dict(scope)
        with patch.object(runpy,'run_path',load),patch.object(Path,'read_bytes',lambda f:controls[f]),patch.object(Path,'resolve',lambda f,**kw:f):
            actor=load(C['CONTROL']/'admit.py')
            worker=load(C['CONTROL']/'build.py')
            self.assertEqual(worker['BASE'],C['ORIGINAL'])
            for phase in ('replay','after'):
                for role,need in [('fixture',180),('worker',1380)]:
                    q=actor['pricing'](phase,role)
                    self.assertEqual(q['C']['ROOT'],C['ROOT'])
                    self.assertEqual(q['C']['LIMIT'],C['duration'](role))
                    self.assertEqual(q['ROLE']['REFS'],P['ROLE']['REFS'])
                    self.assertEqual(actor['properties'](role),A['properties'](role))
                    q['fresh'](dict(recorded_unix_seconds=1800-need-3),dict(sample=0,deadline=1800),1800-need-1)
                    with self.assertRaises(AssertionError):
                        q['fresh'](dict(recorded_unix_seconds=1800-need-3),dict(sample=0,deadline=1800),1800-need)
                    self.assertEqual('POST' in q,phase=='after')
            controls[C['CONTROL']/'fit.py']+=b' '
            with self.assertRaises(AssertionError):actor['pricing']('after','worker')
            with self.assertRaises(AssertionError):actor['pricing']('wrong','worker')

    @unittest.skipUnless(os.environ.get('CLOSED_V3')=='1','Requires approved historical V3 metadata')
    def test_prior_refusal(self):
        docs=X['evidence'](I)
        proof=X['check'](**docs)
        self.assertEqual(proof['refusal'],X['DRAIN'])
        for key,field,bad in [('d','compiler_started',True),('d','physically_drained',False),('d','scans',[]),
            ('d','mountinfo_retained',True),('a','seal',{}),('d','invocation_id','9'*32),('b','members',{}),
            ('s','destination','/foreign'),('f','exit',0),('a','unit','old'),('d','trace_created',True)]:
            changed=deepcopy(docs)
            changed[key][field]=bad
            with self.assertRaises(AssertionError):X['check'](**changed)
        with self.assertRaises(AssertionError):X['check'](**(docs|dict(stderr='other')))


if __name__=='__main__':unittest.main()
