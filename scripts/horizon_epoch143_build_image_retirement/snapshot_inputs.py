"""Check and retire one closed bootstrap after a live origin and masked complete-roster proof."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

RT=Path('/var/lib/jetstreamer/horizon_runtime_data')
BASE=RT/'root-0156-build-image-retirement-review-20261129-v1'
OP=BASE/'snapshot-inputs-operator-v2'
WORK=BASE/'snapshot-inputs-build-v1'
TOOL=BASE/'snapshot-inputs-tools-v2'
CONTROLLER=OP
COMPILED=BASE/'snapshot-inputs-build-v2'
TERMINAL_SCOPE='168-terminal'
TERMINAL_CONTROLLER=BASE/'snapshot-terminal168-controller-v3'
if Path(__file__).resolve().parent == TERMINAL_CONTROLLER:
    CONTROLLER=TERMINAL_CONTROLLER
    TOOL=BASE/'reader168-tools-v2'
PRICE=RT/'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
CREDENTIALS=Path('/home/sol/.jetstreamer-private/next-170-169-bootstrap-20261128.lIpsC5N8/epoch-169-input/BOOTSTRAP_CUSTODY.json')
NAMES={168:'snapshot-72994766-B9ETcpnA6DWUEweDVfBTjqJjXML6GmHdbtXWZKBZEZ6J.tar.zst',199:'snapshot-86397997-2Qqd3vyqYQByQGbmzyXE9GgG5X5C3xRUSFSdDnsiBSaw.tar.zst'}
DIRS={168:Path('/home/sol/.jetstreamer-private/epoch168-tail-source-20261126.IsliDR5k/gcs-tail-pair.Ify3Ueef'),199:RT/'epoch199-hourly-tail-source-20261126-v1/inputs'}
NAMES[TERMINAL_SCOPE]='snapshot-73015141-AMGwDZrCFvsqDGXU4cYAxCLFmea8tAmFREpNgcVtmNVi.tar.zst'
DIRS[TERMINAL_SCOPE]=DIRS[168]
M=1<<20


def need(ok,message):
    if not ok: raise ValueError(message)


def origin(api,epoch):
    if epoch in (168,TERMINAL_SCOPE):
        kind='terminal' if epoch==TERMINAL_SCOPE else 'bootstrap'
        old=api['fixed'](RT/'epoch168-tail-authenticated-source-20261126-v1/AUTHENTICATED_INPUT_CUSTODY.json','04a7aed3cf2bfa2f392f13fcac8332f882587f23607eae27323efd87e33d3865')[kind]
    else:
        old=api['fixed'](DIRS[199].parent/'gcs-metadata.json','8c26c4f809a8784a2ba7bc40187672adb6d088747fe5f466928947221a7afe28')
    cred=api['fixed'](CREDENTIALS,'2f14031b351b0d98471e65fc47c90a09b7889fcbf69aee60910d25da61da5ad6')
    need(api['ref'](Path(cred['gcloud_bin']))['sha256']==cred['gcloud_bin_sha256'], 'GCS CLI changed')
    uri='gs://'+old['bucket']+'/'+old['name']+'#'+old['generation']
    cmd=['/usr/sbin/runuser','-u','sol','--','/usr/bin/env','CLOUDSDK_CONFIG=/home/sol/.config/gcloud','CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true','CLOUDSDK_CORE_DISABLE_PROMPTS=true',cred['gcloud_bin'],'--account',cred['gcloud_account'],'--billing-project',cred['billing_project'],'storage','objects','describe',uri,'--format=json']
    current=json.loads(subprocess.check_output(cmd,timeout=30))
    keys=('bucket','name','size','generation','md5_hash','crc32c_hash')
    need(all(current[k]==old[k] for k in keys),'restore metadata differs for '+uri)
    return {k:current[k] for k in keys}


def assigned_funding(q):
    # Under P73 the frozen 169 producer contributes its sampled floor. 162 adds
    # its second control reservation and the 16 MiB evidence commitment above it.
    base=q['base_169']; frozen=base['native']['frozen_original_169'];account=base['accounting']
    control=frozen['original_control_bytes']; floor=base['protected_home']
    need(control==64*M and frozen['nonwriting_lease_observed'] and frozen['resource_credit_bytes']==0
         and base['guard_floor']==frozen['original_protected_floor']==frozen['required_home']==floor+control
         and frozen['previous_required_home']-frozen['removed_future_output']==base['guard_floor']
         and q['guard_floor']==max(base['guard_floor'],floor+2*control)+16*M,
         'sample does not reproduce P73 native protected and second-control floors')
    return dict(control=control,additional_control=q['guard_floor']-base['guard_floor'],
                original_output=frozen['removed_future_output'],successor_control=frozen['successor_control'],
                successor_output=frozen['successor_future_output'],retained_partial=frozen['occupied_home_bytes'],
                remaining_output=base['remaining_output'],compiler=account['compiler']['image_physically_funded_bytes'],
                build_home=account['rooms']['build_home'],build_ram=account['rooms']['build_ram'],
                recovery_ram=account['recovery']['maximum_memory'],additional_package=account['new_package_bytes'])


def projection(api,scope):
    # Bind to the installed price and writer, not a cached price or previous board sample.
    (pv,provider),(wv,writer)=api['current']()
    pp=api['package'](provider);wp=api['ref'](writer)
    q=runpy.run_path(str(provider/'capacity.py'))['complete_roster'](False,active143_for_retry=True)
    latest=max(RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    need(q['package']==pp and q['writer']==wp and q['fleet']==api['ref'](latest) and not q['resource_credit_bytes'] and not q['preparation_only'],'stale or incomplete roster')
    fleet=api['read'](q['fleet']);need(fleet['owner']=='/root','unexpected campaign owner')
    active=api['read'](wp);program=Path(active['new']['program']); ready=api['read'](active['ready']);need(ready['package']==api['package'](program.parent),'writer package changed')
    if scope==TERMINAL_SCOPE:
        # Use the writer's actual --check-entry call and its latest committed
        # observations. Historical handoff validators expect enrollment-time views.
        entry=json.loads(subprocess.check_output([
            '/usr/bin/python3','-IB',str(program),'--check-entry'],timeout=30))
        need(entry==ready['package'] and fleet['all_active_status_reports_authenticated_readback'],
             'active writer entry or authenticated observation changed')
        writer_version_matches=program.parent.name==f'tools-cold168-retry5-failed166-v{wv}-entry146'
        observer=fleet['sole_next_observer']
        api['read'](observer)
        protected={r['unit']['Id']:r['unit']['InvocationID']
                   for key in ('actual_executing_replays','actual_active_private_diagnostics','actual_active_bootstraps')
                   for r in fleet[key]}
        terminal=ready['terminal_private_invocations']
    else:
        env=runpy.run_path(str(program))
        assigned,terminal=env['transition_v'+str(wv)].native_assignments(fleet)
        protected={unit:row['iid'] for unit,row in assigned.items()}
        observer=None
        writer_version_matches=env['FAILED166_VERSION']==wv
    actors=sorted([r['unit'],r['invocation_id']] for r in q['base_169']['native']['observed_actors'])
    inventory=api['read'](fleet['authenticated_inventory'])
    publication_epochs={168} if scope==TERMINAL_SCOPE else {168,199}
    rows={r['epoch']:r for r in inventory['entries'] if r['epoch'] in publication_epochs}
    need(set(rows)==publication_epochs and all(row['state']=='ready-pair' for row in rows.values())
         and writer_version_matches and api['current']()==((pv,provider),(wv,writer)),
         'publication or active writer changed')
    if scope==TERMINAL_SCOPE:
        funding=dict(required_ram=q['required_ram'],closed_167=q['closed_167_suballocations'],
                     resource_credit=q['resource_credit_bytes'])
    else:
        funding=assigned_funding(q)
    return dict(price=pp,writer=wp,fleet=q['fleet'],inventory=fleet['authenticated_inventory'],ready=rows,actor_ids=actors,protected=protected,terminal=terminal,observer=observer,resource_credit=q['resource_credit_bytes'],installed_floors=q['observed_sibling_guard_floors'],
                assigned_funding=funding,required_above_floor=q['required_home']-q['guard_floor'],
                native_measurements={k:q[k] for k in ('available_home','guard_floor','required_home')})


def mask(epoch):
    need(os.readlink('/proc/self/ns/mnt')!=os.readlink('/proc/1/ns/mnt'), 'private mount namespace required')
    parents=[DIRS[epoch]]
    if epoch==199:
        parents.append(Path('/home/sol/.jetstreamer-private/horizon-root-runtime-data')/DIRS[199].relative_to(RT))
    def mount(*args):subprocess.run(['/usr/bin/mount',*args],check=True)
    # All scratch mount points and whiteouts are private to this namespace.
    mount('-t','tmpfs','-o','size=8M,noswap,mode=0700','tmpfs','/tmp')
    for index,folder in enumerate(parents):
        if not (folder/NAMES[epoch]).exists():continue
        stash=Path('/tmp')/str(index);stash.mkdir(mode=0o700);mount('--bind',str(folder),str(stash))
        st=folder.stat();mount('-t','tmpfs','-o',f'size=2M,noswap,mode={st.st_mode&0o777:o},uid={st.st_uid},gid={st.st_gid}','tmpfs',str(folder))
        for src in stash.iterdir():
            if src.name==NAMES[epoch]:continue
            dst=folder/src.name
            if src.is_symlink():dst.symlink_to(os.readlink(src));continue
            if src.is_dir():dst.mkdir()
            else:need(src.is_file(),'unexpected sibling '+str(src));dst.touch()
            mount('--bind',str(src),str(dst))
    need(all(not (p/NAMES[epoch]).exists() for p in parents),'candidate alias remained visible')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['origin','check','apply','masked']);parser.add_argument('epoch',choices=['168','199',TERMINAL_SCOPE]);args=parser.parse_args();os.umask(0o077)
    scope=args.epoch if args.epoch==TERMINAL_SCOPE else int(args.epoch)
    epoch=168 if scope==TERMINAL_SCOPE else scope
    need((scope==TERMINAL_SCOPE)==(CONTROLLER==TERMINAL_CONTROLLER), 'wrong controller for this snapshot')
    need(os.geteuid()==0 and Path(__file__).resolve()==CONTROLLER/'snapshot_inputs.py','call the sealed root operator')
    need(hashlib.sha256(PRICE.read_bytes()).hexdigest()=='33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00','price adapter source changed')
    api=runpy.run_path(str(PRICE)); api['package'](CONTROLLER)
    if args.action=='origin':return origin(api,scope)
    if args.action=='masked':mask(scope);return projection(api,scope)
    sealed=api['read'](api['package'](TOOL))
    if scope==TERMINAL_SCOPE:
        result=api['read'](api['ref'](TOOL/'BUILD.json'))
        file=api['ref'](TOOL/'retire')
        need(result['artifact']['sha256']==file['sha256']
             and any(row['name']=='retire' and row['sha256']==file['sha256'] for row in sealed['members']),
             'wrong sealed terminal retirement tool')
    else:
        builder=runpy.run_path(str(OP/'dispatch_fallback168.py'))
        result=api['read'](api['ref'](COMPILED/'BUILD.json'));builder['confirm'](api,result['ticket'])
    prefix='epoch'+str(args.epoch)+'-snapshot'
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        complete=WORK/(prefix+'-unlink-complete.json'); previous=WORK/(prefix+'-check.json')
        if complete.exists():
            done=api['read'](api['ref'](complete));need(done['path']==str(DIRS[scope]/NAMES[scope]) and not os.path.lexists(done['path']) and done['removed_allocated_bytes']=={199:8022323200,168:2106802176,TERMINAL_SCOPE:1985036288}[scope], 'incomplete previous custody');return api['ref'](complete)
        if args.action=='check' and previous.exists():return api['ref'](previous)
        remote=origin(api,scope)
        before=projection(api,scope);start=time.time()
        checked=json.loads(subprocess.check_output(['/usr/bin/unshare','--mount','--propagation','private','--','/usr/bin/python3','-IB',str(CONTROLLER/'snapshot_inputs.py'),'masked',str(args.epoch)],timeout=90))
        baseline=json.loads(json.dumps(before))
        changed=[k for k in sorted(set(baseline)|set(checked)) if k!='native_measurements' and baseline.get(k)!=checked.get(k)]
        if changed:
            diff=api['save'](WORK/('MASK_DIFFERENCE_'+str(time.time_ns())+'.json'),dict(changed=changed,before=baseline,masked=checked,epoch=epoch,scope=scope))
            raise ValueError('masked projection differs at '+','.join(changed)+'; evidence '+diff['path'])
        proof=api['save'](WORK/('QUALIFIED_'+str(time.time_ns())+'.json'),dict(unix=int(time.time()),epoch=epoch,scope=scope,remote=remote,ready=before['ready'][epoch],projection=before,masked_measurements=checked['native_measurements'],masked_price_and_writer=True,mask_seconds=time.time()-start))
        binary=TOOL/'retire';subprocess.run([str(binary),'--'+args.action+'-snapshot',str(args.epoch),proof['path'],proof['sha256']],check=True,pass_fds=(lock.fileno(),),env=dict(os.environ,HORIZON_SNAPSHOT_OPERATION_FD=str(lock.fileno())))
        return api['ref'](complete if args.action=='apply' else previous)


if __name__=='__main__': print(json.dumps(main(),sort_keys=True),flush=True)
