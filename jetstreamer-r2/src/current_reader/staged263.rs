//! Complete only the publication gate for Foundation's exact staged epoch 263.
use super::{Bound, Gate, RemoteObject, staged258::RetainedPlayback};
use anyhow::Result;
use std::path::Path;

const PLAYBACK: RetainedPlayback = RetainedPlayback {
    epoch: 263,
    key: "epoch-263.jet",
    length: 196_998_413_381,
    etag: "8897ee72f57de0b71f9ce48dd0af4474-2936",
    sha256: "0a55bff0df475e1c14d78175c3c58250d3d3c66faf837b2455eb6f1a2664ba4f",
    unit: "horizon-upload-263-current-reader-v1.service",
    invocation: "5e8165a1b42a4afb807ddccc31acbe12",
    uploader_pid: "1666703",
    retained: "/var/lib/jetstreamer/horizon263-retained-public-playback-preparation-v1/retained-playback.json",
    retained_sha: "d9da6f12e857e8e546ad0bacf0c5dbdfaf14f2d3b6f114054fc1b6e1651417d0",
    reader_commit: "a13247d21b2dc87569189b549a47d5a587e01e24",
    qualification_sha: "cd51296ba7b31a5a3a31443192b433a174eaaa2b744d874a5a512282e519f97b",
};

impl Gate {
    pub(crate) fn resume_staged263(
        binding: Bound,
        archive: &Path,
        remote: RemoteObject,
        public_origin: &str,
    ) -> Result<Self> {
        Self::resume_retained_playback(&PLAYBACK, binding, archive, remote, public_origin)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::current_reader::{bound_json, write_json};

    #[test]
    #[ignore = "requires Foundation's sealed epoch 263 artifacts, Git origin and PID 1 journal"]
    fn accepts_only_the_verified_epoch_263_object() {
        let stage = Path::new(PLAYBACK.retained).parent().unwrap();
        let retained = bound_json(&Bound {
            path: PLAYBACK.retained.into(),
            sha256: PLAYBACK.retained_sha.into(),
        })
        .unwrap();
        let original: Bound = serde_json::from_value(retained["original_plan"].clone()).unwrap();
        let local_ref: Bound =
            serde_json::from_value(retained["local_acceptance"].clone()).unwrap();
        let local = bound_json(&local_ref).unwrap();
        let archive = Path::new(local["full_invocation"][0].as_str().unwrap());
        let directory = tempfile::tempdir_in(stage).unwrap();
        let mut plan: serde_json::Value =
            serde_json::from_slice(&std::fs::read(stage.join("reader-plan.json")).unwrap())
                .unwrap();
        plan["scratch_directory"] = serde_json::json!(directory.path());
        let replacement = write_json(&directory.path().join("plan.json"), &plan).unwrap();
        let public_origin = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
        let object = |etag: &str| RemoteObject {
            bucket: "solana-archive-with-accounts-data".into(),
            key: PLAYBACK.key.into(),
            length: PLAYBACK.length,
            etag: etag.into(),
            sha256: PLAYBACK.sha256.into(),
        };
        assert!(
            Gate::resume_staged263(replacement.clone(), archive, object("wrong"), public_origin)
                .is_err()
        );
        assert!(
            Gate::resume_staged263(original, archive, object(PLAYBACK.etag), public_origin)
                .is_err()
        );
        let gate =
            Gate::resume_staged263(replacement, archive, object(PLAYBACK.etag), public_origin)
                .unwrap();
        let receipt = bound_json(&gate.publication_receipt().unwrap()).unwrap();
        assert_eq!(
            receipt["remote_playback"]["retained_readback"]["sha256"],
            PLAYBACK.retained_sha
        );
        assert_eq!(
            receipt["remote_playback"]["playback"]["report"]["report"]["slots"],
            432_000
        );
        assert_eq!(receipt["readiness_sidecar_committed"], false);
    }
}
