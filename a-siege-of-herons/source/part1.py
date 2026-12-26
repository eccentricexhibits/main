"""Opening call, crooked loops, the riff and head, first hymn."""
from score import Sec, P

LYD, OCT, MIN = (0, 5, 10, 9, 4), (0, 6, 10, 9, 4), (0, 5, 10, 8, 3)      # the motif: plain fourth, bent fourth, blues
NN = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def name(p): return f'{NN[p % 12]}{p // 12 - 1}'
def cell(root, form, u=''): return ' '.join(name(P(root) + i) + u for i in form)


def check(text, units):
    """every |-separated bar must add up"""
    from score import parse
    for i, bar in enumerate(text.split('|')):
        s = sum(n for _, n, _, _ in parse(bar))
        assert abs(s - units) < 1e-6, f'bar {i + 1}: {s} units, wanted {units}: {bar}'
    return text


# ------------------------------------------------------------------ opening
def call(sc):
    a = Sec(sc, 'Call', 0.0, 69)
    a.m('sl1', 0.5, "E3:3! A3:6~{bend/0/0/.12/0/.42/1} D4:1 C#4:2_ G#3:4{bend/0/0/.34/0/.80/-1} r:1 E3:1'!", v=104)
    a.m(['mar', 'bcl'], 5.25, "E3:1' A#3:1'!", v=98); a.m('tmp', 5.25, "C4:1 G4:1", v=80)
    a.m('sl1', 6.25, "B3:2{from/-2} D4:1 E4:3~{from/-1.5} D4:1_ A#3:2{bend/0/0/.12/0/.42/-1} G3:1_ E3:1' E3:1'!", v=108)
    a.ch('org', 9.25, 0.16, "E3 A#3 D4 G#4", 100); a.hits(9.25, "k+c s:0.5 s:0.5 t:0.5 f:0.5", u=0.25, v=84)
    a.ch('mel', 2.6, 7.4, "E3 B3", 44, swell=(0.0, 1.0))
    a.hits(3.5, "G", v=30); a.hit(7.4, 'gong', 40)
    a.ch('orgm', 0.1, 5.1, "E2 B2 E3", 90, mot='up')                               # somebody switches the organ on


LL = ["E3:2! G3:1 A3:3{bend/0/0/.05/0/.22/1} G3:2 E3:1 D3:2 E3:3", "E3:2! G3:1 A#3:3{bend/0/0/.10/0/.30/-1} G3:2_ E3:1 D3:1 E3:1 E3:3'",
      "E3:2! G3:1 A3:3{bend/0/0/.05/0/.22/1} D4:2_ B3:1 G3:2_ E3:3"]
RR = ["D5:1 C#5:2! G#4:2 B4:1 A#4:2 r:2", "D5:1 C#5:2! G#4:2 B4:1 A#4:2{bend/0/0/.08/0/.2/-1} E4:2'", "D5:1_ C#5:2! G#4:1 G#4:1' B4:1 A#4:2 r:2"]
BB = "E2:3! E2:1' r:1 D2:2 r:1 A#1:2 B1:3 G1:3 r:2 A1:3{bend/0/0/.08/0/.26/1} A#1:2 r:2 E2:2 F2:2 G2:3 G#2:3"


def loops(sc, o, beats=42, intro=7.0, seedshift=0):
    """7/8 against 5/8; the drummer plays one guitar with the feet and the other with the hands."""
    s = Sec(sc, 'Crooked loops', o, 138)
    for i in range(int(beats / 3.5)): s.m('sl1', i * 3.5, LL[(0, 1, 0, 2)[i % 4]], v=92 + (i % 3) * 3)
    for i in range(int((beats - intro) / 2.5)): s.m('sl2', intro + i * 2.5, RR[(0, 0, 1, 2, 0)[i % 5]], v=90)
    lo = {0: ('k', 100), 3: ('k', 70), 10: ('f', 74), 12: ('ff', 60)}; ro = {1: ('s', 104), 3: ('tt', 62), 5: ('s', 34), 6: ('t', 70), 9: ('s', 30)}
    for q in range(int(beats * 4)):
        b = q / 4
        if q % 14 in lo and (b >= intro or q % 14 == 0):
            k, v = lo[q % 14]; s.hit(b, k, v)
        if b >= intro and (q - intro * 4) % 10 in ro:
            k, v = ro[int((q - intro * 4) % 10)]; s.hit(b, k, v if b > intro + 5 else v * 0.75)
        if q % 2 == 0 and b < beats: s.hit(b, 'cow' if b < intro and q % 14 == 8 else 'h', (64 if q % 10 == 0 else 44) if b >= intro else 36)
    c = beats - 17.5                                                           # last full cycle: everyone joins
    for k in (0, 1): s.m('bass', c + 8.75 * k, BB, v=94)
    for k in range(7):
        s.m('mar', c + 2.5 * k, "D5:1 C#5:2! G#4:2 B4:1 A#4:2 r:2", v=78 + 4 * k); s.m('mar', c + 2.5 * k, "A4:1 G#4:2! D#4:2 F#4:1 F4:2 r:2", v=66 + 4 * k)
    five = [(0, 1, 'D5'), (1, 2, 'C#5'), (3, 2, 'G#4'), (5, 1, 'B4'), (6, 2, 'A#4')]
    for i in range(int((c - intro) / 2.5)):                                    # until then the marimba learns the second guitar's loop, one note more each time
        for q, n, p in [five[j] for j in (1, 0, 2, 4, 3)[:i + 1]]: s.add('mar', intro + 2.5 * i + q / 4, n * 0.22, p, 66 + 3 * i + 12 * (p == 'C#5'))
    for i in range(2, 7): s.ch('org', 3.5 * i, 0.16, 'E3 A#3' if i % 2 else 'E3 A3', 90)      # the organ marks the top of every seven
    s.add('lead', 9, c - 9 + 3.4, 'E5', 78, vib=(0.16, 5.2, 2.0))              # and one feedback note fades in behind
    for k, i in enumerate(OCT):                                                # the motif, one note per seven-eight loop
        sw = (0.45 + 0.1 * k, 0.62 + 0.095 * k)
        s.add('tbn', c + 3.5 * k, 3.45, 52 + i, 74 + 8 * k, swell=sw, leg=k > 0); s.add('tpt', c + 3.5 * k, 3.45, 64 + i, 60 + 10 * k, swell=sw, leg=k > 0)
        s.add('mel', c + 3.5 * k, 3.5, 64 + i, 70 + 6 * k); s.add('mel', c + 3.5 * k, 3.5, 58 + i - 6 * (i > 6), 62 + 6 * k)
    for b, ps, v in ((c, "E3 A#3 D4", 84), (c + 7, "E3 A#3 D4 G#4", 92), (c + 10, "G3 C#4 F4", 90), (c + 14, "A#3 E4 G#4 C#5", 104)):
        s.ch('org', b, 0.45, ps, v)
    s.ch('org', c + 5, 12.4, "E2 B2 E3 A#3", 90); s.sc.ctl['swell'] += [(s.o + c, 30), (s.o + c + 5, 26), (s.o + beats - 0.2, 118), (s.o + beats, 112)]
    s.hits(beats - 2.5, "s s t t s! t f f ff! f", u=0.25, v=88)
    # tutti stop
    s.ch(['org'], beats, 0.3, "E3 A#3 D4 G#4 C#5", 118); s.ch(['gL', 'gR'], beats, 0.3, "E2 A#2 D3", 118); s.add('bass', beats, 0.3, 'E1', 120)
    s.ch('tpt', beats, 0.28, "D5", 115); s.ch('alt', beats, 0.28, "G#4", 112); s.ch('tbn', beats, 0.28, "E3", 112); s.ch('mar', beats, 0.2, "E4 D5", 112)
    s.hits(beats, "k+cx", v=118)
    s.m('sl1', beats + 0.75, "A3:2{bend/0/0/.04/0/.24/1}", v=96); s.hits(beats + 1.25, "s:0.5, s:0.5 s:0.5 t:0.5 f:1!", u=0.25, v=92)
    return s


# ------------------------------------------------------------------ riff and head
def riff(s, b, tr=0, v=100, gtr=True, sax=True, org=True, bass=True, healed=False):
    """sixteen eighths felt as 7 + 9; 'healed' swaps the tritone for the fourth"""
    if not healed:
        lo = "E1:3! E1:1, A#1:4 D2:2 C#2:2 G#1:2 | E1:3! E1:1, G1:4 B1:3 B1:1, A#1:2 G1:2 F1:2"
        gt = "E2+B2:4! A#2+E3:4 D3:2 C#3:2 G#2:2 | E2+B2:4! G2+D3:4 B2+F3:4 A#2:2 G2:2 F2:2"
        ln = "E2:4! A#2:4 D3:2 C#3:2 G#2:2 | E2:4! G2:4 B2:4 A#2:2 G2:2 F2:2"
    else:
        lo = "E1:3! E1:1, A1:4 D2:2 C#2:2 G#1:2 | E1:3! E1:1, G#1:4 B1:3 B1:1, A1:2 F#1:2 D2:2"
        gt = "E2+B2:4! A2+E3:4 D3+A3:2 C#3+G#3:2 G#2+D#3:2 | E2+B2:4! G#2+E3:4 B2+F#3:4 A2+E3:2 F#2+C#3:2 D3+A3:2"
        ln = "E2:4! A2:4 D3:2 C#3:2 G#2:2 | E2:4! G#2:4 B2:4 A2:2 F#2:2 D3:2"
    if bass: s.m('bass', b, lo, v=v, tr=tr, gate=0.95)
    if gtr: s.m(['gL', 'gR'], b, gt, v=v, tr=tr, gate=0.80)
    if sax: s.m('bar', b, ln, v=v - 4, tr=tr, gate=0.86)
    if org: s.m('orgL', b, ln, v=v, tr=tr, gate=0.88)


HEAD_A = check("E4 A#4 D5:2! C#5:2 G#4 B4 r E5:2! D5 C#5 B4 G4' r | G#4:2! r E4 F4 G4 G#4 A#4 B4:2! r D5 C#5 A#4 E4:2'", 16)
HEAD_B = check("G4 C#5 F5:2! E5:2 B4 D5 r G5:2! F5 E5 D5 A#4' r | B4:2! r G4 G#4 A#4 B4 C#5 D5:2! r F5 E5 C#5 G4:2'", 16)
SLIDE1 = check("E4 G4 A4:4!~{bend/0/0/.08/0/.30/1} G4_ E4 D4:2{from/-1} E4:2' r:4", 16)
SLIDE2 = check("r:1 B4 D5 E5:3~{from/-2} D5_ B4 A#4:3{bend/0/0/.10/0/.30/-1} G4_ E4:2' r:2", 16)
QRUN = ' '.join(cell(r, OCT) for r in ('E4', 'G4', 'A#4', 'C#5'))
QRUN_LYD = ' '.join(cell(r, LYD) for r in ('E4', 'G4', 'A#4', 'C#5'))


def stabs(s, b, v=108, seq=('E5', 'G5', 'A#5', 'G5', 'E5'), step=0.75, form=(0, -6, -14)):
    for i, t in enumerate(seq):
        p = P(t)
        for tr, off in zip(('tpt', 'alt', 'tbn'), form): s.add(tr, b + i * step, 0.24, p + off, v + 4 * (i == 0))
        s.ch('org', b + i * step, 0.22, [p, p - 6, p - 8], v - 6); s.hit(b + i * step, 'k', 96); s.hit(b + i * step, 'cx' if i % 2 == 0 else 'spl', 84)


R1 = """
c |X...............|................|
k |x.......x.-.x...|..x...x...x...x.|
s |....X..-....X..-|....X.-.....X-.-|
h |x.x.x.x.x.x.x.x.|x.x.x.x.x.x.o...|"""
R1b = """
k |x...x...x.x.x...|..x...x...x.x.x.|
s |....X..-....X..-|-...X..-....X..x|
r |x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.|
b |....o...........|........o.......|"""
F1 = """
k |x.....x...x.....|x..x......x...x.|
s |....X..-.-..X..-|-...X..-.-..X.--|
h |x-x-x-x-x-x-x-x-|x-x-x-x-x-x-x-o.|"""
F2 = """
k |x.....x...x.....|x..x..x...x.x...|
s |-...X..-.-..X..-|-...X..-.-..X...|
r |x-x-b-x-x-x-b-x-|x-x-b-x-x-x-b-x-|"""


def head(sc, o):
    s = Sec(sc, 'Riff and head', o, 138)
    # 1-4: riff, with the five-eight loop still hanging over the top
    for k in (0, 1): riff(s, 8 * k, v=104 + 4 * k)
    for i in range(6): s.m('sl2', i * 2.5, RR[i % 3], v=74)
    s.drum(0, R1); s.drum(8, R1b); s.hit(8, 'C', 104)
    s.hits(15, "s s t f!", u=0.25, v=96)
    s.ch('mel', 0, 8, "E4 A#4 D5", 74); s.ch('mel', 8, 8, "G4 C#5 F5", 80)
    for i in range(21): s.m('mar', i * 0.75, ["E5", "D5", "A#4"][i % 3], v=70 + (i % 4 == 0) * 16)
    # 5-12: the head
    for k in range(4):
        if k < 3: riff(s, 16 + 8 * k, v=92, gtr=k == 2, sax=False)
    ln = ['alt', 'mar', 'zg']
    s.m(ln, 16, HEAD_A + ' | ' + HEAD_B, v=94); s.drum(16, F1); s.drum(24, F2)
    s.ch('mel', 16, 7.6, "G#3 D4 A#4", 58); s.ch('mel', 24, 7.6, "B3 F4 C#5", 62)
    s.hit(16, 'c', 100); s.hit(24, 'C', 92)
    stabs(s, 32); s.drum(32, "s |....X.......X..-|", 0.25); s.m('sl1', 36, SLIDE1, v=104); s.drum(36, "k |x.....x.......x.|\ns |....X..-....X...|\nh |x.x.x.x.x.x.o...|")
    s.m('mar', 38, "r:2 A4' A#4' r:4", v=84); s.m('bcl', 39, "r:1 E3' A#2:2'", v=96)
    s.m(['mar', 'zg', 'sop'], 40, QRUN, u=0.2, v=98); s.m('org', 40, QRUN, u=0.2, v=88)
    s.drum(40, "k |x...x...x...x...|\nh |x.x.x.x.x.x.x.x.|\ns |....x..-....x.--|")
    s.m(ln + ['org'], 44, "E5:2! r:2 D5 r C#5' r E5:2! r:6", v=104); s.ch(['gL', 'gR'], 44, 0.4, "E2 B2", 108); s.add('bass', 44, 0.45, 'E1', 112); s.add('bass', 46, 0.45, 'E1', 112)
    s.ch(['gL', 'gR'], 46, 0.4, "E2 A#2", 110); s.hits(44, "k+cx rest k rest k rest k rest", u=0.25, v=104); s.hits(46, "k+cx rest s s t! t f! ff", u=0.25, v=98)
    # 13-16: riff climbs by minor thirds under a fanfare
    riff(s, 48, 3, v=106); riff(s, 56, 6, v=110)
    s.drum(48, R1); s.drum(56, R1b); s.hit(56, 'c', 108); s.hits(63, "s:0.5 s:0.5 s:0.5 s:0.5 t:0.5 t:0.5 f:0.5 f:0.5", u=0.25, v=92)
    fan = "G4:3 C#5:3 F5:10~ E5:4 B4:4 r:8"
    for t, off, v in (('tpt', 0, 106), ('tbn', -12, 100), ('moog', 0, 92), ('org', 0, 96)):
        s.m(t, 48, fan, tr=off, v=v, gate=0.95); s.m(t, 56, "A#4:3 E5:3 G#5:10~ G5:4 D5:4 r:8", tr=off, v=v + 4, gate=0.95)
    s.m('org', 48, fan, tr=-3, v=92); s.m('org', 56, "A#4:3 E5:3 G#5:10 G5:4 D5:4 r:8", tr=-3, v=92)
    s.ch('mel', 48, 7.8, "G4 B4 F5", 80); s.ch('mel', 56, 7.8, "A#4 D5 G#5", 88)
    s.m('sl2', 53, "r:2 D5:2{from/-2} F5:4~{bend/0/0/.3/0/.7/-1} D5_ B4", v=92); s.m('sl2', 61, "r:2 F5:2{from/-2} G#5:4~{bend/0/0/.3/0/.7/-1} E5_ D5", v=94)
    # 17-24: the head again, in parallel fourths, and out through the run
    for k in range(2): riff(s, 64 + 8 * k, v=100)
    s.m(['alt', 'mar', 'zg', 'org'], 64, HEAD_A + ' | ' + HEAD_B, v=100); s.m(['tpt', 'xyl'], 64, HEAD_A, v=92)
    s.m('tpt', 72, HEAD_B, v=98); s.m(['ten', 'mar'], 72, HEAD_B, tr=-5, v=92); s.m('xyl', 72, HEAD_B, v=92); s.m('tbn', 72, HEAD_B, tr=-17, v=88)
    s.drum(64, F1); s.drum(72, F2); s.hit(64, 'C', 108); s.hit(72, 'c', 100)
    for i in range(6): s.m('sl2', 64 + i * 2.5, RR[(i + 1) % 3], v=66)
    s.ch('mel', 64, 7.6, "G#3 D4 A#4", 60); s.ch('mel', 72, 7.6, "B3 F4 C#5", 66)
    stabs(s, 80, 112, ('E5', 'G5', 'A#5', 'C#6', 'A#5')); s.drum(80, "s |....X.......X.xx|")
    s.m('sl1', 84, SLIDE2, v=106); s.m('moog', 85.5, "E5:1 D5_ A#4_ B4_ G4_ E4_ A#3:4_", v=96); s.drum(84, "k |x..x..x.....x.x.|\ns |....X..-.-..X..-|\nh |x.x.x.x.x.x.x.x.|\nt |..............x.|")
    s.m(['mar', 'zg', 'sop', 'org', 'xyl'], 88, QRUN, u=0.2, v=102); s.m('bass', 88, "E1:4 G1:4 A#1:4 C#2:4", v=106); s.m(['gL', 'gR'], 88, "E2+B2:4 G2+D3:4 A#2+F3:4 C#3+G#3:4", v=104)
    s.drum(88, "k |x...x...x...x...|\ns |-.x.-.x.-.x.-.xx|\nc |x...............|\nh |x.x.x.x.x.x.x.x.|")
    s.m(['mar', 'xyl', 'moog', 'zg'], 92, cell('E5', LYD) + ' ' + cell('G5', LYD), u=0.2, v=102); s.m('bass', 92, "E1:4 D1:4", v=108); s.m(['gL', 'gR'], 92, "E2+B2:4 D3+A3:2", v=106)
    s.hits(92, "k+c s:0.5 s:0.5 t:0.5 t:0.5 s t t f ff k+cx:4!", u=0.25, v=96)
    # pickup into the hymn
    s.m(['sop', 'cl1'], 94.5, "E4:4 A4:2", v=84); s.m('mel', 94.5, "E4:4 A4:2", v=70); s.m('vib', 94.5, "E4:2 A4:2 D5:2", v=70)
    return s


# ------------------------------------------------------------------ hymn (first statement)
HYMN = check("D5:5! C#5:1_ G#4:3_ F#4:2 B4:1_ | E5:5! D5:1_ A4:3_ G#4:2 C#5:1_ | F#5:5! E5:1_ B4:3_ A4:2 D5:1_ | G5:5! F#5:1_ C#5:3_ G4:2 C5:1_ |"
             "F5:5! E5:1_ B4:3_ A4:2 D5:1_ | G5:5! F5:1_ C5:3_ B4:2 E5:1_ | A5:5! G5:1_ D5:3_ C5:2 F5:1_ | A#5:5! A5:1_ E5:6_~", 12)
LAMENT = check("D5:5 E5:1_ D5:3_ A#4:2 C5:1_ | B4:5 D5:1_ C5:3_ A4:2 B4:1_ | B4:5 G4:1_ A4:3_ E4:3 | A4:6 G#4:6_", 12)
#      root   organ: first half, second half     tape strings: first half, second half
# (the major seventh waits until the tune has left the root; the strings' top line rises while the tune falls)
HV = [('D2', "D3 A3 E4", "D3 A3 C#4", "F#4 B4", "E4 C#5"), ('B1', "B2 F#3 A3 D4", "B2 F#3 A3 D4", "F#4 A4", "E4 C#5"),
      ('C#2', "C#3 G#3 B3 E4", "C#3 F#3 B3 E4", "G#4 B4", "F#4 B4"), ('G1', "G2 D3 B3 E4", "G2 D3 A3 E4", "B4 E5", "A4 E5"),
      ('F1', "F2 C3 A3 D4", "F2 C3 G3 E4", "A4 D5", "G4 E5"), ('D2', "D3 A3 C4 F4", "D3 A3 C4 F4", "A4 D5", "A4 E5"),
      ('E2', "E3 B3 D4 G4", "E3 A3 D4 G4", "B4 E5", "A4 D5"), ('A#1', "A#2 F3 D4 G4", "A#2 F3 D4 A4", "D5 G5", "C5 G5")]


def halves(k, tr=0):
    """root and the two half-bar voicings of hymn chord k as ((organ, strings), (organ, strings))"""
    r, oa, ob, ma, mb = HV[k]; f = lambda s: [P(x) + tr for x in s.split()]
    return P(r) + tr, ((f(oa), f(ma)), (f(ob), f(mb)))


CH2 = [('A1', "G3 B3 D4 F#4"), ('G#1', "G3 A#3 C4 D#4"), ('G1', "F#3 A3 B3 D4"), ('F#1', "E3 A3 C4 E4"), ('F1', "E3 G3 A3 B3"), ('F1', "E3 A3 B3 E4"), ('E1', "D3 F#3 A3 B3"), ('E1', "D3 F#3 G#3 C#4")]
SH = """
k |x....x......|
s |......X.....|
r |x.xx.xx.xx.x|"""
SH2 = """
k |x....x..x...|
s |......X..-..|
r |x.xx.xb.xx.x|
p |...x.....x..|"""
SH3 = """
k |x..x......x.|
s |......X....-|
t |.........x..|
f |..........x.|
r |x.xx.xx.x...|"""


def hymn(sc, o):
    s = Sec(sc, 'First hymn', o, 92); T = 1 / 3
    s.m('sop', 0, HYMN, u=T, v=84, gate=0.99); s.m('cl1', 0, HYMN, u=T, v=78, tr=-12, gate=0.97)
    bars = HYMN.split('|')
    s.m('tpt', 16, '|'.join(bars[4:]), u=T, v=80, gate=0.99); s.m('moog', 16, '|'.join(bars[4:]), u=T, v=70, tr=-12, gate=0.99)
    for i in range(8):
        b = 4 * i; R, hv = halves(i); ps = hv[0][0] + hv[1][0] + hv[1][1]
        for h, (o_, m_) in enumerate(hv): s.ch('mel', b + 2 * h, 1.98, m_, 66 + 3 * i); s.ch('org', b + 2 * h, 1.96, o_, 74)
        # bass: root, then a line that leans into the next chord
        nx = P(HV[i + 1][0]) if i + 1 < 8 else P('A1'); ap = nx + (1 if nx < R else -1)
        s.m('bass', b, f"{name(R)}:5! {name(R)}:1, {name(R + 7)}:3{{from/-2}} {name(R + 12)}:1 {name(R + 10 if (R + 10) % 12 in {p % 12 for p in ps} else R + 7)}:1 {name(ap)}:1", u=T, v=92)
        for h, (o_, m_) in enumerate(hv):
            arp = sorted(set(o_ + m_)); hi = arp + [arp[1] + 12, arp[2] + 12]
            for k, j in enumerate((1, 2, 3, 4, -1, 3) if h == 0 else (-1, -2, 4, 3, 2, 1)): s.add('pno', b + 2 * h + k * T, T * 1.4, hi[j], 58 + (k % 3 == 0) * 10 + 2 * i, ped=True)
            five = [m_[0], m_[1], o_[-1] + 12, m_[1] + 12 if m_[1] < 74 else m_[1], o_[1] + 12]  # vibes turn in fives over the threes
            for k in range(6): s.add('vib', b + 2 * h + k * T, 0.55, five[(k + 6 * h + 12 * i) % 5], 50 + ((k + 6 * h) % 5 == 0) * 16)
        s.add('pno', b, 3.6, R, 70, ped=True)
        s.drum(b, (SH, SH3, SH2, SH)[i % 4], u=T, v=0.82 + 0.02 * i)
        # low brass answers in the second half of each bar
        lo = hv[1][0][:3]
        for t, p in zip(('tbn', 'bar', 'ten'), lo): s.add(t, b + 2, 1.9, p, 62 + 3 * i, swell=(0.35, 0.9))
    s.hit(0, 'c', 96); s.hit(16, 'C', 100); s.ch('timp', 16, 0.3, "F2", 70)
    s.hits(14.6666, "t t f f", u=T, v=84); s.hits(30, "s t tt t f f", u=T, v=92)
    # slide guitar talks back in the gaps
    s.m('sl2', 2.0, "r:1 B3:1{from/-2} D4:1_ E4:3~{from/-1}", u=T, v=84); s.m('sl2', 10.0, "r:2 F#4:1{from/-1.5} E4:1_ B3:2~", u=T, v=84)
    s.m('sl1', 6.3333, "E4:1 C#4:1_ A3:2~{bend/0/0/.2/0/.5/-0.5} F#3:1", u=T, v=86); s.m('sl1', 14, "D4:1{from/-1} C#4:1_ B3:1_ F#3:3~{from/-3}", u=T, v=88)
    s.m('sl2', 18, "r:1 E4:1{from/-1} G4:1_ A4:3~{bend/0/0/.12/0/.4/1/.6/0}", u=T, v=90); s.m('sl1', 22.3333, "C4:1 D4:1_ F4:2~{from/-2} D4:1_ C4:1", u=T, v=90)
    s.m('sl2', 26, "r:1 B4:1{from/-2} A4:1_ G4:1_ E4:2~", u=T, v=92)
    # lament: the bass steps down by semitones to E
    s.m('ten', 32, LAMENT, u=T, v=86, gate=0.99); s.m('melf', 32, LAMENT, u=T, v=76, gate=0.99); s.m('tpt', 32, LAMENT, u=T, v=58, tr=0, gate=0.99)
    for i, (r, pad) in enumerate(CH2):
        b = 32 + 2 * i; ps = [P(x) for x in pad.split()]; R = P(r)
        s.ch('mel', b, 1.97, [x + 12 for x in ps[:3]], 78 - 2 * i); s.ch('org', b, 1.95, [R + 12] + ps, 78)
        s.m('bass', b, f"{name(R)}:4! {name(R + 7)}:1 {name(R)}:1", u=T, v=92)
        for k in range(6): s.add('pno', b + k * T, 0.5, sorted(ps + [ps[0] + 12, ps[1] + 12])[(0, 2, 4, 5, 3, 1)[k]], 60, ped=True)
        for k in range(6): s.add('vib', b + k * T, 0.8, (ps[1] + 12, ps[3] + 12, ps[2] + 12, ps[0] + 24, ps[3])[(k + 6 * i) % 5], 50)
        if i < 7: s.drum(b, "k |x....x|\ns |...X..|\nr |x.xx.x|" if i % 2 == 0 else "k |x.....|\ns |...X.-|\nt |....x.|\nr |x.xx..|", u=T, v=0.86)
    s.m('sl1', 38, "A4:1 G4:1_ E4:1_ C4:3~{bend/0/0/.25/0/.55/-1}", u=T, v=86); s.m('sl2', 43, "r:1 D4:1{from/-1} E4:4~{from/-1}", u=T, v=84)
    s.hits(46, "s:1 s:0.5 s:0.5 t:1 t:1 f:1 ff:1!", u=T, v=88); s.hit(32, 'c', 90); s.hit(44, 'G', 60)
    s.ch('timp', 44, 0.3, "E2", 74); s.ch('timp', 47.3333, 0.2, "B2", 80)
    return s
