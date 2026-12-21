//! Original R2 delivery records for the two imported neighbors of the
//! 259-only replay. These documents are usable solely as boundary witnesses.
//! No config, mutable pathname or saved inventory can extend the trust set.
use super::*;
use std::collections::BTreeMap;

const BACKEND: &str = "historical-runtime/v1_0_8/worker/src/poh_backend.rs";
const EXAMPLE: &str = "jetstreamer-horizon/examples/compare_first_bucket.rs";
const EXAMPLE_BLOB: &str = "c609fd27b80d3a2b5a7e70a9f30d211642dd2b9f";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Peer {
    completion: Bound,
    local: Bound,
    observation: Observation,
    reviews: [Value; 2],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Packet {
    schema: String,
    documents: BTreeMap<PathBuf, String>,
    scopes: Vec<String>,
    peers: BTreeMap<u64, Peer>,
}

// Only load() constructs this type outside the tests. In particular do not
// derive Deserialize on it or accept a caller-supplied path or hash.
pub(crate) struct TailPeers(Packet);

impl TailPeers {
    pub(crate) const SHA256: &'static str =
        "3032d19b618edd92b7d0e0534132d33b3412de5c975dac50c3f85ab76709dbe3";

    pub(crate) fn load() -> Result<Self> {
        let pin = Bound {
            path: std::env::current_exe()?.with_file_name("private-tail-259-peers.json"),
            sha256: Self::SHA256.into(),
        };
        let data: Packet = serde_json::from_slice(&pin.read()?)?;
        ensure!(
            data.schema == "private-tail-259-peer-documents-v1"
                && data.documents.len() == 36
                && data.peers.keys().copied().eq([260, 261])
                && data.scopes.len() == 13
                && COMMON_INPUTS
                    .iter()
                    .chain(&["jetstreamer-utils"])
                    .all(|name| data.scopes.iter().any(|x| x.as_str() == *name)),
            "incomplete historical peer evidence"
        );
        Ok(Self(data))
    }

    pub(crate) fn read(&self, pin: &Bound) -> Result<Vec<u8>> {
        pin.validate()?;
        let raw = self
            .0
            .documents
            .get(&pin.path)
            .context("missing original peer document")?
            .as_bytes();
        ensure!(
            raw.len() < 1 << 20 && digest(raw) == pin.sha256,
            "changed peer document"
        );
        Ok(raw.to_vec())
    }

    pub(crate) fn verify(&self, observed: &Observation) -> Result<(Value, Value)> {
        let epoch = observed.pair.epoch;
        let peer = self.0.peers.get(&epoch).context("unexpected peer")?;
        ensure!(
            observed.status.is_none() && observed == &peer.observation,
            "changed peer or status"
        );
        let resolve = |pin: &Bound| self.read(pin);
        let completion = document(&resolve, &peer.completion)?;
        ensure!(
            completion["ready"] == true
                && completion["local_retirement_authorized"] == false
                && completion["capacity_released"] == false,
            "wrong peer completion"
        );
        let receipt = bound(&completion["archive"])?;
        let r = parse_archive_receipt(&resolve(&receipt)?, epoch)?;
        ensure!(
            completion["playback"] == json!(r.current_reader_playback),
            "wrong peer playback"
        );
        let local = document(&resolve, &peer.local)?;
        let stream: [u8; 32] = serde_json::from_value(
            local["local_playback"]["report"]["report"]["stream_digest"].clone(),
        )?;
        let proof = json!(VerifiedDelivery {
            epoch,
            destination: observed.destination.clone(),
            receipt,
            local: peer.local.clone(),
            remote: r.current_reader_playback,
            reader_plan: bound(&local["reader_plan"])?,
            pair: observed.pair.clone(),
            sidecar_body_sha256: digest(&checksum_bytes(epoch, &r.archive_sha256)?),
            archive_sha256: r.archive_sha256,
            stream_digest: hex::encode(stream),
            verified_unix_seconds: r.verified_unix_seconds,
        });
        let endpoint = check_with_reader(&proof, epoch, None, &resolve, Reader::Tail(self))?;
        Ok((proof, endpoint))
    }

    pub(super) fn review(&self, epoch: u64, local: &Value, remote: &Value) -> Result<()> {
        let peer = self
            .0
            .peers
            .get(&epoch)
            .context("unexpected reader epoch")?;
        check_review(epoch, &self.0.scopes, &peer.reviews, local, remote)
    }
}

// The sealed packet binds two independent Git comparisons per epoch, one
// for each fetched reader revision. Both extend over all thirteen inputs.
// Publication and generic saved-receipt checks never take this path.
fn check_review(
    epoch: u64,
    scopes: &[String],
    reviews: &[Value; 2],
    local: &Value,
    remote: &Value,
) -> Result<()> {
    let entry = format!("100644 blob {EXAMPLE_BLOB}\t{EXAMPLE}");
    let mut paths = scopes.to_owned();
    let (reader, qualification, commits, equivalence) = match epoch {
        260 => {
            let reader = "f14f41d9a06c741e1abf6eaa38d975c0f8c54af8";
            let qualification = "aed45f52b7f64664824739171cba617a4347975bdd05b7f3daba94c7d7224c0f";
            let equivalence = json!({
                "schema":"horizon-reader-exact-standalone-example-equivalence-v1",
                "original_reader_commit":reader,"qualification_sha256":qualification,
                "changed_paths":[EXAMPLE], "reviewed_tree_entries":[{"after":entry,"before":"","path":EXAMPLE}],
                "reader_dependency_or_feature_change_authorized":false
            });
            (
                reader,
                qualification,
                [
                    "370a4067eb04c30b89be9c28f13b9fa3de5b721b",
                    "3441ea7b6308f73e835f39a55d6e7276df11ae7b",
                ],
                equivalence,
            )
        }
        261 => {
            // The original twelve-input receipt predates the explicit PoH
            // backend comparison. Require that extra comparison on both runs.
            paths.retain(|p| p != BACKEND);
            ensure!(paths.len() == 12, "missing supplementary PoH comparison");
            (
                "8831562476cfe05d2aa6ae268947c2690ee5db89",
                "2fd769153888b50a63b5e2938ca4b2e4024f502ed7e85f22d6e4bbfca928c632",
                [
                    "8452b8e69044027e33ce833473f30fedee435590",
                    "ca5f098c0ee3b2e72b7a89743454043231d100ae",
                ],
                json!({"schema":"horizon-reader-byte-identical-source-v1","compared_paths":paths}),
            )
        }
        _ => anyhow::bail!("foreign peer reader"),
    };
    ensure!(
        remote["reader_commit"] == reader
            && remote["qualification"]["sha256"] == qualification
            && remote["compared_reader_paths"] == json!(paths)
            && local["source_equivalence"] == equivalence
            && remote["source_equivalence"] == equivalence
            && local["fetched_branch_commit"] == commits[0]
            && remote["fetched_branch_commit_before_sidecar"] == commits[1],
        "changed historical reader inputs"
    );
    for (review, commit) in reviews.iter().zip(commits) {
        let expected = if epoch == 260 {
            json!({"commit":commit,"diff":[format!("A\t{EXAMPLE}")],"entry":entry})
        } else {
            json!({"commit":commit,"diff":[]})
        };
        ensure!(*review == expected, "unconfirmed reader source comparison");
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scopes() -> Vec<String> {
        COMMON_INPUTS
            .iter()
            .copied()
            .chain(["jetstreamer-utils"])
            .map(str::to_owned)
            .collect()
    }

    #[test]
    fn missing_backend_needs_both_supplementary_comparisons() -> Result<()> {
        let all = scopes();
        let paths: Vec<_> = all.iter().filter(|x| x.as_str() != BACKEND).collect();
        let source =
            json!({"schema":"horizon-reader-byte-identical-source-v1","compared_paths":paths});
        let before = "8452b8e69044027e33ce833473f30fedee435590";
        let after = "ca5f098c0ee3b2e72b7a89743454043231d100ae";
        let local = json!({"fetched_branch_commit":before,"source_equivalence":source});
        let remote = json!({"fetched_branch_commit_before_sidecar":after,"source_equivalence":source,
            "reader_commit":"8831562476cfe05d2aa6ae268947c2690ee5db89",
            "qualification":{"sha256":"2fd769153888b50a63b5e2938ca4b2e4024f502ed7e85f22d6e4bbfca928c632"},
            "compared_reader_paths":paths});
        let receipts = [before, after].map(|commit| json!({"commit":commit,"diff":[]}));
        assert!(check_reader_scope(&local, &remote).is_err());
        check_review(261, &all, &receipts, &local, &remote)?;
        for side in 0..2 {
            let mut changed = receipts.clone();
            changed[side]["diff"] = json!([format!("M\t{BACKEND}")]);
            assert!(check_review(261, &all, &changed, &local, &remote).is_err());
            changed[side] = Value::Null;
            assert!(check_review(261, &all, &changed, &local, &remote).is_err());
        }
        assert!(check_review(260, &all, &receipts, &local, &remote).is_err());
        assert!(check_review(262, &all, &receipts, &local, &remote).is_err());
        Ok(())
    }

    #[test]
    fn standalone_example_exception_cannot_grant_publication() -> Result<()> {
        let all = scopes();
        let reader = "f14f41d9a06c741e1abf6eaa38d975c0f8c54af8";
        let qualification = "aed45f52b7f64664824739171cba617a4347975bdd05b7f3daba94c7d7224c0f";
        let entry = format!("100644 blob {EXAMPLE_BLOB}\t{EXAMPLE}");
        let source = json!({"schema":"horizon-reader-exact-standalone-example-equivalence-v1",
            "original_reader_commit":reader,"qualification_sha256":qualification,"changed_paths":[EXAMPLE],
            "reviewed_tree_entries":[{"after":entry,"before":"","path":EXAMPLE}],
            "reader_dependency_or_feature_change_authorized":false});
        let before = "370a4067eb04c30b89be9c28f13b9fa3de5b721b";
        let after = "3441ea7b6308f73e835f39a55d6e7276df11ae7b";
        let mut local = json!({"fetched_branch_commit":before,"source_equivalence":source});
        let remote = json!({"fetched_branch_commit_before_sidecar":after,"source_equivalence":source,
            "reader_commit":reader,"qualification":{"sha256":qualification},"compared_reader_paths":all});
        let receipts = [before, after]
            .map(|commit| json!({"commit":commit,"diff":[format!("A\t{EXAMPLE}")],"entry":entry}));
        assert!(check_reader_scope(&local, &remote).is_err());
        check_review(260, &all, &receipts, &local, &remote)?;
        for side in 0..2 {
            let mut changed = receipts.clone();
            changed[side]["entry"] = json!("changed");
            assert!(check_review(260, &all, &changed, &local, &remote).is_err());
            changed[side] = receipts[side].clone();
            changed[side]["diff"] = json!([format!("A\t{EXAMPLE}"), "M\tCargo.lock"]);
            assert!(check_review(260, &all, &changed, &local, &remote).is_err());
        }
        local["source_equivalence"]["reader_dependency_or_feature_change_authorized"] = json!(true);
        assert!(check_review(260, &all, &receipts, &local, &remote).is_err());
        Ok(())
    }

    #[test]
    fn resolver_requires_both_original_path_and_digest() -> Result<()> {
        let pin = Bound {
            path: "/original.json".into(),
            sha256: digest(b"{}"),
        };
        let mut packet = TailPeers(Packet {
            schema: "fixture".into(),
            scopes: vec![],
            peers: BTreeMap::new(),
            documents: BTreeMap::from([(pin.path.clone(), "{}".into())]),
        });
        assert_eq!(packet.read(&pin)?, b"{}");
        assert!(
            packet
                .read(&Bound {
                    path: "/other.json".into(),
                    ..pin.clone()
                })
                .is_err()
        );
        packet.0.documents.insert(pin.path.clone(), "[]".into());
        assert!(packet.read(&pin).is_err());
        Ok(())
    }
}
