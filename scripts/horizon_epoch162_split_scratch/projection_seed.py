"""Restore producer access to root-created index directories in sealed split replay operators."""
from pathlib import Path


def repair_layout(text):
    """The deployed layouts run standalone. Embed the same checked-in function into their derivation."""
    from inspect import getsource
    from runpy import run_path
    seed_ledger_target = run_path(str(Path(__file__).with_name("layout.py")))["seed_ledger_target"]
    old = '''        need(rel.parts and rel.parts[0] == "ledger" and ".." not in rel.parts, "wrong image projection")
        p = seed / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch(mode=0o644, exist_ok=False)'''
    anchor = "def prepare_image(directory, image, ledger_members, size=HOME_IMAGE):"
    if text.count(old) != 1 or text.count(anchor) != 1:
        raise ValueError("different sealed image builder")
    return text.replace(old,'        seed_ledger_target(seed / "ledger", rel)').replace(anchor,getsource(seed_ledger_target)+"\n\n"+anchor)
