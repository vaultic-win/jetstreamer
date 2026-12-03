//! Book the independent epoch 229 overlap verifier while cadence runs.
use super::*;

pub(super) const UNIT: &str = "foundation-229-98978468-private-overlap-v1.service";
pub(super) const CPUS: &str = "4-5";
pub(super) const EXCLUSIVE: &str = "4-5,68-69";
const MEMORY: u64 = 12 << 30;
pub(super) const DISK: u64 = 64 << 20;
const STATE: &str = "/var/lib/jetstreamer/horizon229-98978468-overlap-production-v1";
const FULL_POH: &str =
    "/var/lib/jetstreamer/horizon229-98978468-private-verification-v1/full-poh.json";
const TERMINAL: &str =
    "/var/lib/jetstreamer/horizon229-98978468-retained-production-v1/terminal.json";
const PRODUCER_INVOCATION: &str = "623d48d41c2048a48062020ae428c3b4";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-retained-v1/output/epoch-229-98939267-98978468.jet";
const BLOCKHASH: &str = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ";
const IMAGE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98978468-overlap-build-v1/output/horizon266-overlap-compare",
    "7b6608f98fd4bd7bf04687630cfb35a9747d878868459cc6943ab82d1ee23785",
);

fn check_full_proof(full: &Value, closed: &Value, terminal: &Bound) -> Result<()> {
    ensure!(
        full["schema"] == "foundation-epoch229-98978468-private-full-poh-v1"
            && full["epoch"] == 229
            && full["positions"] == 39_202
            && full["terminal_blockhash"] == BLOCKHASH
            && full["publication_authorized"] == false
            && full["ready"]["terminal"] == json!(terminal)
            && full["ready"]["archive"] == closed["private_output"]
            && full["ready"]["replay_invocation"] == PRODUCER_INVOCATION
            && closed["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && closed["epoch"] == 229
            && closed["invocation_id"] == PRODUCER_INVOCATION
            && closed["exit_status"] == 0
            && closed["terminal_checkpoint_verified"] == true
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false
            && closed["protective_stop"].is_null()
            && closed["private_output"]["path"] == ARCHIVE,
        "epoch 229 overlap lacks its verified producer terminal and full PoH proof"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let root = Path::new(STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 229 overlap admission"
    );
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let terminal = binding(&admitted["terminal"])?;
    let full = binding(&admitted["full_poh"])?;
    ensure!(
        image == Bound::new(IMAGE.0, IMAGE.1)
            && terminal.path == Path::new(TERMINAL)
            && full.path == Path::new(FULL_POH),
        "foreign epoch 229 overlap executable, terminal, or full PoH proof"
    );
    check_full_proof(&full.sealed()?, &terminal.sealed()?, &terminal)?;
    let roster = binding(&admitted["roster"])?.sealed()?;
    let fit = &roster["capacity"];
    ensure!(
        registration["schema"] == "foundation-epoch229-98978468-overlap-launch-v1"
            && registration["publication_authorized"] == false
            && admitted["schema"] == "foundation-epoch229-98978468-overlap-admission-v1"
            && admitted["unit"] == UNIT
            && admitted["memory_bytes"] == MEMORY
            && admitted["disk_bytes"] == DISK
            && admitted["publication_authorized"] == false
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && fit["fits"] == true
            && num(fit, "disk_margin_bytes")? >= DISK
            && num(fit, "host_total_memory_bytes")?
                >= capacity::add(num(fit, "required_hard_memory_bytes")?, MEMORY)?
            && num(fit, "available_memory_bytes")?
                >= capacity::add(num(fit, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 229 overlap lacks its resource admission"
    );
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let argv = [
        IMAGE.0,
        "compare-229-98978468-retained-overlap",
        terminal.sha256.as_str(),
    ]
    .into_iter()
    .flat_map(|arg| arg.bytes().chain([0]))
    .collect::<Vec<_>>();
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == registration["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "epoch 229 overlap process identity or booking changed"
    );
    image.artifact()?;
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn full_poh_must_bind_the_whole_successor_archive_and_clean_close() {
        let terminal = Bound::new(TERMINAL, "a".repeat(64));
        let archive = json!({"path": ARCHIVE, "sha256": "b".repeat(64)});
        let mut closed = json!({
            "schema":"foundation-epoch229-hourly-demotion-terminal-v1", "epoch":229,
            "invocation_id":PRODUCER_INVOCATION,"exit_status":0,"terminal_checkpoint_verified":true,
            "guard_drained":true,"publication_authorized":false,"protective_stop":null,"private_output":archive
        });
        let mut full = json!({
            "schema":"foundation-epoch229-98978468-private-full-poh-v1", "epoch":229,
            "positions":39_202,"terminal_blockhash":BLOCKHASH,"publication_authorized":false,
            "ready":{"terminal":terminal,"archive":archive,"replay_invocation":PRODUCER_INVOCATION}
        });
        assert!(check_full_proof(&full, &closed, &terminal).is_ok());
        full["positions"] = json!(31_530);
        assert!(check_full_proof(&full, &closed, &terminal).is_err());
        full["positions"] = json!(39_202);
        closed["guard_drained"] = json!(false);
        assert!(check_full_proof(&full, &closed, &terminal).is_err());
    }
}
