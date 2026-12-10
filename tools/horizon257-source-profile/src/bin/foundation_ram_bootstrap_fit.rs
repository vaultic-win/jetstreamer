//! Fit one of two pinned Foundation GCS inputs on private unswappable RAM mounts.
//! A positive result is valid only inside the controller lock for the subsequent transfer.
#[path = "../ram_bootstrap_receiver.rs"]
mod receiver;
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

const GIB: u64 = 1 << 30;
const OVERLAY: u64 = 64 << 20;
const BASE: &str = "/var/lib/jetstreamer";
const RAM: &str = "/run/foundation-checkpoint-ram";
const RECEIVER: &str = "/var/lib/jetstreamer/horizon229-98978468-successor-bootstrap-intake-v1/restore_bound_gcs_snapshot.py";
const RECEIVER_SHA: &str = "a6cd5b8d0cf1c0f21d8e9961c0fae024a73fa688d1dfd10054e43f4f5b419534";
struct Route {
    epoch: u64,
    boot: u64,
    mount_gib: u64,
    bytes: u64,
    source: &'static str,
    digest: &'static str,
}
const ROUTES: [Route; 2] = [
    Route {
        epoch: 230,
        boot: 99649822,
        mount_gib: 11,
        bytes: 10477755437,
        source: "horizon230-99657573-next-source-dec10-v1",
        digest: "0b240535b25b6d92b4470ac6d87b927137937ceec5396b91848c3bd793f8368f",
    },
    Route {
        epoch: 264,
        boot: 114114098,
        mount_gib: 15,
        bytes: 15478222408,
        source: "horizon264-114121424-next-source-dec10-v1",
        digest: "368e9c47a9be0ab10d97c5f27327352a1956bb65206614a6382bc8ce0062d373",
    },
];
fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn bound(path: &Path, sha: &str) -> Result<Vec<u8>> {
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file()
            && path.canonicalize()? == path
            && m.uid() == 0
            && m.mode() & 0o022 == 0
            && m.len() <= 32 << 20,
        "unexpected input {}",
        path.display()
    );
    let bytes = fs::read(path)?;
    ensure!(
        digest(&bytes) == sha,
        "receipt digest differs: {}",
        path.display()
    );
    Ok(bytes)
}
fn cmd(program: &str, args: &[&str]) -> Result<String> {
    let p = Command::new(program).args(args).output()?;
    ensure!(
        p.status.success(),
        "{} failed: {}",
        program,
        String::from_utf8_lossy(&p.stderr)
    );
    Ok(String::from_utf8(p.stdout)?.trim().into())
}
fn show(unit: &str, props: &str) -> Result<BTreeMap<String, String>> {
    cmd("/usr/bin/systemctl", &["show", unit, "-p", props])?
        .lines()
        .map(|l| {
            l.split_once('=')
                .map(|(k, v)| (k.to_owned(), v.to_owned()))
                .context("malformed systemd property")
        })
        .collect()
}
fn mask(value: &str) -> Result<BTreeSet<u32>> {
    let mut out = BTreeSet::new();
    for group in value.split([',', ' ']).filter(|s| !s.is_empty()) {
        let (low, high) = group.split_once('-').unwrap_or((group, group));
        let first = low.parse::<u32>()?;
        let last = high.parse::<u32>()?;
        ensure!(first <= last && last < 1024, "invalid CPU mask");
        out.extend(first..=last);
    }
    ensure!(!out.is_empty(), "empty CPU mask");
    Ok(out)
}
fn integer(v: &Value, key: &str) -> Result<u64> {
    v[key].as_u64().with_context(|| key.to_owned())
}
fn available(v: &Value, already_held: u64, new_ram: u64) -> Result<(u64, u64)> {
    let total = integer(v, "host_total_memory_bytes")?;
    let free = integer(v, "available_memory_bytes")?;
    let hard = integer(v, "required_hard_memory_bytes")?
        .checked_add(already_held)
        .context("hard memory overflow")?;
    // MemAvailable already excludes resident retained shmem. Charging the retained mount again
    // here is conservative and also covers every unused byte still writable under its hard cap.
    Ok((
        total
            .checked_sub(hard)
            .and_then(|x| x.checked_sub(new_ram))
            .context("hard RAM deficit")?,
        free.checked_sub(integer(v, "required_remaining_memory_bytes")?)
            .and_then(|x| x.checked_sub(already_held))
            .and_then(|x| x.checked_sub(new_ram))
            .context("live RAM deficit")?,
    ))
}
fn text<'a>(value: &'a Value, key: &str) -> Result<&'a str> {
    value[key].as_str().with_context(|| key.to_owned())
}

fn quote(route: &Route, path: &Path, sha: &str) -> Result<Value> {
    let roster: Value = serde_json::from_slice(&bound(path, sha)?)?;
    ensure!(
        path.file_name().is_some_and(|n| n == "roster.json")
            && path.parent().and_then(Path::parent) == Some(Path::new(BASE)),
        "unexpected native census"
    );
    let when = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let recorded = integer(&roster, "recorded_unix_seconds")?;
    ensure!(
        recorded <= when
            && when - recorded < 90
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["capacity"]["protected_226_suffix_state"] == "verified-closed",
        "stale or foreign native roster"
    );
    let src = Path::new(BASE)
        .join(route.source)
        .join("source-proposal.json");
    let packet: Value = serde_json::from_slice(&bound(&src, route.digest)?)?;
    let input = &packet["input_metadata"]["bootstrap"];
    ensure!(
        packet["epoch"] == route.epoch
            && packet["bootstrap_slot"] == route.boot
            && input["slot"] == route.boot
            && input["size"] == route.bytes
            && packet["raw_index_census_verified"] == true
            && packet["replay_admitted"] == false
            && packet["publication_authorized"] == false,
        "private source differs"
    );
    bound(Path::new(RECEIVER), RECEIVER_SHA)?;
    let cpus = mask("30-31,94-95")?;
    for c in [30, 31] {
        ensure!(
            mask(
                fs::read_to_string(format!(
                    "/sys/devices/system/cpu/cpu{c}/topology/thread_siblings_list"
                ))?
                .trim()
            )? == BTreeSet::from([c, c + 64]),
            "CPU sibling map changed"
        );
    }
    let owners = roster["owners"].as_object().context("native owners")?;
    let guards = roster["periodic_guards"]
        .as_object()
        .context("native guards")?;
    let mut expected = BTreeSet::new();
    let mut guard_names = BTreeSet::new();
    for (name, owner) in owners {
        let props = show(
            name,
            "ActiveState,MainPID,InvocationID,AllowedCPUs,MemoryMax,MemorySwapMax",
        )?;
        for k in [
            "ActiveState",
            "MainPID",
            "InvocationID",
            "AllowedCPUs",
            "MemoryMax",
        ] {
            ensure!(owner["systemd"][k] == props[k], "owner changed: {name} {k}");
        }
        ensure!(
            props["ActiveState"] == "active"
                && props["MainPID"] != "0"
                && cpus.is_disjoint(&mask(&props["AllowedCPUs"])?),
            "inactive or overlapping owner {name}"
        );
        expected.insert(name.clone());
    }
    ensure!(!guards.is_empty(), "missing guard roster");
    let mut max_floor = 0;
    for g in guards.values() {
        let unit = text(g, "unit")?;
        let timer = text(g, "timer")?;
        let props = show(timer, "ActiveState,InvocationID,Unit")?;
        ensure!(
            props["ActiveState"] == "active"
                && props["InvocationID"] == text(g, "timer_invocation_id")?
                && props["Unit"] == unit,
            "guard ownership changed"
        );
        ensure!(
            cpus.is_disjoint(&mask(&show(unit, "AllowedCPUs")?["AllowedCPUs"])?),
            "guard CPU overlap"
        );
        let plan = &g["plan"];
        let body: Value = serde_json::from_slice(&bound(
            Path::new(text(plan, "path")?),
            text(plan, "sha256")?,
        )?)?;
        ensure!(
            body["minimum_free_bytes"] == g["minimum_free_bytes"],
            "installed guard floor changed"
        );
        max_floor = max_floor.max(integer(g, "minimum_free_bytes")?);
        guard_names.insert(unit.to_owned());
    }
    let units = cmd(
        "/usr/bin/systemctl",
        &[
            "list-units",
            "--type=service",
            "--state=running,activating",
            "--no-legend",
            "--plain",
            "--no-pager",
        ],
    )?;
    let mut extras = BTreeMap::new();
    let mut seen = BTreeSet::new();
    for name in units
        .lines()
        .filter_map(|l| l.split_whitespace().next())
        .filter(|n| {
            [
                "horizon-",
                "foundation-",
                "qa-",
                "jetstreamer-",
                "archive-",
                "epoch",
                "checkpoint-",
                "gent-foundation",
            ]
            .iter()
            .any(|prefix| n.starts_with(prefix))
        })
    {
        if guard_names.contains(name) {
            continue;
        }
        if expected.contains(name) {
            seen.insert(name.to_owned());
            continue;
        }
        // A bounded offline 229 compiler can coexist if its live cap and CPU mask are explicit.
        ensure!(
            name.starts_with("qa-foundation-229-98979572-")
                && (name.contains("cargo") || name.contains("compiler") || name.contains("build")),
            "unaccounted campaign service {name}"
        );
        let p = show(
            name,
            "ActiveState,MainPID,InvocationID,AllowedCPUs,MemoryMax,MemorySwapMax",
        )?;
        ensure!(
            p["ActiveState"] == "active"
                && p["MainPID"] != "0"
                && p["MemorySwapMax"] == "0"
                && !p["InvocationID"].is_empty()
                && cpus.is_disjoint(&mask(&p["AllowedCPUs"])?),
            "compiler owner changed"
        );
        let cap = p["MemoryMax"].parse::<u64>()?;
        ensure!(cap > 0, "unbounded supplemental owner");
        extras.insert(name.to_owned(), json!({"owner":p,"hard_bytes":cap}));
    }
    ensure!(seen == expected, "roster changed during observation");
    let mut held = extras.values().try_fold(0_u64, |a, e| {
        a.checked_add(integer(e, "hard_bytes")?)
            .context("supplement overflow")
    })?;
    let mut mounts = Vec::new();
    for other in ROUTES.iter() {
        let base = Path::new(RAM).join(other.epoch.to_string());
        if !base.exists() {
            continue;
        }
        ensure!(
            other.epoch != route.epoch,
            "same epoch already has intake state"
        );
        let proof_path = base.join("custody.json");
        let proof_meta = fs::symlink_metadata(&proof_path)?;
        ensure!(
            proof_meta.uid() == 0
                && proof_meta.mode() & 0o222 == 0
                && proof_meta.is_file()
                && proof_path.canonicalize()? == proof_path,
            "unsafe retained receipt"
        );
        let proof: Value = serde_json::from_slice(&fs::read(&proof_path)?)?;
        let mount = base.join("payload");
        let opts = cmd(
            "/usr/bin/findmnt",
            &[
                "--mountpoint",
                mount.to_str().unwrap(),
                "-n",
                "-o",
                "FSTYPE,OPTIONS",
            ],
        )?;
        ensure!(
            proof["source_sha256"] == other.digest
                && proof["sha256"].as_str().is_some_and(|s| s.len() == 64)
                && opts.starts_with("tmpfs ")
                && opts.split([',', ' ']).any(|p| p == "noswap")
                && fs::metadata(&mount)?.dev() == integer(&proof, "device")?,
            "existing RAM custody is unaccounted"
        );
        let allocation = other.mount_gib * GIB;
        let size = cmd(
            "/usr/bin/findmnt",
            &[
                "--mountpoint",
                mount.to_str().unwrap(),
                "-b",
                "-n",
                "-o",
                "SIZE",
            ],
        )?
        .parse::<u64>()?;
        let held_file = Path::new(text(&proof, "path")?);
        let f = fs::symlink_metadata(held_file)?;
        ensure!(
            size == allocation
                && held_file.parent() == Some(mount.as_path())
                && held_file.canonicalize()? == held_file
                && f.is_file()
                && f.uid() == 0
                && f.mode() & 0o222 == 0
                && f.dev() == integer(&proof, "device")?
                && f.ino() == integer(&proof, "inode")?
                && f.len() == other.bytes,
            "RAM-held file or mount cap changed"
        );
        held = held
            .checked_add(allocation)
            .context("held memory overflow")?;
        mounts.push(json!({"epoch":other.epoch,"mount":mount,"hard_bytes":allocation}));
    }
    let cap = &roster["capacity"];
    let free = integer(cap, "available_disk_bytes")?;
    ensure!(
        integer(cap, "guard_floor_bytes")? == max_floor && free > max_floor,
        "installed ext4 guard floor already reached"
    );
    let mount = route.mount_gib * GIB;
    let candidate = mount + 4 * GIB + OVERLAY;
    let (hard, live) = available(cap, held, candidate)?;
    Ok(
        json!({"schema":"foundation-private-ram-snapshot-intake-fit-v1","epoch":route.epoch,"source_sha256":route.digest,"source_path":src,"input":input,"native_census":{"path":path,"sha256":sha},"sampled_unix":when,"native_ext4_full_growth_fits":cap["fits"],"native_ext4_full_growth_shortfall_bytes":cap["disk_shortfall_bytes"],"candidate_ext4_payload_or_workspace_bytes":0,"ext4_free_bytes":free,"maximum_installed_guard_floor_bytes":max_floor,"cpu_ids":[30,31],"reserved_siblings":[94,95],"tmpfs_payload_max_bytes":mount,"tmpfs_auth_upper_max_bytes":OVERLAY,"working_ram_bytes":4*GIB,"total_receiver_ram_bytes":candidate,"remaining_hard_ram_bytes":hard,"remaining_live_ram_bytes":live,"other_held_capacity_bytes":held,"other_ram_custodies":mounts,"additional_owners":extras,"owners":expected,"guards":guard_names,"candidate_unit":format!("foundation-{}-{}-ram-snapshot-intake-v1.service",route.epoch,route.boot),"receiver":RECEIVER,"receiver_sha256":RECEIVER_SHA,"read_only_home":true,"durable_payload":false,"transfers_admitted":1,"replay_authorized":false}),
    )
}
fn main() -> Result<()> {
    let a = std::env::args().skip(1).collect::<Vec<_>>();
    if let [mode, epoch] = a.as_slice() {
        let n = epoch.parse::<u64>()?;
        let route = ROUTES
            .iter()
            .find(|r| r.epoch == n)
            .context("unsupported epoch")?;
        return match mode.as_str() {
            "receive" => receiver::receive(route),
            "seal" => receiver::seal(route),
            _ => bail!("unknown receiver mode"),
        };
    }
    if a.len() != 3 {
        bail!("usage: foundation_ram_bootstrap_fit EPOCH NATIVE_ROSTER SHA256")
    };
    let epoch = a[0].parse::<u64>()?;
    let r = ROUTES
        .iter()
        .find(|r| r.epoch == epoch)
        .context("unsupported epoch")?;
    println!(
        "{}",
        serde_json::to_string_pretty(&quote(r, &PathBuf::from(&a[1]), &a[2])?)?
    );
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn charges_payload_overlay_and_retained_storage_on_both_ram_tests() {
        let c = json!({"host_total_memory_bytes":100,"required_hard_memory_bytes":10,"available_memory_bytes":80,"required_remaining_memory_bytes":10});
        assert_eq!(available(&c, 12, 15).unwrap(), (63, 43));
        assert!(available(&c, 12, 59).is_err());
    }
    #[test]
    fn physical_cpu_masks_reject_reverse_ranges() {
        assert_eq!(
            mask("30-31,94-95").unwrap(),
            BTreeSet::from([30, 31, 94, 95])
        );
        assert!(mask("31-30").is_err());
        assert!(mask("").is_err());
    }
}
