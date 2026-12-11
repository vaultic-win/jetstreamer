"""Metadata-only production-predicate tests; fixtures never touch retained worktrees."""
import ast,copy,functools,hashlib,runpy,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'source_watches.py'))
REV='1'*40
class Symbolic(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name);self.root=base/'tree';self.root.mkdir()
        self.common=base/'git';self.gd=self.common/'worktrees/candidate';self.gd.mkdir(parents=True)
        self.name='refs/heads/candidate';self.target=self.common/self.name;self.target.parent.mkdir(parents=True)
        (self.root/'.git').write_text('gitdir: '+str(self.gd)+'\n')
        (self.gd/'gitdir').write_text(str(self.root/'.git')+'\n')
        (self.gd/'commondir').write_text('../..\n');(self.gd/'index').write_bytes(b'original index')
        (self.gd/'HEAD').write_text('ref: '+self.name+'\n');self.target.write_text(REV+'\n')
        names=['historical-runtime/protocol-schema/src/lib.rs','vendor/solana-runtime-3.1.12/src/lib.rs','jetstreamer-node/src/checkpoint_continuation231.rs','jetstreamer-node/src/checkpoint_continuation231/adjacent.rs','jetstreamer-node/src/checkpoint_continuation231/adjacent/retained_99941839.rs','jetstreamer-node/src/historical_replay.rs','Cargo.lock']
        self.scope={};self.oids={}
        for name in names:
            body=('source '+name+'\n').encode();p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
            self.scope[name]={'file':name,'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body)}
            self.oids[name]=hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()
        self.dep=('/work/target/release/jetstreamer-node: '+' '.join(str(self.root/n) for n in names+sorted(W['WATCHES']))+'\n').encode()
        self.output=('cargo:rustc-env=JETSTREAMER_BUILD_REVISION='+REV+'\n'+''.join('cargo:rerun-if-changed='+n+'\n' for n in sorted(W['EMITTED']))).encode()
        self.globals=W['validate'].__globals__;self.oldgit=self.globals['git'];self.globals['git']=self.git;self.addCleanup(self.restore)
        self.binding={'root':str(self.root),'revision':REV,'gitdir':str(self.gd),'common_dir':str(self.common),'symbolic_ref':self.name,'head':self.snap(self.gd/'HEAD'),'commondir':self.snap(self.gd/'commondir'),'backpointer':self.snap(self.gd/'gitdir'),'target':self.snap(self.target)}
    def restore(self):self.globals['git']=self.oldgit
    def snap(self,p):
        _,r,i=W['snapshot'](p);return {'reference':r,'identity':i}
    def git(self,root,*args):
        assert root==self.root
        answers={('rev-parse','HEAD'):REV,('rev-parse','--show-toplevel'):str(root),('rev-parse','--absolute-git-dir'):str(self.gd),('rev-parse','--git-common-dir'):str(self.common),('symbolic-ref','-q','HEAD'):self.name,('show-ref','--verify','--hash',self.name):self.target.read_text().strip(),('status','--porcelain','--untracked-files=all'):''}
        if args in answers:return (answers[args]+'\n').encode() if answers[args] else b''
        if args[0]=='rev-parse' and args[1].startswith(REV+':'):return (('2'*40)+'\n').encode()
        directory=args[-1];rows=sorted((n,o) for n,o in self.oids.items() if n.startswith(directory+'/'))
        if args[:3]==('ls-tree','-rz','--full-tree'):return b''.join(('100644 blob '+o+'\t'+n+'\0').encode() for n,o in rows)
        if args[:3]==('ls-files','--stage','-z'):return b''.join(('100644 '+o+' 0\t'+n+'\0').encode() for n,o in rows)
        raise AssertionError(args)
    def validate(self,binding=True,dep=None):
        kw={'symbolic_head_binding':self.binding} if binding else {}
        return W['validate'](self.dep if dep is None else dep,self.scope,self.root,REV,self.output,**kw)
    def test_explicit_symbolic_binding_and_strict_detached_default(self):
        result=self.validate();self.assertEqual(result['native_symbolic_head_custody'],self.binding)
        with self.assertRaises(AssertionError):self.validate(False)
        (self.gd/'HEAD').write_text(REV+'\n')
        self.assertNotIn('native_symbolic_head_custody',self.validate(False))
        with self.assertRaises(AssertionError):self.validate()
    def test_changed_branch_and_foreign_reference_forms_rejected(self):
        for name in ['refs/heads/other','refs/tags/candidate','refs/heads/../other','refs/heads//candidate','refs/heads/candidate.lock']:
            (self.gd/'HEAD').write_text('ref: '+name+'\n')
            with self.subTest(name=name),self.assertRaises(AssertionError):self.validate()
        (self.gd/'HEAD').write_text('ref: '+self.name+'\nextra\n')
        with self.assertRaises(AssertionError):self.validate()
    def test_changed_branch_target_and_same_bytes_replaced_inode_rejected(self):
        self.target.write_text('3'*40+'\n')
        with self.assertRaises(AssertionError):self.validate()
        self.target.unlink();self.target.write_text(REV+'\n')
        with self.assertRaises(AssertionError):self.validate()
    def test_same_head_bytes_replaced_inode_rejected(self):
        p=self.gd/'HEAD';p.rename(self.gd/'HEAD-retained');p.write_text('ref: '+self.name+'\n')
        with self.assertRaises(AssertionError):self.validate()
    def test_commondir_backpointer_and_binding_scope_rejected(self):
        for key in ['root','revision','gitdir','common_dir','symbolic_ref']:
            old=self.binding[key];self.binding[key]='foreign'
            with self.subTest(key=key),self.assertRaises((AssertionError,ValueError)):self.validate()
            self.binding[key]=old
        (self.gd/'gitdir').write_text('/foreign/.git\n')
        with self.assertRaises(AssertionError):self.validate()
    def test_missing_raw_head_or_index_watch_is_rejected(self):
        for name in ['.git/HEAD','.git/index']:
            data=self.dep.replace((' '+str(self.root/name)).encode(),b'',1)
            with self.subTest(name=name),self.assertRaises(AssertionError):self.validate(dep=data)
    def test_branch_target_changed_during_directory_validation_rejected(self):
        original=self.globals['tracked_directory'];fired=False
        def race(*args):
            nonlocal fired
            result=original(*args)
            if not fired:self.target.write_text('4'*40+'\n');fired=True
            return result
        self.globals['tracked_directory']=race
        try:
            with self.assertRaises(AssertionError):self.validate()
        finally:self.globals['tracked_directory']=original
    def test_index_identity_changed_during_validation_rejected(self):
        original=self.globals['tracked_directory'];fired=False
        def race(*args):
            nonlocal fired
            result=original(*args)
            if not fired:(self.gd/'index').write_bytes(b'changed index');fired=True
            return result
        self.globals['tracked_directory']=race
        try:
            with self.assertRaises(AssertionError):self.validate()
        finally:self.globals['tracked_directory']=original
    def test_symlink_branch_target_rejected(self):
        copy=self.common/'saved';copy.write_text(REV+'\n');self.target.unlink();self.target.symlink_to(copy)
        with self.assertRaises(AssertionError):self.validate()
    def test_original_source_artifact_watch_helpers_are_unchanged(self):
        original=HERE.parent/'epoch231_retained99941839_parent/source_watches.py'
        a=ast.parse(original.read_text());b=ast.parse((HERE/'source_watches.py').read_text())
        for name in ['digest','snapshot','git','output_path','verify_build_output','depfile_paths','tracked_directory']:
            self.assertEqual(ast.dump(next(x for x in a.body if isinstance(x,ast.FunctionDef) and x.name==name)),ast.dump(next(x for x in b.body if isinstance(x,ast.FunctionDef) and x.name==name)))

    def test_retained_protocol_path_preserves_symbolic_custody_and_rejection(self):
        # Exercise the unmodified retained-protocol validator with synthetic metadata,
        # then its real W[validate] call through the recovery's explicit partial.
        r=runpy.run_path(str(HERE.parent/'epoch231_retained99941839_parent/retained_protocol.py'))
        schema=r['SCHEMA'];old=r['OLD_ROOT'];oldrev=r['OLD_REV'];sha=self.scope[schema]['sha256']
        source_hashes={schema:sha};donor_build={'path':'synthetic-build','sha256':'a'*64};donor_manifest={'path':'synthetic-manifest','sha256':'b'*64}
        donor=dict(schema='foundation-epoch229-cold-98985338-parent-verified-drain-v1',invocation='df26f7302150444b98c76a6c2112c2e4',source_revision=oldrev,cgroup_drained=True,mount_drained=True,native_registered_checkout_inputs={schema:sha},build=donor_build)
        build=dict(invocation_id=donor['invocation'],source=oldrev,cargo_artifacts=donor_manifest)
        def artifact(root,fresh):return dict(package=r['package'](root),features=[],fresh=fresh,filenames=[dict(image_relative_path=p,sha256=s) for p,s in r['ARTIFACTS'].items()])
        def bound(reference):
            if reference==r['DONOR']:return donor
            if reference==donor_build:return build
            assert reference==donor_manifest;return [artifact(old,False)]
        def snap(path):return W['snapshot'](self.root/Path(path).relative_to(old)) if Path(path).is_relative_to(old) else W['snapshot'](path)
        def git(root,*args):
            if args[0]=='show':return (self.root/args[1].split(':',1)[1]).read_bytes()
            if root==old:
                if args==('rev-parse','HEAD'):return (oldrev+'\n').encode()
                assert args==('status','--porcelain','--untracked-files=all');return b''
            return self.git(root,*args)
        wrapped=W|dict(snapshot=snap,git=git,validate=functools.partial(W['validate'],symbolic_head_binding=self.binding))
        raw=self.dep.replace(str(self.root/schema).encode(),str(old/r['ALIAS']).encode())
        def check():return r['validate'](raw,self.scope,self.root,REV,self.output,wrapped,{'bound':bound},[artifact(self.root,True)],{Path(p):s for p,s in r['ARTIFACTS'].items()})
        with patch.dict(r['validate'].__globals__,NEW_ROOT=self.root,CONFIG={'revision':REV},SOURCE_HASHES=source_hashes):
            result=check();self.assertEqual(result['native_symbolic_head_custody'],self.binding)
            self.assertIn('retained_protocol_dependency',result)
            self.target.write_text('3'*40+'\n')
            with self.assertRaises(AssertionError):check()

if __name__=='__main__':unittest.main()
