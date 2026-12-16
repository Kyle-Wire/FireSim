# EXP-2026-005: is M5's wind-event end (held-edge start) too late? (saved runs, HRRR and station records on disk)

Gap = first burned between the alternative cut and M5's cut (8-seed mean, km2): an upper bound on what an earlier hold saves.

| fire | M5 cut h (run's hold_from) | alternative | its cut h | earlier by h | gap km2 outside | % of late outside burn | gap km2 inside | % of inside burned |
|---|---|---|---|---|---|---|---|---|
| eaton_2025 | 56 (56) | HRRR box >=6h | 22 | 34 | 289.2 | 80 % | 0.4 | 1 % |
| eaton_2025 | 56 (56) | station MWS | 46 | 10 | 158.3 | 44 % | 0.0 | 0 % |
| eaton_2025 | 56 (56) | station EMT | 8 | 48 | 328.6 | 91 % | 27.7 | 57 % |
| eaton_2025 | 56 (56) | station BUR | 22 | 34 | 289.2 | 80 % | 0.4 | 1 % |
| eaton_2025 | 56 (56) | station HNGC1 | 13 | 43 | 325.6 | 90 % | 13.2 | 27 % |
| eaton_2025 | 56 (56) | station CEKC1 | 60 | -4 | 0.0 | - | 0.0 | - |
| eaton_2025 | 56 (56) | station SRXC1 | 25 | 31 | 279.0 | 77 % | 0.2 | 0 % |
| eaton_2025 | 56 (56) | station median | 27 | 29 | 269.9 | 74 % | 0.1 | 0 % |
| almeda_2020 | 29 (29) | HRRR box >=6h | 29 | 0 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station MFR | 29 | 0 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station SIY | 56 | -27 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station 3S8 | 28 | 1 | 6.5 | 8 % | 0.0 | 0 % |
| almeda_2020 | 29 (29) | station BUCO3 | 53 | -24 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station SQFO3 | 60 | -31 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station ARFO3 | 47 | -18 | 0.0 | - | 0.0 | - |
| almeda_2020 | 29 (29) | station median | 56 | -27 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | HRRR box >=6h | 35 | 0 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | station SMO | 31 | 4 | 2.6 | 6 % | 4.3 | 5 % |
| palisades_2025 | 35 (35) | station VNY | 72 | -37 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | station LAX | 30 | 5 | 3.3 | 7 % | 5.4 | 7 % |
| palisades_2025 | 35 (35) | station MBUC1 | 69 | -34 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | station TPGC1 | 35 | 0 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | station BVRC1 | 36 | -1 | 0.0 | - | 0.0 | - |
| palisades_2025 | 35 (35) | station median | 38 | -3 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | HRRR box >=6h | 6 | 0 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station BTAC2 | 13 | -7 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station CEKC2 | 6 | 0 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station ESPC2 | 12 | -6 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station BJC | 12 | -6 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station BDU | 7 | -1 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station EIK | 11 | -5 | 0.0 | - | 0.0 | - |
| marshall_2021 | 6 (6) | station median | 9 | -3 | 0.0 | - | 0.0 | - |
| tubbs_2017 | 17 (17) | HRRR box >=6h | 17 | 0 | 0.0 | - | 0.0 | - |
| tubbs_2017 | 17 (17) | station RSAC1 | 12 | 5 | 12.8 | 1154 % | 4.6 | 4 % |
| tubbs_2017 | 17 (17) | station HWKC1 | 8 | 9 | 21.3 | 1920 % | 8.4 | 7 % |
| tubbs_2017 | 17 (17) | station BGGC1 | 44 | -27 | 0.0 | - | 0.0 | - |
| tubbs_2017 | 17 (17) | station STS | 11 | 6 | 14.5 | 1310 % | 5.3 | 4 % |
| tubbs_2017 | 17 (17) | station O69 | 44 | -27 | 0.0 | - | 0.0 | - |
| tubbs_2017 | 17 (17) | station DVO | 43 | -26 | 0.0 | - | 0.0 | - |
| tubbs_2017 | 17 (17) | station median | 44 | -27 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | HRRR box >=6h | 27 | 0 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station ESPC2 | 43 | -16 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station PCPC2 | 25 | 2 | 10.9 | 32 % | 16.3 | 5 % |
| east_troublesome_2020 | 27 (27) | station WICC2 | 43 | -16 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station GNB | 28 | -1 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station 20V | 31 | -4 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station 0CO | 43 | -16 | 0.0 | - | 0.0 | - |
| east_troublesome_2020 | 27 (27) | station median | 29 | -2 | 0.0 | - | 0.0 | - |
| camp_2018 | 24 (None) | HRRR box >=6h | 24 | 0 | 0.0 | - | 0.0 | - |
| camp_2018 | 24 (None) | station JBGC1 | 24 | 0 | 0.0 | - | 0.0 | - |
| camp_2018 | 24 (None) | station CICC1 | 19 | 5 | 30.1 | 64 % | 57.8 | 14 % |
| camp_2018 | 24 (None) | station CSTC1 | 24 | 0 | 0.0 | - | 0.0 | - |
| camp_2018 | 24 (None) | station CIC | 12 | 12 | 78.2 | 167 % | 183.7 | 44 % |
| camp_2018 | 24 (None) | station OVE | 18 | 6 | 38.5 | 82 % | 71.3 | 17 % |
| camp_2018 | 24 (None) | station BAB | 13 | 11 | 75.1 | 160 % | 161.2 | 38 % |
| camp_2018 | 24 (None) | station median | 14 | 10 | 69.2 | 147 % | 130.9 | 31 % |

Late outside burn (from 17 h) and inside area burned, km2: eaton 362.9 / 48.6; almeda 81.2 / 1.8; palisades 44.5 / 80.1; marshall 0.0 / 16.7; tubbs 1.1 / 120.6; east 33.9 / 318.6; camp 46.9 / 421.4

Station coverage (share of run hours with a real reading): eaton: MWS 0.92, EMT 0.44, BUR 1.0, HNGC1 1.0, CEKC1 1.0, SRXC1 1.0; almeda: MFR 1.0, SIY 1.0, 3S8 1.0, BUCO3 1.0, SQFO3 1.0, ARFO3 1.0; palisades: SMO 1.0, VNY 1.0, LAX 1.0, MBUC1 0.56, TPGC1 1.0, BVRC1 1.0; marshall: BTAC2 1.0, CEKC2 1.0, ESPC2 1.0, BJC 0.64, BDU 1.0, EIK 0.64; tubbs: RSAC1 1.0, HWKC1 1.0, BGGC1 1.0, STS 0.55, O69 1.0, DVO 1.0; east: ESPC2 1.0, PCPC2 1.0, WICC2 1.0, GNB 1.0, 20V 1.0, 0CO 1.0; camp: JBGC1 1.0, CICC1 1.0, CSTC1 1.0, CIC 0.96, OVE 1.0, BAB 1.0

| alternative | Eaton | Almeda | Palisades | controls shift h (Marshall, Tubbs, ET) | lead |
|---|---|---|---|---|---|
| HRRR box >=6h | True | False | False | {'marshall_2021': 0, 'tubbs_2017': 0, 'east_troublesome_2020': 0} | False |
| station 0CO | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': -16} | False |
| station 20V | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': -4} | False |
| station 3S8 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station ARFO3 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BAB | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BDU | False | False | False | {'marshall_2021': -1, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BGGC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': -27, 'east_troublesome_2020': None} | False |
| station BJC | False | False | False | {'marshall_2021': -6, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BTAC2 | False | False | False | {'marshall_2021': -7, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BUCO3 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BUR | True | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station BVRC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station CEKC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station CEKC2 | False | False | False | {'marshall_2021': 0, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station CIC | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station CICC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station CSTC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station DVO | False | False | False | {'marshall_2021': None, 'tubbs_2017': -26, 'east_troublesome_2020': None} | False |
| station EIK | False | False | False | {'marshall_2021': -5, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station EMT | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station ESPC2 | False | False | False | {'marshall_2021': -6, 'tubbs_2017': None, 'east_troublesome_2020': -16} | False |
| station GNB | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': -1} | False |
| station HNGC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station HWKC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': 9, 'east_troublesome_2020': None} | False |
| station JBGC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station LAX | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station MBUC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station MFR | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station MWS | True | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station O69 | False | False | False | {'marshall_2021': None, 'tubbs_2017': -27, 'east_troublesome_2020': None} | False |
| station OVE | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station PCPC2 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': 2} | False |
| station RSAC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': 5, 'east_troublesome_2020': None} | False |
| station SIY | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station SMO | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station SQFO3 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station SRXC1 | True | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station STS | False | False | False | {'marshall_2021': None, 'tubbs_2017': 6, 'east_troublesome_2020': None} | False |
| station TPGC1 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station VNY | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': None} | False |
| station WICC2 | False | False | False | {'marshall_2021': None, 'tubbs_2017': None, 'east_troublesome_2020': -16} | False |
| station median | True | False | False | {'marshall_2021': -3, 'tubbs_2017': -27, 'east_troublesome_2020': -2} | False |

Pass line (proposal item 4): no lead -> drop the event-end framing; the late over-burn points at fuel moisture/curing or suppression (no data in this model)
