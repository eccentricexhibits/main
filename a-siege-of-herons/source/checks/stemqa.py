"""technical check of every rendered stem: level, DC, clicks, and a small spectrogram of its busiest seconds"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import os, sys, re
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import render; C = render.CACHE; SR = 48000; OUT = render.WORK
def one(f):
    x = np.load(f'{C}/{f}', mmap_mode='r'); x = np.asarray(x, np.float32); m = x.mean(1) if x.ndim == 2 else x; nm = re.sub(r'_[0-9a-f]{10}\.npy$', '', f).replace('-Red_Zeppelin_4_LV2', '')
    n = SR // 10; k = len(m) // n; r = np.sqrt((m[:k * n].reshape(k, n) ** 2).mean(1)); pk = np.abs(m).max(); dc = m.mean() / (r.max() + 1e-9)
    # clicks: a jump in the 3rd difference far above its neighbourhood, with nothing of the sort 2 ms later
    d = np.abs(np.diff(m, 3)); w = 240; kk = len(d) // w; e = d[:kk * w].reshape(kk, w); mx = e.max(1); md = np.median(e, 1) + 1e-7 * pk; nb = np.maximum(np.roll(mx, 1), np.roll(mx, -1)); hit = np.where((mx > 14 * md) & (mx > 6 * nb) & (mx > 0.01 * pk))[0]
    bad = ~np.isfinite(m).all(); sec = np.convolve(r, np.ones(50), 'same'); c = max(2.5, np.argmax(sec) * 0.1); a = int((c - 2.5) * SR); seg = m[a:a + 5 * SR]
    N = 2048; h = 400; fr = np.arange(0, len(seg) - N, h); S = np.abs(np.fft.rfft(np.stack([seg[i:i + N] for i in fr]) * np.hanning(N), axis=1)) ** 2
    ed = np.geomspace(40, 20000, 130); fq = np.fft.rfftfreq(N, 1 / SR); ix = np.searchsorted(fq, ed); L = 10 * np.log10(np.stack([S[:, i:max(i + 1, j)].mean(1) for i, j in zip(ix[:-1], ix[1:])], 1) + 1e-12)
    return nm, pk, dc, bad, [round(i * w / SR, 2) for i in hit], c - 2.5, L
if __name__ == '__main__':
    fs = sorted(f for f in os.listdir(C) if f.endswith('.npy') and '~' not in f and (len(sys.argv) < 2 or f.split('_')[0] in sys.argv[1].split(',')))
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(one, fs))
    for nm, pk, dc, bad, hit, a, _ in res: print(f'{nm:10s} peak {pk:8.3f}  dc {dc:+.4f}  {"NON-FINITE " if bad else ""}clicks {len(hit)} {hit[:8]}')
    for g in range(0, len(res), 12):
        fig, ax = plt.subplots(4, 3, figsize=(18, 13)); ax = ax.ravel()
        for q in ax: q.axis('off')
        for q, (nm, _, _, _, _, a, L) in zip(ax, res[g:g + 12]):
            t = np.percentile(L, 99.8); q.axis('on'); q.imshow(L.T, origin='lower', aspect='auto', extent=[a, a + 5, 0, 129], vmin=t - 70, vmax=t, cmap='magma'); q.set_title(nm, fontsize=10); q.set_yticks([129 * np.log(k / 40) / np.log(500) for k in (100, 400, 1600, 6400, 16000)]); q.set_yticklabels(['100', '400', '1.6k', '6.4k', '16k'], fontsize=7)
        plt.tight_layout(); plt.savefig(f'{OUT}/stems{g // 12}.png', dpi=62); plt.close()
