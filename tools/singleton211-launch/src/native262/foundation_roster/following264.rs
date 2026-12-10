//! Account for the bounded, receipt-triggered successor prerequisite binder.
use super::*;
pub(super) const UNIT: &str = "foundation-264-114135306-following-handoff-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon264-114135306-following-handoff-dec10-v1";
const ARTIFACT: &str = "d0f19bb137a0537c84ee184e5d5e79a0ab3306921e94c9e9beb0a82e044f670b";
const SOURCE: &[u8] =
    include_bytes!("../../../../horizon257-source-profile/src/bin/epoch264_114135306_handoff.rs");
const MEMORY: u64 = 128 << 20;
fn validate(
    owner: &Value,
    argv: &[u8],
    actor: &Bound,
    plan_ref: &Bound,
    plan: &Value,
) -> Result<()> {
    ensure!(
        owner["Id"] == UNIT
            && owner["AllowedCPUs"] == "47"
            && owner["MemoryMax"] == MEMORY.to_string()
            && owner["MemorySwapMax"] == "0"
            && plan["actor"] == json!(actor)
            && plan["compiled_source_sha256"] == digest(SOURCE)
            && plan["replay_admitted"] == false
            && plan["publication_authorized"] == false,
        "following epoch 264 binder envelope or source changed"
    );
    ensure!(
        argv == format!("{}\0{}\0", actor.path.display(), plan_ref.sha256).as_bytes(),
        "following epoch 264 binder command changed"
    );
    Ok(())
}
pub(super) fn active(n: &mut Native) -> Result<(AuxiliaryOwner, BTreeSet<u64>, u64)> {
    let actor = Bound::new(Path::new(STATE).join("handoff"), ARTIFACT);
    actor.artifact()?;
    let plan_path = Path::new(STATE).join("plan.json");
    let plan_ref = Bound::new(&plan_path, hash(&plan_path)?);
    let plan = plan_ref.sealed()?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let limits = n.show_fields(UNIT, "Type,RuntimeMaxUSec")?;
    ensure!(
        limits["Type"] == "exec" && limits["RuntimeMaxUSec"] == "1min",
        "following binder must be bounded"
    );
    let memory = live::finite_owner(&owner, UNIT, text(&owner, "InvocationID")?, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        metadata_identity(&fs::metadata(proc.join("exe"))?)
            == metadata_identity(&fs::metadata(&actor.path)?),
        "following binder executable"
    );
    validate(
        &owner,
        &fs::read(proc.join("cmdline"))?,
        &actor,
        &plan_ref,
        &plan,
    )?;
    let physical = units::parse_cpu_list("47,111")?;
    replay296::verify_cpu_group("47", &physical)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "following binder process changed"
    );
    Ok((
        AuxiliaryOwner {
            launch: plan_ref,
            owner,
            memory,
            ticks,
        },
        physical,
        64 << 20,
    ))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn following_binder_rejects_foreign_owner_source_and_command() {
        let actor = Bound::new(Path::new(STATE).join("handoff"), ARTIFACT);
        let plan_ref = Bound::new(Path::new(STATE).join("plan.json"), "f".repeat(64));
        let owner = json!({"Id":UNIT,"AllowedCPUs":"47","MemoryMax":MEMORY.to_string(),"MemorySwapMax":"0"});
        let plan = json!({"actor":actor,"compiled_source_sha256":digest(SOURCE),"replay_admitted":false,"publication_authorized":false});
        let argv = format!("{}\0{}\0", actor.path.display(), plan_ref.sha256);
        validate(&owner, argv.as_bytes(), &actor, &plan_ref, &plan).unwrap();
        for (k, v) in [
            ("Id", "foreign.service"),
            ("AllowedCPUs", "21"),
            ("MemoryMax", "1073741824"),
            ("MemorySwapMax", "1"),
        ] {
            let mut wrong = owner.clone();
            wrong[k] = json!(v);
            assert!(validate(&wrong, argv.as_bytes(), &actor, &plan_ref, &plan).is_err());
        }
        let mut wrong = plan;
        wrong["compiled_source_sha256"] = json!("changed");
        assert!(validate(&owner, argv.as_bytes(), &actor, &plan_ref, &wrong).is_err());
        assert!(validate(&owner, b"foreign\0", &actor, &plan_ref, &wrong).is_err());
    }
}
