"""Find one-frame glitches: a frame whose change from its neighbours is far above the changes around it."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import numpy as np, sys
for p in sys.argv[1:]:
    S=np.load(p); t,m,d,x,b=S.T; n=len(t); bad=[]
    for i in range(3,n-3):
        around=np.r_[d[max(1,i-9):i],d[i+1:i+10]]; ref=np.median(around); mx=np.sort(around)[-3]
        if d[i]>max(2.2*ref,1.35*mx)+.12: bad.append((round(t[i],3),round(d[i],2),round(ref,2)))
    j=np.diff(m); k=np.flatnonzero(np.abs(j)>np.maximum(.8,.05*m[1:])); print(p,f"{t[0]:.0f}-{t[-1]:.1f}s, {n} frames; bad pixels {int(b.sum())}; sudden changes: {len(bad)}",bad[:40]); print("  brightness jumps:",[(round(t[i+1],2),round(m[i],1),round(m[i+1],1)) for i in k][:30]); print("  brightest second",round(t[m.argmax()],1),round(m.max(),1),"mean level",round(m.mean(),1))
