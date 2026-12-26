"""Could real players play it?  Every written note against the range of its instrument (sounding pitch, MIDI numbers)."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from build import compose
from midi import PLAYERS
RANGE = {'sl1': (40, 91), 'sl2': (40, 91), 'gL': (40, 88), 'gR': (40, 88), 'zg': (40, 88), 'lead': (40, 91), 'cl1': (40, 88), 'cl2': (40, 88), 'bass': (28, 67), 'ab': (28, 67), 'org': (36, 96), 'orgL': (36, 96), 'orgm': (36, 96),
         'moog': (24, 108), 'moogb': (17, 72), 'pno': (21, 108), 'mel': (43, 77), 'melf': (43, 77), 'melc': (43, 77), 'sop': (56, 90), 'alt': (49, 81), 'ten': (44, 80), 'bar': (36, 69), 'tpt': (52, 84), 'tbn': (34, 72), 'fl': (60, 96), 'bcl': (34, 79),
         'mar': (36, 96), 'xyl': (60, 108), 'vib': (53, 89), 'glk': (79, 108), 'bell': (60, 79), 'timp': (38, 60)}
NAMES = 'C C# D D# E F F# G G# A A# B'.split(); nm = lambda p: f'{NAMES[round(p) % 12]}{round(p) // 12 - 1}'
sc = compose(); bad = 0
for k, (name, _) in PLAYERS.items():
    ev = sc.tr.get(k) or []
    if not ev: continue
    lo, hi = min(e.p for e in ev), max(e.p for e in ev); r = RANGE.get(k); out = [e for e in ev if r and not r[0] <= round(e.p) <= r[1]]; bad += len(out)
    print(f'{name:26s}{len(ev):6d} notes  {nm(lo):>4s} to {nm(hi):4s}' + (f'  OUT OF RANGE {len(out)}: ' + ', '.join(f'{nm(e.p)} at {sc.time(e.b):.1f}s' for e in out[:6]) if out else ''))
print(f"{'Drums':26s}{len(sc.tr['drums']):6d} notes\ntotal {sum(map(len, sc.tr.values()))}, out of range {bad}")
