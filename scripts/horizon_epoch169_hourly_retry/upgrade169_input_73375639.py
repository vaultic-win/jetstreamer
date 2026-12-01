"""Accept the verified closure of the serial publisher in the epoch 169 input quote."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73375639 as intake
from following_prepare import git, need, read, seal

ORIGINAL = {
    "path": str(intake.ROOT / "input-operator-v1/deployment-seal-receipt.json"),
    "sha256": "7e6a0d3f543d0eef4c1ab02e4f626cefb59dcd20d9a16124fee4b134fc92601a",
}


def replace_once(source, old, new):
    need(source.count(old) == 1, "different original input operator")
    return source.replace(old, new)


def install():
    intake.prior.package(ORIGINAL)
    original = Path(ORIGINAL["path"]).parent
    text = (original / "stage.py").read_text(encoding="utf-8")
    text = replace_once(text, "OP = ROOT/'input-operator-v1'", "OP = ROOT/'input-operator-v2'")
    # The current roster checks the publication's exact owner and verified completion
    # receipt. Its serial publisher is charged until that owner reaches closed.
    text = replace_once(
        text,
        'pub["unit"]=="horizon-retained-publish-167-20261129-v1.service" and pub["charged"]',
        'pub["unit"]=="horizon-retained-publish-167-20261129-v1.service"\n'
        '         and pub["charged"] == (pub["owner"]["phase"] != "closed")\n'
        '         and pub["additional_home"] == (16*M if pub["charged"] else 0)',
    )
    compile(text, "stage.py", "exec")
    result = replace_once(
        text,
        'cpu=pub["cpu_micros_per_second"],owner=pub["owner"])',
        'cpu=pub["cpu_micros_per_second"],owner=pub["owner"],charged=pub["charged"])',
    )
    staging = intake.ROOT / "input-source-v2"
    staging.mkdir(mode=0o700, exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "unsafe input operator source directory")
    stage = staging / "stage.py"
    intake.prior.persist(stage, result.encode(), 0o444)
    need(read(ORIGINAL)["destination"] == str(original), "different input deployment")
    return seal(intake.ROOT / "input-operator-v2",
                {"stage.py": (stage, 0o444), "stream.py": (original / "stream.py", 0o444)},
                intake.ROOT / "INPUT_OPERATOR_V2_PLAN.json")


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    repo = HERE.parents[1]
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    source = Path(__file__).resolve()
    need(source.read_bytes() == git(repo, "show", f"{rev}:{source.relative_to(repo)}"),
         "unpublished input upgrade")
    print(json.dumps(install(), sort_keys=True))
