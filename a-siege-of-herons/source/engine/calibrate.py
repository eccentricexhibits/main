"""Measure how far each sample zone is from its nominal pitch and store the correction."""
import json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from . import players as P
SR = P.SR

def err(x, guess, harm=6, span=70):
    w = (x - x.mean()) * np.hanning(len(x)); S = np.abs(np.fft.rfft(w, 2 ** 18)); df = SR / 2 ** 18
    cents = np.arange(-span, span, 1.0); sc = []
    for c in cents:
        g = guess * 2 ** (c / 1200)
        sc.append(sum(np.log(S[int(round(g * h / df)) - 1:int(round(g * h / df)) + 2].max() + 1e-9) for h in range(1, harm + 1) if g * h < 12000))
    return float(cents[int(np.argmax(sc))])

def job(a):
    kind, bank, prog = a; out = {}
    zs = P.sf(bank).zones(*prog); seen = set()
    for z in zs:
        k = z['key'][0]
        if k in seen or z['vel'][1] < 100 or z['vel'][0] > 100: continue
        seen.add(k); p = min(max(z['root'], z['key'][0]), z['key'][1]); buf = np.zeros(SR * 3)
        P.sample_note(buf, z, P.zone_src(bank, z), 0, 2.0, p, 100, 1.0, ring=kind == 'timpani')
        lo, hi = (0.12, 0.9) if kind == 'timpani' else (0.35, 1.7)
        seg = buf[int(lo * SR):int(hi * SR)]
        if np.abs(seg).max() < 1e-4: continue
        out[f"{bank}|{prog[0]}:{prog[1]}|{k}"] = round(err(seg, P.hz(p), 1 if kind == 'timpani' else 6) / 100, 3)
    return kind, out

if __name__ == '__main__':
    jobs = [(k,) + v[:2] for k, v in P.WINDS.items()] + [('tape', 'MuseScore_General_Full', (20, 49)), ('choir', 'MuseScore_General_Full', (0, 52)), ('timpani', 'FluidR3_GM', (0, 47))]
    tab = {}; P.CAL.clear()
    with ProcessPoolExecutor(4) as ex:
        for k, o in ex.map(job, jobs):
            tab.update(o); print(k, 'worst', max(map(abs, o.values())) * 100 if o else None, 'cents over', len(o), 'zones')
    json.dump(tab, open(P._CAL_FILE, 'w'), indent=0)
