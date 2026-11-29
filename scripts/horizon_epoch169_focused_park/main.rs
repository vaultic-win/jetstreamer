//! Book and observe one immutable, noncanonical epoch 169 diagnostic in Anza's paid serial holding slot.
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::fs::{self, File};
use std::io::Write;
use std::os::fd::AsRawFd;
use std::os::unix::fs::{MetadataExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

#[allow(dead_code)]
#[path = "../horizon_epoch168_private_verify/custody.rs"]
mod custody;
use custody::{Bound, bound, digest, num, reference, string};

mod booking;
mod owner;

const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const REVIEW: &str = "epoch169-focused-partial-holding-review-20261129-v1";
const STATE: &str = "/home/sol/.jetstreamer-private/r2-holding-state-dev-samjohnson-v1";
const QUALDIR: &str = "/home/sol/.jetstreamer-private/epoch169-focused-partial-park-20261129-v1";
const QUAL_SHA: &str = "6fa39a9998c29dc45896838d08f44546f2772f64dc029b95f442bcd11d131929";
const READER_SHA: &str = "4d52b7c5a4639b5d2a8c1b22ac7be7b36d8258dbd77af141e84d4f021ce8a75c";
const BIN: &str = "/usr/local/lib/jetstreamer/horizon-holding-candidate-20261023-v1/jetstreamer-r2";
const BINARY_SHA: &str = "909248d8e4c1db4c3cd89e1a4f15205b4a59d442494f35b7635038152025bb7e";
const PLAN_SHA: &str = "65f7434b6c22bf876471a17db7a8ff603f082932772e9b70a8f027a49c288506";
const PAYLOAD_SHA: &str = "af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4";
const MANIFEST_SHA: &str = "80b9b12516e7ca8b42e7728902222aee5c6e1d547920d68da53440dbe546ae4d";
const LENGTH: u64 = 50_432_191_681;
const RAM: u64 = 2 << 30;
const META: u64 = 8 << 20;
const CPU: u64 = 1_000_000;
const PREFIX: &str = "horizon-closed169-park-focused-";
const ENVFILE: &str =
    "/var/lib/jetstreamer/r2-chronological-plugin-audit-deployment-20261118-v1/credentials.env";

fn root() -> PathBuf {
    Path::new(RT).join(REVIEW)
}
fn state() -> PathBuf {
    root().join("one-core-bookings-v1")
}
fn plan() -> PathBuf {
    root().join("sealed-park-plan-v1/plan.json")
}
fn expected(path: impl AsRef<Path>, sha: &str) -> Bound {
    Bound {
        path: path.as_ref().into(),
        sha256: sha.into(),
    }
}
fn clock() -> Result<Duration> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?)
}
fn boot_id() -> Result<String> {
    let id = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    ensure!(
        id.len() == 32 && id.bytes().all(|b| b.is_ascii_hexdigit()),
        "invalid boot ID"
    );
    Ok(id)
}
fn command(args: &[&str]) -> Result<String> {
    let o = Command::new(args[0]).args(&args[1..]).output()?;
    ensure!(
        o.status.success(),
        "{} failed: {}",
        args[0],
        String::from_utf8_lossy(&o.stderr)
    );
    Ok(String::from_utf8(o.stdout)?.trim().into())
}
fn write_once(path: &Path, doc: &Value) -> Result<Bound> {
    let parent = path.parent().context("receipt parent")?;
    let mut tmp = tempfile::NamedTempFile::new_in(parent)?;
    serde_json::to_writer_pretty(&mut tmp, doc)?;
    tmp.write_all(b"\n")?;
    tmp.as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    tmp.as_file().sync_all()?;
    tmp.persist_noclobber(path)?;
    File::open(parent)?.sync_all()?;
    bound(path)
}
fn private_state() -> Result<()> {
    let dir = state();
    if !dir.try_exists()? {
        fs::DirBuilder::new().create(&dir)?;
        File::open(root())?.sync_all()?;
    }
    let m = fs::symlink_metadata(&dir)?;
    ensure!(
        dir.canonicalize()? == dir
            && m.is_dir()
            && m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o777 == 0o700
            && m.dev() == fs::metadata("/home/sol")?.dev(),
        "unsafe holding booking state"
    );
    Ok(())
}
fn operator() -> Result<Bound> {
    let dir = root().join("one-core-tools-v1");
    let file = dir.join("park169");
    let seal = bound(&dir.join("deployment-seal-receipt.json"))?;
    let s = seal.json()?;
    let m = fs::metadata(&file)?;
    let me = fs::metadata("/proc/self/exe")?;
    ensure!(
        s["destination"] == dir.to_str().context("seal destination")?
            && (m.dev(), m.ino()) == (me.dev(), me.ino()),
        "use the sealed park169 controller"
    );
    let member = s["members"]
        .as_array()
        .context("tool members")?
        .iter()
        .find(|r| r["name"] == "park169")
        .context("park169 tool member")?;
    expected(file, string(member, "sha256")?).binary()?;
    Ok(seal)
}
fn source() -> Result<Value> {
    let p = expected(plan(), PLAN_SHA).json()?;
    let qualified = expected(
        Path::new(QUALDIR).join("ONE_CPU_QUALIFICATION.json"),
        QUAL_SHA,
    )
    .json()?;
    let readers = expected(
        Path::new(QUALDIR).join("TRANSITIVE_READERS.json"),
        READER_SHA,
    )
    .json()?;
    let evidence = reference(&qualified, "recorded_compute_predecessor")?.json()?;
    let ident = &evidence["exact_source_identity"];
    let s = Path::new(string(&p, "source")?);
    let m = fs::symlink_metadata(s)?;
    ensure!(
        qualified["plan"] == serde_json::to_value(expected(plan(), PLAN_SHA))?
            && p["length"] == LENGTH
            && p["sha256"] == PAYLOAD_SHA
            && p["eligibility"] == qualified["eligibility"]
            && qualified["manifest_sha256"] == MANIFEST_SHA
            && !readers["local_retirement_authorized"]
                .as_bool()
                .context("reader disposition")?
            && ident == &qualified["source_id"]
            && s.canonicalize()? == s
            && m.is_file()
            && m.uid() == 1001
            && m.gid() == 1003
            && m.nlink() == 1
            && m.dev() == num(ident, "device")?
            && m.ino() == num(ident, "inode")?
            && m.len() == LENGTH
            && m.mode() & 0o777 == 0o600
            && i128::from(m.ctime()) * 1_000_000_000 + i128::from(m.ctime_nsec())
                == i128::from(num(ident, "ctime_ns")?)
            && i128::from(m.mtime()) * 1_000_000_000 + i128::from(m.mtime_nsec())
                == i128::from(num(ident, "mtime_ns")?),
        "source differs from the measured diagnostic"
    );
    reference(&p, "eligibility")?.json()?;
    reference(&p, "mapping")?.json()?;
    Ok(qualified)
}
fn native_receipt() -> Result<Option<Bound>> {
    let path = Path::new(STATE)
        .join("receipts")
        .join(format!("custody-{MANIFEST_SHA}.json"));
    if !path.try_exists()? {
        return Ok(None);
    }
    let q = source()?;
    let f = bound(&path)?;
    let r = f.json()?;
    let p = expected(plan(), PLAN_SHA).json()?;
    ensure!(
        r["schema"] == "jetstreamer-horizon-holding-custody-v2"
            && r["bucket"] == "solana-archive-with-accounts-data"
            && r["host"] == "dev-samjohnson"
            && r["prefix"] == "node_02/"
            && r["source"] == p["source"]
            && r["mapping"] == p["mapping"]
            && r["eligibility"] == p["eligibility"]
            && r["manifest"] == q["manifest"]
            && r["manifest_sha256"] == MANIFEST_SHA
            && digest(&serde_json::to_vec(&r["manifest"])?) == MANIFEST_SHA
            && r["manifest_key"] == format!("node_02/manifests/{MANIFEST_SHA}.json")
            && r["sha256"] == PAYLOAD_SHA
            && r["object_key"] == format!("node_02/objects/{PAYLOAD_SHA}.blob")
            && r["length"] == LENGTH
            && !string(&r, "object_etag")?.is_empty()
            && r["remote_sha256_readback"] == true
            && r["local_source_revalidated"] == true
            && [
                "local_retirement_authorized",
                "canonical_publication_authorized",
                "replay_launch_authorized",
                "runtime_checkpoint_qualified",
                "job_resume_authorized"
            ]
            .iter()
            .all(|k| r[k] == false)
            && ["reference_census_before", "reference_census_after"]
                .iter()
                .all(|k| r[k]["references"] == json!([])
                    && r[k]["inspected_processes"].as_u64().is_some_and(|n| n > 0)),
        "different native holding receipt"
    );
    Ok(Some(f))
}
fn lock() -> Result<File> {
    let p = Path::new("/run/horizon-epoch171-to136-g1.operation.lock");
    let f = File::open(p)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & 0o022 == 0
            && p.canonicalize()? == p,
        "unexpected controller lock"
    );
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "controller operation lock occupied"
    );
    ensure!(
        fs::metadata(p)?.ino() == m.ino(),
        "controller lock replaced"
    );
    Ok(f)
}
fn run(args: &[String]) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "requires the root campaign controller"
    );
    unsafe {
        libc::umask(0o077);
    }
    if let [action, path, sha] = args {
        if action == "check-saved" {
            return booking::check_saved(path, sha);
        }
    }
    let seal = operator()?;
    match args {
        [verb, unit] if verb == "holder" => owner::holder(unit),
        [verb] if verb == "settle" => {
            let _lock = lock()?;
            private_state()?;
            owner::settle()
        }
        [verb] if verb == "quote" || verb == "start" => {
            let _lock = lock()?;
            private_state()?;
            booking::book(verb == "start", &seal)
        }
        _ => bail!("usage: park169 quote|start|settle|holder UNIT"),
    }
}
fn main() -> Result<()> {
    println!("{}", run(&std::env::args().skip(1).collect::<Vec<_>>())?);
    Ok(())
}
