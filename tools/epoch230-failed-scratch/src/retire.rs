use super::*;
use std::{
    io::Write,
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
};

const BATCH: usize = 1024;
const MAX_LEDGER: u64 = 384 << 20;

struct Store {
    dir: File,
    i: usize,
}
impl Store {
    fn new(i: usize) -> Result<Self> {
        let dir = absolute(Path::new(OUT), libc::O_DIRECTORY)?;
        private_dir(&dir)?;
        Ok(Self { dir, i })
    }
    fn path(&self, leaf: &str) -> PathBuf {
        procfd(&self.dir).join(format!("scope-{}-{leaf}", self.i))
    }
    fn read(&self, leaf: &str, limit: u64) -> Result<Option<Vec<u8>>> {
        let file = match fs::OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(self.path(leaf))
        {
            Ok(f) => f,
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e.into()),
        };
        let m = file.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == 0
                && m.gid() == 0
                && m.mode() & 0o7777 == 0o400
                && m.len() <= limit,
            "invalid receipt {leaf}"
        );
        let mut b = Vec::new();
        file.take(limit + 1).read_to_end(&mut b)?;
        ensure!(b.len() as u64 == m.len(), "truncated/oversized receipt");
        Ok(Some(b))
    }
    fn put(&self, leaf: &str, b: &[u8]) -> Result<()> {
        if let Some(old) = self.read(leaf, b.len() as u64)? {
            ensure!(old == b, "conflicting receipt {leaf}");
            return Ok(());
        }
        // Anonymous file is invisible until durable. A killed controller leaves no partial receipt.
        let mut f = fs::OpenOptions::new()
            .write(true)
            .custom_flags(libc::O_TMPFILE)
            .mode(0o600)
            .open(procfd(&self.dir))?;
        f.write_all(b)?;
        f.set_permissions(fs::Permissions::from_mode(0o400))?;
        f.sync_all()?;
        let name = CString::new(format!("scope-{}-{leaf}", self.i))?;
        if unsafe {
            libc::linkat(
                f.as_raw_fd(),
                c"".as_ptr(),
                self.dir.as_raw_fd(),
                name.as_ptr(),
                libc::AT_EMPTY_PATH,
            )
        } != 0
        {
            return Err(io::Error::last_os_error()).context("link completed receipt");
        }
        self.dir.sync_all()?;
        Ok(())
    }
    fn json(&self, leaf: &str, body: &Value) -> Result<()> {
        self.put(leaf, &serde_json::to_vec(body)?)
    }
    fn maybe(&self, leaf: &str) -> Result<Option<Value>> {
        self.read(leaf, 4 << 20)?
            .map(|b| serde_json::from_slice(&b).map_err(Into::into))
            .transpose()
    }
}
fn private_dir(f: &File) -> Result<()> {
    let m = f.metadata()?;
    ensure!(
        m.is_dir()
            && m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o7777 == 0o700
            && m.dev() == DEVICE,
        "root-only same-device evidence/quarantine required"
    );
    Ok(())
}
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn free(f: &File) -> Result<u64> {
    let mut v = std::mem::MaybeUninit::uninit();
    if unsafe { libc::fstatvfs(f.as_raw_fd(), v.as_mut_ptr()) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    let v = unsafe { v.assume_init() };
    v.f_bavail.checked_mul(v.f_frsize).context("space overflow")
}
pub(super) fn check(i: usize, review: &str) -> Result<()> {
    let s = Store::new(i)?;
    let l = classify(i)?;
    consumers::operator_review(review, i, l.run_inode, l.work_inode)?;
    evidence::retained()?;
    consumers::gates(&l, review)?;
    ensure!(
        classify(i)? == l,
        "classification changed during gate checks"
    );
    let bytes = serde_json::to_vec(&l)?;
    ensure!(
        bytes.len() as u64 <= MAX_LEDGER,
        "ledger exceeds evidence budget"
    );
    if i == 4 {
        let r = evidence::pinned_json(
            &Path::new(OUT).join(format!("review-{review}.json")),
            1 << 20,
            review,
        )?;
        ensure!(
            r["unpacked_ledger_sha256"] == sha(&bytes),
            "unpacked comparison did not cover this ledger"
        );
    }
    s.put("ledger.json", &bytes)?;
    let rec = json!({"scope":l.scope,"iid":IID,"sha256":sha(&bytes),"candidate_files":l.files.len(),"leaf_allocated_bytes":l.allocated_leaf_bytes,"review_sha256":review,"retired_bytes":0});
    s.json(&format!("check-{}.json", review), &rec)?;
    println!("{}", rec);
    Ok(())
}
fn exists(f: &File, name: &str) -> Result<Option<File>> {
    match beneath(f, Path::new(name), libc::O_PATH, true) {
        Ok(v) => Ok(Some(v)),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(e.into()),
    }
}
fn quarantine(s: &Store) -> Result<File> {
    let n = format!("scope-{}-quarantine", s.i);
    let c = CString::new(n.clone())?;
    if unsafe { libc::mkdirat(s.dir.as_raw_fd(), c.as_ptr(), 0o700) } != 0 {
        let err = io::Error::last_os_error();
        if err.kind() != io::ErrorKind::AlreadyExists {
            return Err(err.into());
        }
    }
    let q = beneath(&s.dir, Path::new(&n), libc::O_DIRECTORY, true)?;
    private_dir(&q)?;
    s.dir.sync_all()?;
    Ok(q)
}
fn move_one(dir: &File, q: &File, name: &str, id: &Stamp) -> Result<()> {
    let src = exists(dir, name)?;
    let dst = exists(q, name)?;
    match (src, dst) {
        (Some(f), None) => {
            ensure!(&Stamp::of(&f)? == id, "changed original {name}");
            let c = CString::new(name)?;
            if unsafe {
                libc::renameat2(
                    dir.as_raw_fd(),
                    c.as_ptr(),
                    q.as_raw_fd(),
                    c.as_ptr(),
                    libc::RENAME_NOREPLACE,
                )
            } != 0
            {
                return Err(io::Error::last_os_error()).context("park exact leaf");
            }
            let parked = exists(q, name)?.context("parked leaf missing")?;
            ensure!(
                Stamp::of(&parked)? == Stamp::of(&f)? && Stamp::of(&f)?.after_move(id),
                "parked inode changed; retain for inspection {name}"
            );
        }
        (None, Some(f)) => ensure!(Stamp::of(&f)?.after_move(id), "parked leaf drift {name}"),
        _ => bail!("ambiguous original/quarantine membership {name}"),
    }
    Ok(())
}
fn original_inventory(dir: &File, l: &Ledger) -> Result<()> {
    for e in fs::read_dir(procfd(dir))? {
        let name = e?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("non UTF8"))?;
        let expected = l.files.get(&name).context("unplanned extra file")?;
        ensure!(
            Stamp::of(&exists(dir, &name)?.context("original vanished")?)? == *expected,
            "original changed {name}"
        );
    }
    Ok(())
}
type Pair<'a> = (&'a String, &'a Stamp);
fn batch(
    s: &Store,
    dir: &File,
    q: &File,
    scope: &str,
    digest: &str,
    index: usize,
    chunk: &[Pair<'_>],
    deleting: bool,
) -> Result<()> {
    let key = |phase: &str| format!("batch-{index:05}-{phase}.json");
    let proof = json!({"scope":scope,"iid":IID,"ledger":digest,"batch":index,"count":chunk.len()});
    let intent = s.maybe(&key("intent"))?;
    let ready = s.maybe(&key("parked"))?;
    let deleting_intent = s.maybe(&key("unlink-intent"))?;
    let done = s.maybe(&key("done"))?;
    ensure!(ready.is_none() || intent.is_some(), "parked without intent");
    ensure!(
        (done.is_none() || deleting_intent.is_some())
            && (deleting_intent.is_none() || ready.is_some()),
        "completion without parked receipt"
    );
    for p in [&intent, &ready, &deleting_intent, &done]
        .into_iter()
        .flatten()
    {
        ensure!(p == &proof, "foreign batch receipt");
    }
    if done.is_some() {
        for &(name, _) in chunk {
            ensure!(
                exists(dir, name)?.is_none() && exists(q, name)?.is_none(),
                "completed member reappeared {name}"
            );
        }
        return Ok(());
    }
    if intent.is_none() {
        for &(name, id) in chunk {
            ensure!(
                exists(q, name)?.is_none()
                    && Stamp::of(&exists(dir, name)?.context("missing original before intent")?)?
                        == *id,
                "intent member mismatch"
            );
        }
        s.json(&key("intent"), &proof)?;
    }
    if ready.is_none() {
        for &(name, id) in chunk {
            move_one(dir, q, name, id)?;
        }
        dir.sync_all()?;
        q.sync_all()?;
        for &(name, id) in chunk {
            ensure!(
                exists(dir, name)?.is_none()
                    && Stamp::of(&exists(q, name)?.context("unconfirmed parked file")?)?
                        .after_move(id),
                "parked confirmation failed"
            );
        }
        s.json(&key("parked"), &proof)?;
    }
    if !deleting {
        return Ok(());
    }
    if deleting_intent.is_none() {
        for &(name, id) in chunk {
            ensure!(
                exists(dir, name)?.is_none()
                    && Stamp::of(
                        &exists(q, name)?.context("missing parked leaf before unlink intent")?
                    )?
                    .after_move(id),
                "parked member changed"
            );
        }
        s.json(&key("unlink-intent"), &proof)?;
    }
    // Deletion is only in the root-owned private quarantine after a durable exact-inode proof.
    for &(name, id) in chunk {
        ensure!(exists(dir, name)?.is_none(), "replacement in old directory");
        if let Some(f) = exists(q, name)? {
            ensure!(Stamp::of(&f)?.after_move(id), "quarantine changed");
            let c = CString::new(name.as_str())?;
            if unsafe { libc::unlinkat(q.as_raw_fd(), c.as_ptr(), 0) } != 0 {
                return Err(io::Error::last_os_error()).context("unlink parked leaf");
            }
        }
    }
    q.sync_all()?;
    s.json(&key("done"), &proof)?;
    Ok(())
}
pub(super) fn apply(i: usize, review: &str, digest: &str) -> Result<()> {
    let s = Store::new(i)?;
    let bytes = s
        .read("ledger.json", MAX_LEDGER)?
        .context("no checked ledger")?;
    ensure!(sha(&bytes) == digest, "ledger digest mismatch");
    let l: Ledger = serde_json::from_slice(&bytes)?;
    drop(bytes);
    ensure!(
        l.schema == "foundation-230-original-failed-scratch-ledger-v1"
            && l.scope == TARGETS[i].0
            && l.iid == IID
            && !l.files.is_empty()
            && l.files.len() <= 1_000_000,
        "foreign/invalid ledger"
    );
    let (run, work, dir) = target(i)?;
    ensure!(
        l.run_inode == run.metadata()?.ino()
            && l.work_inode == work.metadata()?.ino()
            && l.target.ino == dir.metadata()?.ino()
            && l.target.dev == DEVICE,
        "changed parents"
    );
    let mut allocated = 0u64;
    for (name, id) in &l.files {
        eligible(name, id, i == 4)?;
        allocated = allocated
            .checked_add(id.blocks.checked_mul(512).context("overflow")?)
            .context("sum")?;
    }
    ensure!(
        allocated == l.allocated_leaf_bytes,
        "ledger allocation mismatch"
    );
    consumers::operator_review(review, i, l.run_inode, l.work_inode)?;
    // Independently require a successful check for this ledger. A fresh operator review can
    // succeed a stale check review while retaining the original immutable check evidence.
    let auth = evidence::pinned_json(
        &Path::new(OUT).join(format!("review-{review}.json")),
        1 << 20,
        review,
    )?;
    ensure!(
        auth["retirement_authorized_ledger_sha256"] == digest,
        "disposition not authorized for ledger"
    );
    ensure!(
        i != 4 || auth["unpacked_ledger_sha256"] == digest,
        "unpacked comparison scope mismatch"
    );
    let check_digest = auth["checked_review_sha256"]
        .as_str()
        .context("missing check review")?;
    ensure!(
        check_digest.len() == 64 && check_digest.bytes().all(|b| b.is_ascii_hexdigit()),
        "invalid check binding"
    );
    let checked = s
        .maybe(&format!("check-{check_digest}.json"))?
        .context("no matching check")?;
    ensure!(
        checked["sha256"] == digest
            && checked["review_sha256"] == check_digest
            && checked["iid"] == IID
            && checked["scope"] == l.scope,
        "wrong check receipt"
    );
    evidence::retained()?;
    consumers::gates(&l, review)?;
    original_inventory(&dir, &l)?;
    consumers::operator_review(review, i, l.run_inode, l.work_inode)?;
    let q = quarantine(&s)?;
    for e in fs::read_dir(procfd(&q))? {
        let n = e?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("invalid quarantine member"))?;
        ensure!(l.files.contains_key(&n), "unexpected quarantine file");
    }
    let start = match s.maybe("start.json")? {
        Some(v) => v,
        None => {
            ensure!(
                classify(i)? == l && fs::read_dir(procfd(&q))?.next().is_none(),
                "fresh ledger drift"
            );
            let v = json!({"ledger":digest,"before_available_bytes":free(&dir)?});
            s.json("start.json", &v)?;
            v
        }
    };
    ensure!(start["ledger"] == digest, "foreign disposition");
    let entries: Vec<_> = l.files.iter().collect();
    for deleting in [false, true] {
        if deleting {
            ensure!(
                fs::read_dir(procfd(&dir))?.next().is_none(),
                "original not empty after parking"
            );
            consumers::gates(&l, review)?;
            consumers::operator_review(review, i, l.run_inode, l.work_inode)?;
        }
        for (index, chunk) in entries.chunks(BATCH).enumerate() {
            let (r, w, d) = target(i)?;
            ensure!(
                r.metadata()?.ino() == l.run_inode
                    && w.metadata()?.ino() == l.work_inode
                    && d.metadata()?.ino() == l.target.ino,
                "root path changed"
            );
            batch(&s, &dir, &q, &l.scope, digest, index, chunk, deleting)?;
        }
    }
    ensure!(
        fs::read_dir(procfd(&dir))?.next().is_none() && fs::read_dir(procfd(&q))?.next().is_none(),
        "unexpected remaining file"
    );
    let (_, _, canonical) = target(i)?;
    ensure!(
        canonical.metadata()?.ino() == dir.metadata()?.ino(),
        "lost canonical target at closure"
    );
    let complete = match s.maybe("complete.json")? {
        Some(v) => {
            ensure!(v["ledger"] == digest, "foreign completion");
            v
        }
        None => {
            let v = json!({"iid":IID,"scope":l.scope,"ledger":digest,"files":l.files.len(),"retired_leaf_allocated_bytes":allocated,"available_bytes_before":start["before_available_bytes"],"available_bytes_after":free(&dir)?,"publication_authorized":false,"checkpoint_verified":false});
            s.json("complete.json", &v)?;
            v
        }
    };
    println!("{complete}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn dirs() -> (tempfile::TempDir, File, File) {
        let t = tempfile::tempdir().unwrap();
        for n in ["old", "park"] {
            fs::create_dir(t.path().join(n)).unwrap();
        }
        let old = File::open(t.path().join("old")).unwrap();
        let q = File::open(t.path().join("park")).unwrap();
        (t, old, q)
    }
    #[test]
    fn interrupted_move_reuses_same_parked_inode_without_accepting_an_absence() {
        let (t, old, q) = dirs();
        let n = "500.7";
        fs::write(t.path().join("old").join(n), b"test").unwrap();
        let id = Stamp::of(&exists(&old, n).unwrap().unwrap()).unwrap();
        move_one(&old, &q, n, &id).unwrap();
        assert!(exists(&old, n).unwrap().is_none());
        move_one(&old, &q, n, &id).unwrap();
        fs::remove_file(t.path().join("park").join(n)).unwrap();
        assert!(move_one(&old, &q, n, &id).is_err());
    }
    #[test]
    fn substituted_contents_or_dual_membership_stays_intact() {
        let (t, old, q) = dirs();
        let n = "500.7";
        let p = t.path().join("old").join(n);
        fs::write(&p, b"first").unwrap();
        let id = Stamp::of(&exists(&old, n).unwrap().unwrap()).unwrap();
        fs::write(t.path().join("park").join(n), b"foreign").unwrap();
        assert!(move_one(&old, &q, n, &id).is_err());
        assert_eq!(fs::read(&p).unwrap(), b"first");
        fs::remove_file(t.path().join("park").join(n)).unwrap();
        fs::write(&p, b"changed").unwrap();
        assert!(move_one(&old, &q, n, &id).is_err());
        assert_eq!(fs::read(&p).unwrap(), b"changed");
    }
    #[test]
    fn beneath_rejects_symlink_and_parent_traversal() {
        let (t, old, _) = dirs();
        std::os::unix::fs::symlink(t.path().join("park"), t.path().join("old/link")).unwrap();
        assert!(beneath(&old, Path::new("link"), libc::O_DIRECTORY, true).is_err());
        assert!(beneath(&old, Path::new("../park"), libc::O_DIRECTORY, true).is_err());
    }
}

#[test]
#[ignore = "root-only disposable transaction fixture; use a private ext4 TMPDIR"]
fn disposable_batch_recovery() {
    ensure_test_root();
    let t = tempfile::tempdir().unwrap();
    let open_dir = |name: &str| {
        let p = t.path().join(name);
        fs::create_dir(&p).unwrap();
        File::open(p).unwrap()
    };
    let s = Store {
        dir: open_dir("receipts"),
        i: 0,
    };
    let old = open_dir("old");
    let q = open_dir("quarantine");
    let mut files = BTreeMap::new();
    for n in ["1.1", "1.2"] {
        fs::write(procfd(&old).join(n), n.as_bytes()).unwrap();
        files.insert(
            n.to_owned(),
            Stamp::of(&exists(&old, n).unwrap().unwrap()).unwrap(),
        );
    }
    let entries: Vec<_> = files.iter().collect();
    let proof = json!({"scope":"fixture","iid":IID,"ledger":"fixture-digest","batch":0,"count":2});
    s.json("batch-00000-intent.json", &proof).unwrap();
    move_one(&old, &q, "1.1", &files["1.1"]).unwrap();
    batch(
        &s,
        &old,
        &q,
        "fixture",
        "fixture-digest",
        0,
        &entries,
        false,
    )
    .unwrap();
    assert!(fs::read_dir(procfd(&old)).unwrap().next().is_none());
    assert!(s.maybe("batch-00000-unlink-intent.json").unwrap().is_none());
    assert!(exists(&q, "1.2").unwrap().is_some());
    // Interrupt after one authorized unlink; replay consumes the durable parked/intent proofs.
    s.json("batch-00000-unlink-intent.json", &proof).unwrap();
    fs::remove_file(procfd(&q).join("1.1")).unwrap();
    q.sync_all().unwrap();
    for _ in 0..2 {
        batch(&s, &old, &q, "fixture", "fixture-digest", 0, &entries, true).unwrap();
    }
    assert!(fs::read_dir(procfd(&q)).unwrap().next().is_none());
    assert_eq!(s.maybe("batch-00000-done.json").unwrap(), Some(proof));
}
#[cfg(test)]
fn ensure_test_root() {
    assert_eq!(unsafe { libc::geteuid() }, 0);
}
