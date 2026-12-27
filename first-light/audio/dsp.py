"""Sound engine: the C++ synthesizer, a tiny MIDI writer for the sampled orchestra, artificial halls, and gain helpers."""
import os, sys, math, struct, subprocess, ctypes as C, numpy as np, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); SCR = os.environ.get("FL_WORK") or os.path.join(os.path.dirname(HERE), "work"); WORK = SCR+"/mus"; os.makedirs(WORK, exist_ok=True)
SR = 48000; DUR = 604.0; NS = int(SR*DUR); SF = SCR+"/assets/sf/MuseScore_General.sf2"
def _lib():
    s = HERE+"/synth.cpp"; o = f"{WORK}/synth_{hashlib.md5(open(s,'rb').read()).hexdigest()[:10]}.so"
    if not os.path.exists(o): subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-std=c++17", s, "-o", o], check=True)
    return C.CDLL(o)
LIB = _lib()
NOTE = np.dtype([(k, "f4") for k in "t dur f vel gain pan width saw pulse sine noise sub pw pwmd pwmr det uni drift a d s r hp lp res env fa fd fs fr track bright vib vibr vibd f0 glide f1 swell swellp".split()])
BELL = np.dtype([(k, "f4") for k in "t f vel pan dec idx ratio hard air".split()])
_p = lambda a: a.ctypes.data_as(C.c_void_p)
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(n):
    """'C4' -> 60, 'F#3', 'Bb5'."""
    if not isinstance(n, str): return n
    k = NAMES[n[0]]; i = 1
    while n[i] in "#b": k += 1 if n[i] == "#" else -1; i += 1
    return k+12*(int(n[i:])+1)
hz = lambda n: 440.0*2**((midi(n)-69)/12)
BASE = dict(vel=.7, gain=.12, pan=0, width=.5, saw=1, pulse=0, sine=0, noise=0, sub=0, pw=.5, pwmd=0, pwmr=.3, det=7, uni=2, drift=2.5, a=.5, d=2, s=.8, r=1.2, hp=60, lp=900, res=.12, env=1.0, fa=.8, fd=2.5, fs=.6, fr=1., track=.45, bright=1.2, vib=0, vibr=5.0, vibd=.6, f0=0, glide=0, f1=0, swell=0, swellp=.6)
def render_notes(notes, n=NS, seed=1):
    """notes: list of dicts (pitch under 'n')."""
    a = np.zeros(len(notes), NOTE)
    for i, q in enumerate(notes):
        d = dict(BASE); d.update(q); d["f"] = hz(d.pop("n")) if "n" in d else d["f"]
        for k in ("f0", "f1"):
            if isinstance(d[k], str): d[k] = hz(d[k])
        for k, v in d.items(): a[k][i] = v
    o = np.zeros((2, n), np.float32); LIB.synth_render(_p(a), len(a), C.c_double(SR), _p(o[0]), _p(o[1]), C.c_long(n), C.c_uint32(seed)); return o
def render_bells(bells, n=NS):
    a = np.zeros(len(bells), BELL)
    for i, q in enumerate(bells):
        d = dict(vel=.4, pan=0, dec=1.6, idx=1.4, ratio=3.5, hard=.08, air=0); d.update(q); d["f"] = hz(d.pop("n")) if "n" in d else d["f"]
        for k, v in d.items(): a[k][i] = v
    o = np.zeros((2, n), np.float32); LIB.bell_render(_p(a), len(a), C.c_double(SR), _p(o[0]), _p(o[1]), C.c_long(n)); return o
def ensemble(x, depth=1.6, rate=.55, mix=.8): LIB.ensemble(_p(x[0]), _p(x[1]), C.c_long(x.shape[1]), C.c_double(SR), C.c_float(depth), C.c_float(rate), C.c_float(mix)); return x
# ---- the sampled orchestra: each part becomes a MIDI file and is played through the SoundFont by fluidsynth
def vlq(v): o = [v & 127]; v >>= 7; return bytes(reversed(o+[(x) for x in _hi(v)])) if v else bytes(o)
def _hi(v):
    while v: yield (v & 127) | 128; v >>= 7
class Part:
    """One instrument. note(t, dur, pitch, vel); swell curves go to CC2 (expressive presets) or CC11."""
    def __init__(s, name, bank, prog, gain=1.0, expr=False, chans=1): s.name, s.bank, s.prog, s.gain, s.expr, s.ev = name, bank, prog, gain, expr, []; s.cc = 2 if expr else 11
    def note(s, t, dur, n, vel=80, ch=0): a = int(round(np.clip(vel, 1, 127))); k = int(midi(n)); s.ev += [(t, 1, bytes([0x90 | ch, k, a])), (t+dur, 0, bytes([0x80 | ch, k, 0]))]; return s
    def dyn(s, pts, ch=0, step=.05):
        """pts: (time, level 0..1), eased between points."""
        for (a, x), (b, y) in zip(pts, pts[1:]):
            m = max(int((b-a)/step), 1)
            for i in range(m): q = i/m; q = q*q*(3-2*q); s.ev.append((a+(b-a)*i/m, 0, bytes([0xB0 | ch, s.cc, int(np.clip((x+(y-x)*q)*127, 0, 127))])))
        s.ev.append((pts[-1][0], 0, bytes([0xB0 | ch, s.cc, int(np.clip(pts[-1][1]*127, 0, 127))]))); return s
    def bend(s, pts, ch=0, step=.02):
        for (a, x), (b, y) in zip(pts, pts[1:]):
            m = max(int((b-a)/step), 1)
            for i in range(m+1): v = int(np.clip(8192+(x+(y-x)*i/m)*4096, 0, 16383)); s.ev.append((a+(b-a)*i/m, 0, bytes([0xE0 | ch, v & 127, v >> 7])))
        return s
    def render(s, n=NS):
        if not any(e[2][0] & 0xF0 == 0x90 for e in s.ev): return np.zeros((2, n), np.float32)
        chs = sorted({e[2][0] & 15 for e in s.ev}); H = b""
        for c in chs: H += b"\0"+bytes([0xB0 | c, 0, s.bank if s.bank < 128 else 0])+b"\0"+bytes([0xC0 | c, s.prog])+b"\0"+bytes([0xB0 | c, 7, 110])+b"\0"+bytes([0xB0 | c, s.cc, 70 if s.expr else 100])
        T = 960; tr = bytearray(b"\0\xff\x51\x03"+struct.pack(">I", 1000000)[1:]+H); last = 0      # one beat = one second
        for t, _, m in sorted(s.ev, key=lambda e: (e[0], e[1])): k = max(int(round(t*T)), last); tr += vlq(k-last)+m; last = k
        tr += b"\0\xff\x2f\x00"; data = b"MThd"+struct.pack(">IHHH", 6, 0, 1, T)+b"MTrk"+struct.pack(">I", len(tr))+bytes(tr); h = hashlib.md5(data+str((s.bank, s.prog)).encode()).hexdigest()[:12]; f = f"{WORK}/p_{s.name}_{h}"
        if not os.path.exists(f+".npy"):
            open(f+".mid", "wb").write(data); subprocess.run(["fluidsynth", "-ni", "-R", "0", "-C", "0", "-r", str(SR), "-g", "0.6", "-o", "synth.midi-bank-select=mma" if s.bank >= 128 and False else "synth.midi-bank-select=gs", "-o", "synth.polyphony=512", "-T", "raw", "-O", "float", "-F", f+".raw", SF, f+".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = np.fromfile(f+".raw", np.float32).reshape(-1, 2).T; os.remove(f+".raw")
            import glob
            for g in glob.glob(f"{WORK}/p_{s.name}_*.npy"): os.remove(g)
            np.save(f+".npy", x.astype(np.float32))
        x = np.load(f+".npy"); o = np.zeros((2, n), np.float32); m = min(n, x.shape[1]); o[:, :m] = x[:, :m]*s.gain; return o
# ---- halls made from shaped noise
def hall(sec=7.0, rt=((60, 5.6), (250, 5.4), (500, 5.0), (1000, 4.4), (2000, 3.4), (4000, 2.3), (8000, 1.3), (16000, .7)), pre=.035, seed=3, chans=2, build=.05):
    from scipy.signal import butter, sosfiltfilt
    n = int(sec*SR); t = np.arange(n)/SR; rs = np.random.RandomState(seed); o = np.zeros((chans, n), np.float32); fs = [f for f, _ in rt]; edge = [0]+[math.sqrt(a*b) for a, b in zip(fs, fs[1:])]+[SR/2]
    for c in range(chans):
        w = rs.randn(n)
        for i, (f, r) in enumerate(rt):
            lo, hi = edge[i], edge[i+1]; s = butter(2, hi, "low", fs=SR, output="sos") if lo == 0 else butter(2, lo, "high", fs=SR, output="sos") if hi >= SR/2 else butter(2, [lo, hi], "band", fs=SR, output="sos"); o[c] += (sosfiltfilt(s, w)*np.exp(-6.91*t/r)).astype(np.float32)
        o[c] *= (1-np.exp(-t/build)).astype(np.float32)
        for k in range(14): d = int(SR*(.006+.075*rs.rand()**1.3)); o[c][d] += 5.5*(.6**(k*.35))*(1 if rs.rand() > .5 else -1)*math.exp(-d/SR*14)
        o[c] = np.concatenate([np.zeros(int(pre*SR), np.float32), o[c]])[:n]
    return o/np.sqrt((o**2).sum(1, keepdims=True))
def convolve(x, ir):
    from scipy.signal import oaconvolve
    return oaconvolve(x, ir, axes=-1)[..., :x.shape[-1]].astype(np.float32)
def shape(pts, n=NS):
    """Gain curve in dB points -> linear array."""
    t = np.arange(0, n, 64)/SR; x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts]); g = 10**(np.interp(t, x, y)/20); return np.repeat(g, 64)[:n].astype(np.float32)
def filt(x, kind, f, order=2):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=-1).astype(np.float32)
def write(path, x): import soundfile as sf; sf.write(path, x.T, SR, subtype="FLOAT")
