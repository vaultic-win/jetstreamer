"""Protocol metadata tests; no image, process, service, network or compiler access."""
import copy,hashlib,json,os,runpy,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'retained_protocol.py'))

class Protocol(unittest.TestCase):
    def setUp(self):
        self.old=Path('/synthetic/231');self.root=Path('/synthetic/212');self.new=Path('/synthetic/227')
        def ref(name):return dict(path='/synthetic/'+name,sha256=hashlib.sha256(name.encode()).hexdigest())
        self.reference=ref('212-drain');self.artifacts={
            'target/release/deps/libjetstreamer_historical_protocol_current-0123456789abcdef.rlib':'a'*64,
            'target/release/deps/libjetstreamer_historical_protocol_current-0123456789abcdef.rmeta':'b'*64}
        def sources(rev):return dict(source_revision=rev,parent_sources=[dict(file=n,sha256=s) for n,s in P['SOURCE_HASHES'].items()])
        def row(root,legacy=False):return dict(package=P['package'](root),features=[],fresh=True,
            **{('filenames' if legacy else 'files'):[{('image_relative_path' if legacy else 'image_path'):p,'sha256':s} for p,s in self.artifacts.items()]})
        self.source_group=sources('1'*40)
        oldbind=dict(schema='foundation-212-91656907-actual-protocol-cache-binding-v1',donor=ref('231-drain'),
            donor_build=ref('231-build'),donor_preparation=ref('231-prep'),donor_artifacts=ref('231-artifacts'),donor_source_group=ref('231-sources'),
            donor_root=str(self.old),donor_revision='2'*40,donor_invocation='3'*32,source_hashes=P['SOURCE_HASHES'],artifacts=self.artifacts,
            original_include_path=str(self.old/P['ALIAS']),inherited_provenance=None)
        self.inherited=dict(binding=oldbind,
            donor=dict(schema='foundation-epoch231-retained-99941839-parent-verified-drain-v2',source_revision='2'*40,invocation='3'*32,
                cgroup_drained=True,mount_drained=True,build=oldbind['donor_build'],preparation=oldbind['donor_preparation'],
                native_registered_checkout_inputs={P['SCHEMA']:P['SOURCE_HASHES'][P['SCHEMA']]}),
            build=dict(source='2'*40,invocation_id='3'*32,cargo_artifacts=oldbind['donor_artifacts']),
            preparation=dict(checkout_source_groups=oldbind['donor_source_group'],exact_compiler_recipe={'parent':dict(cwd=str(self.old),commit='2'*40)}),
            manifest=[row(self.old,True)],source_group=sources('2'*40))
        reports={kind:dict(manifest=ref(kind+'-artifacts'),cargo_stream_sha256=('4' if kind=='release' else '5')*64) for kind in ('release','test')}
        self.donor=dict(schema='foundation-212-91656907-parent-verified-drain-v1',source_revision='1'*40,invocation='6'*32,
            source=ref('212-source'),source_manifest=ref('212-sources'),build=ref('212-build'),cgroup_drained=True,mount_drained=True,tests_passed=True,
            effective_node_features=[],parent=ref('parent'),worker=ref('worker'),native_registered_checkout_inputs={P['SCHEMA']:P['SOURCE_HASHES'][P['SCHEMA']]},
            cargo_source_depfile_sha256='7'*64,cargo_artifact_readback=copy.deepcopy(reports))
        self.donor['retained_protocol_dependency']=dict(binding=ref('212-binding'),canonical_source_path=str(self.root/P['SCHEMA']),
            donor=oldbind['donor'],source_hashes=P['SOURCE_HASHES'],artifacts=self.artifacts,raw_depfile_sha256='7'*64,normalized_depfile_sha256='8'*64,
            new_artifact_fresh=True,original_include_path=oldbind['original_include_path'],
            source_identities={str(root/rel):[dict(path=str(root/rel),sha256=sha),dict(st_dev=1,st_ino=2,st_size=3,st_ctime_ns=4,st_mtime_ns=5)]
                for root in (self.old,self.root) for rel,sha in P['SOURCE_HASHES'].items()})
        self.build=dict(revision='1'*40,invocation='6'*32,source=self.donor['source'],effective_node_features=[],
            artifacts=copy.deepcopy(reports),parent=self.donor['parent'],worker=self.donor['worker'])
        self.source=dict(revision='1'*40,invocation='6'*32,source_manifest=self.donor['source_manifest'],features=[],
            cargo_lock=ref('Cargo.lock')|dict(path=str(self.root/'Cargo.lock')),worker=self.donor['worker'])
        self.manifests={kind:[row(self.root)] for kind in ('release','test')}
    def prepare(self):
        return P['prepare_binding'](self.reference,self.donor,self.build,self.source,self.manifests,self.source_group,self.inherited)
    def test_exact_212_two_pass_binding_preserves_231_alias(self):
        bound=self.prepare();self.assertEqual(bound['donor_artifacts'],{kind:self.build['artifacts'][kind]['manifest'] for kind in ('release','test')})
        self.assertEqual(bound['artifacts'],self.artifacts);self.assertEqual(bound['original_include_path'],str(self.old/P['ALIAS']))
        self.assertEqual(bound['inherited_binding'],self.inherited['binding'])
        self.assertEqual(bound['inherited_provenance']['canonical_source_path'],str(self.root/P['SCHEMA']))
    def test_current_donor_binding_negatives(self):
        for which,key,value in [('donor','schema','old231'),('donor','invocation','0'*32),('donor','source_revision','0'*40),
                ('donor','mount_drained',False),('donor','tests_passed',False),('build','revision','9'*40),('source','invocation','9'*32),
                ('source','source_manifest',{}),('build','effective_node_features',['foreign']),('build','source',{}),('build','worker',{})]:
            self.setUp();getattr(self,which)[key]=value
            with self.subTest(which=which,key=key),self.assertRaises((AssertionError,KeyError)):self.prepare()
    def test_both_artifact_passes_and_refs_are_required(self):
        for kind in ('release','test'):
            for mutation in ('sha','package','features','fresh','path','missing','duplicate','ref','stream'):
                self.setUp();row=self.manifests[kind][0]
                if mutation=='sha':row['files'][0]['sha256']='0'*64
                elif mutation=='package':row['package']='foreign'
                elif mutation=='features':row['features']=['foreign']
                elif mutation=='fresh':row['fresh']=False
                elif mutation=='path':row['files'][0]['image_path']='target/release/libforeign.rlib'
                elif mutation=='missing':row['files'].pop()
                elif mutation=='duplicate':row['files'][1]=row['files'][0]
                elif mutation=='ref':self.build['artifacts'][kind]['manifest']={}
                else:self.build['artifacts'][kind]['cargo_stream_sha256']='0'*64
                with self.subTest(kind=kind,mutation=mutation),self.assertRaises((AssertionError,KeyError)):self.prepare()
    def test_inherited_binding_and_identity_negatives(self):
        for key,value in [('canonical_source_path','/foreign'),('donor',{}),('artifacts',{}),('source_hashes',{}),('raw_depfile_sha256','0'*64),
                          ('normalized_depfile_sha256','0'*64),('new_artifact_fresh',False),('original_include_path','/foreign/not-alias')]:
            self.setUp();self.donor['retained_protocol_dependency'][key]=value
            with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):self.prepare()
        for which,key,value in [('binding','donor_revision','9'*40),('binding','donor_build',{}),('binding','donor_root','/foreign'),
                                ('binding','inherited_provenance',{}),('donor','invocation','9'*32),('donor','mount_drained',False),('build','cargo_artifacts',{})]:
            self.setUp();self.inherited[which][key]=value
            with self.subTest(which=which,key=key),self.assertRaises((AssertionError,KeyError)):self.prepare()
        for mutation in ('missing','foreign','identity','source-digest'):
            self.setUp();rows=self.donor['retained_protocol_dependency']['source_identities'];key=next(iter(rows))
            if mutation=='missing':rows.pop(key)
            elif mutation=='foreign':rows['/foreign']=rows[key]
            elif mutation=='identity':rows[key][1]['st_ino']=0
            else:rows[key][0]['sha256']='0'*64
            with self.subTest(mutation=mutation),self.assertRaises((AssertionError,KeyError)):self.prepare()
    def test_source_group_and_old_artifact_changes_reject(self):
        for old in (False,True):
            self.setUp();group=self.inherited['source_group'] if old else self.source_group;group['parent_sources'][0]['sha256']='0'*64
            with self.subTest(old=old),self.assertRaises(AssertionError):self.prepare()
        self.setUp();self.inherited['manifest'][0]['filenames'][0]['sha256']='f'*64
        with self.assertRaises(AssertionError):self.prepare()
    def test_only_proven_foreign_alias_normalizes(self):
        bound=self.prepare();head='/work/target/release/jetstreamer-node: ';old=bound['original_include_path']
        normalized=P['normalize_depfile']((head+str(self.new/'Cargo.lock')+' '+old+'\n').encode(),self.new,bound)
        self.assertIn(str(self.new/P['SCHEMA']).encode(),normalized)
        for names in ['/foreign/schema.rs',old+' '+old,old+' '+str(self.new/P['SCHEMA']),str(self.root/P['SCHEMA']),old.replace('/../','/./../')]:
            with self.subTest(names=names),self.assertRaises(AssertionError):P['normalize_depfile']((head+names+'\n').encode(),self.new,bound)
    def test_production_parser_rejects_changed_current_artifact(self):
        row=copy.deepcopy(self.manifests['release'][0]);row['package']=P['package'](self.new)
        self.assertTrue(P['retained_artifacts'](row,self.new,self.artifacts))
        row['files'][0]['sha256']='9'*64
        with self.assertRaises(AssertionError):P['retained_artifacts'](row,self.new,self.artifacts)
    def test_final_validation_rechecks_all_source_identities(self):
        binding=self.prepare();revision='9'*40;control=Path('/synthetic/control')
        standing=dict(donor_drain=self.reference)
        current=copy.deepcopy(self.manifests)
        for rows in current.values():rows[0]['package']=P['package'](self.new)
        scope={name:dict(sha256=digest,bytes=3) for name,digest in P['SOURCE_HASHES'].items()}
        original=str(self.old/P['ALIAS']);data=('/work/target/release/jetstreamer-node: '+str(self.new/'Cargo.lock')+' '+original+'\n').encode()
        origin=dict(refs={kind+'_manifest':kind for kind in current})
        calls={};change={'enabled':False}
        def snapshot(path):
            name=str(path);calls[name]=calls.get(name,0)+1
            if path.is_relative_to(self.new):
                rel=str(path.relative_to(self.new));reference=dict(path=name,sha256=P['SOURCE_HASHES'][rel]);identity=dict(st_dev=1,st_ino=2,st_size=3,st_ctime_ns=4,st_mtime_ns=5)
            else:reference,identity=copy.deepcopy(self.donor['retained_protocol_dependency']['source_identities'][name])
            if change['enabled'] and calls[name]>1:identity['st_ino']+=1
            return b'abc',reference,identity
        def git(root,*argv):
            if argv==('rev-parse','HEAD'):return {self.old:'2'*40,self.root:'1'*40,self.new:revision}[root].encode()
            if argv[0]=='status':return b''
            if argv[0]=='show':return b'abc'
            raise AssertionError(argv)
        def read(path):return standing if path.name=='roster-binding.json' else binding
        def source_check(normalized,*args):
            self.assertIn(str(self.new/P['SCHEMA']).encode(),normalized)
            return {'native_registered_checkout_inputs':{}}
        g=P['validate'].__globals__
        with patch.dict(g,NEW_ROOT=self.new,M=dict(REV=revision,CONTROL=control,read=read,ref=lambda p:dict(path=str(p),sha256='f'*64)),
                        binding_from_receipts=lambda r:binding):
            args=(data,scope,self.new,revision,b'',dict(git=git,snapshot=snapshot,validate=source_check),
                  dict(bound=lambda kind:current[kind]),SimpleNamespace(sha=lambda p:self.artifacts[str(p)]),origin)
            proof=P['validate'](*args)
            self.assertEqual(len(proof['retained_protocol_dependency']['source_identities']),9)
            self.assertTrue(all(count==2 for count in calls.values()))
            calls.clear();change['enabled']=True
            with self.assertRaises(AssertionError):P['validate'](*args)
    @unittest.skipUnless(os.geteuid()==0,'actual immutable metadata needs root reader')
    def test_actual_212_receipts_only_no_image(self):
        def bound(ref):
            b=Path(ref['path']).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),ref['sha256']);return json.loads(b)
        ref=dict(path='/var/lib/jetstreamer/horizon212-91656907-parent-build-dec11-v1/verified-drain.json',sha256='b0d6c1466ea065f33e12ef7f9b06f09607cd483e597bad15de3a197cc4dda354')
        d=bound(ref);b=bound(d['build']);source=bound(d['source']);group=bound(d['source_manifest'])
        prior=bound(d['retained_protocol_dependency']['binding'])
        inherited=dict(binding=prior,donor=bound(prior['donor']),build=bound(prior['donor_build']),preparation=bound(prior['donor_preparation']),manifest=bound(prior['donor_artifacts']),source_group=bound(prior['donor_source_group']))
        result=P['prepare_binding'](ref,d,b,source,{kind:bound(b['artifacts'][kind]['manifest']) for kind in ('release','test')},group,inherited)
        self.assertEqual(result['donor_root'],'/home/ubuntu/.jetstreamer-private/foundation212-following-source-dec11')
        self.assertEqual(result['original_include_path'],'/home/ubuntu/.jetstreamer-private/foundation231-parent-single-harness-dec11/'+P['ALIAS'])
        self.assertEqual(result['artifacts'],d['retained_protocol_dependency']['artifacts'])

if __name__=='__main__':unittest.main()
