//! Retain epoch 261's terminal facts independently of its archived local pair.
use super::*;

const CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-closed-custody-evidence-v1/evidence.json",
    "84e45ac60a38429cc368e673883b3f85e59e21b1fdf0948b908ecc82762e3468",
);
const COMPLETION: &str = "/var/lib/jetstreamer/horizon261-local-retirement-v1/completion.json";

fn pair_state(terminal: &Value) -> Result<bool> {
    let mut present = 0;
    for leaf in ["archive", "sidecar"] {
        let member = &terminal[leaf];
        let path = Path::new(text(member, "path")?);
        match fs::symlink_metadata(path) {
            Ok(meta) => {
                let ident = &member["identity"];
                ensure!(
                    path.canonicalize()? == path
                        && meta.is_file()
                        && ident["device"] == meta.dev()
                        && ident["inode"] == meta.ino()
                        && ident["length"] == meta.len()
                        && ident["uid"] == meta.uid()
                        && ident["gid"] == meta.gid()
                        && ident["mode"] == meta.mode()
                        && ident["link_count"] == meta.nlink()
                        && ident["changed_seconds"] == meta.ctime()
                        && ident["changed_nanoseconds"] == meta.ctime_nsec()
                        && ident["modified_seconds"] == meta.mtime()
                        && ident["modified_nanoseconds"] == meta.mtime_nsec(),
                    "epoch 261 local {leaf} changed after custody qualification"
                );
                if leaf == "sidecar" {
                    ensure!(
                        hash(path)? == text(member, "sha256")?,
                        "epoch 261 sidecar changed"
                    );
                }
                present += 1;
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(error) => return Err(error.into()),
        }
    }
    ensure!(present != 1, "epoch 261 local pair is partially retired");
    Ok(present == 2)
}

fn check_retirement(value: &Value, source: &Bound, terminal: &Value) -> Result<()> {
    ensure!(
        value["schema"] == "foundation-epoch261-local-retirement-v1"
            && value["epoch"] == 261
            && value["custody"] == json!(source)
            && value["archive"] == terminal["archive"]
            && value["sidecar"] == terminal["sidecar"]
            && value["local_pair_absent"] == true
            && value["native_exit_status"] == 0
            && value["authenticated_ready_pair_after"] == true
            && value["r2_mutations"] == false,
        "epoch 261 local retirement differs from the terminal custody"
    );
    Ok(())
}

pub(super) fn terminal() -> Result<Option<(Bound, Value)>> {
    let custody = Bound::new(CUSTODY.0, CUSTODY.1);
    if !custody.path.try_exists()? {
        return Ok(None);
    }
    let evidence = custody.sealed()?;
    let saved = &evidence["terminal"];
    let terminal = &saved["terminal"];
    let archive = &terminal["archive"];
    // The publication tools leave these two receipts root-owned with mode 0600.
    // The immutable custody evidence pins both bytes and paths.
    let reader = binding(&evidence["whole_readback"])?.json()?;
    let ready = binding(&evidence["ready_pair"])?.json()?;
    let completion = binding(&evidence["publication"])?.sealed()?;
    let playback = binding(&evidence["playback"])?.sealed()?;
    let collector = binding(&saved["collector"])?;
    ensure!(
        evidence["schema"] == "foundation-epoch261-closed-custody-evidence-v1"
            && evidence["epoch"] == 261
            && evidence["retirement_authorized"] == false
            && collector == Bound::new(TERMINAL_261_COLLECTOR.0, TERMINAL_261_COLLECTOR.1)
            && completion["ready"] == true
            && completion["archive"] == evidence["whole_readback"]
            && completion["deletion"] == evidence["ready_pair"]
            && completion["playback"] == evidence["playback"]
            && reader["epoch"] == 261
            && reader["remote_sha256_readback"] == true
            && reader["archive_length"] == archive["identity"]["length"]
            && reader["archive_sha256"] == archive["sha256"]
            && reader["current_reader_playback"] == evidence["playback"]
            && ready["binding"]["epoch"] == 261
            && ready["binding"]["archive_receipt"] == evidence["whole_readback"]
            && ready["binding"]["archive_sha256"] == archive["sha256"]
            && ready["authenticated_ready_pair_after"] == true
            && ready["authenticated_status_absent_after"] == true
            && playback["epoch"] == 261
            && playback["local_playback"]["process_exit_code"] == 0
            && playback["remote_playback"]["playback"]["process_exit_code"] == 0,
        "epoch 261 saved custody and terminal lineage differ"
    );
    for (pair, left, right) in [("260-261", 260, 261), ("261-262", 261, 262)] {
        let proof = binding(&evidence["boundaries"][pair])?.json()?;
        let selected = if left == 261 { 0 } else { 1 };
        ensure!(
            proof["verified"] == true
                && proof["archives"][0]["epoch"] == left
                && proof["archives"][1]["epoch"] == right
                && proof["archives"][selected]["sha256"] == archive["sha256"]
                && proof["archives"][selected]["sidecar_sha256"] == terminal["sidecar"]["sha256"]
                && proof["archives"][selected]["length"] == archive["identity"]["length"],
            "epoch 261 boundary {pair} changed"
        );
    }
    if !pair_state(terminal)? {
        let path = Path::new(COMPLETION);
        let retired = Bound::new(path, hash(path)?).sealed()?;
        check_retirement(&retired, &custody, terminal)?;
    }
    Ok(Some((collector, terminal.clone())))
}
