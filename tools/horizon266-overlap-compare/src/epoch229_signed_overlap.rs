//! Compare epoch 229 after the repaired Bank boundary and verified terminal.
use super::*;
use retained_prefix::{Prefix, require_pid1_success};

const EPOCH: u64 = 229;
const FIRST: u64 = 98_939_267;
const PRIOR_LAST: u64 = 98_947_808;
const TERMINAL_SLOT: u64 = 98_955_115;
const UNIT: &str = "horizon-qualify-229-hourly-98955115-bank98949359-v1.service";
const INVOCATION: &str = "224a2094ac964cf29052ccd5291396dd";
const PRIOR_INVOCATION: &str = "4dc3793b68e4424294ed36d786fed202";
const PRIOR: &str = "/var/lib/jetstreamer/horizon229-98947168-scratch96-overlap-tools-v1/verification/verification.json";
const PRIOR_SHA: &str = "06dd4c9f57aa8ccd6a016f98c406bdb8f9fb701769de78ff34b73e59e50fddb4";
const PRIOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98947168-scratch96-v1/output/epoch-229-98939267-98947808.jet";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-bank98949359-v1/output/epoch-229-98939267-98955115.jet";
const STATE: &str = "/var/lib/jetstreamer/horizon229-98955115-bank98949359-production-v1";
const LAUNCH_SHA: &str = "eb4118fff73b182a00481a49b1c1476b0b5a968b2ce7318b2ed7195ec007722f";
const SIGNED_SHA: &str = "21ec0b216aa1976d3a200e38dada49b431ef3755a847f6b64fdd04ded63cf638";

const PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: PRIOR_LAST,
    anchor: "B8hA6DwYsVhpTMryrbrQPQuM3ETUqSuBbZe6whyG3d1L",
    blockhash: "GGfmpTrySUKhTh5H6cqwvGg8TQDddFMBPPi2cKrHM6Hd",
    archive_cap: 216 << 30,
};

pub(super) fn compare(terminal_sha: &str) -> Result<Value> {
    let prior = bound_json(PRIOR, PRIOR_SHA)?;
    ensure!(
        prior["schema"] == "foundation-epoch229-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == PRIOR_INVOCATION
            && prior["slots"] == json!([FIRST, PRIOR_LAST])
            && prior["positions"] == PRIOR_LAST - FIRST + 1
            && prior["terminal_blockhash"] == PREFIX.blockhash
            && prior["publication_authorized"] == false,
        "epoch 229 predecessor lacks the exact full PoH and overlap qualification"
    );

    let terminal_path = format!("{STATE}/terminal.json");
    let launch_path = format!("{STATE}/cadence-registration.json");
    let signed_path = format!("{STATE}/signed-boundary-98949360.json");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, LAUNCH_SHA)?;
    let signed = bound_json(&signed_path, SIGNED_SHA)?;
    let launch_ref = json!({"path":launch_path,"sha256":LAUNCH_SHA});
    ensure!(
        terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["invocation_id"] == INVOCATION
            && terminal["launch"] == launch_ref
            && terminal["exit_status"] == 0
            && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == true
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal["publication_authorized"] == false
            && launch["epoch"] == EPOCH
            && launch["unit"] == UNIT
            && launch["invocation_id"] == INVOCATION
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == TERMINAL_SLOT
            && launch["canonical_epoch_publication_authorized"] == false
            && signed["schema"] == "foundation-epoch229-signed-boundary-98949360-v1"
            && signed["epoch"] == EPOCH
            && signed["child_slot"] == 98_949_360
            && signed["invocation_id"] == INVOCATION
            && signed["launch"] == launch_ref
            && signed["archive_publication_authorized"] == false,
        "epoch 229 successor lacks exact signed boundary and successful drained terminal evidence"
    );
    require_pid1_success(
        &terminal["pid1"],
        &format!("{STATE}/pid1.jsonl"),
        UNIT,
        INVOCATION,
    )?;

    let old = PREFIX.capture(PRIOR_ARCHIVE, &prior["archive"], PRIOR_LAST)?;
    let new = PREFIX.capture(ARCHIVE, &terminal["private_output"], TERMINAL_SLOT)?;
    let digest = normalized::compare("epoch 229 verified retained prefix", &old, &new)?;
    Ok(json!({
        "schema":"foundation-epoch229-98955115-signed-retained-overlap-v1", "epoch":EPOCH,
        "first_slot":FIRST,"last_slot":PRIOR_LAST,"positions":PRIOR_LAST-FIRST+1,
        "terminal_overlap_blockhash":PREFIX.blockhash,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":PRIOR,"sha256":PRIOR_SHA}, "predecessor_archive":prior["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha}, "successor_archive":terminal["private_output"],
        "signed_bank_comparison":{"path":signed_path,"sha256":SIGNED_SHA},
        "successor_invocation":INVOCATION, "publication_authorized":false,
    }))
}
