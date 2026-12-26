"""who can be heard? For each section and stem: loudness after faders and rides, and how often it pokes out of the rest
of the band in at least two ear-width frequency bands (only while it is playing)."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys, json, re, os
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import render as R, band
from build import compose
SR = 48000; N = 4096; H = 2400
ED = np.array([60, 100, 160, 230, 310, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000, 2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500, 12000, 15500]); F = np.fft.rfftfreq(N, 1 / SR); IX = np.searchsorted(F, ED)
KW = None
def spec(a):
    n, p, l, lev, ride = a; x = np.load(p, mmap_mode='r'); m = np.asarray(x, np.float32); m = np.sqrt((m ** 2).mean(1)) * np.sign(m.sum(1)) if False else (m.mean(1) if m.ndim == 2 else m); fr = np.arange(0, len(m) - N, H); w = np.hanning(N).astype(np.float32); out = np.zeros((len(fr), len(ED) - 1), np.float32)
    for i in range(0, len(fr), 1500):
        S = np.abs(np.fft.rfft(np.stack([m[j:j + N] for j in fr[i:i + 1500]]) * w, axis=1)) ** 2
        out[i:i + 1500] = np.stack([S[:, a:max(a + 1, b)].sum(1) for a, b in zip(IX[:-1], IX[1:])], 1)
    g = 10 ** ((lev - l) / 10)
    if ride: g = g * 10 ** (np.interp(fr / SR, ride[0], ride[1])[:, None] / 10)
    return n, out * g / (N * N / 8)
def strips(sc, T):
    st = R.stems(sc, T)
    with ProcessPoolExecutor(4) as ex: q = list(ex.map(R._strip, sorted(st.items())))
    return [(n, p, l) + R.fader(sc, n)[0:1] + (R.fader(sc, n)[3],) for n, p, l in q if l > -90]
if __name__ == '__main__':
    sc = compose(); T = round(sc.time(sc.end) + 3.0, 2); js = strips(sc, T)
    with ProcessPoolExecutor(4) as ex: S = dict(ex.map(spec, js))
    tot = sum(S.values()); mk = [(sc.time(b), n) for b, n in sc.marks] + [(T, 'end')]; want = sys.argv[1].split(',') if len(sys.argv) > 1 else None
    # A-weighting-ish correction so that levels read like loudness
    c = np.sqrt(ED[1:] * ED[:-1]); A = 20 * np.log10(12194 ** 2 * c ** 4 / ((c ** 2 + 20.6 ** 2) * np.sqrt((c ** 2 + 107.7 ** 2) * (c ** 2 + 737.9 ** 2)) * (c ** 2 + 12194 ** 2))) + 2
    aw = 10 ** (A / 10)
    for (a, n), (z, _) in zip(mk, mk[1:]):
        if want and not any(w in n for w in want): continue
        i, j = int(a * SR / H), int(z * SR / H); rows = []; t = tot[i:j]
        for k, s in S.items():
            q = s[i:j]; on = (q * aw).sum(1) > 1e-3 * np.percentile((s * aw).sum(1), 99)
            if on.sum() < 12: continue
            smr = 10 * np.log10(q[on] / (t[on] - q[on] + 1e-12) + 1e-12); hot = (smr > -1.5) & (q[on] * aw > 1e-3 * (t[on] * aw).sum(1, keepdims=True)); clear = (hot.sum(1) >= 2).mean()
            rows.append((10 * np.log10((q[on] * aw).sum(1).mean()) - 10 * np.log10((t * aw).sum(1).mean()), k.replace('-Red_Zeppelin_4_LV2', ''), clear, on.mean()))
        print(f'== {n} {a:.0f}-{z:.0f}s  level {10 * np.log10((t * aw).sum(1).mean()):.1f}'); rows.sort(reverse=True)
        print('   ' + '  '.join(f'{k} {l:.0f}dB/{c * 100:.0f}%' for l, k, c, o in rows))
