//! Complete only the publication gate for Foundation's exact staged epoch 271.
use super::{Bound, Gate, RemoteObject, staged258::RetainedPlayback};
use anyhow::Result;
use std::path::Path;

const PLAYBACK: RetainedPlayback = RetainedPlayback {
    epoch: 271,
    key: "epoch-271.jet",
    length: 189_832_541_336,
    etag: "ec09b9670b08bd9739bf36c2f0c0b91b-2829",
    sha256: "d30ed8f8296de29cd67833432ffb831475307777093f225a08a14ec8256c70f4",
    unit: "horizon-upload-271-current-reader-v1.service",
    invocation: "fa64e77fd7d443ff959b484fe43a0f5e",
    uploader_pid: "1904732",
    retained: "/var/lib/jetstreamer/horizon271-retained-public-playback-preparation-v1/retained-playback.json",
    retained_sha: "a43c47549c21d826ca5e67f49357edf6d540d62bc427fef3e3792c29ea4a51ee",
    reader_commit: "2a3b829870508fe9c3a7cc875f502b065be49d93",
    qualification_sha: "793e293683147170d3b1d43c32f9c095947ae655f9092f89fc40c9880277aced",
};

impl Gate {
    pub(crate) fn resume_staged271(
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
    #[ignore = "requires Foundation's sealed epoch 271 artifacts, Git origin and PID 1 journal"]
    fn accepts_only_the_verified_epoch_271_object() {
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
            Gate::resume_staged271(replacement.clone(), archive, object("wrong"), public_origin)
                .is_err()
        );
        assert!(
            Gate::resume_staged271(original, archive, object(PLAYBACK.etag), public_origin)
                .is_err()
        );
        let gate =
            Gate::resume_staged271(replacement, archive, object(PLAYBACK.etag), public_origin)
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
