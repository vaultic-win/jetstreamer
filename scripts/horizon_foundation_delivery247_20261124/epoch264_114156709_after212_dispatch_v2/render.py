"""Pure additive E264 dispatch overlay for the E212 joint production sources."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
SOURCE = HERE.relative_to(HERE.parents[2]).as_posix() + '/dispatch.py'
MODULE = 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
PAST = SOURCE.replace('dispatch_v2/', 'dispatch_v1/')
SELECTORS = json.loads((HERE/'selectors.json').read_bytes())
ACTOR = hashlib.sha256((HERE/'dispatch.py').read_bytes()).hexdigest() if (HERE/'dispatch.py').exists() else None


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def apply(current):
    """Accept the E212 version of the private after253 module and keep all earlier choices."""
    assert current.count(PAST) == 1 and SOURCE not in current
    assert current.count('fn retained264_after212_dispatch_preserves_v4_worker_and_collect(') == 1
    start = 'impl Scope {\n    fn selected_264'
    text = once(current, start, (HERE/'route.rs.in').read_text()+'\n'+start)
    marker = '    fn dispatch_after231(&self, stage: Stage) -> Result<&Scope> {'
    extra = """    fn after212_v2_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER212_V2_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after212_v2(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after212_v2_replacement(stage) else {
            return self.selected_after212(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after212(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign E264 after212 V2 dispatcher");
        Ok(old)
    }
"""
    text = once(text, marker, extra+marker)
    text = once(text, '&& self.after212_replacement(stage).is_none() {',
                '&& self.after212_replacement(stage).is_none() && self.after212_v2_replacement(stage).is_none() {')
    text = once(text, 'let selected = self.selected_after212(stage, &target)?;',
                'let selected = self.selected_after212_v2(stage, &target)?;')
    tests = 'mod tests {\n    use super::*;\n'
    text = once(text, tests, tests+(HERE/'route-test.rs.in').read_text())
    assert text.count(SOURCE) == 1 and text.count(PAST) == 1
    assert len(SELECTORS) == 2 and len({x['selector'] for x in SELECTORS}) == 2
    for row in SELECTORS:
        assert row['ignored'] is False
        assert text.count('fn '+row['selector'].split('::')[-1]+'()') == 1
    return text
