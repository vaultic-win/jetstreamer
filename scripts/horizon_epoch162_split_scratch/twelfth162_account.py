"""Keep the eleventh image charged while the twelfth interval uses the same compute allowance."""


def twelfth_peer():
    return runpy.run_path(str(Path(__file__).with_name("twelfth162_peer.py")))


def prior_fleet(peer, fleet):
    return eleventh_prior_fleet(peer, twelfth_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = twelfth_peer()
    earlier = eleventh_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_eleventh=earlier)


def occupant(fourth, twelfth):
    previous = eleventh_occupant(fourth, twelfth["preceding_eleventh"])
    child = twelfth_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed eleventh 162 interval still occupies the loan")
    return child["occupant"](twelfth["preceding_eleventh"], twelfth)


def apply_resident(base, final, before, after):
    old, new = before["preceding_eleventh"], after["preceding_eleventh"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "eleventh custody changed across the census")
    eleventh_apply_resident(base, final, old, new)
    twelfth_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth, prospective_tenth, prospective_eleventh, prospective_twelfth):
    old, new = before["preceding_eleventh"], after["preceding_eleventh"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured eleventh interval before twelfth booking")
    eleventh_reserve(whole, old, new, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth, prospective_tenth, prospective_eleventh)
    return twelfth_peer()["reserve"](whole, before, after, prospective_twelfth)
