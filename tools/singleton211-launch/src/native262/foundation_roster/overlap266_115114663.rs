//! Account for the long retained epoch 266 comparison on the standing roster.
use super::*;

pub(super) const UNIT: &str = "qa-foundation-266-115114663-private-overlap-v1.service";
pub(super) const CPUS: &str = "32-35";
pub(super) const EXCLUSIVE: &str = "32-35,96-99";
pub(super) const DISK: u64 = 64 << 20;
const MEMORY: u64 = 24 << 30;
const RUNTIME_SECONDS: u64 = 3600;
const STATE: &str = "/var/lib/jetstreamer/horizon266-through-115114663-full-poh-v1";
const PLAN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-115114663-post-exit-verification-preparation-v1/verify-segment-plan.json",
    "a294cd9b97b1eed258fda5b86c74c5a7cf838404aaf7b21a63ebbbf5638669fa",
);
const BUILD_DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98977566-private-overlap-build-v1/verified-drain.json",
    "f0025d76d64ea43cf51b674764e400ccd7834afc33e6b7d90fef8095305d38bc",
);
const PRODUCER: &str =
    "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service";
const WATCHER: &str = "epoch266-window-115114663-retained-terminal-v1.service";
const GUARD: &str = "horizon-266-window-115114663-retained-protective-v1.service";
const TIMER: &str = "horizon-266-window-115114663-retained-protective-v1.timer";
const VERIFIER: &str = "foundation-266-through-115114663-full-poh-v1.service";
const TERMINAL: &str =
    "/var/lib/jetstreamer/horizon266-window-115063170-115114663-retained-runtime-v1/terminal.json";
const NATIVE_TERMINAL: &str = "/var/lib/jetstreamer/horizon266-window-115114663-retained-terminal-v1/evidence/terminal-evidence.json";
const INVOCATION: &str = "0bd03d9550244a2db1b4801976405983";
const COMMAND: &str = "compare-266-115114663-retained-overlap";
const PYTHON: &str = "/usr/bin/python3";
const FIRST: u64 = 115_063_170;
const LAST: u64 = 115_114_663;
const BLOCKS: u64 = 45_400;

fn member(root: &Path, filename: &str, value: &Value) -> Result<Bound> {
    let reference = binding(value)?;
    ensure!(
        reference.path == root.join(filename),
        "foreign epoch 266 {filename}"
    );
    Ok(reference)
}

fn suffix_226_closed(census: &Value, fleet: Option<&Value>) -> bool {
    let capacity = &census["capacity"];
    if capacity["protected_226_suffix_state"] == "verified-closed" {
        return true;
    }
    if capacity["protected_226_suffix_state"] != "outside-quote"
        || capacity["pending_suffix226_disk_bytes"] != 0
        || capacity["pending_suffix226_memory_bytes"] != 0
        || [
            "active_delivery_226_claim",
            "active_suffix_226_registration",
            "active_assembly_226_registration",
            "active_verification_226_launch",
            "active_holding_226_launch",
        ]
        .into_iter()
        .any(|key| census.get(key) != Some(&Value::Null))
    {
        return false;
    }
    fleet.is_some_and(suffix226::ready_pair_in_fleet)
}

fn validate_booking(book: &Value, census: &Value, fleet: Option<&Value>) -> Result<()> {
    let fit = &book["fit"];
    let cap = &census["capacity"];
    ensure!(
        book["phase"] == "overlap"
            && book["publication_authorized"] == false
            && fit["cpus"] == json!([32, 33, 34, 35])
            && fit["memory_bytes"] == MEMORY
            && fit["evidence_bytes"] == DISK
            && fit["runtime_seconds"] == RUNTIME_SECONDS
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && cap["fits"] == true
            && suffix_226_closed(census, fleet)
            && num(cap, "disk_margin_bytes")? >= DISK
            && num(cap, "host_total_memory_bytes")?
                >= capacity::add(num(cap, "required_hard_memory_bytes")?, MEMORY)?
            && num(cap, "available_memory_bytes")?
                >= capacity::add(num(cap, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 266 retained comparison lacks its exact resource booking"
    );
    for unit in [PRODUCER, WATCHER, GUARD, VERIFIER, UNIT] {
        ensure!(
            census["owners"][unit].is_null() && fit["owners"][unit].is_null(),
            "epoch 266 overlap was admitted while {unit} was live"
        );
    }
    for key in ["disk", "hard_ram", "live_ram"] {
        ensure!(
            fit["margins"][key].as_u64().is_some(),
            "epoch 266 overlap protected {key} margin is missing or negative"
        );
    }
    Ok(())
}

fn validate_poh(closure: &Value, receipt: &Value, launch: &Value) -> Result<()> {
    ensure!(
        receipt["schema"] == "foundation-epoch266-115114663-full-poh-v1"
            && receipt["unit"] == VERIFIER
            && receipt["invocation_id"] == launch["owner"]["InvocationID"]
            && hex(text(&launch["owner"], "InvocationID")?, 32)
            && launch["owner"]["Id"] == VERIFIER
            && launch["publication_authorized"] == false
            && receipt["producer_invocation"] == INVOCATION
            && receipt["first_slot"] == FIRST
            && receipt["last_slot"] == LAST
            && receipt["positions"] == LAST - FIRST + 1
            && receipt["poh_blocks"] == BLOCKS
            && receipt["archive"] == closure["archive"]
            && receipt["native_terminal"] == closure["native_terminal"]
            && receipt["publication_authorized"] == false,
        "epoch 266 overlap does not bind the complete drained full-PoH proof"
    );
    Ok(())
}

fn artifact_identity(artifact: &Value) -> Result<()> {
    let path = Path::new(text(artifact, "path")?);
    let file = identity(path)?;
    let captured = &artifact["identity"];
    let nanos =
        |seconds: i64, fraction: i64| seconds.checked_mul(1_000_000_000)?.checked_add(fraction);
    let mtime = nanos(file.6, file.7).context("epoch 266 archive mtime overflow")?;
    let ctime = nanos(file.8, file.9).context("epoch 266 archive ctime overflow")?;
    ensure!(
        file.3 == 1000
            && file.2 > 0
            && captured["device"] == file.0
            && captured["inode"] == file.1
            && captured["bytes"] == file.2
            && captured["mtime_ns"].as_i64() == Some(mtime)
            && captured["ctime_ns"].as_i64() == Some(ctime),
        "epoch 266 comparison input identity changed"
    );
    Ok(())
}

fn closed_poh_inputs(book: &Value) -> Result<(Bound, Bound)> {
    let root = Path::new(STATE);
    let plan_ref = Bound::new(PLAN.0, PLAN.1);
    ensure!(
        book["plan"] == json!(plan_ref),
        "foreign epoch 266 comparison plan"
    );
    let plan = plan_ref.sealed()?;
    let closure = &book["closure"];
    let terminal = binding(&closure["terminal"])?;
    let native = binding(&closure["native_terminal"])?;
    ensure!(
        terminal.path == Path::new(TERMINAL) && native.path == Path::new(NATIVE_TERMINAL),
        "foreign epoch 266 terminal receipts"
    );
    let drained = terminal.sealed()?;
    let evidence = native.sealed()?;
    ensure!(
        drained["schema"] == "foundation-epoch266-private-window-drain-v1"
            && drained["state"] == "local-segment-committed"
            && drained["unit"] == PRODUCER
            && drained["invocation_id"] == INVOCATION
            && drained["launch"] == plan["producer"]
            && drained["guard_drained"] == true
            && drained["native_terminal"] == json!(native)
            && drained["publication_authorized"] == false
            && evidence["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
            && evidence["unit"] == PRODUCER
            && evidence["invocation_id"] == INVOCATION
            && evidence["launch"] == plan["producer"]
            && evidence["pid1_exit"] == drained["pid1_exit"]
            && evidence["producer_drained"] == true
            && evidence["producer_exit_status"] == 0
            && evidence["native_manifest_complete_verified"] == true
            && evidence["first_slot"] == FIRST
            && evidence["last_slot"] == LAST
            && evidence["slot_count"] == LAST - FIRST + 1
            && evidence["terminal_checkpoint"]["accounts_hash"] == plan["terminal_accounts_hash"]
            && evidence["terminal_checkpoint"]["last_blockhash"] == plan["terminal_blockhash"]
            && evidence["archive"] == closure["archive"]
            && evidence["archive"]["path"] == plan["archive"]
            && evidence["segment_manifest"] == closure["manifest"]
            && evidence["publication_authorized"] == false,
        "epoch 266 retained overlap is missing its clean admitted terminal"
    );
    for artifact in [
        &closure["archive"],
        &closure["manifest"],
        &plan["predecessor"],
    ] {
        artifact_identity(artifact)?;
    }
    let prior = &book["prior_poh"];
    let proof = member(root, "receipt.json", &prior["proof"])?;
    let verification = member(root, "verified-drain.json", &prior["drain"])?.sealed()?;
    let launch_ref = member(root, "launch.json", &verification["launch"])?;
    let launch = launch_ref.sealed()?;
    let admission = member(root, "admission.json", &launch["admission"])?.sealed()?;
    let receipt = proof.sealed()?;
    ensure!(
        verification["phase"] == "poh"
            && verification["terminal"] == json!(terminal)
            && verification["result"] == json!(proof)
            && verification["verifier_invocation"] == launch["owner"]["InvocationID"]
            && !text(&verification, "pid1_success_cursor")?.is_empty()
            && verification["publication_authorized"] == false
            && admission["phase"] == "poh"
            && admission["plan"] == book["plan"]
            && admission["closure"] == *closure
            && admission["publication_authorized"] == false
            && receipt["start"] == json!(launch_ref),
        "epoch 266 overlap is missing the selected verifier's PID 1 drain"
    );
    validate_poh(closure, &receipt, &launch)?;
    Ok((terminal, proof))
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let stage = root.join("overlap");
    let path = stage.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let registration = launch.sealed()?;
    let admitted = member(&stage, "admission.json", &registration["admission"])?;
    let book = admitted.sealed()?;
    let census = binding(&book["fit"]["census"])?.sealed()?;
    let fleet = if census["capacity"]["protected_226_suffix_state"] == "outside-quote" {
        Some(binding(&census["fleet"])?.json()?)
    } else {
        None
    };
    validate_booking(&book, &census, fleet.as_ref())?;
    let (terminal, proof) = closed_poh_inputs(&book)?;
    let timer = n.show_fields(TIMER, "ActiveState,InvocationID,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["InvocationID"] == "" && timer["Job"] == "",
        "epoch 266 retained comparison overlaps its guard timer"
    );

    let image = binding(&book["image"]["image"])?;
    let build_ref = Bound::new(BUILD_DRAIN.0, BUILD_DRAIN.1);
    let build = build_ref.sealed()?;
    ensure!(
        book["image"]["verified_drain"] == json!(build_ref)
            && book["image"]["build"] == build["build"]
            && build["artifact"] == json!(image)
            && build["publication_authorized"] == false,
        "foreign epoch 266 comparator build"
    );
    image.artifact()?;
    let actor = binding(&book["actor"])?;
    ensure!(
        actor.path == root.join("dispatch.py")
            || actor.path == root.join("dispatch-worker-result-ready-v3.py"),
        "foreign epoch 266 retained comparison actor"
    );
    actor.artifact()?;

    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},RuntimeMaxUSec,PrivateNetwork,LimitFSIZE"),
    )?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let args = [
        PYTHON,
        "-IB",
        actor.path.to_str().context("epoch 266 verifier path")?,
        "verify",
        "overlap",
        &admitted.sha256,
    ];
    let comparison = [
        image.path.to_str().context("epoch 266 comparator path")?,
        COMMAND,
        &terminal.sha256,
        &proof.sha256,
    ];
    ensure!(
        registration["publication_authorized"] == false
            && registration["process_start_ticks"] == ticks
            && registration["argv"] == json!(comparison)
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
            .into_iter()
            .all(|key| owner[key] == registration["owner"][key] && !owner[key].is_null())
            && owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "1h"
            && owner["PrivateNetwork"] == "yes"
            && text(&owner, "LimitFSIZE")?.parse::<u64>()? == 24 << 20
            && metadata_identity(&fs::metadata(process.join("exe"))?)
                == metadata_identity(&fs::metadata(PYTHON)?)
            && fs::read(process.join("cmdline"))? == (args.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 retained comparator changed process identity or limits"
    );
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
    fn exact_overlap_booking_rejects_short_or_overlapping_placements() {
        let mut book = json!({"phase":"overlap","publication_authorized":false,"fit":{
            "cpus":[32,33,34,35],"memory_bytes":MEMORY,"evidence_bytes":DISK,"runtime_seconds":RUNTIME_SECONDS,
            "margins":{"disk":0,"hard_ram":0,"live_ram":0}, "owners":{}}});
        let mut census = json!({"schema":"foundation-active-capacity-census-v1","publication_authorized":false,
            "admission_issued":false,"owners":{},"capacity":{"fits":true,"protected_226_suffix_state":"verified-closed",
            "disk_margin_bytes":DISK,"host_total_memory_bytes":MEMORY+15,"required_hard_memory_bytes":15,
            "available_memory_bytes":MEMORY+10,"required_remaining_memory_bytes":10}});
        assert!(validate_booking(&book, &census, None).is_ok());
        book["fit"]["runtime_seconds"] = json!(1050);
        assert!(validate_booking(&book, &census, None).is_err());
        book["fit"]["runtime_seconds"] = json!(RUNTIME_SECONDS);
        book["fit"]["memory_bytes"] = json!(16_u64 << 30);
        assert!(validate_booking(&book, &census, None).is_err());
        book["fit"]["memory_bytes"] = json!(MEMORY);
        book["fit"]["cpus"] = json!([32, 33]);
        assert!(validate_booking(&book, &census, None).is_err());
        book["fit"]["cpus"] = json!([32, 33, 34, 35]);
        for unit in [PRODUCER, WATCHER, GUARD, VERIFIER, UNIT] {
            census["owners"][unit] = json!({"systemd":{"Id":unit}});
            assert!(validate_booking(&book, &census, None).is_err());
            census["owners"].as_object_mut().unwrap().remove(unit);
        }
        book["fit"]["margins"]["hard_ram"] = json!(-1);
        assert!(validate_booking(&book, &census, None).is_err());
    }

    #[test]
    fn exact_266_overlap_outside_quote_requires_one_ready_226_pair() {
        let mut census = json!({
            "capacity": {"protected_226_suffix_state":"outside-quote",
                         "pending_suffix226_disk_bytes":0, "pending_suffix226_memory_bytes":0},
            "active_delivery_226_claim":null, "active_suffix_226_registration":null,
            "active_assembly_226_registration":null, "active_verification_226_launch":null,
            "active_holding_226_launch":null,
        });
        let sha = "a".repeat(64);
        let mut fleet = json!({"inventory":{"entries":[{"epoch":226,"state":"ready-pair",
            "archive_length":1,"sidecar_sha256":sha,"archive_metadata_sha256":sha}]}});
        assert!(!suffix_226_closed(&census, None));
        assert!(suffix_226_closed(&census, Some(&fleet)));
        census["capacity"]["pending_suffix226_memory_bytes"] = json!(1);
        assert!(!suffix_226_closed(&census, Some(&fleet)));
        census["capacity"]["pending_suffix226_memory_bytes"] = json!(0);
        fleet["inventory"]["entries"][0]["archive_metadata_sha256"] = json!("wrong");
        assert!(!suffix_226_closed(&census, Some(&fleet)));
        fleet["inventory"]["entries"][0]["archive_metadata_sha256"] = json!(sha);
        let duplicate = fleet["inventory"]["entries"][0].clone();
        fleet["inventory"]["entries"]
            .as_array_mut()
            .unwrap()
            .push(duplicate);
        assert!(!suffix_226_closed(&census, Some(&fleet)));
    }

    #[test]
    fn exact_overlap_poh_rejects_wrong_verifier_or_prefix() {
        let archive = json!({"path":"archive","sha256":"a".repeat(64)});
        let native = json!({"path":"native","sha256":"b".repeat(64)});
        let closure = json!({"archive":archive,"native_terminal":native});
        let iid = "1".repeat(32);
        let launch =
            json!({"owner":{"Id":VERIFIER,"InvocationID":iid},"publication_authorized":false});
        let mut receipt = json!({"schema":"foundation-epoch266-115114663-full-poh-v1","unit":VERIFIER,
            "invocation_id":iid,"producer_invocation":INVOCATION,"first_slot":FIRST,"last_slot":LAST,
            "positions":LAST-FIRST+1,"poh_blocks":BLOCKS,"archive":archive,"native_terminal":native,
            "publication_authorized":false});
        assert!(validate_poh(&closure, &receipt, &launch).is_ok());
        receipt["invocation_id"] = json!("2".repeat(32));
        assert!(validate_poh(&closure, &receipt, &launch).is_err());
        receipt["invocation_id"] = json!(iid);
        receipt["positions"] = json!(44_240);
        assert!(validate_poh(&closure, &receipt, &launch).is_err());
    }
}
