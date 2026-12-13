"""Add E227 V7 while retaining the exact E212, E264 and E253 source overlay."""
from pathlib import Path
import hashlib,json,runpy,re
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
P=runpy.run_path(str(HERE.with_name('epoch212_91692166_retained')/'render.py'))
DONOR='193fab2bed0e012df625708740d1bcf4f7509e97'
RESTORED_DONOR='5b70ef935b43296a983d3e21f98e9f81ea5971ed'
SHA=P['SHA'];once=P['once'];block=P['block'];duplicate=P['duplicate']
N='tools/singleton211-launch/src/native262/foundation_roster/'
K='tools/horizon266-overlap-compare/src/'
F='jetstreamer-r2/src/fleet/'

def shift(s):
    return s.replace('RETAINED_98265248','RETAINED_98265248_V7').replace('retained98265248','retained98265248_v7').replace('retained_98265248','retained_98265248_v7').replace('98265248-retained-quote','98265248-retained-v7-quote').replace('98265248-v1','98265248-v7').replace('98265248-retained-production-v1','98265248-retained-production-v7').replace('98265248-retained-protective-v1','98265248-retained-protective-v7').replace('98265248-retained-controller-v1','98265248-retained-controller-v7').replace('98265248-retained-guard-build-dec13-v1','98265248-retained-guard-build-dec13-v7')

def checkpoint(s):
    s=once(s,'pub(super) mod retained98265248;','pub(super) mod retained98265248;\npub(super) mod retained98265248_v7;')
    old=block(s,'pub const RETAINED_98265248: Scope = Scope {',';')
    new=shift(old).replace('98265248-launch-v1','98265248-launch-v7').replace('98265248-roster-v1','98265248-roster-v7')
    s=once(s,old,old+'\n'+new)
    # Keep all existing route-specific logic intact; duplicate only this placement arm.
    s=s.replace('self.unit == RETAINED_98265248.unit','[RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit)')
    s=s.replace('RETAINED_98265248.unit].contains','RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains')
    s=once(s,'    &RETAINED_98265248,','    &RETAINED_98265248,\n    &RETAINED_98265248_V7,')
    old='    let profile_sha = if route.unit == RETAINED_98265248.unit {'
    s=once(s,old,'    let profile_sha = if route.unit == RETAINED_98265248_V7.unit {\n        option_env!("JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256")\n            .context("compile the roster with the genuinely qualified E227 V7 profile")?\n    } else if route.unit == RETAINED_98265248.unit {')
    old='profile["schema"] == format!("foundation-epoch227-checkpoint-{}-prepared-profile-v1", route.last)'
    s=once(s,old,'profile["schema"] == format!("foundation-epoch227-checkpoint-{}-prepared-profile-v{}", route.last, if route.unit == RETAINED_98265248_V7.unit {7} else {1})')
    old='    let predecessor = if route.unit == RETAINED_98265248.unit {'
    s=once(s,old,'    let predecessor = if route.unit == RETAINED_98265248_V7.unit {\n        retained98265248_v7::check_profile(&profile, &capability, &fixture, &launch)?\n    } else if route.unit == RETAINED_98265248.unit {')
    s=s.replace('    if route.unit == RETAINED_98265248.unit {','    if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&route.unit) {')
    old='    Ok(launch)\n}\n\n/// Revalidate the sealed registration'
    s=once(s,old,'    if route.unit == RETAINED_98265248_V7.unit { retained98265248_v7::registration_alias(&launch)?; }\n'+old)
    old='    Ok(())\n}\n\npub(super) fn live(n: &mut Native, route:'
    s=once(s,old,'    if route.unit == RETAINED_98265248_V7.unit { retained98265248_v7::live_alias(launch)?; }\n'+old)
    return s

def roster(s):
    old='                    if route.unit == checkpoint227::RETAINED_98265248.unit {'
    return once(s,old,'                    if route.unit == checkpoint227::RETAINED_98265248_V7.unit {\n                        checkpoint227::retained98265248_v7::require_predecessor(&mut native, &inputs)?;\n                    } else if route.unit == checkpoint227::RETAINED_98265248.unit {')

def fleet(s):
    old=block(s,'    fn retained_98265248_progress_is_bound_to_the_full_span_and_append_owner()')
    return once(s,old,old+'\n    #[test]\n'+shift(old))

def handoff(s):
    for stem in ('verification','overlap'):
        old=block(s,'    Scope {\n        state: "horizon227-98265248-private-'+stem+'-v1",',',')
        new=old.replace('98265248-private-'+stem+'-v1','98265248-private-'+stem+'-v7').replace('98265248-retained-production-v1','98265248-retained-production-v7').replace('-dispatch-v1.service','-dispatch-v7.service').replace('-verification-v1.service','-verification-v7.service').replace('-overlap-v1.service','-overlap-v7.service').replace('-collect-v1.service','-collect-v7.service').replace('epoch227_after229_dispatch_v1/verify_private.py','epoch227_98265248_production_v7_after266/verify_private.py')
        s=once(s,old,old+'\n'+new)
    for literal in ('"horizon227-checkpoint-98265248-retained-production-v1"','"horizon227-98265248-private-overlap-v1"'):
        # Only list membership arms, not the declarations just duplicated.
        lines=s.splitlines(True)
        for line in lines:
            if literal in line and '.contains(' in line:
                s=once(s,line,line.replace(literal,literal+', '+literal.replace('-v1"','-v7"')))
    old=block(s,'    fn retained227_98265248_verification_and_strict_owners_are_sequential_and_exact()')
    new=old.replace('retained227_98265248_verification','retained227_98265248_v7_verification').replace('98265248-private-verification-v1','98265248-private-verification-v7').replace('98265248-private-overlap-v1','98265248-private-overlap-v7').replace('98265248-private-{stem}-v1','98265248-private-{stem}-v7').replace('98265248-retained-production-v1','98265248-retained-production-v7').replace('98265248-v1.service','98265248-v7.service')
    s=once(s,old,old+'\n    #[test]\n'+new)
    return s

def original_registry_test(s):
    return once(s,'            if route.unit != r.unit {','            if ![r.unit, RETAINED_98265248_V7.unit].contains(&route.unit) {')

def overlap(s):
    old='mod retained98265248;\npub(super) use retained98265248::compare as compare_98265248;'
    return once(s,old,old+'\nmod retained98265248_v7;\npub(super) use retained98265248_v7::compare as compare_98265248_v7;')

def collector_main(s):
    old=block(s,'        [command, plan, digest] if command == "compare-227-98265248-retained-overlap" =>')
    new=old.replace('98265248-retained-overlap','98265248-retained-overlap-v7').replace('::compare_98265248(', '::compare_98265248_v7(')
    return once(s,old,old+'\n'+new)

def render227(values):
    """Mutate the exact private E266 union; no evidence, compilation or filesystem writes."""
    changes={N+'checkpoint227.rs':checkpoint,N.rstrip('/')+'.rs':roster,F+'checkpoint227.rs':fleet,
             N+'verification_handoff.rs':handoff,K+'checkpoint227_overlap.rs':overlap,
             K+'main_retained230_next.rs':collector_main,
             N+'checkpoint227/retained98265248.rs':original_registry_test}
    for name,fn in changes.items():
        expected=P['git']('show',DONOR+':'+name).decode()
        if name in values:assert values[name]==expected,name
        values[name]=fn(expected)
    additions={K+'checkpoint227_overlap/retained98265248_v7.rs':'collector.rs.in',
               N+'checkpoint227/retained98265248_v7.rs':'native.rs.in',
               N+'checkpoint227/retained98265248_v7_alias.rs':'alias.rs.in',
               'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py':'verify_private.py'}
    for name,source in additions.items():
        assert name not in values,name
        values[name]=(HERE/source).read_text()
    return sorted(changes),sorted(additions)


def donor():
    prior=json.loads((HERE/'donor-overlay.json').read_bytes())
    assert prior['private']==DONOR and prior['restored']==RESTORED_DONOR
    values={}
    for name,row in prior['paths'].items():
        raw=P['git']('show',DONOR+':'+name)
        assert SHA(raw)==row['compiled_sha256']
        assert P['git']('show',RESTORED_DONOR+':'+row['compiled_copy'])==raw
        values[name]=raw.decode()
    return values,prior

def render():
    values,prior=donor()
    changed,added=render227(values)
    aliases={k:v['compiled_copy'] for k,v in prior['paths'].items()}
    aliases.update({name:name[:-3]+'_227_retained_v7_after266_dec13.rs' for name in changed})
    aliases.update({name:name for name in added})
    assert aliases.keys()==values.keys() and len(set(aliases.values()))==len(aliases)
    selectors=json.loads((HERE/'selectors.json').read_bytes())
    return values,dict(schema='foundation-227-98265248-v7-after266-production-overlay-v1',donor=DONOR,
        restored_donor=RESTORED_DONOR,prior_overlay=prior,
        paths={k:dict(compiled_copy=aliases[k],compiled_sha256=SHA(v.encode())) for k,v in values.items()},
        retained_aliases={r['compiled_copy']:r['compiled_sha256'] for r in prior['paths'].values()},
        changed=changed,added=added,selectors=selectors,compiled=False,admission_issued=False)
