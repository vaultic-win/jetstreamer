//! A signed, branch-specific Gent transport for a coordinator with no GitHub credential.
mod diff;
mod exchange;
mod transport;
mod upstream;
use anyhow::{Context, Result, bail, ensure};
use ed25519_dalek::{Signer, SigningKey, VerifyingKey};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use sha2::{Digest, Sha256};
use std::{
    env,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

const BRANCH: &str = "refs/heads/account-updates";
const PROJECT: &str = "vaultic-win/jetstreamer.git";
const MAX_FILE: u64 = 30 * 1024 * 1024;
const META: u64 = 16 * 1024;
const MAX_RESPONSE_AGE: u64 = 120;
const MAX_WAIT: u64 = 900;
const SKEW: u64 = 10;

fn time() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn hash(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}
fn random() -> Result<[u8; 32]> {
    let mut out = [0; 32];
    File::open("/dev/urandom")?.read_exact(&mut out)?;
    Ok(out)
}
fn oid(v: &str) -> bool {
    v.len() == 40
        && v.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && v.bytes().any(|b| b != b'0')
}
fn bytes32(v: &str) -> Result<[u8; 32]> {
    let mut b = [0; 32];
    hex::decode_to_slice(v, &mut b)?;
    ensure!(hex::encode(b) == v && b != [0; 32], "invalid pin");
    Ok(b)
}
fn uid() -> u32 {
    unsafe { libc::geteuid() }
}
fn directory(p: &Path) -> Result<()> {
    let m = p.symlink_metadata()?;
    ensure!(
        p.is_absolute()
            && p.canonicalize()? == p
            && m.is_dir()
            && m.uid() == uid()
            && m.mode() & 0o077 == 0,
        "expected canonical private directory"
    );
    Ok(())
}
fn read(p: &Path, max: u64) -> Result<Vec<u8>> {
    ensure!(
        p.is_absolute() && p.canonicalize()? == p,
        "noncanonical file"
    );
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(p)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == uid()
            && m.mode() & 0o077 == 0
            && (1..=max).contains(&m.len()),
        "unsafe or empty local file"
    );
    let mut b = Vec::new();
    (&mut file).take(max + 1).read_to_end(&mut b)?;
    let end = file.metadata()?;
    let path = p.symlink_metadata()?;
    ensure!(
        m.len() == b.len() as u64
            && [end, path]
                .iter()
                .all(|n| (m.dev(), m.ino(), m.ctime(), m.ctime_nsec())
                    == (n.dev(), n.ino(), n.ctime(), n.ctime_nsec())),
        "local file changed"
    );
    Ok(b)
}
fn put(p: &Path, bytes: &[u8]) -> Result<()> {
    let parent = p.parent().context("no parent")?;
    directory(parent)?;
    let mut staged = tempfile::NamedTempFile::new_in(parent)?;
    staged.write_all(bytes)?;
    staged.as_file().sync_all()?;
    staged.persist_noclobber(p)?;
    File::open(parent)?.sync_all()?;
    Ok(())
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
enum Role {
    Client,
    Coordinator,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    role: Role,
    repository: PathBuf,
    origin: String,
    spool: PathBuf,
    identity: PathBuf,
    peer: String,
}
impl Config {
    fn open(p: &Path, role: Role) -> Result<(Self, SigningKey)> {
        let c: Self = serde_json::from_slice(&read(p, META)?)?;
        ensure!(c.role == role, "wrong proxy role");
        let (host, path) = c
            .origin
            .strip_prefix("git@")
            .and_then(|v| v.split_once(':'))
            .context("expected exact GitHub SSH origin")?;
        ensure!(
            !host.is_empty()
                && host.len() <= 253
                && host.as_bytes()[0].is_ascii_alphanumeric()
                && host
                    .bytes()
                    .all(|x| x.is_ascii_alphanumeric() || b"._-".contains(&x))
                && path == PROJECT,
            "incorrect repository"
        );
        directory(&c.spool)?;
        let m = c.repository.symlink_metadata()?;
        ensure!(
            m.is_dir()
                && m.uid() == uid()
                && m.mode() & 0o022 == 0
                && c.repository.canonicalize()? == c.repository,
            "untrusted repository"
        );
        directory(c.identity.parent().context("identity directory")?)?;
        let key = SigningKey::from_bytes(
            &read(&c.identity, 32)?
                .try_into()
                .map_err(|_| anyhow::anyhow!("bad signing identity"))?,
        );
        let peer = VerifyingKey::from_bytes(&bytes32(&c.peer)?)?;
        ensure!(
            !peer.is_weak() && peer != key.verifying_key(),
            "invalid peer"
        );
        Ok((c, key))
    }
}
#[derive(Serialize, Deserialize, PartialEq, Eq, Debug, Clone)]
#[serde(deny_unknown_fields)]
struct Payload {
    size: u64,
    sha256: String,
}
impl Payload {
    fn for_bytes(b: &[u8]) -> Self {
        Self {
            size: b.len() as u64,
            sha256: hash(b),
        }
    }
    fn verify(&self, b: &[u8]) -> Result<()> {
        ensure!(self == &Self::for_bytes(b), "payload mismatch");
        Ok(())
    }
}
#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Request {
    schema: String,
    project: String,
    branch: String,
    base: String,
    nonce: String,
    client: String,
    coordinator: String,
    created: u64,
    patch: Option<Payload>,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Answer {
    schema: String,
    request_sha256: String,
    observed: u64,
    head: String,
    bundle: Option<Payload>,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Signed<T> {
    body: T,
    signature: String,
}
fn sign<T: Serialize>(body: T, key: &SigningKey) -> Result<Vec<u8>> {
    let signature = hex::encode(key.sign(&serde_json::to_vec(&body)?).to_bytes());
    Ok(serde_json::to_vec(&Signed { body, signature })?)
}
fn check<T: DeserializeOwned + Serialize>(b: &[u8], pubkey: &str) -> Result<T> {
    let signed: Signed<T> = serde_json::from_slice(b)?;
    ensure!(
        serde_json::to_vec(&signed)? == b,
        "noncanonical signed envelope"
    );
    let key = VerifyingKey::from_bytes(&bytes32(pubkey)?)?;
    let sig = ed25519_dalek::Signature::from_slice(&hex::decode(&signed.signature)?)?;
    key.verify_strict(&serde_json::to_vec(&signed.body)?, &sig)?;
    Ok(signed.body)
}

fn main() -> Result<()> {
    unsafe {
        libc::umask(0o077);
    }
    let args = env::args().skip(1).collect::<Vec<_>>();
    if let [verb, path] = args.as_slice()
        && verb == "keygen"
    {
        let key = SigningKey::from_bytes(&random()?);
        put(Path::new(path), &key.to_bytes())?;
        println!("{}", hex::encode(key.verifying_key().as_bytes()));
        return Ok(());
    }
    let [verb, path, rest @ ..] = args.as_slice() else {
        bail!("expected command and absolute configuration path")
    };
    let role = match verb.as_str() {
        "ssh" | "submit" | "deliver" | "pending" => Role::Client,
        "respond" | "review" => Role::Coordinator,
        _ => bail!("unknown Git proxy operation"),
    };
    let (config, key) = Config::open(Path::new(path), role)?;
    match (verb.as_str(), rest) {
        ("pending", []) => exchange::pending(&config, &key),
        ("ssh", args) => exchange::ssh(&config, &key, args),
        ("submit", [base]) => exchange::propose(&config, &key, base),
        ("deliver", [nonce, dir]) => exchange::deliver(&config, &key, nonce, Path::new(dir)),
        ("respond" | "review", [dir]) => {
            exchange::respond(&config, &key, Path::new(dir), verb == "review")
        }
        _ => bail!("wrong Git proxy arguments"),
    }
}
