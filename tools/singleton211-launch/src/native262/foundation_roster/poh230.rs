//! Price the independent PoH verification needed to retire the consumed 230 bootstrap.
use super::*;

const DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-following-99524336-runtime-v1/terminal.json",
    "3c62214494c97a80882901e62b2a0728ed9de6d0d7b2486159aa725801ac89e6",
);
const TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-following-terminal-collector-v1/evidence/terminal-evidence.json",
    "621233fa8fc99f90172bad26d67e8ee8597bfeab7332b422aa8a7b5875ca6618",
);
const GUARD_TIMER: &str = "horizon-230-following-99524336-protective-v1.timer";
const GUARD: &str = "horizon-230-following-99524336-protective-v1.service";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-230-following-99524336-v1/work/output/epoch-230-slots-99524337-99532078.jet";
pub(super) const UNIT: &str = "foundation-230-through-99532078-full-poh-v1.service";
pub(super) const SCHEMA: &str = "foundation-epoch230-through-99532078-poh-roster-v1";

pub(super) fn prepare(n: &mut Native) -> Result<Value> {
    let drain = Bound::new(DRAIN.0, DRAIN.1);
    let terminal = Bound::new(TERMINAL.0, TERMINAL.1);
    let closed = drain.sealed()?;
    let evidence = terminal.sealed()?;
    let source_scope = following_230_intake()?;
    let source = source_scope.sealed()?;
    let archive = &evidence["archive"];
    let anchor = &evidence["bootstrap_checkpoint"];
    let end = &evidence["terminal_checkpoint"];
    ensure!(
        closed["schema"] == "foundation-epoch230-following-drain-v1"
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false
            && closed["state"] == "local-segment-committed"
            && closed["native_terminal"] == json!(terminal)
            && closed["unit"] == FOLLOWING_REPLAY_230.unit
            && evidence["schema"] == "foundation-epoch230-following-terminal-evidence-v1"
            && evidence["epoch"] == 230
            && evidence["publication_authorized"] == false
            && evidence["unit"] == closed["unit"]
            && evidence["invocation_id"] == closed["invocation_id"]
            && evidence["launch"] == closed["launch"]
            && evidence["producer_drained"] == true
            && evidence["producer_exit_status"] == 0
            && evidence["native_manifest_complete_verified"] == true
            && evidence["first_slot"] == FOLLOWING_230_BOOTSTRAP + 1
            && evidence["last_slot"] == FOLLOWING_230_LAST
            && evidence["slot_count"] == FOLLOWING_230_LAST - FOLLOWING_230_BOOTSTRAP
            && evidence["adjacent_checkpoints"]["source_window"] == json!(source_scope)
            && evidence["adjacent_checkpoints"]["bootstrap_consensus_fields_match"] == true
            && evidence["adjacent_checkpoints"]["terminal_blockhash_matches"] == true
            && anchor["slot"] == FOLLOWING_230_BOOTSTRAP
            && anchor["last_blockhash"] == source["bootstrap"]["finalized_blockhash"]
            && end["slot"] == FOLLOWING_230_LAST
            && end["last_blockhash"] == source["terminal"]["finalized_blockhash"],
        "epoch 230 verification requires the exact drained segment and authenticated edges"
    );
    for unit in [FOLLOWING_REPLAY_230.unit, GUARD, GUARD_TIMER, UNIT] {
        let row = n.show_fields(unit, "ActiveState,Job")?;
        ensure!(
            row["ActiveState"] == "inactive" && row["Job"] == "",
            "epoch 230 verification conflicts with {unit}"
        );
        if unit != GUARD_TIMER {
            let row = n.show_fields(unit, "MainPID,ControlGroup")?;
            ensure!(
                row["MainPID"] == "0" && row["ControlGroup"] == "",
                "epoch 230 verification conflicts with {unit} processes"
            );
        }
    }
    let path = Path::new(text(archive, "path")?);
    let (device, inode, bytes, uid, mode, _, mtime, mtime_ns, ctime, ctime_ns) = identity(path)?;
    let nanos = |s: i64, ns: i64| i128::from(s) * 1_000_000_000 + i128::from(ns);
    ensure!(
        path == Path::new(ARCHIVE)
            && bytes > 0 && uid == 1000 && mode & 0o022 == 0
            && archive["identity"] == json!({
                "device":device,"inode":inode,"bytes":bytes,
                "mtime_ns":nanos(mtime, mtime_ns),"ctime_ns":nanos(ctime, ctime_ns)
            })
            && hex(text(archive, "sha256")?, 64),
        "epoch 230 private archive identity changed"
    );
    let reader = Bound::new(
        "/var/lib/jetstreamer/horizon-public-images-f14f41d9-v1/verify_archive",
        "6848c44a949221f87312ed250b66f908e6e06e5f35e487b9ed7dad7333e1d773",
    );
    reader.artifact()?;
    Ok(json!({
        "unit":UNIT,"drain":drain,"native_terminal":terminal,"archive":archive,
        "bootstrap_checkpoint":anchor,"terminal_checkpoint":end,"source_window":source_scope,
        "verifier":reader,"read_only":true,"publication_authorized":false
    }))
}
