//! The bounded coordinator is a real resource owner while it admits a Bank probe.
use super::*;

pub(super) const UNIT: &str = "foundation-230-99657573-bank-handoff-v3.service";
const STATE: &str = "/var/lib/jetstreamer/horizon230-99657573-stock-frozen-bank-dec10-v3";
const ACTOR: &[u8] = include_bytes!(
    "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99657573_bank_handoff.py"
);
const MEMORY: u64 = 512 << 20;
const EVIDENCE: u64 = 16 << 20;

fn validate(owner: &Value, raw: &[u8], actor: &Bound, source: &Value) -> Result<()> {
    ensure!(
        owner["Id"] == UNIT
            && owner["AllowedCPUs"] == "39"
            && owner["MemoryMax"] == MEMORY.to_string()
            && owner["MemorySwapMax"] == "0"
            && source["handoff_sha256"] == actor.sha256
            && source["replay_authorized"] == false,
        "foreign Bank handoff envelope or source"
    );
    ensure!(
        raw == format!("/usr/bin/python3\0-IB\0{}\0", actor.path.display()).as_bytes(),
        "foreign Bank handoff command"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<(AuxiliaryOwner, BTreeSet<u64>, u64)> {
    let state = Path::new(STATE);
    let actor = Bound::new(state.join("handoff.py"), digest(ACTOR));
    trusted_parents(&actor.path)?;
    actor.artifact()?;
    let source_path = state.join("operator-source.json");
    trusted_parents(&source_path)?;
    let source_ref = Bound::new(&source_path, hash(&source_path)?);
    let source = source_ref.sealed()?;
    for (name, field) in [
        ("prepare-230.py", "prepare_sha256"),
        ("probe-230.py", "actor_sha256"),
    ] {
        Bound::new(state.join(name), text(&source, field)?).artifact()?;
    }
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let limits = n.show_fields(UNIT, "Type,RuntimeMaxUSec")?;
    ensure!(
        limits["Type"] == "exec" && limits["RuntimeMaxUSec"] == "22min",
        "Bank handoff must be a bounded active exec service"
    );
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        metadata_identity(&fs::metadata(proc.join("exe"))?)
            == metadata_identity(&fs::metadata("/usr/bin/python3")?),
        "foreign Bank handoff executable"
    );
    validate(&owner, &fs::read(proc.join("cmdline"))?, &actor, &source)?;
    let physical = units::parse_cpu_list("39,103")?;
    replay296::verify_cpu_group("39", &physical)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "Bank handoff invocation changed"
    );
    Ok((
        AuxiliaryOwner {
            launch: source_ref,
            owner,
            memory,
            ticks,
        },
        physical,
        EVIDENCE,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_the_exact_bounded_handoff_is_recognized() {
        let actor = Bound::new(Path::new(STATE).join("handoff.py"), digest(ACTOR));
        let owner = json!({"Id":UNIT,"AllowedCPUs":"39","MemoryMax":MEMORY.to_string(),"MemorySwapMax":"0"});
        let source = json!({"handoff_sha256":actor.sha256,"replay_authorized":false});
        let args = format!("/usr/bin/python3\0-IB\0{}\0", actor.path.display());
        validate(&owner, args.as_bytes(), &actor, &source).unwrap();
        for (field, wrong) in [
            ("Id", "foundation-foreign.service"),
            ("AllowedCPUs", "38"),
            ("MemoryMax", "1073741824"),
            ("MemorySwapMax", "1"),
        ] {
            let mut changed = owner.clone();
            changed[field] = json!(wrong);
            assert!(validate(&changed, args.as_bytes(), &actor, &source).is_err());
        }
        for field in ["handoff_sha256", "replay_authorized"] {
            let mut changed = source.clone();
            changed[field] = json!("changed");
            assert!(validate(&owner, args.as_bytes(), &actor, &changed).is_err());
        }
        assert!(validate(&owner, b"/usr/bin/python3\0foreign\0", &actor, &source).is_err());
    }
}
