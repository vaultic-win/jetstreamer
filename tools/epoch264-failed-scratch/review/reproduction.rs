//! Exact retained-input reproduction, shared once by all selected original shards.
use super::*;

const PROFILE: &str = "fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc";
pub(super) const INPUT_BYTES: u64 = 26_961_723_602;
const MAX_INPUT: u64 = 16 << 30;
const MAX_CONTROL: u64 = 16 << 20;

fn string<'a>(v: &'a Value, key: &str) -> Result<&'a str> {
    v[key]
        .as_str()
        .with_context(|| format!("missing reproduction {key}"))
}

// Compatibility bridge for the accepted generic driver and kernel-view fixture.
// Original E264 failure checks keep their separate unchanged 1 MiB reader.
pub(super) fn pinned_json(path: &Path, max: u64, expected: &str) -> Result<Value> {
    ensure!(max <= MAX_CONTROL, "control budget too broad");
    let mut file = absolute(path, libc::O_RDONLY | libc::O_NONBLOCK)?;
    let before = Stamp::of(&file)?;
    ensure!(
        before.regular()
            && before.uid == 0
            && before.links == 1
            && before.mode & 0o7022 == 0
            && before.size <= max,
        "unsafe control receipt"
    );
    let mut bytes = Vec::new();
    (&mut file).take(max + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == before.size
            && before == Stamp::of(&file)?
            && before == Stamp::of(&absolute(path, libc::O_PATH)?)?
            && format!("{:x}", Sha256::digest(&bytes)) == expected,
        "control receipt changed"
    );
    Ok(serde_json::from_slice(&bytes)?)
}

fn profile() -> Result<Value> {
    let p = pinned_json(&Path::new(STATE).join("profile.json"), 1 << 20, PROFILE)?;
    evidence::held_bindings(&p)?;
    Ok(p)
}

fn identity(stamp: &Stamp, expected: &Value) -> Result<()> {
    ensure!(
        stamp.regular()
            && expected["device"] == stamp.dev
            && expected["inode"] == stamp.ino
            && expected["uid"] == stamp.uid
            && expected["gid"] == stamp.gid
            && expected["mode"] == (stamp.mode & 0o7777)
            && expected["size"] == stamp.size,
        "retained input identity changed"
    );
    for (field, (sec, ns)) in [("mtime_ns", stamp.mtime), ("ctime_ns", stamp.ctime)] {
        ensure!(
            expected[field].as_i64()
                == sec
                    .checked_mul(1_000_000_000)
                    .and_then(|x| x.checked_add(ns)),
            "retained timestamp changed {field}"
        );
    }
    Ok(())
}

fn declarations(p: &Value) -> Result<Vec<Value>> {
    evidence::held_bindings(p)?;
    let rows = p["readonly_bindings"].as_array().context("seven inputs")?;
    let mut paths = std::collections::BTreeSet::new();
    let mut sum = 0u64;
    for row in rows {
        let path = Path::new(string(row, "path")?);
        ensure!(
            path.is_absolute()
                && !path.starts_with(RUN)
                && !path
                    .components()
                    .any(|c| c == std::path::Component::ParentDir)
                && paths.insert(path.to_owned()),
            "duplicate or original-runtime input"
        );
        let n = row["size"].as_u64().context("input length")?;
        let hash = string(row, "sha256")?;
        ensure!(
            hash.len() == 64
                && hash
                    .bytes()
                    .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f')),
            "malformed retained digest"
        );
        ensure!(n <= MAX_INPUT, "oversized held input");
        sum = sum.checked_add(n).context("input byte overflow")?;
    }
    ensure!(
        rows.len() == 7 && sum == INPUT_BYTES,
        "wrong reproduction budget"
    );
    Ok(rows.clone())
}

fn control_ref(value: &Value) -> Result<Value> {
    let path = Path::new(string(value, "path")?);
    ensure!(
        path.extension().is_some_and(|s| s == "json")
            && (path.starts_with("/var/lib/jetstreamer")
                || path.starts_with(
                    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g"
                )),
        "unexpected reproduction control path"
    );
    pinned_json(path, MAX_CONTROL, string(value, "sha256")?)
}

fn supplemental(p: &Value) -> Result<BTreeMap<PathBuf, (String, u64)>> {
    let mut refs = BTreeMap::new();
    let mut insert = |value: &Value, max: u64| -> Result<()> {
        let path = PathBuf::from(string(value, "path")?);
        let hash = string(value, "sha256")?.to_owned();
        ensure!(
            path.is_absolute()
                && !path
                    .components()
                    .any(|c| c == std::path::Component::ParentDir),
            "bad reference path"
        );
        if let Some(old) = refs.insert(path, (hash.clone(), max)) {
            ensure!(old == (hash, max), "conflicting reproduction reference");
        }
        Ok(())
    };
    insert(
        &json!({"path":Path::new(STATE).join("profile.json"),"sha256":PROFILE}),
        MAX_CONTROL,
    )?;
    for field in [
        "checkpoint_names",
        "extent",
        "bootstrap_custody",
        "bootstrap_bank_witness",
        "source",
        "predecessor_poh_drain",
        "predecessor_terminal",
        "fixture_pid1_drain",
        "previous_profile",
        "slot_ranges",
    ] {
        insert(&p[field], MAX_CONTROL)?;
    }
    for field in ["node", "worker", "guard"] {
        insert(&p[field], 512 << 20)?;
    }
    // The original bound worker is a distinct reproduction copy, never a selected leaf.
    insert(
        &json!({"path":Path::new(RUN).join(PARENT).join("bound-worker/historical-worker"),
        "sha256":p["worker"]["sha256"]}),
        512 << 20,
    )?;
    let predecessor = control_ref(&p["predecessor_poh_drain"])?;
    insert(&predecessor["completion"], MAX_CONTROL)?;
    let source = control_ref(&p["source"])?;
    ensure!(
        source["epoch"] == 264
            && source["bootstrap_slot"] == 114128536
            && source["last_slot"] == 114149276
            && source["snapshot_payload_bytes_to_transfer"] == 0
            && source["raw_write_translation"] == false
            && source["full"]
                == json!({"blocks":19700,"positions":20740,"skips":1040,"indexed_bytes":22880728035u64}),
        "wrong original source provenance"
    );
    insert(&source["source_inputs"], MAX_CONTROL)?;
    Ok(refs)
}

pub(super) fn stamps() -> Result<BTreeMap<PathBuf, Stamp>> {
    let p = profile()?;
    let mut result = BTreeMap::new();
    let mut inodes = std::collections::BTreeSet::new();
    for row in declarations(&p)? {
        let path = PathBuf::from(string(&row, "path")?);
        let stamp = Stamp::of(&absolute(&path, libc::O_PATH)?)?;
        identity(&stamp, &row)?;
        ensure!(inodes.insert((stamp.dev, stamp.ino)), "input inode alias");
        result.insert(path, stamp);
    }
    for (path, (_, max)) in supplemental(&p)? {
        let stamp = Stamp::of(&absolute(&path, libc::O_PATH)?)?;
        ensure!(
            stamp.regular() && stamp.size <= max && stamp.mode & 0o7022 == 0,
            "unsafe reproduction file {}",
            path.display()
        );
        ensure!(
            result.insert(path, stamp).is_none(),
            "supplement duplicates held payload"
        );
    }
    Ok(result)
}

fn digest_file(path: &Path, expected: &str, max: u64, original: Option<&Value>) -> Result<()> {
    let mut file = absolute(path, libc::O_RDONLY | libc::O_NONBLOCK)?;
    let before = Stamp::of(&file)?;
    ensure!(
        before.regular() && before.size <= max && before.mode & 0o7022 == 0,
        "unsafe reproduction file"
    );
    if let Some(row) = original {
        identity(&before, row)?;
    }
    let mut buf = vec![0; 1 << 20];
    let mut sha = Sha256::new();
    let mut count = 0u64;
    loop {
        let n = file.read(&mut buf)?;
        if n == 0 {
            break;
        }
        count = count
            .checked_add(n as u64)
            .context("hash length overflow")?;
        ensure!(count <= before.size, "reproduction file grew");
        sha.update(&buf[..n]);
    }
    ensure!(
        count == before.size
            && before == Stamp::of(&file)?
            && before == Stamp::of(&absolute(path, libc::O_PATH)?)?
            && format!("{:x}", sha.finalize()) == expected,
        "reproduction digest or identity changed {}",
        path.display()
    );
    Ok(())
}

pub(super) fn retained() -> Result<()> {
    let p = profile()?;
    for row in declarations(&p)? {
        digest_file(
            Path::new(string(&row, "path")?),
            string(&row, "sha256")?,
            MAX_INPUT,
            Some(&row),
        )?;
    }
    for (path, (hash, max)) in supplemental(&p)? {
        digest_file(&path, &hash, max, None)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_identity_rejects_content_location_owner_and_time_drift() {
        let stamp = Stamp {
            dev: DEVICE,
            ino: 42,
            mode: 0o100440,
            uid: 0,
            gid: 1000,
            links: 1,
            size: 19,
            blocks: 8,
            mtime: (20, 30),
            ctime: (40, 50),
        };
        let row = json!({"device":DEVICE,"inode":42,"mode":0o440,"uid":0,"gid":1000,"size":19,"mtime_ns":20000000030i64,"ctime_ns":40000000050i64});
        identity(&stamp, &row).unwrap();
        for key in [
            "device", "inode", "mode", "uid", "gid", "size", "mtime_ns", "ctime_ns",
        ] {
            let mut changed = row.clone();
            changed[key] = json!(999);
            assert!(
                identity(&stamp, &changed).is_err(),
                "accepted changed {key}"
            );
        }
        let mut changed = stamp.clone();
        changed.mode = 0o120777;
        assert!(identity(&changed, &row).is_err());
    }
}

#[test]
#[ignore = "only the pinned original profile and small source/closure metadata; no payload read"]
fn genuine_seven_input_declarations_and_provenance() {
    let p = profile().unwrap();
    let rows = declarations(&p).unwrap();
    assert_eq!(rows.len(), 7);
    assert!(supplemental(&p).unwrap().len() >= 15);
    for (pointer, value) in [
        (
            "/readonly_bindings/0/path",
            json!(format!("{RUN}/scratch/input")),
        ),
        ("/readonly_bindings/1/path", rows[0]["path"].clone()),
        ("/readonly_bindings/2/size", json!(MAX_INPUT + 1)),
        (
            "/readonly_bindings/3/destination",
            json!(format!("{RUN}/scratch/table")),
        ),
        ("/readonly_bindings/4/inode", json!(1)),
        ("/readonly_bindings/5/sha256", json!("wrong")),
    ] {
        let mut changed = p.clone();
        *changed.pointer_mut(pointer).unwrap() = value;
        assert!(
            declarations(&changed).is_err(),
            "accepted changed {pointer}"
        );
    }
}
