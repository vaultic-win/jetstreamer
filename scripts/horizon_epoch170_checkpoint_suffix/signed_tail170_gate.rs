//! Hold the exact private epoch 170 final replay before loading a Bank.
use std::{
    env, fs, io,
    os::unix::{fs::MetadataExt, process::CommandExt},
    path::Path,
    process::Command,
    thread,
    time::{Duration, Instant},
};

#[allow(dead_code)]
#[path = "../horizon_epoch166_bounded_reproduction/held_indexes.rs"]
mod held_indexes;

const EPOCH: u64 = 170;
const ROOT: &str = "/home/sol/.jetstreamer-private/epoch170-signed-final-tail-20261202-v1";
const UNIT: &str = "horizon-qualify-170-signed-final-tail-20261202-v1.service";
const ALIAS: &str = "/run/horizon-170-signed-final-tail-v1";
const HOLD_TIMEOUT: Duration = Duration::from_secs(600);

fn hex(value: &str, len: usize) -> bool {
    value.len() == len
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && value.bytes().any(|b| b != b'0')
}

fn invocation_id_is_valid(value: &str) -> bool {
    hex(value, 32)
}

fn node_args(digest: &str) -> io::Result<Vec<String>> {
    if !hex(digest, 64) {
        return Err(io::Error::other("invalid signed-tail plan digest"));
    }
    Ok(vec![
        EPOCH.to_string(),
        ROOT.into(),
        "--verify".into(),
        format!("--epoch170-tail-plan={ALIAS}/plan.json"),
        format!("--epoch170-tail-plan-sha256={digest}"),
    ])
}

fn released(path: &Path, invocation: &str) -> io::Result<bool> {
    let named = match fs::symlink_metadata(path) {
        Ok(named) => named,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(false),
        Err(error) => return Err(error),
    };
    if !named.is_file()
        || named.uid() != 0
        || named.mode() & 0o7777 != 0o444
        || named.nlink() != 1
        || named.len() != 32
    {
        return Err(io::Error::other("invalid epoch 170 final-tail release"));
    }
    let fd = fs::File::open(path)?;
    let opened = fd.metadata()?;
    if (named.dev(), named.ino()) != (opened.dev(), opened.ino())
        || io::read_to_string(fd)? != invocation
    {
        return Err(io::Error::other("release belongs to another invocation"));
    }
    Ok(true)
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let args = match args.as_slice() {
        [flag, digest] if flag == "--check-namespace" => {
            node_args(digest)?;
            return held_indexes::fixture(Path::new(ROOT));
        }
        [digest] => node_args(digest)?,
        _ => return Err(io::Error::other("expected one signed-tail plan digest")),
    };
    let invocation = env::var("INVOCATION_ID").map_err(io::Error::other)?;
    let me = fs::metadata("/proc/self")?;
    if !invocation_id_is_valid(&invocation)
        || fs::read_to_string("/proc/self/cgroup")?.trim() != format!("0::/system.slice/{UNIT}")
        || (me.uid(), me.gid()) != (1001, 1003)
    {
        return Err(io::Error::other(
            "unexpected epoch 170 final-tail gate identity",
        ));
    }
    let _indexes = held_indexes::open(Path::new(ROOT))?;
    let permit = Path::new(ALIAS).join("barrier/allow");
    let deadline = Instant::now() + HOLD_TIMEOUT;
    eprintln!("epoch 170 signed final tail held for guard and capacity release: {invocation}");
    while Instant::now() < deadline {
        if released(&permit, &invocation)? {
            return Err(Command::new(format!("{ALIAS}/jetstreamer-node"))
                .args(args)
                .exec());
        }
        thread::sleep(Duration::from_millis(200));
    }
    Err(io::Error::other("epoch 170 signed final-tail gate expired"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_private_node_and_plan() {
        let digest = "a".repeat(64);
        let args = node_args(&digest).unwrap();
        assert_eq!(&args[..3], ["170", ROOT, "--verify"]);
        assert_eq!(args[3], format!("--epoch170-tail-plan={ALIAS}/plan.json"));
        assert_eq!(args[4], format!("--epoch170-tail-plan-sha256={digest}"));
        assert!(node_args(&"0".repeat(64)).is_err());
    }
}
