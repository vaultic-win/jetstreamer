"""Pure scope assembly from root-supplied exact metadata. No observation/admission."""
from pathlib import Path
import hashlib
import runpy

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / 'contract.py'))
C, need, KIT = T['C'],T['need'],T['KIT']


def render(profile, node_binding, request, source_hashes):
    need(set(request) == {'admission','guard_policy','boot_id','host_mount_namespace',
                          'host_network_namespace','native_release_sha256'}, 'exact external admission descriptors')
    required = {'fixture.py','production/namespace.py','mount_namespace.py','source-contract.json'}
    need(set(source_hashes) == required, 'exact executable source set')
    s = dict(schema='foundation-231-99958116-parent-exec-view-scope-v1',
             phase='parent-exec-rejected-argv',unit=T['UNIT'],guard_unit=T['GUARD_UNIT'],kit=str(KIT),
             profile_reference=C['PROFILE'],parent_confirmation=C['PARENT'],negative=C['NEGATIVE'],eof=C['EOF'],
             profile=dict(run_root=str(C['ROOT']),file_bindings=profile['readonly_bindings']),
             node_exec_binding=node_binding,properties=T['properties'](profile,node_binding),
             guard=C['GUARD'],probe_argv=[profile['node']['path'],T['PROBE']],
             replay_admitted=False,publication_authorized=False,production_actor_qualified=False,**request)
    for field,name in [('actor','fixture.py'),('namespace_source','production/namespace.py'),
                       ('mount_helper','mount_namespace.py'),('source_contract','source-contract.json')]:
        s[field] = C['ref'](KIT / name,source_hashes[name])
    T['validate_scope'](s,profile)
    return s
