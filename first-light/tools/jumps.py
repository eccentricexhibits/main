"""Look at every frame of a finished film for faults that last only a frame or two.
  jumps.py film.mp4 384 216 24      width, height, frames per second; a .txt file lists several films (ffmpeg concat format)
Prints (second, change, usual change) for sudden changes, and the ten-second seams that stand out. The flash at 545.8 s is meant to be there."""
import sys,subprocess,numpy as np
f,w,h,fps=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); p=subprocess.Popen(["ffmpeg","-v","error","-threads","2",*(["-f","concat","-safe","0"] if f.endswith(".txt") else []),"-i",f,"-map","0:v:0","-vf",f"scale={w}:{h}:flags=area","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE); D=[]; M=[]; q=None
while True:
    b=p.stdout.read(w*h*3)
    if len(b)<w*h*3: break
    a=np.frombuffer(b,np.uint8).astype(np.int16); M.append(a.mean())
    if q is not None: D.append(np.abs(a-q).mean())
    q=a
D=np.array(D); n=len(D)+1; print("frames",n); med=np.array([np.median(D[max(0,i-8):i+9]) for i in range(len(D))]); r=(D-med)/(med+.15)
big=[i for i in np.argsort(-r) if r[i]>1.2][:40]; print("sudden:",[(round(float(i+1)/fps,2),round(float(D[i]),2),round(float(med[i]),2)) for i in sorted(big)])
s=[(k,D[k*10*fps-1],med[k*10*fps-1]) for k in range(1,60) if k*10*fps<=len(D)]; print("seams above their surroundings:",[(10*k,round(float(a),2),round(float(m),2)) for k,a,m in s if a>1.35*m+.1])
