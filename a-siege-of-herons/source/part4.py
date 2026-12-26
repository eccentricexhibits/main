"""Open sky (solos over the healed riff), the great hymn, and the machine running down."""
from score import Sec, P
from part1 import LYD, OCT, MIN, NN, name, cell, check, riff, HYMN, RR, LL, QRUN_LYD, halves
from part3 import roll

V1 = """
k |x.....x...x...x.|x..x......x...x.|
s |....X..-.-..X..-|-...X..-.-..X.-.|
h |x-x-x-o-x-x-x-x-|x-x-x-x-x-o-x-x-|"""
V2 = """
k |x..x..x...x...x.|x..x..x...x.x.x.|
s |-...X..-.-..X..-|-...X..-.-..X.--|
r |x.b.x.x.b.x.x.b.|x.b.x.x.b.x.x.b.|"""
V3 = """
k |x..x..x.x.x...x.|x..x..x.x.x.x.x.|
s |-...X..--...X..x|-...X..--...X.xx|
r |b.x.b.x.b.x.b.x.|b.x.b.x.b.x.b.x.|
t |..........x.....|..........xx....|"""
GTR = check("E4:2{from/-2} G#4 A4_ B4:4!~ r:2 D5 E5_ C#5:2 B4_ A4_ | B4:6!~{bend/0/0/.08/0/.28/2/.62/2/.8/0} A4:2_ G#4:2 E4:2_ F#4:2 G#4:2_", 16)
GTR3 = "E4 F#4_ A4_ B4_ D5_ E5 D5_ B4_ A4_ F#4_ G#4 A4_ C#5_ D5_ G#5_ F#5 D5_ C#5_ A4_ E4_"
GTR4 = check("D5:8!~{from/-3} r:2 E5:2 C#5:2_ A4:2 | F#5:6!~{from/-2} E5:2_ C#5:4 D5:2_ B4:2_ | r:2 A4 B4_ C#5 E5_ F#5 G#5_ A5:6!~ G#5:2_", 16)
GTR7 = "E5 D5_ C#5_ B4_ A4_ G#4_ F#4 G#4_ A4_ B4_ C#5_ D5_ E5 F#5_ E5_ C#5_ D5_ B4_ C#5 A4_ B4_ G#4_ A4_ F#4_"
GTR8 = check("E4:4 r:2 B4:2{from/-3} E5:8!~{bend/0/0/.25/0/.5/2}", 16)
MG = check("E5:3! D5:1_ C#5:2_ G#5:2_ A5:4_~ F#5:4_ | E5:2 F#5:2_ G#5:2_ B5:2_ A5:6!_~ E5:2_ | D5 A4_ E5_ A4_ F#5_ A4_ G#5_ A4_ A5! E5_ G#5_ E5_ F#5_ C#5_ E5_ B4_ | C#5:4 D5:2_ E5:2_ F#5:2_ G#5:2_ A5:2_ B5:2_", 16)
DUELG = check("C#6:8!~{from/-4} B5:4_ A5:4_ | G#5:8!~ E5:4 F#5:4_ | B5:3! A5_ G#5 F#5_ E5:2 D5 E5_ F#5 A5_ G#5:2 E5:2_ | F#5:4!~ G#5:4_ A5:8!_~{bend/0/0/.3/0/.6/2}", 16)
DUELM = check("A4:8! G#4:4_ E4:4_ | E5:8! C#5:4_ D5:4_ | G#5:3! F#5_ E5 D5_ C#5:2 B4 C#5_ D5 F#5_ E5:2 C#5:2_ | D5:4! E5:4_ F#5:8!_~", 16)


def open_sky(sc, o):
    s = Sec(sc, 'Open sky', o, 138)
    for k in range(8): riff(s, 8 * k, v=90 + 2 * k, healed=True, sax=k >= 4, org=k >= 1, gtr=k >= 2)
    for k, g in enumerate((V1, V1, V2, V1, V2, V2, V3, V3)): s.drum(8 * k, g, v=0.92 + 0.015 * k)
    for b, k in ((0, 'c'), (16, 'C'), (32, 'c'), (48, 'C'), (56, 'c')): s.hit(b, k, 106)
    s.hits(14.5, "s:0.5 s:0.5 t tt f ff", v=92); s.hits(31, "t:0.5 t:0.5 f:0.5 f:0.5 s ff", v=96); s.hits(47, "s:0.5 s:0.5 tt:0.5 tt:0.5 t:0.5 t:0.5 f:0.5 f:0.5", v=98)
    c1 = [P(x) for x in ("E4", "B4", "F#5", "A4", "D5", "G#4", "C#5")]; c2 = [P(x) for x in ("B4", "E5", "A4", "F#5", "C#5")]
    for q in range(256):
        b = q / 4; v = 48 + q / 14
        s.add('cl1', b, 0.3, c1[q % 7], v + 14 * (q % 7 == 0)); s.add('cl2', b, 0.3, c2[q % 5], v + 14 * (q % 5 == 0))
    for q in list(range(32, 116, 3)) + list(range(138, 182, 3)): s.add('mar', q / 4, 0.2, c2[(q // 3) % 5], 56 + q / 12)      # threes again, as in the lattice
    s.m('lead', 0, GTR, v=98); s.m('lead', 8, GTR3, u=0.2, v=98); s.m('lead', 12, GTR4, v=102); s.m('lead', 24, GTR7, u=1 / 6, v=100); s.m('lead', 28, GTR8, v=106)
    s.m('moog', 32, MG, v=100, gate=1.0); s.m('lead', 48, DUELG, v=108, gate=1.0); s.m('moog', 48, DUELM, v=100, gate=1.0)
    # slide guitars heckle; mallets throw the run back
    s.m('sl1', 6.5, "B3:1{from/-2} D4:1_ E4:3~{from/-1}", v=92); s.m('sl2', 21, "G4:2{from/-3} A4:4~{bend/0/0/.1/0/.3/1} G4_ E4_", v=92)
    s.m('sl1', 34.5, "E4:2{from/-2} C#4:2_ A3:3~{bend/0/0/.1/0/.3/1}", v=94); s.m('sl2', 42.5, "B4:2{from/-3} D5:3~{from/-2} B4_ A4_ G4_", v=94); s.m('sl1', 58, "G#4:2{from/-5} B4:4~{from/-3} A4_ E4_", v=100)
    s.m(['mar', 'xyl'], 30, cell('E4', LYD) + ' ' + cell('G4', LYD), u=0.2, v=92); s.m(['mar', 'xyl'], 46, cell('G4', LYD) + ' ' + cell('A#4', LYD), u=0.2, v=94)
    #   pads and the motif as a slow fanfare
    for b, c, v in ((0, "D4 F#4 B4", 58), (16, "D4 G#4 C#5", 64), (32, "F#4 B4 E5", 72)): s.ch('mel', b, 15.7, c, v)
    s.ch('mel', 48, 9.95, "A4 D5 F#5", 82); s.ch('mel', 58, 4.4, "B4 E5", 84)
    s.ch('org', 32, 15.6, "E3 B3 F#4", 90); s.ch('org', 48, 9.95, "E3 B3 D4 F#4", 96); s.ch('org', 58, 3.6, "E3 B3 F#4", 98)
    for q, t in ((32, 0), (48, 1)):
        f = "E4:8 A4:8_ D5:24!_ C#5:12_ G#4:6_"
        s.m('tbn', q, f, tr=-12, v=84 + 14 * t, gate=1.0)
        if t: s.m('tpt', q, f, v=98, gate=1.0); s.m('alt', q, "B3:8 E4:8_ A4:24!_ F#4:12_ E4:6_", v=92, gate=1.0); s.m('ten', q, f, tr=-12, v=92, gate=1.0)
    s.m(['mar', 'xyl', 'org', 'moog'], 60, ' '.join(cell(r, LYD) for r in ('E4', 'G4')), u=0.2, v=106); s.m('bass', 62.5, "E2:4 A1:2", v=104)
    for t, tr in (('tpt', 0), ('sop', 12), ('lead', 0), ('moog', 12), ('mel', 12), ('tbn', -12), ('org', 0)): s.m(t, 62.5, "E4:4 A4:2_", tr=tr, v=108)
    roll(s, 's', 62, 64, 60, 112); s.ch('timp', 62.5, .4, "E2", 100); s.ch('timp', 63.5, .4, "A2", 108); s.hits(63, "t:0.5 t:0.5 f:0.5 f:0.5 ff ff", v=108)
    c = s.sc.ctl; c['reg'] += [(s.o + 32, 'growl')]; c['swell'] += [(s.o, 84), (s.o + 30, 84), (s.o + 32, 60), (s.o + 60, 112)]; c['leslie'] += [(s.o + 0.5, 0), (s.o + 48, 1)]
    return 64


HY4 = [b.strip() for b in HYMN.split('|')[:4]]
LYDR, MINR = [(0, 2), (7, 2), (14, 1), (11, 1), (6, 1), (0, 2), (4, 2), (7, 1)], [(0, 2), (7, 2), (14, 1), (10, 1), (5, 1), (0, 2), (3, 2), (7, 1)]
FIN1 = """
k |x...x..x.x..|
s |......X....-|
c |x...........|
r |b..b..b..b..|"""
FIN2 = """
k |x.x.x..x.x.x|
s |...X.....X..|
C |x.....x.....|
r |b.xb.xb.xb.x|"""
FIN3 = """
k |x.x.xx.x.x.x|
s |...X..-..X..|
t |..........x.|
f |...........x|
C |x..x..x..x..|"""


def below(top, pcs, n, lowest=48):
    """close voicing under a melody note"""
    out = []; p = top - 3
    while len(out) < n and p > lowest:
        if p % 12 in pcs: out.append(p); p -= 3
        else: p -= 1
    return out


def great_hymn(sc, o):
    s = Sec(sc, 'Great hymn', o, 92); T = 1 / 3; TR = [0, 3, -6, -3]
    from score import parse
    for i in range(16):
        ph, k = i // 4, i % 4; tr = TR[ph]; b = 4 * i; minor = k in (1, 2); last = ph == 3 and k == 3
        R, hv = halves(k, tr); R = R + 12 if ph == 2 else R; R = R - 12 if R > 42 else R; bar = HY4[k]
        if last:                                                                                # lands on the bent fourth, now at home in E
            bar = "G5:5! F#5:1_ C#5:6_~"; hv = (hv[0], ([P(x) for x in "E3 B3 D#4 G#4".split()], [P("G#4"), P("D#5")]))
        lev = {0: 1.0, 1: 1.05, 2: 0.6, 3: 0.86 + 0.07 * k}[ph]; pcs = [{p % 12 for p in o_ + m_} | {R % 12} for o_, m_ in hv]
        # ---- melody
        if ph != 2:
            up = 12 if ph == 3 else 0
            for t, tt, v in (('tpt', tr, 108), ('sop', tr + up, 102), ('lead', tr + up, 108), ('moog', tr - 12 if ph < 1 else tr + up, 96), ('mel', tr, 96)):
                if ph == 3 and k < 1 and t in ('tpt', 'moog'): continue
                s.m(t, b, bar, u=T, tr=tt, v=v * lev, gate=0.99)
            q = 0.0                                                                             # horns voiced under the tune
            for ps, n, fl, _ in parse(bar):
                lo = below(ps[0] + tr, pcs[q >= 5.9], 3, 45)
                if not (ph == 3 and k < 1):
                    for t, p in zip(('alt', 'ten', 'tbn'), lo): s.add(t, b + q * T, n * T * 0.98, p, 96 * lev, leg='_' in fl)
                q += n
        else:
            s.m('sl1', b, bar, u=T, tr=tr, v=90, gate=0.99, vib=(0.26, 5.2, 0.2), gt=0.10); s.m('fl', b, bar, u=T, tr=tr + 12, v=54, gate=0.99)
            s.m('bell', b, bar.split()[0] + ' r:7', u=T, tr=tr, v=62)
        # ---- foundations
        if ph != 2:
            shape = MINR if minor else LYDR; q = b
            for off, n in shape:
                s.add('bass', q, n * T * 0.94, R + off - (12 if R + off > 52 else 0), 104 * lev); s.add('orgL', q, n * T * 0.9, R + 12 + off, 96)
                for g in ('gL', 'gR'): s.ch(g, q, n * T * 0.82, [R + 12 + off, R + 12 + off + 7], 100 * lev)
                s.add('pno', q, n * T, R + off, 92 * lev); s.add('pno', q, n * T, R + 12 + off, 92 * lev); q += n * T
            s.add('moogb', b, 3.9, R - (0 if R < 36 else 12), 92 * lev); s.add('bar', b, 3.8, R + 12 if R + 12 >= 37 else R + 24, 92 * lev)
            for h, (o_, m_) in enumerate(hv):
                if last and h: break                                                            # the closing chord below takes over
                s.ch('org', b + 2 * h, 1.97, o_[1:], 100); s.ch('melc', b + 2 * h, 1.98, m_ + [o_[-1]], 84 * lev)
            s.drum(b, FIN1 if ph == 0 else FIN2 if ph == 1 else (FIN1, FIN1, FIN2, FIN3)[k], u=T, v=0.98 if ph < 2 else 0.8 + 0.08 * k)
            s.ch('timp', b, 0.4, [R + 12 if R + 12 >= 38 else R + 24], 88 * lev)
            for h, (o_, m_) in enumerate(hv):                                                   # mallets run in fives across the triplets
                arp = sorted(set(o_[1:] + m_)); arp += [arp[0] + 12, arp[1] + 12]
                for j in range(12): s.add('mar', b + 2 * h + j / 6, 0.15, arp[(0, 3, 5, 4, 2)[(j + 12 * h + 24 * i) % 5] % len(arp)] + 12, 72 + 12 * ((j + 12 * h) % 5 == 0))
                for j in range(6): s.add('vib', b + 2 * h + j * T, 0.4, arp[(1, 4, 2, 5, 3)[(j + 6 * h + 12 * i) % 5] % len(arp)] + 12, 58)
        else:
            s.m('bass', b, f"{name(R)}:9- {name(R + 7)}:2 {name(R + 12)}:1", u=T, v=70)
            for h, (o_, m_) in enumerate(hv):
                s.ch('melc', b + 2 * h, 1.99, o_[1:] + m_, 62 + 3 * k); s.add('melf', b + 2 * h, 1.98, m_[1] + 12, 50)
                arp = sorted(set(o_ + m_)); arp += [arp[1] + 12, arp[2] + 12, arp[3] + 12]
                for j in range(6):
                    s.add('pno', b + 2 * h + j * T, 0.7, arp[((0, 2, 3, 4, 5, 6), (7, 5, 3, 4, 2, 1))[h][j] % len(arp)], 46 + 3 * k + 6 * (j == 0 and h == 0), ped=True)
                    s.add('cl2', b + 2 * h + j * T, 0.33, arp[(1, 3, 5, 2, 4)[(j + 6 * h + 12 * i) % 5] % len(arp)], 44)
            for j, q in enumerate((1, 6, 9)): s.add('glk', b + q * T, 1.0, sorted(set(hv[q >= 6][0][1:] + hv[q >= 6][1]))[-1 - j] + 24, 44 + 3 * k)
            if k == 0: s.hit(b, 'gong', 60); s.hit(b, 'G', 40)
            if k >= 2: s.hits(b, "rest:6 x rest:5", u=T, v=56); s.hit(b, 'k', 60)
    # slide guitar answers inside the noise
    for b, t in ((2.0, "r:1 B3:1{from/-2} D4:1_ E4:3~{from/-1}"), (10.0, "r:2 F#4:1{from/-2} E4:1_ B3:2~"), (18.0, "r:1 G4:1{from/-1} A4:1_ C5:3~{bend/0/0/.12/0/.4/1/.6/0}"), (26.0, "r:1 E5:1{from/-3} D5:1_ C5:1_ G4:2~")): s.m('sl2', b, t, u=T, v=104)
    for b, t in ((48, "r:1 F#4:1{from/-2} B4:4~{from/-1.5} G#4:1_ F#4:2~"), (52, "r:1 D#4:1{from/-2} F#4:3~{from/-2} B4:4~_{from/-2}"), (56, "r:1 F4:1{from/-1} G#4:3~{from/-2} C#5:4~_{from/-2}"), (60, "r:1 B4:1{from/-2} E5:4~{from/-2}")): s.m('sl1', b, t, u=T, v=114)
    s.hits(14.6667, "t:0.5 t:0.5 t f:0.5 f:0.5 ff", u=T, v=104); s.hits(30, "s:0.5 s:0.5 s:0.5 s:0.5 tt:0.5 tt:0.5 t:0.5 t:0.5 f:0.5 f:0.5 ff:0.5 ff:0.5", u=T, v=106)
    roll(s, 'G', 45.5, 48, 16, 80); roll(s, 's', 46.5, 48, 24, 84); roll(s, 's', 58, 60, 50, 112)
    # last chord: E, with the bent fourth on top; hold, then the motif once more, transfigured
    e = 64; sc.ramp(s.o + 59, s.o + 64, 92, 74); sc.set_tempo(s.o + 64, 80)
    tail = 8.0
    for t, c, v in (('org', "E3 B3 G#4 A#4 D#5", 112), ('mel', "G#4 D#5 F#5", 108), ('melc', "E4 G#4 D#5", 104)): s.ch(t, 62, 2 + tail, c, v)
    s.ch('moogb', e, tail, "E1", 104)
    for t, p in (('tpt', 'A#4'), ('alt', 'D#5'), ('ten', 'G#4'), ('tbn', 'B3'), ('bar', 'E2')): s.add(t, e, tail, P(p), 106, swell=(1.0, 0.75), leg=t == 'tpt')
    s.add('sop', e, 3.7, 'F#5', 104, leg=True); s.add('sop', e + 3.7, tail - 3.7, 'A#5', 108, swell=(0.8, 1.0), leg=True)                 # gets there together with the guitar
    s.ch(['gL', 'gR'], e, tail, "E2 B2 E3", 114); s.add('bass', e, tail, 'E1', 112); s.ch('pno', e, tail, "E1 E2 B2 G#3 B3 F#4 A#4 D#5", 112, ped=True); s.m('lead', e, "A5:32{bend/0/0/1.25/0/2.75/1}", v=112, gate=1.0, vib=(0.32, 5.5, 3.0))
    s.m('moog', e, "F#5:32{bend/0/0/2.2/0/5.6/-24}", v=96, gate=1.0); s.ch('bell', e, 6, "E4 G#4", 104); s.hit(e, 'gong', 122); s.hit(e, 'c', 122); s.hit(e, 'C', 118); s.hit(e, 'k', 122)
    for j in range(int(tail * 8)): s.add('timp', e + j / 8, 0.2, 40 if j % 2 else 28 + 12, 60 + 44 * abs(j / (tail * 8) - 0.45))
    # what the whole piece has been about: the lead guitar leans on the plain fourth and bends it home; the slide needs three goes
    s.m('sl1', e + 0.75, "A4:5~{from/-12} A4:6~{bend/0/0/.15/0/.6/.5} A4:7~{bend/0/0/.1/0/.55/1} A#4:7~{from/-1} A#4:4~", v=122); s.m('sl2', e + 3.5, "A3:6~{from/-5}{bend/0/0/.1/0/.55/1} A#3:10~{from/-1}", v=118)
    roll(s, 'C', e + 0.5, e + tail, 66, 96, 0.25); roll(s, 's', e + tail - 3, e + tail, 40, 108); s.hits(e + 2, "tt tt t t f f ff ff rest t t f f ff ff rest tt t f ff", u=0.25, v=92)
    h = e + tail
    for (q, d), i in zip(((0, .45), (1, .45), (2, .45), (2.5, .45), (3, .45), (4, .7)), (0, 6, 11, 9, 4, 12)):
        for t, off in (('bass', 28), ('bar', 40), ('gL', 40), ('gR', 40), ('org', 52), ('orgL', 40), ('tpt', 64), ('alt', 64), ('ten', 52), ('tbn', 52), ('sop', 64), ('moog', 64), ('mar', 64), ('xyl', 76), ('pno', 40), ('lead', 64)): s.add(t, h + q, d, off + (i if i < 12 or t in ('moog', 'lead', 'mar', 'xyl') else 0), 118)
        for t, off in (('sl1', 64), ('sl2', 52)): s.add(t, h + q, d, off + i, 116, **{'from': -1.5})                     # the slides smear into every hit
        for k in ('k', 's', 'c' if q in (0, 4) else 'cx'): s.hit(h + q, k, 116)
    s.hit(h + 4.8, 'cx', 110)
    c = sc.ctl; c['reg'] += [(s.o, 'full'), (s.o + 32, 'soft'), (s.o + 48, 'growl'), (s.o + 59.9, 'full')]; c['swell'] += [(s.o, 108), (s.o + 31.8, 116), (s.o + 32, 30), (s.o + 47.9, 36), (s.o + 48, 60), (s.o + 60, 116), (s.o + 80, 122)]; c['leslie'] += [(s.o + 32, 0), (s.o + 48, 1)]
    return h + 7.0


def run_down(sc, o):
    """the crooked loops are still turning somewhere; they run out of steam, and the slide guitar gets the last word"""
    s = Sec(sc, 'Running down', o, 128)
    sc.ramp(o + 3.5, o + 14, 128, 46, 0.25)
    for i in range(4): s.m('sl1', i * 3.5, LL[(0, 1, 0, 2)[i]], v=84 - 5 * i)
    for i in range(5): s.m('mar', 1.5 + i * 2.5, "D5:1 C#5:2! G#4:2 B4:1 A#4:2 r:2", v=74 - 6 * i)
    for q in range(56):
        if q % 14 == 0: s.hit(q / 4, 'k', 70 - q * .6)
        if q % 10 == 7: s.hit(q / 4, 'x', 60 - q * .5)
        if q % 2 == 0: s.hit(q / 4, 'h', 40 - q * .4)
    sc.set_tempo(o + 14, 69); e = 15.0
    # the organ has been switched off and the tapes are slowing down with it
    s.ch('orgm', 0, 12.0, "E3 B3 E4", 90, mot='down'); s.m('mel', 1.0, "G#4+D#5:9{bend/0/0/1.2/0/3.0/-1/4.5/-3.5/6.2/-9}", u=1, v=54, swell=(0.6, 1.0))
    s.ch('mel', e + 0.4, 2.8, "E3 B3", 44, swell=(0.0, 1.0)); s.m('org', e + 3.25, "E3:1' A#3:1'!", v=100)
    c = sc.ctl; c['reg'] += [(s.o + 2, 'emerson')]; c['swell'] += [(s.o + 6, 64)]; c['leslie'] += [(s.o + 2, 0)]
    s.m('sl1', e, "E3:3! A3:7~{bend/0/0/.16/0/.95/1}", v=104)
    s.m(['mar', 'bcl'], e + 3.25, "E3:1' A#3:1'!", v=98); s.m('tmp', e + 3.25, "C4:1 G4:1", v=80); s.hits(e + 3.25, "k k+cx", v=84)
    sc.end = s.o + e + 4.5
    return e + 4.5


def write(sc, o):
    o += open_sky(sc, o); o += great_hymn(sc, o); return o + run_down(sc, o)
