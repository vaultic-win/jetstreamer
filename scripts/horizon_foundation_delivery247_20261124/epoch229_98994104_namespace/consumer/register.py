"""Expand the accepted fourth-generation route into a distinct retained replay and verifier route.

Use a fresh source checkout. Materialize the fixture-qualified pins through render.py.
The old production scopes stay byte-identical except for shared route registration.
"""
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
SCRIPTS=Path('scripts/horizon_foundation_delivery247_20261124')
DONOR=SCRIPTS/'epoch229_98986209_bank98985338'
TARGET=SCRIPTS/'epoch229_98994104_retained'
N=Path('tools/singleton211-launch/src/native262/foundation_roster')
H=Path('tools/horizon266-overlap-compare/src/terminal')
F=Path('jetstreamer-r2/src/fleet/focused_foundation.rs')
def template(name):
    return (HERE/'templates'/name).read_text()

def once(s,a,b):
    if s.count(a)!=1:
        raise ValueError(f'expected one donor match ({s.count(a)}): {a[:90]}')
    return s.replace(a,b,1)

def span(s,start,end):
    i=s.index(start)
    if end in ('\n    }','\n}'):
        match=re.search(re.escape(end)+'$',s[i+len(start):],re.MULTILINE)
        assert match,(start,end)
        return s[i:i+len(start)+match.end()]
    return s[i:s.index(end,i+len(start))+len(end)]

def append(s,key,end,transform):
    donor=span(s,key,end)
    new=transform(donor)
    assert donor!=new, key
    return once(s,donor,donor+'\n'+new)

def apply_names(text):
    # Evidence for all four historical repairs is intentionally still the original evidence.
    swaps=[
      ('epoch229_98986209_bank98985338','epoch229_98994104_retained'),
      ('98986209-bank98985338','98994104-retained'),
      ('98985338-causal-namespace-dec11','98994104-retained-namespace-dec12'),
      ('98985338-causal-fixture-receipts-dec11','98994104-retained-fixture-receipts-dec12'),
      ('98985338-worker-build-dec11','98994104-worker-build-dec12'),
      ('98986209-fourth-causal','98994104-retained'),
      ('98986209-standalone','98994104-retained'),
      ('98986209-disk-guard','98994104-disk-guard'),
      ('98986209-independent-private','98994104-independent-private'),
      ('98986209-private-verification','98994104-private-verification'),
      ('98986209-ext4','98994104-ext4'),
      ('--fourth229-98986209','--retained229-98994104'),
      ('EPOCH229_98986209_FOURTH_CAUSAL_DISK','EPOCH229_98994104_RETAINED_DISK'),
      ('FOURTH_CAUSAL_98986209_229','RETAINED_98994104_229'),
      ('fourth229_98986209','retained229_98994104'),
      ('FOURTH_CAUSAL_DISK_229','RETAINED_DISK_229'),
      ('FOURTH_CAUSAL229_SHARED','RETAINED229_SHARED'),
      ('fourth_causal229','retained_causal229'),
      ('fourth_causal_229','retained_causal_229'),
      ('fourth229_verifier','retained229_verifier'),
      ('fourth229-poh','retained229-poh'), ('epoch229-fourth-causal-verification','epoch229-retained-98994104-verification'),
      ('hourly229_fourth_causal','hourly229_retained_causal'),
      ('hourly229_fourth_prior_discriminator','hourly229_retained_prior_discriminator'),
      ('hourly229_fourth_discriminator','hourly229_retained_discriminator'),
      ('causal229_fourth_poh','causal229_retained_poh'),
      ('98986209_fourth_causal_disk_terminal','98994104_retained_disk_terminal'),
      ('recorded_229_fourth_causal','recorded_229_retained_causal'),
      ('fourth_causal_policy','retained_causal_policy'),
      ('epoch-229-slots-98978469-98986209.jet','epoch-229-slots-98978469-98994104.jet'),
      ('98_986_209','98_994_104'),
    ]
    for x,y in swaps:text=text.replace(x,y)
    return text

def native(files,T):
    file=N/'fourth229_98986209.rs'
    s=T(files.read(file))
    a=s.index('    let overlap = binding(');b=s.index('    ensure!(',a)
    s=s[:a]+template('native_census.rs.in')+s[b:]
    a=s.index('            && census["first"]');b=s.index('            && profile["properties"]',a)
    s=s[:a]+s[b:]
    s=s.replace(' == 7_200',' == 14_500')
    s=s.replace('terminal["terminal_checkpoint_verified"] == true','terminal["state"] == "checkpoint-verified" && terminal["producer_drained"] == true')
    a=s.index('            && poh["full_poh_verified"]');b=s.index('            && [',a)
    s=s[:a]+s[b:]
    s=s.replace('                &overlap,\n                &census','                &complete')
    files.put(N/'retained229_98994104.rs',s)
    path=N.with_suffix('.rs');s=files.read(path)
    s=once(s,'mod strict212_recovery;', 'mod strict212_recovery;\nmod strict229_prefix;')
    a='    for unit in [strict212_recovery::UNIT, strict212_recovery::COLLECT] {'
    s=once(s,a,'    if before.contains(strict229_prefix::UNIT) {\n        ensure!(verification_handoffs.insert(strict229_prefix::UNIT.to_owned(),strict229_prefix::active(n)?).is_none(),"duplicate strict 229 owner");\n    }\n'+a)
    files.put(N/'strict229_prefix.rs',template('strict_owner.rs.in'))
    s=s.replace('mod fourth229_98986209;' ,'mod fourth229_98986209;\nmod retained229_98994104;')
    for constant in ('UNIT','GUARD','FLAG'):
        s=re.sub(r'fourth229_98986209::'+constant+r'(?=,|\]| \|)',lambda m:m[0]+(' | ' if constant=='FLAG' else ', ')+T(m[0]),s)
    s=append(s,'        Some(Quote::Focused(spec, _)) if spec.unit == fourth229_98986209::UNIT => (','        ),',T)
    a='        } else if spec.unit == fourth229_98986209::UNIT {\n            (fourth229_98986209::TREE, fourth229_98986209::SAMPLING)'
    s=once(s,a,a+'\n'+T(a))
    a='                Some(fourth229_98986209::FLAG) => &focused::FOURTH_CAUSAL_DISK_229,'
    files.put(path,once(s,a,a+'\n'+T(a)))
    path=N/'focused.rs';s=files.read(path)
    s=append(s,'    FirstHourly {\n        replay: &FOURTH_CAUSAL_DISK_229,','    },',T)
    s=append(s,'pub(super) const FOURTH_CAUSAL_DISK_229: Focused = Focused {','};',T)
    s=once(s,'\n    &FOURTH_CAUSAL_DISK_229,','\n    &FOURTH_CAUSAL_DISK_229,\n    &RETAINED_DISK_229,')
    s=re.sub(r'(\[[^\n\]]*?)fourth229_98986209::UNIT(?=,|\])',r'\1fourth229_98986209::UNIT, retained229_98994104::UNIT',s)
    for f in ('preflight()','live(n)'):
        a=f'        if self.unit == fourth229_98986209::UNIT {{\n            return fourth229_98986209::{f};\n        }}'
        s=once(s,a,a+'\n'+T(a))
    s=append(s,'    #[test]\n    fn fourth_causal229_is_discoverable_by_the_generic_roster() {','\n    }',T)
    files.put(path,s)
    path=N/'verification_handoff.rs';s=files.read(path)
    s=append(s,'    Scope {\n        state: "horizon229-98986209-fourth-causal-private-verification-v1",','    },',T)
    s=append(s,'    #[test]\n    fn fourth229_verifier_is_separate_and_reuses_only_drained_replay_cores() {','\n    }',T)
    files.put(path,s)

def terminal(files,T,seam):
    path=H/'hourly.rs';s=files.read(path)
    a='#[path = "hourly229_fourth_causal.rs"]\nmod hourly229_fourth_causal;'
    s=once(s,a,a+'\n'+T(a)+'\n#[path = "hourly229_98994104_retained.rs"]\nmod hourly229_98994104_retained;')
    s=append(s,'pub(super) const EPOCH229_98986209_FOURTH_CAUSAL_DISK: Hourly = Hourly {','};',lambda b:T(b).replace('    cap: 256',f'    intermediate: &[(98_986_209, "{seam}")],\n    cap: 256'))
    s=s.replace('EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit,','EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit, EPOCH229_98994104_RETAINED_DISK.unit,')
    s=append(s,'    if scope.unit == EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit {','\n    }',T)
    s+='''
pub(super) fn retained229_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_98994104_RETAINED_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_98994104_retained::compare(&EPOCH229_98986209_FOURTH_CAUSAL_DISK,&EPOCH229_98994104_RETAINED_DISK,&plan)
}
'''
    files.put(path,s)
    files.put(H/'hourly229_98994104_retained.rs',(HERE/'hourly229_98994104_retained.rs').read_text())
    for name in ('hourly229_fourth_causal','hourly229_fourth_prior_discriminator','hourly229_fourth_discriminator'):
        s=T(files.read(H/(name+'.rs')))
        if name=='hourly229_fourth_causal':
            s=s.replace('native.len() == 4','native.len() == 5').replace('timestamp(&native[1])','timestamp(&native[2])')
            s=s.replace('replace("bank98985338",','replace("98994104-retained",')
        files.put(H/(T(name)+'.rs'),s)
    path=H.with_suffix('.rs');s=files.read(path)
    a='pub(super) mod causal229_fourth_poh;'
    s=once(s,a,a+'\n'+T(a))
    s=append(s,'pub(crate) fn monitor_hourly229_98986209_fourth_causal_disk_terminal(','\n}',T)
    s+='\npub(crate) fn compare_retained229_prefix(sha: &str) -> Result<Value> { hourly::retained229_strict(sha) }\n'
    files.put(path,s)
    path=H.parent/'main.rs';s=files.read(path)
    for a in s.splitlines():
        if any(k in a for k in ('"qualify-fourth229-poh-source"','"check-fourth229-poh-terminal"','"check-fourth229-poh-transcript"')):
            s=once(s,a,a+'\n'+T(a))
    a='        [command, digest] if command == "monitor-hourly229-98986209-bank98985338-disk-terminal" => {'
    s=append(s,a,'\n        }',T)
    s=once(s,a,'        [command, sha] if command == "compare-retained229-98994104-strict-prefix" => terminal::compare_retained229_prefix(sha)?,\n'+a)
    files.put(path,s)
    s=T(files.read(H/'causal229_fourth_poh.rs'))
    s=re.sub(r'\b98986209\b','98994104',s).replace('98986208','98994103').replace('98986207','98994102')
    for x,y in [('7741','15636'),('7200','14500'),('7,741','15,636'),('7,200','14,500'),('541','1136'),('BuAhK3tsA2QaBjuGJMBLfBnecxwacPYCSWr4pkxxh5BZ','CF6uBQ3DdVo2Fo8RgqrEdFWaE9j79jQ4yif9e4RfMTnb')]:
        s=re.sub(r'(?<![A-Za-z0-9])'+x+r'(?![A-Za-z0-9])',y,s) if x.isdigit() else s.replace(x,y)
    s=s.replace('slots: 1136','slots: 1,136').replace('("1136", "540")','("1,136", "540")')
    s=s[:s.index('fn source_policy')]+template('poh_source.rs.in')+s[s.index('    let bank = &cold'):];a=s.index('    let census = evidence(');b=s.index('    Ok(\n        json!({"profile"',a)
    s=s[:a]+'''    ensure!(profile["finalized_source"]["sha256"]=="8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b","source digest");
    let segments=profile["finalized_census_segments"].as_array().context("census refs")?;
    let pages=segments.iter().map(|r|evidence(r,false)).collect::<Result<Vec<_>>>()?;
    let cold=evidence(&profile["bootstrap_bank_witness"],true)?;
    source_policy(&profile,&source,&json!(pages),&cold)?;
'''+s[b:]
    s=s.replace('"census": profile["finalized_census"]','"census_segments": profile["finalized_census_segments"]')
    a=s.index('        let c = evidence(&p["finalized_census"]');b=s.index('        for key in ["next_write_version"',a)
    s=s[:a]+'''        let c=json!(p["finalized_census_segments"].as_array().unwrap().iter().map(|r|evidence(r,false).unwrap()).collect::<Vec<_>>());
        let b=evidence(&p["bootstrap_bank_witness"],true).unwrap();
        for idx in 0..2 { for key in ["positions","produced","skipped"] {
            let mut wrong=c.clone(); wrong[idx][key]=json!(0);
            assert!(source_policy(&p,&s,&wrong,&b).is_err());}}
'''+s[b:]
    s=s.replace('wrong["compact_present_slots"][1] = wrong["compact_present_slots"][0].clone();','wrong["finalized_edges"]["last"]["blockhash"] = json!("foreign");')
    files.put(H/'causal229_retained_poh.rs',s)

def fleet(files,T):
    s=files.read(F)
    def block(a,b):
        nonlocal s
        s=append(s,a,b,T)
    block('const FOURTH_CAUSAL_98986209_229_UNIT:', 'const FOURTH_CAUSAL_98986209_229_CAP: u64 = 256 << 30;')
    block('    Scope {\n        epoch: 229, unit: FOURTH_CAUSAL_98986209_229_UNIT,','\n    },')
    block('const FOURTH_CAUSAL229_SHARED_EVIDENCE:', '\n];')
    block('fn fourth_causal229_shared_custody(', '\n}')
    block('fn check_fourth_causal229_profile(', '\n}')
    block('fn check_fourth_causal229_evidence(', '\n}')
    for test in ('shared_receipts_require_exact_key_path_digest_mode_and_group','rejects_old_runtime_semantics_unaccounted_trace_and_limits','sealed_fixture_and_repaired_worker_are_bound'):
        # Preserve ignore attributes on tests that load live sealed inputs.
        idx=s.index('    fn fourth_causal_229_'+test+'(')
        a=s.rindex('    #[test]',0,idx)
        end=s.find('\n    #[test]',idx)
        if end<0:end=len(s)
        end=s.rindex('\n    }',idx,end)+6
        donor=s[a:end]
        new=T(donor).replace('98986209,','98994104,').replace('98986209\n','98994104\n')
        s=once(s,donor,donor+'\n'+new)
    for a in (
        '    } else if scope.unit == FOURTH_CAUSAL_98986209_229_UNIT {\n        FOURTH_CAUSAL_98986209_229_ROOT.into()',
        '        FOURTH_CAUSAL_98986209_229_UNIT => Some((FOURTH_CAUSAL_98986209_229_ROOT, FOURTH_CAUSAL_98986209_229_STATE, FOURTH_CAUSAL_98986209_229_CAP)),',
        '                || fourth_causal229_shared_custody(key, &bound, meta.mode(), meta.gid())',
        '    let fourth_causal229 = claim.unit == FOURTH_CAUSAL_98986209_229_UNIT;',
        '    if fourth_causal229 { check_fourth_causal229_profile(profile)?; check_fourth_causal229_evidence(profile)?; }',
        '        FOURTH_CAUSAL_98986209_229_UNIT => Some(FOURTH_CAUSAL_98986209_229_STATE),',
        '            (FOURTH_CAUSAL_98986209_229_UNIT, FOURTH_CAUSAL_98986209_229_STATE, FOURTH_CAUSAL_98986209_229_ROOT,\n             FOURTH_CAUSAL_98986209_229_CAP, "epoch229-private-98986209-bank98985338-disk-window", CAUSAL_98986209_229_UNIT),',
    ):
        s=once(s,a,a+'\n'+T(a))
    a='FOURTH_CAUSAL_98986209_229_UNIT].contains(&claim.unit.as_str())'
    s=once(s,a,'FOURTH_CAUSAL_98986209_229_UNIT, '+T(a))
    s=once(s,' || fourth_causal229;', ' || fourth_causal229 || retained_causal229;')
    a='let cap = if fourth_causal229 { FOURTH_CAUSAL_98986209_229_CAP }'
    s=once(s,a,T(a)+' else if fourth_causal229 { FOURTH_CAUSAL_98986209_229_CAP }')
    a='(229, &quote["focused_229_quote"], cap, 24, 25, "standalone-disk")'
    s=once(s,a,a.replace('"standalone-disk"','if retained_causal229 { "retained-disk" } else { "standalone-disk" }'))
    a='let (profile_path, profile_sha, preflight_sha, first, last) = if standalone229 {'
    s=once(s,a,'''let (profile_path, profile_sha, preflight_sha, first, last) = if retained_causal229 {
        let predecessor=evidence(admission,"predecessor_terminal")?;
        let drain=evidence(profile,"predecessor_poh_drain")?;
        let bank=evidence(profile,"bootstrap_bank_witness")?;
        let closed=&profile["closed_predecessor"];
        ensure!(admission["predecessor_terminal"]==closed["terminal"] && binding["predecessor_terminal"]==closed["terminal"]
            && profile["predecessor_terminal"]==closed["terminal"] && closed["terminal"]["sha256"]=="70abee6b51b979be8d72df3ed2b02c4821cb2157d3551760e8f65258ff44c4ff"
            && profile["predecessor_poh_drain"]==closed["drain"] && binding["predecessor_poh_drain"]==closed["drain"]
            && closed["drain"]["sha256"]=="76f6cab2be3bebe111401d5f82d0b3cc8a46be5722a1cdf58fd13e7a006c440f"
            && closed["completion"]["sha256"]=="6353624d10961190d0e2848f29a4513942ca5c8cb9ceabd1e7f8895b69c3dbbb"
            && predecessor["unit"]==FOURTH_CAUSAL_98986209_229_UNIT && predecessor["state"]=="checkpoint-verified"
            && predecessor["producer_drained"]==true && predecessor["guard_drained"]==true && predecessor["invocation_id"]=="3e8d70912987480bb7e8efec980faea3"
            && drain["guarded_producer_closed"]==true && drain["completion"]==closed["completion"] && drain["verifier_invocation"]=="ca3ecd0de9444ed5bb6e1c6055f443b8"
            && profile["strict_overlap_required"]["checkpoint"]==predecessor["private_output"]["terminal_checkpoint"]
            && profile["strict_overlap_verified"]==false && profile["strict_overlap_required"]["positions"]==7741
            && binding["bootstrap_bank_witness"]==profile["bootstrap_bank_witness"] && bank["result"]["checkpoint"]["slot"]==98_978_468
            && bank["result"]["checkpoint"]["next_write_version"]==114_826_385_320u64 && bank["result"]["reference"]["next_write_version"]==114_805_666_667u64
            && bank["result"]["comparison"]["consensus_match"]==true && bank["producer_drained"]==true && bank["guard_drained"]==true,"retained 229 predecessor or cold Bank changed");
        (RETAINED_98994104_229_PROFILE,RETAINED_98994104_229_PROFILE_SHA,RETAINED_98994104_229_PREFLIGHT_SHA,98_978_469u64,98_994_104u64)
    } else if standalone229 {''')
    block('    if claim.unit == FOURTH_CAUSAL_98986209_229_UNIT {','\n    }')
    files.put(F,s)
