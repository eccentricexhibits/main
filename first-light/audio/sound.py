"""Voices, archive recordings, sound effects and the final mixes.
Sound effects are heard only where there is air to carry them: the night at the observatory and the two launches. In space there is music, and there are the real radio voices."""
import sys, os, json, math, subprocess, numpy as np, soundfile as sf
from dsp import *
from mixer import lufs, integrated, limit, shelf
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, stft, istft
from script import LINES
AUD = SCR+"/assets/audio"; TAKES = json.load(open(HERE+"/takes.json")) if os.path.exists(HERE+"/takes.json") else {}
bpf = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x, axis=-1)
db = lambda v: 10**(v/20)
def load(p, a=0, b=None):
    x, sr = sf.read(p, always_2d=True, start=0); x = x[int(a*sr):None if b is None else int(b*sr)].mean(1).astype(np.float64)
    if sr != SR: g = math.gcd(SR, sr); x = resample_poly(x, SR//g, sr//g)
    return x
def fade(x, a=.01, b=.02): n, m = int(a*SR), int(b*SR); x = x.copy(); x[:n] *= .5-.5*np.cos(np.pi*np.arange(n)/n); x[-m:] *= .5+.5*np.cos(np.pi*np.arange(m)/m); return x
def env_db(x, win=.02):
    n = int(win*SR); p = np.convolve(x**2, np.ones(n)/n, "same"); return 10*np.log10(p+1e-10)
def compress(x, thr=-26., ratio=2.2, att=.012, rel=.16):
    """Gentle levelling, computed on a 1 ms grid."""
    e = env_db(x, .012)[::48]; g = np.minimum(0, -(e-thr)*(1-1/ratio)); o = np.zeros_like(g); s = 0.; ca, cr = math.exp(-.001/att), math.exp(-.001/rel)
    for i, v in enumerate(g): c = ca if v < s else cr; s = v+(s-v)*c; o[i] = s
    return x*db(np.interp(np.arange(len(x)), np.arange(len(o))*48, o))
def deess(x, f=(5200, 10500), thr=-13.):
    """Turns the hiss of an 's' down only while it stands out from the voice."""
    h = sosfiltfilt(butter(2, f, "band", fs=SR, output="sos"), x); r = env_db(h, .008)-env_db(x, .05); g = np.clip(-(r-thr)*.6, -7, 0); n = int(.006*SR); g = np.convolve(g, np.ones(n)/n, "same"); return x+h*(db(g)-1)
def trim(x, floor=-46, pad=(.03, .10)):
    e = env_db(x, .02); on = np.where(e > e.max()+floor)[0]; return x[max(on[0]-int(pad[0]*SR), 0):on[-1]+int(pad[1]*SR)]
def loud(x, target): return x*db(target-integrated(np.stack([x, x])))
def tempo(x, k):
    """Slow a line down (k < 1) without changing the voice's pitch or colour."""
    if abs(k-1) < .005: return x
    p = f"{WORK}/nar/_t"; os.makedirs(WORK+"/nar", exist_ok=True); sf.write(p+"0.wav", x, SR, subtype="FLOAT"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p+"0.wav", "-af", f"rubberband=tempo={k:.4f}:pitchq=quality:formant=preserved:transients=smooth:phase=laminar:window=standard", "-c:a", "pcm_f32le", p+"1.wav"], check=True); return sf.read(p+"1.wav")[0]
def narrator(key):
    """One narration line: trimmed, cleaned, levelled. TAKES[key] = [file, from, to, tempo] (seconds; all but the file optional)."""
    q = TAKES[key]
    if not os.path.exists(SCR+"/vo/take/"+q[0]): return load(f"{HERE}/narration/{key}.flac")      # without the raw takes, the finished line kept in the repository
    x = load(SCR+"/vo/take/"+q[0], *(q[1:3] if len(q) > 1 else (0, None))); x = trim(x); x = tempo(x, q[3]) if len(q) > 3 else x; x = sosfiltfilt(butter(2, 72, "high", fs=SR, output="sos"), x); x = x-.22*sosfiltfilt(butter(1, [210, 420], "band", fs=SR, output="sos"), x); x = compress(loud(x, -20)); x = deess(x); x = x+.16*sosfilt(butter(1, 7000, "high", fs=SR, output="sos"), x); x = fade(loud(x, -20.), .008, .05)
    os.makedirs(WORK+"/nar", exist_ok=True); sf.write(f"{WORK}/nar/{key}.wav", x, SR, subtype="PCM_16"); return x
def archive(f, a, b, lo=170, hi=6200, cut=12, lev=-22., fi=.05, fo=.15):
    """A historical recording: steady hiss turned down, the voice kept as it was."""
    x = load(f"{AUD}/{f}", max(a-.4, 0), b+.4); F, T, Z = stft(x, SR, nperseg=2048, noverlap=1536); M = np.abs(Z); N = np.percentile(M, 18, axis=1, keepdims=True)*1.5; G = np.clip((M-N)/np.maximum(M, 1e-9), db(-cut), 1); k = np.ones((3, 5))/15
    from scipy.ndimage import convolve as cv; G = cv(G, k); _, y = istft(Z*G, SR, nperseg=2048, noverlap=1536); i = int(min(a, .4)*SR); y = y[i:i+int((b-a)*SR)]; y = sosfiltfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), y); y = compress(loud(y, -20), -24, 2.6); return fade(loud(y, lev), fi, fo)
# ---------------------------------------------------------------- made sounds: (front left, front right, rear left, rear right)
def crickets(sec, seed=2, n=13):
    r = np.random.RandomState(seed); N = int(sec*SR); t = np.arange(N)/SR; o = np.zeros((4, N))
    for i in range(n):
        f = r.uniform(3100, 5600); a = r.uniform(.25, 1)**2; th = r.uniform(0, 2*np.pi); g = np.clip([np.cos(th-q) for q in (np.pi/4, -np.pi/4, 3*np.pi/4, -3*np.pi/4)], 0, 1)*.8+.12; drift = 1+.5*np.sin(2*np.pi*t*r.uniform(.03, .11)+r.rand()*6)
        if i % 3 == 0: pr = r.uniform(38, 60); am = np.clip(np.sin(2*np.pi*pr*t), 0, 1)**1.5*(.75+.25*np.sin(2*np.pi*.4*t+i)); a *= .45                     # a steady trill
        else: per, k, pr = r.uniform(.42, .95), r.randint(2, 5), r.uniform(26, 34); ph = (t+r.rand())*(1+.02*np.sin(.3*t+i)) % per; am = np.where(ph < k/pr, np.clip(np.sin(2*np.pi*pr*ph), 0, 1)**.8, 0)      # chirps
        o += np.outer(g, a*am*drift*np.sin(2*np.pi*f*t+.6*np.sin(2*np.pi*pr*t)))
    for c in range(4): w = r.randn(N); o[c] += 1.6*bpf(w, 220, 900)*(.6+.4*np.sin(2*np.pi*.07*t+c))+.35*bpf(r.randn(N), 1800, 5000)*(.6+.4*np.sin(2*np.pi*.05*t+2*c))      # air in the leaves
    return (o*.05).astype(np.float32)
def fire(sec, seed=4):
    r = np.random.RandomState(seed); N = int(sec*SR); o = np.zeros(N); t = 0.
    while t < sec-.1:
        t += r.exponential(.085); i = int(t*SR); n = int(SR*r.uniform(.002, .014)); 
        if i+n*6 < N: a = r.pareto(2.2)*.12; q = np.arange(n*6)/n; o[i:i+n*6] += min(a, 1.2)*np.exp(-q*1.6)*r.randn(n*6)*(1 if r.rand() > .3 else .4)
    o = bpf(o, 500, 7500)+.10*bpf(r.randn(N), 60, 260)*(1+.6*np.sin(2*np.pi*.9*np.arange(N)/SR)); return np.stack([o*.62, o*.42, o*.05, o*.04]).astype(np.float32)*.22
def rocket(pts, seed=6, near=1.):
    """Thunder of a launch: deep noise with the tearing crackle of its shock waves. pts: (seconds, level, brightness in Hz)."""
    r = np.random.RandomState(seed); T = np.array([p[0] for p in pts], float); T0 = T[0]; N = int((T[-1]-T0)*SR); t = np.arange(N)/SR+T0; lev = np.interp(t, T, [p[1] for p in pts]); bri = np.interp(t, T, [p[2] for p in pts]); o = np.zeros((4, N)); com = r.randn(N)
    fl_ = lambda f: np.interp(t, np.arange(T0, T[-1]+1/f, 1/f), r.randn(len(np.arange(T0, T[-1]+1/f, 1/f))))
    for c in range(4):
        w = .5*com+.85*r.randn(N); low_ = bpf(w, 24, 95)*3.4; mid = bpf(w, 90, 420)*1.9; hi = bpf(w, 400, 2600)*.60; cr = np.zeros(N); m = int(N/SR*70); i = r.randint(0, N-900, m); a = np.minimum(r.pareto(2.0, m)*.35, 3.)
        for k, q in zip(i, a): d = r.randint(90, 420); cr[k:k+d] += q*(1-2*np.arange(d)/d)
        cr = sosfilt(butter(1, 3400, "low", fs=SR, output="sos"), cr); x = low_*(1+.25*fl_(5))+mid*(1+.35*fl_(7))+(hi*(1+.4*fl_(9))+.42*cr*near)*np.clip(bri/1500, 0, 1.4); o[c] = np.tanh(x*.8)*lev*(1 if c < 2 else .7)
    return T0, (o*.30).astype(np.float32)
def room(x, wet, long=False, seed=21):
    """Four-channel reflections for a mono voice."""
    ir = hall(3.0, ((60, 1.2), (250, 1.8), (500, 1.9), (1000, 1.8), (2000, 1.5), (4000, 1.0), (8000, .6), (16000, .3)), pre=.03, seed=seed, chans=4, build=.015); from scipy.signal import oaconvolve; y = np.pad(x, (0, int(2.6*SR))); return np.stack([oaconvolve(y, i)[:len(y)] for i in ir])*wet
# ---------------------------------------------------------------- the cue sheet
ARCHIVE = [  # (file, tape from, tape to, film time, level, settings)
    ("sts31_launch.wav", 14.95, 32.2, 100.25, -21., dict(fi=.25, fo=.7)),
    ("sts31_release.wav", 11.9, 21.0, 131.6, -22., dict(fi=.1, fo=.3)),
    ("firstlight.wav", 93.2, 95.3, 193.35, -23., dict(fi=.2, fo=.25, hi=5200)), ("firstlight.wav", 98.6, 109.0, 195.35, -22., dict(fi=.05, fo=3.2, hi=5200)),
    ("webb_launch.wav", 54.55, 63.1, 344.25, -21.5, dict(fi=.05, fo=.4, hi=9000)), ("webb_launch.wav", 246.25, 255.35, 356.0, -22.5, dict(fi=.15, fo=.35, hi=9000))]
def put(o, t, x, g=1.):
    i = int(round(t*SR)); j = max(-i, 0); i = max(i, 0); n = min(x.shape[-1]-j, o.shape[-1]-i)
    if n > 0: o[..., i:i+n] += (x[..., j:j+n]*g).astype(np.float32)
def effects():
    """5.1 effects bus: L R C LFE Ls Rs."""
    o = np.zeros((6, NS), np.float32); four = [0, 1, 4, 5]; ramp = lambda n, a, b: np.clip(np.minimum(np.arange(n)/SR/a, (n/SR-np.arange(n)/SR)/b), 0, 1).astype(np.float32)
    def add(t, x, g=1., a=2., b=2., lfe=0.): x = x*ramp(x.shape[1], a, b)*g; [put(o[c], t, x[i]) for i, c in enumerate(four)]; put(o[3], t, sosfilt(butter(4, 85, "low", fs=SR, output="sos"), x[:2].mean(0))*lfe) if lfe else None
    add(0., crickets(24.2), .85, 4., 3.4); add(1.2, fire(22.), .8, 2.5, 3.); add(558.6, crickets(11.2, 3), .8, 2.2, 3.6); add(558.8, fire(10.5, 5), .7, 1.5, 3.)
    t, x = rocket([(110.1, 0, 300), (110.6, .55, 700), (112.2, 1., 1500), (116.6, .9, 1700), (118.6, .5, 900), (123.4, 0, 250)]); add(t, x, .78, .02, 1.5, 1.6); t, x = rocket([(342.2, 0, 160), (344.6, .42, 420), (345.6, .9, 1300), (346.6, 1., 1700), (350.4, .8, 1300), (354.6, 0, 250)], 11); add(t, x, .74, .5, 1.5, 1.6); return o
def starts(): return {i: t for i, t, _ in LINES}
def voices():
    """Narration and archive on their own buses: mono centre, plus four-channel room."""
    nar, arc = np.zeros(NS, np.float32), np.zeros(NS, np.float32); R = np.zeros((4, NS), np.float32); cue = []
    for i, t, txt in LINES:
        if i not in TAKES: print("no take for", i); continue
        x = narrator(i); put(nar, t, x); put(R, t, room(x, .10)); cue.append((i, t, t+len(x)/SR, txt))
    for f, a, b, t, l, kw_ in ARCHIVE: x = archive(f, a, b, lev=l, **kw_); put(arc, t, x); put(R, t, room(x, .16, seed=22))
    return nar, arc, R, cue
def duck(v, broad, att=.28, rel=1.1):
    """0..1 curve: how much somebody is speaking, eased, looking a little ahead."""
    e = np.sqrt(np.convolve(v.astype(np.float64)**2, np.ones(2400)/2400, "same"))[::480]; on = (e > db(-46)).astype(float); m = int(.45*100); on = np.array([on[max(i-m, 0):i+int(.30*100)].max() for i in range(len(on))]); o = np.zeros_like(on); s = 0.
    for i, x in enumerate(on): c = math.exp(-.01/(att if x > s else rel)); s = x+(s-x)*c; o[i] = s
    return np.interp(np.arange(len(v)), np.arange(len(o))*480, o).astype(np.float32)*broad
W51 = [1, 1, 1, 0, 1.41, 1.41]
GOAL = {"n4a": 7.0, "n4b": 6.8, "a4": 9.5}                # dB by which a voice should stand above everything else (8 unless given)
def down(Y): return np.stack([Y[0]+.7071*Y[2]+.62*Y[4]+.25*Y[3], Y[1]+.7071*Y[2]+.62*Y[5]+.25*Y[3]])
def extra(X, nar, cue):
    """Lines that would still be too close to the music get a little more room: eased in before the first word, given back after the last."""
    e = np.zeros(NS//480+1); t = np.arange(len(e))/100.
    for i, a, b, _ in cue:
        q = slice(int(a*SR), int(b*SR)); v = np.stack([nar[q]]*2); g = np.clip(GOAL.get(i, 8.)-(integrated(v)-integrated(down(X[:, q]))), 0, 5.)
        if g > .2: r = .45 if i == "n4a" else 1.1; w = np.clip(np.minimum((t-(a-.5))/.5, (b+r-t)/r), 0, 1); e = np.maximum(e, g*w*w*(3-2*w)); print(f"  {i}: music {g:.1f} dB lower")
    return np.interp(np.arange(NS), np.arange(len(e))*480, e).astype(np.float32)
def finish(X, target, ceil, w):
    g = db(target-integrated(X, w=w)); y, gr = limit(X*g, db(ceil)); g2 = db(target-integrated(y, w=w)); y, gr2 = limit(y*g2, db(ceil)); print(f"  gain {20*math.log10(g*g2):+.1f} dB, limiter at most {gr:.1f}/{gr2:.1f} dB, integrated {integrated(y, w=w):.1f}, peak {20*math.log10(np.abs(y).max()):.1f} dBFS"); return y
def main():
    out = SCR+"/out/audio"; os.makedirs(out, exist_ok=True); M = np.load(WORK+"/music51.npy", mmap_mode="r"); nar, arc, room4, cue = voices(); fx = effects(); json.dump(cue, open(WORK+"/cues.json", "w")); four = [0, 1, 4, 5]
    d = np.maximum(duck(nar, 1.), .85*duck(arc, 1.)); full = db(-3.2*d); dip = db(-3.6*d)-1; X = np.zeros((6, NS), np.float32)
    for c in range(6): m = np.array(M[c]); X[c] = m*full if c == 3 else (m+dip*sosfiltfilt(butter(1, [900, 4200], "band", fs=SR, output="sos"), m))*full     # under speech the music steps back, most of all where words live
    X += fx*db(-1.5*d); X *= db(-extra(X, nar, cue)); np.save(WORK+"/bed51.npy", X); end = np.clip((600.0-np.arange(NS)/SR)/1.2, 0, 1).astype(np.float32); n = int(600*SR)
    me = X.copy(); me[2] += arc*1.41; full51 = me.copy(); full51[2] += nar*1.41; V = room4
    for i, c in enumerate(four): full51[c] += V[i]
    X = (full51*end)[:, :n]; ME = (me*end)[:, :n]; del full51, me
    print("stereo"); S = finish(down(X), -17.5, -1.3, None); sf.write(out+"/stereo.wav", S.T, SR, subtype="PCM_24"); g = S
    print("music and effects, stereo"); sf.write(out+"/music_effects_stereo.wav", finish(down(ME), -18.5, -1.3, None).T, SR, subtype="PCM_24")
    print("5.1"); Y = finish(X, -23., -2.2, W51); sf.write(out+"/surround51.wav", Y.T, SR, subtype="PCM_24"); print("music and effects, 5.1"); sf.write(out+"/music_effects_51.wav", finish(ME, -24., -2.2, W51).T, SR, subtype="PCM_24")
    for i, a, b, t in cue: q = slice(int(a*SR), int(b*SR)); v = np.stack([nar[q], nar[q]]); rest = down(X)[:, q]-.7071*1.41*v; print(f"{i} {a:6.1f}-{b:6.1f}  voice over everything else {integrated(v*.7071*1.41)-integrated(rest):+.1f} dB") if "-v" in sys.argv else None
if __name__ == "__main__": main()
