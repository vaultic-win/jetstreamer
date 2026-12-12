// Included in the native transaction module after the v2 Store, inode checks and batch journal.
const PARK: &str = ".foundation-230-private-park-v1";

fn anchored_park(dir: &File, s: &Store, i: usize, digest: &str) -> Result<File> {
    let name = CString::new(PARK)?;
    if exists(dir, PARK)?.is_none() {
        ensure!(
            s.maybe("park-identity.json")?.is_none(),
            "recorded parking directory vanished"
        );
        ensure!(
            unsafe { libc::mkdirat(dir.as_raw_fd(), name.as_ptr(), 0o700) } == 0,
            "create private parking directory"
        );
        dir.sync_all()?;
    }
    let q = beneath(dir, Path::new(PARK), libc::O_DIRECTORY, true)?;
    private_dir(&q)?;
    let m = q.metadata()?;
    ensure!(m.nlink() == 2, "parking contains subdirectories");
    let receipt = json!({"scope":TARGETS[i].0,"iid":IID,"ledger":digest,"parent_inode":dir.metadata()?.ino(),"device":m.dev(),"inode":m.ino()});
    if s.maybe("park-identity.json")?.is_none() {
        ensure!(
            fs::read_dir(procfd(&q))?.next().is_none(),
            "unrecorded nonempty parking"
        );
        s.json("park-identity.json", &receipt)?;
    }
    ensure!(
        s.maybe("park-identity.json")? == Some(receipt),
        "private parking replaced"
    );
    Ok(q)
}
fn namespace_inventory(dir: &File, q: &File, l: &Ledger) -> Result<()> {
    private_dir(q)?;
    let same = beneath(dir, Path::new(PARK), libc::O_DIRECTORY, true)?;
    ensure!(
        same.metadata()?.ino() == q.metadata()?.ino() && same.metadata()?.dev() == DEVICE,
        "park directory no longer canonical"
    );
    for (d, parked) in [(dir, false), (q, true)] {
        for e in fs::read_dir(procfd(d))? {
            let n = e?
                .file_name()
                .into_string()
                .map_err(|_| anyhow::anyhow!("invalid name"))?;
            if !parked && n == PARK {
                continue;
            }
            let expected = l.files.get(&n).context("unplanned entry")?;
            let stamp = Stamp::of(&exists(d, &n)?.context("entry vanished")?)?;
            ensure!(
                if parked {
                    stamp.after_move(expected)
                } else {
                    &stamp == expected
                },
                "entry drift {n}"
            );
        }
    }
    Ok(())
}
fn reconcile_batch(
    s: &Store,
    dir: &File,
    q: &File,
    l: &Ledger,
    digest: &str,
    index: usize,
    chunk: &[Pair<'_>],
) -> Result<u64> {
    let proof =
        json!({"scope":l.scope,"iid":IID,"ledger":digest,"batch":index,"count":chunk.len()});
    let mut steps = [false; 4];
    for (j, key) in ["intent", "parked", "unlink-intent", "done"]
        .iter()
        .enumerate()
    {
        if let Some(r) = s.maybe(&format!("batch-{index:05}-{key}.json"))? {
            ensure!(
                r == proof && (j == 0 || steps[j - 1]),
                "invalid transaction receipt"
            );
            steps[j] = true;
        }
    }
    let mut present = 0u64;
    for &(name, expected) in chunk {
        let a = exists(dir, name)?;
        let b = exists(q, name)?;
        if a.is_some() || b.is_some() {
            present = present
                .checked_add(expected.blocks.checked_mul(512).context("block bytes")?)
                .context("total bytes")?;
        }
        match (a, b) {
            (Some(f), None) => ensure!(
                !steps[1] && Stamp::of(&f)? == *expected,
                "unexpected original membership"
            ),
            (None, Some(f)) => ensure!(
                steps[0] && !steps[3] && Stamp::of(&f)?.after_move(expected),
                "unexpected parked membership"
            ),
            (None, None) => ensure!(steps[2], "missing original without durable unlink intent"),
            (Some(_), Some(_)) => bail!("double membership"),
        }
    }
    Ok(present)
}
pub(super) fn perform(
    i: usize,
    digest: &str,
    review: &str,
    checked: &Value,
    expires: u64,
    mut guard: impl FnMut(&Ledger) -> Result<Value>,
) -> Result<Value> {
    ensure!(i < 4, "numeric shards only");
    let s = Store::new(i)?;
    let bytes = s
        .read("ledger.json", MAX_LEDGER)?
        .context("accepted ledger missing")?;
    ensure!(sha(&bytes) == digest, "changed ledger");
    let l: Ledger = serde_json::from_slice(&bytes)?;
    drop(bytes);
    ensure!(
        l.iid == IID
            && l.schema == "foundation-230-original-failed-scratch-ledger-v1"
            && l.scope == TARGETS[i].0
            && l.run_inode == 57709206
            && l.work_inode == 57709242
            && l.target.ino == TARGETS[i].1
            && l.target.dev == DEVICE
            && !l.files.is_empty()
            && l.files.len() <= 1_000_000
            && checked["candidate_files"] == l.files.len()
            && checked["sha256"] == digest
            && checked["retired_bytes"] == 0
            && checked["scope"] == l.scope
            && checked["iid"] == IID,
        "foreign checked ledger"
    );
    let mut allocated = 0u64;
    for (name, id) in &l.files {
        eligible(name, id, false)?;
        allocated = allocated
            .checked_add(id.blocks.checked_mul(512).context("allocated blocks")?)
            .context("allocate sum")?;
    }
    ensure!(
        allocated == l.allocated_leaf_bytes && checked["leaf_allocated_bytes"] == allocated,
        "allocation mismatch"
    );
    let pre = guard(&l)?;
    let (_, _, dir) = target(i)?;
    let start = match s.maybe("start.json")? {
        Some(v) => v,
        None => {
            ensure!(
                classify(i)? == l && exists(&dir, PARK)?.is_none(),
                "fresh ledger mismatch"
            );
            let v = json!({"schema":"foundation-230-original-shard-disposition-start-v1","iid":IID,"scope":l.scope,
              "ledger":digest,"checked_review_sha256":checked["review_sha256"],"before_available_bytes":free(&dir)?});
            s.json("start.json", &v)?;
            v
        }
    };
    ensure!(
        start["schema"] == "foundation-230-original-shard-disposition-start-v1"
            && start["scope"] == l.scope
            && start["iid"] == IID
            && start["ledger"] == digest
            && start["checked_review_sha256"] == checked["review_sha256"],
        "foreign start"
    );
    let q = anchored_park(&dir, &s, i, digest)?;
    namespace_inventory(&dir, &q, &l)?;
    let entries = l.files.iter().collect::<Vec<_>>();
    let mut present_before = 0u64;
    for (index, chunk) in entries.chunks(BATCH).enumerate() {
        present_before = present_before
            .checked_add(reconcile_batch(&s, &dir, &q, &l, digest, index, chunk)?)
            .context("present before")?;
    }
    let was_complete = s.maybe("complete.json")?.is_some();
    if was_complete {
        for index in 0..entries.chunks(BATCH).len() {
            ensure!(
                s.maybe(&format!("batch-{index:05}-done.json"))?.is_some(),
                "completion missing underlying done receipt"
            );
        }
    }
    let mut parked = Value::Null;
    for deleting in [false, true] {
        if deleting {
            ensure!(
                fs::read_dir(procfd(&dir))?.all(|e| e.is_ok_and(|v| v.file_name() == PARK)),
                "original leaves after parking"
            );
            parked = guard(&l)?;
        }
        for (index, chunk) in entries.chunks(BATCH).enumerate() {
            let (_, _, current) = target(i)?;
            ensure!(
                current.metadata()?.ino() == l.target.ino,
                "root changed during disposition"
            );
            let current_q = beneath(&current, Path::new(PARK), libc::O_DIRECTORY, true)?;
            private_dir(&current_q)?;
            ensure!(
                current_q.metadata()?.ino() == q.metadata()?.ino(),
                "park replaced"
            );
            let decision = evidence::pinned_json(
                &Path::new(OUT).join(format!("review-{review}.json")),
                1 << 20,
                review,
            )?;
            let sec = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)?
                .as_secs();
            let t = decision["recorded_unix_seconds"]
                .as_u64()
                .context("review time")?;
            ensure!(
                t <= sec && sec - t < 1800 && sec < expires,
                "expired decision"
            );
            batch(&s, &dir, &q, &l.scope, digest, index, chunk, deleting)?;
        }
    }
    namespace_inventory(&dir, &q, &l)?;
    ensure!(
        fs::read_dir(procfd(&dir))?.all(|e| e.is_ok_and(|v| v.file_name() == PARK))
            && fs::read_dir(procfd(&q))?.next().is_none(),
        "unexpected final inventory"
    );
    for (index, chunk) in entries.chunks(BATCH).enumerate() {
        ensure!(
            s.maybe(&format!("batch-{index:05}-done.json"))?.is_some(),
            "missing durable completion"
        );
        reconcile_batch(&s, &dir, &q, &l, digest, index, chunk)?;
    }
    let complete = match s.maybe("complete.json")? {
        Some(v) => {
            ensure!(
                v["iid"] == IID
                    && v["scope"] == l.scope
                    && v["ledger"] == digest
                    && v["files"] == l.files.len()
                    && v["retired_leaf_allocated_bytes"] == allocated
                    && v["publication_authorized"] == false,
                "foreign completion"
            );
            v
        }
        None => {
            let v = json!({"iid":IID,"scope":l.scope,"ledger":digest,"files":l.files.len(),"retired_leaf_allocated_bytes":allocated,
         "available_bytes_before":start["before_available_bytes"],"available_bytes_after":free(&dir)?,"publication_authorized":false,"checkpoint_verified":false});
            s.json("complete.json", &v)?;
            v
        }
    };
    Ok(
        json!({"preflight":pre,"post_park":parked,"prior_completion":was_complete,"this_attempt_unlinked_leaf_allocated_bytes":present_before,"complete":complete}),
    )
}
