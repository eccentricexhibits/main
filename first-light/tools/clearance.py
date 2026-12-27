"""How close does the camera come to any model surface? clearance.py fmt from to [step in frames]"""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys, os; sys.path[:0]=[ROOT+"/film",ROOT+"/engine"]
import numpy as np, fl, film
f=sys.argv[1]; a,b=float(sys.argv[2]),float(sys.argv[3]); st=int(sys.argv[4]) if len(sys.argv)>4 else 1; F=fl.FORMATS[f].scaled(.08); D={}; now=[0.]; old=fl.Model.draw
import ctypes as C, subprocess
def near_lib():
    so = os.path.abspath("build/clearance.so"); src = ROOT+"/tools/clearance.cpp"
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-o", so, src], check=True)
    return so
Lb=C.CDLL(near_lib()); q=lambda a: a.ctypes.data_as(C.c_void_p)
def draw(self,fr,cam,W,*k,**kw):
    o=np.zeros(2,np.float32); xf=np.ascontiguousarray(self.xf,np.float32); vis=np.ascontiguousarray(self.vis,np.int32); Lb.near_(q(self.V),q(self.I),q(self.pb),self.n,q(xf),q(vis),q(o)); D.setdefault(now[0],[]).append((float(o[0]),self.names[int(o[1])])); return self
fl.Model.draw=draw
for m_ in ('bloom','points','sky','sprites','shell','mix','scale','add','clear'):
    if hasattr(fl.Frame,m_): setattr(fl.Frame,m_,lambda s,*a,**k: s)
R=[]
for n in range(int(round(a*F.fps)),int(round(b*F.fps)),st):
    now[0]=n/F.fps; film.compose(F,n/F.fps)
    if now[0] in D: R.append((now[0],)+min(D[now[0]]))
R=np.array([(t,d) for t,d,_ in R]),[n for *_,n in R]; m=R[0]; print(f"{f} {a}-{b}: closest {m[:,1].min():.2f} at {m[m[:,1].argmin(),0]:.2f}s ({R[1][int(m[:,1].argmin())]}); below 0.3:",sorted({(round(float(t),1),R[1][i]) for i,(t,d) in enumerate(m) if d<.3})[:14],flush=True)
