from pathlib import Path
import hashlib
import json
import os

base = Path('/var/lib/jetstreamer')
prior = base/'horizon229-98986209-standalone-disk-v2'
state = base/'horizon229-98986209-trace-disk-v1'
prep = base/'horizon229-98986209-trace-preparation-v1'
old_runtime = prior/'profile.json'
old_preflight = prior/'preflight.json'
source_runtime = prep/'source-profile.json'
fixture = prep/'mounts-verified-drain.json'

def read(path):
    return json.loads(path.read_bytes())

def reference(path):
    with path.open('rb') as stream:
        return {'path':str(path),'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}

def save(path, body, group=None):
    with path.open('x') as output:
        if group is not None:
            os.fchown(output.fileno(),0,group)
        os.fchmod(output.fileno(),0o400 if group is None else 0o440)
        json.dump(body,output,indent=2,sort_keys=True)
        output.write('\n')
        output.flush()
        os.fsync(output.fileno())
    directory = os.open(path.parent,os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return reference(path)

assert os.geteuid()==0
old = read(old_runtime)
preflight = read(old_preflight)
source = read(source_runtime)
mounts = read(fixture)
assert preflight['profile']==reference(old_runtime)
assert mounts['source_profile']==reference(source_runtime)
assert mounts['fixture_drained'] and mounts['namespace_verified'] and not mounts['worker_started']
assert old['bootstrap_custody']==source['bootstrap_custody']
assert old['finalized_census']==source['finalized_census']
assert old['expected_terminal_blockhash']==source['expected_terminal_blockhash']
assert old['expected_terminal_accounts_hash']==source['expected_terminal_accounts_hash']
assert set((a['kind'],a['sha256']) for a in old['readonly_bindings']) == set(
    (a['kind'],a['sha256']) for a in source['readonly_bindings'])
assert all(not row['mode'] & 0o222 for row in source['readonly_bindings'])
assert not Path(source['run_root']).exists()
state.mkdir(mode=0o755)
os.chmod(state,0o755)
replacement = dict(old)
for key in ('unit','run_root','archive','argv','environment','readonly_bindings','continuity','checkpoint_names',
            'car_prefix','disk_bytes_whole_tree','placement_home_bytes','runtime_maximum_seconds',
            'diagnostic_only','expected_failure_slot','semantic_worker_changes'):
    replacement[key]=source[key]
assert source['environment']['JETSTREAMER_HISTORICAL_TRACE']=='1'
assert source['node']==old['node'] and source['worker']==old['worker']
assert source['disk_bytes_whole_tree']==64<<30 and source['runtime_maximum_seconds']==1800
replacement['properties']=dict(old['properties'],RuntimeMaxSec='1800')
replacement['guard_unit']='horizon-229-98986209-trace-disk-protective-v1'
replacement['guard_timer']=replacement['guard_unit']+'.timer'
replacement['terminal_unit']='epoch229-98986209-trace-disk-terminal-v1.service'
# Retain the established collector's 2 GiB envelope; the workerless fixture only
# qualified the producer namespace and did not admit a terminal collector.
assert replacement['terminal_ram_bytes']==2<<30
replacement['standalone_source_profile']=reference(source_runtime)
replacement['exact_disk_namespace_fixture']=reference(fixture)
profile = save(state/'profile.json',replacement,group=1000)
preflight.update(profile=profile,source_profile=reference(source_runtime),
    continuity=source['continuity'],exact_disk_namespace_fixture=reference(fixture))
proof = save(state/'preflight.json',preflight)
print(json.dumps({'profile':profile,'preflight':proof}))
