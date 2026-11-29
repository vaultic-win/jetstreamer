//! Retire generation-pinned bootstrap downloads for the published 168 and 199 archives.
use super::*;
use std::ffi::CString;
use std::os::fd::FromRawFd;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const PRICE_STATE: &str = "snapshot-inputs-build-v1";
const SOURCE168: &str =
    "/home/sol/.jetstreamer-private/epoch168-tail-source-20261126.IsliDR5k/gcs-tail-pair.Ify3Ueef";
const BASE199: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch199-hourly-tail-source-20261126-v1/inputs";
struct Scope {
    epoch: u64,
    parent: &'static str,
    file: &'static str,
    parent_identity: (u64, u32, u32, u32),
    generation: &'static str,
    size: u64,
    allocated: u64,
    ids: (u64, u32, u32, u32),
    times: (i64, i64, i64, i64),
    md5: &'static str,
    crc: &'static str,
    source: (&'static str, &'static str),
    publication: (&'static str, &'static str),
    fragments: [(&'static str, &'static str, &'static str); 2],
}
const A: Scope = Scope {
    epoch: 168,
    parent: SOURCE168,
    file: "snapshot-72994766-B9ETcpnA6DWUEweDVfBTjqJjXML6GmHdbtXWZKBZEZ6J.tar.zst",
    parent_identity: (116326741, 1001, 1001, 0o700),
    generation: "1634787415939215",
    size: 2106797561,
    allocated: 4114848 * 512,
    ids: (116326589, 1001, 1001, 0o600),
    times: (1795700899, 81812959, 1795700899, 108813092),
    md5: "h+LE2Oc6KNXaXcNHxSzxYQ==",
    crc: "5pblfA==",
    source: (
        "epoch168-tail-authenticated-source-20261126-v1/AUTHENTICATED_INPUT_CUSTODY.json",
        "04a7aed3cf2bfa2f392f13fcac8332f882587f23607eae27323efd87e33d3865",
    ),
    publication: (
        "epoch168-exact-publication-v1/publication-receipts/epoch-168.r2.json",
        "ac3cf4babbb8e49559411d4a8db83b7b992da8cbc148e70aef57bfb35ba8634c",
    ),
    fragments: [
        (
            "horizon-168-focused-source-preflight-20261126-v2.service",
            "06190a5284904dbcb2f02be614c9594b41d23637d6fe161c60aacfb85050ba3f",
            "28de89aec6b647da978147fd03a89587",
        ),
        (
            "horizon-168-focused-source-preflight-20261126-v3.service",
            "d9d14c9cc9cae0a1ce3e86aa4d99dac7657fb849be0ea4dd87713a462a67c542",
            "46c0f3f70eb547a79054866d14d4af53",
        ),
    ],
};
const B: Scope = Scope {
    epoch: 199,
    parent: BASE199,
    file: "snapshot-86397997-2Qqd3vyqYQByQGbmzyXE9GgG5X5C3xRUSFSdDnsiBSaw.tar.zst",
    parent_identity: (105647945, 0, 0, 0o700),
    generation: "1634789453502806",
    size: 8022313674,
    allocated: 15668600 * 512,
    ids: (105648034, 0, 1003, 0o444),
    times: (1795667577, 596523647, 1795667632, 380780202),
    md5: "CsRvp6s7+ZI8hP3ewtFBsw==",
    crc: "mv1h1Q==",
    source: (
        "epoch199-hourly-tail-source-20261126-v1/SHORT_TAIL_SOURCE.json",
        "147403306d8381a81a799104afd33bd83a360a0674000303416cf0ffafe09c0e",
    ),
    publication: (
        "epoch199-retained-full-verification-20261126-v1/publication-receipts/epoch-199.r2.json",
        "035731b86d7df7bf98aacc935635fad7196035c909fe8af5e3037f4db061b72d",
    ),
    fragments: [
        (
            "horizon-199-short-tail-no-worker-20261126-v2.service",
            "03a85a6ac2dc0a4a3cf6991a0138c693f1e29852c78b8db50e0b6890838e8631",
            "be237b40709743cdaaef328b088a160a",
        ),
        (
            "horizon-199-short-tail-no-worker-20261126-v3.service",
            "97b03e5ef5a7d04cc213c1e74c23da6140665325322e5d2b45e4d171f7fcbaa4",
            "53fe5c5e1e8849678094f62575b477bb",
        ),
    ],
};

impl Scope {
    fn identity(&self, m: &Metadata) -> Result<()> {
        ensure!(
            m.is_file()
                && m.dev() == 64512
                && m.nlink() == 1
                && (m.ino(), m.uid(), m.gid(), m.mode() & 0o777) == self.ids
                && (m.len(), m.blocks() * 512) == (self.size, self.allocated)
                && (m.mtime(), m.mtime_nsec(), m.ctime(), m.ctime_nsec()) == self.times,
            "different epoch {} snapshot",
            self.epoch
        );
        Ok(())
    }
}
fn identity168(m: &Metadata) -> Result<()> {
    A.identity(m)
}
fn identity199(m: &Metadata) -> Result<()> {
    B.identity(m)
}

fn verify_json(path: &Path, sha: &str) -> Result<Value> {
    Ok(serde_json::from_slice(&verify(path, sha)?)?)
}

pub(super) fn run(apply: bool, epoch: &str, path: &str, digest: &str) -> Result<()> {
    let (s, identity): (&Scope, fn(&Metadata) -> Result<()>) = match epoch {
        "168" => (&A, identity168),
        "199" => (&B, identity199),
        _ => anyhow::bail!("unsupported epoch"),
    };
    let state = Path::new(STATE).join(PRICE_STATE);
    let m = state.symlink_metadata()?;
    ensure!(
        m.is_dir() && m.uid() == 0 && m.mode() & 0o777 == 0o700,
        "unexpected state"
    );
    let proof_path = Path::new(path);
    ensure!(
        proof_path.parent() == Some(state.as_path())
            && proof_path
                .file_name()
                .and_then(|n| n.to_str())
                .is_some_and(|n| n.starts_with("QUALIFIED_") && n.ends_with(".json")),
        "unexpected source receipt path"
    );
    let proof = verify_json(proof_path, digest)?;
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let stamp = proof["unix"].as_u64().context("receipt clock")?;
    ensure!(
        stamp <= now
            && now - stamp <= 120
            && proof["epoch"] == s.epoch
            && proof["masked_price_and_writer"] == true,
        "wrong or expired readback"
    );
    // The controller holds the joint booking lock continuously from the pricing proof through detach.
    let fd: i32 = env::var("HORIZON_SNAPSHOT_OPERATION_FD")?.parse()?;
    ensure!(fd >= 3, "missing operation lease");
    let lock_file = unsafe { File::from_raw_fd(fd) };
    let st = lock_file.metadata()?;
    ensure!(
        (st.dev(), st.ino(), st.uid(), st.nlink(), st.mode() & 0o777) == (26, 3453440, 0, 1, 0o600)
            && unsafe { libc::flock(fd, libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "wrong or unavailable operation lease"
    );
    let _mutation = lock(
        &Path::new(HOME).join("r2-receipts/local-mutation.lock"),
        64512,
        101135013,
        1001,
    )?;
    let pub_data = verify_json(&Path::new(RT).join(s.publication.0), s.publication.1)?;
    let source = verify_json(&Path::new(RT).join(s.source.0), s.source.1)?;
    let remote = &proof["remote"];
    let expected_name = format!(
        "{}/hourly/{}",
        if s.epoch == 168 {
            "72575704"
        } else {
            "85967282"
        },
        s.file
    );
    ensure!(
        remote["bucket"] == "mainnet-beta-ledger-us-ny5"
            && remote["name"] == expected_name
            && remote["generation"] == s.generation
            && remote["size"] == s.size
            && remote["md5_hash"] == s.md5
            && remote["crc32c_hash"] == s.crc,
        "generation-pinned restore no longer matches the verified download"
    );
    ensure!(
        pub_data["epoch"] == s.epoch
            && pub_data["remote_sha256_readback"] == true
            && proof["ready"]["epoch"] == s.epoch
            && proof["ready"]["state"] == "ready-pair"
            && proof["ready"]["archive_length"] == pub_data["archive_length"]
            && proof["ready"]["sidecar_sha256"] == pub_data["archive_sha256"],
        "ready pair differs"
    );
    ensure!(
        source["epoch"] == 168 || source["scope"]["epoch"] == 199,
        "incorrect source"
    );
    let parent_path = Path::new(s.parent);
    let image = parent_path.join(s.file);
    let directory = open(parent_path, false)?;
    let d = directory.metadata()?;
    ensure!(
        d.is_dir()
            && d.dev() == 64512
            && (d.ino(), d.uid(), d.gid(), d.mode() & 0o777) == s.parent_identity,
        "wrong parent"
    );
    identity(&image.symlink_metadata()?)?;
    let mut fragments = Vec::new();
    for (unit, sha, iid) in s.fragments {
        let fragment = Path::new("/run/systemd/transient").join(unit);
        if fragment.try_exists()? {
            verify(&fragment, sha)?;
            drained(unit, "failed")?;
            ensure!(
                command(
                    "/usr/bin/systemctl",
                    &["show", unit, "-p", "InvocationID", "--value"]
                )?
                .trim()
                    == iid,
                "historical unit reused"
            );
            fragments.push(fragment.to_str().unwrap().to_string());
        } else {
            drained(unit, "inactive")?;
        }
    }
    let allowed: Vec<_> = fragments.iter().map(String::as_str).collect();
    let home_alias = if s.epoch == 199 {
        PathBuf::from(HOME)
            .join("horizon-root-runtime-data")
            .join(parent_path.strip_prefix(RT)?)
    } else {
        parent_path.to_owned()
    };
    ensure!(
        home_alias.metadata()?.ino() == d.ino() && home_alias.metadata()?.dev() == d.dev(),
        "wrong home alias"
    );
    let mut evidence = Vec::new();
    for name in BTreeSet::from([&image, &home_alias.join(s.file)]) {
        let scan = process_references::scan(Path::new("/proc"), name)?;
        ensure!(
            scan.inspected_processes > 0 && scan.references.is_empty(),
            "live snapshot references: {:?}",
            scan.references
        );
        let staged = dev_cache_check::sol_staged_path_references(name)?;
        ensure!(
            staged["references"].as_array().is_some_and(|rows| rows
                .iter()
                .all(|r| r.as_str().is_some_and(|r| allowed.contains(&r)))),
            "staged snapshot reference"
        );
        evidence.push(
            json!({"file":name,"scan":scan,"staging":runtime_staging_allowed(name,&allowed)?}),
        );
    }
    no_loop_alias(&[&image])?;
    let check = json!({"path":image,"device":64512,"inode":s.ids.0,"allocated":s.allocated,"closure":{"source":s.source.1,"publication":s.publication.1,"generation":s.generation},"price":proof_path,"price_sha256":digest,"namespaces":no_private_bind(&home_alias.join(s.file))?,"references":evidence});
    prefix162::detach_named(
        apply,
        &state,
        &directory,
        &image,
        &CString::new(s.file)?,
        &format!("epoch{epoch}-snapshot"),
        check,
        identity,
    )
}
