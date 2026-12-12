use super::*;

const PROFILE: &str = "fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc";
const PLAN: &str = "c2b63bee3312b4e516c58093e6c1f5bb24a797bc3f788dfc533f9e9c529d8e04";
const REGISTRATION: &str = "df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765";
const EXIT: &str = "d46d8e8fe3a970a4e74c21676348f92babcb8d629fb8d0b16ff01646c1ebb8e4";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon264-114128536-direct-bootstrap-intake-dec10-v1/custody.json";
const CUSTODY_SHA: &str = "03f83850bf0015d9fdbae62d1903c7a0fbffcb8b032507e54073eb460422ff90";
const BOOTSTRAP: &str = "/home/ubuntu/.jetstreamer-private/epoch264-114128536-successor-bootstrap-intake-v1/snapshot-114128536-8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2.tar.zst";
const INDEX_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v4/ledger/compact-indexes";
const INDEX263: &str = "263/epoch-263-bafyreigxrmfqit5ucwl5kvsoqzxsy5cac2zythn24mqaszbyup7xb75erm-mainnet-slot-to-cid.index";
const INDEX264_CID: &str = "264/epoch-264-bafyreidjr3q2eqeytn3eyapobwzwrb6iw5tiu3ovsrc5akqblbysgzahgi-mainnet-cid-to-offset-and-size.index";
const INDEX264_SLOT: &str = "264/epoch-264-bafyreidjr3q2eqeytn3eyapobwzwrb6iw5tiu3ovsrc5akqblbysgzahgi-mainnet-slot-to-cid.index";

fn reference(name: &str, sha: &str) -> Value {
    json!({"path":Path::new(STATE).join(name),"sha256":sha})
}

// Only small, pinned control receipts are opened for reading. No retained payload is read.
fn pinned_json(path: &Path, expected: &str) -> Result<Value> {
    let mut file = absolute(path, libc::O_RDONLY | libc::O_NONBLOCK)?;
    let before = Stamp::of(&file)?;
    ensure!(
        before.regular()
            && before.uid == 0
            && before.links == 1
            && before.mode & 0o7022 == 0
            && before.size <= 1 << 20,
        "unsafe or oversized control receipt {}",
        path.display()
    );
    let mut bytes = Vec::new();
    (&mut file).take((1 << 20) + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == before.size
            && before == Stamp::of(&file)?
            && before == Stamp::of(&absolute(path, libc::O_PATH)?)?
            && format!("{:x}", Sha256::digest(&bytes)) == expected,
        "control receipt changed {}",
        path.display()
    );
    Ok(serde_json::from_slice(&bytes)?)
}

fn bound_reference(value: &Value) -> Result<Value> {
    let path = Path::new(value["path"].as_str().context("missing control path")?);
    ensure!(
        path.starts_with(STATE) || path == Path::new(CUSTODY),
        "foreign control path"
    );
    pinned_json(
        path,
        value["sha256"].as_str().context("missing control digest")?,
    )
}

fn failed_values(t: &Value, i: &Value, d: &Value, e: &Value, r: &Value, g: &Value) -> Result<()> {
    ensure!(
        t["epoch"] == 264
            && t["unit"] == UNIT
            && t["invocation_id"] == IID
            && t["bootstrap_slot"] == 114128536
            && t["first_slot"] == 114128537
            && t["last_slot"] == 114149276
            && t["state"] == "failed-needs-repair"
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t.get("private_output") == Some(&Value::Null)
            && t["publication_authorized"] == false
            && t["pid1_exit"] == reference("exit/pid1-exit.json", EXIT)
            && t["launch"] == reference("cadence-registration.json", REGISTRATION),
        "wrong failed terminal"
    );
    ensure!(
        e["producer_invocation"] == IID
            && e["producer_pid"] == 2521242
            && e["properties"] == t["producer"]
            && e["launch"] == t["launch"]
            && e["boot_id"] == t["boot_id"],
        "wrong original PID1 exit"
    );
    for (field, expected) in [
        ("Id", UNIT),
        ("InvocationID", IID),
        ("ExecMainCode", "2"),
        ("ExecMainStatus", "15"),
        ("ActiveState", "inactive"),
        ("SubState", "dead"),
        ("MainPID", "0"),
        ("ControlPID", "0"),
        ("ControlGroup", ""),
        ("Job", ""),
    ] {
        ensure!(
            t["producer"][field] == expected,
            "wrong producer termination {field}"
        );
    }
    ensure!(
        r["invocation_id"] == IID
            && r["run_root"] == RUN
            && r["unit"] == UNIT
            && r["epoch"] == 264
            && r["main_pid"] == 2521242
            && r["bootstrap_slot"] == 114128536
            && r["target_slot"] == 114149276
            && r["profile"] == reference("profile.json", PROFILE)
            && r["guard_plan"] == reference("guard-plan.json", PLAN)
            && r["bootstrap_custody"] == json!({"path":CUSTODY,"sha256":CUSTODY_SHA})
            && r["canonical_epoch_publication_authorized"] == false
            && r["r2_mutations"] == false
            && r["remote_mutations"] == false,
        "wrong failed registration"
    );
    let s = &i["sample"];
    let observation = &s["root_physical_observation"];
    ensure!(
        i["reason"] == "root-physical-budget"
            && i["producer_invocation_id"] == IID
            && d["producer_invocation_id"] == IID
            && i["plan_sha256"] == PLAN
            && d["plan_sha256"] == PLAN
            && s["plan_sha256"] == PLAN
            && s["plan"] == format!("{STATE}/guard-plan.json")
            && s["guard_invocation_id"] == "988a9d1b8d224d2eb6d833d1ced8af7d"
            && s["producer_invocation_id"] == IID
            && s["trip_reason"] == i["reason"]
            && s["producer"]["pid"] == r["main_pid"]
            && observation["exceeds_budget"] == true
            && observation["conservative_physical_bytes"] == 412978851840u64
            && observation["maximum_physical_bytes"] == 412316860416u64
            && s["maximum_root_physical_bytes"] == 412316860416u64
            && s["available_bytes"] == 1783775371264u64
            && s.get("root_physical_observation_error") == Some(&Value::Null),
        "wrong original budget stop"
    );
    ensure!(
        d["intent"] == format!("{STATE}/guard-receipts/stop-intent.json")
            && d["terminal"]["invocation_id"] == IID
            && d["terminal"]["active"] == "inactive"
            && d["terminal"]["pid"] == 0
            && d["terminal"]["cgroup"] == ""
            && d["terminal"]["sub"] == "dead",
        "original guard drain not bound"
    );
    for value in [s, d] {
        for field in ["scratch_deleted", "r2_mutations", "remote_mutations"] {
            ensure!(value[field] == false, "unexpected {field}");
        }
    }
    ensure!(
        g["unit"] == UNIT
            && g["invocation_id"] == IID
            && g["worker_root"] == RUN
            && g["maximum_root_physical_bytes"] == 412316860416u64
            && g["receipt_directory"] == format!("{STATE}/guard-receipts"),
        "wrong original guard plan"
    );
    Ok(())
}

// These are identities recorded in the pinned profile, not claims of fresh payload verification.
// Neither the source paths nor their bind destinations are opened by this classifier.
fn held_bindings(p: &Value) -> Result<()> {
    ensure!(
        p["run_root"] == RUN
            && p["filesystem_device"] == DEVICE
            && p["epoch"] == 264
            && p["bootstrap_slot"] == 114128536
            && p["last_slot"] == 114149276
            && p["publication_authorized"] == false,
        "wrong original profile"
    );
    let bindings = p["readonly_bindings"]
        .as_array()
        .context("missing held inputs")?;
    let originals = [
        ("bootstrap", BOOTSTRAP.to_string(), format!("input/{}",Path::new(BOOTSTRAP).file_name().unwrap().to_str().unwrap()),42205950u64,15549422023u64),
        ("genesis", "/var/lib/jetstreamer/horizon-foundation-holding-probe-input-v1/genesis.tar.bz2".into(), "ledger/genesis.tar.bz2".into(),236832890,20144),
        ("raw-slot-range", "/var/lib/jetstreamer/horizon263-source-qualified-v1/epoch-263-slot-ranges.candidate.raw".into(), "index/epoch-263-slot-ranges.raw".into(),176900226,5184000),
        ("raw-slot-range", "/var/lib/jetstreamer/horizon264-114058310-slot-ranges-v1/epoch-264-slot-ranges.raw".into(), "index/epoch-264-slot-ranges.raw".into(),203482682,5184000),
        ("slot-to-cid",format!("{INDEX_ROOT}/{INDEX263}"),format!("ledger/compact-indexes/{INDEX263}"),5587167,15528868),
        ("cid-to-offset-and-size",format!("{INDEX_ROOT}/{INDEX264_CID}"),format!("ledger/compact-indexes/{INDEX264_CID}"),5587170,11370508842),
        ("slot-to-cid",format!("{INDEX_ROOT}/{INDEX264_SLOT}"),format!("ledger/compact-indexes/{INDEX264_SLOT}"),5587169,15875725),
    ];
    ensure!(bindings.len() == originals.len(), "wrong held input count");
    let scratch = Path::new(RUN).join("scratch");
    for (v, (kind, path, destination, inode, size)) in bindings.iter().zip(originals) {
        ensure!(
            v["kind"] == kind
                && v["path"] == path
                && v["destination"] == format!("{RUN}/{destination}")
                && v["device"] == DEVICE
                && v["inode"] == inode
                && v["size"] == size,
            "held input binding changed"
        );
        for field in ["path", "destination"] {
            let held = Path::new(v[field].as_str().context("missing held path")?);
            ensure!(
                held.is_absolute() && !held.starts_with(&scratch) && !scratch.starts_with(held),
                "held input overlaps scratch"
            );
        }
    }
    Ok(())
}

pub(super) fn failed() -> Result<()> {
    let read = |name: &str, hash: &str| pinned_json(&Path::new(STATE).join(name), hash);
    let t = read(
        "terminal.json",
        "47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26",
    )?;
    let i = read(
        "guard-receipts/stop-intent.json",
        "7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21",
    )?;
    let d = read(
        "guard-receipts/stop-completion.json",
        "bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8",
    )?;
    let e = read("exit/pid1-exit.json", EXIT)?;
    let r = read("cadence-registration.json", REGISTRATION)?;
    let g = read("guard-plan.json", PLAN)?;
    failed_values(&t, &i, &d, &e, &r, &g)?;
    held_bindings(&read("profile.json", PROFILE)?)?;
    for field in [
        "admission",
        "guard_release_fit",
        "runner_plan",
        "launch_token",
        "active_guard",
        "bootstrap_custody",
    ] {
        bound_reference(&r[field])?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn sample() -> [Value; 6] {
        let producer = json!({"Id":UNIT,"InvocationID":IID,"ExecMainCode":"2","ExecMainStatus":"15","ActiveState":"inactive","SubState":"dead","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""});
        let t = json!({"epoch":264,"unit":UNIT,"invocation_id":IID,"bootstrap_slot":114128536,"first_slot":114128537,"last_slot":114149276,"state":"failed-needs-repair","producer_drained":true,"guard_drained":true,"private_output":null,"publication_authorized":false,"pid1_exit":reference("exit/pid1-exit.json",EXIT),"launch":reference("cadence-registration.json",REGISTRATION),"producer":producer,"boot_id":"original-boot"});
        let e = json!({"producer_invocation":IID,"producer_pid":2521242,"properties":producer,"launch":t["launch"],"boot_id":t["boot_id"]});
        let r = json!({"epoch":264,"unit":UNIT,"invocation_id":IID,"run_root":RUN,"main_pid":2521242,"bootstrap_slot":114128536,"target_slot":114149276,"profile":reference("profile.json",PROFILE),"guard_plan":reference("guard-plan.json",PLAN),"bootstrap_custody":{"path":CUSTODY,"sha256":CUSTODY_SHA},"canonical_epoch_publication_authorized":false,"r2_mutations":false,"remote_mutations":false});
        let i = json!({"reason":"root-physical-budget","producer_invocation_id":IID,"plan_sha256":PLAN,"sample":{"plan_sha256":PLAN,"plan":format!("{STATE}/guard-plan.json"),"guard_invocation_id":"988a9d1b8d224d2eb6d833d1ced8af7d","producer_invocation_id":IID,"trip_reason":"root-physical-budget","producer":{"pid":2521242},"root_physical_observation":{"exceeds_budget":true,"conservative_physical_bytes":412978851840u64,"maximum_physical_bytes":412316860416u64},"maximum_root_physical_bytes":412316860416u64,"available_bytes":1783775371264u64,"root_physical_observation_error":null,"scratch_deleted":false,"r2_mutations":false,"remote_mutations":false}});
        let d = json!({"producer_invocation_id":IID,"plan_sha256":PLAN,"intent":format!("{STATE}/guard-receipts/stop-intent.json"),"terminal":{"invocation_id":IID,"active":"inactive","pid":0,"cgroup":"","sub":"dead"},"scratch_deleted":false,"r2_mutations":false,"remote_mutations":false});
        let g = json!({"unit":UNIT,"invocation_id":IID,"worker_root":RUN,"maximum_root_physical_bytes":412316860416u64,"receipt_directory":format!("{STATE}/guard-receipts")});
        [t, i, d, e, r, g]
    }
    #[test]
    fn failed_only() {
        let docs = sample();
        let check = |a: &[Value; 6]| failed_values(&a[0], &a[1], &a[2], &a[3], &a[4], &a[5]);
        check(&docs).unwrap();
        for (which, pointer, value) in [
            (0, "/guard_drained", json!(false)),
            (0, "/producer_drained", json!(false)),
            (0, "/state", json!("complete")),
            (0, "/private_output", json!({"path":"out"})),
            (0, "/last_slot", json!(114141852)),
            (0, "/invocation_id", json!("replacement")),
            (0, "/publication_authorized", json!(true)),
            (0, "/pid1_exit/sha256", json!("other")),
            (0, "/producer/ExecMainStatus", json!("0")),
            (0, "/producer/MainPID", json!("2521242")),
            (1, "/reason", json!("free-space")),
            (1, "/sample/available_bytes", json!(0)),
            (
                1,
                "/sample/root_physical_observation/conservative_physical_bytes",
                json!(1),
            ),
            (
                1,
                "/sample/root_physical_observation_error",
                json!("failed"),
            ),
            (1, "/sample/scratch_deleted", json!(true)),
            (1, "/sample/remote_mutations", json!(true)),
            (2, "/terminal/invocation_id", json!("other")),
            (2, "/terminal/pid", json!(1)),
            (2, "/r2_mutations", json!(true)),
            (3, "/producer_invocation", json!("other")),
            (3, "/boot_id", json!("new-boot")),
            (4, "/run_root", json!(format!("{RUN}-v2"))),
            (4, "/profile/sha256", json!("other")),
            (4, "/remote_mutations", json!(true)),
            (5, "/worker_root", json!("/different")),
            (5, "/maximum_root_physical_bytes", json!(576u64 << 30)),
        ] {
            let mut changed = docs.clone();
            *changed[which].pointer_mut(pointer).unwrap() = value;
            assert!(
                check(&changed).is_err(),
                "accepted mutation {which}:{pointer}"
            );
        }
        let mut missing = docs.clone();
        missing[0].as_object_mut().unwrap().remove("private_output");
        assert!(check(&missing).is_err());
    }
}

#[test]
#[ignore = "reads only pinned original failure and control receipts; never payloads or live units"]
fn genuine_failed_evidence() {
    failed().unwrap();
    let profile = pinned_json(&Path::new(STATE).join("profile.json"), PROFILE).unwrap();
    for (pointer, value) in [
        (
            "/readonly_bindings/0/path",
            json!(format!("{RUN}/scratch/input")),
        ),
        (
            "/readonly_bindings/1/destination",
            json!(format!("{RUN}/scratch/genesis.tar.bz2")),
        ),
        ("/readonly_bindings/2/inode", json!(1)),
        ("/readonly_bindings/3/size", json!(1)),
        ("/readonly_bindings/4/kind", json!("other")),
        ("/readonly_bindings/5/device", json!(1)),
        ("/readonly_bindings/6/path", json!("/another-input")),
    ] {
        let mut changed = profile.clone();
        *changed.pointer_mut(pointer).unwrap() = value;
        assert!(
            held_bindings(&changed).is_err(),
            "accepted held-input mutation {pointer}"
        );
    }
    let mut missing = profile.clone();
    missing["readonly_bindings"].as_array_mut().unwrap().pop();
    assert!(held_bindings(&missing).is_err());
}
