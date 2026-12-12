"""EXP-2026-009 sizing, run 12 Dec 2026 after the amendment 4 rebuild (13fc0db) and before any draw. It stopped the draw.

python results/wui/v1c_sizing/size_on_v1b_points.py      (from the repo root)
The 390 spent points of EXP-2026-008, read on the map before (978325d) and after amendment 4: map_at_v1b_points.csv holds both classes and the
new green flag per point. Orchard counts as grass on both sides, trees and shrub are merged. Used only to size a new check, never to set a rule.
"""
import csv,sys,os,numpy as np
sys.path[:0]=[".","scripts"]; from firesim import wui_map as W; import wui_v1b_score as Q
P={r["id"]:r for r in csv.DictReader(open("results/wui/v1c_sizing/map_at_v1b_points.csv"))}
CO={}
for k,v in dict(T=(W.S3,W.S4,W.FOREST),S=(W.S1,W.S2),G=(W.T1,W.T2,W.T3,W.A2,W.A1),R=(W.ROOF,),P=(W.PAVED,),W=(W.WATER,)).items():
    for c in v: CO[c]=k
K=[k for k in csv.DictReader(open("results/wui/v1b/key.csv"))]; L={r["id"]:r for r in csv.DictReader(open("results/wui/v1b/labels.csv"))}
y=np.array([L[k["id"]]["cover"] for k in K]); g=np.array([L[k["id"]]["green"] for k in K]); seen=y!="X"; w=Q.weights([k["stratum"] for k in K],np.array([float(k["stratum_cells"]) for k in K]),seen)
y=np.where(y=="O","G",y); ym=np.where(y=="S","T",y); ids=[k["id"] for k in K]; built=np.array([k["built_up_nlcd22_24"]=="1" for k in K]); strip=np.array([k["bear_creek_50m"]=="1" for k in K]); st=np.array([k["stratum"] for k in K])
rng=np.random.default_rng(1)
for nm,a in (("before","class_978325d"),("after","class_13fc0db")):
    m=np.array([CO.get(int(P[c][a]),"?") for c in ids]); mm=np.where(m=="S","T",m); u=seen&(m!="?"); mg=np.array([P[c]["green_13fc0db"]=="1" for c in ids])
    T={"overall":(u,mm==ym),"built-up overall":(u&built,mm==ym),"town grass users":(u&built&(m=="G"),m==y),"woody users":(u&(m=="S"),mm==ym),"grass users":(u&(m=="G"),m==y),"grass producers":(u&(y=="G"),m==y),"strip":(u&(st=="strip"),mm==ym),
       "roof users":(u&(m=="R"),m==y),"pavement users":(u&(m=="P"),m==y),"pavement producers":(u&(y=="P"),m==y),"hard users":(u&np.isin(m,["R","P"]),np.isin(y,["R","P"])),"hard producers, built-up":(u&built&np.isin(y,["R","P"]),np.isin(m,["R","P"])),"hard users away from town":(u&~built&np.isin(m,["R","P"]),np.isin(y,["R","P"]))}
    print("==",nm)
    for k,(s,ok) in T.items():
        i=np.flatnonzero(s); b=[Q.rate(ok[j],w[j]) for j in (rng.choice(i,len(i)) for _ in range(1500))]; print(f"{k:28s} n={s.sum():3d} area={Q.rate(ok[s],w[s]):.3f} [{np.nanpercentile(b,2.5):.2f}-{np.nanpercentile(b,97.5):.2f}] plain={ok[s].mean():.3f}")
    gd=u&built&np.isin(m,["G","S"])&np.isin(y,["G","S"])&np.isin(g,["g","d"]); print("green/dry usable",gd.sum(),"right",(gd&(mg==(g=="g"))).sum())
    if nm=="after": rate=gd.sum()/(seen&built&np.isin(m,["G","S"])).sum(); print("usable share of built-up grass/woody map points",round(rate,3))
