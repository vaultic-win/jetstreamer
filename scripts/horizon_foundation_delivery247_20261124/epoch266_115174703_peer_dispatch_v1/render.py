"""Add the two post-E266 dispatch routes without changing either worker or collector."""
import hashlib
import json
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
PREFIX=HERE.relative_to(HERE.parents[2]).as_posix()+'/'
MODULE='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
DONOR='179b28a3591c21442e273c7aae15e14e0b5d82cb'
RESTORED_DONOR='473d07d417cc0bced88bbd88f734cbc1c786dc14'
FLEET='jetstreamer-r2/src/fleet/focused_foundation.rs'
ROOT_RECOVERY='f5f2aeae7646c3d039f0957330253f5f287e7519'
ROOT_RECOVERY_TIP='672d3ceb31c589d341e6d782a41f6d37f8c58520'
ROOT_ALIAS=FLEET[:-3]+'_212_v2_root_dec13.rs'
ROOT_SHA='876a6cf58fc4326e2bbbb6218c7edd28f8774967b404b116870d281a78134ecb'
ROOT_TESTS=[
    dict(name='fleet::focused_foundation::tests::retained212_91692166_exact_roots_keep_attempts_separate',ignored=False),
    dict(name='fleet::focused_foundation::tests::retained212_91692166_v2_checks_actual_registered_launch',ignored=True)]
PAST=HERE.with_name('epoch212_91692166_retained_retry_v2')
PRODUCTION=HERE.with_name('epoch266_115174703_retained')
SELECTORS=json.loads((HERE/'selectors.json').read_bytes())
NAMES={e:f'dispatch{e}.py' for e in (212,264)}
ACTORS={e:PREFIX+name for e,name in NAMES.items()}


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def apply(text):
    assert 'AFTER266_RETAINED_DISPATCH' not in text
    assert all(text.count(path)==1 for path in (
        'epoch212_91692166_retained_retry_v2/verify_private.py',
        'epoch264_114156709_after212_dispatch_v2/dispatch.py'))
    start='impl Scope {\n    fn selected_264'
    text=once(text,start,(HERE/'route.rs.in').read_text()+'\n'+start)
    marker='    fn dispatch_after231(&self, stage: Stage) -> Result<&Scope> {'
    extra="""    fn after266_retained(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER266_RETAINED_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after266_retained(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after266_retained(stage) else {
            return self.selected_after212_v2(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after212_v2(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
"""
    text=once(text,marker,extra+marker)
    old='&& self.after212_v2_replacement(stage).is_none() {'
    text=once(text,old,old[:-1]+'&& self.after266_retained(stage).is_none() {')
    text=once(text,'let selected = self.selected_after212_v2(stage, &target)?;',
              'let selected = self.selected_after266_retained(stage, &target)?;')
    tests='mod tests {\n    use super::*;\n'
    text=once(text,tests,tests+(HERE/'route-test.rs.in').read_text())
    assert len(SELECTORS)==len(set(row['selector'] for row in SELECTORS))==2
    for epoch,row in zip((212,264),SELECTORS,strict=True):
        assert row['ignored'] is False and text.count(ACTORS[epoch])==1
        assert text.count('fn '+row['selector'].split('::')[-1]+'()')==1
    return text


def render():
    """Produce private canonical bytes and the corresponding additive published aliases."""
    values,old=runpy.run_path(str(PAST/'render.py'))['render']()
    assert hashlib.sha256(values[FLEET].encode()).hexdigest()=='fc41d889149186f27b1a222abd8f6f54629c315198376d44692a04ea2580cd0d'
    alias=HERE.parents[2]/ROOT_ALIAS
    assert alias.is_file() and alias.resolve()==alias and hashlib.sha256(alias.read_bytes()).hexdigest()==ROOT_SHA
    values[FLEET]=alias.read_text()
    before=dict(values)
    changed,added=runpy.run_path(str(PRODUCTION/'render.py'))['render266'](values)
    assert sorted(changed)==sorted(n for n,v in before.items() if v!=values[n])
    assert sorted(added)==sorted(values.keys()-before.keys()) and MODULE in changed
    values[MODULE]=apply(values[MODULE])
    aliases={k:v['compiled_copy'] for k,v in old['paths'].items()}
    aliases.update({name:name[:-3]+'_retained266_115174703_dec13_v1.rs' for name in changed})
    focus='tools/singleton211-launch/src/native262/foundation_roster/focused.rs'
    assert focus in changed
    aliases[focus]=focus[:-3]+'_retained266_115174703_dec13_v2.rs'
    aliases.update({name:name for name in added})
    assert aliases.keys()==values.keys() and len(aliases)==len(set(aliases.values()))
    paths={k:dict(compiled_copy=aliases[k],compiled_sha256=hashlib.sha256(v.encode()).hexdigest()) for k,v in values.items()}
    selectors=json.loads((PRODUCTION/'selectors.json').read_bytes())
    selectors['fleet'].extend(ROOT_TESTS)
    for test in ROOT_TESTS:
        assert values[FLEET].count('fn '+test['name'].split('::')[-1]+'()')==1
    for label in ('91692166_212','91692166_212_V2'):
        line='scope.unit == RETAINED_'+label+'_UNIT {\n        RETAINED_'+label+'_ROOT.into()'
        assert line in values[FLEET]
    selectors['native'].extend(dict(name=row['selector'],ignored=False) for row in SELECTORS)
    return values,dict(schema='foundation-266-115174703-production-overlay-v1',donor=DONOR,
        restored_donor=RESTORED_DONOR,paths=paths,changed=sorted(changed),
        root_recovery=dict(private=ROOT_RECOVERY,tip=ROOT_RECOVERY_TIP,alias=ROOT_ALIAS,sha256=ROOT_SHA),
        retained_aliases={r['compiled_copy']:r['compiled_sha256'] for r in old['paths'].values()},
        selectors=selectors,compiled=False,admission_issued=False)
