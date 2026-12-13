"""Root-dispatched user-context metadata capture. No archive or credential export."""
from pathlib import Path
import datetime,hashlib,json,os,runpy,stat,subprocess,time
from urllib.request import Request,urlopen
C=runpy.run_path(str(Path(__file__).resolve().with_name('contract.py')))

def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def remaining(deadline,limit):
 left=deadline-time.monotonic();assert left>0,'metadata capture deadline expired'
 return min(left,limit)
def safe_file(path):
 s=path.lstat();assert path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o400 and s.st_size<=C['MAXIMUM_FILE_BYTES']
 return s

def store(path,data):
 assert path.parent==C['CAPTURE'] and len(data)<=C['MAXIMUM_FILE_BYTES']
 sizes={x.name:safe_file(x).st_size for x in path.parent.iterdir()}
 assert sum(sizes.values())-sizes.get(path.name,0)+len(data)<=C['MAXIMUM_TOTAL_BYTES'],'metadata evidence cap exceeded'
 if os.path.lexists(path):
  before=safe_file(path);assert path.read_bytes()==data and path.lstat()==before,'different retry refused'
 else:
  fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 assert sum(x.stat().st_size for x in path.parent.iterdir() if x.is_file())<=C['MAXIMUM_TOTAL_BYTES']
 return dict(path=str(path),sha256=hashlib.sha256(data).hexdigest())

def call(query,deadline):
 root=C['CAPTURE'];name=query['id'];qref=store(root/(name+'.request.json'),encode(query));path=root/(name+'.response.json')
 if os.path.lexists(path):
  before=safe_file(path);raw=path.read_bytes();assert path.lstat()==before
 else:
  for attempt in range(2):
   try:
    wire=Request(C['RPC'],json.dumps(query).encode(),headers={'Content-Type':'application/json'})
    with urlopen(wire,timeout=remaining(deadline,20)) as f:raw=f.read(C['MAXIMUM_FILE_BYTES']+1)
    assert len(raw)<=C['MAXIMUM_FILE_BYTES'],'oversize metadata response'
    reply=json.loads(raw);assert reply.get('result') is not None and 'error' not in reply
    break
   except (OSError,ValueError,AssertionError):
    if attempt==1:raise
    time.sleep(min(1,remaining(deadline,1)))
 reply=json.loads(raw);assert reply['id']==query['id'] and reply['jsonrpc']=='2.0' and reply.get('result') is not None and 'error' not in reply
 result=dict(request=qref,response=store(path,raw));time.sleep(min(1,remaining(deadline,1)))
 return result,reply

def authenticate(role,deadline):
 # Existing enrolled GCloud account is used in place; no token is read or saved.
 out=subprocess.run(['gcloud','storage','objects','describe',C['uri'](role),'--format=json','--quiet'],capture_output=True,timeout=remaining(deadline,45))
 assert out.returncode==0 and len(out.stdout)<=65536,'GCS metadata lookup failed'
 row=json.loads(out.stdout);identity=C['object_identity'](role,row)
 ref=store(C['CAPTURE']/(role+'.gcs-metadata.json'),encode(row))
 return dict(target=C['uri'](role),metadata=ref,identity=identity,authenticated=True,payload_bytes_read=0,captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat())

def capture():
 assert __debug__ and os.geteuid()==1000
 root=C['CAPTURE'];root.mkdir(mode=0o700,exist_ok=True)
 assert root.resolve()==root and root.stat().st_uid==1000 and stat.S_IMODE(root.stat().st_mode)==0o700
 # A completed capture is immutable. Retry incomplete captures in place only.
 assert not os.path.lexists(root/'retrieval.json'),'completed capture already exists'
 deadline=time.monotonic()+C['DEADLINE_SECONDS'];started=datetime.datetime.now(datetime.timezone.utc).isoformat()
 objects={role:authenticate(role,deadline) for role in C['OBJECTS']}
 pages=[];slots=[]
 for q in C['pages']():
  pair,response=call(q,deadline);slots.extend(C['finalized_page'](q,response));pages.append(pair)
 assert len(slots)>=2 and slots[-1]==C['LAST']
 edges={};boundaries={}
 for slot in (C['PREV'],slots[0],C['LAST']):
  pair,response=call(C['boundary'](slot),deadline);edges[str(slot)]=response['result'];boundaries[str(slot)]=dict(pair,result=response['result'])
 summary=C['assess'](slots,edges)
 receipt=dict(schema='foundation-212-91692166-finalized-capture-v1',source=C['RPC'],started_at=started,captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),objects=objects,pages=pages,boundaries=boundaries,finalized_slots=slots,summary=summary,network_metadata_only=True,payload_read=False,source_qualified=False,admission_issued=False,publication_authorized=False)
 remaining(deadline,1)
 return store(root/'retrieval.json',encode(receipt))
if __name__=='__main__':print(json.dumps(capture(),sort_keys=True))
