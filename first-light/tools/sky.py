"""The Milky Way: NASA Goddard's Deep Star Maps 2020 (from ESA's Gaia), as textures."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys,time; sys.path.insert(0,ROOT+"/engine")
import numpy as np, OpenEXR, fl, cv2
t=time.time(); f=OpenEXR.File("assets/sky/milkyway_16k.exr"); ch=f.channels(); print(list(ch.keys()), time.time()-t)
a=ch["RGB"].pixels if "RGB" in ch else np.dstack([ch[k].pixels for k in "RGB"]); a=a.astype(np.float32); print(a.shape,a.dtype,a.mean((0,1)),np.percentile(a[::16,::16],[1,50,99,99.9]),a.max())
fl.make_tex("milkyway",cv2.resize(a,(8192,4096),interpolation=cv2.INTER_AREA),fmt=1,wrap=True,force=True); print("8k done",time.time()-t)
fl.make_tex("milkyway16",a,fmt=1,wrap=True,force=True); print("16k done",time.time()-t)
