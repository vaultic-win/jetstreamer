"""Independent post-compiler proof from the unmounted copy, the two Cargo streams and source watches."""
import hashlib,json,os,runpy,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
CC=runpy.run_path(str(HERE/'compiler.py'))
C,I,OUT=(CC[k] for k in ('C','I','OUT'))
A=runpy.run_path(str(HERE/'cache.py'))
W=runpy.run_path(str(HERE/'source_watches.py'))
R=runpy.run_path(str(HERE/'retained_protocol.py'))


def debugfs(path):
    p=Path(path)
    assert p.as_posix()==str(path) and not p.is_absolute() and '..' not in p.parts and '"' not in str(p)
    assert not any(ord(c)<32 for c in str(p))
    return ['/usr/sbin/debugfs','-R','cat "/'+str(p)+'"',str(C['IMAGE'])]


def lookup(path):
    data=subprocess.check_output(debugfs(path),stderr=subprocess.DEVNULL)
    assert 0<len(data)<=64<<20
    return data


def validated_manifest(messages,record,cat,test,files):
    exe,products=CC['stream'](messages,cat,test)
    assert len(products)==len(record)
    for prod,row in zip(products,record,strict=True):
        assert (row['package'],row['features'],row['fresh'])==(prod['package_id'],prod['features'],prod['fresh'])
        assert len(prod['filenames'])==len(row['filenames'])
        for exact,declared in zip(prod['filenames'],row['filenames'],strict=True):
            p=Path(exact).relative_to('/work')
            assert str(p)==declared['image_relative_path'] and p.parts[0]=='target'
            assert files.setdefault(p,C['fixed'](declared['sha256']))==declared['sha256']
    return C['pin'](exe,files[exe.relative_to('/work')])


def output(row,worker,iid,cat):
    assert row['private_source']==C['BUILD'] and row['worker']==worker
    assert row['runtime_executed'] is row['cold_execution'] is False
    assert row['features']==[] and row['packages']==1171 and row['registry']==C['REGISTRY']
    assert row['protocol']=='original'
    assert set(row['cargo'])=={'release','test'}
    for i,kind in enumerate(('release','test')):
        cargo=row['cargo'][kind]
        expected=('test-' if i else '')+'build-'+iid+'.jsonl'
        assert cargo['log']==C['pin'](Path('/work')/expected,cargo['log']['sha256'])
        assert cargo['argv']==cat['argv'][i]
        assert I['ref'](OUT/(kind+'-artifacts.json'))==cargo['manifest']
    artifact=row['artifact']
    path=OUT/'jetstreamer-node'
    assert I['ref'](path)==artifact and I['identity'](path)==row['identity']
    s=row['identity']
    assert (s['mode'],s['uid'],s['gid'])==(0o500,0,0) and 0<s['size']<=96<<20
    data=path.read_bytes()
    assert data.startswith(b'\x7fELF') and C['BACKEND'].encode() in data and C['digest'](data)==artifact['sha256']
    assert row['transcript']==I['ref'](OUT/'transcript.json')
    t=I['read'](row['transcript'])
    assert t['iid']==iid and t['harness']==row['cargo']['test']['executable']
    assert t['node']==row['cargo']['release']['executable']==C['pin'](CC['NODE'],artifact['sha256'])
    assert all(t[k] is False for k in ('worker_requested','candidate_opt_in','snapshot_present','archive_created'))
    C['results'](cat,t['tests'],t['probes'],t['harness']['path'],t['node']['path'])
    assert {p.name for p in OUT.iterdir()}=={'jetstreamer-node','transcript.json','release-artifacts.json','test-artifacts.json'}
    assert sum(p.stat().st_blocks*512 for p in OUT.iterdir())<=128<<20
    return artifact


def run(a,cat):
    """No mount or writes. Independently enumerate and hash every declared output."""
    image=a['image']
    assert A['blocks'](C['IMAGE'])==image
    donor=I['read'](a['compiler'])
    assert donor['role']=='compiler' and donor['worker']==a['worker']
    row=donor['result']
    artifact=output(row,a['worker'],donor['iid'],cat)
    C['tools'](cat)
    checked=subprocess.check_output(['/usr/sbin/e2fsck','-fn',C['IMAGE']],stderr=subprocess.STDOUT).decode()
    opts=I['run']('blkid','-p','-s','UUID','-o','value',C['IMAGE'])
    assert opts==C['IMAGE_UUID']
    src=I['read'](C['pin'](HERE/'parent-sources.json',cat['source']['sha256']))
    C['checkout'](src,cat)
    scope={x['file']:x for x in src}
    files={}
    streams={}
    manifests={}
    for label in ('release','test'):
        item=row['cargo'][label]
        raw=lookup(Path(item['log']['path']).relative_to('/work'))
        assert C['digest'](raw)==item['log']['sha256']
        messages=[json.loads(line) for line in raw.splitlines()]
        streams[label]=messages
        manifests[label]=I['read'](item['manifest'])
        assert validated_manifest(messages,manifests[label],cat,label=='test',files)==item['executable']
    assert len(files)>900 and files[Path('target/release/jetstreamer-node')]==artifact['sha256']
    for name,h in [*files.items(),(Path('sealed-native/librocksdb.a'),cat['static']['sha256'])]:
        with subprocess.Popen(debugfs(name),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as child:
            with child.stdout as stream:value=hashlib.file_digest(stream,'sha256').hexdigest()
            assert child.wait()==0 and value==h,(name,value,h)
    script=W['output_path'](streams['release'],C['Y'])
    script_body=lookup(script)
    deps=lookup('target/release/jetstreamer-node.d')
    raw_names=shlex.split(deps.decode().split(': ',1)[1])
    foreign=[name for name in raw_names if not os.path.normpath(name).startswith(str(C['Y'])+'/')]
    def watches():
        if foreign:
            return R['validate'](deps,scope,C['Y'],C['BUILD'],script_body,W,I,manifests,files)
        return W['validate'](deps,scope,C['Y'],C['BUILD'],script_body)
    proof=watches()
    assert proof['native_build_script_output_sha256']==C['digest'](script_body)
    assert proof['native_registered_checkout_inputs']['Cargo.lock']==C['CARGO']
    assert A['blocks'](C['IMAGE'])==image
    assert artifact==output(row,a['worker'],donor['iid'],cat) and proof==watches()
    C['checkout'](src,cat)
    return dict(compiler=a['compiler'],iid=donor['iid'],worker=a['worker'],artifact=artifact,
        image=image,uuid=opts,fsck=checked,manifests={k:v['manifest'] for k,v in row['cargo'].items()},
        streams={k:v['log'] for k,v in row['cargo'].items()},total_products=len(files),
        map_sha256=A['map_hash']({str(k):h for k,h in files.items()}),
        script=str(script),depfile=C['digest'](deps),watches=proof,tests=cat['tests'],
        probes=[r[0] for r in C['probes'](cat)],private_source=C['BUILD'],features=[],registry=C['REGISTRY'],
        historical_cause_proven=False,namespace_pending=True,**{'publication_authorized':False,'replay_admitted':False})
