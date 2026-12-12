"""Synthetic Cargo streams exercise production readback, without any image access."""
import copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'cargo_readback.py'));C=runpy.run_path(str(HERE/'contract.py'))
class Reader:
 def __init__(self):self.data={}
 def invoke(self,action,path):assert action=='cat';return self.data[str(path)]
 def sha(self,path):return hashlib.sha256(self.data[str(path)]).hexdigest()
class ReadbackTests(unittest.TestCase):
 def setUp(self):
  self.reader=Reader();self.docs={};self.iid='a'*32;self.streams={}
  root=R['TREE'];build=dict(artifacts={},cargo_commands=C['commands']())
  for kind in ('release','test'):
   events=[];manifest=[]
   for i in range(901):
    node=i==900;path='target/release/'+('jetstreamer-node' if kind=='release' else 'deps/jetstreamer_node-0123456789abcdef') if node else f'target/release/deps/libfake_{i}-0123456789abcdef.rlib'
    body=(kind if node else 'dep').encode()+str(i).encode();self.reader.data[path]=body
    package='path+'+(root/'jetstreamer-node').as_uri()+'#jetstreamer-node@0.1.0' if node else f'registry+fake#{i}'
    features=C['FEATURES'] if node else [];name='jetstreamer-node' if node else f'fake_{i}'
    event=dict(reason='compiler-artifact',package_id=package,target=dict(name=name,kind=['bin'] if node else ['lib'],crate_types=['bin'] if node else ['lib'],src_path=str(root/'jetstreamer-node/src/main.rs') if node else '/registry/lib.rs'),features=features,profile={'test':kind=='test'},fresh=True,filenames=['/work/'+path],executable='/work/'+path if node else None)
    events.append(event);manifest.append(dict(package=package,features=features,fresh=True,files=[dict(image_path=path,sha256=hashlib.sha256(body).hexdigest())]))
   events.append(dict(reason='build-finished',success=True));self.streams[kind]=events
   self.docs[str(R['OUT']/f'{kind}-artifacts.json')]=manifest
   build['artifacts'][kind]=dict(cargo_stream_image_path=f'epoch227-{self.iid}-{kind}.jsonl',manifest={'path':str(R['OUT']/f'{kind}-artifacts.json'),'sha256':'b'*64})
  self.build=build;self.refresh()
  build['parent']={'sha256':self.reader.sha(Path('target/release/jetstreamer-node'))}
  build['test_harness']=dict(image_relative_path='target/release/deps/jetstreamer_node-0123456789abcdef',sha256=self.reader.sha(Path('target/release/deps/jetstreamer_node-0123456789abcdef')))
  self.globals=R['cargo_pass'].__globals__;self.old=self.globals['document'];self.globals['document']=lambda ref,wanted:self.docs[ref['path']] if ref['path']==str(wanted) else self.fail('foreign manifest')
 def tearDown(self):self.globals['document']=self.old
 def refresh(self):
  for kind,events in self.streams.items():
   raw=b'\n'.join(json.dumps(x).encode() for x in events);r=self.build['artifacts'][kind];self.reader.data[r['cargo_stream_image_path']]=raw;r['cargo_stream_sha256']=hashlib.sha256(raw).hexdigest()
 def validate(self):return R['artifact_readback'](self.build,self.reader,self.iid)
 def test_two_feature_complete_passes_and_distinct_harness(self):
  r=self.validate();self.assertTrue(r['all_declared_files_verified']);self.assertEqual(r['unique_final_paths'],902)
 def test_changed_feature_rejected(self):
  self.streams['test'][-2]['features']=[];self.refresh()
  with self.assertRaises(ValueError):self.validate()
 def test_omitted_feature_command_rejected(self):
  self.build['cargo_commands']['release']=[x for x in self.build['cargo_commands']['release'] if x not in ['--features',','.join(C['FEATURES'])]]
  with self.assertRaises(ValueError):self.validate()
 def test_foreign_node_source_rejected(self):
  self.streams['release'][-2]['target']['src_path']='/foreign/jetstreamer-node/src/main.rs';self.refresh()
  with self.assertRaises(ValueError):self.validate()
 def test_missing_declared_file_rejected(self):
  self.docs[str(R['OUT']/'test-artifacts.json')][0]['files']=[]
  with self.assertRaises(ValueError):self.validate()
 def test_corrupted_independent_bytes_rejected(self):
  self.reader.data['target/release/deps/libfake_0-0123456789abcdef.rlib']=b'corrupt'
  with self.assertRaises(ValueError):self.validate()
if __name__=='__main__':unittest.main()
