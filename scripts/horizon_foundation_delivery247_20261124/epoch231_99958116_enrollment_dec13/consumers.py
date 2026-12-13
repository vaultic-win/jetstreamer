"""Add retry-only terminal, PoH, overlap and fleet routes to the prior exact registries."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
N=runpy.run_path(str(HERE/'native.py'))
once,between,duplicate,retry,OLD,NEW,TREE=(N[k] for k in ('once','between','duplicate','retry','OLD','NEW','TREE'))
C='tools/horizon266-overlap-compare/src/'
MAIN=C+'main_retained230_next.rs'
TERMINAL=C+'terminal_retained230_next.rs'
HOURLY=C+'terminal/hourly231.rs'
POH=C+'terminal/hourly231_retained_99958116_retry_poh.rs'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'


def collector(s):
    old='RETAINED_99958116'
    new='RETAINED_99958116_RETRY'
    transform=lambda body:retry(body).replace(old,new)
    s=duplicate(s,'pub(super) const '+old+': Window','const RETAINED_99934488_TERMINAL:',transform)
    s=once(s,old+'.unit].contains(&',old+'.unit,'+new+'.unit].contains(&',2)
    s=once(s,'unit if unit == '+old+'.unit => {','unit if ['+old+'.unit,'+new+'.unit].contains(&unit) => {')
    s=once(s,'if window.unit == '+old+'.unit {','if ['+old+'.unit,'+new+'.unit].contains(&window.unit) {')
    s=once(s,'active_guard.read_guard_sample(&state.join("guard-receipts"))?',
           'active_guard.read_guard_sample(&state.join(if window.unit=='+new+'.unit {"guard"} else {"guard-receipts"}))?')
    s=once(s,'    let timer_iid = string(&token, "guard_timer_invocation")?;', '''    let timer_iid = string(&token, "guard_timer_invocation")?;
    if window.unit==RETAINED_99958116_RETRY.unit {
        ensure!(token["schema"]=="foundation-231-99958116-first-guard-token-v2"
            && token["admission"]==launch["admission"] && token["guard_timer"]["InvocationID"]==timer_iid
            && token["guard_timer"]["Id"]==window.timer && token["guard_timer"]["Unit"]==window.guard
            && token["guard_plan_readable"]["sha256"]==launch["guard_plan"]["sha256"]
            && token["guard_sample_readable"]["sha256"]==launch["active_guard"]["sha256"]
            && token["publication_authorized"]==false,
            "retained231 retry timer, guard plan or sample changed");
    }''')
    return duplicate(s,'    #[test]\n    fn retained_99958116_keeps','    #[test]\n    fn retained_99950049_keeps',
                     lambda x:transform(x).replace('fn retained_99958116_keeps','fn retry_99958116_keeps'))


def command(s):
    return retry(s).replace('retained231-99958116-','retained231-99958116-retry-').replace(
        'retained231_99958116_poh','retained231_99958116_retry_poh').replace(
        'monitor-retained231-99958116-terminal','monitor-retained231-99958116-retry-terminal').replace(
        'monitor_hourly231_99958116_retained','monitor_hourly231_99958116_retry')


def main(s):
    start='        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]\n        [command, sha] if command == "check-retained231-99958116-full-overlap-completion"'
    return duplicate(s,start,'        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]\n        [command, sha] if command == "check-retained212-91656907-recovered-full-overlap"',command)


def terminal(s):
    module='#[path = "terminal/hourly231_retained_99958116_poh_v4.rs"]\npub(super) mod retained231_99958116_poh;'
    s=once(s,module,module+'\n#[path = "terminal/hourly231_retained_99958116_retry_poh.rs"]\npub(super) mod retained231_99958116_retry_poh;')
    old=between(s,'pub(super) fn monitor_hourly231_99958116_retained','\n}')+'\n}'
    return once(s,old,old+'\n'+command(old).replace('::RETAINED_99958116,','::RETAINED_99958116_RETRY,'))


def poh():
    raw=(TREE/C/'terminal/hourly231_retained_99958116_poh_v4.rs').read_text()
    s=retry(raw).replace('RETAINED_99958116','RETAINED_99958116_RETRY')
    assert s.count('RETAINED_99958116_RETRY')==raw.count('RETAINED_99958116')
    assert 'retained-source-build-dec12-v1' in s and 'retained-private-verification-dec13-v2' in s
    return s


def fleet(s,preflight):
    body=between(s,'const '+OLD+': Hourly231','fn hourly231_scope(')
    changes=retry(body).replace('fn retained_231_99958116_profile','fn retry_231_99958116_profile')
    changes=once(changes,'match option_env!("JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256") {Some(v)=>v,None=>""}','"'+preflight+'"')
    s=once(s,body,body+changes)
    s=once(s,'&'+OLD+']','&'+OLD+', &'+NEW+']')
    row=between(s,'    Scope {\n        epoch: 231,\n        unit: '+OLD+'.unit,','    Scope {\n        epoch: 231,\n        unit: RETAINED_99950049_231.unit,')
    s=once(s,row,row+retry(row))
    s=once(s,'fn retained231_record(',(HERE/'fleet231.rs.in').read_text()+'\nfn retained231_record(')
    s=once(s,'|| retained231_record(registration, key, &bound, meta.mode(), meta.gid())',
           '|| retry231_bound(registration,key,&bound,meta.mode(),meta.gid())\n                || retained231_record(registration, key, &bound, meta.mode(), meta.gid())')
    s=once(s,'        let node_plan = evidence(launch, "node_plan")?;\n        let release = evidence(launch, "guard_release_fit")?;\n        let mut expected_plan = profile["node_plan_inputs"].clone();','''        if hourly.unit == RETAINED_99958116_RETRY_231.unit {
            retry_231_99958116_profile(&profile)?;
            retry231_authority(launch,&admission)?;
        }
        let node_plan = evidence(launch, "node_plan")?;
        let release = evidence(launch, "guard_release_fit")?;
        let mut expected_plan = profile["node_plan_inputs"].clone();''')
    s=once(s,OLD+'.unit].contains(&unit)',OLD+'.unit,'+NEW+'.unit].contains(&unit)')
    s=once(s,'profile["schema"] == if hourly.unit == '+OLD+'.unit', 'profile["schema"] == if hourly.unit == '+NEW+'.unit { "foundation-231-99958116-retained-retry-candidate-v2" } else if hourly.unit == '+OLD+'.unit')
    s=once(s,'format!("{}/guard-receipts", hourly.state)','format!("{}/{}", hourly.state, if hourly.unit=='+NEW+'.unit { "guard" } else { "guard-receipts" })')
    s=once(s,'    let command = if claim.unit == super::V4_231_UNIT {','''    let command = if claim.unit == RETAINED_99958116_RETRY_231.unit {
        retry231_command(&launch, &argv, &fs::read(format!("/proc/{pid}/cmdline"))?)?
    } else if claim.unit == super::V4_231_UNIT {''')
    s=duplicate(s,'    #[test]\n    fn retained_231_99958116_exact_profile','    #[test]\n    fn causal_229_shared_receipts',
                lambda x:retry(x).replace('retained_231_99958116_', 'retry_231_99958116_'))
    tests=(HERE/'fleet_tests.rs.in').read_text()
    return once(s,'    #[test]\n    fn retry_231_99958116_exact_profile',tests+'\n    #[test]\n    fn retry_231_99958116_exact_profile')
