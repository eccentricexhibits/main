"""Lattice, the long bend, and the fugue."""
import random
from score import Sec, P
from part1 import LYD, OCT, MIN, NN, name, cell, check, QRUN, QRUN_LYD


def roll(s, k, a, b, v0, v1, step=0.125):
    n = int((b - a) / step)
    for i in range(n): s.hit(a + i * step, k, v0 + (v1 - v0) * i / max(1, n - 1) + (3 if i % 2 else 0))


THEME_C = check("E5:3~{from/-2} B4:1_ | F#4:2_ G#4:1_ C#5:1_ | D5:3!~ C#5:1_ | B4:2_ F#4:2_ | A4:3~ B4:1_ | C#5:2_ E5:2_ | F#5:3!~ E5:1_ | B4:4_~ |"
                "G#5:3!~ F#5:1_ | E5:2_ B4:1_ C#5:1_ | A5:3!~ G#5:1_ | E5:4_~", 4)


def lattice(sc, o):
    """five against seven against three, all inside one scale"""
    s = Sec(sc, 'Lattice', o, 92)
    c1 = [P('E4') + i for i in LYD]; c2 = [P(x) for x in ("A3", "E4", "B4", "F#4", "C#5", "B4", "F#4")]; c3 = [P(x) for x in ("D5", "A4", "E5", "C#5", "F#4")]
    for q in range(256):
        b = q / 4; arc = 6 * (0.5 - abs((b % 16) / 16 - 0.5))
        s.add('cl1', b, 0.34, c1[q % 5], 46 + min(18, q / 5) + arc + 15 * (q % 5 == 0))
        if q >= 28: s.add('cl2', b, 0.34, c2[(q - 28) % 7], 46 + min(16, (q - 28) / 6) + arc + 15 * ((q - 28) % 7 == 0))
        if q >= 64 and q % 3 == 0: s.add('mar', b, 0.2, c3[(q // 3) % 5] - 12, 44 + min(22, (q - 64) / 6))
    gl = [P(x) for x in ("E6", "B5", "F#6", "C#6", "A5", "B5", "G#5")]                       # small metal, turning in elevens against the fives and sevens
    for j, q in enumerate(range(22, 250, 11)): s.add('glk', q / 4, 1.2, gl[j % 7], 40 + min(20, j * 1.5)); j % 3 == 2 and s.add('glk', q / 4 + 0.5, 0.8, gl[(j + 2) % 7], 32 + min(16, j))
    #        bars from 5:  root  pad
    prog = [('D2', "F#4 C#5 G#5"), ('D2', "F#4 A4 E5"), ('B1', "F#4 A4 D5"), ('B1', "D4 A4 C#5"), ('F#1', "E4 A4 C#5"), ('F#1', "E4 F#4 B4"), ('E1', "D4 F#4 B4"), ('E1', "D4 G#4 C#5"),
            ('C#2', "E4 G#4 B4"), ('C#2', "E4 F#4 B4"), ('D2', "F#4 A4 C#5"), ('E1', "D4 F#4 A4")]
    s.m('melf', 0, "E5:8 | A5:8", u=1, v=54, swell=(0.2, 1.0)); s.m('melf', 8, "C#5:8", u=1, v=50, swell=(0.3, 1.0))
    for i, (r, pad) in enumerate(prog):
        b = 16 + 4 * i; R = P(r); s.ch('mel' if i >= 4 else 'melf', b, 3.98, pad, 50 + 2.2 * i)
        s.m('bass', b, f"{name(R)}:2.5- {name(R + 7)}:0.5 {name(R + 12)}:1{{from/-2}}" if i % 2 == 0 else f"{name(R)}:2- {name(R + 14)}:1{{from/-2}} {name(R + 7)}:1", u=1, v=70 + i)
        if i % 2 == 1:
            ps = [P(x) for x in pad.split()]; up = [p + 12 for p in ps if all(abs(p + 12 - q) != 1 for q in ps)]             # echoes that do not rub
            s.ch('vib', b + 1.5, 2.4, up[:2], 46); s.ch('pno', b + 2.5, 1.5, up, 40, ped=True)
    s.m('lead', 16, THEME_C, u=1, v=84, gate=1.0)
    s.m('fl', 32, "C#5:2 B4:2_ A4:4_ A4:2 B4:2_ C#5:2 D5:2_ B4:4 G#4:4_ F#4:2 A4:2_ B4:4_", u=1, v=62, gate=0.99)
    s.m('sl2', 29.5, "E4:1{from/-5} F#4:1.5~{from/-2}", u=1, v=62); s.m('sl1', 45, "D4:1{from/-3} B3:2~{bend/0/0/.4/0/1.0/-2}", u=1, v=62); s.m('sl2', 53, "C#5:1{from/-3} B4:2~{bend/0/0/.5/0/1.2/-2}", u=1, v=64)
    for b in (14.5, 30.5, 46.5): roll(s, 'G', b, b + 1.5, 10, 44)
    for b in range(32, 64):
        s.hit(b, 'r', 44 + (b % 4 == 0) * 10); s.hit(b + 2 / 3, 'r', 28)
        if b % 4 == 2: s.hit(b, 'x', 62)
        if b % 4 == 0: s.hit(b, 'k', 60)
        if b % 8 == 7: s.hits(b, "t:1, f:1 k:1", u=1 / 3, v=66)
    s.sc.ctl['reg'] += [(s.o, 'soft')]; s.sc.ctl['swell'] += [(s.o - 0.5, 92), (s.o, 30), (s.o + 48, 30)]; s.sc.ctl['leslie'] += [(s.o, 0)]
    s.ch('org', 32, 15.9, "E3 B3", 72); s.ch('org', 48, 15.9, "E3 B3", 80)
    for j, i in enumerate(LYD): s.ch('pno', 2 + 2.75 * j, 5, [40 + i, 52 + i], 50 + 2 * j, ped=True)            # the motif once more, eleven times slower than the guitar plays it
    s.m('sl1', 5, "B3:1{from/-3} E4:3.5~{from/-2}", u=1, v=60); s.m('sl2', 10.5, "A4:1{from/-3} B4:1_ G#4:3~{bend/0/0/.6/0/1.3/-2}", u=1, v=60)
    s.m('sl1', 21.5, "A3:1{from/-4} D4:1.5~{from/-2}", u=1, v=60); s.m('sl1', 37.5, "A3:1{from/-5} C#4:1.5~{from/-2}", u=1, v=62); s.m('sl2', 61, "B4:1{from/-3} G#4:1.8~{bend/0/0/.4/0/1.0/-2}", u=1, v=62)
    return 64


G1 = """
h |x.-.-.x.-.-.x.-.-.x.-.|
k |x.................x...|
x |......x.....x.........|"""
G2 = """
k |x.....-...x.......x...|
s |......X..-..X..-......|
r |x.x.x.x.x.x.x.x.x.x.x.|"""
G3 = """
k |x...x...x.x...x...x.x.|
s |......X..-..X..-....X.|
r |b.x.x.b.x.x.b.x.x.b.x.|
t |...............xx.....|"""
G4 = """
k |x.x...x.x.x.x...x.x.x.|
s |....X.....X.....X...XX|
C |x...........x.........|
f |..x.....x.....x.......|
r |b.x.b.x.b.x.b.x.b.x.b.|"""


def long_bend(sc, o):
    """eleven-eight over an E pedal while one guitar note climbs a single semitone"""
    s = Sec(sc, 'The long bend', o, 138, bar=5.5); B = 5.5; n = 18
    chords = ["E4 A4 B4", "D4 F#4 A4", "C#4 G#4 B4", "D4 G4 B4", "E4 G4 C5", "F4 B4 D5", "G4 C#5 E5", "G#4 D5 F5", "A#4 E5 G#5"]
    off = lambda x: max(0.0, min(1.0, (x - 1.5) / 14.0)) ** 1.15                    # semitones above A at bar x
    for i in range(n - 2 + 0):
        b = B * i; oct_ = i >= 10 or i == 8
        lo = "E1:3! A#1:2 D2:2 C#2:2 G#1:2" if oct_ else "E1:3! A1:2 D2:2 C#2:2 G#1:2"
        s.m('bass', b, lo, u=0.5, v=70 + 2.6 * i, gate=0.95)
        if i >= 8: s.m('pno', b, lo, u=0.5, v=60 + 2.6 * i, tr=12); s.m('pno', b, lo, u=0.5, v=56 + 2.6 * i)
        if i >= 11: s.m('bar', b, lo, u=0.5, v=70 + 2 * i, tr=12); s.m(['gL', 'gR'], b, lo, u=0.5, v=72 + 2 * i, tr=12)
        # the bending note
        pat = [(0, 3), (3, 3), (6, 3), (9, 2)] if i < 4 else [(0, 2), (2, 1), (3, 2), (5, 1), (6, 2), (8, 1), (9, 2)] if i < 8 else [(k, 1) for k in range(11)] if i < 12 else [(k / 2, .5) for k in range(22)]
        for q, d in pat:
            x = i + q / 11; s.add('lead', b + q * 0.5, d * 0.5 * 0.92, 69 + off(x), 72 + 1.8 * i + 10 * (q in (0, 3, 6, 9)), bend=[(0, 0), (d * 0.21, off(x + d / 11) - off(x))])
            if i >= 6: s.add('sl2', b + q * 0.5, d * 0.5 * 0.92, 81 + 0.82 * off(x) + 0.18 * off(x) ** 3, 62 + 2 * i + 8 * (q in (0, 3, 6, 9)))
        s.drum(b, G1 if i < 4 else G2 if i < 8 else G3 if i < 12 else G4, v=0.62 + 0.026 * i)
        if i % 2 == 0:
            c = [P(x) for x in chords[i // 2].split()]
            s.ch('mel', b, 2 * B - 0.05, c, 56 + 3 * i); s.ch('org', b, 2 * B - 0.05, [52] + [x - 12 if x - 12 - 52 != 1 else x for x in c], 90)
            if i >= 6:
                for t, p in zip(('tbn', 'ten', 'alt', 'tpt'), (52, c[0], c[1], c[2])): s.add(t, b, 2 * B - 0.3, p, 66 + 3 * i, swell=(0.45, 1.0))
            if i >= 10:                                                                       # soprano swirls between neighbours
                k = 0; hi = [c[2] + 12 if c[2] < 74 else c[2], 0]; nb = 1 if (hi[0] + 1 - 4) % 12 in (0, 1, 3, 4, 6, 7, 9, 10) else 2
                while k * 0.25 < 2 * B - 0.1: s.add('sop', b + k * 0.25, 0.25, hi[0] + (nb if k % 2 else 0), 74 + 2 * i, leg=k > 0); k += 1
    for i in (5, 9, 13): s.hits(B * i + 4.5, "s:0.5 s:0.5 t tt:0.5 t:0.5 f", u=0.25, v=76 + i)
    for i, g in ((4, 'G'), (8, 'C'), (12, 'c'), (14, 'C')): s.hit(B * i, g, 78 + 2 * i)
    for i in range(1, 9): s.m('mar', B * i, "E4:1' r:2 B4:1' r:2 A4:1' r:2 E4:1' B4:1'", u=0.5, v=52 + 3 * i); s.m('tmp', B * i + 1.5, "G4:1' r:5 C4:1'", u=0.5, v=56 + 2 * i)
    for i in (1, 3, 5): s.m('sl1', B * i + 1.5, "A3:8~{from/-2}{bend/0/0/.3/0/.9/1/1.2/1/1.7/0}", u=0.5, v=78 + 2 * i)          # a slide shows in one bar where the lead note is going in fourteen
    s.m('sl1', B * 7 + 3, "E4:3{from/-5} G4:4~{bend/0/0/.3/0/.9/-3}", u=0.5, v=88); s.m('sl1', B * 11 + 2, "B4:3{from/-7} A4:4~{bend/0/0/.2/0/.8/1}", u=0.5, v=96); s.m('sl1', B * 14, "E5:9~{from/-12}{bend/0/0/.8/0/1.8/-12}", u=0.5, v=104)
    s.m('moog', B * 12, "E4:44{bend/0/0/4.0/2/8.5/18}", u=0.5, v=88, gate=1.0, gt=0.3); s.ch('melc', B * 12, 4 * B, "E4 G4 C#5", 80)
    s.ch('moogb', B * 14, 4 * B, "E1", 96)
    # unison ascent
    up = "E4 F4 G4! F4 G4 G#4! G4 G#4 A#4! G#4 A#4 B4! A#4 B4 C#5! B4 C#5 D5! C#5 D5 E5! D5"; assert len(up.split()) == 22
    b = B * (n - 2)
    for t, tr, v in (('org', 0, 110), ('mar', 0, 108), ('xyl', 0, 104), ('zg', 0, 110), ('gL', -12, 104), ('gR', -12, 104), ('sop', 0, 104), ('alt', -12, 104), ('ten', -12, 104)):
        s.m(t, b, up, tr=tr, v=v); s.m(t, b + B, up, tr=tr + (12 if t not in ('sop', 'alt') else 0), v=min(120, v + 6))
    s.m('bass', b, up, tr=-24, v=106); s.m('bass', b + B, up, tr=-24, v=112)
    s.ch('mel', b, 2 * B, chords[8], 104); s.ch('melc', b, 2 * B, "E4 A#4 D5", 96)
    s.drum(b, G4, v=1.05); s.drum(b + B, "k |x.x.x.x.x.x.x.x.x.x.x.|\ns |xxXxxXxxXxxXxxXxxXxxXx|\nC |x.....x.....x.....x...|", v=1.0)
    e = B * n
    for t, p in (('org', "E3 A#3 D4 G#4"), ('gL', "E2 A#2"), ('gR', "E2 A#2"), ('tpt', "G#5"), ('alt', "D5"), ('tbn', "E3"), ('mar', "E5 E6"), ('pno', "E1 E2"), ('bass', "E1"), ('bar', 'E2')): s.ch(t, e, 0.22, p, 120)
    s.hits(e, "k+cx+s", v=120)
    c = s.sc.ctl; c['leslie'] += [(s.o + B * 8, 1)]; c['reg'] += [(s.o, 'growl')]; c['swell'] += [(s.o + 0.01, 26), (s.o + B * 6, 44), (s.o + B * 14, 116), (s.o + e, 122)]
    return e + 3.0


# ------------------------------------------------------------------ fugue
SUBJ = check("E4:2 A4:2! D5:3_ C#5:1_ G#4:2 A4:2_ B4:4! E5 D5_ C#5_ B4_ C5:2! A4:2_ B4 A4_ G4_ F#4_ G4:2 E4:2' F#4:2 A#4:2 B4:4!", 40)
CS = check("G#4:4 F#4 G#4_ A4_ B4_ B4:2 G#4:2 A4 G#4_ F#4_ E4_ D#4:4 E4:4 D4:2 F#4:2_ G4:4 G#4:2 B4:2_ A#4:4", 40)          # written against the answer on B
STAB = check("r:2 A4:2'{from/-2} r:2 F#4:2' r:2 E4:2'{from/-1} r:2 G#4:2' r:2 B4:2'!{from/-2} r:2 E4:2' r:2 D4:2'{from/-2} r:2 E4:2' r:2 C#4:2'{from/-1} r:2 F#4:2'!", 40)
FILI = check("E5 B4 G#4 B4 A4 C#5 F#5 E5 D#5 B4 E5 B4 A4 B4 D#5 F#5 B5 F#5 D#5 A4 G4 B4 E5 G5 F#5 D5 B4 F#4 G4 B4 D5 G5 F5 C#5 B4 G#4 A#4 C#5 F#5 A#5", 40)
FU1 = """
k |x......x..x.....|
h |x.x.x.x.x.x.x.x.|
x |....x.......x...|"""
FU2 = """
k |x..x...x..x...x.|
s |-...X..-.-..X..-|
h |x-x-x-x-x-x-x-o.|"""
FU3 = """
k |x..x..x...x..x..|
s |-..-X..-.-..X.-.|
r |x.b.x.b.x.b.x.b.|"""


def fugue(sc, o):
    s = Sec(sc, 'Fugue', o, 138); V1, V2, V3, V4 = 'sl1', ['mar', 'sop'], 'org', ['bass', 'bar']
    # exposition: slide guitar, mallets and soprano, organ, fuzz bass and baritone
    s.m(V1, 0, SUBJ, v=100, gate=0.95)
    s.m(V2, 10, SUBJ, tr=7, v=92, gate=0.95); s.m(V1, 10, CS, v=86, gate=0.97)
    s.m(V3, 20, SUBJ, tr=-12, v=96, gate=0.92); s.m('orgL', 20, SUBJ, tr=-12, v=96, gate=0.92); s.m(V2, 20, CS, tr=5, v=82); s.m(V1, 20, STAB, v=96)
    s.m('bass', 30, SUBJ, tr=-29, v=108, gate=0.95); s.m('bar', 30, SUBJ, tr=-17, v=98, gate=0.95); s.m(V3, 30, CS, tr=-12, v=92); s.m('mar', 30, FILI, v=80); s.m('fl', 30, FILI, v=74); s.m(V1, 30, STAB, tr=-5, v=96)
    s.m('bass', 20, "E1:8 r:8 E1:8 A1:4 G1:4 C2:4 F#1:4", v=80); s.ch('mel', 10, 8.6, "B3 B4", 50, swell=(0.2, 1.0))
    s.hits(4, "x rest:3 x rest:3 x", v=50); s.drum(10, FU1, v=0.7, rep=2); s.hits(18, "k rest rest k x rest rest t:0.5, t:0.5", v=70); s.drum(20, FU2, v=0.85, rep=2); s.hits(28, "k rest s, s, s rest t f", v=84)
    s.drum(30, FU3, v=0.95, rep=2); s.hits(38, "k s:0.5 s:0.5 t tt k s t f", v=94); s.hit(30, 'C', 88)
    s.ch('mel', 30, 4.9, "B4 E5", 48); s.ch('mel', 35, 4.9, "A#4 E5", 52)
    # episode: the tail falls by whole steps, tossed between hands
    tail = "B4 A4_ G#4_ F#4_ G4:2! E4:2"
    for k, tr in enumerate((12, 10, 8, 6)):
        b = 40 + 2 * k; s.m((['mar', 'sop'], ['org', 'alt'])[k % 2], b, tail, tr=tr - (0 if k % 2 == 0 else 0), v=96); s.m((['org'], ['mar', 'xyl'])[k % 2], b, "r:1 E4 B4 E5 r:1 G4 B4 E5", tr=tr - 12 + (0 if k % 2 == 0 else 12), v=76)
        r = P('B1') - 2 * k; s.m(['bass'], b, f"{name(r)}:3! {name(r)}:1, {name(r + 5)}:3! {name(r + 5)}:1,", v=100); s.m(['gL', 'gR'], b, f"{name(r + 12)}+{name(r + 19)}:3' r:1 {name(r + 17)}+{name(r + 24)}:3' r:1", v=92)
        s.m('sl1', b, "r:4 G4:2{from/-3} E4:2_", tr=tr - 12, v=88)
    s.drum(40, FU2, v=1.0, rep=2); s.hit(40, 'c', 96)
    # stretto on the bent form: four transpositions a minor third apart share one scale
    ent = "E4:2 A#4:2! D5:3_ C#5:1_ G#4:4!"
    for k, (t, tr) in enumerate(((['bass', 'bar'], 0), (['sl1', 'zg'], 3), (['org', 'orgL'], -6), (['mar', 'sop', 'xyl'], 9))):
        for q in t: s.m(q, 48 + 2 * k, ent, tr=tr + {'bass': -36, 'bar': -24}.get(q, 0), v=104)
        hold = P('E4') + tr + 4
        for q in t:
            if q not in ('mar', 'xyl', 'bass'): s.add(q, 51 + 2 * k, 11 - 2 * k - 0.2, hold + {'bar': -24}.get(q, 0), 84, leg=True)
    s.m('bass', 51, "E1:2 G1:2 G#1:2 A#1:2 B1:2 C#2:2 D2:2 E2:2 | G1:2 E1:2 A#1:2 G1:2 C#2:2 A#1:2 E2:2 C#2:2 | G2:2 E2:2 A#2:4 G2:4", v=102)
    for k, (t, tr) in enumerate((('tbn', -12), ('ten', -9), ('alt', -6), ('tpt', -3), ('sop', 12), ('moog', 15))): s.m(t, 56 + k, ent if k < 5 else "E4:2 A#4:2! D5:3_ C#5:1_", tr=tr, v=102 + 2 * k)
    s.drum(48, FU3, v=1.0); s.drum(52, FU2, v=1.05); s.drum(56, "k |x..x..x..x..x.x.|\ns |..x..x..x..x..xx|\nr |x.b.x.b.x.b.x.b.|", v=1.05); s.hit(48, 'C', 104); s.hit(56, 'c', 108)
    s.ch('mel', 56, 5.8, "E4 A#4 C#5 G5", 88); s.hits(60, "s:0.5 s:0.5 s:0.5 s:0.5 t:0.5 t:0.5 f:0.5 f:0.5", v=100)
    for t, i in (('bass', -36), ('bar', -24), ('gL', -24), ('gR', -24), ('org', 0), ('tpt', 0), ('alt', 0), ('tbn', -12), ('ten', -12), ('sop', 12)): s.m(t, 61, "E4:1 A#4:1 D5:1 C#5:1 G#4:4!", tr=i, v=114)
    s.hits(61, "k+s k+s k+s k+s k+c", v=108); s.hit(62.9, 'cx', 90)
    # percussion break: the drums learn the tune
    b0 = 64; line = []
    def seg(b, txt, u):
        for t in txt.split():
            if t != 'r': line.append((b, P(t), u))
            b += u
    seg(b0, "E5", 1); seg(b0 + 1, "E5 A#5 D6 C#6 G#5", .2); seg(b0 + 2, "G5 C#6 F6", 1 / 3); seg(b0 + 3, "B5 r D6 E6", .25)
    seg(b0 + 4, "A#5 G#5 E5 D5 A#4", .4); seg(b0 + 6, "B4 D5 E5 G5 G#5 B5 D6", 2 / 7)
    seg(b0 + 8, "C#6 A#5 G#5 G5 E5 C#5", 1 / 6); seg(b0 + 9, "r r D5 E5", .25); seg(b0 + 10, "F5 B5 E6", 2 / 3)
    seg(b0 + 12, QRUN_LYD.replace('5', '6').replace('4', '5'), .2)
    for i, (b, p, u) in enumerate(line):
        v = 100 + (10 if u >= 1 / 3 else 0) + (6 if i % 5 == 0 else 0); s.add('mar', b, u, p, v); s.add('xyl', b, u, p, v - 6)
        k = 's' if p >= 85 else 'tt' if p >= 81 else 't' if p >= 77 else 'f' if p >= 73 else 'ff'; s.hit(b, k, v)
        if u >= 1 / 3: s.hit(b, 'k', 96)
        if b < b0 + 12 and u >= .25: s.add('bcl', b, u * .8, p - 24, 92)
    for b in (0, 4, 8, 12): s.add('bass', b0 + b, 0.6, 28, 112); s.add('timp', b0 + b, .5, 40, 100); s.hit(b0 + b, 'C' if b % 8 else 'c', 100)
    s.m('sl1', b0 + 1.5, "B3:6~{from/-5}", u=0.5, v=96); s.m('sl2', b0 + 8.5, "D4:2{from/-4} A4:5~{from/-5}{bend/0/0/.5/0/1.1/-3}", u=0.5, v=96); s.m('sl1', b0 + 12.5, "F#4:6~{from/-7}{bend/0/0/.4/0/1.1/3}", u=0.5, v=98)      # guitars howl behind
    s.hit(b0, 'gong', 84); s.hits(b0 + 15.5, "s:0.5 s:0.5 s:0.5 s:0.5", v=104)
    s.ch('mel', b0, 8, "E4 G#4 D5", 62, swell=(0.3, 0.9)); s.ch('melc', b0 + 8, 7.9, "D4 F#4 B4", 72, swell=(0.3, 1.1)); s.m('moog', b0 + 12, "E3:16{bend/0/0/1.7/12}", v=84, gate=1.0)
    c = s.sc.ctl; c['reg'] += [(s.o - 1, 'emerson')]; c['swell'] += [(s.o - 1, 92)]; c['leslie'] += [(s.o - 1, 0), (s.o + 48, 1)]
    return 80


def counterpoint_report():
    """strong-beat intervals between the fugue voices; flags unresolved clashes"""
    from score import parse
    def grid(txt, tr):
        g = []
        for ps, n, _, _ in parse(txt): g += [None if ps is None else ps[0] + tr] * int(n)
        return g
    names = ['P1', 'm2', 'M2', 'm3', 'M3', 'P4', 'TT', 'P5', 'm6', 'M6', 'm7', 'M7']
    for title, vs in (('entry 2', [grid(SUBJ, 7), grid(CS, 0)]), ('entry 3', [grid(CS, 5), grid(STAB, 0), grid(SUBJ, -12)]), ('entry 4', [grid(FILI, 0), grid(STAB, -5), grid(CS, -12), grid(SUBJ, -29)])):
        bad = []; tot = 0
        for i in range(0, 40, 2):
            for a in range(len(vs)):
                for b in range(a + 1, len(vs)):
                    if vs[a][i] is None or vs[b][i] is None: continue
                    tot += 1; iv = abs(vs[a][i] - vs[b][i]) % 12
                    if iv in (1, 2, 10, 11) and i % 4 == 0 or iv in (1, 11): bad.append((i / 4, f'v{a + 1}-v{b + 1}', names[iv]))
        print(title, f'{tot} intervals checked, clashes on the beat:', bad or 'none')


def write(sc, o):
    o += lattice(sc, o); o += long_bend(sc, o); o += fugue(sc, o)
    try:
        import part4
        return part4.write(sc, o)
    except ImportError: return o


if __name__ == '__main__': counterpoint_report()
