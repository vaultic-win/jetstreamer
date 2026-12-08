"""Resolve the module name embedded in the sealed epoch 264 cadence cycle."""

from pathlib import Path
import runpy

if __name__ == "__main__":
    retained = Path(__file__).with_name("epoch264_114072666_retained_cadence.py")
    runpy.run_path(str(retained), run_name="__main__")
else:
    from epoch264_114072666_retained_cadence import VERSION, checked_release as retained_release, install_meter

    def checked_release():
        from epoch258_retry_cadence import sealed
        from ordinary249.delivery248 import bound

        release = retained_release()
        repair = Path("/var/lib/jetstreamer/horizon264-v846-fleet-validation-recovery-v1/recovered.json")
        if not repair.is_file():
            return release
        recovered = bound(sealed(repair))
        assert recovered["schema"] == "foundation-v846-fleet-validator-recovery-v1"
        assert recovered["publication_authorized"] is False
        prior = bound(recovered["previous_release"])
        assert release == prior
        build = bound(recovered["build"])
        assert build["revision"].startswith("f66cd04ec") and build["regression_test_passed"]
        assert recovered["fleet_image"] == build["image"] == sealed(Path(build["image"]["path"]))
        return release | {"fleet": recovered["fleet_image"]}
