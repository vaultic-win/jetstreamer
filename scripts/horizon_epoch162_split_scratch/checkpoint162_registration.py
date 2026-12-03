"""Bind a checkpoint registration to its sealed interval, native indexes and predecessor grant."""
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch169_hourly_retry")]
from second_interval import bind, need, reference
from sixth162_packages import header
from eleventh162_scope import replay_name


class Registration:
    def __init__(self, name, previous, ancestor, interface, indexes, prior, interval, *, generation=1):
        self.name, self.previous, self.ancestor = name, previous, ancestor
        self.interface, self.indexes, self.prior_interface = interface, indexes, prior
        self.base = Path(interface["path"]).parent
        self.package = self.base / f"operator-54-v{generation}"
        self.scope = reference(self.base / "SCOPE_54.json")
        self.info, self.old, projection = map(bind, (interface, prior, indexes))
        self.unit = self.info["unit"]
        self.iid = interval.invocation
        self.start, self.last = self.info["first_slot"], self.info["last_slot"]
        self.boot = self.start - 1
        self.old_start, self.old_last = self.old["first_slot"], self.old["last_slot"]
        self.prior_root = Path(prior["path"]).parent
        suffix = "" if generation == 1 else "_V2"
        need(interface["path"] == str(self.base / f"INTERFACE_54{suffix}.json")
             and indexes["path"] == str(self.base / f"HELD_INDEX_ACCESS{suffix}.json")
             and self.unit == f"horizon-qualify-{replay_name(name).removeprefix('epoch')}.service"
             and self.info["field"] == f"current_private162_{name}_hourly"
             and self.old["field"] == f"current_private162_{previous}_hourly"
             and bind(self.old["previous_interface"])["field"] == f"current_private162_{ancestor}_hourly"
             and (self.start, self.last) == (interval.boot + 1, interval.last)
             and (self.old_start, self.old_last) == (interval.previous_first, self.boot),
             "different registered checkpoint dates or interval")
        info = self.info
        self.closure = bind(info["previous"])
        end = self.closure
        need(info["previous_interface"] == prior and info["scope"] == self.scope
             and bind(self.scope)["original_inodes"] == bind(self.old["scope"])["original_inodes"]
             and info["provider"] == reference(self.package / "deployment-seal-receipt.json")
             and info["reader"] == reference(self.package / "status162.py")
             and projection["interface"] == interface and projection["previous"] == info["previous"]
             and projection["native"] == info["guard_validation"] and projection["production_unit"] == self.unit
             and projection["actual"]["invocation"] == projection["pid1"]["INVOCATION_ID"]
             and projection["pid1"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
             and len(projection["actual"]["indexes"]) == 3 and projection["guard"]["validated"]
             and not projection["production_started"], "different native checkpoint index fixture")
        need(end["private_checkpoint_matched"] and not end["complete_epoch"] and not end["canonical_writes"]
             and not end["resource_credit_bytes"] and end["held"] == info["previous_held"] == interval.held
             and end["grant"] == info["previous_grant"] == interval.grant
             and bind(end["held"])["producer_invocation_id"] == bind(end["grant"])["iid"] == self.iid
             and end["archive"]["typed_manifest"]["terminal"]["slot"] == self.boot,
             "different retained checkpoint or invocation")

    def bindings(self):
        info = self.info
        return dict(INTERFACE=self.interface, SCOPE=self.scope, INDEX=self.indexes, UNIT=self.unit,
                    PRIOR_IID=self.iid, PRIOR_HELD=info["previous_held"], PRIOR_LEASE=info["previous_lease"],
                    PRIOR_GRANT=info["previous_grant"], PRIOR_TERMINAL=info["previous"],
                    PROVIDER=info["provider"], READER=info["reader"])

    def advance_names(self, text):
        return substitute(text, {self.previous: self.name, self.ancestor: self.previous})

    def endpoint_changes(self):
        return {f"{self.old_start-1:_}": f"{self.boot:_}", f"{self.old_start:_}": f"{self.start:_}",
                f"{self.old_last:_}": f"{self.last:_}"}


def substitute(text, changes):
    pattern = "|".join(re.escape(key) for key in sorted(changes, key=len, reverse=True))
    return re.sub(pattern, lambda m: changes[m[0]], text)


def thirteenth(interface_sha, index_sha):
    from thirteenth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root
    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirteenth", "twelfth", "eleventh",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)

def fourteenth(interface_sha, index_sha):
    from fourteenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root
    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="fbd92559dd2777bd66c33e91fd17c73b416c7efd8cac3aa93d997de82aab1e04")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("fourteenth", "thirteenth", "twelfth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def fifteenth(interface_sha, index_sha):
    from fifteenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="643372d80cad28a0d7a67c7e7663c934831d55c3963c326ad0dc110c8c5ca723")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("fifteenth", "fourteenth", "thirteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def sixteenth(interface_sha, index_sha):
    from sixteenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="d7c1bacfb86a93acd4755e1a2907a63c83f55604753a3f95cbeb08cc385bac9d")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("sixteenth", "fifteenth", "fourteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def seventeenth(interface_sha, index_sha):
    from seventeenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="a44372cb1aed125c7d2ee025d51a635a8e8ba7b3b8e64105711f3553657ffe83")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("seventeenth", "sixteenth", "fifteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def eighteenth(interface_sha, index_sha):
    from eighteenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="bfa47e79464f7b2e8166b086cd13039122d7829c00e3d2c3047d0efe5abac796")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("eighteenth", "seventeenth", "sixteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def nineteenth(interface_sha, index_sha):
    from nineteenth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="60283a58514a6650ebfc54c29befed313544db2137bac93d410a149f13a597a9")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("nineteenth", "eighteenth", "seventeenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def twentieth(interface_sha, index_sha):
    from twentieth162_inputs import PREVIOUS, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                    sha256="422b79c445a79601dbb19c64a85987ebe38760a31548962e8a6431091c944aa9")
    interval = following_interval(previous["sha256"])
    base = replay_root(interval)
    return Registration("twentieth", "nineteenth", "eighteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)



def twentyfirst(interface_sha, index_sha):
    from twentyfirst162_inputs import PREVIOUS, PREVIOUS_INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    previous = dict(path=str(PREVIOUS / "INTERFACE_54.json"), sha256=PREVIOUS_INTERFACE)
    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyfirst", "twentieth", "nineteenth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), previous, interval)


def twentysecond(interface_sha, index_sha):
    from twentysecond162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentysecond", "twentyfirst", "twentieth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentythird(interface_sha, index_sha):
    from twentythird162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentythird", "twentysecond", "twentyfirst",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentyfourth(interface_sha, index_sha):
    from twentyfourth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyfourth", "twentythird", "twentysecond",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentyfifth(interface_sha, index_sha):
    from twentyfifth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyfifth", "twentyfourth", "twentythird",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentysixth(interface_sha, index_sha):
    from twentysixth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentysixth", "twentyfifth", "twentyfourth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentyseventh(interface_sha, index_sha):
    from twentyseventh162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyseventh", "twentysixth", "twentyfifth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentyeighth(interface_sha, index_sha):
    from twentyeighth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyeighth", "twentyseventh", "twentysixth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def twentyninth(interface_sha, index_sha):
    from twentyninth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("twentyninth", "twentyeighth", "twentyseventh",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def thirtieth(interface_sha, index_sha):
    from thirtieth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtieth", "twentyninth", "twentyeighth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def thirtyfirst(interface_sha, index_sha):
    from thirtyfirst162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtyfirst", "thirtieth", "twentyninth",
                        dict(path=str(base / "INTERFACE_54.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS.json"), sha256=index_sha), INTERFACE, interval)


def thirtysecond(interface_sha, index_sha):
    from thirtysecond162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtysecond", "thirtyfirst", "thirtieth",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtythird(interface_sha, index_sha):
    from thirtythird162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtythird", "thirtysecond", "thirtyfirst",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtyfourth(interface_sha, index_sha):
    from thirtyfourth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtyfourth", "thirtythird", "thirtysecond",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtyfifth(interface_sha, index_sha):
    from thirtyfifth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtyfifth", "thirtyfourth", "thirtythird",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtysixth(interface_sha, index_sha):
    from thirtysixth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtysixth", "thirtyfifth", "thirtyfourth",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtyseventh(interface_sha, index_sha):
    from thirtyseventh162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtyseventh", "thirtysixth", "thirtyfifth",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


def thirtyeighth(interface_sha, index_sha):
    from thirtyeighth162_inputs import INTERFACE, following_interval
    from thirteenth162_operator import replay_root

    interval = following_interval()
    base = replay_root(interval)
    return Registration("thirtyeighth", "thirtyseventh", "thirtysixth",
                        dict(path=str(base / "INTERFACE_54_V2.json"), sha256=interface_sha),
                        dict(path=str(base / "HELD_INDEX_ACCESS_V2.json"), sha256=index_sha),
                        INTERFACE, interval, generation=2)


REGISTRATIONS = {
    "thirteenth": thirteenth, "fourteenth": fourteenth, "fifteenth": fifteenth,
    "sixteenth": sixteenth, "seventeenth": seventeenth, "eighteenth": eighteenth, "nineteenth": nineteenth,
    "twentieth": twentieth, "twentyfirst": twentyfirst, "twentysecond": twentysecond,
    "twentythird": twentythird, "twentyfourth": twentyfourth, "twentyfifth": twentyfifth,
    "twentysixth": twentysixth, "twentyseventh": twentyseventh, "twentyeighth": twentyeighth,
    "twentyninth": twentyninth, "thirtieth": thirtieth, "thirtyfirst": thirtyfirst, "thirtysecond": thirtysecond,
    "thirtythird": thirtythird, "thirtyfourth": thirtyfourth, "thirtyfifth": thirtyfifth, "thirtysixth": thirtysixth, "thirtyseventh": thirtyseventh,
    "thirtyeighth": thirtyeighth,
}
