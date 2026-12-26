"""Render the piece.   python build.py [out.wav] [--win FROM TO] [--solo sl1,sl2]     (seconds; stem names are in band.py)"""
import argparse, json, os, time
import numpy as np, soundfile as sf
from score import Score
import part1, part2, feel, rides
import render as R

WORK = R.WORK


def compose():
    sc = Score(); part1.call(sc); part1.loops(sc, 10); part1.head(sc, 54); part1.hymn(sc, 150); part2.write(sc, 198)
    feel.breathe(sc); rides.apply(sc)
    return sc


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out', nargs='?', default='a-siege-of-herons.wav'); ap.add_argument('--win', nargs=2, type=float); ap.add_argument('--solo'); a = ap.parse_args()
    t = time.time(); sc = compose(); T = round(sc.time(sc.end) + 3.0, 2); solo = a.solo.split(',') if a.solo else None
    st = R.stems(sc, T, only=solo); print(f'stems {time.time() - t:.1f}s  length {T}s', flush=True)
    x, info = R.mix(sc, st, T, win=a.win, solo=solo); print(f'mix {time.time() - t:.1f}s', flush=True); gf = WORK + '/drive.json'
    y, g = R.master(x, gain=json.load(open(gf)) if (a.win or solo) and os.path.exists(gf) else None)
    if not a.win and not solo: json.dump(g, open(gf, 'w'))
    sf.write(a.out, y, R.SR, subtype='PCM_24'); print(f'done {time.time() - t:.1f}s  LUFS {R.lufs(y):.1f}  peak {20 * np.log10(np.abs(y).max()):.2f}  drive {g}')
    print('raw stem LUFS', info)
