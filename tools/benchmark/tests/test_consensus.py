import numpy as np

from river_benchmark import consensus


def masks(values):
    return np.array(values, bool)


def test_votes_drop_land_where_the_source_is_blind():
    v = consensus.votes("s2", "optical", masks([1, 0, 0]), masks([0, 1, 1]), blind_land=masks([0, 0, 1]))
    assert v["land"].tolist() == [False, True, False]


def test_combine_marks_disputed_pixels_and_families():
    a = consensus.votes("s2", "optical", masks([1, 1, 0, 0]), masks([0, 0, 1, 0]))
    b = consensus.votes("s1", "sar", masks([1, 0, 0, 0]), masks([0, 1, 1, 0]))
    cons = consensus.combine([a, b], np.ones(4, bool))
    assert cons["water"].tolist() == [True, False, False, False]
    assert cons["land"].tolist() == [False, False, True, False]
    assert cons["disputed"].tolist() == [False, True, False, False]
    assert cons["families"].tolist() == [2, 0, 2, 0]


def test_agreement_by_source():
    a = consensus.votes("s2", "optical", masks([1, 1]), masks([0, 0]))
    b = consensus.votes("hls", "optical", masks([1, 0]), masks([0, 1]))
    cons = consensus.combine([a, b], np.ones(2, bool))
    agree = consensus.agreement_by_source([a, b], cons)
    assert agree["s2"] == {"family": "optical", "voted_px": 2, "agrees_share": 0.5}


def test_status_bounds_leave_undecided_what_depends_on_disputed_pixels():
    cons = {"water": masks([1, 0]), "disputed": masks([0, 1]), "known": masks([1, 1])}

    def status_of(water, known):
        return {"x": ["connected" if water[1] else "isolated", None, 0], "y": ["connected", 100, 0]}

    decided, _, _ = consensus.status_bounds(status_of, cons)
    assert decided["x"] is None
    assert decided["y"][0] == "connected"


def test_shore_band():
    water = np.zeros((5, 5), bool)
    water[:, :2] = True
    band = consensus.shore_band(water, np.ones_like(water))
    assert band[2, 1] and band[2, 2] and not band[2, 4]
    assert not consensus.shore_band(np.zeros((3, 3), bool), np.ones((3, 3), bool)).any()
