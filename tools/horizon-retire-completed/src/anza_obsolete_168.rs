//! Retire the obsolete original epoch 168 partial after full R2 publication.
use super::*;

#[path = "anza_obsolete_168_trace.rs"]
mod trace;

const PARTIAL: &str = concat!(
    "/home/sol/.jetstreamer-private/epoch168-standard-lane-20261109-v1/private/",
    "destination-38f108e9d00d485f8ed68d9e7caaeb0a1570f35891271acc1ddc6e75b942e5ad/",
    "work/root-cohort-168-168/run-14201-1794247152158421923/archives/epoch-168.jet"
);
const RUN: &str = "run-14201-1794247152158421923";
const OLD: &str =
    "/var/lib/jetstreamer/standard168-scratch-retirement-20261110-backfill-v1/completion.json";
const PUBLICATION: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch168-exact-publication-v1";
const INVENTORY: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch145-publication-20261121-v1/uploader-tools/jetstreamer-r2";
const INVENTORY_SHA: &str = "eb448ede557144f04446dbe00a2d2ec7ad88c934a7a227797d0569a15307a904";
const R2_SHA: &str = "ac3cf4babbb8e49559411d4a8db83b7b992da8cbc148e70aef57bfb35ba8634c";
const ARCHIVE_SHA: &str = "311d78ee8e4ae91ed2e868e1b9de98f5edd6433b45796b2744374fbf47dfc994";
const HISTORICAL: [(&str, &str, &str); 2] = [
    (
        "horizon-qualify-168-full-metered-cold-v2-20261122.service",
        "d929652cba0e459cafc75edd05356c83",
        "3fd6ae2de5d9853d0282f795332bf5178722204636af3fdba9d588170af64bb4",
    ),
    (
        "horizon-qualify-168-full-metered-cold-v3-20261123.service",
        "032cb7da1929485994cf18b384c93459",
        "2f36fc01709e10c7915d58e490089d64d21364a568cb016359707fa3eb9a6a4d",
    ),
];

pub(super) fn is_target(t: &Target) -> bool {
    if trace::is_target(t) {
        return true;
    }
    let s = &t.identity;
    t.epoch == 168
        && t.path == Path::new(PARTIAL)
        && (s.dev, s.ino, s.len, s.blocks) == (64512, 104136907, 38965576349, 76104760)
        && (s.mode, s.uid, s.gid, s.nlink) == (0o100600, 1001, 1003, 1)
        && (s.mtime, s.mtime_ns, s.ctime, s.ctime_ns)
            == (1794325165, 40484823, 1794325165, 40484823)
        && t.external_bootstrap_review.is_none()
}

pub(super) fn operation_lock() -> Result<File> {
    let path = Path::new("/run/horizon-epoch171-to136-g1.operation.lock");
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && (m.dev(), m.ino(), m.uid(), m.mode(), m.nlink()) == (26, 3453440, 0, 0o100600, 1),
        "different shared operation lock"
    );
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "operation lock busy"
    );
    Ok(f)
}

fn proved(path: PathBuf, sha256: &str) -> Result<Value> {
    let m = exact(&path)?;
    ensure!(
        m.uid() == 0 && m.mode() & 0o222 == 0,
        "unsealed epoch 168 evidence"
    );
    Ok(serde_json::from_slice(&bound(
        &Bound {
            path,
            sha256: sha256.into(),
        },
        LIMIT,
    )?)?)
}

pub(super) fn check_owners(t: &Target) -> Result<()> {
    if trace::is_target(t) {
        return trace::check_owners();
    }
    let old = proved(
        PathBuf::from(OLD),
        "e3544bbcdfca22fc36f26df9d57ebfe46c1bc8ccab0b7e6b0e8a354b21e5e7e7",
    )?;
    let terminal = old["final_gates"]["terminal"]
        .as_object()
        .context("missing original owners")?;
    ensure!(
        old["scratch_empty"] == true
            && old["partial_archive_and_all_inputs_preserved"] == true
            && terminal["horizon-qualify-168-standard-20261109-v1.service"]["ActiveState"]
                == "inactive",
        "different original 168 closure"
    );
    let units: Vec<_> = terminal
        .keys()
        .cloned()
        .chain(HISTORICAL.map(|(unit, _, _)| unit.to_owned()))
        .collect();
    inactive(&units)?;
    for (unit, invocation, fragment_sha) in HISTORICAL {
        let m = Command::new("/usr/bin/systemctl")
            .args([
                "show",
                unit,
                "-p",
                "InvocationID,ActiveState,ControlGroup,TriggeredBy,Triggers",
            ])
            .output()?;
        let props = String::from_utf8(m.stdout)?;
        ensure!(
            m.status.success()
                && m.stderr.is_empty()
                && [
                    "ActiveState=failed",
                    "ControlGroup=",
                    "TriggeredBy=",
                    "Triggers=",
                    &format!("InvocationID={invocation}")
                ]
                .iter()
                .all(|v| props.lines().any(|line| line == *v)),
            "different retained failed 168 fragment {unit}"
        );
        let fragment = Path::new("/run/systemd/transient").join(unit);
        ensure!(
            digest(&fragment)? == fragment_sha,
            "changed failed 168 fragment"
        );
    }

    let names = HISTORICAL.map(|(unit, _, _)| unit);
    check_staged(&[RUN], &names)
}

fn check_staged(patterns: &[&str], allowed: &[&str]) -> Result<()> {
    let roots = [
        "/etc/systemd/system",
        "/run/systemd/system",
        "/run/systemd/transient",
        "/run/systemd/generator",
        "/run/systemd/generator.early",
        "/run/systemd/generator.late",
        "/usr/lib/systemd/system",
        "/usr/local/lib/systemd/system",
        "/home/sol/.config/systemd/user",
        "/etc/crontab",
        "/etc/cron.d",
        "/var/spool/cron",
    ];
    let mut command = Command::new("/usr/bin/rg");
    command.args([
        "--hidden",
        "--no-ignore",
        "--files-with-matches",
        "--fixed-strings",
    ]);
    for pattern in patterns {
        command.args(["-e", *pattern]);
    }
    command.arg("--");
    for root in roots {
        if Path::new(root).try_exists()? {
            command.arg(root);
        }
    }
    let scan = command.output()?;
    ensure!(
        matches!(scan.status.code(), Some(0 | 1)) && scan.stderr.is_empty(),
        "staged 168 scan failed: {}",
        String::from_utf8_lossy(&scan.stderr)
    );
    for reference in String::from_utf8(scan.stdout)?.lines() {
        ensure!(
            allowed.iter().any(|unit| {
                Path::new(reference) == Path::new("/run/systemd/transient").join(unit)
            }),
            "unreviewed staged 168 owner {reference}"
        );
    }
    Ok(())
}

pub(super) fn verify_delivery_and_scope(p: &Plan, lock: &File) -> Result<()> {
    let m = lock.metadata()?;
    ensure!(
        (m.dev(), m.ino(), m.uid(), m.gid(), m.mode()) == (64512, 101135013, 1001, 1003, 0o100600),
        "different local mutation lock"
    );
    ensure!(
        p.targets.len() == 1
            && is_target(&p.targets[0])
            && p.proofs.len() == 1
            && p.proofs[0].epoch == 168
            && p.inventory_binary.path == Path::new(INVENTORY)
            && p.inventory_binary.sha256 == INVENTORY_SHA,
        "foreign obsolete 168 plan"
    );
    let base = Path::new(PUBLICATION);
    let receipt_path = base.join("publication-receipts/epoch-168.r2.json");
    ensure!(
        p.proofs[0].receipt.path == receipt_path && p.proofs[0].receipt.sha256 == R2_SHA,
        "different canonical R2 proof"
    );
    let origin = exact(&receipt_path)?;
    ensure!(
        origin.uid() == 0 && origin.mode() & 0o777 == 0o600,
        "unexpected native receipt owner or mode"
    );
    let receipt: Value = serde_json::from_slice(&bound(&p.proofs[0].receipt, LIMIT)?)?;
    let local = proved(
        base.join("PRIVATE_VERIFIED_PAIR.json"),
        "d66e2c6b8396600f08e25f58963939ebd4560697febf2d83a5c5b150312249d8",
    )?;
    ensure!(
        local["archive_sha256"] == ARCHIVE_SHA
            && receipt["archive_sha256"] == ARCHIVE_SHA
            && receipt["archive_length"] == 121787223572_u64
            && receipt["remote_sha256_readback"] == true
            && local["source_archive"]
                .as_str()
                .is_some_and(|source| Path::new(source) != p.targets[0].path),
        "obsolete body is not superseded by the independently verified archive"
    );
    for b in [
        &local["full"],
        &local["plugin"],
        &local["validated_private_playback"],
        &receipt["current_reader_playback"],
    ] {
        let pin: Bound = serde_json::from_value(b.clone())?;
        bound(&pin, LIMIT)?;
    }
    if trace::is_target(&p.targets[0]) {
        trace::check_plan(p)?;
        trace::compare_rosters()?;
        return trace::check_owners();
    }
    let old = proved(
        PathBuf::from(OLD),
        "e3544bbcdfca22fc36f26df9d57ebfe46c1bc8ccab0b7e6b0e8a354b21e5e7e7",
    )?;
    ensure!(
        old["basis"]["preserved"]["files"]["archives/epoch-168.jet"]["identity"]
            == json!([
                64512,
                104136907,
                1001,
                1003,
                33152,
                1,
                38965576349_u64,
                1794325165,
                40484823,
                1794325165,
                40484823
            ]),
        "old archive identity differs from original stop receipt"
    );
    check_owners(&p.targets[0])
}
