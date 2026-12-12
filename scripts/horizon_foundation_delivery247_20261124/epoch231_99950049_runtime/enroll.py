"""Extend the existing 231 scope registrations while retaining every predecessor route."""
from pathlib import Path

ROSTER = Path('tools/singleton211-launch/src/native262/foundation_roster')
FLEET = Path('jetstreamer-r2/src/fleet/focused_foundation.rs')
OLD = 'RETAINED_99941839_231'


def after(text, sample, extra):
    assert text.count(sample) == 1, sample
    return text.replace(sample, sample + extra)


def span(text, first, last, transform):
    assert text.count(first) == 1, first
    start = text.index(first)
    end = text.index(last, start + len(first)) + len(last)
    old = text[start:end]
    return text[:end] + '\n' + transform(old) + text[end:]


def double_line(text, token, transform):
    found = [line for line in text.splitlines() if token in line]
    assert len(found) == 1, (token, found)
    return after(text, found[0], '\n' + transform(found[0]))


def enroll(tree, change, facts, refs):
    out = {}
    def read(path):
        return (tree/path).read_text()
    def lists(text):
        return text.replace(OLD + '.unit]', OLD+'.unit, '+change(OLD)+'.unit]')
    mod = ROSTER/'retained231_99941839.rs'
    native = change(read(mod))
    start = native.index('&& predecessor["private_output"]["terminal_checkpoint"]["slot"]')
    end = native.index('&& source["first_slot"]',start)
    native = native[:start]+'''&& predecessor["private_output"]["terminal_checkpoint"]["slot"]==99941839u64
        && predecessor["guard_drained"]==true && predecessor["failure"].is_null()
        && predecessor["invocation_id"]=="cc1a437b05264bc69f133e5add316fd5"
        && verified["original_unit_succeeded"]==false && verified["full_poh_verified"]==true && verified["strict_overlap_verified"]==true
        && verified["full_poh"]==small["full_poh"] && verified["recovery_drain"]==small["predecessor_drain"]
        && verified["strict_overlap"]==small["predecessor_overlap"] && verified["completion"]==small["recovery_completion"]
        && full["terminal"]==inputs["predecessor_terminal"] && full["producer_invocation"]==predecessor["invocation_id"]
        && full["archive"]==predecessor["private_output"]["archive"] && full["full_poh_verified"]==true
        && full["positions"]==22465 && full["blocks"]==20700 && full["skipped_slots"]==1765
        && full["verifier_invocation"]==verified["full_poh_invocation"]
        && prior_drain["completion"]==small["recovery_completion"] && prior_drain["recovery_cgroup_gone"]==true
        && prior_drain["overlap_invocation"]==verified["overlap_invocation"]
        && overlap["successor_invocation"]==predecessor["invocation_id"] && overlap["positions"]==15114 && overlap["strict_overlap_accepted"]==true
        && source["strict_overlap"]["checkpoint"]==predecessor["private_output"]["terminal_checkpoint"]
        '''+native[end:]
    native=after(native,'let small=&l["small_inputs"];','\n    let full=binding(&small["full_poh"])?.sealed()?;')
    out[Path(change(str(mod)))]=native
    path=ROSTER/'focused.rs';s=read(path)
    s=span(s, 'pub(super) const '+OLD+': Focused', 'monitor_command: "monitor-hourly231-99941839-retained-terminal", custody_field: "source",\n};',change)
    s=double_line(s, '    &'+OLD+',',change)
    s=span(s,'    #[test]\n    fn retained_99941839_scope_reserves_all_roles_and_new_paths()', '\n    }',change)
    s=span(s,'        if self.unit == '+OLD+'.unit {','\n        }',change)
    out[path]=lists(s)
    path=ROSTER.with_suffix('.rs');s=read(path)
    for token in ('mod retained231_99941839;',OLD+', '+OLD+'_FLAG,',
                  '231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit=='+OLD+'.unit)',
                  'let retained_99941839_group =','Some('+OLD+'_FLAG) =>','scope.unit != '+OLD+'.unit ||'):
        s=double_line(s,token,change)
    old='.chain(std::iter::once(&focused::'+OLD+'_WATCHER))'
    s=after(s,old,change(old))
    s=span(s,'        Some(Quote::Focused(spec, _)) if spec.unit == '+OLD+'.unit => {','\n        }',change)
    token='} else if [RETAINED_99896114_231.unit'
    start=s.index('            let (cpus, group) = if replay.unit == '+OLD+'.unit')
    end=s.index(token,start)
    first=s[start:end]
    extra=change(first).replace('let (cpus, group) = if','} else if',1)
    s=s[:end]+extra.lstrip()+s[end:]
    s=s.replace('| '+OLD+'_FLAG\n','| '+OLD+'_FLAG | '+change(OLD)+'_FLAG\n')
    out[path]=lists(s)
    path=ROSTER/'allocation.rs'
    s=read(path)
    out[path]=span(s,'            || (root == Path::new(focused::'+OLD+'.root)', '.jet"))',change)
    path=ROSTER/'overlap231.rs';s=read(path)
    out[path]=span(s,'    } else if unit == '+OLD+'.unit {','-v1.service"))',change)
    path=ROSTER/'verification_handoff.rs';s=read(path)
    start='    Scope {\n        state: "horizon231-99941839-retained-private-verification-v1"'
    s=span(s,start,'\n    },',change)
    runtime='"horizon231-99941839-retained-runtime-dec11-v1"'
    s=s.replace('['+runtime+',','['+runtime+', '+change(runtime)+',').replace('self.runtime != '+runtime,'!['+runtime+', '+change(runtime)+'].contains(&self.runtime)')
    out[path]=s
    s=read(FLEET)
    s=span(s,'const '+OLD+': Hourly231','\n    Ok(())\n}',change)
    s=s.replace('&'+OLD+']','&'+OLD+', &'+change(OLD)+']')
    s=span(s,'    Scope {\n        epoch: 231,\n        unit: '+OLD+'.unit,','\n    },',change)
    s=double_line(s,'if hourly.unit == '+OLD+'.unit',change)
    s=span(s,'    #[test]\n    #[ignore="requires root sealed actual retained231 profile, no payload scan"]\n    fn retained_231_99941839','\n    }',change)
    out[FLEET]=lists(s)
    return out
