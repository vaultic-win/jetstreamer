"""Pure synthetic V7 proof tests; these are never host qualification evidence."""
import copy,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'startup_proof.py'))
T=runpy.run_path(str(HERE/'test_overlay.py'))

def sample():return json.loads((HERE/'alias-fixture.json').read_text())
def check(doc):return S['complete'](doc['anchor'],doc['proof'],doc['proof']['declared_inputs'])

def encode(rows):
 def esc(s):return s.replace('\\',r'\134').replace(' ',r'\040').replace('\t',r'\011').replace('\n',r'\012')
 return '\n'.join(f"{r['mount_id']} {r['parent_id']} {r['device']} {esc(r['root'])} {esc(r['target'])} {','.join(r['flags'])} {' '.join(r['optional'])} - {r['filesystem']} {esc(r['source'])} rw" for r in rows)+'\n'

class StartupProofTests(unittest.TestCase):
 def test_synthetic_complete_proof_and_lossless_raw_table(self):
  good=sample();self.assertTrue(check(good))
  rows=good['proof']['complete_mount_table'];self.assertEqual(S['parse_mountinfo'](encode(rows)),rows)
  rows[0]['root']='/escaped name\tline\nback\\040';self.assertEqual(S['parse_mountinfo'](encode(rows)),rows)
  with self.assertRaises(AssertionError):S['parse_mountinfo'](encode(rows)+encode(rows))
  for raw in ('','1 0 truncated','1 0 259:1 / / ro - ext4'):
   with self.subTest(raw=raw),self.assertRaises((AssertionError,ValueError)):S['parse_mountinfo'](raw)
 def test_every_required_mount_and_flag_is_checked(self):
  good=sample()
  changes=[(1,'flags',['ro']),(1,'flags',['rw','noexec']),(3,'flags',['rw','noexec']),(3,'flags',['ro']),
   (10,'flags',['rw','nosuid','nodev','noexec']),(10,'filesystem','ext4'),(0,'optional',['shared:1']),(0,'mount_id',102)]
  for index,key,value in changes:
   bad=copy.deepcopy(good);bad['proof']['complete_mount_table'][index][key]=value
   with self.subTest(index=index,key=key),self.assertRaises(AssertionError):check(bad)
  for index in range(len(good['proof']['complete_mount_table'])):
   bad=copy.deepcopy(good);bad['proof']['complete_mount_table'].pop(index)
   with self.subTest(missing=index),self.assertRaises((AssertionError,ValueError)):check(bad)
 def test_hidden_writable_backing_and_unknown_subtrees_are_rejected(self):
  good=sample();host=good['anchor']['backing'];visible=good['anchor']['visible']
  for target,root in [('/hidden',host),('/hidden/child',host+'/state'),(visible+'/undeclared','/elsewhere')]:
   bad=copy.deepcopy(good);row=copy.deepcopy(bad['proof']['alias']);row.update(mount_id=499,target=target,root=root)
   bad['proof']['complete_mount_table'].append(row)
   with self.subTest(target=target),self.assertRaises(AssertionError):check(bad)
   covered=dict(row,mount_id=500,flags=['ro','noexec']);bad['proof']['complete_mount_table'].append(covered)
   with self.subTest(hidden=target),self.assertRaises(AssertionError):check(bad)
 def test_duplicate_deepest_mount_is_not_resolved_by_guess(self):
  good=sample();row=copy.deepcopy(good['proof']['readonly_backing']);row['mount_id']=600
  good['proof']['complete_mount_table'].append(row)
  with self.assertRaises(ValueError):check(good)
 def test_original_host_or_descriptor_substitution_is_rejected(self):
  for section,name,key,value in [('anchor','original_host','inode',1),('anchor','backing_host','inode',81835248),('proof','visible_descriptors','mount_id',101),('proof','visible_descriptors','birth',[1,0])]:
   bad=sample();bad[section][name][''][key]=value
   with self.subTest(section=section,name=name,key=key),self.assertRaises(AssertionError):check(bad)
 def test_generation_preserves_historical_prerequisite_and_failure(self):
  refs,docs=T['sample']();profile=docs['profile'];previous=docs['prerequisites']
  S['generation'](profile,previous)
  for key,value in [('failed_guard_inert',{}),('failed_inert',{}),('preserved_eof_prerequisites',{}),('writable_view_count',2),('noexec_backing',False),('readonly_backing',False),('undeclared_writable_views_allowed',True),('source_host',str(S['HOST']))]:
   bad=copy.deepcopy(profile);bad['alias_generation'][key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):S['generation'](bad,previous)
  previous['run_root']=str(S['HOST'])
  with self.assertRaises(AssertionError):S['generation'](profile,previous)
 def test_fixture_binds_raw_capture_to_actual_pid_and_complete_proof(self):
  refs,docs=T['sample']();read=lambda ref:docs['_nested'][ref['path']]
  self.assertTrue(S['fixture'](docs['profile'],docs['inert'],read))
  observed=docs['_nested'][str(S['Path']('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v7/private-alias-observation.json'))]
  for key,value in [('producer_pid',1),('mountinfo',observed['mountinfo'].replace('ro,noexec','rw,noexec',1)),('declared_inputs',[])]:
   original=observed[key];observed[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):S['fixture'](docs['profile'],docs['inert'],read)
   observed[key]=original
 def test_actual_original_prerequisite_generation_is_still_v4(self):
  import hashlib
  raw=Path(S['PREREQ']['path']).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),S['PREREQ']['sha256'])
  previous=json.loads(raw);_,docs=T['sample']()
  self.assertEqual(previous['unit'],'horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service')
  S['generation'](docs['profile'],previous)
  self.assertEqual(docs['profile']['unit'],'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service')
 def test_complete_proof_is_required_and_declared_inputs_are_unique(self):
  for key in ('complete_mount_table','declared_inputs','readonly_backing','visible_descriptors'):
   bad=sample();del bad['proof'][key]
   with self.subTest(missing=key),self.assertRaises(KeyError):check(bad)
  bad=sample();bad['proof']['declared_inputs'][1]=bad['proof']['declared_inputs'][0]
  with self.assertRaises(AssertionError):check(bad)

if __name__=='__main__':unittest.main()
