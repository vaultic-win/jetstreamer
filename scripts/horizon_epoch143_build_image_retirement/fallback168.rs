//! The epoch 168 status compiler upper was also a lower for the completed epoch 167 status build.
use super::*;

const BUILD: &str = "/home/sol/.jetstreamer-private/epoch168-ready-fallback-20261128.20K7tbyo";
const ALLOCATED: u64 = 4_194_312 * 512;
const INITIAL_UNIT: &str = "horizon-168-ready-status-qualifier-20261128-v1.service";
const LAST_UNIT: &str = "horizon-167-ready-status-qualification-1795981844641403605.service";
const COMPLETE: &str = "7ad2d189f7e94e70a38c781354912448";

fn image_identity(m: &Metadata) -> Result<()> {
    ensure!(
        m.is_file()
            && (m.dev(), m.ino(), m.len(), m.blocks() * 512)
                == (64512, 120276506, 2 << 30, ALLOCATED)
            && (m.uid(), m.gid(), m.nlink(), m.mode() & 0o777) == (0, 0, 1, 0o600)
            && (m.ctime(), m.ctime_nsec()) == (1795876621, 608944224)
            && (m.mtime(), m.mtime_nsec()) == (1795876621, 608944224),
        "changed epoch 168 fallback compiler"
    );
    Ok(())
}

fn sealed_status(epoch: u64, seal_sha: &str, names: &[&str]) -> Result<Value> {
    let deployment = Path::new("/var/lib/jetstreamer/horizon_runtime_data").join(format!(
        "epoch{epoch}-exact-publication-v1/fallback-ready-tools-v1"
    ));
    let seal: Value = serde_json::from_slice(&verify(
        &deployment.join("deployment-seal-receipt.json"),
        seal_sha,
    )?)?;
    let members = seal["members"]
        .as_array()
        .context("missing sealed status members")?;
    ensure!(
        seal["destination"].as_str() == deployment.to_str() && members.len() == names.len(),
        "different fallback status deployment"
    );
    let mut kept = BTreeSet::new();
    for member in members {
        let name = member["name"]
            .as_str()
            .context("missing status member name")?;
        ensure!(
            names.contains(&name) && kept.insert(name),
            "different or repeated status member"
        );
        let sha = member["sha256"]
            .as_str()
            .context("missing status member hash")?;
        ensure!(
            verify(&deployment.join(name), sha)?.len() as u64 == member["bytes"],
            "status member changed size"
        );
    }
    Ok(json!({"deployment": deployment, "sha256": seal_sha}))
}

fn terminal(unit: &str, iid: &str) -> Result<Value> {
    let events = command(
        "/usr/bin/journalctl",
        &[
            "-q",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={iid}"),
            &format!("MESSAGE_ID={COMPLETE}"),
        ],
    )?;
    let mut rows = events.lines();
    let event: Value = serde_json::from_str(rows.next().context("missing compiler success")?)?;
    ensure!(
        rows.next().is_none()
            && event["UNIT"] == unit
            && event["INVOCATION_ID"] == iid
            && event["MESSAGE_ID"] == COMPLETE,
        "different compiler terminal"
    );
    Ok(json!({"systemd": drained(unit, "inactive")?, "cursor": event["__CURSOR"]}))
}

pub(super) fn run(apply: bool) -> Result<()> {
    let state = Path::new(STATE);
    let m = state.symlink_metadata()?;
    ensure!(
        m.is_dir() && (m.uid(), m.mode() & 0o777) == (0, 0o700),
        "foreign state"
    );
    let _operation = lock(
        Path::new("/run/horizon-epoch171-to136-g1.operation.lock"),
        26,
        3453440,
        0,
    )?;
    let _mutation = lock(
        &Path::new(HOME).join("r2-receipts/local-mutation.lock"),
        64512,
        101135013,
        1001,
    )?;
    let _compiler = lock(
        Path::new("/run/lock/horizon-epoch140-suffix-compiler.lock"),
        29,
        1048,
        0,
    )?;
    let directory = Path::new(BUILD);
    let parent = open(directory, false)?;
    let dir = parent.metadata()?;
    ensure!(
        dir.is_dir()
            && (dir.dev(), dir.ino(), dir.uid(), dir.mode() & 0o777)
                == (64512, 120260270, 1001, 0o700),
        "foreign status compiler directory"
    );
    let image = directory.join("compiler.ext4");
    image_identity(&image.symlink_metadata()?)?;
    let closure = json!({
        "status168": sealed_status(168,"65c15606b63c2a3c12e40630eb260b41b6f5289e3e991f696d5cd6bd88929080",
            &["jetstreamer-r2","QUALIFICATION.json"])?,
        "status167": sealed_status(167,"3289519d83d90c02a283776b063f3446caaacfee6ee961fd2eb65086ae86e125",
            &["jetstreamer-r2","QUALIFICATION.json","BUILD.json"])?,
        "build_terminal": terminal(INITIAL_UNIT,"a86c6d40ddb742dd94fee9f4ebfea8d2")?,
        "last_consumer_terminal": terminal(LAST_UNIT,"f1ccd1d9bdd34a2e90bad0b40d5624b3")?,
        "earlier_consumers": [
            drained("horizon-167-ready-status-qualification-1795979226454382797.service","failed")?,
            drained("horizon-167-ready-status-qualification-1795979317461127364.service","failed")?,
        ]
    });
    no_loop_alias(&[&image])?;
    let check = json!({
        "path": image, "device": 64512, "inode": 120276506, "allocated": ALLOCATED, "closure": closure,
        "mount_namespaces": no_private_bind(directory)?,
        "references": census_with_fragment(directory, &image, "", None)?,
    });
    prefix162::detach_checked(
        apply,
        state,
        &parent,
        &image,
        c"compiler.ext4",
        "epoch168-fallback",
        check,
        image_identity,
    )?;
    if !apply {
        println!("Epoch 168 fallback compiler check passed");
    }
    Ok(())
}
