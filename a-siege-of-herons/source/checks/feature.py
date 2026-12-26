"""is the featured line on top? level of the featured group against the rest of the band, per passage; plus who fills 100-300 Hz"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import render as R
from build import compose
from salience import strips, spec, ED, SR, H
FEAT = [  # section start beat, from, to (local beats), what it is, tracks
 (10, 0, 7, 'loops: slide 1', 'sl1'), (10, 7, 24, 'loops: both slides', 'sl1 sl2'), (10, 25, 42, 'loops: brass motif', 'tbn tpt mel'),
 (54, 0, 16, 'riff', 'bass gL gR bar orgL org'), (54, 16, 32, 'head', 'alt mar zg'), (54, 32, 36, 'stabs', 'tpt alt tbn org'), (54, 36, 40, 'slide answer', 'sl1'), (54, 40, 44, 'fives run', 'mar zg sop org'), (54, 48, 64, 'fanfare', 'tpt tbn moog org'), (54, 64, 80, 'head again', 'alt mar zg org tpt xyl ten tbn'), (54, 84, 88, 'slide+moog', 'sl1 moog'),
 (150, 0, 16, 'hymn tune 1', 'sop cl1'), (150, 16, 32, 'hymn tune 2', 'sop cl1 tpt moog'), (150, 32, 48, 'lament', 'ten melf tpt'),
 (198, 0, 20, 'ostinato', 'org pno'), (198, 20, 30, 'organ solo', 'org'), (198, 30, 40, 'slide solo', 'sl1'), (198, 40, 50, 'organ solo', 'org'), (198, 50, 60, 'mallet run', 'mar xyl alt'), (198, 60, 70, 'organ solo', 'org'), (198, 70, 75, 'ensemble hits', 'org tpt alt tbn gL gR'), (198, 75, 80, 'slide', 'sl1'), (198, 80, 125, 'horn song', 'tpt moog ten mel'),
 (338, 0, 64, 'tenor chorus 1', 'ten'), (338, 64, 108, 'tenor chorus 2', 'ten'), (338, 0, 128, 'walking bass', 'ab'), (338, 0, 128, 'ride and hats', 'dr-cym dr-hats'),
 (502, 0, 16, 'lattice guitars', 'cl1 cl2'), (502, 16, 64, 'lattice lead', 'lead'), (502, 16, 64, 'lattice guitars', 'cl1 cl2'),
 (566, 0, 44, 'bending note', 'lead sl2'), (566, 44, 88, 'bending note', 'lead sl2'), (566, 44, 88, 'riff under it', 'bass pno bar gL gR'), (566, 88, 99, 'ascent', 'org mar xyl zg gL gR sop alt ten bass'),
 (668, 0, 10, 'fugue v1', 'sl1'), (668, 10, 20, 'fugue v2', 'mar sop'), (668, 20, 30, 'fugue v3', 'org orgL'), (668, 30, 40, 'fugue v4', 'bass bar'), (668, 40, 48, 'episode', 'mar sop org alt'), (668, 48, 56, 'stretto', 'bass bar sl1 zg org mar sop xyl'), (668, 64, 80, 'percussion', 'mar xyl dr-toms dr-snare dr-kick'),
 (748, 0, 32, 'guitar solo', 'lead'), (748, 32, 48, 'moog solo', 'moog'), (748, 48, 62, 'duel', 'lead moog'),
 (812, 0, 16, 'great hymn 1', 'tpt sop lead moog mel'), (812, 16, 32, 'great hymn 2', 'tpt sop lead moog mel'), (812, 32, 48, 'hush', 'sl1 fl bell'), (812, 48, 64, 'great hymn 4', 'tpt sop lead moog mel'), (812, 64, 72, 'last chord', 'lead sop tpt org'),
 # moments that carry the integration: small, but they must be heard
 (0, 0, 5, 'organ switched on', 'orgm'), (10, 7, 24.5, 'marimba learns the loop', 'mar'), (10, 16, 26, 'feedback note', 'lead'), (198, 10, 30, 'mallets in threes', 'mar'), (198, 130, 137, 'slide in the turnaround', 'sl1'),
 (338, 13, 17, 'slide behind the tenor', 'sl1'), (338, 62, 65.3, 'organ gliss', 'org'), (338, 96, 128, 'riff under the swing', 'gL gR'), (502, 2, 16, 'piano, slow motif', 'pno'), (502, 5, 16, 'slides in the lattice', 'sl1 sl2'),
 (566, 6, 33, 'slides, long bend', 'sl1'), (732, 1, 16, 'howls behind the drums', 'sl1 sl2'), (860, 0, 14, 'slide, last phrase', 'sl1'), (876, 0, 8, 'bend, last chord', 'lead'), (876, .75, 7.5, 'slide, last chord', 'sl1 sl2'), (891, 0, 7, 'organ switched off', 'orgm')]
def main():
    sc = compose(); T = round(sc.time(sc.end) + 3.0, 2); js = strips(sc, T)
    with ProcessPoolExecutor(4) as ex: S = {k.replace('-Red_Zeppelin_4_LV2', ''): v for k, v in ex.map(spec, js)}
    c = np.sqrt(ED[1:] * ED[:-1]); A = 20 * np.log10(12194 ** 2 * c ** 4 / ((c ** 2 + 20.6 ** 2) * np.sqrt((c ** 2 + 107.7 ** 2) * (c ** 2 + 737.9 ** 2)) * (c ** 2 + 12194 ** 2))) + 2; aw = 10 ** (A / 10); tot = sum(S.values())
    print('featured line against everything else (dB), share of the time it is clear, whole-band level')
    for o, a, b, nm, tr in FEAT:
        i, j = int(sc.time(o + a) * SR / H), int(sc.time(o + b) * SR / H); f = sum(S[k][i:j] for k in tr.split() if k in S); t = tot[i:j]; on = (f * aw).sum(1) > 1e-2 * np.percentile((f * aw).sum(1), 95)
        r = t - f + 1e-12; hot = (10 * np.log10(f / r + 1e-12) > -1.5) & (f * aw > 1e-3 * (t * aw).sum(1, keepdims=True)); d = 10 * np.log10((f[on] * aw).sum() / (r[on] * aw).sum())
        print(f'  {sc.time(o + a):5.0f}-{sc.time(o + b):<4.0f} {nm:22s} {d:+5.1f} dB  {100 * (hot[on].sum(1) >= 2).mean():3.0f}%   {10 * np.log10((t * aw).sum(1).mean()):.1f}   [{tr}]')
    lo = [(f'{int(ED[k])}-{int(ED[k + 1])}', k) for k in range(1, 5)]
    print('power by band (dB, whole piece), strongest contributors:')
    for nm, k in lo:
        e = {n: s[:, k].mean() for n, s in S.items()}; z = sum(e.values()); print(f'  {nm:8s} {10 * np.log10(z / (ED[k + 1] - ED[k])):6.1f} dB/Hz  ' + ' '.join(f'{n} {100 * v / z:.0f}%' for n, v in sorted(e.items(), key=lambda q: -q[1])[:9]))
if __name__ == '__main__': main()
