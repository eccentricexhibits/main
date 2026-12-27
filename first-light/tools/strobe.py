"""strobe.py film w h fps: finds shapes that change at random from picture to picture. In smooth motion the change over two pictures is larger than over one; in random flicker it is the same."""
import sys,subprocess,numpy as np,cv2
f,w,h,fps=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); p=subprocess.Popen(["ffmpeg","-v","error","-threads","2","-i",f,"-map","0:v:0","-vf",f"scale={w}:{h}:flags=area","-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE); B=12; H,W=h//B,w//B; q=[]; A1=[]; A2=[]
while len(b:=p.stdout.read(w*h))==w*h:
    x=cv2.GaussianBlur(np.frombuffer(b,np.uint8).reshape(h,w).astype(np.float32),(0,0),1.6); q.append(x)
    if len(q)==3:
        g=lambda a,b:np.abs(a-b)[:H*B,:W*B].reshape(H,B,W,B).mean((1,3)); A1.append((g(q[0],q[1])+g(q[1],q[2]))/2); A2.append(g(q[0],q[2])); q.pop(0)
A1=np.array(A1); A2=np.array(A2); n=len(A1); s=fps//2; print(n+2,"frames"); R=[]
for i in range(0,n-s,s):
    a=A1[i:i+s].mean(0); b=A2[i:i+s].mean(0); r=np.where(a>1.2,b/np.maximum(a,1e-6),9); bad=(r<1.35); R.append((i/fps,float((a*bad).sum()),int(bad.sum()),float(a.max()),*(np.unravel_index(np.argmax(a*bad),a.shape))))
R=sorted(R,key=lambda r:-r[1])[:45]
for r in sorted(R): r[1]>0 and print(f"  {r[0]:6.1f} s  random change {r[1]:7.1f} in {r[2]:3d} blocks (largest change {r[3]:.1f}) strongest at x {(r[5]+.5)*B/w:.2f} y {(r[4]+.5)*B/h:.2f}")
