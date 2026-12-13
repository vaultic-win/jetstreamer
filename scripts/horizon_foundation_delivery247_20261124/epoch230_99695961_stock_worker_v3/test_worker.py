"""Source and exact synthetic store tests. No process or mount fixtures."""
import ast,copy,hashlib,json,os,runpy,struct,unittest
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'admit.py'))
C,T,I,P,E=(A[n] for n in ('C','T','I','P','E'))
F=C['F']
OLD=runpy.run_path(str(C['PREVIOUS']/'timed.py'))
N=HERE.with_name('epoch230_99695961_native_review')
TRIAL=runpy.run_path(str(N/'trial.py'))
SIGNED=(N/'signed-review.json').read_bytes()


def synthetic_hash(data):
    """Single short BLAKE3 chunk, solely for the 89/105-byte synthetic account test."""
    assert len(data) in (89,105)
    mask=(1<<32)-1
    iv=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
    chain=iv
    for i in range(2):
        part=data[i*64:i*64+64]
        v=chain+iv[:4]+[0,0,len(part),1 if i==0 else 10]
        m=struct.unpack('<16I',part.ljust(64,b'\x00'))
        def rot(x,r):return ((x>>r)|(x<<(32-r)))&mask
        def mix(a,b,c,d,x,y):
            for word,r,s in [(x,16,12),(y,8,7)]:
                v[a]=(v[a]+v[b]+word)&mask
                v[d]=rot(v[d]^v[a],r)
                v[c]=(v[c]+v[d])&mask
                v[b]=rot(v[b]^v[c],s)
        for _ in range(7):
            for j in range(4):mix(j,j+4,j+8,j+12,m[2*j],m[2*j+1])
            for j in range(4):mix(j,4+(j+1)%4,8+(j+2)%4,12+(j+3)%4,m[8+2*j],m[9+2*j])
            m=[m[j] for j in (2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8)]
        chain=[v[j]^v[j+8] for j in range(8)]
    return struct.pack('<8I',*chain)


def leaves():
    keys=T['keyset'](SIGNED)
    d={}
    for index,k in enumerate(keys):
        token=index==8
        owner=TRIAL['decode32']('BPFLoader2111111111111111111111111111111111') if token else bytes(32)
        body=struct.pack('<QQQ',1089991680 if token else 2000000,99695960,1)
        d[k]=synthetic_hash(body+(bytes(16)+b'\1' if token else b'\0')+owner+k)
    assert TRIAL['b58'](d[keys[8]])==E['SYNT'][2]
    return b''.join(k+v for k,v in sorted(d.items()))


def model():
    mount=dict(device=246,dev='0:246',inode=1,namespace=dict(device=5,inode=2),mount_id=5,kind='tmpfs',
               uid=1000,gid=1000,mode=0o700,size=1<<20,root=str(T['BASE']),flags=sorted(T['FLAGS']))
    permit=dict(private_namespace=mount['namespace'],host_directory=dict(device=66305,inode=99),trace_mount=mount)
    data=leaves()
    stamp=dict(uid=1000,gid=1000,mode=0o400,links=1,device=246,size=640,inode=8,ctime_ns=5,mtime_ns=5)
    leaf=dict(path=str(T['LEAVES']),stamp=stamp,sha256=T['sha'](data),data_hex=data.hex(),command_index=14)
    row=dict(mount=mount,initially_empty=True,unchanged_after_stdio=True,synthetic_only=True,
             historical_cause_proven=False,leaf=leaf)
    return row,permit


class Proof(unittest.TestCase):
    def test_synthetic_oracle(self):
        b=leaves()
        self.assertEqual(T['sha'](b),'cede123d61c70487bb39bd6975cc052cb43152900a03e09f9eb6cbc3689b5f3c')
        self.assertEqual(TRIAL['b58'](TRIAL['merkle'](TRIAL['rows'](b))),E['SYNT'][0])
        r=T['validate'](*model(),SIGNED,TRIAL,E['SYNT'])
        self.assertEqual((r['count'],r['without_token'],r['historical_cause_proven']),(10,9,False))

    def test_changed_trace(self):
        row,permit=model()
        def reject(r):
            with self.assertRaises(AssertionError):T['validate'](r,permit,SIGNED,TRIAL,E['SYNT'])
        for key,val in [('synthetic_only',False),('unchanged_after_stdio',False),('historical_cause_proven',True),
                        ('initially_empty',False),('mount',{})]:
            reject(row|{key:val})
        leaf=row['leaf']
        for key,val in [('path','foreign'),('command_index',15),('sha256','1'*64),('data_hex','00'*640)]:
            reject(row|dict(leaf=leaf|{key:val}))
        for key,val in [('uid',0),('links',2),('size',641),('device',7),('mode',0o600),('inode',0)]:
            reject(row|dict(leaf=leaf|dict(stamp=leaf['stamp']|{key:val})))
        with self.assertRaises(AssertionError):T['validate'](row,permit,SIGNED+b' ',TRIAL,E['SYNT'])
        with self.assertRaises(AssertionError):T['validate'](row,permit,SIGNED,TRIAL,E['SYNT'][::-1])

    def test_missing_repeated_or_wrong_key(self):
        b=leaves()
        keys=T['keyset'](SIGNED)
        nominal=TRIAL['decode32'](E['SYNT'][2])
        for value in (b[64:],b+b'\0',b[64:128]+b[64:],b[64:128]+b[:64]+b[128:],bytes(32)+b[32:]):
            with self.assertRaises(AssertionError):T['discriminate'](value,keys,nominal)
        with self.assertRaises(AssertionError):T['discriminate'](b,keys,bytes(32))

    def test_mount(self):
        line=f"5 2 0:246 / {T['BASE']} rw,nosuid,nodev,noexec - tmpfs tmpfs rw,noswap,size=1024k"
        self.assertEqual(T['mount_record'](line)['dev'],'0:246')
        for bad in [line+'\n'+line,line.replace('tmpfs','ext4'),line.replace(' - ',' shared:1 - '),
                    line.replace('nodev','dev'),line.replace('noswap','swap'),line.replace('noexec','exec'),
                    line+'\n'+line.replace(str(T['BASE']),str(T['TRACE']))]:
            with self.assertRaises((AssertionError,ValueError)):T['mount_record'](bad)
        row,permit=model()
        for name,v in [('device',66305),('uid',0),('size',2<<20),('mode',0o777),('namespace',{})]:
            with self.assertRaises(AssertionError):
                T['private'](row['mount']|{name:v},permit['private_namespace'],permit['host_directory'])

    def test_admission(self):
        self.assertEqual(A['properties'](),OLD['properties']()+[T['TMPFS']])
        self.assertEqual(A['P']['ROLE']['REFS'],OLD['P']['ROLE']['REFS'])
        self.assertEqual(A['C']['BACKEND'],OLD['C']['BACKEND'])
        self.assertNotEqual(C['unit']('worker'),F['UNIT'])
        self.assertEqual(A['runtime'](C['unit']('worker'),lambda *_:'t 1200000000'),1200*10**6)
        self.assertEqual(P['C']['ROOT'],C['ROOT'])
        self.assertEqual(C['RAM'],(24<<30)+(256<<20))
        for f in (C['window'],P['C']['window']):
            f(2800,1419)
            with self.assertRaises(AssertionError):f(2800,1420)

    def test_unchanged_command_body(self):
        def functions(path):return {n.name:n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef)}
        old=functions(C['ACTIVE']/'build.py')
        new=functions(HERE/'build.py')
        for n in ('fs','writable_environment'):self.assertEqual(ast.dump(old[n]),ast.dump(new[n]))
        def calls(fn):
            return [ast.dump(n) for n in ast.walk(fn) if isinstance(n,ast.Call)
                and ast.unparse(n.func) in ('subprocess.run','subprocess.check_output')]
        self.assertEqual(calls(old['qualified']),calls(new['qualified']))
        a,b=functions(C['PREVIOUS']/'timed.py'),functions(HERE/'admit.py')
        for n in ('manager','still_current','inert','command','split','retain','lease'):
            self.assertEqual(ast.dump(a[n]),ast.dump(b[n]))

    def test_flat_import(self):
        controls={C['CONTROL']/n:(HERE/n).read_bytes() for n in C['CONTROL_NAMES']}
        for name in ('contract.py','evidence.py','pricing.py','admit.py','build.py'):
            controls[C['ORIGINAL']/name]=(C['ACTIVE']/name).read_bytes()
        controls[C['ORIGINAL']/'operator_io.py']=Path(I['__file__']).read_bytes()
        for name in ('window.py','contract.py','role229.py','peer229.py','fit.py'):
            controls[C['PREV']/name]=(C['PREVIOUS']/name).read_bytes()
        def load(p):
            filename=Path(p)
            scope={'__file__':str(filename),'__name__':'<metadata>'}
            exec(compile(controls[filename],str(filename),'exec'),scope)
            return dict(scope)
        with patch.object(runpy,'run_path',load),patch.object(Path,'read_bytes',lambda f:controls[f]),patch.object(Path,'resolve',lambda f,**kw:f):
            actor=load(C['CONTROL']/'admit.py')
            worker=load(C['CONTROL']/'build.py')
            self.assertEqual(actor['P']['C']['ROOT'],C['ROOT'])
            self.assertEqual(worker['BASE'],C['ORIGINAL'])
            self.assertEqual(actor['properties'](),A['properties']())
            self.assertEqual(actor['P']['ROLE']['REFS'],P['ROLE']['REFS'])

    @unittest.skipUnless(os.environ.get('CLOSED_V2')=='1','Only approved failed worker receipts')
    def test_actual_failure(self):
        d=F['documents'](I)
        self.assertEqual(F['check'](d)['elapsed_usec'],611394994)
        for key,change in [('drain',dict(physically_drained=False)),('drain',dict(accepted=True)),
                           ('failure',dict(exit=0)),('start',dict(runtime_max_usec=0))]:
            with self.assertRaises(AssertionError):F['check'](d|{key:d[key]|change})
        for name in ('pid1','checks'):
            bad=copy.deepcopy(d)
            bad['drain'][name]=[]
            with self.assertRaises((ValueError,AssertionError)):F['check'](bad)
        with self.assertRaises(AssertionError):F['check'](d|dict(stderr='changed'))


if __name__=='__main__':unittest.main()
