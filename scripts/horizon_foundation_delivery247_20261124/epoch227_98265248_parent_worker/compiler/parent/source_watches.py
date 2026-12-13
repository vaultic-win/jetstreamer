"""Bind the five precise build-script watches in the otherwise regular Cargo depfile."""
import hashlib,json,os,re,shlex,stat,subprocess
from pathlib import Path
DIRECTORIES={'historical-runtime','vendor/solana-runtime-3.1.12','jetstreamer-node/src'}
GIT_WATCHES={'.git/HEAD','.git/index'}
WATCHES=DIRECTORIES|GIT_WATCHES
EMITTED={'src','../Cargo.lock','../vendor/solana-runtime-3.1.12','../historical-runtime','../.git/HEAD','../.git/index'}
INCLUDE_ALIASES={
    'historical-runtime/protocol-current/../protocol-schema/src/lib.rs':
        'historical-runtime/protocol-schema/src/lib.rs',
}
REQUIRED_REGULAR={'Cargo.lock','jetstreamer-node/src/main.rs','jetstreamer-node/src/epoch212_presence.rs','historical-runtime/protocol-schema/src/lib.rs'}


REQUIRED_REGULAR=REQUIRED_REGULAR|{'jetstreamer-node/src/epoch227_checkpoint.rs','jetstreamer-node/src/epoch227_checkpoint/retained_98249569.rs','jetstreamer-node/src/epoch227_checkpoint/retained_98249569-checkpoints.json'}

REQUIRED_REGULAR |= {
    'jetstreamer-node/src/epoch227_checkpoint/retained_98265248.rs',
    'jetstreamer-node/src/epoch227_checkpoint/retained_98265248-checkpoints.json',
    'jetstreamer-node/src/epoch227_checkpoint/retained_98265248_identity.rs',
    'jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json',
    'scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained_source/checkpoint-names.txt',
    'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_source/checkpoint-names-retained.txt',
}

def digest(data):return hashlib.sha256(data).hexdigest()
def snapshot(path):
    path=Path(path)
    with path.open('rb') as f:
        before=os.fstat(f.fileno());data=f.read();after=os.fstat(f.fileno())
    fields=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns')
    assert all(getattr(before,k)==getattr(after,k)==getattr(path.lstat(),k) for k in fields),path
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and path.resolve()==path
    return data,dict(path=str(path),sha256=digest(data)),{k:getattr(before,k) for k in fields}
def git(root,*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(root),'-C',str(root),*args],env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})
def output_path(messages,root):
    package='path+'+(root/'jetstreamer-node').as_uri()+'#0.9.0'
    entries=[m for m in messages if m.get('reason')=='build-script-executed' and m.get('package_id')==package]
    assert len(entries)==1,'exact node build-script event required'
    event=entries[0];name=event['out_dir']
    assert re.fullmatch(r'/work/target/release/build/jetstreamer-node-[0-9a-f]{16}/out',name),name
    return Path(name).parent.relative_to('/work')/'output'
def verify_build_output(data,revision):
    lines=data.decode().splitlines();watches=[line.removeprefix('cargo:rerun-if-changed=') for line in lines if line.startswith('cargo:rerun-if-changed=')]
    assert len(watches)==len(set(watches))==len(EMITTED) and set(watches)==EMITTED,'unexpected build-script watch set'
    assert [line for line in lines if line.startswith('cargo:rustc-env=JETSTREAMER_BUILD_REVISION=')]==['cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+revision]
    return digest(data)
def depfile_paths(data,root,scope):
    destination,names=data.decode().split(': ',1);assert destination=='/work/target/release/jetstreamer-node'
    result={}
    for name in shlex.split(names):
        path=Path(os.path.normpath(name));assert path.is_absolute()
        relative=path.relative_to(root).as_posix()
        # Cargo may retain the precise crate-relative spelling of its six explicit watches.
        allowed={str(root/relative)}
        if relative in WATCHES|{'Cargo.lock'}:
            emitted='src' if relative=='jetstreamer-node/src' else '../'+relative
            allowed.add(str(root/'jetstreamer-node')+'/'+emitted)
        # Only this protocol include spelling is declared by the frozen default-feature source.
        # Each still resolves to a registered regular input and is fully hashed below.
        allowed.update(str(root/alias) for alias,canonical in INCLUDE_ALIASES.items() if canonical==relative)
        assert name in allowed,('noncanonical dependency',name)
        assert relative in scope or relative in WATCHES,('unregistered dependency',relative)
        assert relative not in result,('duplicate dependency',relative)
        result[relative]=path
    assert set(result)&WATCHES==WATCHES,'missing explicit build-script watches'
    return result

def tracked_directory(root,revision,directory,scope):
    path=root/directory;assert path.is_dir() and not path.is_symlink() and path.resolve()==path
    raw=git(root,'ls-tree','-rz','--full-tree',revision,'--',directory)
    rows=[]
    for item in raw.split(b'\0'):
        if not item:continue
        header,name=item.decode().split('\t',1);mode,kind,oid=header.split()
        assert kind=='blob' and mode in {'100644','100755','120000'} and re.fullmatch('[0-9a-f]{40}',oid)
        assert name.startswith(directory+'/') and name not in [r[0] for r in rows]
        rows.append((name,mode,oid))
    assert rows,'empty tracked directory watch'
    expected={(name,mode,oid) for name,mode,oid in rows};actual=set()
    for item in git(root,'ls-files','--stage','-z','--',directory).split(b'\0'):
        if not item:continue
        header,name=item.decode().split('\t',1);mode,oid,stage=header.split();assert stage=='0'
        actual.add((name,mode,oid))
    assert actual==expected,('tracked directory coverage changed',directory)
    hashes={}
    for name,mode,oid in rows:
        p=root/name;assert p.parent.resolve()==p.parent
        if mode=='120000':assert p.is_symlink();data=os.readlink(p).encode()
        else:
            assert p.is_file() and not p.is_symlink();data=p.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid,('changed tracked source',name)
        hashes[name]=digest(data)
        if name in scope:assert hashes[name]==scope[name]['sha256'],('changed registered source',name)
    relevant={n for n in scope if n.startswith(directory+'/')}
    assert relevant<=set(hashes),('incomplete relevant manifest coverage',directory)
    tree=git(root,'rev-parse',revision+':'+directory).decode().strip();assert re.fullmatch('[0-9a-f]{40}',tree)
    return tree,dict(tracked_files=len(rows),registered_files=len(relevant),tracked_sha256=digest((json.dumps(hashes,sort_keys=True,separators=(',',':'))+'\n').encode()))

def validate(data,scope,root,revision,build_output):
    root=Path(root);assert root.is_absolute() and root.resolve()==root and root.is_dir()
    assert re.fullmatch('[0-9a-f]{40}',revision)
    assert git(root,'rev-parse','HEAD').decode().strip()==revision and git(root,'rev-parse','--show-toplevel').decode().strip()==str(root)
    assert not git(root,'status','--porcelain','--untracked-files=all'),'source checkout is not clean'
    output_sha=verify_build_output(build_output,revision);paths=depfile_paths(data,root,scope)
    pointer,pointer_ref,pointer_identity=snapshot(root/'.git');assert pointer.decode().startswith('gitdir: ')
    gitdir=Path(pointer.decode().strip().removeprefix('gitdir: '));gitdir=(root/gitdir).resolve() if not gitdir.is_absolute() else gitdir.resolve()
    assert git(root,'rev-parse','--absolute-git-dir').decode().strip()==str(gitdir)
    assert (gitdir/'gitdir').read_text().strip()==str(root/'.git')
    watches={};identities={};absent=[]
    for name in sorted(GIT_WATCHES):
        assert not os.path.lexists(root/name),('worktree watch unexpectedly exists',name)
        contents,r,identity=snapshot(gitdir/Path(name).name)
        if name=='.git/HEAD':assert contents.decode().strip()==revision,'worktree is not at the exact detached revision'
        watches[name]=r;identities[name]=identity;absent.append(str(root/name))
    directories={};coverage={}
    for name in sorted(DIRECTORIES):directories[name],coverage[name]=tracked_directory(root,revision,name,scope)
    registered={}
    for name,path in paths.items():
        if name in WATCHES:continue
        assert path.is_file() and not path.is_symlink() and path.resolve()==path,name
        body,r,_=snapshot(path);assert r['sha256']==scope[name]['sha256'] and len(body)==scope[name]['bytes'],name
        registered[name]=r['sha256']
    # The prospective retained227 dependency count is not a prior feature count.
    # Every actual regular dependency remains registered and rehashed; all five watches are mandatory.
    assert REQUIRED_REGULAR<=set(registered),'missing required parent227 or retained212 source dependency'
    assert len(paths)==len(registered)+len(WATCHES)
    assert git(root,'rev-parse','HEAD').decode().strip()==revision and not git(root,'status','--porcelain','--untracked-files=all')
    assert snapshot(root/'.git')[1:]==(pointer_ref,pointer_identity)
    for name in sorted(GIT_WATCHES):assert snapshot(Path(watches[name]['path']))[1:]==(watches[name],identities[name])
    return dict(native_registered_checkout_inputs=registered,native_directory_watches=directories,native_directory_source_coverage=coverage,
        native_git_watches=watches,native_git_watch_identities=identities,native_worktree_git_pointer=pointer_ref,
        native_absent_git_watch_paths=absent,native_build_script_output_sha256=output_sha,
        native_regular_dependency_count=len(registered),native_watch_dependency_count=len(WATCHES))
