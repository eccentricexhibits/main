"""Harmonized Landsat Sentinel-2 tiles from NASA GIBS.  landsat.py name south north west east tiles L30:2023-02-27 S30:2023-02-27 ..."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import subprocess,concurrent.futures as cf,os,sys
n,la0,la1,lo0,lo1=sys.argv[1],*map(float,sys.argv[2:6]); N=int(sys.argv[6]); dates=sys.argv[7:]; os.makedirs(f"assets/hls/{n}",exist_ok=True)
def job(a):
    L,d,i,j=a; fn=f"assets/hls/{n}/{L}_{d}_{i}_{j}.png"
    if os.path.exists(fn) and os.path.getsize(fn)>1000: return "have"
    a1=la1-(la1-la0)*i/N; a0=la1-(la1-la0)*(i+1)/N; o0=lo0+(lo1-lo0)*j/N; o1=lo0+(lo1-lo0)*(j+1)/N
    r=subprocess.run(["curl","-sS","-m","80","--retry","2","-o",fn,"-w","%{http_code}",f"https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=HLS_{L}_Nadir_BRDF_Adjusted_Reflectance&CRS=EPSG:4326&BBOX={a0},{o0},{a1},{o1}&WIDTH=2048&HEIGHT=2048&FORMAT=image/png&TIME={d}"],capture_output=True,text=True); return r.stdout
J=[(x.split(":")[0],x.split(":")[1],i,j) for x in dates for i in range(N) for j in range(N)]
with cf.ThreadPoolExecutor(8) as ex: R=list(ex.map(job,J))
print({r:R.count(r) for r in set(R)})
