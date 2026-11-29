"""Keep the seventh image charged while the eighth interval uses the same compute allowance."""


def eighth_peer():
    return runpy.run_path(str(Path(__file__).with_name("eighth162_peer.py")))


def prior_fleet(peer, fleet):
    return seventh_prior_fleet(peer, eighth_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = eighth_peer()
    earlier = seventh_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_seventh=earlier)


def occupant(fourth, eighth):
    previous = seventh_occupant(fourth, eighth["preceding_seventh"])
    child = eighth_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed seventh 162 interval still occupies the loan")
    return child["occupant"](eighth["preceding_seventh"], eighth)


def apply_resident(base, final, before, after):
    old, new = before["preceding_seventh"], after["preceding_seventh"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "seventh custody changed across the census")
    seventh_apply_resident(base, final, old, new)
    eighth_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth):
    old, new = before["preceding_seventh"], after["preceding_seventh"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured seventh interval before eighth booking")
    seventh_reserve(whole, old, new, prospective_fifth, prospective_sixth, prospective_seventh)
    return eighth_peer()["reserve"](whole, before, after, prospective_eighth)
