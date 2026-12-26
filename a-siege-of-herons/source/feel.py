"""Tempo that breathes. Everything hangs on one beat line, so the whole band leans together."""
import math


def breathe(sc, step=1.0):
    M = {n: b for b, n in sc.marks}
    fixed = [(M['Running down'], sc.end + 50), (M['Great hymn'] + 58, M['Running down'])]             # these already have their own ritardando
    hymns = [(M['First hymn'], 48), (M['Great hymn'], 58)]
    push = [(M['The long bend'], M['Fugue'], 0.0, 0.022), (M['Open sky'], M['Great hymn'], 0.0, 0.012), (M['Swing'] + 64, M['Conducted collapse'], 0.0, 0.012), (M['Riff and head'], M['First hymn'] - 4, 0.0, 0.006)]
    old = sorted(sc.tempo); at = lambda b: [v for t, v in old if t <= b + 1e-9][-1]
    grid = sorted({round(k * step, 6) for k in range(int(sc.end / step) + 1)} | {t for t, _ in old}); new = []
    for b in grid:
        f = 1.0
        if not any(a <= b < z for a, z in fixed):
            f += 0.0035 * math.sin(2 * math.pi * b / 37.0 + 1.3) + 0.0025 * math.sin(2 * math.pi * b / 13.7 + 0.4)      # nobody is a metronome
            for a, z, p, q in push:
                if a <= b < z: f += p + (q - p) * (b - a) / (z - a)
            for a, n in hymns:                                                     # phrases of sixteen beats: lean in, then linger before the next one
                if a <= b < a + n: k = (b - a) % 16; f += 0.010 if 1 <= k < 6 else -0.018 if k == 14 else -0.040 if k == 15 else 0.0
        new.append((b, at(b) * f))
    sc.tempo = new; sc._tb = None
