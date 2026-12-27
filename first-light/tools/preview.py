"""Small complete render of the film, every frame: preview.py part from to [scale]. Also logs brightness and frame-to-frame change for glitch hunting."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys, os, time, subprocess; sys.path[:0]=[ROOT+"/film",ROOT+"/engine"]
import numpy as np, cv2, fl, film
k,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); F=fl.FORMATS[sys.argv[5] if len(sys.argv)>5 else "wide"].scaled(float(sys.argv[4]) if len(sys.argv)>4 else .25); n0,n1=int(round(a*F.fps)),int(round(b*F.fps)); p=f"out/prev/{k}"
e=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{F.W}x{F.H}","-r",str(F.fps),"-i","-","-c:v","libx264","-preset","veryfast","-crf","18","-threads","2","-pix_fmt","yuv420p","-g","48",p+".mp4"],stdin=subprocess.PIPE); S=[]; P=None; t0=time.time()
for n in range(n0,n1):
    I=fl.to_rgb8(film.compose(F,n/F.fps),film.grading(F,n)); e.stdin.write(I.tobytes()); g=cv2.resize(I,(192,108) if not F.dome else (144,144),interpolation=cv2.INTER_AREA).astype(np.float32); S.append((n/F.fps,g.mean(),0 if P is None else np.abs(g-P).mean(),0 if P is None else np.abs(g-P).max(),fl.L.fl_nbad())); P=g
    if (n-n0)%480==479: np.save(p+".npy",np.array(S)); print(f"{n/F.fps:.0f}s {(time.time()-t0)/(n-n0+1):.3f} s/frame",flush=True)
e.stdin.close(); e.wait(); np.save(p+".npy",np.array(S)); print("DONE",flush=True)
