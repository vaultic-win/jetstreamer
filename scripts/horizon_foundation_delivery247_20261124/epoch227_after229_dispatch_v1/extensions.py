"""Narrow inserts into the earlier private roster and overlap entry points."""
import re

D='scripts/horizon_foundation_delivery247_20261124/'
Q=D+'epoch227_after229_dispatch_v1/'
ROSTER='tools/singleton211-launch/src/native262/foundation_roster/'
P='tools/horizon266-overlap-compare/src/'
REGISTRY=ROSTER+'verification_handoff.rs'
MAIN=P+'main_retained230_next.rs'
COMPARE=P+'checkpoint227_overlap.rs'
MODULE=P+'checkpoint227_overlap/retained98265248.rs'
DATA='jetstreamer-node/src/epoch227_checkpoint/retained_98265248-checkpoints.json'
FIXTURE='jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json'
PEER=Q+'dispatch.py'
VERIFY=Q+'verify_private.py'
NATIVE_TESTS=['after227_selects_each_dispatcher_without_changing_worker_or_collector',
              'after227_rejects_foreign_generation_and_wrong_unit',
              'retained227_98265248_verification_and_strict_owners_are_sequential_and_exact']


def unique(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)


def one_scope(s,state):
    start=s.index('    Scope {\n        state: "'+state+'"')
    return s[start:s.index('    },\n',start)+7]


def peer(s,epoch,end,prior):
    block=one_scope(s,f'horizon{epoch}-{end}-retained-{prior}-v1')
    block=block.replace('-'+prior+'-v1"', '-after227-dispatch-v1"',1)
    block,n=re.subn(r'actor: include_bytes!\(\s*"[^"]+"\s*\)',
                    'actor: include_bytes!("../../../../../'+PEER+'")',block)
    assert n==1
    return block


def registry(s):
    extra=''.join(one_scope(s,'horizon227-98257605-private-'+stage+'-v1')
                  for stage in ('verification','overlap'))
    extra=extra.replace('98257605','98265248').replace('epoch227_98265248_retained/',Q.split('/')[-2]+'/')
    extra=extra.replace('"27", "27,91"','"45", "45,109"').replace('"28-29", "28-29,92-93"','"38-39", "38-39,102-103"')
    pivot='    Scope {\n        state: RECOVERY_227,'
    s=unique(s,pivot,extra+pivot)
    pivot='impl Scope {\n    fn selected_264'
    peers=peer(s,'229','99001853','private-verification')+peer(s,'231','99958116','after229-dispatch')
    s=unique(s,pivot,'const AFTER227_DISPATCH: &[Scope] = &[\n'+peers+'];\n\n'+pivot)
    first=s.index('    fn after229_replacement(')
    last=s.index('    fn dispatch_after231(',first)
    added=s[first:last].replace('after229','after227').replace('AFTER229','AFTER227').replace('after231','after229')
    s=s[:last]+added+s[last:]
    s=unique(s,'&& self.after229_replacement(stage).is_none() {',
             '&& self.after229_replacement(stage).is_none()\n            && self.after227_replacement(stage).is_none() {')
    s=unique(s,'let selected = self.selected_after229(stage, &target)?;',
             'let selected = self.selected_after227(stage, &target)?;')
    for name,new in [('horizon227-checkpoint-98257605-retained-production-v1','horizon227-checkpoint-98265248-retained-production-v1'),
                     ('horizon227-98257605-private-overlap-v1','horizon227-98265248-private-overlap-v1')]:
        s=unique(s,'"'+name+'"].contains','"'+name+'","'+new+'"].contains')
    s=unique(s,'file.nlink() == 1 && file.mode() & 0o7777 == 0o444\n            && fs::canonicalize(&link)?.as_os_str() == target.as_os_str(),\n            "foreign dispatcher fragment"', '''file.nlink() == 1 && file.mode() & 0o7777 == (if selected.state == "horizon229-99001853-retained-private-verification-v1" {0o400} else {0o444})
            && fs::canonicalize(&link)?.as_os_str() == target.as_os_str(),
            "foreign dispatcher fragment"''')
    a=s.index('    #[test]\n    fn retained227_98257605_verification_')
    b=s.index('    #[test]',a+12)
    t=s[a:b].replace('98257605','98265248').replace('98257604','98265247')
    t=t.replace('"27", "27,91"','"45", "45,109"').replace('"28-29", "28-29,92-93"','"38-39", "38-39,102-103"')
    t=t.replace('112208418753','112232703399')
    tests=r"""
    #[test]
    fn after227_selects_each_dispatcher_without_changing_worker_or_collector() {
        let base = Path::new("/var/lib/jetstreamer");
        assert_eq!(AFTER227_DISPATCH.len(),2);
        for new in AFTER227_DISPATCH {
            let (worker, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            let path = |state: &str| base.join(state).join(new.units[0]);
            let target = path(new.state);
            assert_eq!(worker.selected_after227(stage,&target).unwrap().state,new.state);
            assert_eq!(worker.selected_after227(stage,&path(worker.state)).unwrap().state,worker.state);
            if let Some(previous) = worker.after229_replacement(stage) {
                assert_eq!(worker.selected_after227(stage,&path(previous.state)).unwrap().state,previous.state);
            }
            assert_eq!(new.actor_path(),base.join(new.state).join("verify-private.py"));
            assert_eq!(new.admin_cores,worker.admin_cores);
            assert_eq!(new.verify_cores,worker.verify_cores);
            assert_ne!(new.actor,worker.actor);
            for action in [Stage::Verify,Stage::Collect] {
                let (original,action_stage) = route(new.units[action.index()]).unwrap();
                assert_eq!(action,action_stage);
                let held=original.selected_after227(action,&target).unwrap();
                assert_eq!(held.actor,worker.actor);
                assert_eq!(held.state,worker.state);
            }
        }
    }

    #[test]
    fn after227_rejects_foreign_generation_and_wrong_unit() {
        let base = Path::new("/var/lib/jetstreamer");
        for row in AFTER227_DISPATCH {
            let (old,stage) = route(row.units[0]).unwrap();
            for wrong in AFTER227_DISPATCH {
                if wrong.state!=row.state {
                    assert!(old.selected_after227(stage,&base.join(wrong.state).join(row.units[0])).is_err());
                    assert!(old.selected_after227(stage,&base.join(row.state).join(wrong.units[0])).is_err());
                }
            }
            assert!(old.selected_after227(stage,&base.join(row.state).join("x/..").join(row.units[0])).is_err());
            assert!(old.selected_after227(stage,&base.join(row.state).join(row.units[1])).is_err());
        }
    }

"""
    return s[:b]+tests+t+s[b:]


def extend(raw):
    main=raw[MAIN].decode()
    start=main.index('        [command, plan, digest] if command == "compare-227-98257605-retained-overlap"')
    stop=main.index('\n        }',start)+10
    main=main[:stop]+'\n'+main[start:stop].replace('98257605','98265248')+main[stop:]
    compare=raw[COMPARE].decode()
    pivot='pub(super) use retained98257605::compare as compare_98257605;'
    compare=unique(compare,pivot,pivot+'\nmod retained98265248;\npub(super) use retained98265248::compare as compare_98265248;')
    return {MAIN:main.encode(),COMPARE:compare.encode(),REGISTRY:registry(raw[REGISTRY].decode()).encode()}
