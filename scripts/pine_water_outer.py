"""EXP-2026-031 sensitivity (report only, decided after the main read and disclosed as such): the edge reads of EXP-027 (Jones) and
EXP-031 (Wharton) on the OUTER boundary only (holes in the outline filled), because the D375 outlines have unburned holes along rivers
whose inner edges cannot grow past. Same tables, same gate; nothing else changes."""
import sys, json, numpy as np
sys.path.insert(0,'scripts'); import os; sys.path.insert(0, os.environ.get('GRIDZIP', '../gridzip-lab'))
from scipy import ndimage
import pandas as pd
import pine_m5_score as S
from physlib import residuals as PR
for fire, key, tab in [("jones",("07:47Z 23 Apr",375),"exp027_edge.csv"),("wharton22",("05:54Z 20 Jun",375),"exp031_edge.csv")]:
    S.use(fire); outl,T=S.outlines(); o=outl[key][0]
    filled=ndimage.binary_fill_holes(o); outer=filled & ~ndimage.binary_erosion(filled)
    df=pd.read_csv('results/pinelands/'+tab)
    c=np.floor((df.x_utm18-T[2])/T[0]).astype(int); r=np.floor((df.y_utm18-T[5])/T[4]).astype(int)
    m=outer[r,c]; d=df[m]
    print(fire,'points',len(df),'outer',int(m.sum()),'water share all/outer',round((df.kind=='water').mean(),3),round((d.kind=='water').mean(),3),
          'stop water/open outer',round(1-d[d.kind=='water'].grew.mean(),3),round(1-d[d.kind=='open'].grew.mean(),3))
    out='results/pinelands/exp031_outer_'+fire+'_outer.csv'; d.to_csv(out,index=False)
    meta=json.load(open('results/pinelands/'+tab.replace('.csv','.meta.json'))); json.dump(meta,open(out.replace('.csv','.meta.json'),'w'))
    g=PR.gate(PR.load(out)); print({k:(round(v['rho'],3),v['fam_p'],round(v.get('gain',float('nan')),3),v['status']) for k,v in g['inputs'].items()}, g['groups'], g['planted_power'])
    json.dump(g,open('results/pinelands/exp031_outer_'+fire+'_outer_gate.json','w'),default=float)
