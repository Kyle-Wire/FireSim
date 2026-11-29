"""Protocol A32 setting F1: LANDFIRE insect-and-disease fuel rules on ADS-mapped mountain pine beetle mortality."""
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np

import firesim.fuel_disturbance as fd


def test_severity_classes():
    assert list(fd.severity([0.5, 4.99, 5.0, 19.9, 20.0, 300.0])) == [1, 1, 2, 2, 3, 3]


def test_tsd_classes_and_flag():
    c, over = fd.tsd_class([0, 1, 2, 5, 6, 10, 11, 17])
    assert list(c) == [1, 1, 2, 2, 3, 3, 3, 3]
    assert list(over) == [False] * 6 + [True, True]


def test_evc_evh_classes():
    assert list(fd.evc_class([0, 105, 110, 145, 199, 201])) == [0, 0, 101, 104, 109, 0]
    # EVH tree heights (value - 100 m): 3 m -> 603, 6 m -> 607, 16 m -> 615, 17 m -> 619, 60 m -> 651; shrub codes 0
    assert list(fd.evh_class([103, 106, 116, 117, 160, 205])) == [603, 607, 615, 619, 651, 0]


def _rule(evt, dist, c0, c1, h0, h1, fb, bps="any", cbd=9999):
    return dict(zone=28, evt=evt, dist=dist, c0=c0, c1=c1, h0=h0, h1=h1, bps=bps, wild="any", fbfm40=fb, cc=9999, ch=9999, cbd=cbd, cbh=9999)


def test_apply_matches_rules(monkeypatch):
    sh = (1, 5)
    fire = SimpleNamespace(fuel=np.array([[183, 183, 165, 183, 91]]), cc=np.full(sh, 0.45), ch=np.full(sh, 15.0), cbh=np.full(sh, 1.0),
                           cbd=np.full(sh, 0.08), dir="x", t0=datetime(2020, 10, 14, tzinfo=timezone.utc))
    layers = {"LF2016_EVT.tif": np.full(sh, 7050), "LF2016_EVC.tif": np.array([[145, 145, 175, 145, 145]]),
              "LF2016_EVH.tif": np.full(sh, 116)}
    monkeypatch.setattr(fd, "_read", lambda f, p: layers[p.replace("\\", "/").split("/")[-1]])
    monkeypatch.setattr(fd, "zone_grid", lambda f, d: np.full(sh, 28))
    monkeypatch.setattr(fd, "evt_fuel_map", lambda d: {7050: 2050})
    monkeypatch.setattr(fd, "load_rules", lambda d: [_rule(2050, 533, 101, 109, 603, 651, 121),
                                                     _rule(2050, 523, 102, 105, 603, 651, 121),
                                                     _rule(2050, 523, 106, 109, 603, 651, 161),
                                                     _rule(2050, 523, 102, 105, 603, 651, 999, bps="1170"),
                                                     _rule(2050, 512, 101, 109, 603, 651, 189, cbd=5)])
    M = dict(tpa=np.array([[30.0, 10.0, 10.0, 2.0, 30.0]]), peak=np.array([[2006, 2012, 2012, 2018, 2006]]),
             mapped=np.array([[True, True, True, True, True]]))
    fuel, cc, ch, cbh, cbd, st = fd.apply(fire, "d", M)
    # cell 0: high, 14 yr -> 533 (oldest class, flagged) GS1; cell 1: moderate 8 yr -> 523 cover 104 GS1;
    # cell 2: 523 cover 107 TU1; cell 3: low, 2 yr -> 512, CBD set by that rule; cell 4: NB keeps its fuel
    assert list(fuel[0]) == [121, 121, 161, 189, 91]
    assert cbd[0, 3] == 0.05 and np.all(cbd[0, :3] == 0.08) and np.all(cc == 0.45)
    assert st["burnable_cells"] == 4 and st["ads_mapped_burnable"] == 4 and st["rule_found"] == 4 and st["no_rule"] == 0
    assert st["fuel_model_changed"] == 4 and st["changed_share_of_burnable"] == 1.0
    assert st["tsd_over_10y_put_in_oldest_class"] == 1
    assert st["severity_cells"] == dict(low=1, moderate=2, high=1)
    assert fire.fuel[0, 0] == 183                                  # the input is not changed in place


def test_no_rule_keeps_fuel(monkeypatch):
    sh = (1, 2)
    fire = SimpleNamespace(fuel=np.array([[183, 102]]), cc=np.zeros(sh), ch=np.zeros(sh), cbh=np.zeros(sh), cbd=np.zeros(sh), dir="x",
                           t0=datetime(2020, 10, 14, tzinfo=timezone.utc))
    monkeypatch.setattr(fd, "_read", lambda f, p: np.full(sh, 145 if "EVC" in p else (116 if "EVH" in p else 7999)))
    monkeypatch.setattr(fd, "zone_grid", lambda f, d: np.full(sh, 28))
    monkeypatch.setattr(fd, "evt_fuel_map", lambda d: {7999: 2999})
    monkeypatch.setattr(fd, "load_rules", lambda d: [_rule(2050, 533, 101, 109, 603, 651, 121)])
    M = dict(tpa=np.array([[30.0, 0.0]]), peak=np.array([[2006, 0]]), mapped=np.array([[True, False]]))
    fuel, *_, st = fd.apply(fire, "d", M)
    assert list(fuel[0]) == [183, 102] and st["no_rule"] == 1 and st["fuel_model_changed"] == 0
