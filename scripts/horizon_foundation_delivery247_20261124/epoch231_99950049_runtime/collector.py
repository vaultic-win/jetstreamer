"""Render the 231 terminal, full PoH, recovered prior closure and strict comparator."""
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
ROOT=Path('tools/horizon266-overlap-compare/src')
D=ROOT/'terminal'
E=runpy.run_path(str(HERE/'enroll.py'))
span=E['span']


def between(text,start,end,new):
    i=text.index(start);j=text.index(end,i+len(start))
    return text[:i]+new+text[j:]


def enroll(tree, change, facts, refs, source):
    read=lambda p:(tree/p).read_text()
    out={};path=D/'hourly231.rs';s=read(path)
    s=span(s,'pub(super) const RETAINED_99941839: Window','\n};',change)
    s=s.replace('RETAINED_99941839.unit]','RETAINED_99941839.unit, RETAINED_99950049.unit]')
    s=span(s,'        unit if unit == RETAINED_99941839.unit => {','\n        }',change)
    old='    if window.unit == RETAINED_99941839.unit {\n        result'
    new='''    if window.unit == RETAINED_99950049.unit {
        result["intermediate_checkpoints"]=json!([
            intermediate_event(window,launch,status,boot,&DIRECT_99926737,DIRECT_99926737_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99934488,RETAINED_99934488_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99941839,"'''+refs['predecessor_terminal']['sha256']+'''")?,
        ]);
    } else if window.unit == RETAINED_99941839.unit {
        result'''
    assert s.count(old)==1;s=s.replace(old,new)
    s=s.replace('if window.unit == RETAINED_99941839.unit {\n        body','if [RETAINED_99941839.unit,RETAINED_99950049.unit].contains(&window.unit) {\n        body')
    token='fn retained_99941839_uses_original_bootstrap_and_extended_window'
    if token not in s:
        token=next(l.strip() for l in s.splitlines() if l.strip().startswith('fn retained_99941839') and 'original_bootstrap' in l)
    s=span(s,'    #[test]\n    '+token,'\n    }',lambda v:change(v).replace('RETAINED_99934488','RETAINED_99941839'))
    out[path]=s
    path=ROOT/'terminal.rs';s=read(path)
    s=span(s,'#[path = "terminal/hourly231_retained_poh.rs"]','pub(super) mod retained231_poh;',lambda v:change(v).replace('hourly231_retained_poh.rs','hourly231_retained_99950049_poh.rs'))
    out[path]=span(s,'pub(super) fn monitor_hourly231_99941839_retained','\n}',change)
    path=ROOT/'main.rs';s=read(path)
    out[path]=span(s,'        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]\n        [command, sha] if command == "check-retained231-full-overlap-completion"', '=> terminal::monitor_hourly231_99941839_retained(sha)?,',change)
    path=D/'hourly231_retained_99950049_poh.rs';s=change(read(D/'hourly231_retained_poh.rs'))
    s=s.replace('self, RETAINED_99934488, RETAINED_99950049','self, RETAINED_99934488, RETAINED_99941839, RETAINED_99950049')
    s=s.replace('const OVERLAP_END: u64 = 99_934_488','const OVERLAP_END: u64 = 99_941_839')
    s=between(s,'const PRIOR_TERMINAL:', 'const FIRST:', ''.join(f'const {c}: &str = "{refs[r]["sha256"]}";\n' for c,r in [('PRIOR_TERMINAL','predecessor_terminal'),('PRIOR_POH','full_poh'),('PRIOR_DRAIN','predecessor_drain')]))
    names=runpy.run_path(str(HERE/'namespace.py'))
    donor=runpy.run_path(str(names['OLD']/'common.py'))
    table='\n'.join(donor['NAMES']+[names['END_NAME']])+'\n'
    finalized,= [k for k in source['metadata_refs'] if k.endswith('/finalized-source-v1.json')]
    s=between(s,'const CHECKPOINTS:', 'fn evidence(',f'const CHECKPOINTS: &str = {json.dumps(table)};\nconst FINALIZED: &str = {json.dumps(finalized)};\n')
    prior='fn predecessor_refs() -> Value { json!('+json.dumps(refs)+') }\n'
    s=s.replace('fn source_policy(',prior+(HERE/'source_fields.rs.in').read_text()+'\nfn source_policy(')
    s=between(s,'    let slots = s["finalized_slots"]', 'fn finalized_page(','''    let (t, terminal, _, _, _)=prior_closure()?;
    ensure!(json!(t)==predecessor_refs()["predecessor_terminal"],"foreign terminal");
    let c=evidence(&predecessor_refs()["predecessor_verification"],true)?;
    source_fields(s,&c,&terminal)
}
''')
    s=between(s,'pub(crate) fn source()', 'fn recheck_outputs(', (HERE/'collector_source.rs.in').read_text()+'\n')
    s=between(s,'    let t = Reference::new(\n        Path::new(RETAINED_99934488.state)', 'pub(crate) fn overlap(','''    let refs=predecessor_refs();
    let t:Reference=serde_json::from_value(refs["predecessor_terminal"].clone())?;
    let p:Reference=serde_json::from_value(refs["full_poh"].clone())?;
    let d:Reference=serde_json::from_value(refs["predecessor_drain"].clone())?;
    let captured=evidence(&refs["predecessor_verification"],true)?;
    let verified=super::strict231_recovery::completion(PRIOR_DRAIN)?;
    ensure!(captured==verified && verified["original_unit_succeeded"]==false && verified["full_poh_verified"]==true
        && verified["strict_overlap_verified"]==true && verified["positions"]==22465 && verified["overlap_positions"]==15114
        && verified["full_poh"]==json!(p) && verified["strict_overlap"]==refs["predecessor_overlap"]
        && verified["completion"]==refs["recovery_completion"] && verified["recovery_drain"]==json!(d),"foreign recovered closure");
    let terminal=t.read()?;let full=p.read()?;
    ensure!(full["producer_invocation"]==terminal["invocation_id"] && full["terminal"]==json!(t)
        && full["archive"]==terminal["private_output"]["archive"],"recovered full PoH terminal");
    Ok((t,terminal,p,full,d))
}
''')
    s=s.replace('checkpoints.len() == 2','checkpoints.len() == 3').replace('two retained intermediate checkpoints','three retained intermediate checkpoints')
    s=s.replace('(&RETAINED_99934488, PRIOR_TERMINAL),','(&RETAINED_99934488, "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269"),\n        (&RETAINED_99941839, PRIOR_TERMINAL),')
    i=s.index('pub(crate) fn overlap(');j=s.index('fn strict_boundaries(',i)
    overlap=s[i:j].replace('RETAINED_99934488','RETAINED_99941839').replace('99934488 exact overlap','99941839 exact overlap')
    overlap=overlap.replace('    strict_boundaries(','''    ensure!(before.versions.first_raw==Some(118278697028u64) && before.versions.next_raw==Some(118351150055u64),"original raw prefix boundaries");
    strict_boundaries(''')
    s=s[:i]+overlap+s[j:]
    s=s.replace('("total_recorded_blocks", json!(20699))','("blocks", json!(27999))').replace('("skipped_slots", json!(1764))','("skips", json!(2674))').replace('("strict_overlap_required_positions", json!(15113))','("strict_overlap", Value::Null)').replace('("extension_positions", json!(7350))','("new_segment", Value::Null)')
    out[path]=s
    return out
