"""El Caracol, the stone observatory at Chichen Itza, twice: as it stood about AD 906, and as the ruin of today. Terraces, stairs and tower, the low forest around them, and two people looking up. Metres; +y is towards the viewer (north), z up."""
import math, numpy as np
from craft import Mesh, box, lathe, grid, rod, xf, rotm, join
import fl
pi, D2R, UP = math.pi, math.pi/180, np.array([0, 0, 1.0])
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def euler(a):
    """n small rotations from n x 3 angles (radians)."""
    c, s = np.cos(a), np.sin(a); o, l = np.zeros(len(a)), np.ones(len(a)); X = np.stack([l, o, o, o, c[:, 0], -s[:, 0], o, s[:, 0], c[:, 0]], 1).reshape(-1, 3, 3); Y = np.stack([c[:, 1], o, s[:, 1], o, l, o, -s[:, 1], o, c[:, 1]], 1).reshape(-1, 3, 3); Z = np.stack([c[:, 2], -s[:, 2], o, s[:, 2], c[:, 2], o, o, o, l], 1).reshape(-1, 3, 3); return Z@Y@X
def many(proto, t, size, R):
    """Copies of one small mesh, all in one: positions n x 3, sizes n x 3, rotations n x 3 x 3."""
    v, n, f = proto; t = np.asarray(t, float); k = len(t); V = np.einsum("nij,nmj->nmi", R, v[None]*np.asarray(size, float)[:, None])+t[:, None]; N = unit(np.einsum("nij,nmj->nmi", R, n[None]/np.asarray(size, float)[:, None])); return V.reshape(-1, 3), N.reshape(-1, 3), (f[None]+(np.arange(k)*len(v))[:, None, None]).reshape(-1, 3)
def worn(rs, bev=.10):
    """A unit block with rounded, slightly uneven edges."""
    g = np.array([-.5, -.5+bev*.35, -.5+bev, .5-bev, .5-bev*.35, .5]); out = []
    for ax in range(3):
        for sg in (-1, 1):
            a, b = np.meshgrid(g, g, indexing="ij"); p = np.zeros(a.shape+(3,)); p[..., (ax+1) % 3] = a*sg; p[..., (ax+2) % 3] = b; p[..., ax] = .5*sg; q = np.clip(p, -.5+bev, .5-bev); d = unit(p-q); out.append(grid(q+d*bev, d))
    v, n, f = join(*out); w = np.sin(v@rs.normal(0, 5, (3, 4))+rs.rand(4)*6).sum(1)*.012; return v+n*w[:, None], n, f
def rock(rs, n=9, m=14):
    a = np.linspace(0, 2*pi, m+1); e = np.linspace(-pi/2, pi/2, n); d = np.stack([np.cos(e)[:, None]*np.cos(a), np.cos(e)[:, None]*np.sin(a), np.sin(e)[:, None]+0*a], -1); K = rs.normal(0, 2.6, (3, 7)); r = .5*(1+.16*np.sin(d@K+rs.rand(7)*6).sum(-1)/2); return grid(d*r[..., None], d)
def row(rs, x0, x1, lo, hi):
    """Random stone lengths that fill x0..x1: centres and lengths."""
    L = []; t = 0
    while t < x1-x0: L.append(rs.uniform(lo, hi)); t += L[-1]
    L = np.array(L)*(x1-x0)/t; return x0+np.cumsum(L)-L/2, L
def stairs(rs, add, mat, P, n, y0, z0, w, rise, run, depth, loose=1.):
    """Steps of separate, slightly displaced stones. y0: front of the lowest step; it climbs towards -y."""
    T, S, A = [], [], []
    for k in range(n):
        c, L = row(rs, -w, w, .55, 1.5); m = len(c); T.append(np.stack([c, y0-run*k-depth/2+loose*rs.uniform(-.028, .028, m), z0+rise*(k+.5)+loose*rs.uniform(-.020, .014, m)], 1)); S.append(np.stack([L-.012, np.full(m, depth), np.full(m, rise+.012)], 1)); A.append(loose*np.stack([rs.normal(0, .012, m), rs.normal(0, .010, m), rs.normal(0, .014, m)], 1))
    add(mat, many(P, np.concatenate(T), np.concatenate(S), euler(np.concatenate(A))))
    for k in range(n): add(mat, box((0, y0-run*k-depth/2-.06, z0+rise*(k+.5)-.03), (2*w-.04, depth-.06, rise)))      # solid behind the stones
def coping(rs, hx, hy, z, skip=None, sides=range(4), loose=1.):
    """Loose edge stones around the top of a terrace."""
    T, S, A = [], [], []
    for side in sides:
        h, o = ((hx, hy), (hy, hx))[side % 2]; c, L = row(rs, -h, h, .45, 1.15); m = len(c); keep = rs.rand(m) > .09*(loose > .5); d = rs.uniform(.42, .72, m); u = np.full(m, float(o))-d/2+loose*rs.normal(.02, .035, m)+.02*(1-loose); q = np.stack([c, u, z-.10+loose*rs.uniform(-.05, .055, m)], 1); th = side*pi/2; Rz = rotm(UP, th); q = q@Rz.T
        if skip is not None: keep &= ~skip(q)
        T.append(q[keep]); S.append(np.stack([L-.02, d, rs.uniform(.20, .34, m)], 1)[keep]); A.append((loose*rs.normal(0, .028, (m, 3))+[0, 0, th])[keep])
    return np.concatenate(T), np.concatenate(S), euler(np.concatenate(A))
def tufts(rs, C, blades=9, h=(.16, .46), w=.022):
    """Grass: each blade is one thin leaning triangle."""
    n = len(C); a = rs.rand((n*blades))*2*pi; l = rs.uniform(*h, n*blades); lean = rs.uniform(.05, .55, n*blades); b = np.repeat(C, blades, 0)+np.stack([rs.normal(0, .05, n*blades), rs.normal(0, .05, n*blades), 0*a], 1); tip = b+np.stack([np.cos(a)*lean*l, np.sin(a)*lean*l, l], 1); s = np.stack([-np.sin(a), np.cos(a), 0*a], 1)*w/2; V = np.stack([b-s, b+s, tip], 1); N = unit(np.stack([np.cos(a), np.sin(a), 0*a+.8], 1)); return V.reshape(-1, 3), np.repeat(N, 3, 0), np.arange(3*n*blades).reshape(-1, 3)
def leaves(rs, C, R, per, size):
    """Foliage: small random leaves in the outer shells of ellipsoids (centres n x 3, radii n x 3)."""
    n = len(C)*per; i = np.repeat(np.arange(len(C)), per); d = unit(rs.normal(size=(n, 3))); d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2], d[:, 2]); p = C[i]+d*R[i]*rs.uniform(.62, 1.10, n)[:, None]; u = unit(rs.normal(size=(n, 3))); v = unit(np.cross(u, rs.normal(size=(n, 3)))); s = rs.uniform(*size, n)[:, None]; V = np.stack([p-u*s*.5, p+v*s*.30, p+u*s*.62, p-v*s*.30], 1); N = unit(d+[0, 0, .5]); f = np.arange(n)[:, None]*4; return V.reshape(-1, 3), np.repeat(N, 4, 0), np.concatenate([f+[0, 1, 2], f+[0, 2, 3]])
def tree(rs, x, y, h, w):
    """Broadleaf tree of the low forest: a dense, uneven crown that starts not far above the ground."""
    c = np.array([x, y, 0.]); k = int(20+w*3); d = unit(rs.normal(size=(k, 3))); q = rs.rand(k)**.45; C = c+[0, 0, h*.60]+d*q[:, None]*np.array([w*.82, w*.82, h*.30]); C[:, 2] += rs.normal(0, .05*h, k); R = np.stack([rs.uniform(.22, .40, k)*w, rs.uniform(.22, .40, k)*w, rs.uniform(.16, .27, k)*w], 1); L = leaves(rs, C, R, 520, (.16, .30)); fork = c+[0, 0, h*.28]; return L, join(rod(c, fork, .17*h/9, 8), *[rod(fork, p, .06*h/9, 6) for p in C[:5]])
def palm(rs, x, y, h):
    """Sabal yapa, the thatch palm of Yucatan: a bare trunk and a round head of folded fans."""
    b = rs.normal(0, .030, 2)*h; q = [np.array([x+b[0]*t*t, y+b[1]*t*t, h*t]) for t in np.linspace(0, 1, 6)]; T = join(*[rod(q[i], q[i+1], .15-.010*i, 10) for i in range(5)]); top = q[-1]; V, N = [], []
    for j in range(40):
        a = rs.rand()*2*pi; e = rs.uniform(-.75, 1.35)*(1 if j % 3 else .7); d = np.array([math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)]); L = rs.uniform(1.05, 1.70); c = top+d*L-UP*.09*L*L; side = unit(np.cross(d, UP+rs.normal(0, .25, 3))); nrm = np.cross(side, d); rr = rs.uniform(.82, 1.12); V.append([top-side*.020, top+side*.020, c]); N.append(nrm)
        for g in np.linspace(-1.95, 1.95, 19):
            u = d*math.cos(g)+side*math.sin(g); l = rr*(1-.10*abs(g))*rs.uniform(.9, 1.06); p = unit(np.cross(nrm, u))*.045; tip = c+u*l-UP*.22*l*l; V.append([c+u*l*.45-p, c+u*l*.45+p, tip]); N.append(nrm); V.append([c-p*.2, c+u*l*.45+p, c+u*l*.45-p]); N.append(nrm)
    V = np.array(V); N = np.repeat(np.array(N), 3, 0); return (V.reshape(-1, 3), N, np.arange(len(V)*3).reshape(-1, 3)), T
def canopy(seed, r, h, n=26000, leafy=0):
    """Forest edge all round the horizon: crowns made of clumps made of leaves."""
    rs = np.random.RandomState(seed); da = 2*pi/n; z = np.zeros(n)
    def bumps(c, base, w, k):      # union of round tops: angle, height of centre, radius (m)
        for q, b, s, m in zip(c, base, w, k): j = int(s/r/da)+1; i = np.arange(int(q/da)-j, int(q/da)+j+1); d = (i*da-q)*r/s; i = i % n; z[i] = np.maximum(z[i], b+s*m*np.sqrt(np.clip(1-d*d, 0, 1)))
    C = 2*pi*r; lo = np.zeros(n); t = np.arange(n)*da
    for k in range(3, 60): lo += np.sin(k*t+rs.rand()*6.3)*rs.normal(0, 1)/k**.6
    z[:] = h*(.74+.07*lo/lo.std())                                                                          # the forest as a whole rises and falls
    m = int(C/3.2); q = rs.rand(m)*2*pi; w = rs.uniform(1.6, 4.6, m); b0 = z[(q/da).astype(int) % n]; bumps(q, b0+rs.uniform(-.10, .16, m)*h-w*.35, w, np.full(m, .55)); m2 = int(C/46); q = rs.rand(m2)*2*pi; w2 = rs.uniform(2.2, 4.2, m2); bumps(q, h*rs.uniform(.92, 1.22, m2)-w2*.6, w2, np.full(m2, .62))      # crowns, and a few taller ones
    for dens, a_, b_ in ((1.6, .6, 1.5), (4.0, .28, .70), (9.0, .12, .30)):
        k = int(C*dens); a = rs.rand(k)*2*pi; s = rs.uniform(a_, b_, k); bumps(a, z[(a/da).astype(int) % n]-s*rs.uniform(.05, .85, k), s, np.ones(k))
    a = np.arange(n+1)*da; z = np.r_[z, z[0]]; ca, sa = np.cos(a), np.sin(a); P = np.stack([np.stack([r*ca, r*sa, np.full(n+1, -3.)], -1), np.stack([r*ca, r*sa, np.maximum(z*.55, h*.4)], -1), np.stack([(r+2)*ca, (r+2)*sa, z], -1)]); N = np.stack([np.stack([-ca, -sa, 0*a+k], -1) for k in (.1, .35, .9)]); out = [grid(P, unit(N))]
    if leafy: k = int(C*leafy); a = rs.rand(k)*2*pi; b = z[(a/da).astype(int)]; out.append(leaves(rs, np.stack([(r-.5)*np.cos(a), (r-.5)*np.sin(a), b-.12], 1), np.full((k, 3), .46), 3, (.14, .32)))
    return join(*out)
def figure(h, face, point=None):
    """A person in a long cloak, head tilted back to the sky. face: heading (radians); point: direction in which the left arm is raised, otherwise the right hand holds a staff."""
    Rz = rotm(UP, face); mir = np.array([-1 if point is not None else 1, 1, 1.])
    a = np.linspace(0, 2*pi, 29); R = []; K = [(.30, .235, .180, 0), (.45, .232, .178, 0), (.75, .212, .160, 0), (.98, .196, .142, -.005), (1.14, .200, .138, -.012), (1.27, .212, .130, -.020), (1.345, .205, .112, -.026), (1.395, .150, .088, -.028), (1.425, .080, .066, -.026), (1.47, .054, .056, -.022), (1.52, .052, .056, -.020)]
    fold = lambda z: 1+.045*np.sin(9*a+z*2.0)*np.clip((1.15-z)/.8, 0, 1)
    P = np.stack([np.stack([x*fold(z)*np.cos(a), y*fold(z)*np.sin(a)+o, 0*a+z], -1) for z, x, y, o in K]); tu, tv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = unit(np.cross(tu, tv)); out = [grid(P, N)]; e = np.linspace(-pi/2, pi/2, 14); D = np.stack([np.cos(e)[:, None]*np.cos(a), np.cos(e)[:, None]*np.sin(a), np.sin(e)[:, None]+0*a], -1); tilt = rotm((1, 0, 0), .42)      # face up
    ball = lambda c, s, T=np.eye(3): out.append(grid((D*np.asarray(s))@T.T+np.asarray(c), unit(D/np.asarray(s))@T.T)); ball((0, -.035, 1.60), (.074, .094, .114), tilt); ball((0, -.115, 1.615), (.050, .050, .062), tilt)      # head, hair gathered behind
    for i, w in enumerate((-.055, -.02, .02, .055)): out.append(rod((w*.6, -.115, 1.67), (w*3.2, -.34-.03*(i % 2), 1.86+.05*(1-abs(w)*14)), .013, 6))      # feathers
    for s in (-1, 1): out.append(rod((s*.085, 0, .04), (s*.085, -.005, .36), .047, 10)); ball((s*.09, .045, .035), (.045, .125, .038))
    sh = np.array([.195, -.02, 1.335]); q = None if point is None else mir*(Rz.T@unit(np.array(point, float))); el, hd = ((.33, .09, 1.12), (.40, .30, 1.20)) if q is None else (sh+q*.28-UP*.02, sh+q*.56); out += [rod(sh, el, .046, 10), rod(el, hd, .036, 10)]; ball(sh, (.062, .062, .062)); ball(el, (.045, .045, .045)); ball(hd, (.036, .042, .040)); sl = sh*[-1, 1, 1]; e2, h2 = np.array([-.265, .015, 1.08]), np.array([-.215, .13, .86]); out += [rod(sl, e2, .046, 10), rod(e2, h2, .036, 10)]; ball(sl, (.062, .062, .062)); ball(e2, (.045, .045, .045)); ball(h2, (.034, .036, .044))
    if point is None: out.append(rod((.40, .30, 0), (.40, .30, 1.98), .016, 8)); ball((.40, .30, 2.0), (.034, .034, .05))
    v, n, f = join(*out); f = f if point is None else f[:, ::-1]; return (v*mir*h/1.70)@Rz.T, (n*mir)@Rz.T, f
def observatory(then):
    """then: whole, swept and in use. Otherwise: broken, overgrown and empty."""
    loose = .22 if then else 1.; M = Mesh(); rs = np.random.RandomState(8); st = "stone"; add = lambda m, g: M.add("site", m, g); near = lambda q: (np.abs(q[:, 0]+6.5) < 2.2) & (np.abs(q[:, 1]-26) < 4.5); B = [worn(rs, .05 if then else .10) for _ in range(5)]
    def scatter(m, T, S, R): k = rs.randint(0, len(B), len(T)); [add(m, many(B[i], T[k == i], S[k == i], R[k == i])) for i in range(len(B)) if (k == i).any()]
    front = lambda q: (np.abs(q[:, 0]) < 7.9) & (q[:, 1] > 26)
    for k in range(5): q = 1-.028*k; add(st, box((0, 0, .6+1.2*k), (52*q, 64*q, 1.2))); scatter(st, *coping(rs, 26*q, 32*q, 1.2*(k+1), skip=lambda p: front(p) | near(p), sides=range(4) if k == 4 else (0,), loose=loose))      # great stepped platform
    stairs(rs, add, "stair", B[0], 18, 38.4, 0, 6.5, .33, .33, .80, loose)                                       # stair towards the viewer, between sloping balustrades
    for s in (-1, 1):
        y = np.array([38.95, 38.95, 32.35, 28.0, 28.0]); z = np.array([-.2, .42, 6.32, 6.32, -.2]); x0, x1 = s*7.15-.60, s*7.15+.60
        for i in range(4): p = np.array([[[x0, y[i], z[i]], [x0, y[i+1], z[i+1]]], [[x1, y[i], z[i]], [x1, y[i+1], z[i+1]]]]); add(st, grid(p, np.broadcast_to(unit(np.array([0, z[i+1]-z[i], y[i]-y[i+1]])), p.shape)))
        for x, sg in ((x0, -1), (x1, 1)): V = np.stack([np.full(5, x), y, z], 1); add(st, (V, np.tile([sg, 0, 0.], (5, 1)), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])))
    add(st, box((0, 0, 6.6), (24, 26, 1.2))); add(st, box((0, 0, 7.6), (22.6, 24.4, .9))); mid = lambda q: (np.abs(q[:, 0]) < 3.6) & (q[:, 1] > 10); scatter(st, *coping(rs, 12, 13, 7.2, skip=mid, loose=loose)); scatter(st, *coping(rs, 11.3, 12.2, 8.05, skip=lambda q: mid(q) | ((q[:, 0] < -8) & (q[:, 1] > 9.5)), loose=loose)); stairs(rs, add, "stair2", B[1], 8, 15.75, 6.02, 3.25, .24, .34, .70, loose)
    z = 8.05; prof = [(5.75, z), (5.75, z+.35), (5.45, z+.4), (5.45, z+3.3), (5.95, z+3.45), (6.05, z+3.75), (5.75, z+3.9), (5.75, z+4.15), (6.05, z+4.3), (5.95, z+4.6), (5.5, z+4.7), (5.35, z+7.1), (5.7, z+7.2), (5.7, z+7.5), (5.2, z+7.6), (3.0, z+7.6)]; add("tower", lathe(prof, 240))
    if then:      # turret with its cornice and flat roof
        add("tower", lathe([(2.75, z+7.55), (2.75, z+9.95), (2.98, z+10.08), (3.04, z+10.36), (2.80, z+10.50), (2.75, z+10.55), (2.72, z+11.35), (2.96, z+11.46), (2.96, z+11.74), (2.60, z+11.80), (.01, z+11.86)], 160)); [add("tower", box((sx*.37, 2.76, z+9.0), (.24, .26, .80))) for sx in (-1, 1)]; add("tower", box((0, 2.78, z+9.46), (1.0, .28, .22)))
    else:
        n = 46; e = np.linspace(0, 2*pi, n+1)+np.r_[0, rs.uniform(-.03, .03, n-1), 0]; c = (e[1:]+e[:-1])/2; top = 3.4-1.9*np.clip(np.cos(c-1.9), -.2, 1)-.5*np.abs(np.sin(3.1*c+.4)); top = np.maximum(np.round((top-.42*rs.rand(n))/.30)*.30+rs.uniform(-.03, .03, n), .3); r = 2.75; a = np.repeat(e, 2)[1:-1]; tp = np.repeat(top, 2)      # turret, broken along its courses
        a = np.r_[a, a[0]+2*pi]; tp = np.r_[tp, tp[0]]
        for rr, sg in ((r, 1), (r-.8, -1)): P = np.stack([np.stack([rr*np.cos(a), rr*np.sin(a), 0*a+z+7.6], -1), np.stack([rr*np.cos(a), rr*np.sin(a), z+7.6+tp], -1)]); N = np.stack([np.stack([np.cos(a), np.sin(a), 0*a], -1)]*2)*sg; add("tower", grid(P, N))
        P = np.stack([np.stack([r*np.cos(a), r*np.sin(a), z+7.6+tp], -1), np.stack([(r-.8)*np.cos(a), (r-.8)*np.sin(a), z+7.6+tp], -1)]); add("tower", grid(P, np.broadcast_to([0, 0, 1.], P.shape)))
        k = 26; t = rs.rand(k)*2*pi; q = rs.uniform(3.1, 5.2, k); scatter("tower", np.stack([q*np.cos(t), q*np.sin(t), np.full(k, z+7.72)], 1), rs.uniform(.22, .55, (k, 3)), euler(rs.normal(0, .5, (k, 3))+[0, 0, 1]))      # fallen blocks on its roof
    for t in (90, 0, 180, 270): A = rotm(UP, (t-90)*D2R); add("glow" if t == 90 else "dark", xf(box((0, 5.42, z+1.35), (1.25, .30, 2.3)), A)); [add("tower", xf(box((sx*.80, 5.60, z+1.35), (.34, .34, 2.5)), A)) for sx in (-1, 1)]; add("tower", xf(box((0, 5.62, z+2.62), (1.9, .34, .28)), A))
    add("glow", box((0, 2.70, z+9.0), (.50, .3, .70)) if then else xf(box((0, 2.70, z+9.0), (.50, .3, .62)), rotm(UP, -.12)))
    for x, y, h, face, point in () if not then else ((-8.7, 11.2, 1.68, pi+.35, (.66, -.30, .70)), (-9.85, 10.8, 1.62, pi+.15, None)): v, m, f = figure(h, face, point); M.add("people", "robe", (v+[x, y, z], m, f))
    for sx in (-1, 1) if then else (): v, m, f = lathe([(.0, 0), (.34, 0), (.30, .5), (.46, .82), (.42, .86), (.0, .80)], 48); add("tower", (v+[sx*4.6, 12.2, 8.05], m, f))      # fire bowls
    add("ground", grid(np.stack([np.stack([np.array([-1, 1.])*900, np.full(2, s*900.), np.zeros(2)], -1) for s in (-1, 1)]), np.broadcast_to([0, 0, 1.], (2, 2, 3))))
    if then: return M
    # rubble along the foot of the walls and on the ledges, grass where soil has gathered
    P = [rock(rs) for _ in range(6)]; k = 620; s = rs.choice(4, k, p=(.7, .12, .06, .12)); u = rs.uniform(-1, 1, k); o = np.abs(rs.normal(0, 1.3, k)); S = .10+.36*rs.rand(k)**3; X = np.where(s % 2 == 0, u*28, np.where(s == 1, 26+o, -26-o)); Y = np.where(s % 2 == 0, np.where(s == 0, 32+o, -32-o), u*34); T = np.stack([X, Y, S*.22], 1); led = rs.rand(k) < .38; lv = rs.randint(1, 6, k); q = 1-.028*(lv-1); T[led] = np.stack([np.where(s % 2 == 0, u*26*q, np.sign(X)*(26*q-rs.uniform(.15, .6, k))), np.where(s % 2 == 0, np.sign(Y)*(32*q-rs.uniform(.15, .75, k)), u*32*q), 1.2*lv+S*.18], 1)[led]; keep = ~(front(T) | near(T)); T, S = T[keep], S[keep]; w = rs.randint(0, 6, len(T)); [add(st, many(P[i], T[w == i], (S[:, None]*rs.uniform(.7, 1.2, (len(T), 3)))[w == i], euler(rs.rand(len(T))[:, None]*[[.4, .4, 6.]])[w == i])) for i in range(6)]
    def ledge(k): lv = rs.randint(1, 6, k); q = 1-.028*(lv-1); s = np.where(lv == 5, rs.randint(0, 4, k), 0); u = rs.uniform(-1, 1, k); d = rs.uniform(.05, .85, k)**1.4; X = np.where(s % 2 == 0, u*26*q, np.where(s == 1, 1, -1)*(26*q-d)); Y = np.where(s % 2 == 0, np.where(s == 0, 1, -1)*(32*q-d), u*32*q); T = np.stack([X, Y, 1.2*lv-.01], 1); return T[~(front(T) | near(T))]
    cl = lambda T: T[np.sin(T[:, 0]*.9+2*np.sin(T[:, 1]*.35))+np.sin(T[:, 1]*.7+T[:, 2]) > .35]      # in patches
    k = 30000; G = np.stack([rs.uniform(-1, 1, k)*(22+34*rs.rand(k))-4, 39.5+49*rs.rand(k)**.85, np.zeros(k)], 1); G = G[np.sin(G[:, 0]*.31+1.3*np.sin(G[:, 1]*.23))+np.sin(G[:, 1]*.37+.9)+rs.normal(0, .8, k) > -.6]      # the lawn, denser in patches
    add("turf", tufts(rs, cl(ledge(5200)))); add("lawn", tufts(rs, G, 7, (.06, .24), .022)); top = np.stack([rs.uniform(-23, 23, 1500), rs.uniform(-28, 28, 1500), np.full(1500, 5.99)], 1); top = top[(np.abs(top[:, 0]) > 12.2) | (np.abs(top[:, 1]) > 13.2)]; add("turf", tufts(rs, cl(top[~near(top)]), 8, (.10, .30), .02))
    C = ledge(26); C = np.repeat(C, 3, 0)+rs.normal(0, .22, (len(C)*3, 3))*[1, 1, .5]+[0, 0, .28]; add("bush", leaves(rs, C, rs.uniform(.22, .50, (len(C), 3)), 260, (.06, .13)))
    return M
def forest(M):
    rs = np.random.RandomState(21)
    for x, y, h, w in ((-52, -24, 11, 5.2), (-66, -44, 13, 6.0), (-74, -8, 10, 5.4), (-44, -62, 12, 5.6), (-88, 22, 12, 6.0), (-61, 48, 9, 4.6), (-98, -58, 14, 6.6), (58, -30, 12, 5.8), (71, 6, 11, 5.2), (52, -66, 13, 6.2), (84, -48, 14, 6.4), (64, 42, 10, 5.0), (12, -74, 13, 6.2), (-16, -82, 12, 5.6), (96, 28, 13, 6.2), (-80, 84, 11, 5.4), (76, 88, 12, 5.8), (-36, 124, 12, 5.8), (30, 128, 13, 6.0)): L, T = tree(rs, x, y, h, w); M.add("w1", "t1", L); M.add("w1", "t1", T)
    for x, y, h in ((-47, -9, 10.5), (-50.5, -12.5, 8.6), (-83, -30, 13), (-70, 27, 11.5), (-57, -54, 12.5), (46, -18, 11), (49, -13.5, 9.2), (77, -25, 12.6), (60, 23, 10.8), (31, -70, 12.4), (-4, -77, 13.2), (89, 57, 12), (-93, 60, 12.6), (6, 122, 12.5), (-60, 110, 11)): L, T = palm(rs, x, y, h); M.add("w1", "t1", L); M.add("w1", "t1", T)
    M.add("w1", "t1", canopy(3, 165, 11.5, leafy=12)); M.add("w2", "t2", canopy(4, 330, 18.5)); M.add("w3", "t3", canopy(5, 760, 32.0)); return M
def mats(then):
    a = .30 if then else 1.; st = lambda c, p0, ax=0: dict(fl.mat(c, 0, .9, 0, a, kind=6, p0=p0), axes=ax); C = (.58, .53, .45)
    return {"stone": st(C, .34), "tower": st((.56, .51, .425), .30), "stair": st(C, .33, 1), "stair2": st(C, .24, 1), "ground": st((.200, .182, .150), .5, 2) if then else fl.mat((.050, .060, .032), 0, .95, .05, .8), "dark": fl.mat((.012, .011, .010), 0, .9), "glow": fl.mat((1., .42, .12), 0, .9, emis=.30) if then else fl.mat((.010, .010, .010), 0, .9), "robe": fl.mat((.115, .095, .078), 0, .95),
            "turf": fl.mat((.080, .095, .045), 0, .9), "lawn": fl.mat((.058, .070, .036), 0, .95), "bush": fl.mat((.055, .075, .035), 0, .85), "t1": fl.mat((.024, .032, .018), 0, .9), "t2": fl.mat((.030, .036, .030), 0, .95), "t3": fl.mat((.048, .055, .060), 0, .95)}
_M = {}
def model(then):
    if then not in _M: _M.clear(); M = forest(observatory(then)); q = mats(then); n = list(q); _M[then] = m = fl.Model(M.objs(n), [q[k] for k in n]); m.glow = m.mats[n.index("glow")]
    return _M[then]
