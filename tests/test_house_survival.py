"""Protocol A35 setting S1: a lit house is lost with probability s (M5: s = 0.7121)."""
import os, subprocess, sys

import numpy as np
import pytest

from firesim.structures import loss_given_lit

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = os.path.join(REPO, "..", "runs")
M4 = {"marshall_2021": ("marshall_M3_14h_hrrr_g0_road0_E0_H3E3F1_ens8", 0.671), "tubbs_2017": ("tubbs_M3_44h_hrrr_g0_road0_E0_H3E3F1_ens8", 0.911),
      "east_troublesome_2020": ("et_M3_43h_hrrr_g0_road0_E0_H3E3F1_ens8", 1.622), "camp_2018": ("camp_M3_24h_hrrr_g0_road0_E0_F1_ens8", 1.140)}


def test_off_is_m4():
    p = np.array([0.0, 0.125, 1.0])
    assert np.array_equal(loss_given_lit(p, None), p)


def test_scales_lit_share():
    assert np.allclose(loss_given_lit([0.0, 0.5, 1.0], 0.7121), [0.0, 0.35605, 0.7121])


@pytest.mark.parametrize("s", [0.0, -0.1, 1.2])
def test_rejects_out_of_range(s):
    with pytest.raises(ValueError):
        loss_given_lit([1.0], s)


def test_flag_listed():
    out = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "run_fire.py"), "--help"], capture_output=True, text=True).stdout
    assert "--house-survival" in out


@pytest.mark.skipif(not all(os.path.exists(os.path.join(RUNS, r, "buildings.npz")) for r, _ in M4.values()), reason="M4 8-seed runs not on this machine")
def test_reproduces_a35_in_sample_house_parts():
    """Applied to the saved M4 8-seed houses, S1 at the all-four-fire fit gives A35's in-sample house parts."""
    clip = lambda p: np.clip(p, 0.005, 0.995)
    bits = lambda y, p: float(-(y * np.log2(clip(p)) + (1 - y) * np.log2(1 - clip(p))).mean())
    for fz, (run, want) in M4.items():
        b = np.load(os.path.join(RUNS, run, "buildings.npz"), allow_pickle=True)
        k = b["label"] >= 0; y = b["label"][k].astype(float)
        p = loss_given_lit(b["lit_seed"].mean(0)[k], 0.7121)
        assert np.allclose(b["lit_seed"].mean(0), b["p_model"])          # M4's p_model is the lit share
        got = bits(y, p) / bits(y, np.full(len(y), y.mean()))
        assert abs(got - want) < 0.0015, (fz, got, want)
