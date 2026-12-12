// Added to the previously reviewed E264 check-only module. The hashes and
// invocations below can only come from the two completed, distinct v3 phases.
fn v3_bindings(proof: &Value, build: &Value) -> Result<()> {
    let path = "/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3/manifest.json";
    let manifest = json!({"path":path,"sha256":"@ACTUAL_MANIFEST@"});
    let artifact = json!({
        "path":"/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3/output/build/epoch264-reference-review",
        "sha256":"@ACTUAL_ARTIFACT@"
    });
    for (row, iid) in [(proof, "@PROOF_IID@"), (build, "@BUILD_IID@")] {
        ensure!(
            row["invocation_id"] == iid
                && iid != "d3c669cf9cd04a60855e04287dd84b8c"
                && iid != "63df2ed48f1449a983ae8a46dc8339de"
                && row["manifest"] == manifest
                && row["artifact"] == artifact,
            "unbound v3 invocation, manifest or compiler output"
        );
    }
    Ok(())
}

#[cfg(test)]
mod v3_tests {
    use super::*;
    #[test]
    fn v3_refuses_the_stopped_generation_and_foreign_build() {
        let proof = json!({
            "invocation_id":"@PROOF_IID@",
            "manifest":{"path":"/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3/manifest.json","sha256":"@ACTUAL_MANIFEST@"},
            "artifact":{"path":"/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3/output/build/epoch264-reference-review","sha256":"@ACTUAL_ARTIFACT@"}
        });
        let mut build = proof.clone();
        build["invocation_id"] = json!("@BUILD_IID@");
        v3_bindings(&proof, &build).unwrap();
        assert!(v3_bindings(&build, &proof).is_err());
        for index in 0..=1 {
            for (field, value) in [
                ("/invocation_id", "d3c669cf9cd04a60855e04287dd84b8c"),
                ("/invocation_id", "63df2ed48f1449a983ae8a46dc8339de"),
                ("/artifact/path", "other"),
                ("/artifact/sha256", "changed"),
                ("/manifest/path", "other"),
                ("/manifest/sha256", "changed"),
            ] {
                let mut pair = [proof.clone(), build.clone()];
                *pair[index].pointer_mut(field).unwrap() = json!(value);
                assert!(v3_bindings(&pair[0], &pair[1]).is_err());
            }
        }
    }
}
