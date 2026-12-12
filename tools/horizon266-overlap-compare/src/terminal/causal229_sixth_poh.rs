//! Independent full-segment verification gates for the repaired epoch 229 worker.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1";
const PROFILE: &str = "a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455";
#[cfg(test)]
const REGISTRATION: &str = "1111111111111111111111111111111111111111111111111111111111111111";
#[cfg(test)]
const INVOCATION: &str = "22222222222222222222222222222222";
const UNIT: &str = "horizon-qualify-229-98994104-bank98989675-disk-v1.service";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1/output/epoch-229-slots-98978469-98994104.jet";
const ANCHOR: &str = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ";
const LAST: &str = "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW";
const STOCK: &str = "7AwQ8hPEzxFxB5UURwMaCTF8WTo6DViB36kLFBXoGQw";

fn evidence(reference: &Value, root: bool) -> Result<Value> {
    let r: Reference = serde_json::from_value(reference.clone())?;
    Ok(serde_json::from_slice(&bound_bytes(
        &r.path, &r.sha256, JSON_LIMIT, root,
    )?)?)
}

// Terminal outputs carry a frozen file identity in addition to the content
// reference. Keep ordinary evidence references strict and validate this exact
// output envelope without discarding its extra integrity fields.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ClosedOutputReference {
    path: PathBuf,
    sha256: String,
    identity: FileIdentity,
}

fn closed_output_policy(
    reference: &ClosedOutputReference,
    actual: FileIdentity,
    expected_path: &Path,
) -> Result<()> {
    ensure!(
        reference.path == expected_path && hex(&reference.sha256, 64),
        "foreign closed output reference"
    );
    ensure!(
        reference.identity == actual && actual.bytes > 0,
        "closed output identity changed"
    );
    Ok(())
}

fn closed_output(value: &Value, expected_path: &Path) -> Result<(ClosedOutputReference, File)> {
    let reference: ClosedOutputReference = serde_json::from_value(value.clone())?;
    ensure!(
        reference.path == expected_path,
        "foreign closed output path"
    );
    let (file, actual) = open(&reference.path)?;
    closed_output_policy(&reference, actual, expected_path)?;
    let meta = file.metadata()?;
    ensure!(
        meta.uid() == 1000 && meta.gid() == 1000 && meta.mode() & 0o7777 == 0o600,
        "changed closed output custody"
    );
    Ok((reference, file))
}

fn source_policy(profile: &Value, source: &Value, segments: &Value, cold: &Value) -> Result<()> {
    ensure!(profile["epoch"]==229 && profile["bootstrap_slot"]==98978468 && profile["first_slot"]==98978469
        && profile["last_slot"]==98994104 && profile["expected_positions"]==15636 && profile["expected_poh_blocks"]==14500
        && profile["expected_terminal_blockhash"]==LAST && profile["strict_overlap_required"]==source["overlap"]
        && source["positions"]==15636 && source["blocks"]==14500 && source["skips"]==1136
        && source["closed_predecessor"]==profile["closed_predecessor"] && source["finalized_edges"]["first"]["parentSlot"]==98986209
        && source["finalized_edges"]["first"]["previousBlockhash"]==source["overlap"]["checkpoint"]["last_blockhash"]
        && source["finalized_edges"]["last"]["blockhash"]==LAST && source["finalized_edges"]["last"]["parentSlot"]==98994103
        && source["finalized_edges"]["last"]["previousBlockhash"]=="CF6uBQ3DdVo2Fo8RgqrEdFWaE9j79jQ4yif9e4RfMTnb", "retained source or edges changed");
    let rows=segments.as_array().context("censuses")?;
    ensure!(rows.len()==2,"two intervals required");
    for (row,(first,last,count,skips)) in rows.iter().zip([(98978469u64,98986209u64,7200u64,541u64),(98986210,98994104,7300,595)]) {
        ensure!(row["epoch"]==229 && row["commitment"]=="finalized" && row["first"]==first && row["last"]==last
             && row["positions"]==last-first+1 && row["produced"]==count && row["skipped"]==skips,"incomplete source segment");
        let mut next=first; let mut seen=Vec::new();
        for r in row["ranges"].as_array().context("source ranges")? {
            let end=r["last"].as_u64().context("page end")?;
            ensure!(r["first"]==next && next<=end && end<=last && r["request"]["params"]==json!([next,end,{"commitment":"finalized"}]),"source page gap");
            let path=string(&r["response"],"path")?;
            ensure!(source["metadata_refs"][path]==r["response"]["sha256"],"source page changed");
            let response=evidence(&r["response"],false)?;
            ensure!(response["id"]==r["request"]["id"] && response["jsonrpc"]=="2.0","foreign response");
            let entries=response["result"].as_array().context("finalized slots")?;
            ensure!(r["count"]==entries.len(),"source count");
            for entry in entries {let slot=entry.as_u64().context("source slot")?;
                ensure!((next..=end).contains(&slot),"source slot outside page"); seen.push(slot);}
            next=end+1;
        }
        ensure!(next==last+1 && seen.len()==count as usize && seen.windows(2).all(|x|x[0]<x[1]) && seen.last()==Some(&last),"incomplete finalized pages");
    }
    let bank = &cold["result"]["checkpoint"];
    let retained = &profile["retained_bank_reference"];
    for key in [
        "slot",
        "slot_complete",
        "bank_hash",
        "accounts_hash",
        "last_blockhash",
        "capitalization",
        "transaction_count",
        "tick_height",
    ] {
        ensure!(
            !bank[key].is_null() && bank[key] == retained[key],
            "cold Bank consensus {key}"
        );
    }
    ensure!(
        bank["slot"] == 98978468
            && bank["slot_complete"] == true
            && bank["last_blockhash"] == ANCHOR
            && bank["next_write_version"] == 114826385320u64
            && bank["write_count"] == 0
            && retained["next_write_version"] == 114805666667u64
            && retained["write_count"] == 2792
            && cold["producer_drained"] == true
            && cold["guard_drained"] == true,
        "cold Bank cursor or drain changed"
    );
    Ok(())
}

pub(crate) fn source() -> Result<Value> {
    let profile = Reference::new(Path::new(STATE).join("profile.json"), PROFILE).read()?;
    let source = evidence(&profile["finalized_source"], false)?;
    ensure!(profile["finalized_source"]["sha256"]=="8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b","source digest");
    let segments=profile["finalized_census_segments"].as_array().context("census refs")?;
    let pages=segments.iter().map(|r|evidence(r,false)).collect::<Result<Vec<_>>>()?;
    let cold=evidence(&profile["bootstrap_bank_witness"],true)?;
    source_policy(&profile,&source,&json!(pages),&cold)?;
    Ok(
        json!({"profile": {"path": format!("{STATE}/profile.json"), "sha256": PROFILE},
        "source": profile["finalized_source"], "census_segments": profile["finalized_census_segments"],
        "bank": profile["bootstrap_bank_witness"], "positions":15636,"blocks":14500,"skipped_slots":1136,
        "publication_authorized":false}),
    )
}

fn terminal_policy(t: &Value) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch229-98994104-bank98989675-disk-terminal-v1"
            && t["epoch"] == 229
            && t["unit"] == UNIT
            && t["invocation_id"].as_str().is_some_and(|v| hex(v, 32))
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["bootstrap_slot"] == 98978468
            && t["first_recorded_slot"] == 98978469
            && t["last_slot"] == 98994104
            && t["recorded_positions"] == 15636
            && t["publication_authorized"] == false,
        "unclosed or foreign causal terminal"
    );
    ensure!(
        t["launch"]["path"] == format!("{STATE}/cadence-registration.json")
            && t["launch"]["sha256"].as_str().is_some_and(|v| hex(v, 64))
            && t["producer"]["Id"] == UNIT
            && t["producer"]["InvocationID"] == t["invocation_id"]
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["Result"] == "success",
        "foreign producer invocation or failure"
    );
    let data = &t["private_output"];
    ensure!(
        data["native_manifest_complete_verified"] == true
            && data["independent_full_poh_verified"] == false
            && data["archive"]["path"] == ARCHIVE
            && data["manifest"]["path"] == format!("{ARCHIVE}.segment.json")
            && data["terminal_checkpoint"]["slot"] == 98994104
            && data["terminal_checkpoint"]["slot_complete"] == true
            && data["terminal_checkpoint"]["last_blockhash"] == LAST
            && data["terminal_checkpoint"]["accounts_hash"]
                == "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
        "unverified causal archive endpoint"
    );
    let envelope = &data["causal_229_evidence"];
    ensure!(
        envelope["signed_markers"]
            .as_array()
            .is_some_and(|v| v.len() == 4)
            && envelope["archive_witnesses"]["transactions"]
                .as_array()
                .is_some_and(|v| v.len() == 2),
        "missing original signed archive proof"
    );
    fifth_closure::check(envelope, string(&t, "invocation_id")?, "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f")?;
    sixth_closure::check(envelope, string(&t, "invocation_id")?, "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f")?;
    let causal = envelope;
    ensure!(
        causal["stock_after_one_leaf_reinsertion"] == STOCK
            && causal["worker_pid"].as_u64().is_some_and(|p| p > 0)
            && causal["banks"].as_array().is_some_and(|b| b.len() == 2)
            && causal["signed_sources"]
                .as_array()
                .is_some_and(|b| b.len() == 2),
        "missing causal signed and one-leaf reconstruction evidence"
    );
    for (i, slot, hash) in [
        (0, 98979571, "74j5eB1SL4UFQXRJy1KWXc51B8q217iGfNkX47YjcNKj"),
        (1, 98979572, "GX4nuyd3Z1UXdYCpFD5dS6R5YWDq8P5tZyRFpsoGFoQ"),
    ] {
        ensure!(
            causal["banks"][i]["slot"] == slot && causal["banks"][i]["bank_hash"] == hash,
            "changed causal Bank"
        );
    }
    let later = &envelope["later_causal_discriminator"];
    ensure!(
        later["stock_after_one_leaf_reinsertion"] == "73b8R9K35xwpgyJSHRpoJdjxCyPfKEVFrPB2s4FazdYF"
            && later["banks"].as_array().is_some_and(|v| v.len() == 4)
            && later["signed_sources"]
                .as_array()
                .is_some_and(|v| v.len() == 2),
        "missing later one-leaf and signed evidence"
    );
    for (i, slot, hash) in [
        (0, 98981866, "BdwcZ6sDyLD5X85MKhD9S9oB1TebEwywzAM2fRLUyEgN"),
        (1, 98981867, "9FE9Z35ViSsWn8p3ohWdfvo86BTDWYV8tz9Z7zYDKieF"),
        (2, 98981868, "2Ebd5J8E3mhBj9wf1zPke9F9E4YV5UgPbWTnBYUJ7jnH"),
        (3, 98981869, "7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD"),
    ] {
        ensure!(
            later["banks"][i]["slot"] == slot && later["banks"][i]["bank_hash"] == hash,
            "changed later causal Bank"
        );
    }
    let third = &envelope["third_causal_discriminator"];
    ensure!(
        third["schema"] == "foundation-229-bank98984299-causal-proof-v1"
            && third["stock_after_one_leaf_reinsertion"]
                == "BKsAXU1kZdeWcBP6sAqyfY8juiUazCJqU6yrhdaJQ3kv"
            && third["producer_invocation_id"] == t["invocation_id"]
            && third["worker_pid"] == causal["worker_pid"]
            && third["banks"].as_array().is_some_and(|v| v.len() == 2)
            && third["signed_sources"]
                .as_array()
                .is_some_and(|v| v.len() == 2)
            && third["independent_full_poh_required"] == true
            && third["publication_authorized"] == false,
        "missing third signed and one-leaf reconstruction evidence"
    );
    for (i, slot, hash) in [
        (0, 98984298, "2VDv8uhwfpQ3yhXeqEwRPZWS1c5LEMLQEJEv5yAxhp2Z"),
        (1, 98984299, "J9MFGGfEu8iJ93FuaE2wV19rrAZhCsWfV6KVWnGd4m2s"),
    ] {
        ensure!(
            third["banks"][i]["slot"] == slot && third["banks"][i]["bank_hash"] == hash,
            "changed third causal Bank"
        );
    }
    let fourth = &envelope["fourth_causal_discriminator"];
    ensure!(
        fourth["schema"] == "foundation-229-bank98985338-causal-proof-v1"
            && fourth["stock_after_one_leaf_reinsertion"]
                == "FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU"
            && fourth["producer_invocation_id"] == t["invocation_id"]
            && fourth["worker_pid"] == causal["worker_pid"]
            && fourth["banks"].as_array().is_some_and(|v| v.len() == 2)
            && fourth["signed_sources"]
                .as_array()
                .is_some_and(|v| v.len() == 2)
            && fourth["independent_full_poh_required"] == true
            && fourth["publication_authorized"] == false,
        "missing fourth signed and one-leaf reconstruction evidence"
    );
    for (i, slot, hash) in [
        (0, 98985337, "5ftcoeQkdrKNf8saJdkzbP2gB5cgu2gjcuXTzTeZfw57"),
        (1, 98985338, "4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt"),
    ] {
        ensure!(
            fourth["banks"][i]["slot"] == slot && fourth["banks"][i]["bank_hash"] == hash,
            "changed fourth causal Bank"
        );
    }
    Ok(())
}

pub(crate) fn terminal(sha: &str) -> Result<Value> {
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t)?;
    source()?;
    let launch = evidence(&t["launch"], true)?;
    ensure!(
        launch["invocation_id"] == t["invocation_id"]
            && launch["unit"] == UNIT
            && launch["profile"]
                == json!({"path":format!("{STATE}/profile.json"),"sha256":PROFILE}),
        "changed causal registration"
    );
    let exit = evidence(&t["pid1_exit"], true)?;
    ensure!(
        exit["producer_invocation"] == t["invocation_id"] && exit["launch"] == t["launch"],
        "foreign PID1 exit"
    );
    let profile = Reference::new(Path::new(STATE).join("profile.json"), PROFILE).read()?;
    let cold = evidence(&profile["bootstrap_bank_witness"], true)?;
    let (archive, archive_file) =
        closed_output(&t["private_output"]["archive"], Path::new(ARCHIVE))?;
    let manifest_path = PathBuf::from(format!("{ARCHIVE}.segment.json"));
    let (manifest_ref, manifest_file) =
        closed_output(&t["private_output"]["manifest"], &manifest_path)?;
    let manifest: Value = serde_json::from_slice(&bound_bytes(
        &manifest_ref.path,
        &manifest_ref.sha256,
        JSON_LIMIT,
        false,
    )?)?;
    ensure!(
        manifest["epoch"] == 229
            && manifest["output_slot_start"] == 98978469
            && manifest["output_slot_count"] == 15636
            && manifest["archive_sha256"] == t["private_output"]["archive"]["sha256"]
            && manifest["bootstrap"] == cold["result"]["checkpoint"]
            && manifest["bootstrap"] == t["private_output"]["bootstrap_checkpoint"]
            && manifest["terminal"] == t["private_output"]["terminal_checkpoint"],
        "foreign segment manifest"
    );
    unchanged(&archive.path, &archive_file, archive.identity)?;
    unchanged(&manifest_ref.path, &manifest_file, manifest_ref.identity)?;
    Ok(t)
}

fn transcript_policy(text: &str) -> Result<()> {
    let lines = text.lines().collect::<Vec<_>>();
    let once = |expected: &str| -> Result<()> {
        ensure!(
            lines.iter().filter(|line| **line == expected).count() == 1,
            "missing or repeated transcript line {expected}"
        );
        Ok(())
    };
    for (label, expected) in [
        ("slots (blk+skipped)", 15636),
        ("slot frames visited", 15636),
        ("blocks", 14500),
        ("skipped slots", 1136),
    ] {
        let prefix = format!("  {label}:");
        let values = lines
            .iter()
            .filter_map(|s| s.strip_prefix(&prefix))
            .collect::<Vec<_>>();
        ensure!(
            values.len() == 1 && values[0].trim().replace(',', "").parse::<u64>()? == expected,
            "wrong {label}"
        );
    }
    let headers = lines
        .iter()
        .filter(|s| s.starts_with("full PoH verify:"))
        .collect::<Vec<_>>();
    ensure!(headers.len() == 1, "missing or duplicate PoH header");
    let buckets = headers[0]
        .strip_prefix("full PoH verify: epoch=229 slot_start=98978469 slot_count=15636 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 14,500 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 14,500 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=98978468 blockhash={ANCHOR}"))
            .count()
            == 1,
        "wrong chain anchor"
    );
    let canonical =
        format!("CANONICAL TERMINAL OK: expected slot=98994104 blockhash={LAST}, actual=");
    ensure!(
        lines.iter().filter(|s| s.starts_with(&canonical)).count() == 1,
        "wrong canonical terminal"
    );
    for (label, expected) in [
        (
            "first block:",
            format!(
                "slot=98978469 parent_slot=98978468 parent_blockhash={ANCHOR} blockhash=FbBG7F8f7by1x1oSoFNRtmxSGPbgCXhXtn52gr7jrMwb"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=98994104 parent_slot=98994103 parent_blockhash=CF6uBQ3DdVo2Fo8RgqrEdFWaE9j79jQ4yif9e4RfMTnb blockhash={LAST}"
            ),
        ),
    ] {
        let found = lines
            .iter()
            .filter_map(|s| s.trim_start().strip_prefix(label))
            .collect::<Vec<_>>();
        ensure!(
            found.len() == 1 && found[0].trim() == expected,
            "foreign block edge"
        );
    }
    Ok(())
}

pub(crate) fn transcript(path: &Path, sha: &str) -> Result<Value> {
    let bytes = bound_bytes(path, sha, 24 << 20, true)?;
    transcript_policy(std::str::from_utf8(&bytes)?)?;
    Ok(
        json!({"positions":15636,"blocks":14500,"skipped_slots":1136,"transcript_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn closed_output_reference_requires_exact_identity_and_shape() {
        let actual = FileIdentity {
            device: 66305,
            inode: 1039241,
            bytes: 2359191687,
            mtime_ns: 1796985722224548840,
            ctime_ns: 1796985722224548840,
        };
        let valid = json!({"path":ARCHIVE,"sha256":"a".repeat(64),"identity":actual});
        let check = |value: Value| -> Result<()> {
            let reference: ClosedOutputReference = serde_json::from_value(value)?;
            closed_output_policy(&reference, actual, Path::new(ARCHIVE))
        };
        check(valid.clone()).unwrap();
        // A richer output reference must not relax ordinary evidence parsing.
        assert!(serde_json::from_value::<Reference>(valid.clone()).is_err());
        for field in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
            let mut changed = valid.clone();
            changed["identity"][field] = json!(1);
            assert!(check(changed).is_err(), "{field}");
            let mut absent = valid.clone();
            absent["identity"].as_object_mut().unwrap().remove(field);
            assert!(check(absent).is_err(), "missing {field}");
        }
        for field in ["path", "sha256", "identity"] {
            let mut absent = valid.clone();
            absent.as_object_mut().unwrap().remove(field);
            assert!(check(absent).is_err(), "missing {field}");
        }
        let mut foreign = valid.clone();
        foreign["path"] = json!("/foreign/archive.jet");
        assert!(check(foreign).is_err());
        let mut bad_hash = valid.clone();
        bad_hash["sha256"] = json!("not-a-sha256");
        assert!(check(bad_hash).is_err());
        let mut unknown = valid.clone();
        unknown["unchecked"] = json!(true);
        assert!(check(unknown).is_err());
        let mut unknown_identity = valid;
        unknown_identity["identity"]["unchecked"] = json!(true);
        assert!(check(unknown_identity).is_err());
    }

    #[test]
    #[ignore = "requires the genuine corrected fourth229 terminal and retained outputs"]
    fn real_corrected_terminal_includes_closed_output_identities() {
        let sha = "70abee6b51b979be8d72df3ed2b02c4821cb2157d3551760e8f65258ff44c4ff";
        let accepted = terminal(sha).unwrap();
        assert_eq!(
            accepted["invocation_id"],
            "3e8d70912987480bb7e8efec980faea3"
        );
        assert_eq!(
            accepted["private_output"]["archive"]["identity"]["inode"],
            1039241
        );
        assert_eq!(
            accepted["private_output"]["independent_full_poh_verified"],
            false
        );
    }

    fn valid_transcript() -> String {
        format!(
            "full PoH verify: epoch=229 slot_start=98978469 slot_count=15636 buckets=12 threads=2\n  slots (blk+skipped): 15,636\n  slot frames visited: 15,636\n  blocks: 14,500\n  skipped slots: 1,136\n  PoH recompute: 14,500 OK, 0 mismatched\n  blockhash chain intact across all 14,500 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=98978468 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=98994104 blockhash={LAST}, actual=Some(expected)\nfirst block: slot=98978469 parent_slot=98978468 parent_blockhash={ANCHOR} blockhash=FbBG7F8f7by1x1oSoFNRtmxSGPbgCXhXtn52gr7jrMwb\nlast block: slot=98994104 parent_slot=98994103 parent_blockhash=CF6uBQ3DdVo2Fo8RgqrEdFWaE9j79jQ4yif9e4RfMTnb blockhash={LAST}\n"
        )
    }
    #[test]
    fn complete_poh_and_all_edges_required() {
        let text = valid_transcript();
        transcript_policy(&text).unwrap();
        for (old, new) in [
            ("15,636", "7,740"),
            ("14,500", "7,199"),
            ("1,136", "540"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=1"),
            ("epoch=229", "epoch=230"),
            ("parent_slot=98994103", "parent_slot=98994102"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(old, new)).is_err(), "{old}");
        }
        assert!(transcript_policy(&(text.clone() + "  blocks: 14,500\n")).is_err());
        for line in text.lines() {
            assert!(
                transcript_policy(&text.replacen(&format!("{line}\n"), "", 1)).is_err(),
                "{line}"
            );
        }
    }
    #[test]
    fn terminal_rejects_failed_foreign_and_unsigned_causal_evidence() {
        let mut t = json!({"schema":"foundation-epoch229-98994104-bank98989675-disk-terminal-v1",
            "epoch":229,"unit":UNIT,"invocation_id":INVOCATION,"state":"checkpoint-verified","failure":null,
            "producer_drained":true,"guard_drained":true,"bootstrap_slot":98978468,"first_recorded_slot":98978469,
            "last_slot":98994104,"recorded_positions":15636,"publication_authorized":false,
            "launch":{"path":format!("{STATE}/cadence-registration.json"),"sha256":REGISTRATION},
            "producer":{"Id":UNIT,"InvocationID":INVOCATION,"ExecMainStatus":"0","Result":"success"},
            "private_output":{"native_manifest_complete_verified":true,"independent_full_poh_verified":false,
                "archive":{"path":ARCHIVE},"manifest":{"path":format!("{ARCHIVE}.segment.json")},
                "terminal_checkpoint":{"slot":98994104,"slot_complete":true,"last_blockhash":LAST,
                    "accounts_hash":"EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy"},
                "causal_229_evidence":{"signed_markers":[{},{},{},{}],"archive_witnesses":{"transactions":[{},{}]},"stock_after_one_leaf_reinsertion":STOCK,"worker_pid":42,
                    "banks":[{"slot":98979571,"bank_hash":"74j5eB1SL4UFQXRJy1KWXc51B8q217iGfNkX47YjcNKj"},
                        {"slot":98979572,"bank_hash":"GX4nuyd3Z1UXdYCpFD5dS6R5YWDq8P5tZyRFpsoGFoQ"}],
                    "signed_sources":[{},{}],
                    "later_causal_discriminator":{"stock_after_one_leaf_reinsertion":"73b8R9K35xwpgyJSHRpoJdjxCyPfKEVFrPB2s4FazdYF",
                    "banks":[{"slot":98981866,"bank_hash":"BdwcZ6sDyLD5X85MKhD9S9oB1TebEwywzAM2fRLUyEgN"},
                        {"slot":98981867,"bank_hash":"9FE9Z35ViSsWn8p3ohWdfvo86BTDWYV8tz9Z7zYDKieF"},
                        {"slot":98981868,"bank_hash":"2Ebd5J8E3mhBj9wf1zPke9F9E4YV5UgPbWTnBYUJ7jnH"},
                        {"slot":98981869,"bank_hash":"7wvHgmR8zCgqMnws2mPKtiUEQfTWTyXmrjkTqUWRYWHD"}],
                    "signed_sources":[{},{}]}}}});
        t["private_output"]["causal_229_evidence"]["third_causal_discriminator"] = json!({
            "schema":"foundation-229-bank98984299-causal-proof-v1","stock_after_one_leaf_reinsertion":"BKsAXU1kZdeWcBP6sAqyfY8juiUazCJqU6yrhdaJQ3kv",
            "producer_invocation_id":INVOCATION,"worker_pid":42,"signed_sources":[{},{}],"independent_full_poh_required":true,"publication_authorized":false,
            "banks":[{"slot":98984298,"bank_hash":"2VDv8uhwfpQ3yhXeqEwRPZWS1c5LEMLQEJEv5yAxhp2Z"},{"slot":98984299,"bank_hash":"J9MFGGfEu8iJ93FuaE2wV19rrAZhCsWfV6KVWnGd4m2s"}]});
        t["private_output"]["causal_229_evidence"]["fourth_causal_discriminator"] = json!({
            "schema":"foundation-229-bank98985338-causal-proof-v1","stock_after_one_leaf_reinsertion":"FYz18hEYTvMf28Sw4ppndFAARb3NU1NNyYysYzdU6jEU",
            "producer_invocation_id":INVOCATION,"worker_pid":42,"signed_sources":[{},{}],"independent_full_poh_required":true,"publication_authorized":false,
            "banks":[{"slot":98985337,"bank_hash":"5ftcoeQkdrKNf8saJdkzbP2gB5cgu2gjcuXTzTeZfw57"},{"slot":98985338,"bank_hash":"4Hz6PbrWEpFsBCVo4VTy4XjULyD1QXSQWPK9RMkxvRnt"}]});
        let env = &mut t["private_output"]["causal_229_evidence"];
        env["worker_sha256"] = json!("ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f");
        env["worker_executable"] = json!("/test/worker");
        env["fifth_causal_discriminator"] = serde_json::from_str(include_str!("fifth-terminal-policy-fixture.json")).unwrap();
        env["fifth_causal_discriminator"]["worker_sha256"] = json!("ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f");
        env["sixth_causal_discriminator"] = serde_json::from_str(include_str!("sixth-terminal-policy-fixture.json")).unwrap();
        terminal_policy(&t).unwrap();
        for (pointer, value) in [
            ("/private_output/causal_229_evidence/fifth_causal_discriminator/producer_invocation_id", json!("0".repeat(32))),
            ("/private_output/causal_229_evidence/fifth_causal_discriminator/stock_after_one_leaf_reinsertion", json!("foreign")),
            ("/private_output/causal_229_evidence/fifth_causal_discriminator/banks/1/bank_hash", json!("foreign")),
            ("/private_output/causal_229_evidence/fifth_causal_discriminator/signed_sources/0/sha256", json!("foreign")),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/producer_invocation_id", json!("0".repeat(32))),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/stock_after_one_leaf_reinsertion", json!("foreign")),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/banks/1/bank_hash", json!("foreign")),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/signed_sources/0/sha256", json!("foreign")),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/signed_archive_witnesses/vote/block_transaction_index", json!(1)),
            ("/private_output/causal_229_evidence/sixth_causal_discriminator/worker_sha256", json!("foreign")),
            (
                "/private_output/causal_229_evidence/third_causal_discriminator",
                json!({}),
            ),
            (
                "/private_output/causal_229_evidence/third_causal_discriminator/banks/1/bank_hash",
                json!(STOCK),
            ),
            (
                "/private_output/causal_229_evidence/third_causal_discriminator/producer_invocation_id",
                json!("0".repeat(32)),
            ),
            (
                "/private_output/causal_229_evidence/third_causal_discriminator/signed_sources",
                json!([]),
            ),
            (
                "/private_output/causal_229_evidence/third_causal_discriminator/worker_pid",
                json!(43),
            ),
            (
                "/private_output/causal_229_evidence/fourth_causal_discriminator",
                json!({}),
            ),
            (
                "/private_output/causal_229_evidence/fourth_causal_discriminator/banks/1/bank_hash",
                json!(STOCK),
            ),
            (
                "/private_output/causal_229_evidence/fourth_causal_discriminator/producer_invocation_id",
                json!("0".repeat(32)),
            ),
            (
                "/private_output/causal_229_evidence/fourth_causal_discriminator/signed_sources",
                json!([]),
            ),
            (
                "/private_output/causal_229_evidence/fourth_causal_discriminator/worker_pid",
                json!(43),
            ),
            ("/invocation_id", json!("0cbdac0922de46889b5232f73285556e")),
            ("/state", json!("failed-needs-repair")),
            ("/failure", json!("Custom(2)")),
            ("/producer_drained", json!(false)),
            ("/guard_drained", json!(false)),
            ("/recorded_positions", json!(7740)),
            ("/publication_authorized", json!(true)),
            ("/launch/sha256", json!("not-a-digest")),
            ("/launch/path", json!("/foreign/registration.json")),
            (
                "/private_output/causal_229_evidence/later_causal_discriminator/stock_after_one_leaf_reinsertion",
                json!(STOCK),
            ),
            (
                "/private_output/causal_229_evidence/later_causal_discriminator/banks/2/bank_hash",
                json!(STOCK),
            ),
            (
                "/private_output/causal_229_evidence/later_causal_discriminator/signed_sources",
                json!([]),
            ),
            ("/producer/ExecMainStatus", json!("1")),
            ("/private_output/independent_full_poh_verified", json!(true)),
            (
                "/private_output/causal_229_evidence/stock_after_one_leaf_reinsertion",
                json!("foreign"),
            ),
            (
                "/private_output/causal_229_evidence/banks/1/bank_hash",
                json!(STOCK),
            ),
            (
                "/private_output/causal_229_evidence/signed_sources",
                json!([]),
            ),
        ] {
            let old = t.pointer(pointer).unwrap().clone();
            *t.pointer_mut(pointer).unwrap() = value;
            assert!(terminal_policy(&t).is_err(), "{pointer}");
            *t.pointer_mut(pointer).unwrap() = old;
        }
    }
    #[test]
    #[ignore = "requires exact sealed causal source inputs"]
    fn real_causal_source_and_bank_are_bound() {
        source().unwrap();
        let p = Reference::new(Path::new(STATE).join("profile.json"), PROFILE)
            .read()
            .unwrap();
        let s = evidence(&p["finalized_source"], false).unwrap();
        let c=json!(p["finalized_census_segments"].as_array().unwrap().iter().map(|r|evidence(r,false).unwrap()).collect::<Vec<_>>());
        let b=evidence(&p["bootstrap_bank_witness"],true).unwrap();
        for idx in 0..2 { for key in ["positions","produced","skipped"] {
            let mut wrong=c.clone(); wrong[idx][key]=json!(0);
            assert!(source_policy(&p,&s,&wrong,&b).is_err());}}
        for key in ["next_write_version", "write_count", "slot", "bank_hash"] {
            let mut wrong = b.clone();
            wrong["result"]["checkpoint"][key] = json!(1);
            assert!(source_policy(&p, &s, &c, &wrong).is_err());
        }
        let mut wrong = s.clone();
        wrong["finalized_edges"]["last"]["blockhash"] = json!("foreign");
        assert!(source_policy(&p, &wrong, &c, &b).is_err());
    }
}

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs"]
mod fifth_closure;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs"]
mod sixth_closure;
