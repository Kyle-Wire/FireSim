import math, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H=lambda p:-(p*math.log2(p)+(1-p)*math.log2(1-p))
# name, area ratio, AUC, house bits, base-rate bits, expected lost, recorded, source
F=[("Marshall",0.83,0.879,0.280,H(1196/14194),1239,1196,"A55 8 seeds"),
   ("Tubbs",None,0.775,0.665,0.629,7379,5185,"EC-R1 eval 1, 17 h"),
   ("Camp",0.51,0.711,1.821,0.993,8640,16493,"EC-R1 eval 1, 17 h"),
   ("Palisades",1.39,0.662,1.262,0.793,2449,6845,"EC-R1 eval 1, 17 h"),
   ("E. Troublesome",0.44,0.530,0.808,H(618/5648),73,618,"A55 8 seeds"),
   ("Almeda",1.85,0.428,0.808,H(2402/14976),2126,2402,"A55 8 seeds"),
   ("Eaton",1.84,0.368,1.573,0.595,28306,9419,"EC-R1 eval 1, 17 h")]
names=[f[0] for f in F]; y=range(len(F))[::-1]
fig,ax=plt.subplots(1,3,figsize=(15,5.6),sharey=True)
c_bad="#c0392b"; c_ok="#2e86c1"; c_mid="#7f8c8d"
# panel 1 area ratio
for yi,f in zip(y,F):
    if f[1] is None: ax[0].text(1.6,yi,"no timed outline",ha="center",va="center",color=c_mid,fontsize=9); continue
    col=c_ok if abs(math.log(f[1]))<=math.log(1.25) else c_bad
    ax[0].plot([1,f[1]],[yi,yi],color=col,lw=2); ax[0].plot(f[1],yi,"o",color=col,ms=9)
    ax[0].text(f[1]*(1.12 if f[1]>1 else 0.89),yi,f"{f[1]:.2f}x",va="center",ha="left" if f[1]>1 else "right",fontsize=10)
ax[0].set_xscale("log"); ax[0].set_xlim(0.3,3.2); ax[0].axvline(1,color="k",lw=1)
ax[0].axvspan(0.8,1.25,color=c_ok,alpha=.08); ax[0].set_xticks([0.33,0.5,1,2,3]); ax[0].set_xticklabels(["⅓","½","1","2","3"])
ax[0].set_title("Burned area, model ÷ mapped\n(shaded = within ×1.25)",fontsize=11)
# panel 2 AUC
for yi,f in zip(y,F):
    col=c_ok if f[2]>=0.7 else (c_mid if f[2]>=0.55 else c_bad)
    ax[1].plot([0.5,f[2]],[yi,yi],color=col,lw=2); ax[1].plot(f[2],yi,"o",color=col,ms=9)
    ax[1].text(f[2]+(0.012 if f[2]>=0.5 else -0.012),yi+0.25,f"{f[2]:.2f}",ha="center",fontsize=10)
ax[1].axvline(0.5,color="k",lw=1); ax[1].text(0.5,-0.9,"coin flip",ha="center",fontsize=9)
ax[1].set_xlim(0.3,0.95); ax[1].set_title("Which houses burn: ranking (AUC)\n(below 0.5 = backwards)",fontsize=11)
# panel 3 expected vs recorded houses lost
for yi,f in zip(y,F):
    r=f[5]/f[6]; col=c_ok if 0.8<=r<=1.25 else c_bad
    ax[2].plot([1,r],[yi,yi],color=col,lw=2); ax[2].plot(r,yi,"o",color=col,ms=9)
    ax[2].text(r*(1.12 if r>1 else 0.89),yi,f"{f[5]:,} vs {f[6]:,}",va="center",ha="left" if r>1 else "right",fontsize=9)
ax[2].set_xscale("log"); ax[2].set_xlim(0.05,12); ax[2].axvline(1,color="k",lw=1); ax[2].axvspan(0.8,1.25,color=c_ok,alpha=.08)
ax[2].set_xticks([0.1,0.5,1,2,5,10]); ax[2].set_xticklabels(["0.1","½","1","2","5","10"])
ax[2].set_title("Houses lost, model expects ÷ recorded",fontsize=11)
ax[0].set_yticks(list(y)); ax[0].set_yticklabels(names,fontsize=11)
from matplotlib.ticker import NullFormatter
for a in (ax[0],ax[2]): a.xaxis.set_minor_formatter(NullFormatter())
for a in ax: a.spines[["top","right"]].set_visible(False); a.set_ylim(-1.3,len(F)-0.4)
fig.suptitle("FireSim today (M5) on its 7 practice (DEV) fires: three separate misses",fontsize=14,fontweight="bold",x=0.01,ha="left")
fig.text(0.01,0.005,"Sources: FireSim results/a55_rehearsal (Marshall, East Troublesome, Almeda; 8 seeds, full run) and results/ember_cal/run1 eval 1 (Camp, Tubbs, Eaton, Palisades; seeds 0-1, first 17 h).\n"
 "Data gaps: Tubbs has no timed outline; Camp and Tubbs runs are 17 h only; Almeda has 1 of 4 seeds alive in the fast-loop set.",fontsize=8,color="#555")
plt.tight_layout(rect=(0,0.03,1,0.93)); plt.savefig("46_m5_scorecard.png",dpi=150)
for f in F: print(f[0], "house bits %.3f vs base-rate %.3f"%(f[3],f[4]))
