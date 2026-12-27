"""Shimmer test: three consecutive full-size frames, motion removed with optical flow; shows the spot where most is left over. flicker.py fmt out.jpg t1,t2,..."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys; sys.path[:0]=[ROOT+"/film",ROOT+"/engine"]
import numpy as np, cv2, fl, film, time
F=fl.FORMATS[sys.argv[1]]; dt=1/F.fps; rows=[]; yy,xx=np.mgrid[0:F.H,0:F.W].astype(np.float32)
for t in map(float,sys.argv[3].split(",")):
    t=round(t*F.fps)/F.fps; I=[]
    for i in (-1,0,1): A=film.compose(F,t+i*dt); I.append(fl.to_rgb8(A,fl.grade(F,expo=1.,frame=0,grain=0.)).copy())
    g=[cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in I]; d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); W=[]
    for j in (0,2): f=d.calc(g[1],g[j],None); f=cv2.GaussianBlur(f,(0,0),6); W.append(cv2.remap(I[j].astype(np.float32),xx+f[...,0],yy+f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)); mv=np.percentile(np.hypot(f[...,0],f[...,1]),[50,99])
    r=np.abs(I[1].astype(np.float32)-.5*(W[0]+W[1])).max(2); m=24; r[:m]=r[-m:]=0; r[:,:m]=r[:,-m:]=0
    e=cv2.blur(r,(160,120)); y,x=np.unravel_index(e.argmax(),e.shape); y=int(np.clip(y,150,F.H-150)); x=int(np.clip(x,200,F.W-200)); s=np.s_[y-150:y+150,x-200:x+200]
    print(f"t={t:.2f} moves {mv[0]:.1f}/{mv[1]:.1f} px a frame; left over: mean {r.mean():.2f}, 99.9% {np.percentile(r,99.9):.0f}, worst patch {e.max():.1f} at {x},{y}",flush=True)
    row=np.hstack([*(i[s] for i in I),np.repeat(np.clip(r[s]*6,0,255).astype(np.uint8)[...,None],3,2)]); rows.append(cv2.putText(row.copy(),f"{t:.1f}",(6,22),cv2.FONT_HERSHEY_SIMPLEX,.7,(255,220,90),1,cv2.LINE_AA))
cv2.imwrite(sys.argv[2],np.vstack(rows)[...,::-1],[1,88])
