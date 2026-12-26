"""harmony audit: semitone and minor-ninth rubs between held notes, longest and loudest first, per section"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sys
from collections import defaultdict
from build import compose
from part1 import NN
SKIP = {'drums', 'tmp', 'timp', 'moogb'}
def nm(p): p = int(round(p)); return f'{NN[p % 12]}{p // 12 - 1}'
def main(names, top=14, mind=0.45):
    sc = compose(); mk = sc.marks + [(sc.end, 'end')]
    for (a, n), (z, _) in zip(mk, mk[1:]):
        if names and n not in names: continue
        ev = [(e.b, e.b + e.d, e.p, e.v, t) for t, es in sc.tr.items() if t not in SKIP for e in es if e.b < z and e.b + e.d > a and e.d >= mind and not e.x.get('bend')]
        ev.sort(); tot = defaultdict(float); ex = defaultdict(list)
        for i, (b0, e0, p0, v0, t0) in enumerate(ev):
            for b1, e1, p1, v1, t1 in ev[i + 1:]:
                if b1 >= e0: break
                iv = abs(p0 - p1); ov = min(e0, e1) - b1
                if iv in (1, 13) and ov >= mind:
                    lo, hi = ((p0, t0), (p1, t1)) if p0 < p1 else ((p1, t1), (p0, t0)); k = (nm(lo[0]), nm(hi[0]), int(iv)); tot[k] += ov * min(v0, v1) / 100; ex[k].append((round(b1 - a, 2), round(ov, 2), lo[1], hi[1]))
        print(f'== {n}  ({a:.0f}-{z:.0f})  weight {sum(tot.values()):.0f} over {z - a:.0f} beats')
        for k in sorted(tot, key=lambda k: -tot[k])[:top]: print(f'   {k[0]:>4}/{k[1]:<4} {"m2" if k[2] == 1 else "m9"} {tot[k]:6.1f}  ' + '; '.join(f'@{b} x{o} {l}/{h}' for b, o, l, h in ex[k][:5]))
if __name__ == '__main__': main(sys.argv[1].split(',') if len(sys.argv) > 1 else None)
