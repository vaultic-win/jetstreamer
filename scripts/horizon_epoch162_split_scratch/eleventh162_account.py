"""Keep the tenth image charged while the eleventh interval uses the same compute allowance."""


def eleventh_peer():
    return runpy.run_path(str(Path(__file__).with_name("eleventh162_peer.py")))


def prior_fleet(peer, fleet):
    return tenth_prior_fleet(peer, eleventh_peer()["prior_fleet"](peer, fleet))


def sample(peer, fleet, writer, fourth):
    child = eleventh_peer()
    earlier = tenth_sample(peer, child["prior_fleet"](peer, fleet), writer, fourth)
    observation = child["sample"](peer, fleet, writer, earlier)
    return dict(observation, preceding_tenth=earlier)


def occupant(fourth, eleventh):
    previous = tenth_occupant(fourth, eleventh["preceding_tenth"])
    child = eleventh_peer()
    need(previous["invocation_id"] == child["PRIOR_IID"] and previous["phase"] == "terminal",
         "the completed tenth 162 interval still occupies the loan")
    return child["occupant"](eleventh["preceding_tenth"], eleventh)


def apply_resident(base, final, before, after):
    old, new = before["preceding_tenth"], after["preceding_tenth"]
    need(old == new and old["phase"] == "terminal" and not old["resident"], "tenth custody changed across the census")
    tenth_apply_resident(base, final, old, new)
    eleventh_peer()["apply_resident"](base, final, before, after)


def reserve(whole, before, after, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth, prospective_tenth, prospective_eleventh):
    old, new = before["preceding_tenth"], after["preceding_tenth"]
    need(old == new and old["phase"] == "terminal" and old["enrollment"] and not old["resident"],
         "unsecured tenth interval before eleventh booking")
    tenth_reserve(whole, old, new, prospective_fifth, prospective_sixth, prospective_seventh, prospective_eighth, prospective_ninth, prospective_tenth)
    return eleventh_peer()["reserve"](whole, before, after, prospective_eleventh)
