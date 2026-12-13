"""Capture PID 1 only in the host controller; restricted actors read only themselves."""
from pathlib import Path
import os,re,time
SCHEMA='foundation-227-host-mount-namespace-capture-v1'

def namespace(path):
 s=Path(path).stat()
 return dict(device=s.st_dev,inode=s.st_ino)

def ticks(path):return int(Path(path).read_text().rsplit(')',1)[1].split()[19])

def fields(record,boot,host,now):
 assert set(record)=={'schema','boot_id','controller_pid','controller_start_ticks','controller_mount_namespace','pid1_mount_namespace','recorded_unix_ns'}
 assert record['schema']==SCHEMA
 assert re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot)
 assert record['boot_id']==boot
 assert record['controller_mount_namespace']==record['pid1_mount_namespace']==host
 assert set(host)=={'device','inode'} and all(type(v) is int and v>0 for v in host.values())
 assert type(record['controller_pid']) is int and record['controller_pid']>1
 assert type(record['controller_start_ticks']) is int and record['controller_start_ticks']>0
 assert type(record['recorded_unix_ns']) is int and 0<=now-record['recorded_unix_ns']<90_000_000_000
 return record

def capture():
 assert os.geteuid()==0 and __debug__
 pid=os.getpid();start=ticks('/proc/self/stat');boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 host=namespace('/proc/self/ns/mnt');manager=namespace('/proc/1/ns/mnt')
 record=dict(schema=SCHEMA,boot_id=boot,controller_pid=pid,controller_start_ticks=start,
  controller_mount_namespace=host,pid1_mount_namespace=manager,recorded_unix_ns=time.time_ns())
 fields(record,boot,host,time.time_ns())
 assert ticks('/proc/self/stat')==start and namespace('/proc/self/ns/mnt')==namespace('/proc/1/ns/mnt')==host
 return record

def recheck(record):
 now=capture()
 assert {k:v for k,v in now.items() if k!='recorded_unix_ns'}=={k:v for k,v in record.items() if k!='recorded_unix_ns'}
 return fields(record,now['boot_id'],now['controller_mount_namespace'],time.time_ns())

def bootstrap_fields(settings,scope,backing,anchor,boot,now):
 assert set(settings)=={'schema','scope','backing','boot_id','host_mount_namespace','host_controller'}
 assert settings['schema']=='foundation-227-98265248-private-bootstrap-scope-v4'
 assert settings['scope']==scope and settings['backing']==backing
 assert settings['host_mount_namespace']==anchor['host_namespace']
 assert settings['boot_id']==boot
 fields(settings['host_controller'],boot,settings['host_mount_namespace'],now)
 return settings
