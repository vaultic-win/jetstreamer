"""Derive the retry from the previously approved E212 inputs, preserving each prior byte."""
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PRIOR = HERE.with_name("epoch212_91692166_retained")
FIXTURE = HERE.with_name("epoch212_91692166_namespace_retry_v2")
DISPATCH = HERE.with_name("epoch264_114156709_after212_dispatch_v2")
DONOR = "c96711c4c9c7372f0f43097ada11f3c6334fabb1"
RESTORED_DONOR = "a55c2ee29b5f03c9b65cca917fd5e31aabe2d3cf"
SOURCE = "23692ac58579cba545748f4926d0ac3fb4c7bea4"
OLD = json.loads((PRIOR / 'basis.json').read_bytes())
DEPLOYMENT = '/home/ubuntu/.jetstreamer-private/212-91692166-profile-dec13-v2'
FIXED = {
    '91692166-retained-disk-dec13-v1':'91692166-retained-disk-dec13-v2',
    '91692166-workerless-joint-dec13-v1':'91692166-workerless-joint-dec13-v2',
    '91692166-worker-eof-joint-dec13-v1':'91692166-worker-eof-joint-dec13-v2',
    'qualification-212-91692166-retained-v1':'qualification-212-91692166-retained-v2',
    '91692166-retained-disk-v1.service':'91692166-retained-disk-v2.service',
    '91692166-retained-disk-protective-v1':'91692166-retained-disk-protective-v2',
    '91692166-retained-disk-terminal-v1.service':'91692166-retained-disk-terminal-v2.service',
    '91692166-retained-disk-startup-v1.scope':'91692166-retained-disk-startup-v2.scope',
    '91692166-retained-verification-dispatch-v1.service':'91692166-retained-verification-dispatch-v2.service',
    '91692166-retained-verification-collect-v1.service':'91692166-retained-verification-collect-v2.service',
    '91692166-retained-private-verification-v1':'91692166-retained-private-verification-v2',
    '91692166-profile-from-namespace-dec13-v1':'91692166-profile-dec13-v2',
    'epoch212_91692166_retained/':'epoch212_91692166_retained_retry_v2/',
    'epoch212_91692166_namespace/':'epoch212_91692166_namespace_retry_v2/',
    'epoch264_114156709_after212_dispatch_v1/':'epoch264_114156709_after212_dispatch_v2/',
    'epoch212-private-91692166-retained-disk-window':'epoch212-private-91692166-retained-disk-retry-window',
    'monitor-hourly212-91692166-retained-disk-terminal':'monitor-hourly212-91692166-retained-disk-terminal-v2',
    'retained212-91692166-':'retained212-91692166-v2-',
    'retained212_91692166':'retained212_91692166_v2',
    'retained_212_91692166':'retained_212_91692166_v2',
    'hourly212_91692166':'hourly212_91692166_v2',
    'RETAINED_91692166_212':'RETAINED_91692166_212_V2',
    'retained_91692166_profile':'retained_91692166_v2_profile',
    'retained_proof_91692166':'retained_proof_91692166_v2',
    'EPOCH212_91692166_RETAINED_DISK':'EPOCH212_91692166_RETAINED_DISK_V2',
}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def encode(body):
    return (json.dumps(body,sort_keys=True,indent=2)+'\n').encode()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def shift(s,extra=None):
    rules=FIXED | (extra or {})
    return re.sub('|'.join(map(re.escape,rules)),lambda m:rules[m[0]],s)
def bind_docs(pins):
    return {OLD['metadata_pins'][k]:v for k,v in pins.items()}
def worker_source():
    raw=(FIXTURE/'worker_exec_probe.py').read_text()
    result=once(raw,'91692166-worker-eof-joint-dec13-v2.service','91692166-retained-disk-v2.service')
    result=once(result,"profile['replay_admitted']","profile['production_admitted']")
    assert result==shift((PRIOR/'worker_exec_probe.py').read_text())
    return result
def helpers():
    return {
      'epoch227_split_startup': HERE.parent/'epoch229_98977566_trace/epoch227_split_startup.py',
      'epoch229_demotion_startup': HERE.parent/'epoch229_demotion_startup.py',
      'disk_layout': HERE.parent/'epoch230_99633916_disk_runtime/disk_layout.py',
      'mount_namespace': FIXTURE/'mount_namespace.py',
      'worker_exec_probe': HERE/'worker_exec_probe.py',
    }
def startup(pins):
    raw=(PRIOR/'disk_startup.py').read_text()
    assert sha(raw.encode())=='adf015b5f8a72235b0c03894f996f72ff13568a43599aca2dacb4a29d94a02c8'
    text=shift(raw,bind_docs(pins)).replace('import importlib.util\n','')
    assert (HERE/'worker_exec_probe.py').read_text()==worker_source()
    digests={k:sha(p.read_bytes()) for k,p in helpers().items()}
    loader=once((HERE/'asset_loader.py.in').read_text(),'__ASSET_PINS__',json.dumps(digests,sort_keys=True,indent=4))
    text=text[:text.index('def sibling(')]+loader+text[text.index('\n\nnative = sibling'):]
    for key in ('worker_exec_probe','mount_namespace'):
        expr=f'assert hashlib.sha256(Path({key}.__file__).read_bytes()).hexdigest()'
        line,=[line for line in text.splitlines() if expr in line]
        text=once(text,line,line[:line.index('assert')]+'checked_bytes("'+key+'")')
    text=once(text,'    proof=mount_namespace.bootstrap(','''    proof_directory((state/'bootstrap-proof').lstat())
    assert native.HEX_INVOCATION.fullmatch(os.environ['INVOCATION_ID'])
    proof=mount_namespace.bootstrap(''')
    text=once(text,'        os.fchmod(out.fileno(),0o440)','''        os.fchmod(out.fileno(),0o440)
        proof_file(os.fstat(out.fileno()))''')
    text=once(text,'    ref,proof,_=native.read_document(STATE/',"""    proof_directory((STATE/'bootstrap-proof').lstat())
    proof_file((STATE/'bootstrap-proof'/f'{invocation}.json').lstat())
    ref,proof,_=native.read_document(STATE/""")
    text=once(text,'    assert ready["runner_sha256"]','''    assert ready["asset_hashes"] == HELPERS
    assert ready["runner_sha256"]''')
    text=once(text,'        "runner_sha256": hashlib.', '''        "asset_hashes": HELPERS,
        "runner_sha256": hashlib.''')
    return text
