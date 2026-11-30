"""Keep the eighth image charged while the ninth interval uses the same compute allowance."""


def ninth_peer():
    return runpy.run_path(str(Path(__file__).with_name("ninth162_peer.py")))


def prior_fleet(peer, fleet):
    return eighth_prior_fleet(peer, ninth_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = ninth_peer()
    earlier = eighth_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_eighth=earlier)


def occupant(fourth, ninth):
    previous = eighth_occupant(fourth, ninth["preceding_eighth"])
    child = ninth_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed eighth 162 interval still occupies the loan")
    return child["occupant"](ninth["preceding_eighth"], ninth)


def apply_resident(base, final, before, after):
    old, new = before["preceding_eighth"], after["preceding_eighth"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "eighth custody changed across the census")
    eighth_apply_resident(base, final, old, new)
    ninth_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth):
    old, new = before["preceding_eighth"], after["preceding_eighth"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured eighth interval before ninth booking")
    eighth_reserve(whole, old, new, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth)
    return ninth_peer()["reserve"](whole, before, after, prospective_ninth)
