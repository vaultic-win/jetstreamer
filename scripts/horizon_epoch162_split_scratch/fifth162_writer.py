"""Register the fifth 162 reader after the accepted adjacent-170 writer."""
import ast
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import derive_fifth162 as scope
sys.path[:0] = [str(HERE.parent/'horizon_epoch170_checkpoint_suffix'),
                str(HERE.parent/'horizon_epoch143_bounded_entry_20261126_v1/writer')]
from stage_next_hourly170_cadence import lift
from following_prepare import need, read

one = scope.one


def preceding_170_transition(source):
    """Give the V58 reader the same verified historical configuration as the normal cadence."""
    helper = '''def before_adjacent_170(fleet, config):
    import adjacent_hourly170_status as receiver
    projected = receiver.history_config(fleet, config)
    row = fleet.get(receiver.FIELD)
    active = [item for item in fleet["actual_active_private_diagnostics"] if item["epoch"] == 170]
    need(active == ([row] if receiver.active(row) else []), "unregistered private 170 owner")
    if row and row["observer_config"]:
        actor = checked(row["actor_ref"])
        iid = actor["producer_invocation_id"]
        scope = receiver.interface()
        log = Path(scope["log"]).lstat()
        need(row["phase"] == "worker" and row["actor"] == actor and row["unit"]["InvocationID"] == iid
             and int(row["unit"]["MainPID"]) == actor["producer_pid"] and row["release"] == bound(Path(scope["release_path"]))
             and row["observer_config"] == dict(range="170", producer_unit=receiver.UNIT, controller_unit=receiver.UNIT,
                 expected_producer_invocation_id=iid, expected_controller_invocation_id=iid,
                 scratch_path=str(Path(scope["run"])/"scratch"), worker_executable_basename="historical-worker",
                 append_log=dict(path=scope["log"], device=log.st_dev, inode=log.st_ino)),
             "different adjacent 170 invocation or observer configuration")
    return projected


'''
    source = one(source, "def native_assignments(fleet):", helper + "def native_assignments(fleet):")
    call = "    config = next_hourly170_status.history_config(fleet, config)"
    return one(source, call, "    config = before_adjacent_170(fleet, config)\n" + call)


def cycle(source, before):
    after=before+1
    code=lift(source,before,after)
    line,=re.finditer(r'^( *)import fourth162_route as second162_route$',code,re.M)
    indent=line[1]
    code=one(code,line.group(),line.group()+'\n'+indent+'fourth162_route = second162_route\n'
             +indent+f'if FAILED166_VERSION >= {after}:\n'+indent+'    import fifth162_route as second162_route')
    line,=re.finditer(r'^( *)modules.extend\(\[second162_route,second162_route.fourth,second162_route.progress,fourth162_bindings\]\)$',code,re.M)
    indent=line[1]
    code=one(code,line.group(),line.group().replace('second162_route','fourth162_route')+'\n'
             +indent+f'if FAILED166_VERSION >= {after}:\n'+indent+'    import fifth162_bindings\n'
             +indent+'    modules.extend([second162_route,second162_route.fifth,second162_route.progress,fifth162_bindings])')
    return code


def transition(owner, package, ready, before):
    src=(HERE/'fifth162_transition.py').read_text()
    for name, value in [('OWNER',owner),('PACKAGE',package),('READY',ready)]:
        src=one(src,name+' = None',f'{name} = {value!r}')
    return one(src,'import transition_v82 as prior',f'import transition_v{before} as prior')+f'\nV{before}_SHA = OWNER["sha256"]\nV{before}_SEAL = PACKAGE["sha256"]\n'


def build(files, owner, package, active, before):
    info, old=scope.contract()
    inherited=read(active['ready'])
    prior_dir=Path(package['path']).parent
    target=prior_dir.with_name(f'tools-cold168-retry5-failed166-v{before+1}-entry146')
    need(before>=82 and active['new']['program']==str(prior_dir/'status_cycle.py')
         and package==inherited['package'] and inherited['fourth162_interface']==scope.run.reference(scope.run.OLD_INTERFACE)
         and inherited['adjacent_hourly170_interface'] and inherited['third_hourly143_contract']
         and inherited['successor169_interface'] and inherited['epoch167_assembly_owner'] is not None
         and inherited['publication168'] and 'fifth162_interface' not in inherited,
         'missing incumbent observer or changed 162 predecessor')
    router=scope.move_names(files['fourth162_route.py'][0].decode())
    for a,b in ((old['previous']['sha256'],scope.PREVIOUS['sha256']),('fbac5918bc594780b255eeb22ce87187',scope.run.OLD_IID),
                ('70_004_938','70_011_989'),('70_011_988','70_019_040'),('7051','7052')):
        need(a in router,'different preceding 162 router')
        router=router.replace(a,b)
    progress=files['fourth162_progress.py'][0].decode().replace('162-fourth-replay-','162-fifth-replay-')
    progress=one(progress,'70_004_938 <= slot <= 70_011_988','70_011_989 <= slot <= 70_019_040')
    progress=one(progress,old['guard']['sha256'],info['guard']['sha256'])
    bindings=dict(INTERFACE=scope.INTERFACE,SCOPE=info['scope'],OPERATOR=info['provider'],READER=info['reader'])
    updates={'fifth162_route.py':router,'fifth162_progress.py':progress,'fifth162_status.py':Path(info['reader']['path']).read_text(),
             'fifth162_bindings.py':''.join(f'{k} = {v!r}\n' for k,v in bindings.items()),
             'fifth162_provider.json':json.dumps(info['provider'],sort_keys=True)+'\n',
             'transition_v58.py':preceding_170_transition(files['transition_v58.py'][0].decode()),
             'status_cycle.py':cycle(files['status_cycle.py'][0].decode(),before),
             f'transition_v{before+1}.py':transition(owner,package,active['ready']['sha256'],before)}
    # Limit the verified projection to the point where each old 162 observer runs.
    # The 143/169 and earlier cutovers still check the complete head independently.
    for n,anchor,replace in (
        (62,'    fleet = earlier_fleet(before_fourth(fleet))',
         '    from fifth162_route import earlier_fleet as before_fifth\n    fleet = earlier_fleet(before_fourth(before_fifth(fleet)))'),
        (68,'    fleet = earlier_fleet(fleet)',
         '    from fifth162_route import earlier_fleet as before_fifth\n    fleet = earlier_fleet(before_fifth(fleet))'),
        (74,'    third = route.third_terminal(fleet)',
         '    from fifth162_route import earlier_fleet as before_fifth\n    fleet = before_fifth(fleet)\n    third = route.third_terminal(fleet)')):
        name=f'transition_v{n}.py'
        updates[name]=one(files[name][0].decode(),anchor,replace)
    previous=read(read(inherited['old_owner'])['ready'])['package']
    cut=files[f'cutover{before}.py'][0].decode()
    cut=re.sub(r'(cutover|[vV])('+str(before-1)+'|'+str(before)+')',lambda m:m[1]+str(int(m[2])+1),cut)
    for name,path in (('OLD',prior_dir.name),('NEW',target.name)):
        cut,n=re.subn('^'+name+r' = BASE / [^\n]+',name+' = BASE / '+repr(path),cut,flags=re.M)
        need(n==1,'changed cutover '+name)
    cut=one(cut, previous['sha256'], package['sha256'])
    updates[f'cutover{before+1}.py']=one(cut,inherited['old_owner']['sha256'],owner['sha256'])
    for name in ('full170_status.py','cold170_status.py','joint168_status.py'):
        previous_text=files[name][0].decode()
        anchor=repr(prior_dir.name)+')'
        need(anchor in previous_text,'unknown package allowlist '+name)
        updates[name]=previous_text.replace(anchor,repr(prior_dir.name)+', '+repr(target.name)+')')
    for name,body in updates.items():
        if name.endswith('.py'):
            ast.parse(body,filename=name)
    return target,{k:v.encode() for k,v in updates.items()}
