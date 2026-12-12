use super::*;
const CAUSE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-99689371-budget-failure-dec12-v1/cause.json";
const PROFILE: &str = "22d979e92321bfd3072d8af0b6029a2e599f8f416c751e856431a0c370027e18";
fn string<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("missing {k}"))
}
fn pinned_bytes(p: &Path, max: u64, expected: &str) -> Result<Vec<u8>> {
    let mut file = absolute(p, libc::O_RDONLY | libc::O_NONBLOCK)?;
    let before = Stamp::of(&file)?;
    ensure!(
        before.regular() && before.size <= max,
        "oversized/nonregular {}",
        p.display()
    );
    let mut b = Vec::new();
    (&mut file).take(max + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 == before.size
            && before == Stamp::of(&file)?
            && before == Stamp::of(&absolute(p, libc::O_PATH)?)?
            && format!("{:x}", Sha256::digest(&b)) == expected,
        "changed evidence {}",
        p.display()
    );
    Ok(b)
}
pub(super) fn pinned_json(p: &Path, max: u64, h: &str) -> Result<Value> {
    Ok(serde_json::from_slice(&pinned_bytes(p, max, h)?)?)
}
fn ref_json(v: &Value) -> Result<Value> {
    pinned_json(Path::new(string(v, "path")?), 8 << 20, string(v, "sha256")?)
}
fn digest_ref(v: &Value) -> Result<Stamp> {
    let p = Path::new(string(v, "path")?);
    let mut f = absolute(p, libc::O_RDONLY | libc::O_NONBLOCK)?;
    let m = Stamp::of(&f)?;
    ensure!(
        m.regular() && m.size <= 12 << 30,
        "oversized/nonregular input"
    );
    let mut buf = vec![0; 1 << 20];
    let mut sha = Sha256::new();
    let mut n = 0u64;
    loop {
        let k = f.read(&mut buf)?;
        if k == 0 {
            break;
        }
        n += k as u64;
        ensure!(n <= m.size, "input grew");
        sha.update(&buf[..k]);
    }
    ensure!(
        n == m.size
            && m == Stamp::of(&f)?
            && m == Stamp::of(&absolute(p, libc::O_PATH)?)?
            && format!("{:x}", sha.finalize()) == string(v, "sha256")?,
        "retained input drift {}",
        p.display()
    );
    Ok(m)
}
fn failed_values(c: &Value, t: &Value, r: &Value, g: &Value) -> Result<()> {
    ensure!(
        c["trigger"] == "root-physical-budget"
            && c["size"] == 206803169280u64
            && c["ceiling"] == 206158430208u64
            && c["checkpoint_verified"] == false
            && c["publication_authorized"] == false,
        "cause not the failed disk budget"
    );
    ensure!(
        t["state"] == "failed-needs-repair"
            && t["invocation_id"] == IID
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t.get("private_output") == Some(&Value::Null)
            && t["publication_authorized"] == false
            && t["epoch"] == 230
            && t["last_slot"] == 99689371,
        "terminal does not prove original failed drain"
    );
    ensure!(
        c["producer"]["Id"] == UNIT
            && c["producer"]["InvocationID"] == IID
            && c["producer"]["MainPID"] == "0"
            && c["producer"]["ExecMainCode"] == "2"
            && c["producer"]["ExecMainStatus"] == "15"
            && c["producer"]["ControlGroup"] == "",
        "unexpected producer termination"
    );
    ensure!(
        r["invocation_id"] == IID
            && r["run_root"] == RUN
            && r["unit"] == UNIT
            && r["profile"]["sha256"] == PROFILE
            && r["r2_mutations"] == false,
        "wrong registration"
    );
    ensure!(
        g["producer_invocation_id"] == IID
            && g["producer"]["pid"] == r["main_pid"]
            && g["trip_reason"] == c["trigger"]
            && g["maximum_root_physical_bytes"] == c["ceiling"]
            && g["root_physical_observation"]["conservative_physical_bytes"] == c["size"],
        "guard evidence mismatch"
    );
    Ok(())
}
pub(super) fn failed() -> Result<()> {
    let c = pinned_json(
        Path::new(CAUSE),
        1 << 20,
        "31d76977b7e6b4a9bc11072a2e2736d50e8262b6bea32b4809f88d2ef7c6f983",
    )?;
    let t = pinned_json(
        &Path::new(STATE).join("terminal.json"),
        1 << 20,
        "baa8bf9f5257946f9f4b8045a317ce50c087a045949b3801335a10eeab5d4e0a",
    )?;
    let r = ref_json(&t["launch"])?;
    let g = ref_json(&c["guard"])?;
    ref_json(&c["last_progress"])?;
    failed_values(&c, &t, &r, &g)?;
    for field in [
        "admission",
        "guard_plan",
        "guard_release_fit",
        "runner_plan",
        "launch_token",
        "active_guard",
        "bootstrap_custody",
    ] {
        ref_json(&r[field])?;
    }
    Ok(())
}
fn profile() -> Result<Value> {
    pinned_json(&Path::new(STATE).join("profile.json"), 4 << 20, PROFILE)
}
fn originals(m: &Stamp, v: &Value) -> Result<()> {
    ensure!(
        v["device"] == m.dev
            && v["inode"] == m.ino
            && v["uid"] == m.uid
            && v["gid"] == m.gid
            && v["mode"] == (m.mode & 0o7777)
            && v["size"] == m.size,
        "retained input identity drift"
    );
    for (k, (sec, ns)) in [("ctime_ns", m.ctime), ("mtime_ns", m.mtime)] {
        ensure!(
            v[k].as_i64()
                == sec
                    .checked_mul(1_000_000_000)
                    .and_then(|v| v.checked_add(ns)),
            "retained input timestamp drift"
        );
    }
    Ok(())
}
pub(super) fn retained() -> Result<()> {
    let p = profile()?;
    ensure!(
        p["run_root"] == RUN && p["filesystem_device"] == DEVICE,
        "wrong reproduction profile"
    );
    let bindings = p["readonly_bindings"]
        .as_array()
        .context("missing originals")?;
    ensure!(bindings.len() == 4, "wrong readonly roster");
    for (v, kind) in bindings.iter().zip([
        "bootstrap",
        "slot-to-cid",
        "cid-to-offset-and-size",
        "genesis",
    ]) {
        ensure!(v["kind"] == kind, "wrong original");
        originals(&digest_ref(v)?, v)?;
    }
    for field in [
        "checkpoint_names",
        "node",
        "worker",
        "guard",
        "extent",
        "bootstrap_custody",
        "bootstrap_bank_witness",
        "source",
        "predecessor_completion",
        "predecessor_full_poh",
        "predecessor_poh_drain",
        "predecessor_strict_overlap",
        "predecessor_terminal",
        "producer_deployment",
        "fixture_pid1_drain",
    ] {
        digest_ref(&p[field]).with_context(|| format!("profile {field}"))?;
    }
    digest_ref(
        &json!({"path":Path::new(RUN).join(PARENT).join("bound-worker/historical-worker"),"sha256":p["worker"]["sha256"]}),
    )?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn failed_only() {
        let c = json!({"trigger":"root-physical-budget","size":206803169280u64,"ceiling":206158430208u64,"checkpoint_verified":false,"publication_authorized":false,"producer":{"Id":UNIT,"InvocationID":IID,"MainPID":"0","ExecMainCode":"2","ExecMainStatus":"15","ControlGroup":""}});
        let t = json!({"epoch":230,"last_slot":99689371,"state":"failed-needs-repair","invocation_id":IID,"producer_drained":true,"guard_drained":true,"private_output":null,"publication_authorized":false});
        let r = json!({"invocation_id":IID,"run_root":RUN,"unit":UNIT,"profile":{"sha256":PROFILE},"main_pid":2305243,"r2_mutations":false});
        let g = json!({"producer_invocation_id":IID,"producer":{"pid":2305243},"trip_reason":c["trigger"],"maximum_root_physical_bytes":c["ceiling"],"root_physical_observation":{"conservative_physical_bytes":c["size"]}});
        assert!(failed_values(&c, &t, &r, &g).is_ok());
        for (k, v) in [
            ("guard_drained", json!(false)),
            ("invocation_id", json!("another")),
            ("state", json!("complete")),
            ("private_output", json!({"path":"out"})),
        ] {
            let mut a = t.clone();
            a[k] = v;
            assert!(failed_values(&c, &a, &r, &g).is_err());
        }
        let mut a = r.clone();
        a["run_root"] = json!(format!("{RUN}-v2"));
        assert!(failed_values(&c, &t, &a, &g).is_err());
    }
}

#[test]
#[ignore = "reads the pinned original failed receipts on the Foundation host"]
fn genuine_failed_evidence() {
    failed().unwrap();
}
