"""The music mix: stem levels, two artificial halls, and a loudness plan for every scene. Writes 5.1 (L R C LFE Ls Rs) and stereo."""
import sys, time, numpy as np
from dsp import *
from scipy.signal import butter, sosfilt, sosfiltfilt
ST = WORK+"/stems"
# stem: (level its loud passages are brought to, long hall, short hall, delay, share sent behind the audience, LFE, high-pass, high shelf dB above 3 kHz)
CFG = dict(strings=(-18.5, .20, .34, 0, .10, 0, 34, 1.5), solo=(-19.0, .34, .26, .10, .05, 0, 60, 0), brass=(-21.5, .22, .34, 0, .05, 0, 40, 0), choir=(-21.0, .46, .16, 0, .28, 0, 110, 1.), pluck=(-25.0, .30, .24, .16, .10, 0, 50, 0), timp=(-23.0, .34, .30, 0, .05, .5, 28, 0),
           pad=(-21.0, .34, 0, .10, .34, 0, 45, 0), glass=(-29.0, .50, 0, .20, .5, 0, 250, 0), lead=(-16.5, .40, 0, .14, .06, 0, 70, .5), lead2=(-25.0, .46, 0, .20, .15, 0, 110, 0), arp=(-25.0, .30, 0, .34, .25, 0, 90, 0), bass=(-21.5, .06, 0, 0, 0, .55, 22, 0),
           bell=(-25.0, .55, 0, .34, .25, 0, 160, -1), dust=(-33.0, .55, 0, .3, .55, 0, 500, -2), gal=(-25.0, .50, 0, .26, .35, 0, 160, -1), drums=(-18.0, .28, .14, 0, .10, .8, 20, 0), tones=(-23.0, .44, 0, .18, .10, 0, 30, 0))
# scene plan: (from, loudness aimed at, seconds taken to get there)
PLAN = [(0, -38, .1), (6, -32, 1.5), (21.5, -30, 1.5), (26.2, -26, 1.), (31.4, -30, 2.), (41.8, -21, 1.2), (50.2, -31, 1.5), (77.6, -26, 1.), (80.6, -22, 1.5), (84.35, -15.5, .05), (99.6, -30, .6), (106.5, -25, 2.), (110.17, -16.5, .03), (117.6, -16, .3), (120.2, -24, 1.), (125.2, -21.5, .6), (128.8, -28, 1.2), (141.6, -29, 1.), (157.6, -28, 1.), (160, -32, .8), (180, -28, 1.),
        (193.4, -33, .4), (195.3, -26, .15), (198.35, -18, .1), (205.6, -21, .1), (207.4, -26, 1.), (214.2, -21.5, .8), (216.6, -26, .8), (221.4, -22, .8), (226.4, -26, 1.), (240.85, -15.5, .06), (255.8, -25, 1.2), (265, -27, 1.), (277.6, -37, 1.5), (288, -31, 1.), (296, -28, 1.), (302.6, -20.5, .8), (306.2, -26, .8), (311, -18, .8), (317.4, -29, 1.2), (334, -32, 1.), (340.6, -32, .3), (343.6, -27, .8), (345.6, -17, .03),
        (353.4, -28, 1.), (366, -30, 1.), (376, -28, 1.), (388.4, -24, .8), (390.8, -26, .6), (396.4, -19.5, 1.6), (399.56, -13.5, .03), (413.8, -24, 1.2), (418, -22, .8), (421.2, -29, 1.), (435, -23, .8), (441, -29, 1.), (449.05, -17, .08), (465.35, -20, .06), (467, -26, .8), (477.4, -16.5, .3), (489.7, -29, 1.), (502.4, -25, .8), (509.4, -34, 1.2), (525.2, -29, 1.), (536, -26, .8), (541.2, -26, .4), (545.68, -14.5, .03), (548.4, -26, .9), (559.6, -34, 1.), (566.8, -27, 1.), (581.9, -20, 1.), (593.4, -21, .6), (604, -21, 1)]
def kw():
    """K-weighting (ITU-R BS.1770) at 48 kHz."""
    return np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1., -2., 1., 1, -1.99004745483398, .99007225036621]])
def lufs(x, hop=.1, win=.4, w=None):
    """Loudness over time of (channels, samples); w = channel weights."""
    h = int(hop*SR); p = 0
    for i, c in enumerate(x): y = sosfilt(kw(), c); n = len(y)//h; p = p+(1 if w is None else w[i])*(y[:n*h].astype(np.float64)**2).reshape(n, h).mean(1)
    k = max(int(win/hop), 1); c = np.cumsum(np.r_[0, p]); i0 = np.clip(np.arange(len(p))-k//2, 0, None); i1 = np.clip(i0+k, None, len(p)); return -.691+10*np.log10((c[i1]-c[i0])/np.maximum(i1-i0, 1)+1e-12)
def integrated(x, a=None, b=None, w=None):
    """Gated loudness (LUFS) of a stretch."""
    y = x[:, None if a is None else int(a*SR):None if b is None else int(b*SR)]; l = lufs(y, .1, .4, w); p = 10**(l/10); g = p[l > -70]
    if not len(g): return -99.
    g2 = g[10*np.log10(g) > 10*np.log10(g.mean())-10]; return float(10*np.log10(g2.mean()))
def shelf(x, db, f=3000.):
    if not db: return x
    return x+(10**(db/20)-1)*sosfilt(butter(1, f, "high", fs=SR, output="sos"), x, axis=-1).astype(np.float32)
def pingpong(x, t=.42, fb=.52, n=6):
    """Echoes that cross from side to side and lose their edge."""
    o = np.zeros_like(x); y = sosfilt(butter(1, [220, 3600], "band", fs=SR, output="sos"), x, axis=-1).astype(np.float32); d = int(t*SR)
    for i in range(1, n+1): y = y[::-1]*fb if i > 1 else y; o[:, i*d:] += y[:, :-i*d]
    return o
def riderate(plan, l, hop):
    t = np.arange(len(l))*hop; g = np.zeros(len(plan))
    for i, (a, L, r) in enumerate(plan):
        b = plan[i+1][0] if i+1 < len(plan) else 1e9; m = (t >= a+min(r, .3)) & (t < b); p = 10**(l[m]/10) if m.any() else np.array([1e-9]); p = p[p > p.max()*.02]; g[i] = np.clip(L-10*np.log10(p.mean()), -16, 14)
    return g
def curve(plan, g, n):
    """Gain in dB as a smooth line that turns quickly on the hits and slowly everywhere else."""
    T, V = [0.], [g[0]]
    for i in range(1, len(plan)): a, _, r = plan[i]; T += [a-r/2, a+r/2]; V += [g[i-1], g[i]]
    T = np.maximum.accumulate(np.array(T)); t = np.arange(0, n, 48)/SR; return np.repeat(10**(np.interp(t, T, V)/20), 48)[:n].astype(np.float32)
def limit(x, ceil=.84, look=.004, rel=.18):
    """Look-ahead peak limiter, linked across channels."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    p = np.abs(x).max(0); k = int(look*SR); n = 16; m = len(p)//n; q = p[:m*n].reshape(m, n).max(1); q = maximum_filter1d(q, 2*(k//n)+1); g = np.minimum(1, ceil/np.maximum(q, 1e-9)); c = math.exp(-n/SR/rel); o = np.empty_like(g); s = 1.
    for i in range(m): s = g[i] if g[i] < s else g[i]+(s-g[i])*c; o[i] = s
    o = uniform_filter1d(o, max(k//n, 1)); y = np.interp(np.arange(x.shape[1]), np.arange(m)*n+n/2, o); return x*y.astype(np.float32), float(20*np.log10(o.min()))
def music(n=NS, report=True, solo=None, cfg=None, plan=None):
    t = time.time(); C = cfg or CFG; F = np.zeros((2, n), np.float32); H, S, D, R = (np.zeros((2, n), np.float32) for _ in range(4)); L = np.zeros(n, np.float32); info = {}
    for k, (tg, hl, hs, dl, rear, lfe, hpf, sh) in C.items():
        if solo and k not in solo: continue
        x = np.load(f"{ST}/{k}.npy")[:, :n]; l = lufs(x, .25, 1.5); on = l[l > -65]
        if not len(on): continue
        g = 10**((tg-np.percentile(on, 95))/20); x = sosfilt(butter(2, hpf, "high", fs=SR, output="sos"), x, axis=-1).astype(np.float32)*g; x = shelf(x, sh); F += x*(1-rear*.5); H += x*hl; S += x*hs; D += x*dl; R += x*rear
        if lfe: L += x.mean(0)*lfe
        info[k] = lufs(x, .25, 1.5)
    D = pingpong(D); F += D*.8; H += D*.5; R += D*.5
    lo = hall(7.5, chans=4, seed=3); lo[2:] = np.roll(lo[2:], int(.028*SR), 1); lo[2:, :int(.028*SR)] = 0; sh_ = hall(3.6, ((60, 2.6), (250, 2.5), (500, 2.3), (1000, 2.1), (2000, 1.8), (4000, 1.3), (8000, .8), (16000, .5)), pre=.018, seed=9, chans=4, build=.02)
    hx, sx = convolve(H, lo[:2]), convolve(S, sh_[:2]); F += hx+sx; R += .80*convolve(H[::-1], lo[2:])+.62*convolve(S[::-1], sh_[2:]); del H, S, D
    L = sosfiltfilt(butter(2, 90, "low", fs=SR, output="sos"), L).astype(np.float32); st = F+.62*R; l = lufs(st, .25, 1.0); P = plan or PLAN; g = riderate(P, l, .25); c = curve(P, g, n); X = np.stack([F[0]*c, F[1]*c, 0*L, L*c*.9, R[0]*c, R[1]*c]); st = st*c
    if report:
        l2 = lufs(st, .25, 1.0); T = np.arange(len(l2))*.25; keys = list(info); print("scene    aim   got  gain | loudest stems (dB below the mix)")
        for i, (a, L_, r) in enumerate(P[:-1]):
            b = P[i+1][0]; m = (T >= a) & (T < b)
            if not m.any(): continue
            e = lambda z: 10*np.log10((10**(z[m]/10)).mean()+1e-12); base = 10*np.log10((10**(l[m]/10)).mean()+1e-12); q = sorted(((e(info[k])-base, k) for k in keys), reverse=True)[:6]; print(f"{a:6.1f} {L_:6.1f} {e(l2):6.1f} {g[i]:+5.1f} | "+"  ".join(f"{k} {v:.0f}" for v, k in q))
        print(f"mix {time.time()-t:.0f}s, integrated {integrated(st):.1f} LUFS, peak {np.abs(st).max():.2f}")
    return X, st
if __name__ == "__main__":
    X, st = music(); np.save(WORK+"/music51.npy", X); np.save(WORK+"/music_st.npy", st); y, gr = limit(st*10**(0/20)); print("limiter works at most", round(gr, 1), "dB"); write(WORK+"/music.wav", y)
