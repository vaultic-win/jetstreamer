"""Add a distinct E264 V3 route to the genuine joint private controls.

Compose is pure source/metadata. Emit modifies only an isolated source checkout;
no deployment, admission, payload access, build or service action is implemented.
"""
import argparse,ast,copy,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
OLD=HERE.with_name('epoch264_114149276_production484')
OLDOP=OLD.relative_to(TREE).as_posix()+'/'
OP=HERE.relative_to(TREE).as_posix()+'/'
A=runpy.run_path(str(OLD/'render.py'))
F=runpy.run_path(str(HERE/'failure_policy.py'))
M=runpy.run_path(str(HERE/'mount_policy.py'))
PRIVATE='a179dd774a1402ca65030a77be93fcac734f9ba5'
PUBLISHED='08ccafa13c70dfc19b8acee7709ef0a98117809d'
MEMORY='29b99d4e6031fe63e5b298ef412a6db1ae534a03'
STATE=Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3')
NATIVE=A['N']+'/retained264_114149276_startup3.rs'
SEMANTIC=A['C']+'terminal/hourly264_114149276_startup3.rs'
MANIFEST=OP+'prepared/startup3-render.json'
MOVE=(('epoch264_114149276_production484/','epoch264_114149276_startup3/'),
      ('monitor_hourly264_114149276_retry_','monitor_hourly264_114149276_startup3_'),
      ('retained264_114149276_retry','retained264_114149276_startup3'),
      ('retained_264_114149276_retry','retained_264_114149276_startup3'),
      ('retained_114149276_retry','retained_114149276_startup3'),
      ('114149276_RETRY','114149276_STARTUP3'),
      ('114149276-retry-','114149276-startup3-'),
      ('hourly264_114149276_retry.rs','hourly264_114149276_startup3.rs'),
      ('horizon264-114149276-retained-disk-v2','horizon264-114149276-retained-disk-v3'),
      ('qualification-264-114149276-retained-v2','qualification-264-114149276-retained-v3'),
      ('264-114149276-retained-disk-v2.service','264-114149276-retained-disk-v3.service'),
      ('264-114149276-retained-disk-protective-v2','264-114149276-retained-disk-protective-v3'),
      ('264-114149276-retained-disk-terminal-v2.service','264-114149276-retained-disk-terminal-v3.service'),
      ('264-114149276-retained-disk-startup-v2.scope','264-114149276-retained-disk-startup-v3.scope'),
      ('264-114149276-retained-private-verification-v2','264-114149276-retained-private-verification-v3'),
      ('264-114149276-retained-verification-dispatch-v2','264-114149276-retained-verification-dispatch-v3'),
      ('264-114149276-retained-verification-collect-v2','264-114149276-retained-verification-collect-v3'),
      ('114149276-retained-disk-v2','114149276-retained-disk-v3'),
      ('114149276-retained-retry-disk-window','114149276-retained-startup3-disk-window'),
      ('foundation-epoch264-114149276-retained-disk-terminal-v2','foundation-epoch264-114149276-retained-disk-terminal-v3'))

def move(text):
    for a,b in MOVE:text=text.replace(a,b)
    if 'scope.unit == retained264_114149276_startup3::UNIT' in text:
        text=text.replace('format!("foundation-epoch264-{}-retained-disk-terminal-v1", scope.last)',
                          'format!("foundation-epoch264-{}-retained-disk-terminal-v3", scope.last)')
    return text

def sha(raw):return hashlib.sha256(raw.encode() if isinstance(raw,str) else raw).hexdigest()
def encode(obj):return json.dumps(obj,sort_keys=True,indent=2)+'\n'
def ref(name,obj):return dict(path=str(STATE/name),sha256=sha(encode(obj)))
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=60)
def one(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after)

def metadata(recovery):
    assert recovery['failed_startup']==F['FAILURE'] and recovery['old_state_preserved'] is True
    names=('profile.json','preflight.json','recorded-extent.json','production-slot-ranges.json')
    old={n:json.loads((OLD/'prepared'/n).read_text()) for n in names}
    for name in ('profile.json','preflight.json'):
        assert sha(encode(old[name]))==recovery['original_'+name.split('.')[0]]['sha256']
    result={n:json.loads(move(encode(obj))) for n,obj in old.items()}
    profile=result['profile.json'];pre=result['preflight.json']
    # Fixture namespace paths describe a completed historical namespace, not V3.
    for key in ('fixture_inputs','fixture_scope','fixture_slot_ranges','qualified_namespace_stdout','exact_disk_namespace_fixture','fixture_pid1_drain','copied_worker_eof_drain'):
        pre[key]=copy.deepcopy(old['preflight.json'][key])
    ranges=ref('production-slot-ranges.json',result['production-slot-ranges.json'])
    profile['slot_ranges']=pre['slot_ranges']=ranges
    profile['environment']['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=ranges['sha256']
    profile['startup_recovery']=pre['startup_recovery']=recovery
    pre['profile']=ref('profile.json',profile)
    assert profile['run_root']==str(ROOT) and profile['state']==str(STATE)
    assert profile['checkpoint_names']['path']==str(STATE/'epoch-hashes.txt')
    assert profile['producer_ram_bytes']==144<<30 and profile['placement_home_bytes']==530562678784
    assert len(M['required'](profile))==9
    return result


def additions(base,metadata):
    """Insertion-only extension: the complete old private controls survive."""
    # Locate the exact V2 insertions by bytes, then append each V3 counterpart.
    # Repeated insertion fragments must have their exact expected multiplicity.
    from collections import Counter
    old_meta={n:json.loads((OLD/'prepared'/n).read_text()) for n in ('profile.json','preflight.json','recorded-extent.json','production-slot-ranges.json')}
    old_tokens={
        'E264_RETRY_PROFILE_SHA256':sha(encode(old_meta['profile.json'])),
        'E264_RETRY_PREFLIGHT_SHA256':sha(encode(old_meta['preflight.json'])),
        'E264_RETRY_EXTENT_SHA256':sha(encode(old_meta['recorded-extent.json'])),
        'E264_RETRY_SLOT_RANGES_SHA256':sha(encode(old_meta['production-slot-ranges.json'])),
        'E264_RETRY_FIXTURE_RANGES_SHA256':old_meta['preflight.json']['fixture_slot_ranges']['sha256']}
    def v2(text):
        text=A['shifted'](text)
        for k,v in old_tokens.items():text=text.replace(k,v)
        return text
    result={}
    for name,description in A['INSERTIONS'].items():
        target=A['MAP'].get(name,name);text=base[target];inserts=[]
        def common_prefix(left,right):
            return next((i for i,(a,b) in enumerate(zip(left,right)) if a!=b),min(len(left),len(right)))
        grouped=Counter(r['insert'] for r in description['insertions']);seen=Counter()
        for row in description['insertions']:
            raw=row['insert'];needle=v2(raw);choices=[]
            for match in re.finditer(re.escape(needle),text):
                before=text[:match.start()];after=text[match.end():]
                score=common_prefix(before[::-1],row['before'][::-1])+common_prefix(after,row['after'])
                choices.append((score,match.end()))
            assert choices,(target,needle[:90])
            if len(choices)==grouped[raw]:
                score,at=choices[seen[raw]];seen[raw]+=1
                assert score>=24,(target,needle[:90],choices)
            else:
                score,at=max(choices)
                assert score>=24 and sum(v==score for v,_ in choices)==1,(target,needle[:90],choices)
            inserts.append((at,move(A['shifted'](raw))))
        assert len({at for at,_ in inserts})==len(inserts)
        rendered=text
        for at,added in sorted(inserts,reverse=True):rendered=rendered[:at]+added+rendered[at:]
        inverse=rendered
        for at,added in sorted(inserts,reverse=True):
            pos=at+sum(len(v) for p,v in inserts if p<at)
            assert inverse[pos:pos+len(added)]==added
            inverse=inverse[:pos]+inverse[pos+len(added):]
        assert inverse==text
        result[target]=rendered
    fleet='jetstreamer-r2/src/fleet/focused_foundation.rs'
    assert 'fn disk_quote_memory_matches(' in base[fleet], 'genuine 29b99d4e memory correction required'
    needle='    fn retained_264_114149276_startup3_binds_the_ext4_bootstrap_and_rejects_the_previous_profile() {\n'
    extra='        assert!(contains(DISK_114149276_STARTUP3_264_UNIT));\n        assert!(disk_quote_memory_matches(DISK_114149276_STARTUP3_264_UNIT, &json!(158_376_919_040_u64)));\n        assert!(!disk_quote_memory_matches(DISK_114149276_STARTUP3_264_UNIT, &json!(209_916_526_592_u64)));\n'
    result[fleet]=one(result[fleet],needle,needle+extra)
    result[NATIVE]=move((OLD/'retained264_114149276_retry.rs.in').read_text())
    result[SEMANTIC]=move((OLD/'hourly264_114149276_retry.rs.in').read_text())
    # New runtime generation inherits every integrity check and adds inert-failure lineage.
    text=result[NATIVE]
    marker='    let observed = binding(&fixture["stdout"])?.sealed()?;'
    helper='fn inert_startup_policy(profile: &Value, proof: &Value, failure: &Value) -> Result<()> {\n    let recovery = &profile["startup_recovery"];\n    ensure!(proof["startup_recovery"] == *recovery\n        && recovery["failed_startup"] == json!({"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json","sha256":"0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f"})\n        && recovery["original_invocation"] == "1243936706b64072a49dcd96dbaa4715"\n        && recovery["original_replay_started"] == false && recovery["old_state_preserved"] == true\n        && recovery["publication_authorized"] == false,\n        "inert startup failure lineage changed");\n    ensure!(failure["schema"] == "foundation-264-inert-v2-startup-failed-drain-v1"\n        && failure["unit"] == "horizon-qualify-264-114149276-retained-disk-v2.service"\n        && failure["invocation"] == recovery["original_invocation"]\n        && failure["producer_drained"] == true && failure["guard_drained"] == true\n        && failure["guard_release"] == false && failure["worker_started"] == false\n        && failure["replay_started"] == false && failure["production_admitted"] == false\n        && failure["publication_authorized"] == false, "inert startup was not closed");\n    Ok(())\n}\n\n#[cfg(test)]\nmod startup_recovery_tests {\n    use super::*;\n    #[test]\n    fn refuses_released_foreign_or_undrained_inert_startup() {\n        let p = json!({"startup_recovery":{\n            "failed_startup":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json","sha256":"0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f"},\n            "original_invocation":"1243936706b64072a49dcd96dbaa4715","original_replay_started":false,\n            "old_state_preserved":true,"publication_authorized":false}});\n        let f = json!({"schema":"foundation-264-inert-v2-startup-failed-drain-v1",\n            "unit":"horizon-qualify-264-114149276-retained-disk-v2.service",\n            "invocation":"1243936706b64072a49dcd96dbaa4715",\n            "producer_drained":true,"guard_drained":true,"guard_release":false,\n            "worker_started":false,"replay_started":false,"production_admitted":false,"publication_authorized":false});\n        inert_startup_policy(&p,&p,&f).unwrap();\n        for key in ["guard_release","worker_started","replay_started","production_admitted","publication_authorized"] {\n            let mut bad=f.clone();bad[key]=json!(true);assert!(inert_startup_policy(&p,&p,&bad).is_err(),"{key}");\n        }\n        for key in ["producer_drained","guard_drained"] {\n            let mut bad=f.clone();bad[key]=json!(false);assert!(inert_startup_policy(&p,&p,&bad).is_err(),"{key}");\n        }\n        let mut bad=f.clone();bad["invocation"]=json!("1243936706b64072a49dcd96dbaa4716");assert!(inert_startup_policy(&p,&p,&bad).is_err());\n        let mut bad=p.clone();bad["startup_recovery"]["old_state_preserved"]=json!(false);assert!(inert_startup_policy(&bad,&bad,&f).is_err());\n        bad=p.clone();bad["startup_recovery"]["failed_startup"]["sha256"]=json!("0".repeat(64));assert!(inert_startup_policy(&bad,&bad,&f).is_err());\n    }\n}\n\n'
    helper=one(helper,'fn inert_startup_policy(','const INERT_FAILURE_ORIGINAL: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json";\nconst INERT_FAILURE_SEALED: &str = "/var/lib/jetstreamer/horizon264-114149276-startup-v2-drain-evidence-v1/failed-264-startup-v2.json";\nconst INERT_FAILURE_SHA: &str = "0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f";\n\nfn inert_failure_binding_policy(original: &Bound, sealed: &Bound) -> Result<()> {\n    ensure!(*original == Bound::new(INERT_FAILURE_ORIGINAL, INERT_FAILURE_SHA)\n        && *sealed == Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA),\n        "inert failure evidence path or digest changed");\n    Ok(())\n}\n\n'+'fn inert_startup_policy(')
    helper=one(helper,'        inert_startup_policy(&p,&p,&f).unwrap();','        let original = Bound::new(INERT_FAILURE_ORIGINAL, INERT_FAILURE_SHA);\n        let sealed = Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA);\n        inert_failure_binding_policy(&original, &sealed).unwrap();\n        assert!(inert_failure_binding_policy(&sealed, &original).is_err());\n        assert!(inert_failure_binding_policy(&Bound::new(INERT_FAILURE_ORIGINAL, "0".repeat(64)), &sealed).is_err());\n        assert!(inert_failure_binding_policy(&original, &Bound::new("/var/lib/jetstreamer/foreign.json", INERT_FAILURE_SHA)).is_err());\n'+'        inert_startup_policy(&p,&p,&f).unwrap();')
    check='    let inert_original = binding(&profile["startup_recovery"]["failed_startup"])?;\n    let inert_sealed = Bound::new(INERT_FAILURE_SEALED, INERT_FAILURE_SHA);\n    inert_failure_binding_policy(&inert_original, &inert_sealed)?;\n    let inert_failure = inert_sealed.sealed()?;\n    ensure!(inert_original.bytes(true)? == inert_sealed.bytes(true)?,\n        "original and sealed inert failure differ");\n    inert_startup_policy(&profile, &proof, &inert_failure)?;\n'
    result[NATIVE]=one(one(text,marker,check+marker),'fn checked_bank_seam(',helper+'fn checked_bank_seam(')
    return result


def operators(meta):
    result={}
    for name in ('disk_startup.py','launch.py','verify_private.py','prepare_deployment.py'):
        result[OP+name]=move((OLD/(name+'.in')).read_text())
    for name in ('render_profile.py','prepare_verification.py','account_controller.py','retry_policy.py','source_gate.py','epoch-hashes.txt','seal_dispatch.py','finish_controls.py'):
        result[OP+name]=move((OLD/name).read_text())
    gate=result[OP+'source_gate.py'].replace('_retained230_99698428.rs','_startup264_v3.rs')
    more={name:name[:-3]+'_startup264_v3.rs' for name in A['MAP'].values()}
    gate=one(gate,'def git(*args, stdin=None):','SUPPLEMENTS.update('+repr(more)+')\n\ndef git(*args, stdin=None):')
    result[OP+'source_gate.py']=gate
    gate_sha=sha(gate)
    for name in ('launch.py','seal_dispatch.py','verify_private.py'):
        result[OP+name]=result[OP+name].replace(A['SOURCE_GATE_SHA'],gate_sha)
    # The full pair's compiled bytes are requalified, the old startup checker is preserved.
    launch=result[OP+'launch.py']
    needle='\n'.join(line for line in launch.splitlines() if 'f"BindReadOnlyPaths=' in line or '"NoExecPaths="+' in line)
    replacement='        *runpy.run_path(str(STATE / "mount_policy.py"))["settings"](profile),'
    launch=one(launch,needle,replacement)
    launch=one(launch,'    binds = project(profile)','    recovery = runpy.run_path(str(STATE / "failure_policy.py"))["verify"]()\n    assert recovery == profile["startup_recovery"]\n    binds = project(profile)\n    assert binds == [r["path"]+":"+r["destination"] for r in profile["readonly_bindings"]]')
    launch=one(launch,'    try:\n        run("systemd-run"','    runpy.run_path(str(STATE / "mount_policy.py"))["validate"](profile, settings)\n    try:\n        run("systemd-run"')
    launch=one(launch,'        local + "launch.py": Path(__file__),','        local + "launch.py": Path(__file__),\n        local + "mount_policy.py": STATE / "mount_policy.py",\n        local + "failure_policy.py": STATE / "failure_policy.py",')
    # For V3 the V2 initializer is another closed predecessor; never reuse its paths.
    launch=one(launch,'    return terminal_ref, poh_ref','    failure=runpy.run_path(str(STATE / "failure_policy.py"))\n    failure["verify"]()\n    for name in (failure["UNIT"], "horizon-264-114149276-retained-disk-protective-v2.service", "epoch264-114149276-retained-disk-terminal-v2.service"):\n        row=props(name,"ActiveState,MainPID,ControlPID,ControlGroup,Job")\n        assert row["ActiveState"] in ("inactive","failed") and [row[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]\n    assert props("horizon-264-114149276-retained-disk-protective-v2.timer","ActiveState,Job")==dict(ActiveState="inactive",Job="")\n    return terminal_ref, poh_ref')
    launch=one(launch,'    assert props("horizon-264-114149276-retained-disk-protective-v2.timer","ActiveState,Job")==dict(ActiveState="inactive",Job="")','    assert props("horizon-264-114149276-retained-disk-protective-v2.timer","ActiveState,Job")==dict(ActiveState="inactive",Job="")\n    for name in ("foundation-264-114149276-retained-verification-dispatch-v2.service", "foundation-264-114149276-retained-verification-collect-v2.service", "qa-foundation-264-114149276-retained-private-verification-v2.service"):\n        row=props(name,"ActiveState,MainPID,ControlPID,ControlGroup,Job")\n        assert row["ActiveState"]=="inactive" and [row[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]')
    result[OP+'launch.py']=launch
    prep=result[OP+'prepare_deployment.py']
    prep=one(prep,"'source_gate.py','epoch-hashes.txt'","'source_gate.py','epoch-hashes.txt','mount_policy.py','failure_policy.py'")
    result[OP+'prepare_deployment.py']=prep
    result[OP+'seal_dispatch.py']=one(result[OP+'seal_dispatch.py'],'def recorded_test_outputs(value):',"REQUIRED_TESTS['roster'] += ('native262::foundation_roster::retained264_114149276_startup3::startup_recovery_tests::refuses_released_foreign_or_undrained_inert_startup',)\n\ndef recorded_test_outputs(value):")
    # This operator is deliberately not a second metadata renderer.
    result[OP+'render_profile.py']='"""Metadata is emitted by startup3/render.py from exact retained V2 inputs."""\n'
    return result


def compose(revision,base,recovery):
    assert re.fullmatch('[a-f0-9]{40}',revision) and set(base)==set(A['SLICES'])
    meta=metadata(recovery)
    result={**additions(base,meta),**operators(meta)}
    tokens={
        'E264_RETRY_PROFILE_SHA256':ref('profile.json',meta['profile.json'])['sha256'],
        'E264_RETRY_PREFLIGHT_SHA256':ref('preflight.json',meta['preflight.json'])['sha256'],
        'E264_RETRY_EXTENT_SHA256':ref('recorded-extent.json',meta['recorded-extent.json'])['sha256'],
        'E264_RETRY_SLOT_RANGES_SHA256':ref('production-slot-ranges.json',meta['production-slot-ranges.json'])['sha256'],
        'E264_RETRY_FIXTURE_RANGES_SHA256':meta['preflight.json']['fixture_slot_ranges']['sha256'],
    }
    def fill(text):
        for key,value in tokens.items():text=text.replace(key,value)
        return text
    startup=fill(result[OP+'disk_startup.py']);tokens['E264_RETRY_STARTUP_SHA256']=sha(startup)
    result={name:fill(text) for name,text in result.items()}
    result.update({OP+'prepared/'+name:encode(doc) for name,doc in meta.items()})
    # Sources already emitted by the preparatory commit are inputs, not rewritten output.
    selectors=A['selectors']()
    for rows in selectors.values():
        for row in rows:row['selector']=move(row['selector'])
    selectors['native'].append(dict(selector='native262::foundation_roster::retained264_114149276_startup3::startup_recovery_tests::refuses_released_foreign_or_undrained_inert_startup',ignored=False))
    result[OP+'prepared/control-selectors.json']=encode(selectors)
    for path,text in result.items():
        assert not re.search('E264_RETRY_[A-Z_]+',text),path
        if path.endswith('.py'):ast.parse(text,filename=path)
        elif path.endswith('.json'):json.loads(text)
    manifest=dict(schema='foundation-264-inert-startup-v3-render-v1',previous_private=PRIVATE,revision_before=revision,
        preserved_v2_failure=F['FAILURE'],modified={k:sha(v) for k,v in base.items()},generated={k:sha(v) for k,v in result.items()},
        profile=ref('profile.json',meta['profile.json']),preflight=ref('preflight.json',meta['preflight.json']),
        native_tests=selectors['native'],collector_tests=selectors['collector'],fleet_tests=selectors['fleet'],
        source_only=True,builds_performed=False,production_admitted=False,publication_authorized=False)
    result[MANIFEST]=encode(manifest)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--base',required=True);cli.add_argument('--apply',action='store_true')
    args=cli.parse_args();assert __debug__
    assert git('rev-parse','HEAD').decode().strip()==args.base and not git('status','--porcelain')
    git('merge-base','--is-ancestor',MEMORY,args.base)
    base={name:git('show',args.base+':'+name).decode() for name in A['SLICES']}
    # Private canonical files must contain all current joint owners, including V2.
    assert all(x in base[A['N']+'.rs'] for x in ('retained264_114149276_retry','sixth229','retained230_99698428','retained266_115161723'))
    recovery=F['verify']();result=compose(args.base,base,recovery)
    for name,text in result.items():
        p=TREE/name
        if name in base:assert p.read_text()==base[name]
        else:assert not p.exists(),p
    if args.apply:
        (HERE/'prepared').mkdir(mode=0o755)
        for name,text in result.items():
            p=TREE/name;target=p.with_name('.'+p.name+'.startup3') if name in base else p
            with target.open('x') as out:
                os.fchown(out.fileno(),1000,1000);os.fchmod(out.fileno(),0o644);out.write(text);out.flush();os.fsync(out.fileno())
            if name in base:os.replace(target,p)
    print(encode(dict(manifest=MANIFEST,sha256=sha(result[MANIFEST]),written=args.apply,**json.loads(result[MANIFEST]))))
if __name__=='__main__':main()
