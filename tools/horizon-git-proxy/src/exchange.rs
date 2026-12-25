use super::*;

const QUERY: &str = "jetstreamer-git-request-v1";
const RESPONSE: &str = "jetstreamer-git-read-v1";
fn channel(c: &Config, key: &SigningKey) -> (String, String) {
    let own = hex::encode(key.verifying_key().as_bytes());
    match c.role {
        Role::Client => (own, c.peer.clone()),
        Role::Coordinator => (c.peer.clone(), own),
    }
}
fn fresh(stamp: u64, now: u64, max: u64) -> Result<()> {
    ensure!(
        stamp <= now.saturating_add(SKEW) && now <= stamp.saturating_add(max),
        "stale or future proxy message"
    );
    Ok(())
}
fn folder(c: &Config, kind: &str, id: &str) -> Result<PathBuf> {
    bytes32(id)?;
    let p = c.spool.join(format!("{kind}-{id}"));
    fs::create_dir(&p).context("request already claimed or spool unavailable")?;
    directory(&p)?;
    File::open(&c.spool)?.sync_all()?;
    Ok(p)
}
fn received(c: &Config, key: &SigningKey, raw: &[u8], now: u64) -> Result<Request> {
    let (client, coordinator) = channel(c, key);
    let r: Request = check(raw, &client)?;
    ensure!(
        r.schema == QUERY
            && r.project == PROJECT
            && r.branch == BRANCH
            && r.client == client
            && r.coordinator == coordinator
            && oid(&r.base),
        "wrong request scope"
    );
    bytes32(&r.nonce)?;
    fresh(r.created, now, MAX_WAIT)?;
    if let Some(p) = &r.patch {
        ensure!((1..=MAX_FILE).contains(&p.size), "patch size");
        bytes32(&p.sha256)?;
    }
    Ok(r)
}
fn issue(c: &Config, key: &SigningKey, base: String, patch: bool) -> Result<(PathBuf, Vec<u8>)> {
    ensure!(
        c.role == Role::Client && oid(&base),
        "invalid client or base"
    );
    let nonce = hex::encode(random()?);
    let dir = folder(c, "out", &nonce)?;
    let patch = if patch {
        let path = dir.join("change.patch");
        diff::export(c, &base, &path)?;
        Some(Payload::for_bytes(&read(&path, MAX_FILE)?))
    } else {
        None
    };
    let (client, coordinator) = channel(c, key);
    let raw = sign(
        Request {
            schema: QUERY.into(),
            client,
            coordinator,
            project: PROJECT.into(),
            branch: BRANCH.into(),
            base,
            nonce,
            created: time()?,
            patch,
        },
        key,
    )?;
    put(&dir.join("request.json"), &raw)?;
    Ok((dir, raw))
}
fn answer(c: &Config, key: &SigningKey, query: &[u8], proof: &[u8], now: u64) -> Result<Answer> {
    let r = received(c, key, query, now)?;
    ensure!(
        c.role == Role::Client && r.patch.is_none(),
        "not a read request"
    );
    let a: Answer = check(proof, &c.peer)?;
    ensure!(
        a.schema == RESPONSE
            && a.request_sha256 == hash(query)
            && oid(&a.head)
            && a.observed.saturating_add(SKEW) >= r.created,
        "response does not match this request"
    );
    fresh(a.observed, now, MAX_RESPONSE_AGE)?;
    ensure!(
        (a.head != r.base) == a.bundle.is_some(),
        "missing or unexpected bundle"
    );
    if let Some(p) = &a.bundle {
        ensure!((1..=MAX_FILE).contains(&p.size), "bundle size");
        bytes32(&p.sha256)?;
    }
    Ok(a)
}
// The uploader captures Git stderr, so a separate courier needs discovery.
// Only authenticated, still-open reads are eligible. Diffs require manual review.
pub fn pending(c: &Config, key: &SigningKey) -> Result<()> {
    ensure!(c.role == Role::Client, "expected client");
    let now = time()?;
    for item in fs::read_dir(&c.spool)? {
        let item = item?;
        let Some(id) = item
            .file_name()
            .to_str()
            .and_then(|s| s.strip_prefix("out-"))
            .map(str::to_owned)
        else {
            continue;
        };
        bytes32(&id)?;
        let dir = item.path();
        directory(&dir)?;
        if dir.join("closed").try_exists()?
            || dir.join("answer.json").try_exists()?
            || !dir.join("request.json").try_exists()?
        {
            continue;
        }
        let raw = read(&dir.join("request.json"), META)?;
        let r: Request = check(&raw, &channel(c, key).0)?;
        if r.patch.is_some() || now >= r.created.saturating_add(MAX_WAIT) {
            continue;
        }
        let req = received(c, key, &raw, now)?;
        ensure!(req.nonce == id, "wrong request directory");
        println!(
            "{}",
            serde_json::json!({"nonce":id,"request_sha256":hash(&raw),"base":req.base,"expires":req.created.saturating_add(MAX_WAIT)})
        );
    }
    Ok(())
}

pub fn propose(c: &Config, key: &SigningKey, base: &str) -> Result<()> {
    ensure!(base == transport::base(c)?, "local HEAD mismatch");
    let (dir, _) = issue(c, key, base.into(), true)?;
    println!(
        "Review the staged proposal in {} before relaying. No Git push was attempted.",
        dir.display()
    );
    Ok(())
}
pub fn respond(c: &Config, key: &SigningKey, source: &Path, review: bool) -> Result<()> {
    directory(source)?;
    let raw = read(&source.join("request.json"), META)?;
    let r = received(c, key, &raw, time()?)?;
    ensure!(
        c.role == Role::Coordinator && review == r.patch.is_some(),
        "wrong request type"
    );
    let output = folder(c, if review { "review" } else { "answer" }, &r.nonce)?;
    put(&output.join("request.json"), &raw)?;
    if let Some(p) = r.patch {
        let data = read(&source.join("change.patch"), MAX_FILE)?;
        p.verify(&data)?;
        let f = output.join("change.patch");
        put(&f, &data)?;
        let paths = diff::review(c, &r.base, &f, &data)?;
        let record = serde_json::json!({"request_sha256":hash(&raw),"base":r.base,"patch":p,"paths":paths,"applied":false,"publication_authorized":false});
        put(&output.join("review.json"), &serde_json::to_vec(&record)?)?;
        println!(
            "Diff checked in isolation at {}. Review and testing still required.",
            output.display()
        );
        return Ok(());
    }
    let bundle = output.join("objects.bundle");
    let started = Instant::now();
    let head = upstream::resolve(c, &r, &bundle)?;
    let observed = time()?;
    fresh(r.created, observed, MAX_WAIT)?;
    ensure!(
        started.elapsed() <= Duration::from_secs(MAX_RESPONSE_AGE) && oid(&head),
        "upstream timed out or returned invalid branch"
    );
    let payload = if head == r.base {
        ensure!(!bundle.try_exists()?, "unexpected bundle");
        None
    } else {
        Some(Payload::for_bytes(&read(&bundle, MAX_FILE)?))
    };
    let a = sign(
        Answer {
            schema: RESPONSE.into(),
            request_sha256: hash(&raw),
            observed,
            head,
            bundle: payload,
        },
        key,
    )?;
    put(&output.join("answer.json"), &a)?;
    println!("{}", output.display());
    Ok(())
}
pub fn deliver(c: &Config, key: &SigningKey, id: &str, source: &Path) -> Result<()> {
    bytes32(id)?;
    directory(source)?;
    let target = c.spool.join(format!("out-{id}"));
    directory(&target)?;
    let raw = read(&target.join("request.json"), META)?;
    let proof = read(&source.join("answer.json"), META)?;
    ensure!(
        received(c, key, &raw, time()?)?.nonce == id,
        "different pending exchange"
    );
    let a = answer(c, key, &raw, &proof, time()?)?;
    ensure!(!target.join("closed").try_exists()?, "exchange closed");
    let input = source.join("objects.bundle");
    if let Some(p) = a.bundle {
        let data = read(&input, MAX_FILE)?;
        p.verify(&data)?;
        put(&target.join("objects.bundle"), &data)?;
    } else {
        ensure!(!input.try_exists()?, "unexpected bundle");
    }
    put(&target.join("answer.json"), &proof)?;
    Ok(())
}
pub fn ssh(c: &Config, key: &SigningKey, args: &[String]) -> Result<()> {
    transport::check_args(c, args)?;
    let base = transport::base(c)?;
    let start = Instant::now();
    let (dir, query) = issue(c, key, base.clone(), false)?;
    eprintln!("Waiting for the paired coordinator at {}", dir.display());
    let file = dir.join("answer.json");
    while !file.try_exists()? && start.elapsed() < Duration::from_secs(MAX_WAIT) {
        std::thread::sleep(Duration::from_millis(250));
    }
    put(&dir.join("closed"), hash(&query).as_bytes())?;
    ensure!(
        start.elapsed() < Duration::from_secs(MAX_WAIT),
        "Git proxy deadline expired"
    );
    let proof = read(&file, META)?;
    let a = answer(c, key, &query, &proof, time()?)?;
    let tmp = tempfile::tempdir_in(&c.spool)?;
    let bundle = if let Some(p) = a.bundle {
        let b = read(&dir.join("objects.bundle"), MAX_FILE)?;
        p.verify(&b)?;
        let path = tmp.path().join("verified.bundle");
        put(&path, &b)?;
        Some(path)
    } else {
        None
    };
    ensure!(
        transport::base(c)? == base && start.elapsed() < Duration::from_secs(MAX_WAIT),
        "local checkout changed or deadline expired"
    );
    fresh(a.observed, time()?, MAX_RESPONSE_AGE)?;
    transport::serve(c, &base, &a.head, bundle.as_deref())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;
    fn pair(dir: &Path) -> Result<(Config, SigningKey, Config, SigningKey)> {
        let mut keys = Vec::new();
        for i in ["client", "coordinator"] {
            let path = dir.join(i);
            fs::create_dir(&path)?;
            fs::set_permissions(&path, fs::Permissions::from_mode(0o700))?;
            let k = SigningKey::from_bytes(&random()?);
            put(&path.join("key"), &k.to_bytes())?;
            keys.push((path, hex::encode(k.verifying_key().as_bytes())));
        }
        let open = |i: usize, r: Role| -> Result<_> {
            let p = &keys[i].0;
            put(
                &p.join("config"),
                &serde_json::to_vec(&serde_json::json!({
                 "repository":p,"origin":format!("git@github.com:{PROJECT}"),"spool":p,
                 "role":r,"identity":p.join("key"),"peer":keys[1-i].1
                }))?,
            )?;
            Config::open(&p.join("config"), r)
        };
        let (a, b) = open(0, Role::Client)?;
        let (c, d) = open(1, Role::Coordinator)?;
        Ok((a, b, c, d))
    }
    fn make(query: &[u8], head: String, when: u64) -> Answer {
        Answer {
            schema: RESPONSE.into(),
            request_sha256: hash(query),
            observed: when,
            head,
            bundle: None,
        }
    }
    #[test]
    fn authentic_response_is_specific_to_each_exchange() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let (a, b, c, d) = pair(tmp.path())?;
        let base = "a".repeat(40);
        let now = time()?;
        let (p, q) = issue(&a, &b, base.clone(), false)?;
        let first = received(&c, &d, &q, now)?;
        let (_, second) = issue(&a, &b, base.clone(), false)?;
        let reply = sign(make(&q, base.clone(), now), &d)?;
        answer(&a, &b, &q, &reply, now)?;
        assert!(answer(&a, &b, &second, &reply, now).is_err());
        assert!(answer(&a, &b, &q, &sign(make(&q, base.clone(), now), &b)?, now).is_err());
        assert!(answer(&a, &b, &q, &reply, now + MAX_RESPONSE_AGE + 1).is_err());
        assert!(answer(&a, &b, &q, &reply, now - SKEW - 1).is_err());
        assert!(received(&c, &d, &q, now + MAX_WAIT + 2).is_err());
        let mut tampered = reply.clone();
        tampered.push(b' ');
        assert!(answer(&a, &b, &q, &tampered, now).is_err());
        let mut wrong = first.clone();
        wrong.branch = "refs/heads/main".into();
        assert!(received(&c, &d, &sign(wrong, &b)?, now).is_err());
        let mut wrong = first.clone();
        wrong.project = "other".into();
        assert!(received(&c, &d, &sign(wrong, &b)?, now).is_err());
        let mut wrong = first.clone();
        wrong.coordinator = wrong.client.clone();
        assert!(received(&c, &d, &sign(wrong, &b)?, now).is_err());
        let mut wrong = first.clone();
        wrong.patch = Some(Payload::for_bytes(b"something"));
        let patch = sign(wrong, &b)?;
        assert!(answer(&a, &b, &patch, &sign(make(&patch, base, now), &d)?, now).is_err());
        let dir = folder(&c, "answer", &first.nonce)?;
        assert!(folder(&c, "answer", &first.nonce).is_err());
        put(&dir.join("answer.json"), &reply)?;
        deliver(&a, &b, &first.nonce, &dir)?;
        assert!(deliver(&a, &b, &first.nonce, &dir).is_err());
        assert_eq!(read(&p.join("answer.json"), META)?, reply);
        Ok(())
    }
    #[test]
    fn reject_wrong_bundle_reuse_and_unsafe_files() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let (a, b, c, d) = pair(tmp.path())?;
        let base = "1".repeat(40);
        let (p, q) = issue(&a, &b, base.clone(), false)?;
        let now = time()?;
        let req = received(&c, &d, &q, now)?;
        let mut resp = make(&q, "2".repeat(40), now);
        assert!(answer(&a, &b, &q, &sign(&resp, &d)?, now).is_err());
        resp.bundle = Some(Payload::for_bytes(b"expected"));
        let dir = folder(&c, "answer", &req.nonce)?;
        put(&dir.join("answer.json"), &sign(&resp, &d)?)?;
        put(&dir.join("objects.bundle"), b"different")?;
        assert!(deliver(&a, &b, &req.nonce, &dir).is_err());
        assert!(!p.join("answer.json").exists());
        resp.head = base;
        assert!(answer(&a, &b, &q, &sign(&resp, &d)?, now).is_err());
        put(&p.join("closed"), b"closed")?;
        assert!(deliver(&a, &b, &req.nonce, &dir).is_err());
        let key = &a.identity;
        fs::hard_link(key, p.join("unexpected"))?;
        assert!(read(key, 32).is_err());
        assert!(put(key, b"overwrite").is_err());
        assert!(read(&p.join("request.json"), 32).is_err());
        Ok(())
    }
}
