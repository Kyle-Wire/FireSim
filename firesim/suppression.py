"""When crews start holding weak edges (FireSim/EXP-2026-029, H3o). Written fresh, 16 Dec 2026.

M5's held-edge rule H3 (protocol A24) holds cells whose flame is under 2.44 m (8 ft: the flame length above which
"serious control problems" begin and equipment lines stop holding, Andrews and Rothermel 1982, INT-GTR-131 Table 1) from
the end of the wind event. H3o also starts it at the next operational period: the first local mean solar time `op_hour`
(06:00, a convention for the morning shift, not a sourced constant) at least `min_h` hours after ignition. An
operational period is "the period of time scheduled for execution of a given set of tactical actions as specified in the
Incident Action Plan" (NWCG glossary via forestsandrangelands.gov). This is a suppression proxy, not fire physics.
"""
import datetime as dt
import math


def op_start_hour(t0, lon, op_hour=6.0, min_h=12.0):
    """Whole hours from ignition t0 (UTC datetime) to the first local mean solar `op_hour` at least `min_h` h later
    (rounded up to the solver's next whole hour)."""
    t0 = t0.replace(tzinfo=None) if t0.tzinfo else t0
    solar = t0 + dt.timedelta(hours=lon / 15.0)                       # local mean solar time of the ignition
    day = solar.replace(hour=0, minute=0, second=0, microsecond=0)
    for k in range(0, 4):
        cand = day + dt.timedelta(days=k, hours=op_hour)
        h = (cand - solar).total_seconds() / 3600.0
        if h >= min_h:
            return int(math.ceil(h))
    raise ValueError("no operational start within 4 days")
