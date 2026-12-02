//! Verify the 262–263 archive seam after the exact 263 cohort closes.
use super::*;
use std::os::unix::fs::DirBuilderExt;

pub(super) const EVENT: &str = "--boundary263-event";
const UNIT: &str = "epoch263-adjacent-boundary-v1.service";
const ROOT: &str = "/var/lib/jetstreamer/horizon262-263-adjacent-boundary-v1";
const PRIOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-adjacent-boundary-current-v2/boundary-261-262.json",
    "2d09d95e09c6248ef59a4b3c21d06ec7d218f8f9bb6438643ac82cabad64c62c",
);
const VERIFIER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-current-boundary-tools-v1/archive_boundaries",
    "2bf5e1c772d42fe6843edc04f57feb738da794ed7e571e5e4598a14d90917f05",
);
const TERMINAL_SLOT: u64 = 113_615_999;
const TERMINAL_HASH: &str = "59Fk66DGnK3Ev56575gmCrcxoSyjgi8ZqT6qv17bU9as";

fn first_block(output: &[u8]) -> Result<u64> {
    let prefix = format!(
        "BOUNDARY RESULT: OK: epoch 262 terminal slot {TERMINAL_SLOT} ({TERMINAL_HASH}) anchors epoch 263 at slot {}; first block slot ",
        TERMINAL_SLOT + 1,
    );
    let slot = std::str::from_utf8(output)?
        .strip_prefix(&prefix)
        .and_then(|line| line.strip_suffix(" names the same canonical parent.\n"))
        .context("archive edge tool did not confirm the expected 262–263 anchor")?
        .parse::<u64>()?;
    ensure!(
        (TERMINAL_SLOT + 1..=114_047_999).contains(&slot),
        "first block falls outside epoch 263"
    );
    Ok(slot)
}

fn closed(n: &mut Native) -> Result<(Bound, Value, Bound, Value)> {
    let right = cohort_drain::SCOPES[1].closed(n, None)?;
    let left = delivery262::closed(n)?.context("missing epoch 262 closed cohort")?;
    let left_terminal = left.sealed()?["terminal"].clone();
    let right_terminal = right.sealed()?["terminal"].clone();
    Ok((left, left_terminal, right, right_terminal))
}

pub(super) fn run() -> Result<()> {
    let invocation = std::env::var("INVOCATION_ID").context("epoch 263 boundary invocation")?;
    ensure!(
        unsafe { libc::geteuid() } == 0
            && hex(&invocation, 32)
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{UNIT}"),
        "epoch 263 boundary event must run in its systemd scope"
    );
    let scope = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    let cpu = units::parse_cpu_list(&fs::read_to_string(scope.join("cpuset.cpus.effective"))?)?;
    ensure!(
        cpu == BTreeSet::from([32]),
        "epoch 263 boundary CPU binding"
    );

    let root = Path::new(ROOT).join(&invocation);
    trusted_parents(&root)?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    let mut native = Native {
        root: root.clone(),
        counter: 0,
        deadline: None,
    };
    let (left, left_terminal, right, right_terminal) = closed(&mut native)?;
    let prior = Bound::new(PRIOR.0, PRIOR.1);
    let prior_receipt = prior.json()?;
    let predecessor = &prior_receipt["archives"][1];
    ensure!(
        prior_receipt["verified"] == true
            && predecessor["epoch"] == 262
            && predecessor["archive"] == left_terminal["archive"]["path"]
            && predecessor["sha256"] == left_terminal["archive"]["sha256"]
            && predecessor["sidecar_sha256"] == left_terminal["sidecar"]["sha256"]
            && predecessor["length"] == left_terminal["archive"]["identity"]["length"],
        "epoch 262 custody differs from the verified 261–262 seam"
    );
    for owner in listed_owners(&mut native)? {
        let placement = native.show_fields(&owner, "AllowedCPUs,ControlPID,MainPID")?;
        if placement["MainPID"] == "0" && placement["ControlPID"] == "0" {
            continue;
        }
        require_disjoint_cpus(263, &cpu, &owner, &placement)?;
    }

    let verifier = Bound::new(VERIFIER.0, VERIFIER.1);
    verifier.artifact()?;
    let output = native.run(
        VERIFIER.0,
        &[
            "--verify-pair",
            text(&left_terminal["archive"], "path")?,
            text(&right_terminal["archive"], "path")?,
        ],
    )?;
    let first = first_block(&output)?;
    verifier.artifact()?;
    ensure!(
        closed(&mut native)?
            == (
                left.clone(),
                left_terminal.clone(),
                right.clone(),
                right_terminal.clone()
            ),
        "archive custody changed while checking the 262–263 seam"
    );
    let log = save(&root, "boundary-262-263.log", &output)?;
    let receipt = save_json(
        &root,
        "boundary-262-263.json",
        &json!({
            "schema": "foundation-epoch262-263-adjacent-boundary-v1",
            "verified": true,
            "invocation_id": invocation,
            "left_closure": left,
            "right_closure": right,
            "archives": [left_terminal, right_terminal],
            "prior_boundary": prior,
            "verifier": verifier,
            "output": log,
            "expected_terminal_slot": TERMINAL_SLOT,
            "expected_terminal_blockhash": TERMINAL_HASH,
            "first_block_slot": first,
            "local_retirement_authorized": false,
            "publication_authorized": false,
            "r2_mutations": false,
        }),
    )?;
    println!("{}", serde_json::to_string(&receipt)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn archive_edge_output_must_match_the_pinned_terminal() {
        let valid = format!(
            "BOUNDARY RESULT: OK: epoch 262 terminal slot 113615999 ({TERMINAL_HASH}) anchors epoch 263 at slot 113616000; first block slot 113616001 names the same canonical parent.\n"
        );
        assert_eq!(first_block(valid.as_bytes()).unwrap(), 113_616_001);
        for bad in [
            valid.replace(TERMINAL_HASH, "different"),
            valid.replace("113616001", "113615999"),
            valid.replace("epoch 263 at slot 113616000", "epoch 263 at slot 113616001"),
        ] {
            assert!(first_block(bad.as_bytes()).is_err());
        }
    }
}
