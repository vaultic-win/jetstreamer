//! Exact two-stage owner accounting for a strict-only continuation; failed original stays retained.
use super::*;
pub(super) const UNIT: &str = "foundation-212-91656907-strict-overlap-recovery-v1.service";
pub(super) const COLLECT: &str =
    "foundation-212-91656907-strict-overlap-recovery-collect-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1";
// Qualified by actual seven-test actor build 231c9be9 and physical compiler drain.
const ACTOR_SHA: &str = "16e53169fb13ef3ef64494e50877db3672442b55521100421e34cd6c1e5577d1";
const SOURCE: &[u8] =
    include_bytes!("../../../../horizon257-source-profile/src/bin/epoch212_strict_recovery.rs");
const POLICY: &[u8] =
    include_bytes!("../../../../horizon257-source-profile/src/strict212_recovery_policy.rs");
const POH: &str = "b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a";
const FAILURE: &str = "a47d7d4259bcc52de646450edd28e6c624207026d92f7ab6a9335f624b3855fa";
const OLD_IID: &str = "f7bd253c5e7c4c10a9a4a678efd3ffcd";
fn sealed(path: PathBuf) -> Result<(Bound, Value)> {
    trusted_parents(&path)?;
    let binding = Bound::new(&path, hash(&path)?);
    let document = binding.sealed()?;
    Ok((binding, document))
}

pub(super) fn matches(unit: &str) -> bool {
    unit == UNIT || unit == COLLECT
}
fn validate(
    owner: &Value,
    raw: &[u8],
    actor: &Bound,
    pr: &Bound,
    p: &Value,
    unit: &str,
    admission: Option<&Bound>,
) -> Result<()> {
    ensure!(matches(unit), "unknown recovery unit");
    let collect = unit == COLLECT;
    let memory: u64 = if collect { 1 << 30 } else { 5 << 30 };
    let cpu = if collect { "45" } else { "40-41" };
    ensure!(
        owner["Id"] == unit
            && owner["AllowedCPUs"] == cpu
            && owner["MemoryMax"] == memory.to_string()
            && owner["MemorySwapMax"] == "0"
            && p["schema"] == "foundation-epoch212-strict-overlap-recovery-plan-v1"
            && p["actor"] == json!(actor)
            && p["source_sha256"] == digest(SOURCE)
            && p["policy_sha256"] == digest(POLICY)
            && p["publication_authorized"] == false
            && p["replay_authorized"] == false
            && p["full_poh"]["sha256"] == POH
            && p["failure"]["sha256"] == FAILURE
            && p["memory_bytes"] == (5u64 << 30)
            && p["evidence_bytes"] == (64u64 << 20)
            && p["comparison_timeout_seconds"] == 1800
            && p["collection_memory_bytes"] == (1u64 << 30)
            && p["collection_evidence_bytes"] == (4u64 << 20),
        "recovery envelope/source"
    );
    let expected = if collect {
        format!("{}\0collect\0{}\0", actor.path.display(), pr.sha256)
    } else {
        format!(
            "{}\0run\0{}\0{}\0",
            actor.path.display(),
            pr.sha256,
            admission.context("admission")?.sha256
        )
    };
    ensure!(raw == expected.as_bytes(), "recovery argv");
    Ok(())
}
pub(super) fn active(n: &mut Native, unit: &str) -> Result<(AuxiliaryOwner, BTreeSet<u64>, u64)> {
    ensure!(hex(ACTOR_SHA, 64), "recovery actor has not been qualified");
    let collect = unit == COLLECT;
    let actor = Bound::new(Path::new(STATE).join("recover"), ACTOR_SHA);
    actor.artifact()?;
    let (pr, p) = sealed(Path::new(STATE).join("plan.json"))?;
    let owner = n.show_fields(unit, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let (memory, evidence, cpu, siblings, duration) = if collect {
        (1 << 30, 4 << 20, "45", "45,109", "2min")
    } else {
        (5 << 30, 64 << 20, "40-41", "40-41,104-105", "33min")
    };
    ensure!(iid != OLD_IID, "original failed IID cannot own recovery");
    let resource = live::finite_owner(&owner, unit, iid, memory)?;
    let limits = n.show_fields(
        unit,
        "Type,RuntimeMaxUSec,KillMode,Restart,PrivateNetwork,NoNewPrivileges,LimitFSIZE,TasksMax",
    )?;
    ensure!(
        limits["Type"] == "exec"
            && limits["RuntimeMaxUSec"] == duration
            && limits["KillMode"] == "control-group"
            && limits["Restart"] == "no"
            && limits["PrivateNetwork"] == "yes"
            && limits["NoNewPrivileges"] == "yes"
            && limits["LimitFSIZE"] == "8388608"
            && limits["TasksMax"] == "128",
        "recovery lifecycle"
    );
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        metadata_identity(&fs::metadata(proc.join("exe"))?)
            == metadata_identity(&fs::metadata(&actor.path)?),
        "recovery executable"
    );
    let (ar, a) = sealed(Path::new(STATE).join("admission.json"))?;
    ensure!(
        a["schema"] == "foundation-epoch212-strict-overlap-recovery-admission-v1"
            && a["plan"] == json!(pr)
            && a["actor"] == json!(actor)
            && a["full_poh"] == p["full_poh"]
            && a["failure"] == p["failure"]
            && a["terminal"] == p["terminal"]
            && a["fit"]["memory_bytes"] == (5u64 << 30)
            && a["fit"]["evidence_bytes"] == (64u64 << 20)
            && a["fit"]["cpus"] == json!([40, 41])
            && a["fit"]["siblings"] == json!([104, 105])
            && a["fit"]["collection_memory_bytes"] == (1u64 << 30)
            && a["fit"]["collection_evidence_bytes"] == (4u64 << 20)
            && a["fit"]["collection_cpus"] == json!([45])
            && a["fit"]["collection_siblings"] == json!([109])
            && a["publication_authorized"] == false,
        "recovery admission binding"
    );
    validate(
        &owner,
        &fs::read(proc.join("cmdline"))?,
        &actor,
        &pr,
        &p,
        unit,
        Some(&ar),
    )?;
    ensure!(
        a["boot_id"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim(),
        "foreign recovery boot"
    );
    let proof = if collect {
        let (cr, c) = sealed(Path::new(STATE).join("completion.json"))?;
        let (lr, l) = sealed(Path::new(STATE).join("launch.json"))?;
        ensure!(
            c["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
                && c["recovery_launch"] == json!(lr)
                && c["full_poh_invocation"] == OLD_IID
                && c["original_unit_succeeded"] == false
                && c["overlap_invocation"] == l["owner"]["InvocationID"]
                && l["owner"]["Id"] == UNIT
                && l["plan"] == json!(pr)
                && l["admission"] == json!(ar)
                && l["boot_id"] == a["boot_id"]
                && c["full_poh_verified"] == true
                && c["strict_overlap_verified"] == true
                && c["publication_authorized"] == false,
            "recovery completion scope"
        );
        cr
    } else {
        ar
    };
    let physical = units::parse_cpu_list(siblings)?;
    replay296::verify_cpu_group(cpu, &physical)?;
    ensure!(process_ticks(pid)? == ticks, "recovery owner changed");
    Ok((
        AuxiliaryOwner {
            launch: proof,
            owner,
            memory: resource,
            ticks,
        },
        physical,
        evidence,
    ))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn strict_recovery_pins_source_limits_and_distinct_operation() {
        let actor = Bound::new(Path::new(STATE).join("recover"), "a".repeat(64));
        let pr = Bound::new(Path::new(STATE).join("plan.json"), "b".repeat(64));
        let ar = Bound::new(Path::new(STATE).join("admission.json"), "c".repeat(64));
        let p = json!({"schema":"foundation-epoch212-strict-overlap-recovery-plan-v1","actor":actor,"source_sha256":digest(SOURCE),"policy_sha256":digest(POLICY),"publication_authorized":false,"replay_authorized":false,"full_poh":{"sha256":POH},"failure":{"sha256":FAILURE},"memory_bytes":5u64<<30,"evidence_bytes":64u64<<20,"comparison_timeout_seconds":1800,"collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20});
        let o = json!({"Id":UNIT,"AllowedCPUs":"40-41","MemoryMax":(5u64<<30).to_string(),"MemorySwapMax":"0"});
        let raw = format!(
            "{}\0run\0{}\0{}\0",
            actor.path.display(),
            pr.sha256,
            ar.sha256
        );
        validate(&o, raw.as_bytes(), &actor, &pr, &p, UNIT, Some(&ar)).unwrap();
        for (k, v) in [
            ("AllowedCPUs", json!("40-43")),
            ("MemoryMax", json!("1073741824")),
            ("MemorySwapMax", json!("1")),
            ("Id", json!(COLLECT)),
        ] {
            let mut b = o.clone();
            b[k] = v;
            assert!(
                validate(&b, raw.as_bytes(), &actor, &pr, &p, UNIT, Some(&ar)).is_err(),
                "{k}"
            );
        }
        for (k, v) in [
            ("source_sha256", json!("changed")),
            ("full_poh", Value::Null),
            ("failure", Value::Null),
            ("comparison_timeout_seconds", json!(900)),
            ("replay_authorized", json!(true)),
        ] {
            let mut b = p.clone();
            b[k] = v;
            assert!(
                validate(&o, raw.as_bytes(), &actor, &pr, &b, UNIT, Some(&ar)).is_err(),
                "{k}"
            );
        }
        assert!(validate(&o, b"foreign\0", &actor, &pr, &p, UNIT, Some(&ar)).is_err());
    }
}
