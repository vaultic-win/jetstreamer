//! Read the managed claim without opening a Store, which would advance the
//! storage generation while an approval is still under review.
use super::*;
use std::os::fd::AsRawFd;

pub(super) fn assignment(db: &State, old: &Config, e: &Epoch) -> Result<ReplayPlan> {
    let n = e.epoch;
    let mut p = old.plan(n)?;
    ensure!(
        p.snapshot.size == e.snapshot_bytes
            && p.worker == p.node
            && e.artifacts.len() == 3
            && e.artifacts.iter().all(|id| !id.is_nil())
            && e.artifacts.iter().collect::<BTreeSet<_>>().len() == 3,
        "changed E{n} snapshot or artifact assignment"
    );
    p.root = db.dir.join("attempts").join(format!("{n}-1"));
    let root = db.config.root.join(format!("epoch-{n}"));
    let path = |i: usize| root.join(e.artifacts[i].to_string());
    p.with_storage(path(0), path(1), path(2))
}

fn identity(dir: &File) -> Result<Value> {
    let m = dir.metadata()?;
    let info = fs::read_to_string(format!("/proc/self/fdinfo/{}", dir.as_raw_fd()))?;
    let mount = info
        .lines()
        .find_map(|s| s.strip_prefix("mnt_id:"))
        .context("missing storage mount")?
        .trim()
        .parse::<u64>()?;
    Ok(json!({"dev":m.dev(), "inode":m.ino(), "mount":mount}))
}

fn child(parent: &File, name: &str) -> Result<File> {
    let f = storage::local::open_dir(parent, name)?;
    let m = f.metadata()?;
    ensure!(
        m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o7777 == 0o700,
        "untrusted storage directory"
    );
    Ok(f)
}

pub(super) fn member(
    a: &Value,
    kind: Kind,
    id: Uuid,
    version: u64,
    (n, issuer): (u64, i64),
    epoch: &Value,
    dir: &Value,
) -> Result<()> {
    let creator = format!("e{n}-a1");
    ensure!(
        a["epoch"] == n
            && a["creator"] == creator
            && a["kind"] == json!(kind)
            && a["id"] == json!(id)
            && a["version"] == version
            && a["generation"] == issuer
            && a["epoch_dir"] == *epoch
            && a["dir"] == *dir
            && a["lane"].is_null()
            && a["checkout"].is_null()
            && a["set"].is_null()
            && a["before"].is_null()
            && a["after"].is_null(),
        "foreign or changed E{n} storage claim"
    );
    if kind == Kind::Snapshot {
        ensure!(
            a["phase"] == "Retained"
                && a["consumers"] == json!([format!("replay-{n}-1")])
                && a["released"] == json!([creator]),
            "E{n} snapshot was not retained exclusively for this replay"
        );
    } else {
        ensure!(
            matches!(kind, Kind::Cache | Kind::Archive)
                && a["phase"] == "Writing"
                && a["consumers"] == json!([creator])
                && a["released"] == json!([])
                && a["proofs"] == json!({})
                && a["manifest"] == json!([]),
            "E{n} output or cache is no longer privately held"
        );
    }
    Ok(())
}

fn snapshot(
    c: &Connection,
    n: u64,
    a: &Value,
    meta: &Value,
    file: &replay::FileProof,
) -> Result<()> {
    let manifest: storage::local::Manifest = serde_json::from_value(a["manifest"].clone())?;
    let bytes = serde_json::to_string(&manifest)?;
    let name = file
        .path
        .file_name()
        .and_then(|s| s.to_str())
        .context("snapshot name")?;
    let m = file.path.symlink_metadata()?;
    let member = a["manifest"]
        .as_array()
        .and_then(|files| files.iter().find(|v| v["path"] == name))
        .with_context(|| format!("missing retained E{n} snapshot"))?;
    let mut proofs = json!({"Drained":meta["drain"]});
    if a["proofs"].get("SafeForScratch").is_some() {
        let permit = json!({"snapshot":meta,"artifact":a["id"],"closed":sha(&bytes)});
        let digest = sha(serde_json::to_vec(&permit)?);
        ensure!(
            diagnostic::receipt(c, n, "parkable_snapshot", &digest)? == permit,
            "snapshot retention proof changed"
        );
        proofs["SafeForScratch"] = json!(digest);
        proofs["RestartQualified"] = json!(digest);
    }
    ensure!(
        meta["name"]==name && a["proofs"]==proofs && m.is_file() && m.nlink()==1
            && file.identity==(&m).into() && file.bytes==m.len()
            && member["hash"]==file.sha256 && member["size"]==file.bytes
            && member["directory"]==false && member["id"]["dev"]==m.dev()
            && member["id"]["inode"]==m.ino() && member["mode"]==m.mode() & 0o777
            && c.query_row::<bool,_,_>(
                "SELECT count(*)=1 AND min(proof)=? FROM storage_journal WHERE id=? AND event='closed'",
                params![bytes,a["id"].as_str()], |r| r.get(0))?,
        "E{n} snapshot no longer matches its acquisition and closure"
    );
    Ok(())
}

pub(super) fn claims(db: &State, e: &Epoch, o: &Order, follower: i64) -> Result<String> {
    let n = e.epoch;
    let c = &db.conn;
    let root = storage::local::private_root(&db.config.root)?;
    let (path, stamp, generation): (PathBuf, String, i64) = c.query_row(
        "SELECT root,identity,generation FROM storage_nodes WHERE node=?",
        [&db.config.node],
        |r| Ok((PathBuf::from(r.get::<_, String>(0)?), r.get(1)?, r.get(2)?)),
    )?;
    ensure!(
        path == db.config.root
            && serde_json::from_str::<Value>(&stamp)? == identity(&root)?
            && generation == follower
            && c.query_row::<u64, _, _>(
                "SELECT count(*) FROM storage_artifacts WHERE json_extract(data,'$.epoch')=?",
                [n],
                |r| r.get(0)
            )? == 3,
        "different E{n} storage fence or count"
    );
    let parent = child(&root, &format!("epoch-{n}"))?;
    let epoch = identity(&parent)?;
    let meta = get::<Value>(c, &format!("snapshot:{n}:1"))?
        .with_context(|| format!("missing E{n} acquisition"))?;
    let file = diagnostic::acquired_snapshot(db, e, o)?;
    let mut rows = Vec::new();
    for (&id, kind) in e
        .artifacts
        .iter()
        .zip([Kind::Snapshot, Kind::Cache, Kind::Archive])
    {
        let name = id.to_string();
        let (version, raw): (u64, String) = c.query_row(
            "SELECT version,data FROM storage_artifacts WHERE id=? AND node=?",
            params![name, db.config.node],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        let a: Value = serde_json::from_str(&raw)?;
        let dir = child(&parent, &name)?;
        member(
            &a,
            kind,
            id,
            version,
            (n, o.generation),
            &epoch,
            &identity(&dir)?,
        )?;
        if kind == Kind::Snapshot {
            snapshot(c, n, &a, &meta, &file)?;
        }
        rows.push(sha(raw));
    }
    Ok(sha(serde_json::to_vec(&(
        path, stamp, generation, meta, rows,
    ))?))
}
