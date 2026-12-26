"""Fourths in five (a twelve-bar blues in 5/4), then the swing section and its collapse."""
import random
from score import Sec, P
from part1 import LYD, OCT, MIN, name, cell, check, QRUN, LL, RR

FIVE_A = """
k |x.....x...x.....x...|
s |....X..-.-....X..-.-|
h |x.x.x.x.x.x.x.x.x.o.|"""
FIVE_B = """
k |x..x..x...x..x..x...|
s |....X..-....-.X...-.|
t |........xx..........|
f |..................xx|
r |x.b.x.x.b.x.x.b.x.b.|"""
FIVE_C = """
k |x.....x...x...x.x...|
s |-...X..-.-X..-X..-.-|
r |x.x.b.x.x.x.x.b.x.x.|
p |....x.........x.....|"""


def ostinato(s, b, root='E3', v=90, pno=True, bass=True, org=True):
    """the motif in straight eighths: once on the root, once a minor third up = ten eighths"""
    r = P(root)
    for k, p in enumerate([r + i for i in LYD] + [r + 3 + i for i in LYD]):
        a = 12 * (k in (0, 5))
        if org: s.add('orgL', b + 0.5 * k, 0.44, p, v + a)
        if pno: s.add('pno', b + 0.5 * k, 0.40, p - 12, v - 8 + a)
    if bass:
        lo = r - 24 if r - 24 >= 28 else r - 12
        s.m('bass', b, f"{name(lo)}:5! {name(lo)}:1, {name(lo + 12)}:2' {name(lo + 10)}:2 {name(lo + 3)}:5! {name(lo + 3)}:1, {name(lo + 15)}:2' {name(lo + 5)}:2", v=v + 6)


def fives(sc, o):
    s = Sec(sc, 'Fourths in five', o, 138, bar=5.0)
    B = lambda n: 5.0 * (n - 1)
    # --- four bars to assemble
    for n in range(1, 5): ostinato(s, B(n), v=74 + 5 * n, pno=n > 1, bass=n > 2)
    s.hits(B(1), "rest:18 h h", v=60)
    s.drum(B(2), "h |x.x.x.x.x.x.x.x.x.x.|\nk |x.........x.........|", v=0.7); s.drum(B(3), FIVE_A, v=0.85); s.drum(B(4), FIVE_A, v=0.95)
    s.hits(B(4) + 4, "s:0.5 s:0.5 t:0.5 t:0.5 tt f", v=92)
    # interlocking clean guitars: sevens on the left, fives on the right, common tones of both chords
    c1, c2 = ["E4", "A4", "D5", "B4", "A4", "D5", "B4"], ["B3", "E4", "A4", "E4", "D4"]
    def lock(b0, b1, tr=0, v=66):
        for q in range(int((b1 - b0) * 4)):
            b = b0 + q / 4
            s.add('cl1', b, 0.3, P(c1[q % 7]) + tr, v + 14 * (q % 7 == 0)); s.add('cl2', b, 0.3, P(c2[q % 5]) + tr, v + 14 * (q % 5 == 0))
    lock(B(3), B(5), 0, 60)
    def threes(b0, b1, rts, v):
        """mallets pick the motif apart, a note every three sixteenths, so that the accent never falls twice in the same place"""
        k, b = 0, b0
        while b < b1 - 0.2: n, q = divmod(b - b0, 5.0); s.add('mar', b, 0.2, P(rts[int(n)]) + 3 * (q >= 2.5) + LYD[k % 5] + 24, v + 12 * (k % 5 == 0)); k += 1; b += 0.75
    threes(B(3), B(5), ['E3'] * 2, 58)
    s.m('sl1', B(2) + 1.75, "E3:1{from/-2} G3:1_ A3:5~{bend/0/0/.12/0/.4/1/.8/0} G3:1_ E3:4~", v=84)
    s.m('sl2', B(4) + 2.5, "r:2 G4:2{from/-2} A4:4~{bend/0/0/.1/0/.3/1/.7/1} G4_ E4", v=92)
    # --- chorus one: organ and slide guitar argue over a blues
    C = lambda n: B(4 + n)
    roots = ['E3'] * 4 + ['A2'] * 2 + ['E3'] * 2 + ['B2', 'A2', 'E3', 'E3']
    for n, r in enumerate(roots, 1):
        ostinato(s, C(n), r, v=92); s.drum(C(n), (FIVE_A, FIVE_C, FIVE_A, FIVE_B)[(n - 1) % 4])
        lock(C(n), C(n + 1), {'E3': 0, 'A2': 5, 'B2': 7}[r] - (12 if r == 'B2' else 0), 54)
    threes(C(1), C(7), roots, 62); threes(C(9), C(11), roots[8:], 64)
    s.hit(C(1), 'c', 108); s.hit(C(5), 'C', 104); s.hit(C(9), 'c', 104); s.hit(C(11), 'C', 100)
    org = check("r:2 B4 D5 E5 A5 G#5 E5 C#5 B4 A4 B4 C5 E5 F5:2! E5:2 B4:2 | E5 D5 C#5 A4 B4 G#4 A4 E4 F#4 G#4 G4 B4 C5 D5 E5 F5 G5 A5 B5 C6", 20)
    s.m('org', C(1), org, v=96, gate=0.86)
    s.m('sl1', C(3), check("E4:3!~{from/-2} D4:1_ B3:2 A3:1 B3:1_ D4:2 G4:4!~{from/-1.5} F4:1_ D4:1 C4:1_ D4:1 B3:2'"
                           "| E3:2! G#3:1_ A3:3~{bend/0/0/.06/0/.26/1} G#3:2_ E3:2 G3:2! D4:1_ F4:3~{from/-1} D4:1_ C4:1 B3:1_ G3:1", 20), v=104)
    s.m('org', C(5), check("A5 G5 F#5 D5 E5 C#5 D5 A4 B4 C#5 C5 D5 E5 F5 G5 A5 A#5:2! A5:2"
                           "| D5+G5+C6:3!' r C#5+F#5+B5:3!' r:3 C5+F5+A#5:3!' r A4+D5+G5:2' E4+A4+D5:4", 20), v=98, gate=0.86)
    zp = check("E5 B4 G#4 A4 D5 C#5 B4 E4 G#4 A4 G4 C5 F5 E5 B4 G4 A4 B4 C5 D5 | " + ' '.join([cell('E5', LYD), cell('E4', LYD), cell('G5', LYD), cell('G4', LYD)]), 20)
    s.m(['mar', 'xyl', 'alt'], C(7), zp.split('|')[0], v=96); s.m(['mar', 'xyl'], C(8), zp.split('|')[1], v=98)
    s.m('sl2', C(8) + 2.5, "r:2 B4:2{from/-2} D5:3~{from/-2} C5_ B4_ G4", v=96)
    s.m('org', C(9), check("B5 A5 G#5 E5 F#5 D#5 E5 B4 C#5 D#5 D5 E5 F#5 G5 A5 B5 C6:2! B5:2 | A5 G5 F#5 D5 E5 C#5 D5 A4 G4 F#4 F4 A4 C5 E5 F5 A5 C6 A5 F5 E5", 20), v=100, gate=0.86)
    s.m('sl1', C(9) + 2.5, "r:4 B3:2{from/-3} D4:4~", v=90); s.m('sl1', C(10) + 2.5, "r:4 A3:2{from/-3} C4:4~{bend/0/0/.15/0/.4/-1}", v=92)
    hit = "E5+A5+D6:3!' E5+A5+D6:3' D5+G5+C6:2' C#5+F#5+B5:2' C5+F5+A#5:3!' C5+F5+A#5:3' B4+E5+A5:2' G4+C5+F5:2'"
    s.m('org', C(11), check(hit, 20), v=104)
    top = check("D5:3!' D5:3' C5:2' B4:2' A#4:3!' A#4:3' A4:2' F4:2'", 20)
    s.m('tpt', C(11), top, v=104); s.m('alt', C(11), top, tr=-5, v=98); s.m('tbn', C(11), top, tr=-10, v=100); s.m(['gL', 'gR'], C(11), "E2+B2:3!' E2+B2:3' D3:2' C#3:2' G2+D3:3!' G2+D3:3' F3:2' E3:2'", v=104)
    s.drum(C(11), "k |x..x..x.x.x..x..x.x.|\nc |x.........x.........|")
    s.m(['sl1'], C(12), "E4:4!~{from/-3} D4_ B3_ G#3 A3_ B3:2 G4:5!~{from/-3}{bend/0/0/.25/0/.7/1} F4_ D4_ B3_ G3:2'", v=106)
    s.hits(C(12) + 3.5, "s:0.5 s:0.5 s:0.5 s:0.5 tt t f ff", v=100)
    # --- chorus two: horns sing the motif at half speed over itself, stabs in threes
    D = lambda n: C(12 + n)
    roots2 = ['E3'] * 4 + ['A2'] * 2 + ['E3'] * 2 + ['B2', 'E3', 'E3', 'E3']
    for n, r in enumerate(roots2, 1):
        fade = {10: 86, 11: 74, 12: 60}.get(n, 96)
        ostinato(s, D(n), r, v=fade, bass=n < 10, pno=n < 11)
        if n < 10: s.drum(D(n), (FIVE_C, FIVE_B, FIVE_C, FIVE_B)[(n - 1) % 4], v=1.0); lock(D(n), D(n + 1), {'E3': 0, 'A2': 5, 'B2': -5}[r], 52)
    threes(D(1), D(4), roots2, 68); threes(D(5), D(8), roots2[4:], 70)
    song = check("E4:3 A4:3_ D5:4!_~ C5:6_ B4:4_ | C#5:6_ G#4:4_ G4:3 C5:3_ F5:4!_~ | E5:6_ D5:4_ E5:6_ B4:4_ | C#5:3 D5:3_ E5:4_ F5:3_ E5:3_ C5:4_ |"
                 "F#5:6! E5:2_ D5:2_ F5:6! E5:2_ C5:2_ | G5:3! F#5:3_ C#5:4_ A#4:3 F5:3_ A5:4!_~ | G#5:6_ E5:4_ G5:6!_ E5:4_ | D5:3 C#5:3_ G#4:4_ F5:3 E5:3_ B4:4_ | A5:6!~ G#5:4_ G5:6!~ F#5:4_", 20)
    s.m('tpt', D(1), song, v=98, gate=0.99); s.m('moog', D(1), song, v=92, gate=0.99); s.m('ten', D(1), song, tr=-12, v=92, gate=0.99)
    s.m('mel', D(5), '|'.join(song.split('|')[4:]), v=78, gate=0.99)
    for i in range(30):                                                        # quartal stabs every three eighths, sliding across the bars
        b = D(1) + 1.5 * i; n = int((b - D(1)) // 5); half = ((b - D(1)) % 5) >= 2.5; r = P(roots2[n]) + 12 + 3 * half
        if n < 9: s.ch('org', b, 0.3, [r + 5, r + 10, r + 15 if half else r + 9], 84)
    s.m('sl1', D(2) + 1.5, "r:2 B3:2{from/-2} D4_ E4:3~{from/-1}", v=90); s.m('sl2', D(4) + 2.5, "G4:2{from/-2} A4:4~{bend/0/0/.1/0/.3/1/.6/0} G4_ E4_ D4:2", v=94)
    s.m('sl1', D(6), "D4:4~{from/-3} C#4_ A3_ G3:4~{bend/0/0/.1/0/.35/1}", v=94); s.m('sl2', D(8) + 2.5, "r:2 C5:2{from/-3} B4_ G4_ F4:4~", v=96)
    s.m(['mar', 'xyl'], D(4) + 2.5, cell('G4', LYD) + ' ' + cell('G5', LYD), v=92); s.m(['mar', 'xyl'], D(8) + 2.5, cell('G5', LYD) + ' ' + cell('G4', LYD), v=94)
    s.hit(D(1), 'c', 110); s.hit(D(5), 'C', 106); s.hit(D(7), 'c', 98); s.hit(D(9), 'C', 108)
    # --- last three bars: the dotted eighth becomes the new beat
    m = Sec(sc, None, s.o + D(10), None, swing=0.63, scale=0.75)
    swing_kit(m, 0, 5, first=True); m.m('ab', 4, "E2:2 r:2 E2:2 r:2 | E2:2 F#2:2 G#2:2 B2:2 | D3:2 C#3:2 B2:2 G#2:2 | F2:2 E2:2 D2:2 B1:2", u=0.5, v=96, gate=0.96)
    m.ch('vib', 9.5, 1.4, "D4 G4 B4", 62); m.ch('pno', 11.5, 0.5, "D4 G#4 C5 F5", 66); m.ch('pno', 15.5, 0.4, "D4 G#4 C5 G5", 74); m.ch('pno', 17, 1.2, "C4 D4 G#4 G5", 72)
    s.m('mel', D(10), "D5:20 | G#4:20 | G4:20", v=54)
    m.m('sl1', 5, "r:1 G4:1{from/-3} A4:3~{bend/0/0/.12/0/.32/1/.65/0} G4:1_ E4:1_ D4:1_ E4:3~{from/-1}", u=0.5, v=90)      # the blues says goodbye in swing time
    return D(13)


# ------------------------------------------------------------------ swing
def swing_kit(m, b0, bars, v=1.0, first=False, comp=None, seed=3):
    r = random.Random(seed)
    for n in range(bars):
        b = b0 + 4 * n
        for q, k, x in ((0, 'r', 84), (1, 'r', 96), (1.5, 'r', 70), (2, 'r', 84), (3, 'r', 96), (3.5, 'r', 72)): m.hit(b + q, k, x * v * r.uniform(0.92, 1.05))
        if not first or n > 0: m.hit(b + 1, 'p', 74 * v); m.hit(b + 3, 'p', 78 * v)
        if not first:
            for q in range(4): m.hit(b + q, 'k', 34)
            for q, k, x in (comp or COMP)[n % len(comp or COMP)]: m.hit(b + q, k, x * v)


COMP = [((1.5, 's', 58), (3.5, 's', 44)), ((2.5, 'k', 84), (3, 's', 62)), ((0.5, 's', 40), (1.5, 'k', 80)), ((2.5, 's', 74), (3.5, 'k', 88)),
        ((1, 's', 36), (1.5, 's', 64), (3.5, 'k', 78)), ((0.5, 'k', 76), (2.5, 's', 66)), ((3, 's', 48), (3.5, 's', 70)), ((0.5, 's', 70), (1.5, 's', 52), (2.5, 't', 74), (3.5, 'f', 80))]
FORM = ['A'] * 4 + ['C'] * 4 + ['Eb'] * 2 + ['F#'] * 2 + ['F'] * 2 + ['E'] * 2
VOX = {'A': ("E3 A3 D4 G4 B4", "G3 C4 D4 A4"), 'C': ("G3 C4 F4 A#4 D5", "A#3 D#4 F4 C5"), 'Eb': ("A#3 D#4 G#4 C#5 F5", "C#4 F#4 G#4 D#5"),
       'F#': ("C#4 F#4 B4 E5 G#5", "E3 A3 B3 F#4"), 'F': ("E3 A3 B3 E4 G4", "A3 B3 E4 G4"), 'E': ("G#3 C4 D4 G4", "D4 G#4 C5 F5")}
PADS = {'A': "G4 D5", 'C': "A#4 D5 F5", 'Eb': "C#5 D#5 G#5", 'F#': "E4 A4 B4", 'F': "A4 B4 E5", 'E': "G#4 D5"}
WALK1 = check("A1 C2 D2 E2 | G2 F#2 E2 D2 | C2 D2 E2 G2 | A2 G2 E2 B1 | C2 D#2 F2 G2 | A#2 A2 G2 F2 | D#2 F2 G2 A#2 | C3 A#2 G2 E2 |"
              "D#2 F2 F#2 G#2 | A#2 C#3 A#2 G2 | F#2 A2 B2 C#3 | E3 C#3 B2 G2 | F2 A2 B2 C3 | E3 C3 B2 A2 | E2 G#2 A#2 C3 | D3 C3 A#2 G#2", 4)
WALK2 = check("A2 B2 C3 D3 | E3 D3 C3 G2 | A2 E2 C2 D2 | D#2 E2 G2 B2 | C3 D3 D#3 F3 | G3 F3 D#3 A#2 | C3 G2 F2 D#2 | D2 F2 G2 E2 |"
              "D#2 A#2 G#2 F#2 | F2 D#2 C#2 G2 | F#2 E2 C#2 B1 | A1 B1 C#2 E2 | F2 E2 C2 B1 | A1 C2 E2 F2 | E2 F2 G2 G#2 | A#2 C3 D3 E3", 4)
SOLO1 = check("r:3 E4 A4_ D5:3!~ | C5_ G4:4~ r A4 B4_ | C5 B4_ A4 G4_ E4 D4_ E4 G4_ | A4:3 C5_ D5 E5_ r:2 |"
              "r G4 C5_ F5:3!~ D#5_ A#4 | r:2 G4 A4_ A#4 C5_ D5 D#5_ | F5 D5_ D#5 C5_ D5 A#4_ G4:2 | r F4 G4_ A#4 C5_ C#5 D5:2_ |"
              "D#5:3! C#5_ A#4 G#4_ F#4 F4_ | G#4 A#4_ C#5 D#5_ F#5:2 F5_ C#5 | E5! C#5_ B4 A4_ G#4 A4_ B4 C#5_ | E5:3~ F#5_ E5 C#5_ B4:2 |"
              "r C5 E5_ B4 A4_ G4 E4_ F4_ | G4 A4_ B4 C5_ E5:4~ | r D5 C5_ A#4 G#4_ G4 F4_ E4 | G#4 A#4_ C5 D5_ F5 E5_ r:2", 8)
SOLO2A = check("E5! E5' r E5! r D5 E5:2~{growl/.5} | G5:3!~{growl/.6} E5_ D5 C5_ A4:2", 8)
SOLO2B = check("A4:3 r E5!{from/-2} G5:3~{growl/.7} | G5! F5_ D#5 C5_ D5 A#4_ C5 G4_ | A#4 C5_ D#5 F5_ G5 A5_ A#5:2 | G5 r G5' G5' F5 D#5_ C5:2 | r A#4 C5_ D5 F5_ G5 G#5:2_ |"
               "A#5:3!~{growl/.7} G#5_ F#5 D#5_ C#5 A#4_ | D#5 F5_ F#5 G#5_ A#5 G#5_ F#5 F5_ | A5:4!~{growl/.8} G#5_ F#5 E5_ C#5_ | C#5 E5_ F#5 A5_ B5 A5_ F#5 E5_ |"
               "E5:3! B5_ A5 G5_ E5 C5_ | B4 C5_ E5 G5_ A5:4~{growl/.7} | G#5! G5_ F5 E5_ D5 C5_ A#4 G#4_ | G4 G#4_ A#4 C5_ D5:4~{growl/.9}", 8)


def swing(sc, o):
    s = Sec(sc, 'Swing', o, 184, swing=0.63)
    s.m('ab', 0, WALK1, u=1, v=94, gate=0.97); s.m('ab', 64, WALK2, u=1, v=98, gate=0.97)
    swing_kit(s, 0, 16, 0.92); swing_kit(s, 64, 16, 1.06, seed=8)
    s.hit(0, 'C', 84); s.hits(62.5, "s:0.5 s:0.5 t:0.5 t:0.5 f:0.5 f:0.5", u=1, v=92); s.hit(64, 'c', 100); s.hit(96, 'C', 100)
    rh = [((0.5, .4), (2, 1.2)), ((1.5, 1.0),), ((0, .4), (1.5, .4), (3.5, .6)), ((2.5, 1.2),), ((0.5, .3), (1.5, .3), (3, .8)), ((1, .8), (3.5, .4))]
    for n in range(32):
        ch = FORM[n % 16]; b = 4 * n
        for j, (q, d) in enumerate(rh[(n * 5 + n // 4) % 6]):
            s.ch('pno', b + q, d, VOX[ch][(n + j) % 2], 62 + (n >= 16) * 12 + 6 * (j == 0))
        if n % 2 == 1 and n < 16: s.ch('vib', b + 2.5, 2.4, VOX[ch][1], 54)
        if n % 4 == 0 and n < 16: s.ch('mel', b, 15.6 if ch in 'AC' else 7.6, PADS[ch], 40)
    s.m('ten', 0, SOLO1, u=0.5, v=92)
    s.m('ten', 64, SOLO2A, u=0.5, v=104); s.m('ten', 72, "A4 B4_ C5_ D5 E5_ G5_ E5 D5_ C5_ B4 G4_ E4_", u=1 / 3, v=100, st=True); s.m('ten', 76, SOLO2B, u=0.5, v=106)
    for n, d in ((16, 15.6), (20, 15.6), (24, 7.6), (26, 7.6), (28, 7.6), (30, 7.6)): s.ch('mel', 4 * n, d, PADS[FORM[n - 16]], 52 + 3 * (n - 16))
    wk = [p for p in range(P('C4'), P('C6') + 1) if p % 12 in (0, 2, 4, 5, 7, 9, 11)]                          # palm up the organ keys into the second chorus
    for j, p in enumerate(wk): s.add('org', 62.2 + 1.8 * j / len(wk), 0.13, p, 90, st=True)
    s.ch('org', 64, 1.3, "A3 D4 G4 C5 E5", 96)
    for n in range(24, 32):                                                    # the riff from the beginning is trying to get back in
        q = P({'Eb': 'D#2', 'F#': 'F#2', 'F': 'F2', 'E': 'E2'}[FORM[n - 16]]); v = 82 + 4 * (n - 24)
        for t in ('gL', 'gR'): s.ch(t, 4 * n, 1.35, [q, q + 7], v); s.ch(t, 4 * n + 1.5, 1.35, [q + 6, q + 13], v - 4)
    # slide guitars comment where the tenor breathes
    s.m('sl1', 13, "E4:1{from/-2} G4:1_ A4:3~{bend/0/0/.08/0/.26/1/.5/0} G4:1_ E4:2'", u=0.5, v=92); s.m('sl2', 28.5, "C5:1{from/-2} A#4:1_ G4:3~{from/-1} F4:1_ D#4:1_", u=0.5, v=90)
    # the crooked guitars creep back under the swing, in loops of seven and five eighths
    tr = {'A': 5, 'C': 8, 'Eb': -1, 'F#': 2, 'F': 1, 'E': 0}
    pos = 32.0; i = 0
    while pos < 126:
        ch = FORM[int(pos // 4) % 16]; v = 66 + pos * 0.22
        s.m('sl1', pos, "E3! G3_ A3:2{bend/0/0/.04/0/.16/1} D4 r B3", u=0.5, v=v, tr=tr[ch]); pos += 3.5; i += 1
    pos = 66.0; i = 0
    while pos < 126:
        ch = FORM[int(pos // 4) % 16]; s.m('sl2', pos, "D5 B4_! r G4 E4", u=0.5, v=70 + (pos - 64) * 0.4, tr=tr[ch]); pos += 2.5
    # backgrounds in the second chorus, then everyone starts talking at once
    bg = [("A", 0), ("A", 8), ("C", 16), ("C", 24), ("Eb", 32), ("F#", 40)]
    for ch, q in bg:
        vx = [P(x) for x in VOX[ch][0].split()]
        for t, p in zip(('tbn', 'alt', 'tpt'), (vx[1], vx[3], vx[4])):
            s.add(t, 64 + q, 0.4, p, 92); s.add(t, 64 + q + 1.5, 0.35, p, 96); s.add(t, 64 + q + 2.5, 3.2, p + (0 if t != 'tpt' else 0), 80, swell=(0.3, 1.0), fall=2.5)
    s.m(['alt', 'zg'], 84, "G4! C#5_ F5:2! E5:2 B4 D5_ r G5:2! F5 E5 D5_ A#4' r", u=0.5, v=94, tr=-4 + 1)
    r = random.Random(77)
    def babble(t, a, b, lo, hi, dens, v0, v1, sc_=(0, 1, 3, 4, 6, 7, 9, 10), root=4):
        p = (lo + hi) // 2; x = a
        while x < b:
            d = r.choice(dens); p += r.choice([-7, -4, -3, -2, -1, 1, 2, 3, 4, 6, 8]);
            p = lo + (lo - p) if p < lo else hi - (p - hi) if p > hi else p
            while (p - root) % 12 not in sc_: p += 1
            f = (x - a) / max(1e-6, b - a); op = {}
            if r.random() < 0.18: op['growl'] = 0.8
            if r.random() < 0.2: op['fall'] = r.choice([2, 4, 7])
            if r.random() < 0.2: op['scoop'] = r.choice([1, 2, 3])
            if r.random() > 0.12: s.add(t, x, d * r.choice([0.6, 0.95, 1.0]), p, v0 + (v1 - v0) * f + r.uniform(-10, 10), st=True, leg=r.random() < 0.45, **op)
            x += d
    babble('sop', 108, 128, 62, 84, [1 / 3, 1 / 3, 1 / 4, 0.5, 1.0], 74, 108); babble('tpt', 116, 128, 58, 78, [1 / 3, 0.5, 0.25, 1.5], 72, 104)
    # --- conducted chaos: blocks of noise, cut dead, with something small in each hole
    k = Sec(sc, 'Conducted collapse', o + 128, None); r2 = random.Random(5)
    def block(a, b, v=1.0):
        nonlocal s
        keep = s; s = k
        babble('sop', a, b, 64, 88, [0.2, 0.25, 1 / 3, 0.75], 96 * v, 116 * v); babble('ten', a, b, 50, 78, [0.25, 1 / 3, 0.5, 1.0], 98 * v, 116 * v)
        babble('tpt', a, b, 58, 82, [0.25, 0.5, 1 / 3], 88 * v, 110 * v); babble('tbn', a, b, 42, 64, [0.5, 0.75, 1 / 3], 88 * v, 108 * v)
        s = keep
        x = a
        while x < b - 0.2:
            p = r.randint(46, 70); g = r.choice([-5, -3, 2, 4, 6, 9]); d = r.choice([0.5, 0.75, 1.0])
            k.add('sl1', x, d, p, 104, bend=[(0, 0), (0.05, 0), (0.05 + 0.2 * d, g)]); k.add('sl2', x + 0.25, d * 0.7, p + r.choice([5, 6, 11, 13]), 100, bend=[(0, 0), (0.12, -g / 2)]); x += d
        x = a
        while x < b - 0.1:
            c = r.randint(40, 84); k.ch('pno', x, 0.2, [c, c + 1, c + 3, c + 6], 88 + r.randint(0, 24)); x += r.choice([0.25, 0.5, 0.5, 0.75])
        x = a
        while x < b - 0.05:
            k.hit(x, r.choice(['s', 's', 't', 'tt', 'f', 'ff', 'k', 'k', 'S']), r.randint(70, 118)); x += r.choice([1 / 6, 1 / 6, 0.25, 0.25, 1 / 3])
        x = a
        while x < b - 0.3:                                                      # underneath it all, two guitars that only know the riff
            d = min(b - x, r2.choice([0.5, 0.75, 0.75, 1.0])); lo = r2.choice([40, 40, 40, 46, 43])
            for t in ('gL', 'gR'): k.ch(t, x, d * 0.8, [lo, lo + 6], 100 + r2.randint(0, 14))
            x += d
        for x in (a, a + 1.75, a + 3.5, a + 5.25):
            if x < b: k.hit(x, r.choice(['c', 'C', 'spl', 'G']), 104)
        k.ch('org', a, b - a - 0.05, "E3 F3 A#3 B3 E4 F4", 100); k.m('ab', a, ' '.join(name(r.choice([28, 31, 34, 35, 40, 41, 44, 47])) for _ in range(int((b - a) * 2))), u=0.5, v=100)
        k.hit(b, 'cx', 112); k.hit(b, 'k', 112)
    block(0, 7); k.m(['mar', 'xyl'], 7.5, QRUN.split(' C#5')[0], u=0.2, v=92); k.m('tmp', 7.5, "G4 C4 G4 r C4", u=0.6, v=86)
    block(11, 17); k.m('bcl', 17.75, "E3:1! r:0.5 A#2:1.5{fall/3}", u=1, v=112); k.hits(18.0, "cow rest cow", u=0.75, v=80)
    k.ch('vib', 20.0, 1.6, "C4 E4 G4 B4 D5", 66, ped=True); k.ch('pno', 20.0, 0.9, "C2 G2 E3", 54)                 # a lounge chord, wrong room
    block(22, 29); k.m('moog', 22, "E4:7{bend/0/0/2.2/19}", u=1, v=100)
    for i in range(7): k.ch('mel', 22 + i, 1.0, [64 + i, 65 + i, 70 + i], 70 + 6 * i)
    # five hits: the motif, tritone form, everybody
    hb = 29.5
    for (q, d), i in zip(((0, .4), (1, .4), (2, .4), (2.5, .4), (3, .9)), OCT):
        for t, off in (('bass', 28), ('bar', 40), ('gL', 40), ('gR', 40), ('org', 52), ('tpt', 64), ('alt', 64), ('tbn', 52), ('sop', 76), ('mar', 64), ('pno', 40)): k.add(t, hb + q, d, off + i, 116)
        k.hit(hb + q, 'k', 118); k.hit(hb + q, 's', 104); k.hit(hb + q, 'cx' if q < 3 else 'c', 108)
    k.hit(hb + 3.9, 'cx', 90)
    return 128 + 36


def write(sc, o):
    n = fives(sc, o); o += n
    n = swing(sc, o); o += n
    try:
        import part3
        return part3.write(sc, o)
    except ImportError: return o
