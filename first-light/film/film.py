"""FIRST LIGHT, the whole film as one timeline, and the renderer that writes it out in pieces that can be resumed.

  film.py frame  <format> <seconds> out.png [scale]        one frame
  film.py sheet  out.jpg <scale> <from> <to> <step> [fmt]  contact sheet of the timeline
  film.py render <format> [from] [to]                      write every missing segment (10 s each) to $FL_OUT/<format>/
  film.py farm   <format> [workers] [from] [to]            the same with one worker per processor core, about twice as fast
  film.py join   <format>                                  join the segments into one silent master
"""
import sys, os, time, subprocess, threading, queue
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine")]
import numpy as np, fl
import act1, act2, act3, act4, act5
DUR = 600.0
SEG = 10.0
OUT = os.environ.get("FL_OUT", fl.SCR+"/out")
# (scene, function, start, end, seconds of dissolve at its head, arguments, seconds into the scene at which it starts)
SHOTS = [
    ("ground",      act1.ground,      0.0,   22.4, 0.0, {}, 0.0),
    ("moonrise",    act1.moonrise,    20.2,  31.6, 2.2, {}, 0.0),
    ("andromeda",   act1.andromeda,   30.0,  51.4, 1.6, {}, 0.0),
    ("orbit",       act1.orbit,       49.6,  99.6, 1.8, {}, 0.0),
    ("launch",      act2.launch,      99.6,  130.6, 0.0, {}, 0.0),
    ("release",     act2.release,     129.0, 160.6, 1.6, {}, 0.0),
    ("flaw",        act2.flaw,        159.2, 169.6, 1.4, {}, 0.0),
    ("optics",      act2.optics,      167.8, 180.0, 1.8, {"U": 12.0}, 0.0),
    ("repair",      act2.repair,      179.0, 193.4, 1.0, {"U": 15.0}, 0.0),
    ("firstlight",  act2.firstlight,  191.6, 207.4, 1.8, {}, 0.0),
    ("jupiter",     act3.jupiter,     205.6, 217.8, 1.8, {}, 0.0),
    ("saturn",      act3.saturn,      216.0, 227.6, 1.8, {}, 0.0),
    ("pillars",     act3.pillars,     225.4, 256.8, 2.2, {"U": 31.4}, 0.0),
    ("cosmos",      act3.cosmos,      255.0, 266.8, 1.8, {}, 0.0),
    ("hole",        act3.hole,        265.0, 278.6, 1.8, {}, 0.0),
    ("deepfield",   act3.deepfield,   276.8, 317.8, 1.8, {}, 0.0),
    ("stretch",     act3.stretch,     316.0, 340.6, 1.8, {}, 0.0),
    ("ariane",      act4.ariane,      340.6, 353.4, 0.0, {}, 0.0),
    ("farewell",    act4.farewell,    352.0, 366.4, 1.4, {}, 0.0),
    ("unfold",      act4.unfold,      364.8, 399.4, 1.6, {}, 0.0),
    ("gold",        act4.gold,        397.9, 421.6, 1.5, {}, 0.0),
    ("smacs",       act4.smacs,       419.8, 441.8, 1.8, {}, 0.0),
    ("pillars_webb", act3.pillars_webb, 440.0, 466.0, 1.8, {}, 0.0),
    ("cliffs",      act4.cliffs,      464.2, 490.4, 1.8, {}, 0.0),
    ("wasp",        act4.wasp,        488.6, 510.4, 1.8, {}, 0.0),
    ("momz",        act4.momz,        508.6, 526.0, 1.8, {}, 0.0),
    ("still",       act5.still,       524.6, 531.0, 1.4, {}, 0.0),
    ("webb_still",  act5.webb_still,  529.6, 535.4, 1.4, {}, 0.0),
    ("roman",       act5.roman,       534.0, 542.4, 1.4, {}, 0.0),
    ("forge",       act5.forge,       541.0, 549.8, 1.4, {}, 0.0),
    ("ashes",       act5.ashes,       548.2, 559.8, 1.6, {}, 0.0),
    ("last",        act5.last,        558.2, 568.4, 1.6, {}, 0.0),
    ("credits",     act5.credits,     566.2, 600.0, 2.2, {}, 0.0),
]
# brightness of the whole picture over time: (second, level); straight lines between, eased
FADES = [(0, 0), (3.0, 1), (97.6, 1), (99.5, 0), (99.7, 0), (102.2, 1), (338.6, 1), (340.5, 0), (340.7, 0), (343.2, 1), (596.2, 1), (599.3, 0), (600, 0)]
def level(t):
    for (a, x), (b, y) in zip(FADES, FADES[1:]):
        if a <= t <= b: return x+(y-x)*fl.smooth(a, b, t) if x != y else x
    return 0.0
_F = {}
# moments when things move so fast that they would jump across a big screen: (from, to, samples (a number, or a rule for every moment), how much of a frame the shutter stays open; a film camera has one half)
FAST = {"wide": [(110.4, 118.4, 3, .32), (278.7, 287.8, 8, .5), (509.4, 516.8, 6, .5), (545.9, 548.9, 6, .5)]}
FAST["imax"] = FAST["wide"]; FAST["dome"] = [(278.7, 287.8, 7, .5), (509.4, 516.8, lambda t: 10 if t < 512.4 else 5, .5), (545.9, 548.9, 5, .5)]          # the dome sees the launch from further away
_C = {}
def compose(f, t):
    """The picture at time t (linear light, exposure applied), with motion blur where it is needed."""
    for a, b, n, o in FAST[f.name]:
        if a < t < b:
            n = n(t) if callable(n) else n; h = o*fl.smooth(a, a+.6, t)*(1-fl.smooth(b-.6, b, t))/f.fps; C = _C.setdefault(f.name+str(f.W), fl.Frame(f)); C.clear()
            fl.OPEN[0] = h/n
            for i in range(n): fl.SUB[:] = i, n; A = moment(f, t+((i+.5)/n-.5)*h); C.add(A, 1, 1/n)
            fl.SUB[:] = 0, 1; fl.OPEN[0] = 0.; return C
    return moment(f, t)
def moment(f, t):
    """The picture at one instant."""
    if f.name+str(f.W) not in _F: _F[f.name+str(f.W)] = (fl.Frame(f), fl.Frame(f))
    A, B = _F[f.name+str(f.W)]; live = []
    for s in SHOTS:
        if s[2] <= t < s[3]:
            w = fl.smooth(s[2], s[2]+s[4], t) if s[4] > 0 else 1.0
            live = ([] if w >= 1 else live)+[(s, w)]
    A.clear(); first = True; lv = level(t)
    if lv <= 0: return A
    for s, w in live:
        if w <= 0: continue
        T = A if first else B; T.clear() if not first else None; g = s[1](T, f, t-s[2]+s[6], **s[5]) or {}; e = g.get("expo", 1.0)
        if first: A.scale(e*(w*w if w < 1 and len(live) == 1 else 1.0)) if e != 1 or (w < 1 and len(live) == 1) else None; first = False
        else: A.mix(B, w, e)
    if lv < 1: A.scale(lv*lv)                                                      # fades are even to the eye, not to a light meter
    return A
def grading(f, n): return fl.grade(f, expo=1.0, frame=n, grain=.0035)
ENC = {"wide": ["-crf", "15.5"], "imax": ["-crf", "15.5"], "dome": ["-crf", "16.5"]}
VBV = {"wide": 150000, "imax": 180000, "dome": 220000}                             # kbit/s: the ceiling, so that players keep up with the busiest seconds
def encoder(f, path):
    x = os.environ.get("FL_X265", "")+"aq-mode=3:aq-strength=0.9:sao=0:deblock=-2,-2:psy-rd=1.6:keyint=%d:min-keyint=1:open-gop=0:log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited:vbv-maxrate=%d:vbv-bufsize=%d" % (f.fps*2, VBV[f.name], VBV[f.name])
    pin = ["taskset", "-c", os.environ["FL_ENCCORE"]] if os.environ.get("FL_ENCCORE") else []      # the encoders can share a processor core of their own
    return subprocess.Popen([*pin, "ffmpeg", "-v", "error", "-y", "-thread_queue_size", "2", "-threads", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{f.W}x{f.H}", "-r", str(f.fps), "-i", "-", "-c:v", "libx265", "-preset", os.environ.get("FL_PRESET", "superfast"), *ENC[f.name], "-x265-params", x, "-pix_fmt", "yuv420p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-f", "matroska", path], stdin=subprocess.PIPE)
def segment(f, k, path):
    n0, n1 = int(round(k*SEG*f.fps)), int(round(min((k+1)*SEG, DUR)*f.fps)); tmp = path+".part"; p = encoder(f, tmp); Q = queue.Queue(3); bad = -fl.L.fl_nbad()
    def pump():
        try:
            while (b := Q.get()) is not None: p.stdin.write(b.tobytes() if not b.flags.c_contiguous else memoryview(b))
            p.stdin.close()
        except OSError:                                                                # the encoder is gone: keep emptying the queue, so that the loop below can go on and notice it
            while Q.get() is not None: pass
    th = threading.Thread(target=pump); th.start()
    for n in range(n0, n1):
        if p.poll() is not None: break
        A = compose(f, n/f.fps); Q.put(fl.to_yuv10(A, grading(f, n)))
    Q.put(None); th.join()
    if p.wait() != 0: sys.exit(f"the encoder stopped at frame {n} of piece {k} (code {p.returncode}); is there enough memory?")
    os.replace(tmp, path); return n1-n0, bad+fl.L.fl_nbad()
def claim(path):
    """Reserve a piece for this worker. A reservation left by a worker that no longer runs is taken over."""
    l = path+".lock"
    for _ in range(3):
        try: fd = os.open(l, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return True
        except FileExistsError:
            try: os.kill(int(open(l).read()), 0); return False
            except (ValueError, ProcessLookupError, FileNotFoundError):
                if os.path.exists(l): os.remove(l)
    return False
def count(path): return int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().strip(",") or 0)
def main():
    c = sys.argv[1]
    if c == "frame":
        f = fl.FORMATS[sys.argv[2]].scaled(float(sys.argv[5]) if len(sys.argv) > 5 else 1.0); t = float(sys.argv[3]); a = time.time(); A = compose(f, t); im = fl.to_rgb8(A, grading(f, int(t*f.fps))); fl.save(im, sys.argv[4]); print(f"{time.time()-a:.2f}s bad {fl.L.fl_nbad()}")
    elif c == "sheet":
        import cv2
        k, a, b, st = map(float, sys.argv[3:7]); names = sys.argv[7].split(",") if len(sys.argv) > 7 else ["wide"]; h = int(os.environ.get("H", "180")); nb = 0; nc = int(os.environ.get("COLS", "6")); cells = []
        for t in np.arange(a, b+1e-6, st):
            row = []
            for n in names:
                f = fl.FORMATS[n].scaled(k); A = compose(f, float(t)); im = fl.to_rgb8(A, grading(f, int(t*f.fps)))
                if fl.L.fl_nbad() > nb: nb = fl.L.fl_nbad(); print("bad pixels so far", n, t, nb, flush=True)
                row.append(cv2.resize(im, (int(im.shape[1]*h/im.shape[0]), h), interpolation=cv2.INTER_AREA))
            im = np.hstack(row); im = cv2.putText(im.copy(), f"{t:.1f}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, .48, (255, 220, 90), 1, cv2.LINE_AA); cells.append(np.pad(im, ((0, 3), (0, 3), (0, 0))))
        while len(cells) % nc: cells.append(np.zeros_like(cells[0]))
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(cells[i:i+nc]) for i in range(0, len(cells), nc)])[..., ::-1], [1, 90])
    elif c == "render":
        f = fl.FORMATS[sys.argv[2]]; a, b = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0, DUR); d = f"{OUT}/{f.name}"; os.makedirs(d, exist_ok=True)
        for k in range(int(a//SEG), int(np.ceil(b/SEG))):
            p = f"{d}/s{k:03d}.mkv"
            if os.path.exists(d+"/STOP"): break                                    # a file with this name lets every worker finish its piece and leave
            if os.path.exists(p) or not claim(p): continue
            if os.path.exists(p): os.remove(p+".lock"); continue
            t = time.time(); n, bad = segment(f, k, p); dt = time.time()-t; print(f"{time.strftime('%H:%M:%S')} {f.name} {k*SEG:.0f}s  {n} frames  {dt:.0f}s  {dt/n:.2f}s/frame  {os.path.getsize(p)/1e6:.0f} MB  {os.path.getsize(p)*8/1e6/(n/f.fps):.0f} Mbit/s  bad {bad}", flush=True); os.remove(p+".lock")
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), *sys.argv[1:]])      # go on as a fresh process: the pictures that past scenes needed would pile up in memory
        print("DONE", f.name, flush=True)
    elif c == "farm":       # one worker per processor core: about twice as fast as one worker that uses them all
        n = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count(); env = dict(os.environ, OMP_NUM_THREADS="1", FL_X265="pools=1:frame-threads=1:")
        W = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "render", *sys.argv[2:3], *sys.argv[4:6]], env=env, preexec_fn=lambda i=i: os.sched_setaffinity(0, {i % os.cpu_count()})) for i in range(n)]
        sys.exit(max(w.wait() for w in W))
    elif c == "join":
        f = fl.FORMATS[sys.argv[2]]; d = f"{OUT}/{f.name}"; S = [f"{d}/s{k:03d}.mkv" for k in range(int(np.ceil(DUR/SEG)))]; miss = [s for s in S if not os.path.exists(s)]; assert not miss, miss
        for i, s in enumerate(S): n = count(s); assert n == int(round(min((i+1)*SEG, DUR)*f.fps))-int(round(i*SEG*f.fps)), (s, n)
        open(f"{d}/list.txt", "w").write("".join(f"file '{s}'\n" for s in S)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-c", "copy", f"{OUT}/{f.name}_silent.mkv"], check=True); print("joined", count(f"{OUT}/{f.name}_silent.mkv"), "frames")
if __name__ == "__main__": main()
