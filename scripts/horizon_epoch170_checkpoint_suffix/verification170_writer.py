"""Bind the retained writer handoff to the qualified epoch 170 audit roster."""

from following_prepare import need

FAMILY = "/var/lib/jetstreamer/horizon_runtime_data/epoch162-first-hourly-completion-20261127-v2"
LEGACY = dict(path=FAMILY + "/issued-price-v67/deployment-seal-receipt.json",
              sha256="3231866815d19c4706df4914bb21c165d47b75d124b114752ec42e3fa6be14d4")
ACTIVE = dict(path=FAMILY + "/issued-price-v204/deployment-seal-receipt.json",
              sha256="100872916ef7b0eb568c0c0d6ec0e41c306db0e31e16bac35eedb8f3e9b0731c")
MEMBERS = '("verification157.py", "serial157_operator.py", "scan167_price.py", "fifth162_capture_account.py")'
VERIFIER = MEMBERS[:-1] + ', "verification170_roster.py")'


def bind_live_audits(source):
    legacy = f"AUDIT_PROVIDER = {LEGACY!r}"
    active = f"AUDIT_PROVIDER = {ACTIVE!r}"
    if active in source:
        need(source.count(active) == source.count(VERIFIER) == 1, "different enrolled writer audit scope")
        return source
    need(source.count(legacy) == source.count(MEMBERS) == 1, "different retained writer audit scope")
    return source.replace(legacy, active).replace(MEMBERS, VERIFIER)
