import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import wui_v1_score as S


def test_weights_stand_for_the_stratum_area_after_cant_tell_is_dropped():
    w = S.weights(["a", "a", "a", "b"], np.array([90., 90., 90., 10.]), np.array([True, True, False, True]))
    assert w.tolist() == [45., 45., 0., 10.]


def test_rate_is_weighted():
    assert S.rate(np.array([True, False]), np.array([3., 1.])) == 0.75 and S.rate(np.array([]), np.array([])) is None
