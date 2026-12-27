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
        o = f"hga{'p' if s > 0 else 'm'}"; add("steel", rod((0, s*R2, 9.0), (0, s*(R2+2.05), 9.35), .038, 12), o); add("frame", box((0, s*(R2+2.12), 9.40), (.20, .24, .24)), o); r = np.linspace(0, .66, 34)[:, None]; an = np.linspace(0, 2*pi, 193); l = np.sqrt(1+(.84*r)**2); d = grid(np.stack([r*np.cos(an), r*np.sin(an), .42*r*r+0*an], -1), np.stack([.84*r/l*np.cos(an), .84*r/l*np.sin(an), -1/l+0*an], -1)); b = (d[0]-[0, 0, .012], -d[1], d[2][:, ::-1]); Q = rotm((1, 0, 0), -s*pi/2); [add(mt, xf(g, Q, (0, s*(R2+2.28), 9.42)), o) for mt, g in (("dish", (d[0], -d[1], d[2])), ("white", b), ("steel", lathe([(.66, .183), (.675, .19), (.66, .20)], 192)), ("steel", rod((.0, 0, 0), (0, 0, .46), .018, 8)), ("frame", lathe([(0, .42), (.06, .42), (.05, .50), (0, .50)], 20)))]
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
WEBB_MATS = {"gold": fl.mat((1.0, .70, .24), 1.0, .012), "goldback": fl.mat((.16, .12, .07), .5, .4), "black": fl.mat((.022, .021, .024), .0, .55, .02, 3.0, kind=1), "kapton": fl.mat((.62, .44, .50), .78, .27, .020, 3.2, kind=1), "strut": fl.mat((.035, .036, .040), .1, .34), "silver": fl.mat((.88, .87, .89), .86, .19, .0022, .9, kind=1), "pink": fl.mat((.84, .60, .69), .86, .23, .0028, .9, kind=1), "blue": fl.mat((.36, .44, .54), .8, .35), "white": fl.mat((.66, .66, .64), 0, .5), "grey": fl.mat((.26, .26, .27), .5, .42), "cell": fl.mat((.012, .020, .075), .35, .16, kind=3, col2=(.40, .37, .30), p0=.09), "sm": fl.mat((1.0, .70, .24), 1.0, .012)}
def seg_map(a0, b0, a1, b1):
    """Affine map carrying the planar segment a0-b0 onto a1-b1 (rotation about z plus axial stretch)."""
    a0, b0, a1, b1 = [np.array([*q, 0.]) for q in (a0, b0, a1, b1)]; d0 = b0-a0; d1 = b1-a1; k = np.linalg.norm(d1)/np.linalg.norm(d0); u0 = d0/np.linalg.norm(d0); th = math.atan2(d1[1], d1[0])-math.atan2(d0[1], d0[0]); A = rotm((0, 0, 1), th)@(np.eye(3)+(k-1)*np.outer(u0, u0)); return A, a1-A@a0
class Webb:
    """NASA's model, regrouped so the real unfolding can be played. +x is where the telescope looks, -y is towards the Sun."""
    H = np.array([1.30, 3.45]); S = np.array([8.35, 6.33]); T = np.array([1.12, 10.24]); Q = np.array([8.30, 6.80]); FH = (1.95, 1.45); AH = (-1.95, 1.50); FL = (-10.50, 4.41); ctr = np.array([0.0, 4.6, 0.0])
    G = ["bus", "tel", "wingp", "wingm", "sm", "topa", "topb", "fwd", "aft", "flap"]+[f"b{q}{k}" for q in "pm" for k in range(6)]
    def __init__(s):
        import scipy.sparse as sp
        P = pickle.load(open(MODELS+"jwst_a.pkl", "rb")); M = Mesh(); s.mem = {}; mt = list(WEBB_MATS); E = (s.T+s.Q)/2; s.E0 = E
        for p in P:
            n = p["name"].split(":")[-1] if "poly" in p["name"] else p["name"].split(":", 1)[-1]; v = np.asarray(p["v"], float); nn = np.asarray(p["n"], float); f = np.asarray(p["f"], np.int64); c = p["col"]; lo, hi = v.min(0), v.max(0); m = (lo+hi)/2
            if n.startswith("poly_p"): l = int(n.split("_l")[1][0]); s.mem[(l, n.endswith("bot"))] = (v, f); continue
            if n.startswith(("aft_flap", "flap_hinge")) and lo[0] < -12: continue
            col = np.asarray(c, float)[:3] if c is not None else np.array([40., 40, 40]); isq = n.startswith("mirror") and n[6:7].isdigit()
            mat = "gold" if isq and n.endswith("b") else "goldback" if isq else "white" if col.min() > 120 else "kapton" if abs(col-[38.25, 26.8, 30.6]).max() < 1.5 or abs(col-[30.6, 26.8, 38.25]).max() < 1.5 else "black" if abs(col-[27.6, 25.5, 31.9]).max() < 1.5 or col.max() < 26 else "blue" if abs(col-[42.6, 59.7, 76.5]).max() < 2 or abs(col-[53.5, 65, 76.5]).max() < 2 else "grey"
            if "arm" in n and hi[0] > 1.0: mat = "strut"
            if isq and mat == "gold": nn = norm(np.stack([1+0*v[:, 0], -(v[:, 1]-6.27)/15.9, -v[:, 2]/15.9], -1))
            if "arm" in n and hi[0] > 1.5:   # split the secondary-mirror tripod
                q = v[f].mean(1); d = s.Q-s.T; L = np.linalg.norm(d); u = d/L; w = q[:, :2]-s.T; al = w@u; pe = np.abs(w[:, 0]*u[1]-w[:, 1]*u[0]); top = (pe < .42) & (np.abs(q[:, 2]) < .14) & (al < L-.25) & (al > -.2); g = np.where(top, np.where(al < L/2, 5, 6), 4)
                for k in (4, 5, 6):
                    if (g == k).any(): M.add(s.G[k], mat, (v, nn, f[g == k]))
                continue
            if n.startswith("mboom"):
                q = "p" if m[2] > 0 else "m"; az = np.abs(v[:, 2]); k = 0 if "base" in n or "lock" in n or az.min() < 1.0 and az.max() < 2.1 else 5 if "spred" in n or "cap" in n or "mts" in n else min(5, max(1, int(round((az.mean()-1.9)/1.08+.5)))); g = f"b{q}{k}"
            elif isq and abs(m[2]) > 2 or n.startswith("wing"): g = "wingp" if m[2] > 0 else "wingm"
            elif n.startswith(("aft_flap", "flap_hinge")) and hi[0] < -10.45: g = "flap"
            elif lo[0] > 1.9 and m[1] < 2.6: g = "fwd"
            elif hi[0] < -1.75 and lo[1] > 1.2: g = "aft"
            elif lo[1] > 1.84 and abs(m[0]) < 3: g = "tel"
            else: g = "bus"
            M.add(g, mat, (v, nn, f))
            if n.startswith(("aft_flap", "flap_hinge")) and lo[2] > .37: M.add("flap", mat, (v*[1, 1, -1], nn*[1, 1, -1], f[:, ::-1]))
        # secondary mirror: gold face towards the primary, dark housing behind
        Ry = rotm((0, 1, 0), -math.pi/2); sm = lathe([(r, .012-.02*(r/.37)**2) for r in np.linspace(0, .37, 14)], 72); M.add("sm", "sm", xf((sm[0], sm[1]*np.sign(sm[1][:, 2:3]+1e-9), sm[2]), Ry, (8.28, 6.33, 0))); M.add("sm", "goldback", xf(lathe([(0, 0), (.40, 0), (.40, .10), (.30, .34), (0, .36)], 64), rotm((0, 1, 0), math.pi/2), (8.30, 6.33, 0)))
        s.lay = []
        for l in range(1, 6): v, f = s.mem[(l, False)]; s.lay.append(v)
        F = s.mem[(1, False)][1]; s.F = F; nf = len(F); s.Sp = sp.csr_matrix((np.ones(3*nf), (F.T.ravel(), np.tile(np.arange(nf), 3))), shape=(len(s.lay[0]), nf))
        obj = M.objs(mt); s.names = [o[0] for o in obj]; ix = {m: i for i, m in enumerate(mt)}; s.nm = len(obj)
        for l in range(5): v = s.lay[l]; obj.append((f"L{l}", v, 0*v+[0, 1, 0], F, np.full(nf, ix["silver"])))
        for l in range(2): v = s.lay[l]-[0, .006, 0]; obj.append((f"P{l}", v, 0*v+[0, -1, 0], F, np.full(nf, ix["pink"])))
        s.M = fl.Model(obj, [WEBB_MATS[k] for k in mt], dynamic=True); s.key = None
    def membranes(s, bp, bm, ten, fw, af):
        """bp, bm: mid-boom extension on each side; ten: tension of the five layers; fw, af: pallet angles in radians."""
        base = s.lay[0]; z0 = base[:, 2]; g = .88; out = []
        for l in range(5):
            v = s.lay[l].copy(); az = np.abs(v[:, 2]); e = np.where(v[:, 2] > 0, bp, bm); sc = .035+.965*e; za = np.where(az < g, az, g+(az-g)*sc); t = float(ten[l]); loose = 1-t
            y = base[:, 1]+.035*l+(v[:, 1]-base[:, 1]-.035*l)*t; x = v[:, 0]; w = np.clip((az-g)/.6, 0, 1); ph = 1.7*l
            fold = np.clip(1-e, 0, 1)**.6*.15*np.sin(az*2*math.pi/.62+.4*np.sin(x*1.3)+.3*ph); slack = loose*np.clip(e*1.6-.25, 0, 1)*(.13*np.sin(1.05*x+ph)*np.sin(.85*az+.6*ph)+.05*np.sin(2.7*x-1.9*az+ph)+.018*np.sin(7.1*az+2.2*x+ph))*np.clip((7.2*(1-np.abs(x)/10.4)-az)/1.2, 0, 1)
            y = y+w*(fold+slack)
            if l: d = y-low-.012; y = low+.012+.5*(d+np.sqrt(d*d+.03**2))          # loose layers rest on the one below and never pass through it
            low = y; v[:, 0] = x; v[:, 1] = y; v[:, 2] = np.sign(v[:, 2])*za
            for (hx, hy), sg, a in ((s.FH, 1, fw), (s.AH, -1, -af)):
                if abs(a) > 1e-4: q = np.clip((sg*(v[:, 0]-hx)+.25)/.5, 0, 1); q = q*q*(3-2*q); c, n_ = np.cos(a*q), np.sin(a*q); dx, dy = v[:, 0]-hx, v[:, 1]-hy; v[:, 0], v[:, 1] = hx+c*dx-n_*dy, hy+n_*dx+c*dy
            a, b, c = v[s.F[:, 0]], v[s.F[:, 1]], v[s.F[:, 2]]; n = s.Sp@np.cross(b-a, c-a); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; n *= np.where(n[:, 1:2] < 0, -1., 1.) if abs(fw)+abs(af) < .1 and min(bp, bm) > .5 else 1.; out.append((v, n))
        return out
    def pose(s, R, t, tower=1., wings=(1., 1.), sm=1., pal=(1., 1.), booms=(1., 1.), ten=(1.,)*5, flap=1., vis=None):
        fw, af = (1-pal[0])*88*D2R, (1-pal[1])*68*D2R; key = (round(booms[0], 5), round(booms[1], 5), tuple(np.round(ten, 5)), round(fw, 5), round(af, 5))
        if key != s.key:
            L = s.membranes(booms[0], booms[1], ten, fw, af); s.key = key
            for l in range(5): s.M.reshape(s.nm+l, *L[l])
            for l in range(2): s.M.reshape(s.nm+5+l, L[l][0]-L[l][1]*.006, -L[l][1])
        up = np.array([0, -1.22*(1-tower), 0]); l = np.tile(np.eye(3, 4), (s.M.n, 1, 1))
        def about(Q, h): h = np.array(h, float); return Q, h-Q@h
        for i, g in enumerate(s.names):
            A, b = np.eye(3), np.zeros(3)
            if g in ("wingp", "wingm"): k = 0 if g == "wingp" else 1; q = -1 if k == 0 else 1; A, b = about(rotm((0, 1, 0), q*(1-wings[k])*104*D2R), (.62, 0, -q*1.70))
            if g in ("sm", "topa", "topb"):
                th = (1-sm)*66*D2R; Rz = rotm((0, 0, 1), th); h = np.array([*s.H, 0]); q = (Rz@(np.array([*s.Q, 0])-h)+h)[:2]
                if g == "sm": A, b = Rz, h-Rz@h
                else:
                    d = q-s.T; L = np.linalg.norm(d); a = np.linalg.norm(s.E0-s.T); hh = math.sqrt(max(a*a-L*L/4, 0)); pn = np.array([d[1], -d[0]])/L; e = (s.T+q)/2+pn*hh; k = float(fl.smooth(0, .35, sm)); e = np.array([1.75, 6.4])*(1-k)+e*k; A, b = seg_map(s.T, s.E0, s.T, e) if g == "topa" else seg_map(s.E0, s.Q, e, q)
            if g in ("tel", "wingp", "wingm", "sm", "topa", "topb"): b = b+up
            if g == "fwd": A, b = about(rotm((0, 0, 1), fw), (*s.FH, 0))
            if g in ("aft", "flap"):
                A, b = about(rotm((0, 0, 1), -af), (*s.AH, 0))
                if g == "flap": A2, b2 = about(rotm((0, 0, 1), -(1-flap)*150*D2R), (*s.FL, 0)); A, b = A@A2, A@b2+b
            if g[0] == "b" and g[1] in "pm": e = booms[0] if g[1] == "p" else booms[1]; k = int(g[2]); b = np.array([0, 0, (-1 if g[1] == "p" else 1)*(1-e)*max(0., 1.08*k-.15)])
            l[i, :, :3] = A; l[i, :, 3] = b
        l[:, :, 3] -= s.ctr; s.M.pose(R, t, l, vis); return s.M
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
    if name not in _CR: _CR[name] = {"hubble": Hubble, "webb": Webb}[name]()
    return _CR[name]
def rounder(p, levels=2, k=.75):
    """Split every triangle in four and lift the new points onto the curve its corner normals describe, so coarse models lose their corners. Neighbours share each lifted point: no cracks."""
    v, n, f, uv = p["v"].astype(np.float64), p["n"].astype(np.float64), np.asarray(p["f"]), p["uv"]; n = n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); tol = 1e-4*np.ptp(v, axis=0).max()
    for _ in range(levels):
        w = np.unique(np.round(v/tol).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); A, B = f[:, [0, 1, 2]].ravel(), f[:, [1, 2, 0]].ravel(); e = np.sort(np.stack([w[A], w[B]], 1), 1); u = np.unique(e, axis=0, return_inverse=True)[1].ravel()
        m = (v[A]+v[B])*.5; d = -.5*k*(((m-v[A])*n[A]).sum(1)[:, None]*n[A]+((m-v[B])*n[B]).sum(1)[:, None]*n[B]); c = np.bincount(u); D = np.stack([np.bincount(u, d[:, i]) for i in range(3)], 1)/c[:, None]; nv = len(v); i = np.arange(len(A)).reshape(-1, 3)+nv
        nn = n[A]+n[B]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); v = np.concatenate([v, m+D[u]]); n = np.concatenate([n, nn]); uv = None if uv is None else np.concatenate([uv, (uv[A]+uv[B])*.5])
        f = np.concatenate([np.stack([f[:, 0], i[:, 0], i[:, 2]], 1), np.stack([i[:, 0], f[:, 1], i[:, 1]], 1), np.stack([i[:, 2], i[:, 1], f[:, 2]], 1), i])
    return dict(p, v=v.astype(np.float32), n=n.astype(np.float32), f=f, uv=None if uv is None else uv.astype(np.float32))
def cleaned(im, up=4):
    """A small, noisy photo texture made fit for close-ups: noise and colour casts out, edges crisp, four times the size."""
    import cv2
    y = cv2.cvtColor(np.ascontiguousarray(im), cv2.COLOR_RGB2YCrCb); L = cv2.fastNlMeansDenoising(y[..., 0], None, 11, 5, 15); c = cv2.GaussianBlur(cv2.medianBlur(y[..., 1:], 5).astype(np.float32), (0, 0), 1.2)-128; m = np.hypot(c[..., 0], c[..., 1]); c *= (np.clip((m-16)/16, 0, 1))[..., None]      # keep flags and badges, drop casts
    cl = cv2.morphologyEx(L, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))); n, lab, st, _ = cv2.connectedComponentsWithStats(((cl.astype(int)-L) > 12).astype(np.uint8)); small = (st[:, 4] < 280) & (np.maximum(st[:, 2], st[:, 3]) < 30); small[0] = False; k = cv2.GaussianBlur(cv2.dilate(small[lab].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.); L = np.clip(L*(1-k)+cl*k, 0, 255).astype(np.uint8)      # specks
    h, w = L.shape; q = cv2.resize(L.astype(np.float32), (w*up, h*up), interpolation=cv2.INTER_CUBIC); r = np.ones((2*up+1, 2*up+1), np.uint8); lo, hi = cv2.GaussianBlur(cv2.erode(q, r), (0, 0), up), cv2.GaussianBlur(cv2.dilate(q, r), (0, 0), up)
    t = np.clip((q-lo)/np.maximum(hi-lo, 1), 0, 1); s_ = np.clip((t-.5)*2.6+.5, 0, 1); s_ = s_*s_*(3-2*s_); g = np.clip((hi-lo-45)/45, 0, 1); q = q*(1-g)+(lo+(hi-lo)*s_)*g; c = cv2.resize(c, (w*up, h*up), interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(np.clip(np.dstack([q, c[..., 0]+128, c[..., 1]+128]), 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2RGB)
def from_pkl(name, matfn, groups=None, scale=1.0, R=None, t=(0, 0, 0), prefix=None, drop=None, texfix=None, cull=None, split=None, smooth=None):
    """NASA model file -> renderer model. matfn(part) -> material dict; groups(part) -> rigid group name."""
    import pickle, cv2
    P = pickle.load(open(f"{fl.SCR}/assets/models/{name}.pkl", "rb")); R = np.eye(3) if R is None else np.asarray(R, float); G = {}; mats = []; key = {}; texs = []
    if split: P = [q for p in P for q in split(p)]
    if smooth: P = [rounder(p, smooth(p)) if smooth(p) else p for p in P]
    for p in P:
        if drop and drop(p): continue
        if cull is not None: k = cull(p); p = dict(p, f=p["f"][k]) if k is not None else p
        g = groups(p) if groups else "all"; m = dict(matfn(p)); ti = p["texi"]
        if ti is not None and m.pop("usetex", True):
            tn = f"{name}_{ti}{p.get('sfx', '')}"
            if tn not in texs: im = cv2.imread(f"{fl.SCR}/assets/models/tex_{name}/{ti}.img", cv2.IMREAD_COLOR)[..., ::-1]; im = texfix(tn, im) if texfix else im; fl.make_tex(tn, np.ascontiguousarray(im), 0, wrap=True); texs.append(tn)
            m["tex"] = texs.index(tn)+1
        m.pop("usetex", None); k = repr(sorted(m.items(), key=lambda a: a[0]))
        if k not in key: key[k] = len(mats); mats.append(m)
        G.setdefault(g, []).append((p, key[k]))
    objs, uv = [], []
    for g, L in G.items():
        V, N, F, M, nv = [], [], [], [], 0
        for p, mi in L: V.append((p["v"]@R.T*scale+np.asarray(t)).astype(np.float32)); N.append((p["n"]@R.T).astype(np.float32)); F.append(p["f"]+nv); M.append(np.full(len(p["f"]), mi)); uv.append(p["uv"] if p["uv"] is not None else np.zeros((len(p["v"]), 2), np.float32)); nv += len(p["v"])
        objs.append((g, np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(M)))
    return fl.Model(objs, mats, uv=np.concatenate(uv), texs=texs)
def discovery():
    """Orbiter with an open bay (metres; +x nose, +z out of the bay)."""
    if "disc" in _C2: return _C2["disc"]
    def m(p):
        n = p["mat"]; c = np.array(p["col"], float)/255
        if "glass" in n or "blac" in n or "win-out" in n: return fl.mat((.01, .012, .016), 0, .12)
        if n == "shut-bay-fwd" or n == "shut-bay-aft": return fl.mat((.62, .63, .66), 0, .7, .05, 6.0)
        if n == "belly": return fl.mat((.03, .03, .034), 0, .8, .02, 9., usetex=False) if False else dict(fl.mat((.030, .030, .034), 0, .8, .02, 9.), usetex=False)
        if n.startswith("OMS pod") and "back" not in n: return dict(fl.mat((.80, .80, .785), 0, .72, 0, 1.25, kind=7, p0=1), usetex=False, axes=1)
        if n == "shut-bay": return fl.mat((.92, .92, .92), 0, .62)
        if p["texi"] is not None: return dict(fl.mat((.90, .90, .885), 0, .66, 0, 1.25, kind=7, p0=1), axes=1)
        if "handrail" in n: return fl.mat((.75, .52, .02), 0, .5)
        if "OMS" in n and "back" in n or "RCS" in n: return fl.mat((.05, .05, .055), 0, .6)
        return fl.mat(tuple(np.clip(c**2.2*1.5, .02, .85)), 0, .6)
    def fix(n, im):
        """1990 markings: read correctly on both sides, and no roundels (they returned to the fleet later)."""
        import cv2; im = im.copy(); h, w = im.shape[:2]
        if "_7" in n or "_8" in n: a, b = int(.137*w), int(.176*w); im[int(.42*h):int(.66*h), a:b] = im[int(.42*h):int(.66*h), int(.41*w):int(.41*w)+b-a]
        if n.endswith("s"): a, b = int(.172*w), int(.408*w); im[int(.36*h):int(.70*h), a:b] = im[int(.36*h):int(.70*h), a:b][:, ::-1]
        if n.endswith("_3"): m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (int(.107*w), int(.258*h)), (int(.058*w), int(.050*h)), 0, 0, 360, 255, -1); im = cv2.inpaint(np.ascontiguousarray(im), m, 6, cv2.INPAINT_TELEA)
        if n.endswith("_11"):      # marks near the foot of the rudder
            x0, x1, y0, y1 = (int(q*w/640) for q in (326, 388, 74, 157)); a = np.ascontiguousarray(im[y0:y1, x0:x1]); g = a.mean(2); m = cv2.dilate((g < np.median(g)-7).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2); im = np.array(im); im[y0:y1, x0:x1] = cv2.inpaint(a, m, 4, cv2.INPAINT_TELEA)
        return cleaned(im)
    def cull(p):
        q = p["v"][p["f"]]
        if p["mat"].startswith("OMS pod"): return q[..., 0].max(1) < -300
        if p["mat"] == "cockpit side": return q[..., 0].min(1) > 380
        if "doorlatc" in p["mat"]: return np.ptp(q[..., 0], axis=1) < 60
        return None
    def split(p):
        if not p["mat"].startswith("side"): return [p]
        y = p["v"][p["f"]][..., 1].mean(1); return [dict(p, f=p["f"][y < 0], sfx="s"), dict(p, f=p["f"][y >= 0], sfx="p")]
    _C2["disc"] = from_pkl("shuttle_d", m, scale=.0254, texfix=fix, cull=cull, split=split, smooth=lambda p: 2 if p["mat"].startswith(("OMS pod", "nose")) else 0); return _C2["disc"]
def stack():
    """Shuttle at lift-off: orbiter, tank and boosters (metres; -z is up the stack)."""
    if "stack" in _C2: return _C2["stack"]
    def m(p):
        n = p["mat"]; v = p["v"]; lo, hi = v.min(0), v.max(0); front = hi[2] < 5
        if n == "shuttlesrbsande6": return fl.mat((.44, .175, .060), 0, .88, 0, 1., kind=7, p0=2, col2=(0, -4.42, 0))
        if n.startswith("shuttlesrbsande"): return fl.mat((.80, .80, .79), 0, .55, 0, 1., kind=7, p0=3, col2=(2.0, 8.2, 0))
        if n == "anisotropic1SG" or (n == "blinn1SG" and len(p["f"]) < 100): return fl.mat((.006, .008, .011), 0, .10)                                                              # windows
        if n in ("lambert5SG", "blinn3SG") and front: return fl.mat((.030, .030, .033), 0, .60)                                                                                    # black tiles around them
        if n == "blinn1SG": return fl.mat((.085, .085, .090), 0, .50)                                                                                                            # carbon nose cap
        if n in ("blinn6SG", "initialShadingGr", "boosters_initial", "blinn4SG", "lambert9SG"): return fl.mat((.10, .10, .11), .5, .45)
        return dict(fl.mat((.80, .80, .785), 0, .66, 0, 1.25, kind=7, p0=1, col2=(.024, .024, .027)), axes=2)
    _C2["stack"] = from_pkl("shuttle_a", m, scale=56.1/41.9, drop=lambda p: p["mat"] in ("lambert7SG", "lambert8SG"), smooth=lambda p: 2 if p["mat"].startswith("shuttlesrbsande") else 0); return _C2["stack"]
def ariane():
    """Ariane 5 ECA (metres; +z up, base of the boosters at 0): built from published dimensions, 53 m tall, core and long fairing 5.4 m wide."""
    if "ariane" in _C2: return _C2["ariane"]
    mt = {"core": fl.mat((.74, .70, .62), 0, .62, .015, .8), "white": fl.mat((.84, .84, .82), 0, .50, .010, .6), "band": fl.mat((.09, .09, .10), .2, .5), "noz": fl.mat((.20, .19, .19), .8, .42), "skirt": fl.mat((.30, .29, .28), .3, .6)}; M = Mesh(); add = lambda m, p, x=0., y=0., n=96: M.add("a5", m, xf(lathe(p, n), np.eye(3), (x, y, 0)))
    add("noz", [(.55, 3.4), (.62, 2.9), (.98, 1.4), (1.04, .6)]); add("skirt", [(1.2, 3.3), (2.2, 3.5), (2.68, 4.4), (2.70, 6.0)]); add("core", [(2.70, 6.0), (2.70, 30.6)]); add("band", [(2.71, 30.6), (2.71, 31.4)]); add("white", [(2.70, 31.4), (2.70, 34.9)]); add("band", [(2.71, 34.9), (2.71, 35.5)])
    a = np.linspace(0, 1, 24); og = [(2.70*math.sqrt(max(1-(t**1.75), 0)), 47.0+6.0*t) for t in a]; add("white", [(2.70, 35.5), (2.72, 36.2), (2.72, 46.6)]+og); [add("core", [(2.705, z-.05), (2.735, z-.04), (2.735, z+.04), (2.705, z+.05)]) for z in (12.2, 18.4, 24.6)]
    for s_ in (-1, 1):
        x = s_*4.36; add("noz", [(.80, 2.7), (1.05, 1.6), (1.50, .0)], x); add("band", [(1.52, 2.0), (1.55, 2.6), (1.55, 4.6)], x); add("white", [(1.525, 4.6), (1.525, 27.2)], x); add("band", [(1.53, 27.2), (1.53, 27.8)], x); add("white", [(1.525, 27.8), (1.48, 28.4), (1.20, 30.0), (.70, 31.3), (.22, 31.9), (0, 32.0)], x)
        for z in (5.2, 28.9): M.add("a5", "band", xf(box((0, 0, 0), (.9, .35, .35)), np.eye(3), (s_*2.95, 0, z)))
        for z in (9.7, 14.9, 20.1): add("core", [(1.527, z-.04), (1.55, z-.03), (1.55, z+.03), (1.527, z+.04)], x)
    k = list(mt); _C2["ariane"] = fl.Model(M.objs(k), [mt[q] for q in k]); return _C2["ariane"]
def roman():
    """The Nancy Grace Roman Space Telescope as launched, from NASA's printable model (metres; +x along the line of sight, +z towards the Sun). Materials are assigned by place and direction."""
    if "roman" in _C2: return _C2["roman"]
    b = open(fl.SCR+"/assets/romanweb/roman.stl", "rb").read(); n = int(np.frombuffer(b[80:84], "<u4")[0]); d = np.frombuffer(b[84:84+50*n], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); v = d["v"].astype(np.float64); e = np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0]); a = np.linalg.norm(e, axis=1); k = a > 1e-9; v, N = v[k], e[k]/a[k][:, None]; c = v.mean(1)
    mt = {"cells": fl.mat((.010, .016, .055), .35, .16, 0, 1., kind=3, col2=(.085, .095, .14), p0=.16), "blanket": fl.mat((.70, .70, .72), .15, .5, .010, 2.5, kind=1), "white": fl.mat((.80, .80, .79), 0, .45), "ring": fl.mat((.46, .47, .50), .85, .35), "foil": fl.mat((.74, .72, .70), .88, .24, .020, 2.6, kind=1), "amber": fl.mat((.80, .46, .16), .88, .26, .022, 3.0, kind=1), "dark": fl.mat((.030, .030, .034), .3, .42, .012, 2.2, kind=1), "black": fl.mat((.006, .006, .007), 0, .7)}; name = list(mt); m = np.full(len(v), name.index("foil")); put = lambda q, w: m.__setitem__(q, name.index(w)); x, y, z = c.T; ax = c-np.array([0, 0, -36.]); ax[:, 0] = 0; inward = (N*ax).sum(1) < 0
    top = z > -3.2; put(top, "white"); put(top & (N[:, 2] < -.5), "blanket"); put(top & (N[:, 2] > .97) & (z > -1.2), "cells"); put((np.abs(N[:, 1]) > .55) & ~top & (x > -46) & (x < 8) & (z < -34), "white"); put(~top & (x > -80) & (x < -52), "amber"); front = (x > 66) & ~top; put(front, "dark"); put(front & inward, "black"); put((x > 58) & (N[:, 0] > .8) & ~top, "black"); aft = x < -80; put(aft & ~top, "ring"); put((x < -80) & ((z > 1.2) | (x < -101)), "white")
    s = 12.8/215.; P = ((v-np.array([10., 0, -32.]))*s).reshape(-1, 3).astype(np.float32); key = np.round(v.reshape(-1, 3), 3); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); W = np.repeat(e[k], 3, 0); S = np.zeros((inv.max()+1, 3)); np.add.at(S, inv, W); S = S[inv]; S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12); F = np.repeat(N, 3, 0); flat = (S*F).sum(1) < .80; S[flat] = F[flat]        # smooth where surfaces curve, crisp at edges
    _C2["roman"] = fl.Model([("roman", P, S.astype(np.float32), np.arange(len(P)).reshape(-1, 3), m)], [mt[q] for q in name]); return _C2["roman"]
def suit():
    """Spacesuit (metres; +y head, +z back)."""
    if "suit" in _C2: return _C2["suit"]
    def m(p):
        n = p["mat"].split(":")[-1]; c = np.array(p["col"], float)/255
        if "blinn3SG" in n or "blinn1SG" in n: return fl.mat((.95, .62, .18), 1.0, .10)
        if "blinn2SG" in n: return fl.mat((.55, .56, .58), .8, .35)
        if p["texi"] is not None: return fl.mat((.8, .8, .8), 0, .8)
        if c.min() > .8: return fl.mat((.80, .79, .76), 0, .92, .012, 60.0)
        return fl.mat(tuple(np.clip(c**2.2, .02, .8)), 0, .7)
    def cull(p):
        """Remove the manned manoeuvring unit: Hubble's crews worked on tethers and on the robot arm."""
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        n = p["mat"].split(":")[-1]; v, f = p["v"], p["f"]
        if "jetpack" in n or n in ("emusuit21_lambert5SG", "emusuit21_emusuit5_lambert5SG"): return np.zeros(len(f), bool)
        _, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True); g = inv.ravel()[f]; N = g.max()+1; _, l = connected_components(coo_matrix((np.ones(len(g)*2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (N, N)), False); l = l[g[:, 0]]; keep = np.ones(len(f), bool)
        for k in np.unique(l):
            q = v[f[l == k]].reshape(-1, 3); a, b = q.min(0), q.max(0)
            if b[2] > .63 or a[1] < .60 and a[2] > .20 or (len(q)//3 < 900 and (a[0] < -.38 or b[0] > .40) and "body" not in n) or ("blinn2" in n and (a[2] < -.18 or b[0] > .40)) or ("initial" in n and len(q) > 300) or len(q)//3 == 208: keep[l == k] = False
        return keep
    _C2["suit"] = from_pkl("emu", m, cull=cull); return _C2["suit"]
_C2 = {}
