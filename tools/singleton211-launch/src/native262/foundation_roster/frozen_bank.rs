//! Recognize the zero-entry historical Bank probes at two privately verified seams.
use super::*;

const PROBE: &str = "/var/lib/jetstreamer/horizon-foundation-historical-bootstrap-bank-tools-v2/probe-historical-bootstrap";
const PROBE_SHA: &str = "1fd051d81692a6a5a17261f3e78afaa639bedf2ec8a1d42f142cadff3238307c";
pub(super) const GUARD: &str = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard";
const GUARD_SHA: &str = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9";

pub(super) struct Route {
    pub(super) epoch: u64,
    pub(super) unit: &'static str,
    pub(super) guard: &'static str,
    state: &'static str,
    root: &'static str,
    slot: u64,
    actor: (&'static str, &'static str),
    worker: &'static str,
    cpu: &'static str,
    siblings: &'static str,
    guard_cpu: &'static str,
    cap: u64,
}
pub(super) const ROUTES: &[Route] = &[
    Route {
        epoch: 212,
        unit: "horizon-qualify-212-91642648-frozen-bank-dec11-v1.service",
        guard: "horizon-qualify-212-91642648-frozen-bank-dec11-v1-guard",
        state: "horizon212-91642648-frozen-bank-dec11-v1",
        root: "qualification-212-91642648-frozen-bank-dec11-v1",
        slot: 91_635_541,
        actor: ("probe.py", "8a0512451a57e99ac0165b2853d6787264859be41acd90646046cce73d20639c"),
        worker: "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a",
        cpu: "40-43",
        siblings: "40-43,104-107",
        guard_cpu: "44",
        cap: 104 << 30,
    },
    Route {
        epoch: 264,
        unit: "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-264-114135306-frozen-bank-dec10-v1-guard",
        state: "horizon264-114135306-frozen-bank-dec10-v1",
        root: "qualification-264-114135306-frozen-bank-dec10-v1",
        slot: 114_128_536,
        actor: (
            "probe.py",
            "58d15bedd2b6ccf242fac9638b1bd481c7cebebb2e719691e580daec79f8762f",
        ),
        worker: "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486",
        cpu: "42-45",
        siblings: "42-45,106-109",
        guard_cpu: "46",
        cap: 96 << 30,
    },
    Route {
        epoch: 266,
        unit: "horizon-qualify-266-115139016-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-266-115139016-frozen-bank-dec10-v1-guard",
        state: "horizon266-115139016-frozen-bank-dec10-v1",
        root: "qualification-266-115139016-frozen-bank-dec10-v1",
        slot: 115_133_733,
        actor: (
            "probe.py",
            "000288ddf4fa97055bf267deaa9dea1efb9fe1ad760b3e6d8eae1a53848a0618",
        ),
        worker: "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220",
        cpu: "56-59",
        siblings: "56-59,120-123",
        guard_cpu: "62",
        cap: 80 << 30,
    },
    Route {
        epoch: 230,
        unit: "horizon-qualify-230-99649822-stock-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-230-99649822-stock-frozen-bank-dec10-v1-guard",
        state: "horizon230-99649822-stock-frozen-bank-dec10-v1",
        root: "qualification-230-99649822-stock-frozen-bank-dec10-v1",
        slot: 99_641_735,
        actor: (
            "probe-230.py",
            "3ddbd4ed1fa9e309dda81e7eddc9a66228724dfd123ae42be4160eed38b16eca",
        ),
        worker: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
        cpu: "32-37",
        siblings: "32-37,96-101",
        guard_cpu: "38",
        cap: 64 << 30,
    },
    Route {
        epoch: 266,
        unit: "horizon-qualify-266-115127248-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-266-115127248-frozen-bank-dec10-v1-guard",
        state: "horizon266-115127248-frozen-bank-dec10-v1",
        root: "qualification-266-115127248-frozen-bank-dec10-v1",
        slot: 115_121_901,
        actor: (
            "probe.py",
            "030cd4e408e25e0db3610eef4620a0c47a3a071e754e8ef105b0df5803104e54",
        ),
        worker: "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220",
        cpu: "56-59",
        siblings: "56-59,120-123",
        guard_cpu: "62",
        cap: 80 << 30,
    },
    Route {
        epoch: 266,
        unit: "horizon-qualify-266-115133733-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-266-115133733-frozen-bank-dec10-v1-guard",
        state: "horizon266-115133733-frozen-bank-dec10-v1",
        root: "qualification-266-115133733-frozen-bank-dec10-v1",
        slot: 115_127_248,
        actor: (
            "probe.py",
            "70066560943fac8ab5ab0898f12c57d6e8790d88680a66e66e1770b4fefbf916",
        ),
        worker: "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220",
        cpu: "56-59",
        siblings: "56-59,120-123",
        guard_cpu: "62",
        cap: 80 << 30,
    },
    Route {
        epoch: 230,
        unit: "horizon-qualify-230-99657573-stock-frozen-bank-dec10-v2.service",
        guard: "horizon-qualify-230-99657573-stock-frozen-bank-dec10-v2-guard",
        state: "horizon230-99657573-stock-frozen-bank-dec10-v2",
        root: "qualification-230-99657573-stock-frozen-bank-dec10-v2",
        slot: 99_649_822,
        actor: (
            "probe-230.py",
            "ec9eefa60c725085927944f4df36d11aedb430fe0b762e6ac88a616f4d70ce5c",
        ),
        worker: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
        cpu: "32-37",
        siblings: "32-37,96-101",
        guard_cpu: "38",
        cap: 64 << 30,
    },
    Route {
        epoch: 230,
        unit: "horizon-qualify-230-99657573-stock-frozen-bank-dec10-v3.service",
        guard: "horizon-qualify-230-99657573-stock-frozen-bank-dec10-v3-guard",
        state: "horizon230-99657573-stock-frozen-bank-dec10-v3",
        root: "qualification-230-99657573-stock-frozen-bank-dec10-v3",
        slot: 99_649_822,
        actor: (
            "probe-230.py",
            "5191c6442c61f6c82585399a8c0b84495b26d92f2f7b7028d8d114f73be7123d",
        ),
        worker: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
        cpu: "32-37",
        siblings: "32-37,96-101",
        guard_cpu: "38",
        cap: 64 << 30,
    },
    Route {
        epoch: 230,
        unit: "horizon-qualify-230-99665644-stock-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-230-99665644-stock-frozen-bank-dec10-v1-guard",
        state: "horizon230-99665644-stock-frozen-bank-dec10-v1",
        root: "qualification-230-99665644-stock-frozen-bank-dec10-v1",
        slot: 99_657_573,
        actor: (
            "probe-230.py",
            "250435a0cf9b1f1654bdbf80ee10b2f78c4a7975eb22394e2d1b9be65959bcee",
        ),
        worker: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
        cpu: "32-37",
        siblings: "32-37,96-101",
        guard_cpu: "38",
        cap: 64 << 30,
    },
    Route {
        epoch: 230,
        unit: "horizon-qualify-230-99673304-stock-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-230-99673304-stock-frozen-bank-dec10-v1-guard",
        state: "horizon230-99673304-stock-frozen-bank-dec10-v1",
        root: "qualification-230-99673304-stock-frozen-bank-dec10-v1",
        slot: 99_665_644,
        actor: (
            "probe-230.py",
            "429e9e635eacc0adcf166753a3a29d9c627a0074aaaf4eff5d9b6ac4d2bb228f",
        ),
        worker: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
        cpu: "32-37",
        siblings: "32-37,96-101",
        guard_cpu: "38",
        cap: 64 << 30,
    },
    Route {
        epoch: 264,
        unit: "horizon-qualify-264-114121424-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-264-114121424-frozen-bank-dec10-v1-guard",
        state: "horizon264-114121424-frozen-bank-dec10-v1",
        root: "qualification-264-114121424-frozen-bank-dec10-v1",
        slot: 114_114_098,
        actor: ("probe-264.py", "922e9142291e057e5d945e5cd4a77ce53710b355e068ffa1988aaceb1a2e33d7"),
        worker: "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486",
        cpu: "42-45",
        siblings: "42-45,106-109",
        guard_cpu: "46",
        cap: 96 << 30,
    },
    Route {
        epoch: 264,
        unit: "horizon-qualify-264-114128536-frozen-bank-dec10-v1.service",
        guard: "horizon-qualify-264-114128536-frozen-bank-dec10-v1-guard",
        state: "horizon264-114128536-frozen-bank-dec10-v1",
        root: "qualification-264-114128536-frozen-bank-dec10-v1",
        slot: 114_121_424,
        actor: ("probe.py", "bd86f65868eb990d016a2336d35115a70f4b194f398455916ba0ecf28fdbc37a"),
        worker: "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486",
        cpu: "42-45",
        siblings: "42-45,106-109",
        guard_cpu: "46",
        cap: 96 << 30,
    },
];
pub(super) const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const EVIDENCE: u64 = 64 << 20;

pub(super) fn guard_service(unit: &str) -> bool {
    unit.strip_suffix(".service")
        .is_some_and(|base| ROUTES.iter().any(|r| r.guard == base))
}

pub(super) struct Active<'a> {
    pub route: &'a Route,
    pub owner: AuxiliaryOwner,
    pub physical: BTreeSet<u64>,
    pub guard: Value,
}

impl Route {
    fn state(&self) -> PathBuf {
        Path::new("/var/lib/jetstreamer").join(self.state)
    }
    fn root(&self) -> PathBuf {
        Path::new("/home/ubuntu/.jetstreamer-private").join(self.root)
    }
    fn validate_scope(&self, scope: &Value, admission: &Value, actor: &Bound) -> Result<()> {
        ensure!(
            scope["unit"] == self.unit
                && Path::new(text(scope, "root")?) == self.root()
                && scope["reference"]["slot"] == self.slot
                && scope["worker_sha256"] == self.worker
                && scope["publication_authorized"] == false
                && scope["replay_authorized"] == false
                && binding(&scope["actor"])? == *actor
                && binding(&scope["probe"])? == Bound::new(PROBE, PROBE_SHA)
                && binding(&scope["guard"])? == Bound::new(GUARD, GUARD_SHA)
                && admission["publication_authorized"] == false
                && admission["fit"]["cpu_mask"] == self.cpu
                && admission["fit"]["guard_cpu"] == self.guard_cpu.parse::<u64>()?
                && admission["fit"]["worker_ram"] == (144u64 << 30)
                && admission["fit"]["guard_ram"] == GUARD_MEMORY
                && admission["fit"]["whole_tree_cap"] == self.cap,
            "foreign frozen Bank scope or resource envelope"
        );
        Ok(())
    }
    pub(super) fn active(&self, n: &mut Native, device: u64) -> Result<Active<'_>> {
        let state = self.state();
        let root = self.root();
        let sealed = |name: &str| -> Result<(Bound, Value)> {
            let path = state.join(name);
            trusted_parents(&path)?;
            let r = Bound::new(&path, hash(&path)?);
            let v = r.sealed()?;
            Ok((r, v))
        };
        let (scope_ref, scope) = sealed("scope.json")?;
        let (admission_ref, admission) = sealed("admission.json")?;
        let (launch, doc) = sealed("launch.json")?;
        let (_, release) = sealed("release.json")?;
        let (plan_ref, plan) = sealed("guard-plan.json")?;
        let actor = Bound::new(state.join(self.actor.0), self.actor.1);
        actor.artifact()?;
        self.validate_scope(&scope, &admission, &actor)?;
        let owner = n.show_fields(self.unit, OWNER_FIELDS)?;
        let iid = text(&owner, "InvocationID")?;
        let memory = live::finite_owner(&owner, self.unit, iid, 144 << 30)?;
        let pid = text(&owner, "MainPID")?.parse::<u64>()?;
        let ticks = process_ticks(pid)?;
        let physical = units::parse_cpu_list(self.siblings)?;
        replay296::verify_cpu_group(self.cpu, &physical)?;
        ensure!(
            binding(&admission["scope"])? == scope_ref
                && binding(&doc["admission"])? == admission_ref
                && binding(&release["launch"])? == launch
                && release["ready"]["scope_sha256"] == scope_ref.sha256
                && release["ready"]["invocation_id"] == iid
                && release["ready"]["pid"] == pid
                && doc["publication_authorized"] == false
                && owner["AllowedCPUs"] == self.cpu
                && [
                    "Id",
                    "ActiveState",
                    "InvocationID",
                    "MainPID",
                    "ControlGroup",
                    "AllowedCPUs",
                    "MemoryMax",
                    "MemorySwapMax"
                ]
                .iter()
                .all(|&k| doc["owner"][k] == owner[k]),
            "frozen Bank is not the admitted process"
        );
        let proc = PathBuf::from(format!("/proc/{pid}"));
        let probe = Bound::new(PROBE, PROBE_SHA);
        probe.artifact()?;
        let cmd = fs::read(proc.join("cmdline"))?;
        let expected = format!("{PROBE}\0{}\0", scope_ref.path.display());
        ensure!(
            cmd == expected.as_bytes()
                && metadata_identity(&fs::metadata(proc.join("exe"))?)
                    == metadata_identity(&fs::metadata(PROBE)?)
                && plan["unit"] == self.unit
                && plan["invocation_id"] == iid
                && Path::new(text(&plan, "worker_root")?) == root
                && plan["minimum_free_bytes"] == admission["fit"]["minimum_free_bytes"]
                && plan["maximum_root_physical_bytes"] == self.cap,
            "foreign probe executable, argv, or disk guard"
        );
        let guard_service = format!("{}.service", self.guard);
        let envelope = n.show_fields(&guard_service, "AllowedCPUs,MemorySwapMax")?;
        ensure!(
            envelope["AllowedCPUs"] == self.guard_cpu && envelope["MemorySwapMax"] == "0",
            "frozen Bank guard envelope"
        );
        let booked = json!({"sample":doc["guard"],"floor_bytes":plan["minimum_free_bytes"],"cap_bytes":self.cap});
        let guard = guard_binding(n, self.epoch, self.guard, &booked, &owner, device)?;
        ensure!(
            binding(&guard["plan"])? == plan_ref
                && guard["timer_invocation_id"] == doc["guard_timer"]["InvocationID"]
                && process_ticks(pid)? == ticks,
            "frozen Bank guard or process changed"
        );
        let mut physical = physical;
        let guard_cpu = self.guard_cpu.parse::<u64>()?;
        let guard_cores = BTreeSet::from([guard_cpu, guard_cpu + 64]);
        replay296::verify_cpu_group(self.guard_cpu, &guard_cores)?;
        physical.extend(guard_cores);
        Ok(Active {
            route: self,
            owner: AuxiliaryOwner {
                launch,
                owner,
                memory,
                ticks,
            },
            physical,
            guard,
        })
    }
}

/// Each probe floor already contains the incumbent roster's protected growth at admission.
/// Apply that floor to the probe's future demand without adding the same peer growth twice.
pub(super) fn protected_space(base: u64, banks: &[Active<'_>], allocation: &Value) -> Result<u64> {
    let mut floor = 0u64;
    let mut pending = 0u64;
    for bank in banks {
        floor = floor.max(num(&bank.guard, "minimum_free_bytes")?);
        let tree = &allocation["roots"][bank.route.epoch.to_string()];
        ensure!(
            text(tree, "root")? == bank.route.root().to_str().context("probe root")?
                && num(tree, "guard_cap_bytes")? == bank.route.cap,
            "unexpected frozen Bank allocation"
        );
        pending = capacity::add(
            pending,
            capacity::add(num(tree, "remaining_upper_bound_bytes")?, EVIDENCE)?,
        )?;
    }
    Ok(base.max(capacity::add(floor, pending)?))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn following_266_bank_pins_its_actual_actor_and_new_bootstrap() {
        let route = ROUTES.iter().find(|r| r.unit ==
            "horizon-qualify-266-115139016-frozen-bank-dec10-v1.service").unwrap();
        let image = include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_bank/actor.py");
        assert_eq!(route.actor.1, digest(image));
        assert_eq!(route.slot, 115_133_733);
        assert_eq!(route.cpu, "56-59");
        assert_eq!(route.guard_cpu, "62");
        let actor = Bound::new(route.state().join(route.actor.0), route.actor.1);
        let scope = json!({"unit":route.unit,"root":route.root(),"reference":{"slot":route.slot},
            "worker_sha256":route.worker,"publication_authorized":false,"replay_authorized":false,
            "actor":actor,"probe":Bound::new(PROBE,PROBE_SHA),"guard":Bound::new(GUARD,GUARD_SHA)});
        let admission = json!({"publication_authorized":false,"fit":{"cpu_mask":route.cpu,
            "guard_cpu":62,"worker_ram":144u64<<30,"guard_ram":GUARD_MEMORY,"whole_tree_cap":route.cap}});
        route.validate_scope(&scope, &admission, &actor).unwrap();
        for prior in ROUTES.iter().filter(|r| r.unit != route.unit) {
            assert!(prior.validate_scope(&scope, &admission, &actor).is_err());
        }
        let mut wrong=scope.clone();wrong["reference"]["slot"]=json!(115_127_248);
        assert!(route.validate_scope(&wrong,&admission,&actor).is_err());
        let wrong_actor=Bound::new(route.state().join("probe.py"), "70066560943fac8ab5ab0898f12c57d6e8790d88680a66e66e1770b4fefbf916");
        assert!(route.validate_scope(&scope,&admission,&wrong_actor).is_err());
    }

    #[test]
    fn following_264_bank_pins_its_actual_actor_and_new_bootstrap() {
        let route = ROUTES.iter().find(|r| r.unit ==
            "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service").unwrap();
        let image = include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_bank/actor.py");
        assert_eq!(route.actor.1, digest(image));
        assert_eq!(route.slot, 114_128_536);
        assert_eq!(route.cpu, "42-45");
        assert_eq!(route.guard_cpu, "46");
        let actor = Bound::new(route.state().join(route.actor.0), route.actor.1);
        let scope = json!({"unit":route.unit,"root":route.root(),"reference":{"slot":route.slot},
            "worker_sha256":route.worker,"publication_authorized":false,"replay_authorized":false,
            "actor":actor,"probe":Bound::new(PROBE,PROBE_SHA),"guard":Bound::new(GUARD,GUARD_SHA)});
        let admission = json!({"publication_authorized":false,"fit":{"cpu_mask":route.cpu,
            "guard_cpu":46,"worker_ram":144u64<<30,"guard_ram":GUARD_MEMORY,"whole_tree_cap":route.cap}});
        route.validate_scope(&scope, &admission, &actor).unwrap();
        for prior in ROUTES.iter().filter(|r| r.unit != route.unit) {
            assert!(prior.validate_scope(&scope, &admission, &actor).is_err());
        }
        let mut wrong=scope.clone();wrong["reference"]["slot"]=json!(114_121_424);
        assert!(route.validate_scope(&wrong,&admission,&actor).is_err());
        let wrong_actor=Bound::new(route.state().join("probe.py"), "bd86f65868eb990d016a2336d35115a70f4b194f398455916ba0ecf28fdbc37a");
        assert!(route.validate_scope(&scope,&admission,&wrong_actor).is_err());
    }

    #[test]
    #[ignore = "requires the sealed 230 Bank scope and native admission"]
    fn registered_230_bank_matches_the_measured_99657573_scope() {
        let route = ROUTES.iter().find(|r| {
            r.unit == "horizon-qualify-230-99665644-stock-frozen-bank-dec10-v1.service"
        }).unwrap();
        let actor = Bound::new(route.state().join(route.actor.0), route.actor.1);
        actor.artifact().unwrap();
        let scope = Bound::new(route.state().join("scope.json"),
            "c823c7a387f63567157eae5da87aedd7883659549ed82697d0c72f80fc5d5da9").sealed().unwrap();
        let admission = Bound::new(route.state().join("admission.json"),
            "81e47c59bc5710efb3fb27d58d97f550080471124ed44dbe9b139cc25f69dcf1").sealed().unwrap();
        route.validate_scope(&scope, &admission, &actor).unwrap();
        assert_eq!(route.epoch, 230);
        assert_eq!(route.siblings, "32-37,96-101");
        assert_eq!(route.guard, "horizon-qualify-230-99665644-stock-frozen-bank-dec10-v1-guard");
        for other in ROUTES.iter().filter(|r| r.unit != route.unit) {
            assert!(other.validate_scope(&scope, &admission, &actor).is_err());
        }
        let mut wrong = scope.clone();
        wrong["reference"]["slot"] = json!(99_665_644);
        assert!(route.validate_scope(&wrong, &admission, &actor).is_err());
        let mut wrong = admission;
        wrong["fit"]["guard_cpu"] = json!(39);
        assert!(route.validate_scope(&scope, &wrong, &actor).is_err());
    }
    #[test]
    fn recovered_212_bank_binds_exact_new_parent_and_bootstrap() {
        let route = ROUTES.iter().find(|r| r.epoch == 212).unwrap();
        let image = include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91642648_bank/actor.py");
        assert_eq!(route.actor.1, digest(image));
        assert_eq!(route.slot, 91_635_541);
        assert_eq!(route.cpu, "40-43");
        assert_eq!(route.siblings, "40-43,104-107");
        assert_eq!(route.guard_cpu, "44");
        let actor = Bound::new(route.state().join(route.actor.0), route.actor.1);
        let scope = json!({"unit":route.unit,"root":route.root(),"reference":{"slot":route.slot},
            "worker_sha256":route.worker,"publication_authorized":false,"replay_authorized":false,
            "actor":actor,"probe":Bound::new(PROBE,PROBE_SHA),"guard":Bound::new(GUARD,GUARD_SHA)});
        let admission = json!({"publication_authorized":false,"fit":{"cpu_mask":route.cpu,
            "guard_cpu":44,"worker_ram":144u64<<30,"guard_ram":GUARD_MEMORY,"whole_tree_cap":route.cap}});
        route.validate_scope(&scope, &admission, &actor).unwrap();
        for prior in ROUTES.iter().filter(|r| r.epoch != 212) {
            assert!(prior.validate_scope(&scope, &admission, &actor).is_err());
        }
        for field in ["reference", "actor", "worker_sha256"] {
            let mut wrong = scope.clone();
            wrong[field] = Value::Null;
            assert!(route.validate_scope(&wrong, &admission, &actor).is_err(), "{field}");
        }
        let mut wrong = scope.clone();
        wrong["reference"]["slot"] = json!(91_642_648);
        assert!(route.validate_scope(&wrong, &admission, &actor).is_err());
        let mut wrong = admission;
        wrong["fit"]["whole_tree_cap"] = json!(96u64 << 30);
        assert!(route.validate_scope(&scope, &wrong, &actor).is_err());
    }

    #[test]
    fn frozen_bank_has_exact_scope_and_envelope() {
        for r in ROUTES {
            let actor = Bound::new(r.state().join(r.actor.0), r.actor.1);
            let scope = json!({"unit":r.unit,"root":r.root(),"reference":{"slot":r.slot},"worker_sha256":r.worker,
                "publication_authorized":false,"replay_authorized":false,"actor":actor,
                "probe":Bound::new(PROBE,PROBE_SHA),"guard":Bound::new(GUARD,GUARD_SHA)});
            let admit = json!({"publication_authorized":false,"fit":{"cpu_mask":r.cpu,"guard_cpu":r.guard_cpu.parse::<u64>().unwrap(),"worker_ram":144u64<<30,"guard_ram":GUARD_MEMORY,"whole_tree_cap":r.cap}});
            r.validate_scope(&scope, &admit, &actor).unwrap();
            for field in [
                "actor",
                "probe",
                "guard",
                "unit",
                "root",
                "reference",
                "worker_sha256",
                "publication_authorized",
                "replay_authorized",
            ] {
                let mut other = scope.clone();
                other[field] = Value::Null;
                assert!(r.validate_scope(&other, &admit, &actor).is_err());
            }
            for f in [
                "cpu_mask",
                "guard_cpu",
                "worker_ram",
                "guard_ram",
                "whole_tree_cap",
            ] {
                let mut other = admit.clone();
                other["fit"][f] = Value::Null;
                assert!(r.validate_scope(&scope, &other, &actor).is_err());
            }
            assert!(guard_service(&format!("{}.service", r.guard)));
            assert!(!guard_service(r.unit));
        }
    }
}
