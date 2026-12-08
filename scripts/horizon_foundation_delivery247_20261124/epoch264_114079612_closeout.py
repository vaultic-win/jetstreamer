"""Prepare invocation-bound progress and terminal verification for epoch 264."""

from hashlib import sha256
import os
from pathlib import Path


BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon264-114079612-retained-verification-tools-v1"
STATE = BASE / "horizon264-114079612-retained-split-v1"
PRIOR = "horizon264-114072666-retained"
BEFORE = "114072666"
AFTER = "114079612"


def replace(raw, old, new):
    assert raw.count(old) == 1, old
    return raw.replace(old, new)


def render_progress(raw):
    assert sha256(raw).hexdigest() == "c7d2e263862a62a6b23868826f067aa99a44fa65a6672d4928a8ca8863788f28"
    text = raw.decode().replace(BEFORE, AFTER)
    text = replace(text, "import re\n", "import re\nimport time\n")
    begin = text.index('registration = ref(state / "cadence-registration.json")')
    assert begin > 0
    prefix, routine = text[:begin], text[begin:]
    return (prefix + '''
def capture():
''' + "".join("    " + line if line.strip() else line for line in routine.splitlines(keepends=True))
        + '''

def main():
    if result.exists():
        reference = ref(result)
        assert bound(reference)["registration"] == ref(state / "cadence-registration.json")
        return
    deadline = time.monotonic() + 22 * 60
    while time.monotonic() < deadline:
        try:
            capture()
        except SystemExit as pending:
            if pending.code != 3:
                raise
        else:
            return
        time.sleep(12)
    raise TimeoutError("No protected replay progress before the startup evidence deadline")


if __name__ == "__main__":
    main()
''').encode()


def render_verifier(raw, profile_sha):
    assert sha256(raw).hexdigest() == "2bd60322409d13deb3f325848b453de0c2c085c42362b3692b04e1e207c69a15"
    text = raw.decode().replace(BEFORE, AFTER)
    for old, new in (
        ("114_072_666, 114_058_311, 14_356, 13_400", "114_079_612, 114_058_311, 21_302, 20_000"),
        ("EvYH157W2SAnYsEouugQYKab54UXKU7e43Q8Tf9xExB1", "3P2zcUMWqb2v6zUfL8sUmuCBaq4CRdifYNEZdUxhQz74"),
        ("4GqivJWceSfrAFMgW4jYeNBFjsZRNPRAjAxt1kmhxXAF", "8e4B8mPSouVmbuntAFgWu1Jq4THGouWo4LdV2TtTqW3N"),
        ("64 << 20, 480", "64 << 20, 720"),
        ("MIN_RUNTIME = 430", "MIN_RUNTIME = 680"),
        ("timeout=400,", 'timeout=min(660, approved["runtime_seconds"] - 20),'),
        ("4603db1ec4d4a9585db63d07e84018080985f091e7782ded2ef6bde8385da4d4", profile_sha),
        ('["private_output"]["terminal_checkpoint"]["slot"] == 114_065_309',
         '["private_output"]["terminal_checkpoint"]["slot"] == 114_072_666'),
    ):
        text = replace(text, old, new)
    marker = '    possible = {\n'
    text = replace(text, marker, marker + '''        "epoch231-99934488-retained-terminal-v1.service": (
            BASE / "horizon231-99934488-retained-runtime-v1/terminal-watcher.json", "9", 2 << 30
        ),
''')
    return text.encode()


if __name__ == "__main__":
    assert os.geteuid() == 0
    profile_sha = sha256((STATE / "profile.json").read_bytes()).hexdigest()
    assert profile_sha == "32d0f58ca8c9ac89f5f25bcdcd186882d601682eaa2fd0d587faa59bf2431ab3"
    rendered = {
        "first-progress.py": render_progress((BASE / f"{PRIOR}-linked-controls-v1/check-first-progress.py").read_bytes()),
        "verify.py": render_verifier((BASE / f"{PRIOR}-verification-tools-v1/verify-264-retained.py").read_bytes(), profile_sha),
    }
    for name, raw in rendered.items():
        compile(raw, str(KIT / name), "exec")
    KIT.mkdir(mode=0o700)
    for name, raw in rendered.items():
        with (KIT / name).open("xb") as stream:
            os.fchmod(stream.fileno(), 0o400)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    descriptor = os.open(KIT, os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
