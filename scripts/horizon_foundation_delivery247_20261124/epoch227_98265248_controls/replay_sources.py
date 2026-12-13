"""Pure E227 replay source transforms. No Git writes, build, staging, fit or runtime calls."""
import hashlib
from pathlib import Path

N = "tools/singleton211-launch/src/native262/foundation_roster"
ROSTER = N + ".rs"
ROUTES = N + "/checkpoint227.rs"
FLEET = "jetstreamer-r2/src/fleet/checkpoint227.rs"
NEW = N + "/checkpoint227/retained98265248.rs"
DONOR = "137005b5d119a094697f2d06bbfde1a354d8e09f"
RESTORED = "8302d1af7ccecca5f2a3a4a92916a0bcd73bd287"
V4 = "cd11aaf27616d08e8a229750a4f1dc4b8e615c45"
ROOTS = {
    DONOR:"7bb0b929bd6804594c91bd0ddb4a020eebc6ae9aeab5a57fc25ba8cbc81f3841",
    V4:"5e891ed16c7fda1d2fd00752012dd102d63520035ed2297020e17189fe44be40",
}
ORIGINAL = {
    ROUTES:"26c3bcef2ea279c6e48ff4e6cb80cd958172015ea4ee04b12606b94eae90d3ad",
    FLEET:"8be88452ab139e450f889ef96fd2c2287e6ba92a46b17f2574510d3701d5622d",
}
SUFFIX = "_retained227_98265248"
ENV = {
    "profile":"JETSTREAMER_EPOCH227_98265248_RETAINED_PROFILE_SHA256",
    "guard":"JETSTREAMER_EPOCH227_98265248_GUARD_SHA256",
    "guard_acceptance":"JETSTREAMER_EPOCH227_98265248_GUARD_BUILD_SHA256",
}
NATIVE = "native262::foundation_roster::checkpoint227::retained98265248::tests::retained_98265248_"
SELECTORS = {
    "native":[(NATIVE+name, i>=4) for i,name in enumerate((
        "exact_placement_preserves_every_predecessor",
        "rejects_any_raw_field_or_missing_checkpoint",
        "rejects_translation_and_coverage_or_budget_drift",
        "requires_exact_prior_boot_cursor_and_unit",
        "revalidates_real_profile_and_both_namespace_paths",
        "rejects_erasure_or_relabeling_of_the_original_timeout",
    ))],
    "fleet":[("fleet::checkpoint227::tests::retained_98265248_progress_is_bound_to_the_full_span_and_append_owner",False)],
}
PRIMARY = {38,39,40,41,44,45}
EXCLUSIVE = PRIMARY | {i+64 for i in PRIMARY}
PRODUCER_RAM = 208<<30
GUARD_RAM = 1<<30
CONTROLLER_RAM = 512<<20
TOTAL_RAM = PRODUCER_RAM+GUARD_RAM+CONTROLLER_RAM
ARCHIVE = 20<<30
HOME = ARCHIVE+(80<<20)
SAMPLING = 10<<30
RECEIPTS = 128<<20
EXTERNAL = SAMPLING+RECEIPTS
DISK = HOME+EXTERNAL


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def once(s, old, new):
    if s.count(old)!=1:
        raise ValueError(("non-unique source anchor",old,s.count(old)))
    return s.replace(old,new)


def scope(s):
    s=once(s,"pub(super) mod retained98257605;","pub(super) mod retained98257605;\npub(super) mod retained98265248;")
    a=s.index("pub const RETAINED_98257605: Scope = Scope {")
    b=s.index("impl Scope {",a)
    new=s[a:b].replace("98257605","98265248")
    for old,fresh in [
        ("98_257_605","98_265_248"),("guard-build-dec12-v1","guard-build-dec13-v1"),
        ("F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs","DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV"),
        ("AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW","Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH")]:
        new=once(new,old,fresh)
    s=s[:b]+new+s[b:]
    for head,value in [
        ("fn producer_memory(&self) -> u64 {","208 << 30"),
        ("fn home_bytes(&self) -> u64 {","(20 << 30) + (80 << 20)"),
        ("fn tmpfs_bytes(&self) -> u64 {","160 << 30"),
        ("fn producer_cpus(&self) -> &'static str {",'"38-41"'),
        ("fn cpu_group(&self) -> (&'static str, &'static str) {",'("38-41,44-45", "38-41,44-45,102-105,108-109")'),
        ("fn guard_cpu(&self) -> u64 {","44"),
        ("fn controller_cpu(&self) -> (&'static str, &'static str) {",'("45", "45,109")'),
    ]:
        s=once(s,head,head+"\n        if self.unit == RETAINED_98265248.unit { return "+value+"; }")
    s=once(s,"    &RETAINED_98257605,\n","    &RETAINED_98257605,\n    &RETAINED_98265248,\n")
    for prefix,target in [("RETAINED_98233224.unit, ","self"),("","route")]:
        old="["+prefix+"RETAINED_98241655.unit, RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&"+target+".unit)"
        s=once(s,old,old.replace("98257605.unit]","98257605.unit, RETAINED_98265248.unit]"))
    head="    pub(super) fn cpu_group(&self) -> (&'static str, &'static str) {"
    s=once(s,head,"""    pub(super) fn quote_width(&self) -> usize {
        if self.unit == RETAINED_98265248.unit { 6 } else { 10 }
    }

"""+head)
    s=once(s,"    pub(super) fn disk(&self) -> u64 {\n        self.home_bytes() + EVIDENCE_BYTES",
        """    pub(super) fn evidence_bytes(&self) -> u64 {
        // Book sampling and external control growth both before launch and while live.
        if self.unit == RETAINED_98265248.unit { (10 << 30) + (128 << 20) } else { EVIDENCE_BYTES }
    }

    pub(super) fn disk(&self) -> u64 {
        self.home_bytes() + self.evidence_bytes()""")
    if s.count("if route.uses_live_floor() { EVIDENCE_BYTES }")!=2:
        raise ValueError("both E227 guard floor checks required")
    s=s.replace("if route.uses_live_floor() { EVIDENCE_BYTES }","if route.uses_live_floor() { route.evidence_bytes() }")
    s=once(s,'"external_evidence_bytes":EVIDENCE_BYTES','"external_evidence_bytes":route.evidence_bytes()')
    s=once(s,"receipt_disk: EVIDENCE_BYTES,","receipt_disk: route.evidence_bytes(),")
    for target in ("profile_sha","predecessor"):
        head="let "+target+" = if route.unit == RETAINED_98257605.unit {"
        block=s[s.index(head):s.index("} else if route.unit == RETAINED_98249569.unit",s.index(head))]
        s=once(s,block,block.replace("98257605","98265248")+"} else "+block[block.index("if route.unit"):])
    s=once(s,"    Ok(evidence)\n}\n\npub(super) fn quote(",'''    if route.unit == RETAINED_98265248.unit {
        for name in ["copied_worker_eof_drain", "predecessor_strict_overlap", "predecessor_strict_drain",
                     "predecessor_strict_recovery", "predecessor_strict_original_failure", "predecessor_strict_collector"] {
            evidence[name] = scope[name].clone();
        }
    }
    Ok(evidence)
}

pub(super) fn quote(''')
    return s


def roster(s):
    s=once(s,"else if checkpoint_227_candidate.is_some() { 10 }",
        "else if let Some(route) = checkpoint_227_candidate { route.quote_width() }")
    s=once(s,"capacity::add(protected - disk_floor, checkpoint227::EVIDENCE_BYTES)?",
        "capacity::add(protected - disk_floor, route.evidence_bytes())?")
    block="""if route.unit == checkpoint227::RETAINED_98257605.unit {
                        checkpoint227::retained98257605::require_predecessor(&mut native, &inputs)?;
                    } else """
    return once(s,block,block.replace("98257605","98265248")+block)


def fleet(s):
    a=s.index("    #[test]\n    fn retained_98257605_progress_is_bound_to_the_full_span_and_append_owner")
    b=s.index("\n    }\n",a)+7
    new=s[a:b].replace("98257605","98265248").replace("98_257_605","98_265_248")
    return s[:b]+new+s[b:]


def render(blobs, revision=DONOR):
    """Return an in-memory private checkout delta for precisely one named donor."""
    pins=dict(ORIGINAL,**{ROSTER:ROOTS[revision]})
    if set(blobs)!=set(pins) or not all(sha(blobs[k])==v for k,v in pins.items()):
        raise ValueError("E227 donor identity mismatch")
    paths={ROSTER:roster,ROUTES:scope,FLEET:fleet}
    return {p:fn(blobs[p].decode()).encode() for p,fn in paths.items()}


def copy_path(path):
    p=Path(path)
    return str(p.with_name(p.stem+SUFFIX+p.suffix))
