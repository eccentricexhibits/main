"""spark.py film w h fps [from to]: places where a single frame differs from both the frame before and the one after (small flashes, dropouts)"""
import sys,subprocess,numpy as np
f,w,h,fps=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); a=float(sys.argv[5]) if len(sys.argv)>5 else 0; b=float(sys.argv[6]) if len(sys.argv)>6 else 600
p=subprocess.Popen(["ffmpeg","-v","error","-threads","2","-ss",str(a),*(["-f","concat","-safe","0"] if f.endswith(".txt") else []),"-i",f,"-t",str(b-a),"-map","0:v:0","-vf",f"scale={w}:{h}:flags=area","-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE); B=6; H,W=h//B,w//B; q=[]; R=[]; n=0
def rd():
    x=p.stdout.read(w*h); return None if len(x)<w*h else np.frombuffer(x,np.uint8).reshape(h,w).astype(np.int16)
while (x:=rd()) is not None:
    q.append(x); n+=1
    if len(q)==3:
        l,m,r=q; up=m-np.maximum(l,r); dn=np.minimum(l,r)-m; o=np.maximum(np.maximum(up,dn),0)[:H*B,:W*B].reshape(H,B,W,B).sum((1,3)); k=int(o.argmax()); R.append((int(o.flat[k]),n-2,(k%W)*B+B//2,(k//W)*B+B//2,int(o.sum()))); q.pop(0)
R=np.array(R); print("frames",n); base=np.array([np.median(R[max(0,i-24):i+25,0]) for i in range(len(R))]); s=R[:,0]-base; o=np.argsort(-s)[:40]
for i in sorted(o): print(f"{a+R[i,1]/fps:8.3f} s  block sum {R[i,0]:5d} (usual {base[i]:.0f})  at {R[i,2]},{R[i,3]}  whole frame {R[i,4]}")
