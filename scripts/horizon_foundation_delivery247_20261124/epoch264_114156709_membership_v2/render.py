"""Pure correction of the four missed E264 memberships; retain all original aliases."""
from pathlib import Path
import hashlib
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OLD = 'ca2f33677d20add4bfa7078834d1251d1aec7707'
OLD_RESTORED = '30a5134deb67e1504bfa009a3577687717b51eea'
N = 'tools/singleton211-launch/src/native262/foundation_roster'
CHANGED = (N+'.rs', N+'/focused.rs')
ACTOR = 'scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py'
ACTOR_ALIAS=ACTOR[:-3]+'_membership_v3.py'
NEW_ALIASES = {n:n[:-3]+'_membership264_114156709_v2.rs' for n in CHANGED}|{ACTOR:ACTOR_ALIAS}
SELECTORS = ['native262::foundation_roster::roster_tests::'+n for n in (
    'retained264_114156709_production_cli_reaches_the_exact_scope',
    'retained264_114156709_production_quote_charges_all_lifecycle_owners')]
SELECTORS += ['native262::foundation_roster::focused::tests::'+n for n in (
    'retained264_114156709_control_memory_preserves_prior_producers',
    'retained264_114156709_terminal_requires_actual_producer_drain')]


def sha(raw):
    return hashlib.sha256(raw.encode() if isinstance(raw,str) else raw).hexdigest()


def git(*args, raw=None):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
        '-c','safe.directory='+str(REPO),'-C',str(REPO),*args], input=raw, timeout=60)


def blob(rev,name):
    return git('show',rev+':'+name).decode()


def correction(sources):
    assert set(sources) == set(CHANGED)
    result = sources.copy()
    for name, token, separator in [(CHANGED[0],'FLAG',' | '),(CHANGED[1],'UNIT',', ')]:
        duplicate = f'retained264_114149276_retry::{token}{separator}retained264_114149276_retry::{token}'
        assert result[name].count(duplicate) == 2, name
        replacement = f'retained264_114149276_retry::{token}{separator}retained264_114156709::{token}'
        result[name] = result[name].replace(duplicate,replacement)
    arm = '''        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114156709::UNIT => (
            retained264_114156709::TREE + retained264_114156709::SAMPLING + disk230::RECEIPTS,
            retained264_114156709::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),'''
    helper = '''// The quote and its regression test share this production resource calculation.
fn retained264_114156709_quote_resources(spec: &focused::Focused) -> Result<(u64, u64)> {
    ensure!(spec.unit == retained264_114156709::UNIT, "foreign E264 successor quote");
    Ok((retained264_114156709::TREE + retained264_114156709::SAMPLING + disk230::RECEIPTS,
        retained264_114156709::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY))
}

'''
    roster = result[CHANGED[0]]
    assert roster.count(arm) == 1
    roster = roster.replace(arm,'        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114156709::UNIT => retained264_114156709_quote_resources(spec)?,')
    marker = '#[cfg(test)]\nmod roster_tests {\n'
    assert roster.count(marker) == 1
    roster = roster.replace(marker,helper+marker+(HERE/'roster_tests.rs.in').read_text())
    result[CHANGED[0]] = roster
    marker = '#[cfg(test)]\nmod tests {\n    use super::*;\n'
    assert result[CHANGED[1]].count(marker) == 1
    result[CHANGED[1]] = result[CHANGED[1]].replace(marker,marker+(HERE/'focused_tests.rs.in').read_text())
    assert result[CHANGED[0]].count('retained264_114156709::FLAG') == sources[CHANGED[0]].count('retained264_114156709::FLAG')+4
    for name,text in result.items():
        assert not re.search(r'(retained264_\w+::(?:FLAG|UNIT))\s*[,|]\s*\1',text),name
    return result


def render():
    gate = runpy.run_path(str(HERE.parent/'epoch264_114156709_production/source_gate.py'))
    aliases = gate['ALIASES']
    assert len(aliases) == 17
    prior = {n:blob(OLD,n) for n in aliases}
    assert all(prior[n] == blob(OLD_RESTORED,a) for n,a in aliases.items())
    fixed = correction({n:prior[n] for n in CHANGED})
    actor=blob(OLD,ACTOR)
    start=actor.index('def source_gate():')
    end=actor.index('\ndef file_sha(',start)
    actor=actor[:start]+(HERE/'actor_gate.py.in').read_text()+actor[end:]
    old_assert='assert expected_path=='+repr(ACTOR).replace("'",'"')
    assert actor.count(old_assert)==1
    actor=actor.replace(old_assert,'assert expected_path=='+repr(ACTOR_ALIAS))
    changed = {**prior,**fixed,ACTOR:actor}
    public = {**aliases,**NEW_ALIASES}
    return changed,dict(schema='foundation-264-114156709-membership-source-overlay-v2',
        donor=OLD, restored_donor=OLD_RESTORED, changes=[*CHANGED,ACTOR],
        paths={n:dict(compiled_copy=public[n],compiled_sha256=sha(b)) for n,b in changed.items()},
        retained_aliases={a:sha(prior[n]) for n,a in aliases.items()},
        required_tests=SELECTORS, original_registry=195, corrected_registry=199,
        source_counts=dict(native=353,collector=159,fleet=723),
        exact_counts=dict(native=238,collector=381,fleet=75),
        original_collector_unchanged=True, compiled=False, admission_issued=False)


def source(base, private, restored, tip):
    values, overlay = render()
    assert git('show','-s','--format=%P',private).decode().strip() == base
    assert git('show','-s','--format=%P',restored).decode().strip() == private
    changes = dict(row.split('\t')[::-1] for row in git('diff','--name-status','--no-renames',base,private).decode().splitlines())
    assert changes == dict.fromkeys(values,'M')
    for name, text in values.items(): assert blob(private,name) == text
    public_changes = dict(row.split('\t')[::-1] for row in git('diff','--name-status','--no-renames',base,restored).decode().splitlines())
    assert public_changes == {ACTOR_ALIAS:'A'}
    for name in CHANGED: assert blob(base,NEW_ALIASES[name])==values[name]
    git('merge-base','--is-ancestor',restored,tip)
    for name, row in overlay['paths'].items():
        assert sha(blob(tip,row['compiled_copy'])) == row['compiled_sha256']
    for name, digest in overlay['retained_aliases'].items(): assert sha(blob(tip,name)) == digest
    return values, dict(overlay,base=base,private=private,restored=restored)
