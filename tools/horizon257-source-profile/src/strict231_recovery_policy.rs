//! Shared metadata policy for an exact strict-overlap continuation. No payload parsing.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
pub const STATE: &str = "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1";
pub const OLD: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1";
pub const RUNTIME: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1";
pub const UNIT: &str = "foundation-231-99941839-strict-overlap-recovery-v1.service";
pub const COLLECT: &str = "foundation-231-99941839-strict-overlap-recovery-collect-v1.service";
pub const OLD_UNIT: &str = "qa-foundation-231-99941839-retained-private-verification-v1.service";
pub const OLD_IID: &str = "8867878fe7054c25a4333cb124f66790";
pub const PRODUCER_IID: &str = "cc1a437b05264bc69f133e5add316fd5";
pub const TERMINAL: &str = "ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d";
pub const POH: &str = "35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48";
pub const FAILURE: &str = "3b9242721942d851b13bfd205f0f1b3d894935944947a9800a068cf9343a67a3";
pub const FAILURE_PATH: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99941839-strict-overlap-boot-failure-v1.json";
pub const COMPARATOR: &str = "/var/lib/jetstreamer/horizon227-98249569-controls-collector-build-dec11-v1/output/horizon266-overlap-compare";
pub const COMPARATOR_SHA: &str = "65e1c5e95a29871b98a0797ab6ddc526a2e614e74ef459716d9b6030aa80f2b4";
pub const ACCEPTANCE: &str = "/var/lib/jetstreamer/horizon227-98249569-controls-collector-build-dec11-v1/accepted-build.json";
pub const ACCEPTANCE_SHA: &str = "e177b6cd1f18359eafb478f2fd6a493e4b4e8f400f3b7ae38330746eaff012ee";
pub const CURRENT_BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
pub const PREDECESSOR_BOOT: &str = "3b17d0055c3a4a0e8841da097e0957b5";
pub const PREDECESSOR_IID: &str = "e3ead194680a483497af7f9779cf7039";
pub const PREDECESSOR: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1";
pub const PREDECESSOR_TERMINAL: &str =
    "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269";
pub const MEMORY: u64 = 6 << 30;
pub const EVIDENCE: u64 = 64 << 20;
pub fn reference(path: impl AsRef<str>, sha: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":sha})
}
pub fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            && s.bytes().any(|b| b != b'0')
    })
}
pub fn failure_policy(f: &Value) -> Result<()> {
    ensure!(
        f["schema"] == "foundation-epoch231-99941839-strict-overlap-boot-failure-v1"
            && f["unit"] == OLD_UNIT
            && f["invocation"] == OLD_IID
            && f["cgroup_gone"] == true
            && f["collection_invoked"] == false
            && f["strict_overlap_accepted"] == false
            && f["full_private_verification_accepted"] == false
            && f["manager"]["Id"] == OLD_UNIT
            && f["manager"]["InvocationID"] == OLD_IID
            && f["manager"]["ActiveState"] == "failed"
            && f["manager"]["MainPID"] == "0"
            && f["manager"]["ControlPID"] == "0"
            && f["manager"]["ControlGroup"] == ""
            && f["manager"]["Result"] == "exit-code"
            && f["manager"]["ExecMainStatus"] == "1"
            && f["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && f["full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH),
        "foreign historical-boot failure evidence"
    );
    historical_boot_failure(f)?;
    Ok(())
}
pub fn historical_boot_failure(f: &Value) -> Result<()> {
    ensure!(
        f["current_boot_id"] == CURRENT_BOOT
            && f["predecessor_boot_id"] == PREDECESSOR_BOOT
            && f["current_boot_id"] != f["predecessor_boot_id"]
            && f["predecessor_terminal"]
                == reference(format!("{PREDECESSOR}/terminal.json"), PREDECESSOR_TERMINAL)
            && f["retained_native_event_reproduced_exactly"] == true
            && f["unmodified_compiled_query"]["exit_code"] == 1
            && f["unmodified_compiled_query"]["stdout"] == ""
            && f["exact_predecessor_boot_query"]["exit_code"] == 0,
        "foreign historical boot provenance"
    );
    let query = f["exact_predecessor_boot_query"]["argv"]
        .as_array()
        .context("historical query argv")?;
    ensure!(
        query
            .iter()
            .filter(|v| *v == &json!(format!("--boot={PREDECESSOR_BOOT}")))
            .count()
            == 1
            && !query.iter().any(|v| v == "--boot=0")
            && query
                .iter()
                .filter(|v| *v == &json!(format!("_SYSTEMD_INVOCATION_ID={PREDECESSOR_IID}")))
                .count()
                == 1,
        "historical query must select exact boot and invocation"
    );
    Ok(())
}
pub fn poh_policy(t: &Value, p: &Value) -> Result<()> {
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["invocation_id"] == PRODUCER_IID
            && t["recorded_positions"] == 22465
            && p["schema"] == "foundation-epoch231-99941839-independent-private-poh-v1"
            && p["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && p["verifier_invocation"] == OLD_IID
            && p["producer_invocation"] == PRODUCER_IID
            && p["positions"] == 22465
            && p["blocks"] == 20700
            && p["skipped_slots"] == 1765
            && p["full_poh_verified"] == true
            && p["publication_authorized"] == false
            && p["archive"] == t["private_output"]["archive"]
            && p["manifest"] == t["private_output"]["manifest"],
        "foreign retained full PoH"
    );
    Ok(())
}
pub fn overlap_policy(o: &Value, p: &Value) -> Result<()> {
    ensure!(
        o["schema"] == "foundation-epoch231-99941839-strict-retained-overlap-v1"
            && o["epoch"] == 231
            && o["successor"] == p["terminal"]
            && o["successor_full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH)
            && o["successor_invocation"] == PRODUCER_IID
            && o["successor_archive"] == p["archive"]
            && o["predecessor"]
                == reference(format!("{PREDECESSOR}/terminal.json"), PREDECESSOR_TERMINAL)
            && o["predecessor_full_poh"]
                == reference(
                    format!("{PREDECESSOR}/verification-run-v1/completion.json"),
                    "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b"
                )
            && o["predecessor_verified_drain"]
                == reference(
                    format!("{PREDECESSOR}/verification-run-v1/verified-drain.json"),
                    "8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c"
                )
            && o["first_slot"] == 99919375
            && o["last_slot"] == 99934488
            && o["positions"] == 15114
            && o["blocks"] == 13900
            && o["skipped_slots"] == 1214
            && o["raw_write_start"] == 118278697028u64
            && o["raw_write_end_exclusive"] == 118327765463u64
            && o["strict_overlap_accepted"] == true
            && o["publication_authorized"] == false
            && o["normalized_sha256"]
                .as_str()
                .is_some_and(|s| s.len() == 64
                    && s.bytes()
                        .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))),
        "foreign or incomplete strict overlap"
    );
    Ok(())
}
pub fn manager_drained(p: &Value) -> Result<()> {
    ensure!(
        matches!(p["ActiveState"].as_str(), Some("inactive" | "failed"))
            && p["MainPID"] == "0"
            && p["ControlPID"] == "0"
            && p["ControlGroup"] == ""
            && p["Job"] == "",
        "undrained manager"
    );
    Ok(())
}
pub fn plan_policy(p: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-epoch231-strict-overlap-recovery-plan-v1"
            && p["actor"]["path"] == format!("{STATE}/recover")
            && p["comparator"] == reference(COMPARATOR, COMPARATOR_SHA)
            && p["comparator_acceptance"] == reference(ACCEPTANCE, ACCEPTANCE_SHA)
            && p["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && p["full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH)
            && p["failure"] == reference(FAILURE_PATH, FAILURE)
            && p["memory_bytes"] == MEMORY
            && p["evidence_bytes"] == EVIDENCE
            && p["comparison_timeout_seconds"] == 1800
            && p["collection_memory_bytes"] == (1u64 << 30)
            && p["collection_evidence_bytes"] == (4u64 << 20)
            && p["publication_authorized"] == false
            && p["replay_authorized"] == false,
        "foreign recovery plan"
    );
    Ok(())
}
pub fn admission_policy(a: &Value, p: &Value, pr: &Value) -> Result<()> {
    plan_policy(p)?;
    ensure!(
        a["schema"] == "foundation-epoch231-strict-overlap-recovery-admission-v1"
            && a["plan"] == *pr
            && a["actor"] == p["actor"]
            && a["terminal"] == p["terminal"]
            && a["full_poh"] == p["full_poh"]
            && a["failure"] == p["failure"]
            && a["publication_authorized"] == false
            && a["fit"]["memory_bytes"] == MEMORY
            && a["fit"]["evidence_bytes"] == EVIDENCE
            && a["fit"]["cpus"] == json!([40, 41])
            && a["fit"]["siblings"] == json!([104, 105])
            && a["fit"]["collection_memory_bytes"] == (1u64 << 30)
            && a["fit"]["collection_evidence_bytes"] == (4u64 << 20)
            && a["fit"]["collection_cpus"] == json!([45])
            && a["fit"]["collection_siblings"] == json!([109])
            && a["admitted_unix_ms"].as_u64().is_some(),
        "recovery admission"
    );
    for k in ["disk", "hard_ram", "available_ram"] {
        ensure!(
            a["fit"]["margins"][k].as_u64().is_some(),
            "negative or absent fit margin"
        );
    }
    let boot = a["boot_id"]
        .as_str()
        .context("admission boot")?
        .replace('-', "");
    ensure!(iid(&json!(boot)), "admission boot identity");
    Ok(())
}
pub fn receipt_links(
    c: &Value,
    l: &Value,
    a: &Value,
    p: &Value,
    pr: &Value,
    ar: &Value,
) -> Result<()> {
    admission_policy(a, p, pr)?;
    ensure!(
        l["schema"] == "foundation-epoch231-strict-overlap-recovery-launch-v1"
            && l["plan"] == *pr
            && l["admission"] == *ar
            && l["boot_id"] == a["boot_id"]
            && l["terminal"] == p["terminal"]
            && l["full_poh"] == p["full_poh"]
            && l["failure"] == p["failure"]
            && l["publication_authorized"] == false
            && l["startticks"]
                .as_str()
                .is_some_and(|s| s.parse::<u64>().is_ok_and(|n| n > 0))
            && c["comparator"] == p["comparator"]
            && c["comparator_acceptance"] == p["comparator_acceptance"]
            && c["strict_overlap"]["path"] == format!("{STATE}/strict-overlap.json")
            && c["recovery_launch"]["path"] == format!("{STATE}/launch.json"),
        "foreign recovery links"
    );
    let invocation = c["overlap_invocation"]
        .as_str()
        .context("overlap invocation")?;
    for (key, suffix) in [
        ("comparison_stdout", "stdout"),
        ("comparison_stderr", "stderr"),
    ] {
        ensure!(
            c[key]["path"] == format!("{STATE}/{invocation}-strict-overlap.{suffix}"),
            "foreign comparison transcript"
        );
    }
    Ok(())
}
pub fn completion_policy(c: &Value, p: &Value, o: &Value, launch: &Value) -> Result<()> {
    overlap_policy(o, p)?;
    ensure!(
        c["schema"] == "foundation-epoch231-99941839-recovered-full-and-overlap-v1"
            && c["full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH)
            && c["prior_failure"] == reference(FAILURE_PATH, FAILURE)
            && c["full_poh_invocation"] == OLD_IID
            && c["original_unit_succeeded"] == false
            && iid(&c["overlap_invocation"])
            && c["overlap_invocation"] != OLD_IID
            && c["overlap_invocation"] == launch["owner"]["InvocationID"]
            && launch["owner"]["Id"] == UNIT
            && c["terminal"] == p["terminal"]
            && c["archive"] == p["archive"]
            && c["manifest"] == p["manifest"]
            && c["positions"] == 22465
            && c["blocks"] == 20700
            && c["skipped_slots"] == 1765
            && c["overlap_positions"] == 15114
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["publication_authorized"] == false,
        "foreign composite recovery completion"
    );
    Ok(())
}
pub fn drain_policy(d: &Value, c: &Value, cr: &Value, lr: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-epoch231-99941839-recovered-verification-drain-v1"
            && d["completion"] == *cr
            && d["recovery_launch"] == *lr
            && d["full_poh_invocation"] == OLD_IID
            && d["overlap_invocation"] == c["overlap_invocation"]
            && d["original_unit_succeeded"] == false
            && d["overlap_unit_succeeded"] == true
            && d["recovery_unit"] == UNIT
            && d["producer_closed"] == true
            && d["recovery_cgroup_gone"] == true
            && d["publication_authorized"] == false
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=")),
        "foreign recovery drain"
    );
    Ok(())
}
pub fn pid1_policy(e: &Value, d: &Value, l: &Value) -> Result<()> {
    manager_drained(&e["manager_after_drain"])?;
    let boot = l["boot_id"]
        .as_str()
        .context("recovery boot")?
        .replace('-', "");
    ensure!(
        e["unit"] == UNIT
            && e["invocation"] == d["overlap_invocation"]
            && e["boot_id"] == boot
            && e["publication_authorized"] == false,
        "foreign PID1 evidence"
    );
    let rows = e["events"].as_array().context("PID1 events")?;
    ensure!(
        rows.iter().all(|r| r["_PID"] == "1"
            && r["UNIT"] == UNIT
            && r["INVOCATION_ID"] == d["overlap_invocation"]
            && r["_BOOT_ID"] == boot)
            && rows
                .iter()
                .filter(|r| r["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
                .count()
                == 1
            && rows
                .iter()
                .filter(|r| r["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
                    && r["__CURSOR"] == d["pid1_success_cursor"])
                .count()
                == 1
            && rows
                .iter()
                .filter(|r| r["MESSAGE_ID"] == "39f53479d3a045ac8e11786248231fbf")
                .count()
                == 1
            && !rows
                .iter()
                .any(|r| r["MESSAGE_ID"] == "d9b373ed55a64feb8242e02dbe79a49c"),
        "recovery PID1 success not proven"
    );
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    fn fixture() -> (Value, Value, Value, Value) {
        let p = json!({"terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}});
        let o = json!({"schema":"foundation-epoch231-99941839-strict-retained-overlap-v1","epoch":231,"successor":p["terminal"],"successor_full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"successor_invocation":PRODUCER_IID,"successor_archive":p["archive"],"predecessor":reference(format!("{PREDECESSOR}/terminal.json"),PREDECESSOR_TERMINAL),"predecessor_full_poh":reference(format!("{PREDECESSOR}/verification-run-v1/completion.json"),"cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b"),"predecessor_verified_drain":reference(format!("{PREDECESSOR}/verification-run-v1/verified-drain.json"),"8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c"),"first_slot":99919375,"last_slot":99934488,"positions":15114,"blocks":13900,"skipped_slots":1214,"raw_write_start":118278697028u64,"raw_write_end_exclusive":118327765463u64,"strict_overlap_accepted":true,"normalized_sha256":"a".repeat(64),"publication_authorized":false});
        let l = json!({"owner":{"Id":UNIT,"InvocationID":"1234567890abcdef1234567890abcdef"}});
        let c = json!({"schema":"foundation-epoch231-99941839-recovered-full-and-overlap-v1","full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"prior_failure":reference(FAILURE_PATH,FAILURE),"full_poh_invocation":OLD_IID,"original_unit_succeeded":false,"overlap_invocation":l["owner"]["InvocationID"],"terminal":p["terminal"],"archive":p["archive"],"manifest":p["manifest"],"positions":22465,"blocks":20700,"skipped_slots":1765,"overlap_positions":15114,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false});
        (p, o, l, c)
    }
    fn historical_fixture() -> Value {
        json!({"current_boot_id":CURRENT_BOOT,"predecessor_boot_id":PREDECESSOR_BOOT,
            "predecessor_terminal":reference(format!("{PREDECESSOR}/terminal.json"),PREDECESSOR_TERMINAL),
            "retained_native_event_reproduced_exactly":true,
            "unmodified_compiled_query":{"exit_code":1,"stdout":""},
            "exact_predecessor_boot_query":{"exit_code":0,"argv":["/usr/bin/journalctl",format!("--boot={PREDECESSOR_BOOT}"),format!("_SYSTEMD_INVOCATION_ID={PREDECESSOR_IID}")]}})
    }
    #[test]
    fn historical_failure_requires_exact_predecessor_boot_and_invocation() {
        let f = historical_fixture();
        historical_boot_failure(&f).unwrap();
        for (key, value) in [
            ("current_boot_id", json!(PREDECESSOR_BOOT)),
            ("predecessor_boot_id", json!(CURRENT_BOOT)),
            ("predecessor_terminal", Value::Null),
            ("retained_native_event_reproduced_exactly", json!(false)),
            ("unmodified_compiled_query", Value::Null),
            ("exact_predecessor_boot_query", Value::Null),
        ] {
            let mut bad = f.clone();
            bad[key] = value;
            assert!(historical_boot_failure(&bad).is_err(), "{key}");
        }
        for index in [1, 2] {
            let mut bad = f.clone();
            bad["exact_predecessor_boot_query"]["argv"][index] = json!("--boot=0");
            assert!(historical_boot_failure(&bad).is_err());
        }
    }
    #[test]
    fn composite_distinguishes_failed_full_poh_owner_from_overlap_success() {
        let (p, o, l, c) = fixture();
        completion_policy(&c, &p, &o, &l).unwrap();
        for (k, v) in [
            ("original_unit_succeeded", json!(true)),
            (
                "full_poh_invocation",
                json!("1234567890abcdef1234567890abcdef"),
            ),
            ("overlap_invocation", json!(OLD_IID)),
            ("overlap_invocation", Value::Null),
            ("strict_overlap_verified", json!(false)),
            ("positions", json!(15114)),
            ("publication_authorized", json!(true)),
        ] {
            let mut b = c.clone();
            b[k] = v;
            assert!(completion_policy(&b, &p, &o, &l).is_err(), "{k}");
        }
    }
    #[test]
    fn overlap_rejects_partial_coverage_raw_cursor_and_history_drift() {
        let (p, o, _, _) = fixture();
        overlap_policy(&o, &p).unwrap();
        for (k, v) in [
            ("positions", json!(15113)),
            ("blocks", json!(13899)),
            ("skipped_slots", json!(1213)),
            ("raw_write_start", json!(118278697029u64)),
            ("raw_write_end_exclusive", json!(118327765462u64)),
            ("successor_full_poh", Value::Null),
            ("predecessor_verified_drain", Value::Null),
            ("normalized_sha256", Value::Null),
        ] {
            let mut b = o.clone();
            b[k] = v;
            assert!(overlap_policy(&b, &p).is_err(), "{k}");
        }
    }
    #[test]
    fn recovery_drain_requires_the_separate_successful_invocation() {
        let (_, _, _, c) = fixture();
        let cr = reference("completion", "a");
        let lr = reference("launch", "b");
        let d = json!({"schema":"foundation-epoch231-99941839-recovered-verification-drain-v1","completion":cr,"recovery_launch":lr,"full_poh_invocation":OLD_IID,"overlap_invocation":c["overlap_invocation"],"original_unit_succeeded":false,"overlap_unit_succeeded":true,"recovery_unit":UNIT,"producer_closed":true,"recovery_cgroup_gone":true,"publication_authorized":false,"pid1_success_cursor":"s=actual"});
        drain_policy(&d, &c, &cr, &lr).unwrap();
        for (k, v) in [
            ("original_unit_succeeded", json!(true)),
            ("overlap_invocation", json!(OLD_IID)),
            ("recovery_unit", json!(OLD_UNIT)),
            ("recovery_cgroup_gone", json!(false)),
            ("pid1_success_cursor", Value::Null),
        ] {
            let mut b = d.clone();
            b[k] = v;
            assert!(drain_policy(&b, &c, &cr, &lr).is_err(), "{k}");
        }
    }
    #[test]
    fn retained_failure_and_full_poh_reject_false_success_and_foreign_input() {
        let (mut p, _, _, _) = fixture();
        let t = json!({"state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,
            "invocation_id":PRODUCER_IID,"recorded_positions":22465,"private_output":{"archive":p["archive"],"manifest":p["manifest"]}});
        p["schema"] = json!("foundation-epoch231-99941839-independent-private-poh-v1");
        p["verifier_invocation"] = json!(OLD_IID);
        p["producer_invocation"] = json!(PRODUCER_IID);
        p["positions"] = json!(22465);
        p["blocks"] = json!(20700);
        p["skipped_slots"] = json!(1765);
        p["full_poh_verified"] = json!(true);
        p["publication_authorized"] = json!(false);
        poh_policy(&t, &p).unwrap();
        for (k, v) in [
            ("verifier_invocation", Value::Null),
            ("positions", json!(22464)),
            ("full_poh_verified", json!(false)),
            ("archive", Value::Null),
            ("terminal", Value::Null),
        ] {
            let mut b = p.clone();
            b[k] = v;
            assert!(poh_policy(&t, &b).is_err(), "{k}");
        }
        let mut f = json!({"schema":"foundation-epoch231-99941839-strict-overlap-boot-failure-v1","unit":OLD_UNIT,"invocation":OLD_IID,
            "cgroup_gone":true,"collection_invoked":false,"strict_overlap_accepted":false,"full_private_verification_accepted":false,
            "manager":{"Id":OLD_UNIT,"InvocationID":OLD_IID,"ActiveState":"failed","MainPID":"0","ControlPID":"0","ControlGroup":"","Result":"exit-code","ExecMainStatus":"1"},
            "terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),"full_poh":reference(format!("{OLD}/poh-completion.json"),POH)});
        for (k, v) in historical_fixture().as_object().unwrap() {
            f[k] = v.clone();
        }
        failure_policy(&f).unwrap();
        for (k, v) in [
            ("collection_invoked", json!(true)),
            ("strict_overlap_accepted", json!(true)),
            ("invocation", Value::Null),
            ("cgroup_gone", json!(false)),
        ] {
            let mut b = f.clone();
            b[k] = v;
            assert!(failure_policy(&b).is_err(), "{k}");
        }
        let mut b = f;
        b["manager"]["Result"] = json!("success");
        assert!(failure_policy(&b).is_err());
    }
    #[test]
    fn pid1_success_requires_exact_boot_iid_cursor_and_empty_manager() {
        let invocation = "1234567890abcdef1234567890abcdef";
        let boot = "abcdef1234567890abcdef1234567890";
        let l = json!({"boot_id":boot});
        let d = json!({"overlap_invocation":invocation,"pid1_success_cursor":"s=success"});
        let row = |message: &str, cursor: &str| json!({"_PID":"1","UNIT":UNIT,"INVOCATION_ID":invocation,"_BOOT_ID":boot,"MESSAGE_ID":message,"__CURSOR":cursor});
        let e = json!({"unit":UNIT,"invocation":invocation,"boot_id":boot,"publication_authorized":false,
            "manager_after_drain":{"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""},
            "events":[row("39f53479d3a045ac8e11786248231fbf","s=start"),row("7ad2d189f7e94e70a38c781354912448","s=success")]});
        pid1_policy(&e, &d, &l).unwrap();
        for (k, v) in [
            ("boot_id", Value::Null),
            ("invocation", json!(OLD_IID)),
            ("events", json!([])),
            ("manager_after_drain", Value::Null),
        ] {
            let mut b = e.clone();
            b[k] = v;
            assert!(pid1_policy(&b, &d, &l).is_err(), "{k}");
        }
        for k in ["_PID", "UNIT", "INVOCATION_ID", "_BOOT_ID", "__CURSOR"] {
            let mut b = e.clone();
            b["events"][1][k] = json!("foreign");
            assert!(pid1_policy(&b, &d, &l).is_err(), "{k}");
        }
        let mut b = e.clone();
        let duplicate = b["events"][1].clone();
        b["events"].as_array_mut().unwrap().push(duplicate);
        assert!(pid1_policy(&b, &d, &l).is_err());
        let mut b = e;
        b["manager_after_drain"]["ControlGroup"] = json!("/remaining");
        assert!(pid1_policy(&b, &d, &l).is_err());
    }
    #[test]
    fn recovery_links_require_the_same_plan_admission_and_transcripts() {
        let (_, _, mut l, mut c) = fixture();
        let pr = reference(format!("{STATE}/plan.json"), &"1".repeat(64));
        let ar = reference(format!("{STATE}/admission.json"), &"2".repeat(64));
        let p = json!({"schema":"foundation-epoch231-strict-overlap-recovery-plan-v1",
            "actor":reference(format!("{STATE}/recover"),&"3".repeat(64)),"comparator":reference(COMPARATOR,COMPARATOR_SHA),
            "comparator_acceptance":reference(ACCEPTANCE,ACCEPTANCE_SHA),"terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),
            "full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"failure":reference(FAILURE_PATH,FAILURE),
            "memory_bytes":MEMORY,"evidence_bytes":EVIDENCE,"comparison_timeout_seconds":1800,
            "collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20,"publication_authorized":false,"replay_authorized":false});
        let a = json!({"schema":"foundation-epoch231-strict-overlap-recovery-admission-v1","plan":pr,"actor":p["actor"],
            "terminal":p["terminal"],"full_poh":p["full_poh"],"failure":p["failure"],"publication_authorized":false,
            "boot_id":"12345678-1234-1234-1234-123456789abc","admitted_unix_ms":1797010000000u64,
            "fit":{"memory_bytes":MEMORY,"evidence_bytes":EVIDENCE,"cpus":[40,41],"siblings":[104,105],
                "collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20,"collection_cpus":[45],"collection_siblings":[109],
                "margins":{"disk":1,"hard_ram":1,"available_ram":1}}});
        l["schema"] = json!("foundation-epoch231-strict-overlap-recovery-launch-v1");
        l["plan"] = pr.clone();
        l["admission"] = ar.clone();
        l["boot_id"] = a["boot_id"].clone();
        l["terminal"] = p["terminal"].clone();
        l["full_poh"] = p["full_poh"].clone();
        l["failure"] = p["failure"].clone();
        l["publication_authorized"] = json!(false);
        l["startticks"] = json!("12345");
        c["comparator"] = p["comparator"].clone();
        c["comparator_acceptance"] = p["comparator_acceptance"].clone();
        c["strict_overlap"] = reference(format!("{STATE}/strict-overlap.json"), &"4".repeat(64));
        c["recovery_launch"] = reference(format!("{STATE}/launch.json"), &"5".repeat(64));
        for suffix in ["stdout", "stderr"] {
            c[format!("comparison_{suffix}")] = reference(
                format!("{STATE}/1234567890abcdef1234567890abcdef-strict-overlap.{suffix}"),
                &"6".repeat(64),
            );
        }
        receipt_links(&c, &l, &a, &p, &pr, &ar).unwrap();
        for key in ["plan", "admission", "boot_id", "startticks", "terminal"] {
            let mut b = l.clone();
            b[key] = Value::Null;
            assert!(receipt_links(&c, &b, &a, &p, &pr, &ar).is_err(), "{key}");
        }
        for key in [
            "comparator",
            "comparator_acceptance",
            "comparison_stdout",
            "comparison_stderr",
        ] {
            let mut b = c.clone();
            b[key] = Value::Null;
            assert!(receipt_links(&b, &l, &a, &p, &pr, &ar).is_err(), "{key}");
        }
        let mut b = a;
        b["fit"]["margins"]["disk"] = json!(-1);
        assert!(receipt_links(&c, &l, &b, &p, &pr, &ar).is_err());
    }
}
