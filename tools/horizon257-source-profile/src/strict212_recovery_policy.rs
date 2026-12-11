//! Shared metadata policy for an exact strict-overlap continuation. No payload parsing.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
pub const STATE: &str = "/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1";
pub const OLD: &str = "/var/lib/jetstreamer/horizon212-91656907-retained-private-verification-v1";
pub const RUNTIME: &str = "/var/lib/jetstreamer/horizon212-91656907-retained-disk-dec11-v1";
pub const UNIT: &str = "foundation-212-91656907-strict-overlap-recovery-v1.service";
pub const COLLECT: &str = "foundation-212-91656907-strict-overlap-recovery-collect-v1.service";
pub const OLD_UNIT: &str = "qa-foundation-212-91656907-retained-private-verification-v1.service";
pub const OLD_IID: &str = "f7bd253c5e7c4c10a9a4a678efd3ffcd";
pub const PRODUCER_IID: &str = "7aed316f9dd445e8af92a92805d41327";
pub const TERMINAL: &str = "6b59312cb3afc537157013502ed1a7cdd90a074704a1b923ea16e0515a0c3a56";
pub const POH: &str = "b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a";
pub const FAILURE: &str = "a47d7d4259bcc52de646450edd28e6c624207026d92f7ab6a9335f624b3855fa";
pub const FAILURE_PATH: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91656907-strict-overlap-timeout-v1.json";
pub const COMPARATOR: &str = "/var/lib/jetstreamer/horizon212-91656907-retained-controls-collector-build-dec11-v2/output/horizon266-overlap-compare";
pub const COMPARATOR_SHA: &str = "563fd90432417922e39d0e14f08cea084807407ee3b48cb61f482f18b8ec1969";
pub const ACCEPTANCE: &str = "/var/lib/jetstreamer/horizon212-91656907-retained-controls-collector-build-dec11-v2/accepted-build.json";
pub const ACCEPTANCE_SHA: &str = "1eeec2d1acf9942daf2ecc3270a6e413528a2647d18dcfd96a3716d920fc11d3";
pub const MEMORY: u64 = 5 << 30;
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
        f["schema"] == "foundation-212-91656907-strict-overlap-timeout-event-v1"
            && f["unit"] == OLD_UNIT
            && f["invocation"] == OLD_IID
            && f["cgroup_gone"] == true
            && f["collection_invoked"] == false
            && f["strict_overlap_verified"] == false
            && f["full_private_verification_accepted"] == false
            && f["manager"]["MainPID"] == "0"
            && f["manager"]["ControlPID"] == "0"
            && f["manager"]["ControlGroup"] == ""
            && f["manager"]["Result"] == "exit-code"
            && f["manager"]["ExecMainStatus"] == "1"
            && f["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && f["full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH),
        "foreign timeout evidence"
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
            && t["recorded_positions"] == 21366
            && p["schema"] == "foundation-epoch212-91656907-independent-private-poh-v1"
            && p["terminal"] == reference(format!("{RUNTIME}/terminal.json"), TERMINAL)
            && p["verifier_invocation"] == OLD_IID
            && p["producer_invocation"] == PRODUCER_IID
            && p["positions"] == 21366
            && p["blocks"] == 18700
            && p["skipped_slots"] == 2666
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
        o["schema"] == "foundation-epoch212-91656907-strict-retained-overlap-v1"
            && o["epoch"] == 212
            && o["successor"] == p["terminal"]
            && o["successor_full_poh"] == reference(format!("{OLD}/poh-completion.json"), POH)
            && o["successor_invocation"] == PRODUCER_IID
            && o["successor_archive"] == p["archive"]
            && o["predecessor"]["sha256"]
                == "5cbefd26fbe9ee3db490eb6d3e60930e2996933f38bda658485494053f14fe6a"
            && o["predecessor_full_poh"]["sha256"]
                == "67a3d8d48e5ec8fb5374f81dbe092ede57def4fc44c7311adaac9d689b0c4767"
            && o["predecessor_verified_drain"]["sha256"]
                == "f76d6d46188fdfc678361d96f8eea7cd033a54b98cbfe73d6e8dbafada2fe0a0"
            && o["first_slot"] == 91635542
            && o["last_slot"] == 91649763
            && o["positions"] == 14222
            && o["blocks"] == 12500
            && o["skipped_slots"] == 1722
            && o["raw_write_start"] == 92024232604u64
            && o["raw_write_end_exclusive"] == 92055904684u64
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
        p["schema"] == "foundation-epoch212-strict-overlap-recovery-plan-v1"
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
        a["schema"] == "foundation-epoch212-strict-overlap-recovery-admission-v1"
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
        l["schema"] == "foundation-epoch212-strict-overlap-recovery-launch-v1"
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
        c["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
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
            && c["positions"] == 21366
            && c["blocks"] == 18700
            && c["skipped_slots"] == 2666
            && c["overlap_positions"] == 14222
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["publication_authorized"] == false,
        "foreign composite recovery completion"
    );
    Ok(())
}
pub fn drain_policy(d: &Value, c: &Value, cr: &Value, lr: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-epoch212-91656907-recovered-verification-drain-v1"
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
        let o = json!({"schema":"foundation-epoch212-91656907-strict-retained-overlap-v1","epoch":212,"successor":p["terminal"],"successor_full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"successor_invocation":PRODUCER_IID,"successor_archive":p["archive"],"predecessor":{"sha256":"5cbefd26fbe9ee3db490eb6d3e60930e2996933f38bda658485494053f14fe6a"},"predecessor_full_poh":{"sha256":"67a3d8d48e5ec8fb5374f81dbe092ede57def4fc44c7311adaac9d689b0c4767"},"predecessor_verified_drain":{"sha256":"f76d6d46188fdfc678361d96f8eea7cd033a54b98cbfe73d6e8dbafada2fe0a0"},"first_slot":91635542,"last_slot":91649763,"positions":14222,"blocks":12500,"skipped_slots":1722,"raw_write_start":92024232604u64,"raw_write_end_exclusive":92055904684u64,"strict_overlap_accepted":true,"normalized_sha256":"a".repeat(64),"publication_authorized":false});
        let l = json!({"owner":{"Id":UNIT,"InvocationID":"1234567890abcdef1234567890abcdef"}});
        let c = json!({"schema":"foundation-epoch212-91656907-recovered-full-and-overlap-v1","full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"prior_failure":reference(FAILURE_PATH,FAILURE),"full_poh_invocation":OLD_IID,"original_unit_succeeded":false,"overlap_invocation":l["owner"]["InvocationID"],"terminal":p["terminal"],"archive":p["archive"],"manifest":p["manifest"],"positions":21366,"blocks":18700,"skipped_slots":2666,"overlap_positions":14222,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false});
        (p, o, l, c)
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
            ("positions", json!(14222)),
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
            ("positions", json!(14221)),
            ("blocks", json!(12499)),
            ("skipped_slots", json!(1721)),
            ("raw_write_start", json!(92024232605u64)),
            ("raw_write_end_exclusive", json!(92055904683u64)),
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
        let d = json!({"schema":"foundation-epoch212-91656907-recovered-verification-drain-v1","completion":cr,"recovery_launch":lr,"full_poh_invocation":OLD_IID,"overlap_invocation":c["overlap_invocation"],"original_unit_succeeded":false,"overlap_unit_succeeded":true,"recovery_unit":UNIT,"producer_closed":true,"recovery_cgroup_gone":true,"publication_authorized":false,"pid1_success_cursor":"s=actual"});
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
            "invocation_id":PRODUCER_IID,"recorded_positions":21366,"private_output":{"archive":p["archive"],"manifest":p["manifest"]}});
        p["schema"] = json!("foundation-epoch212-91656907-independent-private-poh-v1");
        p["verifier_invocation"] = json!(OLD_IID);
        p["producer_invocation"] = json!(PRODUCER_IID);
        p["positions"] = json!(21366);
        p["blocks"] = json!(18700);
        p["skipped_slots"] = json!(2666);
        p["full_poh_verified"] = json!(true);
        p["publication_authorized"] = json!(false);
        poh_policy(&t, &p).unwrap();
        for (k, v) in [
            ("verifier_invocation", Value::Null),
            ("positions", json!(21365)),
            ("full_poh_verified", json!(false)),
            ("archive", Value::Null),
            ("terminal", Value::Null),
        ] {
            let mut b = p.clone();
            b[k] = v;
            assert!(poh_policy(&t, &b).is_err(), "{k}");
        }
        let f = json!({"schema":"foundation-212-91656907-strict-overlap-timeout-event-v1","unit":OLD_UNIT,"invocation":OLD_IID,
            "cgroup_gone":true,"collection_invoked":false,"strict_overlap_verified":false,"full_private_verification_accepted":false,
            "manager":{"MainPID":"0","ControlPID":"0","ControlGroup":"","Result":"exit-code","ExecMainStatus":"1"},
            "terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),"full_poh":reference(format!("{OLD}/poh-completion.json"),POH)});
        failure_policy(&f).unwrap();
        for (k, v) in [
            ("collection_invoked", json!(true)),
            ("strict_overlap_verified", json!(true)),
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
        let p = json!({"schema":"foundation-epoch212-strict-overlap-recovery-plan-v1",
            "actor":reference(format!("{STATE}/recover"),&"3".repeat(64)),"comparator":reference(COMPARATOR,COMPARATOR_SHA),
            "comparator_acceptance":reference(ACCEPTANCE,ACCEPTANCE_SHA),"terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),
            "full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"failure":reference(FAILURE_PATH,FAILURE),
            "memory_bytes":MEMORY,"evidence_bytes":EVIDENCE,"comparison_timeout_seconds":1800,
            "collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20,"publication_authorized":false,"replay_authorized":false});
        let a = json!({"schema":"foundation-epoch212-strict-overlap-recovery-admission-v1","plan":pr,"actor":p["actor"],
            "terminal":p["terminal"],"full_poh":p["full_poh"],"failure":p["failure"],"publication_authorized":false,
            "boot_id":"12345678-1234-1234-1234-123456789abc","admitted_unix_ms":1797010000000u64,
            "fit":{"memory_bytes":MEMORY,"evidence_bytes":EVIDENCE,"cpus":[40,41],"siblings":[104,105],
                "collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20,"collection_cpus":[45],"collection_siblings":[109],
                "margins":{"disk":1,"hard_ram":1,"available_ram":1}}});
        l["schema"] = json!("foundation-epoch212-strict-overlap-recovery-launch-v1");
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
