import datetime as dt
from firesim.suppression import op_start_hour


def test_jones_and_wharton_op_start():
    # Jones Road: ignition 16:15Z 22 Apr 2025 at -74.32; 06:00 solar 23 Apr = 10:57Z -> 18.7 h -> hour 19
    assert op_start_hour(dt.datetime(2025, 4, 22, 16, 15), -74.32352) == 19
    # Wharton: ignition 17:34Z 19 Jun 2022 at about -74.6; 06:00 solar 20 Jun = 10:58Z -> 17.4 h -> hour 18
    assert op_start_hour(dt.datetime(2022, 6, 19, 17, 34), -74.6) == 18


def test_min_hours_pushes_to_next_morning():
    # ignition at 04:00 solar: 06:00 the same day is only 2 h later, so the next morning (26 h) applies
    assert op_start_hour(dt.datetime(2025, 1, 1, 9, 0), -75.0) == 26
