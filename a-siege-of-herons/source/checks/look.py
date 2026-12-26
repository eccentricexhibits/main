"""picture of a mix: loudness over time, log-frequency spectrogram, average spectrum, stereo"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def main(path, out, a=0, b=None, marks=()):
    x, sr = sf.read(path, start=int(a * 48000), stop=None if b is None else int(b * 48000), dtype='float32'); m = x.mean(1); n = 4096; h = max(512, len(m) // 1800)
    fr = np.arange(0, len(m) - n, h); w = np.hanning(n).astype(np.float32); S = np.abs(np.fft.rfft(np.stack([m[i:i + n] for i in fr]) * w, axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / sr); ed = np.geomspace(35, 16000, 160); idx = np.searchsorted(f, ed); L = np.stack([S[:, i:max(i + 1, j)].mean(1) for i, j in zip(idx[:-1], idx[1:])], 1); LdB = 10 * np.log10(L + 1e-9)
    t = a + fr / sr; fig, ax = plt.subplots(3, 1, figsize=(17, 11), gridspec_kw=dict(height_ratios=[1, 3.2, 1.4]))
    r = np.sqrt(np.stack([(x[i:i + n] ** 2).mean(0) for i in fr])); ax[0].plot(t, 20 * np.log10(r.mean(1) + 1e-5), lw=.6); ax[0].set_ylim(-50, -5); ax[0].set_xlim(t[0], t[-1]); ax[0].grid(alpha=.3); ax[0].set_ylabel('RMS dB')
    ax[1].imshow(LdB.T, origin='lower', aspect='auto', extent=[t[0], t[-1], 0, len(ed) - 1], vmin=np.percentile(LdB, 99.7) - 62, vmax=np.percentile(LdB, 99.7), cmap='magma')
    tk = [50, 100, 200, 400, 800, 1600, 3200, 6400, 12800]; ax[1].set_yticks([np.interp(np.log(k), np.log(ed), np.arange(len(ed))) for k in tk]); ax[1].set_yticklabels(tk)
    for q, nm in marks: 
        for c in ax[:2]: c.axvline(q, color='c', lw=.8)
        ax[1].text(q, len(ed) - 8, ' ' + nm, color='c', fontsize=8)
    av = 10 * np.log10(L.mean(0) + 1e-12); ctr = np.sqrt(ed[:-1] * ed[1:]); ref = -4.5 * np.log2(ctr / 100); ref[ctr < 60] -= 8 * np.log2(60 / ctr[ctr < 60]); 
    ax[2].semilogx(ctr, av - av[(ctr > 80) & (ctr < 8000)].mean(), label='mix'); ax[2].semilogx(ctr, ref - ref[(ctr > 80) & (ctr < 8000)].mean(), '--', label='-4.5 dB/oct'); ax[2].grid(alpha=.3, which='both'); ax[2].legend(); ax[2].set_xlim(35, 16000)
    plt.tight_layout(); plt.savefig(out, dpi=70)
if __name__ == '__main__':
    from build import compose
    sc = compose(); mk = [(sc.time(b), n) for b, n in sc.marks]
    a = float(sys.argv[3]) if len(sys.argv) > 3 else 0; b = float(sys.argv[4]) if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], a, b, [(q, n) for q, n in mk if q >= a and (b is None or q < b)])
