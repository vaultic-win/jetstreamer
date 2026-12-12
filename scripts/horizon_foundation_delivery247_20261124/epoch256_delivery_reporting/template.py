"""Produce a nonexecuting integration diff against the five designated v1001 scripts.

Read source text only. No import or execution of a reporting controller.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import sys

ROLES = ('run-v1001-current-phases-v13.py','reporting-config-v1001-v2.py',
         'accept-native-v1001-v9.py','publish-scheduled-v1001-root-v12.py',
         'report-v1001-root-v12.py')
HERE = Path(__file__).resolve().parent


def splice(role, src):
    path = HERE/'report256.py'
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    code = ("import runpy,hashlib\n"
            "helper256=Path(__file__).with_name('report256.py')\n"
            f"assert hashlib.sha256(helper256.read_bytes()).hexdigest()=='{digest}'\n"
            "e256=runpy.run_path(str(helper256))\n")
    def rep(old,new):
        nonlocal src
        assert src.count(old)==1, (role,old)
        src = src.replace(old,new)
    if role != ROLES[4]:
        rep('from pathlib import Path\n','from pathlib import Path\n'+code)
    if role == ROLES[0]:
        # Never replace nr/fr. They identify the original E212 handoff.
        rep("o=p.parse_args()",
            "p.add_argument('--pipeline256');p.add_argument('--completed256');p.add_argument('--deleted256',nargs=2);o=p.parse_args()")
        rep("x=options(o.board,o.controls);raw=",
            """x=options(o.board,None)
    if o.pipeline256:e256['root_claim'](o,x)
    else:assert not (o.controls or o.completed256 or o.deleted256)
    raw=""")
    elif role == ROLES[1]:
        rep("allowed.add('pending_board_event')","allowed.update(('pending_board_event','delivery256'))")
        rep('    return result\ndef checked_operator',
            """    # A later cycle explicitly supplies its evidence again. No regression to
    # an earlier stage and no byte changes to an existing claim, drain or deletion.
    if 'delivery256' in result:
        assert all(overrides['delivery256'][k]==v for k,v in result['delivery256'].items())
    if 'delivery256' in overrides:
        assert 'native_acceptance' in overrides and 'fleet_acceptance' in overrides
        result['delivery256']=overrides['delivery256']
    return result
def checked_operator""")
        rep("    return expected\n\ndef checked_status_inventory", """    if 'deletion' in config.get('delivery256',{}):
        e256['checked'](config,bound)
        expected.remove('256')
    return expected

def checked_status_inventory""")
        rep('    current_controls(config)\n',"""    current_controls(config)
    if 'delivery256' in config:
        e256['check_pair'](config,bound)
        e256['checked'](config,bound)
""")
    elif role == ROLES[2]:
        rep("for build in (native,qualified):",
            """delivery256=e256['checked'](bindings,config_helper['bound']) if 'delivery256' in bindings else None
relocation=e256['prove_relocation'](git,tip,(native,qualified)) if delivery256 else None
for build in (native,qualified):""")
        rep("        assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+name])).hexdigest()==digest,name",
            """        current=relocation['exact_published_copy'] if relocation and name==relocation['build_module'] else name
        assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+current])).hexdigest()==digest,name""")
        rep("assert native['artifact']==ref(Path(native['artifact']['path']))",
            """if relocation:
    native_source_equivalence.update(exact_module_relocation=relocation,all_compiled_inputs_at_same_paths=False)
assert native['artifact']==ref(Path(native['artifact']['path']))""")
        rep("    cfg=save(NEW/'observer-config.json',config)",
            """    if delivery256:e256['observer_config'](config)
    cfg=save(NEW/'observer-config.json',config)""")
        rep("=={'253-253','256-256'}","==({'253-253'} if delivery256 else {'253-253','256-256'})")
        rep("plan=config_helper['deduplicate_gate_evidence'](plan)",
            """if delivery256:e256['fleet_plan'](plan,delivery256)
plan=config_helper['deduplicate_gate_evidence'](plan)""")
        rep('for immutable_output in (SAMPLE,NEW/',"""if delivery256:e256['reconcile'](result,delivery256)
for immutable_output in (SAMPLE,NEW/""")
    elif role == ROLES[3]:
        rep("assert sum(row['state'] == 'remote-ready' for row in fleet['epochs']) == len(data['r2_pairs'])",
            """has256='delivery256' in bindings
if not has256:assert sum(row['state'] == 'remote-ready' for row in fleet['epochs']) == len(data['r2_pairs'])""")
        loc = "assert {212,229,230,253,256,264,266} <= set(locations) <= {212,227,229,230,231,253,256,264,266}"
        rep(loc,loc+"\nif has256:locations.pop(256)")
        rep("    last=predecessor['memory_target'];assert last['valid']",
            """    last=e256['last_valid'](fleet,bindings['previous_fleet'],config_helper['bound'])
    assert last['valid']""")
        rep("str(target.get('reason')", "str(target.get('limiting_gate') or target.get('reason')")
        rep("for e in locations:\n    measurements[e]['launch']",
            """if has256:
    e256['join_dashboard'](data,lanes,closed_phases,measurements,fleet,bindings,accepted_plan,mod,config_helper['bound'],stamp)
    assert {r['epoch'] for r in fleet['epochs'] if r['state']=='remote-ready'} == {r['epoch'] for r in data['r2_pairs']}
for e in locations:
    measurements[e]['launch']""")
        rep("    if row.get('eta_basis'):", "    if has256 and row['epoch']==256:continue\n    if row.get('eta_basis'):")
        rep("assert fresh['anomalies']==0", """assert fresh['anomalies']==0
if has256:
    current256=e256['inventory256'](fresh)
    earlier256=e256['inventory256'](fleet['inventory'])
    if current256['state']=='ready-pair' or earlier256['state']=='ready-pair':
        assert current256==earlier256, 'E256 readiness changed after the fleet cut'""")
        rep("verification=[e for e in closed_phases if lanes[e]['state']=='Progressing']",
            "verification=[e for e in closed_phases if lanes[e]['state']=='Progressing' and lanes[e]['work']!='R2 upload']")
        rep("classified = {str(row['epoch'])", """if has256 and '256' in results and results['256'].get('sidecar_race_detected'):
    results['256']['outcome']='sidecar changed during refresh, reconcile delivery before accepting'
classified = {str(row['epoch'])""")
        rep("incidents = {str(epoch):", """if has256 and 256 not in closed_phases:
    unresolved[256]=('Verified delivery and ready pair. Conditional status cleanup and authenticated absence pending.'
                     if 'completion' in bindings['delivery256'] else 'Uploader inactive. Verify the exact terminal and drain before handoff.')
incidents = {str(epoch):""")
    elif role == ROLES[4]:
        rep('and nine status readbacks complete','and expected status readbacks complete')
    else:
        raise ValueError(role)
    ast.parse(src)
    return src


def render(root):
    for role in ROLES:
        old = (root/role).read_text()
        after = splice(role,old)
        yield from difflib.unified_diff(old.splitlines(True),after.splitlines(True),'a/'+role,'b/'+role,n=1)


if __name__=='__main__':
    assert __debug__
    sys.stdout.writelines(render(Path(sys.argv[1])))
