import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import wui_v1b_score as S


def test_weights_and_merge():
    w = S.weights(["a", "a", "a", "b"], np.array([90., 90., 90., 10.]), np.array([True, True, False, True])); assert w.tolist() == [45., 45., 0., 10.]
    m, y = np.array(["T", "S", "O", "G"]), np.array(["S", "T", "T", "G"]); assert (S.merged(m) == S.merged(y)).tolist() == [True, True, False, True]
    assert S.rate(np.array([True, False]), np.array([3., 1.])) == 0.75
