"""EXP-2026-009: do roofs, roads and NLCD line up with the July 2020 photo, and where do the hard cells go wrong? 12 Dec 2026, spent points only.

python results/wui/v1c_sizing/alignment.py <data_root>      (from the repo root)
"""
import csv,sys,numpy as np,rasterio; sys.path[:0]=[".","scripts"]
import wui_build as B; from firesim import wui_map as W; import wui_v1b_score as Q
A=B.Area(sys.argv[1]); N,L=A.load("naip"),A.load("lidar"); nl=A.w+"/nlcd/annual_nlcd_"; imp=A.same_grid(nl+"fctimp_2019_clip.tif"); imp=np.where(imp<=100,imp,0)/100.; lc=A.same_grid(nl+"lndcov_2019_clip.tif")
roof=np.nan_to_num(L["roof"]).astype(float); rl=np.nan_to_num(L["roof_lidar"]).astype(float); road,_=B.road_share(A); nd=N["ndvi"]; bt=A.in10&np.isin(W.up(lc),(22,23,24))&np.isfinite(nd)
bt[:4]=bt[-4:]=False; bt[:,:4]=bt[:,-4:]=False; r,c=np.where(bt); cor=lambda a,b:np.corrcoef(a,b)[0,1]; v=nd[r,c]; bare=np.nan_to_num(N["bare"])[r,c]
for nm,a in (("roof (all)",roof),("lidar roof",rl),("TIGER road",road),("NLCD imp 30 m",W.up(imp))):
    G={(dy,dx):cor(a[r+dy,c+dx],v) for dy in range(-3,4) for dx in range(-3,4)}; b=min(G,key=G.get); print(f"{nm}: NDVI correlation at no shift {G[0,0]:.3f}; strongest {G[b]:.3f} at (rows,cols) {b}; plus/minus 1:",{k:round(G[k],3) for k in ((-1,0),(1,0),(0,-1),(0,1))})
print("roof vs lidar roof shares built-up",roof[bt].mean().round(3),rl[bt].mean().round(3),"road",road[bt].mean().round(3),"imp",W.up(imp)[bt].mean().round(3), "NAIP bare share",bare.mean().round(3),"bare cut",float(N["cut"]))
K=list(csv.DictReader(open("results/wui/v1b/key.csv"))); Z={q["id"]:q["cover"] for q in csv.DictReader(open("results/wui/v1b/labels.csv"))}; y=np.array([Z[k["id"]] for k in K]); seen=y!="X"
w=Q.weights([k["stratum"] for k in K],np.array([float(k["stratum_cells"]) for k in K]),seen); rr=np.array([int(k["row"]) for k in K]); cc=np.array([int(k["col"]) for k in K]); b=seen&bt[rr,cc]
print("photo shares of built-up land by area:",{k:round(float(w[b&(y==k)].sum()/w[b].sum()),3) for k in "RPGSTOBW"})
paved=W.place_paved(imp,roof,nd,road); tot=roof+paved
for k in "RPGTB":
    s=b&(y==k); q=lambda a:np.round(np.percentile(a[rr[s],cc[s]],[25,50,75]),2).tolist(); print("photo",k,s.sum(),"roof",q(roof),"road",q(road),"30 m imp",q(W.up(imp)),"NDVI",q(nd),"roof+paved",q(tot),"hard",int((tot[rr[s],cc[s]]>=.5).sum()))
# shift test on labels
for a,t,nm in ((roof,"R","roof share at photo-roof points"),(road,"P","road share at photo-pavement points")):
    s=b&(y==t); G={(dy,dx):a[rr[s]+dy,cc[s]+dx].mean() for dy in range(-2,3) for dx in range(-2,3)}; m=max(G,key=G.get); print(nm,"no shift",round(G[0,0],3),"best",m,round(G[m],3))
