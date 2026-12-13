"""Pure V7 generation and complete mount-table validation, without host access."""
from pathlib import Path
import re
HOST=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
VISIBLE=HOST.with_name('qualification-227-v1625-retained-98265248-v1')
OLD=HOST.with_name('qualification-227-v1625-retained-98265248-v4')
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
OLD_UNIT=UNIT.replace('-v7.','-v4.')
PREREQ=dict(path='/home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json',sha256='be38dd5344c40df64bb8287dabcb8073391e90c78a16ee1c1d24adfc0cb57c0e')
FAILED=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-inert-startup-alias-failure-dec13-v1/failure.json',sha256='d102503f63aa7fcd9751d91c34373df80f53f5872979c08cc1da023c716369d7')

SCRATCH_FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v5-inert-startup-alias-failure-dec13-v1/failure.json',sha256='16aacafcde3501d6b81f1b42bff91fa54bd65982a46b63a253835b96fd3ee957')

GUARD_FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json',sha256='afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522')

def generation(profile,prereq):
 assert profile['unit']==UNIT and profile['run_root']==str(HOST) and profile['visible_root']==str(VISIBLE)
 assert prereq['unit']==OLD_UNIT and prereq['run_root']==str(OLD) and prereq['visible_root']==str(VISIBLE)
 assert profile['prerequisites']==PREREQ
 assert profile['alias_generation']==dict(source_unit=OLD_UNIT,source_host=str(OLD),unit=UNIT,host=str(HOST),visible=str(VISIBLE),
  preserved_eof_prerequisites=PREREQ,failed_inert=FAILED,failed_scratch_inert=SCRATCH_FAILURE,failed_guard_inert=GUARD_FAILURE,readonly_backing=True,noexec_backing=True,
  writable_view_count=1,undeclared_writable_views_allowed=False)

def source(row,path):
 target=Path(row['target']);root=Path(row['root']);path=Path(path)
 assert row['filesystem']=='ext4' and row['device']=='259:1'
 assert target.is_absolute() and root.is_absolute() and '..' not in target.parts+root.parts
 return root/path.relative_to(target)

def covering(rows,path):
 path=Path(path);matches=[r for r in rows if path.is_relative_to(r['target'])]
 assert matches
 depth=max(len(Path(r['target']).parts) for r in matches)
 found,=[r for r in matches if len(Path(r['target']).parts)==depth]
 return found

def parse_mountinfo(raw):
 assert isinstance(raw,str) and raw.strip()
 def unescape(value):return re.sub(r'\\(040|011|012|134)',lambda m:chr(int(m[1],8)),value)
 result=[]
 for line in raw.splitlines():
  left,right=line.split(' - ',1);a=left.split();b=right.split()
  assert len(a)>=6 and len(b)>=3
  result.append(dict(mount_id=int(a[0]),parent_id=int(a[1]),device=a[2],root=unescape(a[3]),
   target=unescape(a[4]),flags=a[5].split(','),optional=a[6:],filesystem=b[0],source=unescape(b[1])))
 assert len({r['mount_id'] for r in result})==len(result)
 return result

def directories(rows):
 assert set(rows)=={'','state','output'}
 assert len({r['inode'] for r in rows.values()})==3
 for row in rows.values():
  assert set(row)=={'device','inode','birth','mount_id','unique_mount_id'} and row['device']==66305
  assert all(type(row[k]) is int and row[k]>0 for k in ('inode','mount_id','unique_mount_id'))
  assert len(row['birth'])==2 and all(type(v) is int for v in row['birth'])
  assert row['birth'][0]>0 and 0<=row['birth'][1]<1000000000
  assert all(row[k]==rows[''][k] for k in ('mount_id','unique_mount_id'))

def complete(anchor,proof,inputs):
 assert anchor['visible']==str(VISIBLE) and anchor['backing']==str(HOST)
 table=proof['complete_mount_table'];assert table and proof['declared_inputs']==inputs
 assert len({r['mount_id'] for r in table})==len(table) and any(r['target']=='/' for r in table)
 for rows in (anchor['original_host'],anchor['backing_host'],proof['visible_descriptors']):directories(rows)
 old=anchor['original_host'];fresh=anchor['backing_host']
 assert [old[k]['inode'] for k in ('','state','output')]==[81835248,81835249,81835252]
 assert old['']['birth']==old['output']['birth']==[1797136359,477677321]
 host=anchor['host_mount']
 assert host['mount_id']==fresh['']['mount_id'] and 'rw' in host['flags']
 assert source(host,HOST)==Path(anchor['source']) and source(host,VISIBLE)!=Path(anchor['source'])
 for ns in (anchor['host_namespace'],proof['mount_namespace']):
  assert set(ns)=={'device','inode'} and all(type(v) is int and v>0 for v in ns.values())
 assert len(inputs)==len({r['target'] for r in inputs})==7
 a,=[r for r in table if r['target']==str(VISIBLE)]
 assert a['mount_id']==proof['visible_descriptors']['']['mount_id']
 assert a==proof['alias'] and {'rw','noexec'}<=set(a['flags']) and 'ro' not in a['flags']
 assert a['root']==anchor['source'] and source(a,VISIBLE)==Path(anchor['source']) and a['source']==anchor['host_mount']['source']
 ro=covering(table,HOST);assert ro==proof['readonly_backing']
 assert {'ro','noexec'}<=set(ro['flags']) and 'rw' not in ro['flags']
 assert source(ro,HOST)==Path(anchor['source']) and ro['source']==a['source']
 assert proof['mount_namespace']!=anchor['host_namespace']
 for name in ('','state','output'):
  old=anchor['original_host'][name];fresh=anchor['backing_host'][name];seen=proof['visible_descriptors'][name]
  assert fresh['inode'] not in {v['inode'] for v in anchor['original_host'].values()}
  assert all(seen[k]==fresh[k] for k in ('device','inode','birth'))
  assert all(old[k]==fresh[k]!=seen[k] for k in ('mount_id','unique_mount_id'))
  assert covering(table,VISIBLE/name)==a
 for entry in inputs:
  row,=[r for r in table if r['target']==entry['target']]
  assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
 scratch,=[r for r in table if r['target']==str(VISIBLE/'scratch')]
 assert scratch['filesystem']=='tmpfs' and scratch['root']=='/' and scratch['source']=='foundation-227-v7-private-scratch'
 assert sum(r['device']==scratch['device'] for r in table)==1
 assert {'rw','nosuid','nodev'}<=set(scratch['flags']) and not {'ro','noexec'}&set(scratch['flags'])
 index,=[r for r in table if r['target']==str(VISIBLE/'ledger/compact-indexes')]
 assert {'ro','noexec'}<=set(index['flags']) and 'rw' not in index['flags']
 allowed={r['target'] for r in inputs}|{str(VISIBLE/'ledger/compact-indexes')}
 for row in table:
  assert not any(f.startswith(('shared:','master:','propagate_from:')) for f in row['optional'])
  target=Path(row['target']);root=Path(row['root'])
  assert target.is_absolute() and root.is_absolute() and '..' not in target.parts+root.parts
  if row==a:continue
  if target.is_relative_to(VISIBLE) and row!=scratch:
   assert row['target'] in allowed and {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
  if target.is_relative_to(HOST) or (row['device']==a['device'] and root.is_relative_to(anchor['source'])):
   assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
 return True

def fixture(profile,inert,read):
 root=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v7')
 def exact(r,name):assert r['path']==str(root/name);return read(r)
 alias=exact(inert['private_alias'],'private-alias.json')
 layout=exact(inert['fixture_layout'],'fixture-layout.json')
 observed=exact(alias['observation'],'private-alias-observation.json')
 assert alias['unit']==UNIT and alias['invocation']==inert['invocation'] and alias['publication_authorized'] is False
 assert alias['anchor']==layout['alias_anchor']==observed['anchor'] and alias['prerequisites']==profile['prerequisites']==PREREQ
 assert layout['root']==str(HOST) and layout['visible_root']==str(VISIBLE) and layout['inputs']==profile['inputs']
 assert observed['producer_pid']==inert['release']['producer']['main_pid']>1
 proof=alias['proof']
 assert observed['mount_table']==proof['complete_mount_table'] and observed['declared_inputs']==profile['inputs']
 assert observed['mount_namespace']==proof['mount_namespace'] and observed['visible_descriptors']==proof['visible_descriptors']
 assert parse_mountinfo(observed['mountinfo'])==observed['mount_table']
 bootstrap=exact(inert['scratch_bootstrap'],'scratch-bootstrap-plan.json')
 assert bootstrap['schema']=='foundation-227-v7-private-scratch-bootstrap-v1'
 assert bootstrap['purpose']=='inert' and bootstrap['unit']==UNIT and bootstrap['host']==str(HOST) and bootstrap['visible']==str(VISIBLE)
 assert bootstrap['layout']==inert['fixture_layout'] and bootstrap['alias_anchor']==alias['anchor']
 assert bootstrap['inputs']==profile['inputs'] and bootstrap['runner']==profile['runner']
 assert bootstrap['bootstrap']==profile['scratch_bootstrap'] and bootstrap['publication_authorized'] is False
 assert bootstrap['bootstrap']['path']=='/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure/scratch_bootstrap.py'
 assert bootstrap['scratch']==dict(target=str(VISIBLE/'scratch'),source='foundation-227-v7-private-scratch',filesystem='tmpfs',flags=6,options='size=171798691840,nr_inodes=1048576,mode=0700,uid=1000,gid=1000,noswap')
 assert re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',bootstrap['boot_id'])
 assert bootstrap['runner_plan']['path']==str(root/'runner-plan.json')
 return complete(alias['anchor'],proof,profile['inputs'])
