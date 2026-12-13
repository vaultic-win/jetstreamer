"""Add a distinct E231 retry to the already composed E227/E256 registries."""
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
N='tools/singleton211-launch/src/native262/foundation_roster'
ROSTER=N+'.rs'
FOCUSED=N+'/focused.rs'
VERIFY=N+'/verification_handoff.rs'
MODULE=N+'/retained231_99958116_retry.rs'
PROFILE=str(HERE.relative_to(TREE)/'profile-contract.json')
ACTOR=str(HERE.relative_to(TREE)/'verify_private.py')
OLD='RETAINED_99958116_231'
NEW='RETAINED_99958116_RETRY_231'
RUNTIME='horizon231-99958116-retained-runtime-dec13-v2'
REPLAY='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service'
SCHEMA='foundation-231-99958116-production-preflight-retry-v3'
PRIOR_SHA='591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313'
SHA='5310d21b66eec20380c791e77283716160de967428300f872a19784a62b54e02'


def once(body,old,new,n=1):
    assert body.count(old)==n,(old,body.count(old),n)
    return body.replace(old,new)


def between(body,start,end):
    assert body.count(start)==1,start
    i=body.index(start)
    return body[i:body.index(end,i+len(start))]


def retry(s):
    return (s.replace(OLD,NEW).replace('retained231_99958116::','retained231_99958116_retry::')
            .replace('99958116-retained-dec12-v1','99958116-retained-dec13-v2')
            .replace('99958116-retained-runtime-dec12-v1','99958116-retained-runtime-dec13-v2')
            .replace('99958116-retained-terminal-dec12-v1','99958116-retained-terminal-dec13-v2')
            .replace('99958116-retained-protective-dec12-v1','99958116-retained-protective-dec13-v2')
            .replace('99958116-retained-private-verification-v1','99958116-retained-private-verification-dec13-v2')
            .replace('99958116-retained-verification-dispatch-v1','99958116-retained-verification-dispatch-dec13-v2')
            .replace('99958116-retained-verification-collect-v1','99958116-retained-verification-collect-dec13-v2')
            .replace('epoch231_99958116_enrollment_v4/','epoch231_99958116_enrollment_dec13/')
            .replace('epoch231_99958116_enrollment/profile-contract.json','epoch231_99958116_enrollment_dec13/profile-contract.json')
            .replace('foundation-231-99958116-production-preflight-v1',SCHEMA)
            .replace('--retained231-99958116-quote','--retained231-99958116-retry-quote')
            .replace('monitor-hourly231-99958116-retained-terminal','monitor-hourly231-99958116-retained-retry-terminal')
            .replace(PRIOR_SHA,SHA))


def native_module(preflight):
    assert re.fullmatch('[0-9a-f]{64}',preflight) and int(preflight,16)
    s=retry((TREE/N/'retained231_99958116.rs').read_text())
    s=once(s,between(s,'pub(super) const PREFLIGHT_SHA:', '\n'),f'pub(super) const PREFLIGHT_SHA: &str = "{preflight}";')
    s=once(s,'horizon231-99958116-parent-exec-view-dec12-v3','horizon231-99958116-parent-view-retry-dec13-v2')
    s=once(s,'850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1',
             'be922aaaa76c28d0ce425ae416f1658dafb8ebec938f4b87c72a1450e16a3a22')
    s=once(s,between(s,'fn closed_parent_view','const TERMINAL_METADATA_SHA'),(HERE/'native231.rs.in').read_text()+'\n')
    s=once(s,'"production-preflight.json"','"preflight.json"',2)
    s=once(s,'    let accepted=accepted_ref.sealed()?;', '''    ensure!(accepted_ref.path==Path::new(REHEARSAL) && accepted_ref.sha256=="3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42","foreign retry rehearsal");
    let accepted=accepted_ref.sealed()?;
    let old=Bound::new(ORIGINAL,ORIGINAL_SHA).sealed()?;
    ensure!(receipt["parent_view"]==accepted["parent_view"] && receipt["previous_actor"]==accepted["previous_actor"]
        && receipt["scope_confirmation"]==profile["scope_confirmation"]
        && receipt["compiled_parent_route"]==accepted["parent_route"]
        && receipt["production_sources"]==accepted["production_sources"]
        && receipt["production_actor"]==accepted["actor"]
        && old["node_exec_binding"]==view["node_exec_binding"]
        && old["actor"]!=accepted["actor"] && old["invocation_id"]!=accepted["invocation_id"],
        "foreign retry source bindings");''')
    s=once(s,'    let node=&q["node_exec_binding"];','''    ensure!(startup["schema"]=="foundation-231-99958116-production-startup-retry-v3"
        && startup["production_sources"]==q["production_sources"]
        && startup["node_exec_binding"]==q["node_exec_binding"]
        && startup["previous_actor"]==q["previous_actor"]
        && startup["parent_view"]==q["parent_view"] && startup["replay_admitted"]==true
        && admission["schema"]=="jetstreamer-epoch231-adjacent-admission-v1"
        && admission["producer_unit"]==UNIT && admission["admitted"]==true
        && admission["replay_admitted"]==true && admission["publication_authorized"]==false
        && guard["receipt_directory"]==format!("{STATE}/guard")
        && b["after"].as_array().is_some_and(|xs|xs.len()==20),
        "retained231 retry startup, plan or guard mismatch");
    for key in ["admission","node_plan"] {
        let r=binding(&startup[key])?;
        ensure!(r.path==Path::new(STATE).join(format!("admitted/{key}.json")),"retry metadata location");
        mount_policy(&mounts,r.path.to_str().context("admitted evidence path")?,false)?;
        let v=fs::metadata(process.join("root").join(r.path.strip_prefix("/")?))?;
        let o=fs::metadata(&r.path)?;
        ensure!((v.dev(),v.ino())==(o.dev(),o.ino()) && v.uid()==0 && v.gid()==1000
            && v.mode()&0o7777==0o440,"retry metadata mount identity");
    }
    let node=&q["node_exec_binding"];''')
    old=between(s,'    fn retained_231_99958116_genuine_parent_view','    #[test] #[ignore=')
    s=once(s,old,'''    fn retry_rejects_a_different_source_profile_or_incomplete_parent() {
        let p:Value=serde_json::from_slice(CONTRACT).unwrap();
        assert_eq!(p["schema"],"foundation-231-99958116-retained-retry-candidate-v2");
        assert!(closed_parent_view(&Value::Null,&p).is_err());
        assert!(production_acceptance(&Value::Null,&Value::Null,&p).is_err());
        assert!(hex(PREFLIGHT_SHA,64));
    }
''')
    s=once(s,'        focused::'+NEW+'.preflight().unwrap();','''        let proof=focused::'''+NEW+'''.preflight().unwrap().sealed().unwrap();
        let profile:Value=serde_json::from_slice(CONTRACT).unwrap();
        let view=Bound::new(PARENT_VIEW,PARENT_VIEW_SHA).sealed().unwrap();
        let acceptance=binding(&proof["production_namespace_qualification"]).unwrap().sealed().unwrap();
        production_acceptance(&acceptance,&view,&profile).unwrap();
        assert!(production_acceptance(&view,&view,&profile).is_err());
        for key in ["previous_actor","parent_view","actor","node_exec_binding","guarded_profile","production_sources",
                    "parent_route","guard_kept_until_physical_drain","parser_exit","invocation_id","producer_drained"] {
            let mut bad=acceptance.clone();bad[key]=Value::Null;
            assert!(production_acceptance(&bad,&view,&profile).is_err(),"{key}");
        }''')
    return s


def duplicate(s,start,end,transform):
    body=between(s,start,end)
    new=transform(body)
    assert new != body
    return once(s,body,body+new)


def focused(s):
    s=duplicate(s,'pub(super) const '+OLD+': Focused','pub(super) const RETAINED_99919374_REPAIR_231',retry)
    s=once(s,'    &'+OLD+',\n','    &'+OLD+',\n    &'+NEW+',\n')
    s=once(s,OLD+'.unit]\n            .contains(&self.unit)',OLD+'.unit, '+NEW+'.unit]\n            .contains(&self.unit)')
    for name in ['STARTUP_RAM','CONTROL']:
        if name=='STARTUP_RAM':
            key='if self.unit == '+OLD+'.unit { retained231_99958116::STARTUP_RAM }'
            s=once(s,key,'if ['+OLD+'.unit, '+NEW+'.unit].contains(&self.unit) { retained231_99958116::STARTUP_RAM }',2)
        else:
            key='if self.has_split_startup() || self.unit == '+OLD+'.unit'
            s=once(s,key,key+' || self.unit == '+NEW+'.unit')
    for call in ['super::retained231_99958116::preflight','retained231_99958116::live_views']:
        key='        if self.unit == '+OLD+'.unit {\n            '+call
        s=duplicate(s,key,'\n        if self.unit == RETAINED_99950049_231.unit {' if 'preflight' in call else '\n        if self.is_hourly_231() {',lambda x:'\n'+retry(x))
    return duplicate(s,'    #[test]\n    fn retained_99958116_scope_prices','    #[test]\n    fn retained_99950049',lambda x: retry(x).replace('fn retained_99958116_scope','fn retry_99958116_scope'))


def roster(s):
    s=once(s,'mod retained231_99958116;','mod retained231_99958116;\nmod retained231_99958116_retry;')
    s=once(s,'    '+OLD+', '+OLD+'_FLAG,','    '+OLD+', '+OLD+'_FLAG,\n    '+NEW+', '+NEW+'_FLAG,')
    s=once(s,'if unit == retained231_99958116::UNIT { 6 }','if [retained231_99958116::UNIT, retained231_99958116_retry::UNIT].contains(&unit) { 6 }')
    chain='.chain(std::iter::once(&focused::'+OLD+'_WATCHER))'
    s=once(s,chain,chain+retry(chain))
    s=once(s,'if guard == retained231_99958116::GUARD {','if [retained231_99958116::GUARD,retained231_99958116_retry::GUARD].contains(&guard) {',2)
    s=once(s,OLD+'.unit].contains(&',OLD+'.unit,'+NEW+'.unit].contains(&',3)
    for start,end in [
        ('        231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit=='+OLD+'.unit)','\n'),
        ('        Some(Quote::Focused(spec, _)) if spec.unit == '+OLD+'.unit => {','\n        }'),
        ('            } else if replay.unit == '+OLD+'.unit {','\n            }'),
        ('        Some(Quote::Focused(spec, _)) if spec.unit == retained231_99958116::UNIT => (','\n        ),'),
        ('                    .filter(|scope| scope.unit != '+OLD+'.unit','\n'),
        ('                Some('+OLD+'_FLAG) => &'+OLD+',','\n')]:
        b=between(s,start,end)
        if end in ('\n        }','\n        ),'): b+=end
        s=once(s,b,b+'\n'+retry(b))
    s=once(s,'| '+OLD+'_FLAG','| '+OLD+'_FLAG | '+NEW+'_FLAG',2)
    return duplicate(s,'    #[test]\n    fn retained231_99958116_quote_charges','    #[test]\n    fn startup264_production_cli',lambda x:retry(x).replace('fn retained231_99958116_quote','fn retry231_99958116_quote'))


def verification(s):
    s=duplicate(s,'    Scope {\n        state: "horizon231-99958116-retained-private-verification-v1",','    Scope {\n        state: "horizon231-99950049-retained-private-verification-v1",',retry)
    s=once(s,', "horizon231-99958116-retained-runtime-dec12-v1"',', "horizon231-99958116-retained-runtime-dec12-v1", "'+RUNTIME+'"',2)
    return duplicate(s,'    #[test]\n    fn retained231_99958116_full_strict','    #[test]\n    fn retained231_99950049_strict',lambda x:retry(x).replace('fn retained231_99958116_full','fn retry231_99958116_full').replace('compare-retained231-99958116-strict','compare-retained231-99958116-retry-strict'))
