//! Independent checks run by the controller. No generated code is executed.
//! A matching source check closes only the defect it names, never an epoch.
use super::{V, agent, json, sha};
use anyhow::{Result, ensure};

const WRITER: &str = "513abf795ea04adcea247bbd570c491f1769b8fae0cce5f062c50734e73df640";
const SEALER: &str = "jetstreamer-utils/src/seal_deployment_bin.rs";
const READER: &str = "0ec25f2f7516aa52ea77a80c4a5f67d6b87cee19c24ec721342d76ca64c32b8e";

fn mode_contract(writer: &str, reader: &str) -> Result<V> {
    ensure!(
        sha(writer) == WRITER && sha(reader) == READER,
        "unknown plan or receipt writer"
    );
    ensure!(
        writer.contains("sha256=binary['sha256'],mode=0o555)")
            && writer.contains("(C['WORKER'],'0555',binary['sha256'])")
            && reader.contains("mode: u32,")
            && reader.contains("mode: String,")
            && reader.contains(r#"mode: format!("{:04o}", member.mode)"#),
        "inconsistent plan types"
    );
    let plan_mode = serde_json::from_value::<u32>(json!(0o555_u32))?;
    let receipt_mode = format!("{plan_mode:04o}");
    ensure!(
        plan_mode == 365
            && receipt_mode == "0555"
            && serde_json::from_value::<u32>(json!(receipt_mode)).is_err()
            && serde_json::from_value::<String>(json!(plan_mode)).is_err(),
        "plan and receipt are distinct"
    );
    Ok(
        json!({"defect":"worker_handback_mode","plan_mode":plan_mode,"receipt_mode":receipt_mode,
        "writer_sha256":WRITER,"sealer_source_sha256":READER,"replay_authorized":false,
        "deployed":false,"publication_authorized":false,"divergence_resolved":false}),
    )
}

pub(super) fn checked_source(cfg: &agent::Config, n: u64, observations: &V) -> Result<Option<V>> {
    if n != 230 || observations["facts"]["handback"]["plan_mode_observed"] != "0555" {
        return Ok(None);
    }
    let writer = cfg.blob(agent::source(n).unwrap().0)?;
    if sha(&writer) != WRITER {
        return Ok(None);
    }
    let mut proof = mode_contract(&writer, &cfg.blob(SEALER)?)?;
    proof["revision"] = json!(cfg.revision);
    Ok(Some(proof))
}

pub(super) fn denies_change(path: &str, original: &str, candidate: &str) -> bool {
    // The checksum was never moved during rollback. Disallow the well-typed
    // but unsafe substitution of the archive's rename exception for it.
    if path == "jetstreamer-node/src/cohort_publication.rs" {
        let check = "require_namespace_identity(&checksum_path, Some(receipt_checksum_identity))?";
        return original.contains(check)
            && (!candidate.contains(check)
                || candidate.contains("require_namespace_identity_across_rename(&checksum_path,"));
    }
    false
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::recovery::handback;
    use std::{fs, path::Path};
    #[test]
    fn old_plan_is_evidence_only_and_cannot_be_replaced() -> Result<()> {
        let mut plan = json!({"schema":"jetstreamer-sealed-deployment-plan-v1",
          "destination":"/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/retained",
          "members":[{"mode":"0555","name":"jetstreamer-historical-worker-v1-6-20",
            "source":"/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/candidate.bin",
            "sha256":"8a9785d783717c87729882e66438333c174562ac310dd476b1c2ebd116e2819f"}]});
        let result = handback(&plan)?;
        assert_eq!(result["plan_mode_required"], 365);
        assert_eq!(result["receipt_mode_required"], "0555");
        assert_eq!(plan["members"][0]["mode"], "0555");
        plan["members"][0]["mode"] = json!(365);
        assert!(handback(&plan).is_err());
        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
        let source = fs::read_to_string(base.join(agent::source(230).unwrap().0))?;
        let reader = fs::read_to_string(base.join(SEALER))?;
        let proof = mode_contract(&source, &reader)?;
        assert_eq!(proof["divergence_resolved"], false);
        assert_eq!(proof["replay_authorized"], false);
        assert!(mode_contract(&source.replace("mode=0o555", "mode='0555'"), &reader).is_err());
        Ok(())
    }
    #[test]
    fn checksum_rollback_exception_is_denied() {
        let path = "jetstreamer-node/src/cohort_publication.rs";
        let strict =
            "require_namespace_identity(&checksum_path, Some(receipt_checksum_identity))?;";
        let relaxed =
            "require_namespace_identity_across_rename(&checksum_path, receipt_checksum_identity)?;";
        assert!(denies_change(path, strict, relaxed));
        assert!(!denies_change(path, strict, strict));
    }
}
