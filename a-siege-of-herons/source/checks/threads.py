"""Are all four influences there all the way through?  Loudness of the instruments that carry each one, section by section, against the whole band."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys, json, numpy as np, render as R
from concurrent.futures import ProcessPoolExecutor
from build import compose
SR = 48000; H = 12000                                  # quarter-second windows
WHO = {'Beefheart': 'sl1 sl2', 'Zappa': 'mar xyl vib glk bell tmp zg alt sop bcl', 'ELP': 'org orgm moog moogb pno timp tpt tbn', 'King Crimson': 'mel melf melc gL gR cl1 cl2 lead bar fl', 'jazz': 'ab ten dr-hats', 'shared': 'bass dr-kick dr-snare dr-toms dr-cym dr-perc'}


def one(a):
    n, p, l, lev, ride = a; x = np.load(p, mmap_mode='r'); m = len(x) // H; e = np.empty(m)
    for i in range(0, m, 64):
        y = np.asarray(x[i * H:min(m, i + 64) * H], np.float32); y = y.reshape(-1, H, y.shape[1] if y.ndim == 2 else 1); e[i:i + 64] = (y ** 2).mean((1, 2))
    t = (np.arange(m) + .5) * H / SR; g = lev - l + (np.interp(t, *ride) if ride else 0); return n, e * 10 ** (g / 10)


def measure():
    sc = compose(); T = round(sc.time(sc.end) + 3.0, 2); st = R.stems(sc, T); js = []
    for n, p, l in (R._strip(x) for x in sorted(st.items())):
        if l > -90: lev, _, _, ride, _, _ = R.fader(sc, n); js.append((n, p, l, lev, ride))
    with ProcessPoolExecutor(4) as ex: E = dict(ex.map(one, js))
    m = min(map(len, E.values())); tot = sum(e[:m] for e in E.values()) + 1e-12
    who = {k: sum((e[:m] for n, e in E.items() if n.split('-Red')[0] in v.split()), np.zeros(m)) for k, v in WHO.items()}
    return sc, tot, who


if __name__ == '__main__':
    sc, tot, who = measure(); t = (np.arange(len(tot)) + .5) * H / SR; mk = [(sc.time(b), n) for b, n in sc.marks] + [(sc.time(sc.end), '')]
    print(f'{"":20s}' + ''.join(f'{k:>18s}' for k in WHO)); print('level against the whole band, and share of the time it is within 20 dB of it')
    for (a, n), (z, _) in zip(mk, mk[1:]):
        k = (t >= a) & (t < z) & (tot > 1e-6); print(f'{n:20s}' + ''.join(f'{10 * np.log10(w[k].sum() / tot[k].sum() + 1e-9):10.0f} dB{100 * (10 * np.log10(w[k] / tot[k] + 1e-12) > -20).mean():4.0f}%' for w in who.values()))
    w4 = np.array([who[k] for k in list(WHO)[:4]]); on = 10 * np.log10(w4 / tot + 1e-12) > -20
    # a player rests between phrases: count an influence as present if it was heard within the last four seconds or will be within the next four
    r = 16; near = np.array([np.convolve(o, np.ones(2 * r + 1), 'same') > 0 for o in on]); k = (t < mk[-1][0])
    print('all four within a four-second reach: %.0f%% of the piece;  at the very same quarter second: %.0f%%' % (100 * near[:, k].all(0).mean(), 100 * on[:, k].all(0).mean()))
    miss = ~near.all(0) & k; e = np.flatnonzero(np.diff(np.r_[0, miss.astype(int), 0])); print('where one is missing:', [(f'{a / 4:.0f}-{b / 4:.0f}s', [q for q, v in zip(WHO, near[:, a:b].mean(1)) if v < .5]) for a, b in zip(e[::2], e[1::2]) if b - a > 4])
