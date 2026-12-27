"""Spacecraft: a Hubble built from its published dimensions, and NASA's Webb, Roman and Shuttle models rigged for animation. Units are metres."""
from stage import *
import pickle
MODELS = fl.SCR + "/assets/models/"
class Mesh:
    def __init__(s): s.o = {}
    def add(s, obj, mat, vnf):
        v, n, f = vnf; s.o.setdefault(obj, []).append((np.asarray(v, float), np.asarray(n, float), np.asarray(f, np.int64), mat))
    def objs(s, mats):
        ix = {m: i for i, m in enumerate(mats)}; out = []
        for k, ps in s.o.items():
            b = np.cumsum([0]+[len(p[0]) for p in ps]); out.append((k, np.concatenate([p[0] for p in ps]), np.concatenate([p[1] for p in ps]), np.concatenate([p[2]+q for p, q in zip(ps, b)]), np.concatenate([np.full(len(p[2]), ix[p[3]]) for p in ps])))
        return out
def grid(P, N):
    a, b = P.shape[:2]; i = np.arange((a-1)*b).reshape(a-1, b)[:, :-1].ravel(); return P.reshape(-1, 3), N.reshape(-1, 3), np.concatenate([np.c_[i, i+1, i+b+1], np.c_[i, i+b+1, i+b]])
def join(*q): b = np.cumsum([0]+[len(x[0]) for x in q]); return np.concatenate([x[0] for x in q]), np.concatenate([x[1] for x in q]), np.concatenate([x[2]+o for x, o in zip(q, b)])
def xf(m, R=np.eye(3), t=(0, 0, 0)): return m[0]@np.asarray(R).T+np.asarray(t), m[1]@np.asarray(R).T, m[2]
def lathe(prof, seg=160, a0=0, a1=2*math.pi):
    """Surface of revolution about z; profile [(r, z)...]; corners stay crisp."""
    out = []; a = np.linspace(a0, a1, seg+1); c, s = np.cos(a), np.sin(a)
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        l = math.hypot(r1-r0, z1-z0); nr, nz = (z1-z0)/l, -(r1-r0)/l; k = 2; r = np.linspace(r0, r1, k)[:, None]; z = np.linspace(z0, z1, k)[:, None]; P = np.stack([r*c, r*s, z+0*c], -1); N = np.stack([nr*c+0*r, nr*s+0*r, nz+0*c+0*r], -1); out.append(grid(P, N))
    return join(*out)
def box(c, s):
    h = np.asarray(s, float)/2; out = []
    for ax in range(3):
        for sg in (-1, 1):
            n = np.zeros(3); n[ax] = sg; u = np.zeros(3); u[(ax+1) % 3] = 1; w = np.cross(n, u); P = np.array([[n*h[ax]+(-u*h-w*h), n*h[ax]+(u*h-w*h)], [n*h[ax]+(-u*h+w*h), n*h[ax]+(u*h+w*h)]])+np.asarray(c, float); out.append(grid(P, np.broadcast_to(n, P.shape)))
    return join(*out)
def tube(path, r, seg=10, cap=True):
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t, [0.31, 0.77, 0.55]); bad = np.linalg.norm(u, axis=1) < 0.1; u[bad] = np.cross(t[bad], [1, 0, 0]); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u); a = np.linspace(0, 2*math.pi, seg+1); N = u[:, None]*np.cos(a)[None, :, None]+w[:, None]*np.sin(a)[None, :, None]; m = grid(p[:, None]+N*np.reshape(r, (-1, 1, 1)), N); return m
def rod(a, b, r, seg=10): return tube([a, b], r, seg)
def arc(r, z, a0, a1, tr, n=None): a = np.linspace(a0, a1, n or max(3, int(abs(a1-a0)*28))); return tube(np.c_[r*np.cos(a), r*np.sin(a), 0*a+z], tr, 8)
def patch(r, a0, a1, z0, z1, th=0.01, na=None):
    """Slightly raised curved panel on a cylinder."""
    n = na or max(2, int((a1-a0)*30)); a = np.linspace(a0, a1, n+1); c, s = np.cos(a), np.sin(a); R = r+th; z = np.array([[z0], [z1]]); o = [grid(np.stack([R*c+0*z, R*s+0*z, z+0*c], -1), np.stack([c+0*z, s+0*z, 0*c+0*z], -1))]
    for zz, nz in ((z0, -1), (z1, 1)): q = np.array([[r], [R]]); o.append(grid(np.stack([q*c, q*s, zz+0*q*c], -1), np.broadcast_to([0, 0, nz], (2, n+1, 3))))
    for aa, sg in ((a0, -1), (a1, 1)): q = np.array([[r], [R]]); zz = np.array([z0, z1]); o.append(grid(np.stack([q*math.cos(aa)+0*zz, q*math.sin(aa)+0*zz, zz+0*q], -1), np.broadcast_to([-sg*math.sin(aa), sg*math.cos(aa), 0], (2, 2, 3))))
    return join(*o)
def ang(d): return d*D2R
HST_MATS = {"mli": fl.mat((.80, .81, .84), .88, .27, .030, 3.4, kind=1), "mli_tape": fl.mat((.60, .61, .64), .8, .36, .02, 5.0, kind=1), "fosr": fl.mat((.80, .80, .83), .90, .22, .016, 3.0, kind=1), "door": fl.mat((.72, .72, .74), .75, .32, .022, 4.0, kind=1), "frame": fl.mat((.50, .51, .53), .9, .38), "black": fl.mat((.012, .012, .014), 0, .75), "yellow": fl.mat((.80, .46, .03), 0, .45), "white": fl.mat((.62, .62, .60), 0, .55, .006, 9), "cell": fl.mat((.012, .022, .085), .35, .16, kind=3, col2=(.42, .38, .30), p0=.082), "kapton": fl.mat((.72, .36, .08), .55, .33, .02, 6.0, kind=1), "steel": fl.mat((.50, .50, .51), 1.0, .38), "mirror": fl.mat((.94, .95, .96), 1.0, .010), "gold": fl.mat((.95, .62, .22), 1.0, .24, .05, 6.0, kind=1), "dish": fl.mat((.60, .60, .58), .1, .5), "grey": fl.mat((.30, .30, .31), .3, .5)}
def hubble_mesh():
    M = Mesh(); A = "body"; R1, R2 = 2.13, 1.55; add = lambda m, g, o=A: M.add(o, m, g); pi = math.pi
    # aft shroud and bulkhead
    add("fosr", lathe([(1.98, 0.0), (R1-.02, 0.03), (R1, .08), (R1, 3.46), (R1-.05, 3.52), (R1-.05, 3.58)], 220)); add("mli", lathe([(0, .02), (1.98, .0)], 120))
    for z in (.55, 1.35, 2.15, 2.95): add("mli_tape", lathe([(R1+.001, z-.035), (R1+.005, z-.03), (R1+.005, z+.03), (R1+.001, z+.035)], 220))
    for k in range(16): a = ang(k*22.5+4); add("mli_tape", patch(R1, a-.010, a+.010, .1, 3.45, .005, 2))
    for a in (45, 135, 225, 315): add("mli", patch(R1, ang(a-19), ang(a+19), .35, 3.2, .016)); [add("steel", patch(R1+.016, ang(a+s*17.6)-.012, ang(a+s*17.6)+.012, z-.05, z+.05, .025, 2)) for s in (-1, 1) for z in np.linspace(.6, 2.95, 6)]
    add("white", patch(R1, ang(-90-24), ang(-90+24), .75, 2.75, .07)); add("frame", patch(R1, ang(-90-26), ang(-90+26), .68, 2.82, .03))   # wide-field camera radiator
    for a in (0, 90, 180): add("door", patch(R1, ang(a-15), ang(a+15), 2.3, 3.35, .05)); add("frame", patch(R1, ang(a-16), ang(a+16), 2.24, 3.41, .02))
    for z in (.30, 3.42): add("yellow", arc(R1+.10, z, 0, 2*pi, .016, 200)); [add("steel", rod((R1*math.cos(t), R1*math.sin(t), z), ((R1+.10)*math.cos(t), (R1+.10)*math.sin(t), z), .012, 6)) for t in np.arange(0, 2*pi, pi/9)]
    for a in (22, 68, 112, 158, 202, 248, 292, 338): t = ang(a); add("yellow", rod(((R1+.09)*math.cos(t), (R1+.09)*math.sin(t), .6), ((R1+.09)*math.cos(t), (R1+.09)*math.sin(t), 2.9), .015, 8)); [add("steel", rod((R1*math.cos(t), R1*math.sin(t), z), ((R1+.09)*math.cos(t), (R1+.09)*math.sin(t), z), .012, 6)) for z in (.6, 1.4, 2.2, 2.9)]
    for a in (90, 210, 330): t = ang(a); add("steel", rod((1.25*math.cos(t), 1.25*math.sin(t), .02), (1.25*math.cos(t), 1.25*math.sin(t), -.28), .07, 20)); add("steel", xf(lathe([(0, 0), (.12, 0), (.12, .05), (0, .05)], 24), t=(1.25*math.cos(t), 1.25*math.sin(t), -.33)))
    for x, y, s in ((.5, .3, .35), (-.6, .4, .3), (.1, -.7, .42), (-.35, -.35, .22), (.8, -.5, .2)): add("frame", box((x, y, -.03), (s, s*.7, .10)))
    add("white", xf(lathe([(.02, -.35), (.10, -.12), (.10, 0)], 24), t=(-1.0, -.9, 0)))
    # equipment section: twelve bays
    z0, z1 = 3.58, 5.08; add("frame", lathe([(1.5, z0), (2.0, z0), (2.0, z1), (R2, z1+.04)], 12, pi/12, 2*pi+pi/12)); rs = np.random.RandomState(4)
    for k in range(12):
        t = ang(30*k); Rz = rotm((0, 0, 1), t); w = 2*2.02*math.tan(pi/12); add("door", xf(box((2.045, 0, (z0+z1)/2), (.09, w-.07, z1-z0-.12)), Rz)); add("mli", xf(box((2.095, 0, (z0+z1)/2), (.02, w-.22, z1-z0-.28)), Rz)); add("frame", xf(box((2.03, w/2, (z0+z1)/2), (.09, .035, z1-z0)), Rz))
        for zz in (z0+.12, z1-.12): add("steel", xf(box((2.10, 0, zz), (.03, .10, .05)), Rz)); add("steel", xf(box((2.10, .34, zz), (.03, .05, .04)), Rz)); add("steel", xf(box((2.10, -.34, zz), (.03, .05, .04)), Rz))
        if k % 3 == 1: add("yellow", xf(rod((2.17, -.28, z0+.75), (2.17, .28, z0+.75), .014, 8), Rz)); [add("steel", xf(rod((2.09, y, z0+.75), (2.17, y, z0+.75), .012, 6), Rz)) for y in (-.28, .28)]
        if k in (2, 5, 8): add("white", xf(box((2.115, .05, (z0+z1)/2+.1*rs.rand()), (.02, .36, .5)), Rz))
    for s in (1, -1): add("steel", rod((s*2.05, 0, 4.35), (s*2.42, 0, 4.35), .09, 24)); add("steel", rod((s*1.0, -1.85, 4.35), (s*1.0, -2.2, 4.35), .06, 16))
    # forward shell and light shield
    L = 13.02; add("mli", lathe([(R2, z1), (R2, L-.02), (R2-.02, L), (R2-.07, L)], 220))
    for z in np.arange(5.75, 12.9, .655): add("mli_tape", lathe([(R2+.001, z-.030), (R2+.006, z-.024), (R2+.006, z+.024), (R2+.001, z+.030)], 220))
    for a in (30, 100, 170, 240, 310): add("mli_tape", patch(R2, ang(a)-.014, ang(a)+.014, z1+.05, L-.05, .006, 2))
    for z in (9.05, 12.93): add("frame", lathe([(R2, z-.05), (R2+.045, z-.04), (R2+.045, z+.04), (R2, z+.05)], 220))
    for a in (45, 135, 225, 315): t = ang(a); c, s = math.cos(t), math.sin(t); add("grey", rod(((R2+.11)*c, (R2+.11)*s, 5.7), ((R2+.11)*c, (R2+.11)*s, 8.2), .045, 14)); [add("steel", rod((R2*c, R2*s, z), ((R2+.11)*c, (R2+.11)*s, z), .03, 8)) for z in (5.9, 7.0, 8.0)]
    for a in (12, 78, 192, 258): t = ang(a); c, s = math.cos(t), math.sin(t); add("yellow", rod(((R2+.09)*c, (R2+.09)*s, 5.6), ((R2+.09)*c, (R2+.09)*s, 12.5), .014, 8)); [add("steel", rod((R2*c, R2*s, z), ((R2+.09)*c, (R2+.09)*s, z), .011, 6)) for z in np.linspace(5.6, 12.5, 9)]
    for a, z in ((-62, 7.3), (-118, 7.3)): t = ang(a); c, s = math.cos(t), math.sin(t); add("frame", patch(R2, t-.17, t+.17, z-.27, z+.27, .04)); add("steel", rod((R2*c, R2*s, z), ((R2+.32)*c, (R2+.32)*s, z), .035, 12)); add("steel", rod(((R2+.32)*c, (R2+.32)*s, z), ((R2+.36)*c, (R2+.36)*s, z), .06, 12))  # grapple fixtures
    add("white", xf(lathe([(.11, 0), (.09, .16), (.015, .30)], 24), rotm((1, 0, 0), -pi/2), (0, R2, 12.6)))
    # interior: baffles, mirrors, spider
    add("black", lathe([(R2-.07, L), (R2-.07, 5.1), (0.0, 5.0)], 160))
    for z in np.arange(5.6, 12.95, .24): add("black", lathe([(R2-.075, z), (R2-.20, z+.05), (R2-.20, z+.056), (R2-.075, z+.01)], 128))
    rr = np.linspace(.31, 1.2, 24); add("mirror", lathe([(r, 5.18+r*r/(4*2.76)*1.0) for r in rr], 160)); add("steel", lathe([(1.2, 5.31), (1.24, 5.31), (1.24, 5.1)], 160)); add("black", lathe([(.31, 5.1), (.27, 7.9), (.255, 7.9), (.29, 5.1)], 64)); add("black", lathe([(.0, 10.55), (.31, 10.5), (.31, 9.85), (.29, 9.85), (.15, 10.05)], 64)); add("mirror", lathe([(.15, 10.05), (.0, 10.03)], 40))
    for k in range(4): t = ang(45+90*k); add("black", xf(box(((R2-.07+.3)/2, 0, 10.2), (R2-.37, .014, .42)), rotm((0, 0, 1), t)))
    # high-gain antennas (+y, -y)
    for s in (1, -1):
        o = f"hga{'p' if s > 0 else 'm'}"; add("steel", rod((0, s*R2, 9.0), (0, s*(R2+2.05), 9.35), .038, 12), o); add("frame", box((0, s*(R2+2.12), 9.40), (.20, .24, .24)), o); r = np.linspace(0, .66, 16); d = lathe([(q, q*q*.42) for q in r], 72); b = (d[0]-[0, 0, .012], -d[1], d[2][:, ::-1]); Q = rotm((1, 0, 0), -s*pi/2); [add(mt, xf(g, Q, (0, s*(R2+2.28), 9.42)), o) for mt, g in (("dish", (d[0], -d[1], d[2])), ("white", b), ("steel", lathe([(.66, .183), (.675, .19), (.66, .20)], 72)), ("steel", rod((.0, 0, 0), (0, 0, .46), .018, 8)), ("frame", lathe([(0, .42), (.06, .42), (.05, .50), (0, .50)], 20)))]
        add("steel", xf(box((R2+.03, 0, 9.0), (.12, .30, .22)), rotm((0, 0, 1), s*pi/2)))
    # original flexible roll-out solar arrays (+x, -x); pivot at z = 6.2
    for s in (1, -1):
        o = f"sa{'p' if s > 0 else 'm'}"; add("steel", rod((s*R2, 0, 0), (s*2.45, 0, 0), .055, 16), o); add("frame", box((s*(R2+.12), 0, 0), (.26, .34, .34)), o); add("steel", rod((s*2.45, 0, 0), (s*5.05, 0, 0), .11, 24), o); add("frame", box((s*2.5, 0, 0), (.12, .30, .36)), o); add("frame", box((s*5.0, 0, 0), (.12, .26, .32)), o); x0, x1 = 2.58, 4.92
        for q in (1, -1):
            n = 5; ln = 5.72; g = .02
            for k in range(n):
                a, b = q*(.18+k*ln/n+g), q*(.18+(k+1)*ln/n-g); zc, hz = (a+b)/2, abs(b-a); nx = 13; X = np.linspace(x0, x1, nx)*s; Z = np.linspace(a, b, 7)[:, None]; bow = .035*np.sin((np.abs(Z)-.18)/ln*pi)+.010*np.cos((np.abs(Z)-.18)/ln*n*2*pi); P = np.stack([X+0*Z, bow+.004+0*X, Z+0*X], -1); add("cell", grid(P, np.broadcast_to([0, 1, 0], P.shape)), o); add("kapton", grid(P-[0, .008, 0], np.broadcast_to([0, -1, 0], P.shape)), o)
                add("steel", rod((s*x0, float(bow[-1, 0]), b), (s*x1, float(bow[-1, 0]), b), .006, 6), o)
            for x in (x0-.06, x1+.06): add("steel", rod((s*x, 0, 0), (s*x, 0, q*(ln+.27)), .017, 8), o)
            add("steel", rod((s*(x0-.1), 0, q*(ln+.26)), (s*(x1+.1), 0, q*(ln+.26)), .032, 12), o)
    # aperture door, hinge at +y edge of the light shield; closed pose lies on z = L
    add("mli", lathe([(0, .035), (R2-.01, .035), (R2+.01, .02), (R2+.01, -.0), (R2-.01, -.015)], 160), "door"); add("black", lathe([(R2-.02, -.016), (0, -.016)], 120), "door"); add("frame", box((0, R2+.05, 0), (.5, .16, .10)), "door"); [add("mli_tape", box((0, y, .037), (2*math.sqrt(max(R2**2-y*y, .01))-.1, .05, .006)), "door") for y in (-1., -.5, 0, .5, 1.)]
    return M
_CR = {}
class Hubble:
    """Body axis +z looks out of the telescope. Solar arrays turn about x (sa, degrees); door angle in degrees (0 closed, 105 open)."""
    def __init__(s): names = list(HST_MATS); s.M = fl.Model(hubble_mesh().objs(names), [HST_MATS[k] for k in names]); s.ctr = np.array([0, 0, 6.3])
    def pose(s, R, t, sa=0.0, door=105.0, vis=None):
        l = np.tile(np.eye(3, 4), (s.M.n, 1, 1))
        for i, n in enumerate(s.M.names):
            if n in ("sap", "sam"): l[i, :, :3] = rotm((1, 0, 0), sa*D2R); l[i, :, 3] = (0, 0, 6.2)
            if n == "door": Q = rotm((1, 0, 0), -door*D2R); h = np.array([0, 1.60, 0.0]); l[i, :, :3] = Q; l[i, :, 3] = np.array([0, 0, 13.04])+h-Q@h
        l[:, :, 3] -= s.ctr; s.M.pose(R, t, l, vis); return s.M
def get(name):
    if name not in _CR: _CR[name] = {"hubble": Hubble}[name]() if name in ("hubble",) else globals()[name]()
    return _CR[name]
