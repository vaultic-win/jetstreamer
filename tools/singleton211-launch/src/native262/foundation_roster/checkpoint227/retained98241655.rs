//! Bind the retained epoch 227 continuation to the verified overlap and namespace.
use super::*;

const FIXTURE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-startup-fixture-v1";
const NAMESPACE: &str =
    "/var/lib/jetstreamer/horizon227-98241655-retained-namespace-v2/verified-drain.json";
const NAMESPACE_SHA: &str = "910d2ed6e53703473baa7a1988c3819fbb0c8d81b9280a9d7bdc25256a246dad";
const SOURCE_SHA: &str = "a579b44f633ed6b505e6f8038f30e3036c2e2f4e408673a243ace444f26229bf";
const POH_SHA: &str = "9defe9e054cab83ea6f11f8d50c6a7ffa348b6465481feaf1b81ddf37249a3eb";
const PREDECESSOR_LAUNCH_SHA: &str =
    "509e4a7af01b0b207b71a5a4057e99da49ce2e4c0c3165520e3c07a31acacd79";
const VERIFIER: &str = "qa-foundation-227-98233224-private-verification-v1.service";

fn check_namespace(profile: &Value, capability: &Value) -> Result<()> {
    let namespace = binding(&profile["namespace_preflight"])?;
    ensure!(
        namespace.path == Path::new(NAMESPACE) && namespace.sha256 == NAMESPACE_SHA,
        "epoch 227 successor namespace receipt identity changed"
    );
    let drain = namespace.sealed()?;
    let report = &drain["preflight"];
    let mounts = report["mounts"]
        .as_array()
        .context("native namespace mounts")?;
    let roles = mounts
        .iter()
        .map(|row| text(row, "role"))
        .collect::<Result<Vec<_>>>()?;
    let (_, first, _) = RETAINED_98241655.checkpoint_start();
    ensure!(
        drain["schema"] == "foundation-epoch227-98241655-retained-namespace-drain-v1"
            && drain["publication_authorized"] == false
            && drain["replay_admitted"] == false
            && !text(&drain, "pid1_success_cursor")?.is_empty()
            && report["invocation_id"] == drain["invocation_id"]
            && report["capability"] == *capability
            && report["node"] == profile["node"]
            && report["worker"] == profile["worker"]
            && report["first_slot"] == first
            && report["last_slot"] == RETAINED_98241655.last
            && report["archive_written"] == false
            && report["worker_started"] == false
            && report["scratch_tmpfs_noswap"] == true
            && roles
                == [
                    "genesis",
                    "bootstrap",
                    "checkpoint_names",
                    "index",
                    "index",
                    "index",
                    "predecessor_manifest"
                ],
        "epoch 227 successor namespace did not qualify its exact seven read-only mounts"
    );
    let bindings = mounts
        .iter()
        .map(|mount| {
            let input = &mount["identity"];
            Ok(json!({
                "source":text(mount, "source")?,
                "target":text(mount, "destination")?,
                "stamp":[num(input, "device")?, num(input, "inode")?, num(input, "bytes")?,
                    num(input, "ctime_ns")?, num(input, "mtime_ns")?],
            }))
        })
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        profile["inputs"] == json!(bindings),
        "epoch 227 successor mount bindings changed"
    );
    Ok(())
}

pub(super) fn check_profile(
    profile: &Value,
    capability: &Value,
    fixture: &Value,
    launch: &Bound,
) -> Result<Bound> {
    let route = &RETAINED_98241655;
    let predecessor = &RETAINED_98233224;
    let source_ref = binding(&profile["source"])?;
    ensure!(
        source_ref.sha256 == SOURCE_SHA,
        "epoch 227 successor source receipt changed"
    );
    let source = source_ref.sealed()?;
    let manifest_ref = binding(&profile["predecessor_manifest"])?;
    let manifest = manifest_ref.sealed()?;
    let proof = binding(&profile["predecessor_verification"])?;
    let strict_ref = binding(&profile["predecessor_strict_overlap"])?;
    let strict = strict_ref.sealed()?;
    let (bootstrap, first, archive_start) = route.checkpoint_start();
    let argv = profile["argv"]
        .as_array()
        .context("epoch 227 successor argv")?;
    ensure!(
        launch.path == Path::new(predecessor.state).join("launch.json")
            && launch.sha256 == PREDECESSOR_LAUNCH_SHA
            && profile["bootstrap"] == source["bootstrap"]
            && profile["bootstrap_slot"] == bootstrap
            && profile["first_replay_slot"] == first
            && profile["first_archive_slot"] == archive_start
            && profile["archive_output_cap_bytes"] == 10_u64 << 30
            && source["positions"] == 24_300
            && source["terminal_slot"] == route.last
            && source["checkpoint_names_sha256"] == profile["checkpoint_names"]["sha256"]
            && source["predecessor_manifest"]["sha256"] == manifest_ref.sha256
            && source["predecessor_poh"] == json!(proof)
            && source["predecessor_overlap"] == json!(strict_ref)
            && manifest["epoch"] == 227
            && manifest["output_slot_start"] == archive_start
            && manifest["output_slot_count"] == predecessor.last - archive_start + 1
            && manifest["bootstrap"]["slot"] == bootstrap
            && manifest["terminal"]["slot"] == predecessor.last
            && manifest["terminal"] == capability["overlap_checkpoint"]
            && capability["worker_path"] == profile["worker"]["path"]
            && capability["worker_started"] == false
            && capability["publication_authorized"] == false
            && argv.first() == Some(&profile["node"]["path"])
            && capability["argv"] == json!(&argv[1..])
            && binding(&profile["guard"])?.path == Path::new(route.guard_binary),
        "epoch 227 successor profile or overlap Bank changed"
    );
    let accepted = launch.sealed()?;
    let verified =
        check_predecessor_verification(predecessor, &proof, launch, &accepted, POH_SHA, 14_800)?;
    ensure!(
        verified["full_poh_verified"] == true
            && verified["manifest"]["sha256"] == manifest_ref.sha256
            && strict["strict_overlap_accepted"] == true
            && strict["successor_verification"] == json!(proof)
            && strict["successor_archive"]["path"] == verified["archive"]["path"]
            && strict["successor_archive"]["sha256"] == verified["archive"]["sha256"]
            && strict["successor_invocation"] == accepted["invocation_id"]
            && strict["publication_authorized"] == false,
        "epoch 227 successor predecessor PoH or strict overlap changed"
    );
    retained98233224::check_bootstrap(&source["bootstrap"])?;
    check_namespace(profile, capability)?;
    retained98233224::check_startup_fixture(profile, fixture, route, Path::new(FIXTURE))?;
    Ok(proof)
}

pub(in super::super) fn require_predecessor(n: &mut Native, inputs: &Value) -> Result<()> {
    let proof = binding(&inputs["predecessor_full_poh"])?;
    ensure!(
        proof.sha256 == POH_SHA,
        "epoch 227 successor PoH predecessor changed"
    );
    require_predecessor_drained(n, &RETAINED_98233224, VERIFIER, &proof.sealed()?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_successor_prices_the_full_span_on_disjoint_cores() {
        let route = &RETAINED_98241655;
        assert_eq!(
            route.checkpoint_start(),
            (98_217_355, 98_217_356, 98_217_356)
        );
        assert_eq!(route.last - route.checkpoint_start().2 + 1, 24_300);
        assert_eq!(route.disk(), (10 << 30) + (96 << 20));
        assert!(route.uses_live_floor());
        let selected = units::parse_cpu_list(route.producer_cpus()).unwrap();
        let exclusive = units::parse_cpu_list(route.cpu_group().1).unwrap();
        assert_eq!(selected.len(), 8);
        assert!(
            selected
                .iter()
                .all(|core| exclusive.contains(core) && exclusive.contains(&(core + 64)))
        );
        assert!(
            exclusive.is_disjoint(&units::parse_cpu_list("18-21,40-45,82-85,104-109").unwrap())
        );
    }
}
