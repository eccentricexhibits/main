"""Act One: the sky from the ground, the Moon and the Sun, the flight to Andromeda, orbit, Nancy Grace Roman, the title."""
from craft import *
from typo import Type
UP = np.array([0, 0, 1.0])
_T = {}
def cap():
    if "cap" not in _T:
        S = {"title": ("FIRST LIGHT", "jost", 200, 420, .34), "sub": ("The story of Hubble and Webb", "cormi", 400, 200, .03), "m31": ("Andromeda Galaxy", "corm", 500, 170, .02), "m31b": ("2.5 million light-years away", "jost", 300, 110, .06), "ngr": ("Nancy Grace Roman", "corm", 500, 170, .02), "ngrb": ("NASA\u2019s first Chief of Astronomy", "jost", 300, 110, .06)}
        _T["cap"] = Type("type1", S)
    return _T["cap"]
def caption(ty, fr, cam, look, up, k, k2, a, x=0, y=0, s=1.0, rgb=(1, 1, 1), align="c", **q):
    """Two-line caption; sized for each screen so it reads at the same comfortable width."""
    f = fr.fmt; z = {"wide": .86, "imax": 1.0, "dome": 1.55}[f.name]*s; ty.on(cam); h = ty.show(fr, look, up, k, x, y, 2.5*z, a, rgb, align, **q); ty.show(fr, look, up, k2, size=1.35*z, a=a*.82, rgb=rgb, align=align, under=h, dy=-2.35*z)
def lab():
    """Captions for acts two and three: a title line and a small line under it."""
    if "lab" not in _T:
        C_ = lambda t: (t, "corm", 500, 170, .02); J = lambda t: (t, "jost", 300, 110, .06)
        _T["lab"] = Type("type6", {"dis": C_("Shuttle Discovery"), "dis2": J("Kennedy Space Center, Florida \u00b7 24 April 1990"), "hub": C_("Hubble Space Telescope"), "hub2": J("618 kilometres above Earth"), "err": J("Shape error exaggerated"), "end": C_("Shuttle Endeavour"), "end2": J("December 1993"), "m1": C_("Galaxy M100"), "m1a": J("Hubble, before the repair \u00b7 1993"), "m1b": J("Hubble, with a later camera \u00b7 2009"), "jup": C_("Jupiter"), "jup2": J("July 1994 \u00b7 reconstruction"), "pil": C_("Pillars of Creation"), "pil2": J("Hubble \u00b7 visible light"), "pil3": J("Webb \u00b7 infrared light"), "hol": C_("Supermassive black hole"), "hol2": J("Computer simulation"), "udf": C_("Hubble Ultra Deep Field"), "udf2": J("About 10,000 galaxies in one small patch of sky")})
    return _T["lab"]
def label(fr, cam, look, up, k, k2, a, **q):
    if a > .003: caption(lab(), fr, cam, look, up, k, k2, a, **q)
LOW = {"wide": -13.4, "imax": -18.2, "dome": -26.}      # the usual height of a caption below the centre of the picture, degrees
def rig(f, look, up=UP, **k):
    """Camera plus the direction its picture is centred on, in every format."""
    d = {a: b for a, b in k.items() if not isinstance(b, dict)}; d.update({a: b.get(f.name, b.get("flat")) for a, b in k.items() if isinstance(b, dict)}); return camera(f, look, up=up, **{a: b for a, b in d.items() if b is not None})
def glare(fr, cam, d, power=1.0, size=1.0, tint=(1, .93, .82), rays=1.0, disc=0.0):
    """The Sun (or any brilliant point): wide halo, starburst and hot core."""
    if power <= 1e-4: return
    f = fr.fmt; d = norm(d); r = norm(np.cross(d, [.12, .34, .93])); u = np.cross(r, d); q = np.zeros(3, fl.SPR); R = [((0, 0, .5, .5), 34, .30), ((.5, 0, 1, .5), 17, .85*rays), ((0, 0, .5, .5), 7, 1.6)]
    for i, (uv, s, k) in enumerate(R): h = math.tan(math.radians(s*size)/1.0) if s*size < 60 else 2; q[i]["c"] = d; q[i]["ex"] = r*h; q[i]["ey"] = u*h; q[i]["uv"] = uv; q[i]["rgb"] = np.array(tint)*k*power
    fr.sprites(cam, q, fl.tex("fx")); 
    if disc > 0: p = (math.pi/2)/(f.W/2) if f.dome else 1/cam.f; fr.points(cam, (d*1.0)[None].astype(np.float32), (np.array([[6., 5.6, 5.]])*power).astype(np.float32), np.array([max(disc*D2R/p, 1.2)]))
# ---------------------------------------------------------------- the ground: El Caracol, Chichen Itza, about a thousand years old
def local(lst, lat): u = radec(lst, lat); n = norm(UP-(UP@u)*u); return np.stack([np.cross(n, u), n, u], 1)      # columns east, north, up
def lathe_at(c, prof, seg=24): return xf(lathe(prof, seg), np.eye(3), c)
def sphere(c, r, seg=20): return lathe_at(c, [(max(r*math.sin(t), 1e-4), -r*math.cos(t)) for t in np.linspace(0, math.pi, 12)], seg)
FIRES = np.array([(-4.6, 12.2, 9.02), (4.6, 12.2, 9.02), (0, 6.3, 9.9)])      # two fire bowls, and the light in the doorway
def caracol():
    import craft; M = Mesh(); rs = np.random.RandomState(8); st = "stone"; add = lambda m, g: M.add("site", m, g)
    def slab(c, s, chip=0.0): add(st, box(c, s))
    for k in range(5): q = 1-.028*k; slab((0, 0, .6+1.2*k), (52*q, 64*q, 1.2))                       # great stepped platform
    for k in range(18): slab((0, 32.4-.33*k+5.6, .165+.33*k), (13, .8, .33))                              # stair towards the viewer
    for s in (-1, 1): slab((s*7.1, 34.2, 2.9), (1.1, 7.4, 1.0)); 
    slab((0, 0, 6.6), (24, 26, 1.2)); slab((0, 0, 7.6), (22.6, 24.4, .9))
    for k in range(8): slab((0, 13.2-.34*k+2.2, 6.15+.24*k), (6.5, .7, .26))
    z = 8.05; prof = [(5.75, z), (5.75, z+.35), (5.45, z+.4), (5.45, z+3.3), (5.95, z+3.45), (6.05, z+3.75), (5.75, z+3.9), (5.75, z+4.15), (6.05, z+4.3), (5.95, z+4.6), (5.5, z+4.7), (5.35, z+7.1), (5.7, z+7.2), (5.7, z+7.5), (5.2, z+7.6), (3.0, z+7.6)]; add(st, lathe(prof, 96))
    n = 72; a = np.linspace(0, 2*math.pi, n+1); top = 3.4-1.9*np.clip(np.cos(a-1.9), -.2, 1)-.5*np.abs(np.sin(3.1*a+.4))-.35*rs.rand(n+1); top[-1] = top[0]; r = 2.75     # broken turret
    for rr, sg in ((r, 1), (r-.8, -1)): P = np.stack([np.stack([rr*np.cos(a), rr*np.sin(a), 0*a+z+7.6], -1), np.stack([rr*np.cos(a), rr*np.sin(a), z+7.6+top], -1)]); N = np.stack([np.stack([np.cos(a), np.sin(a), 0*a], -1)]*2)*sg; add(st, grid(P, N))
    P = np.stack([np.stack([r*np.cos(a), r*np.sin(a), z+7.6+top], -1), np.stack([(r-.8)*np.cos(a), (r-.8)*np.sin(a), z+7.6+top], -1)]); add(st, grid(P, np.broadcast_to([0, 0, 1.], P.shape)))
    for t in (90, 0, 180, 270): A = rotm(UP, (t-90)*D2R); add("glow" if t == 90 else "dark", xf(box((0, 5.42, z+1.35), (1.25, .30, 2.3)), A)); [add(st, xf(box((sx*.80, 5.60, z+1.35), (.34, .34, 2.5)), A)) for sx in (-1, 1)]; add(st, xf(box((0, 5.62, z+2.62), (1.9, .34, .28)), A))
    add("glow", xf(box((0, 2.70, z+9.0), (.50, .3, .62)), rotm(UP, -.12)))
    for x, y, h in ((-8.7, 11.3, 1.68), (-9.7, 10.9, 1.60)): add("robe", xf(lathe([(.30, 0), (.27, .25), (.215, .75), (.225, 1.05), (.215, 1.30), (.13, 1.43), (.062, 1.47), (.062, 1.53)], 20), np.eye(3)*h/1.68, (x, y, z))); add("robe", sphere((x, y, z+1.625*h/1.68), .112*h/1.68))
    for sx in (-1, 1): add(st, lathe_at((sx*4.6, 12.2, 8.05), [(.0, 0), (.34, 0), (.30, .5), (.46, .82), (.42, .86), (.0, .80)]))      # fire bowls
    add("grass", grid(np.stack([np.stack([np.array([-1, 1.])*900, np.full(2, s*900.), np.zeros(2)], -1) for s in (-1, 1)]), np.broadcast_to([0, 0, 1.], (2, 2, 3))))
    return M
def ridge(seed, r, h, n=6000):
    """Forest edge: rounded crowns of uneven height all round the horizon."""
    rs = np.random.RandomState(seed); a = np.linspace(0, 2*math.pi, n); z = np.zeros(n)
    for w, amp, m in ((9., 1.0, 260), (5., .85, 520), (2.2, .8, 1500)):
        c = rs.rand(int(m*r/160))*2*math.pi; hh = h*amp*(.55+.45*rs.rand(len(c))**1.5); ww = w/r*(.7+.8*rs.rand(len(c)))
        for q, k, s in zip(c, hh, ww): i0 = int((q-s)/(2*math.pi)*n); i = np.arange(i0, i0+int(2*s/(2*math.pi)*n)+2) % n; d = np.angle(np.exp(1j*(a[i]-q)))/s; z[i] = np.maximum(z[i], k*np.sqrt(np.clip(1-d*d, 0, 1)))
    z += h*.035*rs.randn(n)*(z > 0); z[-1] = z[0]; P = np.stack([np.stack([r*np.cos(a), r*np.sin(a), np.full(n, -3.)], -1), np.stack([r*np.cos(a), r*np.sin(a), np.maximum(z, 0)+h*.42], -1)]); N = np.stack([np.stack([-np.cos(a), -np.sin(a), 0*a+.35], -1)]*2); N /= np.linalg.norm(N, axis=-1, keepdims=True); return grid(P, N)
class Site:
    def __init__(s):
        mt = {"stone": fl.mat((.46, .42, .355), 0, .9, 0, 1., kind=6, p0=.40), "dark": fl.mat((.012, .011, .010), 0, .9), "glow": fl.mat((1., .42, .12), 0, .9, emis=.55), "robe": fl.mat((.09, .075, .06), 0, .95), "grass": fl.mat((.055, .065, .035), 0, .95, .05, .8), "t1": fl.mat((.020, .026, .016), 0, .95, .06, .5), "t2": fl.mat((.030, .036, .030), 0, .95), "t3": fl.mat((.048, .055, .060), 0, .95)}; M = caracol(); M.add("w1", "t1", ridge(3, 165, 9.5)); M.add("w2", "t2", ridge(4, 330, 13)); M.add("w3", "t3", ridge(5, 760, 20)); n = list(mt); s.M = fl.Model(M.objs(n), [mt[k] for k in n])
        s.names = s.M.names
def site():
    if "site" not in _T: _T["site"] = Site()
    return _T["site"]
SKYTINT = (.92, .98, 1.12); LAT = 20.68
def hglow():
    """Night air near the horizon: faint blue-green airglow and a breath of warm haze, as a function of height."""
    if "hg" not in _T:
        h = 90-(np.arange(1024)+.5)/1024*180; e = np.maximum(h, 0); az = np.arange(256)/256*2*math.pi; g = (np.exp(-e/9.)[:, None]*np.array([.30, .42, .50])+np.exp(-e/28.)[:, None]*np.array([.10, .20, .26])+np.exp(-e/3.2)[:, None]*np.array([.50, .34, .20]))*(h > -3)[:, None]; t = g[:, None]*(1+.22*np.cos(az-1.2)+.10*np.cos(2*az+.6))[None, :, None]; fl.make_tex("hglow", cv2_resize(t, 2048, 1024), 1, wrap=True, force=True); _T["hg"] = fl.tex("hglow")
    return _T["hg"]
def cv2_resize(t, w, h): import cv2; return cv2.resize(t.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
def in_frame(cam, Q):
    """Same camera with its axes written in another frame's coordinates (Q: columns of that frame)."""
    c = fl.Cam(); C_ = __import__("ctypes"); C_.pointer(c)[0] = cam
    for k in ("right", "up", "fwd"): getattr(c, k)[:] = Q.T@np.array(getattr(cam, k)[:])
    return c
def ground(fr, f, u):
    """u: seconds. One star, then thousands, above a stone observatory."""
    lst = 268+u*.10; Q = local(lst, LAT); az = {"wide": 183.5, "imax": 183., "dome": 187.}[f.name]+2.0*u/22; alt = {"wide": 15.0, "imax": 14.0, "dome": 20.}[f.name]+u*{"wide": .16, "imax": .16, "dome": 0.}[f.name]; d = lambda A, h: Q@np.array([math.sin(A*D2R)*math.cos(h*D2R), math.cos(A*D2R)*math.cos(h*D2R), math.sin(h*D2R)])
    look = d(az, alt); cam = rig(f, look, Q[:, 2], tilt={"dome": 20.}); b = fl.smooth(5.5, 14.0, u); vf = -1.2+fl.smooth(2.6, 13.5, u)**1.4*11.5; g0 = fl.smooth(3.5, 11.0, u); milkyway(fr, cam, 5.4*b, sat=1.15, floor=.004, tint=SKYTINT); stars(fr, cam, 1.0*fl.smooth(1.5, 5, u), vfade=vf, twinkle=.16, t=u); fr.sky(in_frame(cam, Q), hglow(), gain=.030*g0)
    S = site(); eye = np.array([-6.0+.10*u, 92-.55*u, 1.8+.02*u]) if not f.dome else np.array([-6.5+.06*u, 27-.12*u, 7.75+.012*u]); S.M.pose(Q, -(Q@eye)); m = d(296, 33); fl_ = [1+.10*math.sin(9.1*u+2.1*i)+.08*math.sin(14.7*u+i)+.05*math.sin(23.3*u+3*i) for i in range(3)]; P = (FIRES-eye)@Q.T; g1 = fl.smooth(4.5, 10., u); lamps = [(P[i], .22 if i < 2 else .45, np.array([1., .43, .14])*(15. if i < 2 else 9.)*g1*fl_[i]) for i in range(3)]
    w = fl.world(m, sunI=.20*g0, sunc=(.74, .88, 1.20), sunr=.02, spp=4, fill=(.0048*g0, .0062*g0, .0092*g0), skyk=2.2*b, bounces=0, frame=0, lamps=lamps); S.M.draw(fr, cam, w, fl.tex("milkyway"), None)
    for i in range(2):   # flames
        c = P[i]; D = np.linalg.norm(c); x = norm(np.cross(c, Q[:, 2])); z = Q[:, 2]; k = g1*fl_[i]; q = np.concatenate([quad_(c+z*(.10+.05*j), x*(.34-.09*j), z*(.55-.10*j)*(1+.12*math.sin(17*u+j+i)), (.5, .5, 1, 1), np.array([1., .40+.12*j, .10+.09*j])*1.5*k) for j in range(3)]+[quad_(c, x*4.2, z*4.2, (0, 0, .5, .5), np.array([1., .42, .13])*.085*k)]); fr.sprites(cam, q, fl.tex("fx"))
    fr.bloom(.08); return dict(expo=1.12)
def quad_(c, ex, ey, uv, rgb): q = np.zeros(1, fl.SPR); q["c"] = c; q["ex"] = ex; q["ey"] = ey; q["uv"] = uv; q["rgb"] = rgb; return q
# ---------------------------------------------------------------- the Moon hides the Sun, then lets it go
def moonrise(fr, f, u):
    k = fl.smoother(0, 10, u); look = norm([.35, .82, .20]); r = norm(np.cross(look, UP)); up = np.cross(r, look); cam = rig(f, look, UP, tilt={"dome": 40.}, zoom=1.0); size = {"wide": 17.5, "imax": 20, "dome": 29}[f.name]*(1+.05*k); D = 1737.4/math.sin(size*D2R); C = norm(look+r*(.10-.05*k)-up*(.02))*D
    sdir = norm(norm(C)*math.cos((size*1.0)*D2R)+(r*math.cos(.62)+up*math.sin(.62))*math.sin((size*(.80+.262*fl.smooth(1.0, 8.2, u)))*D2R)); ang = math.degrees(math.acos(np.clip(sdir@norm(C), -1, 1))); vis = fl.smooth(size-.25, size+.42, ang); near = fl.smooth(size-4, size+.3, ang)
    stars(fr, cam, .8*(1-.8*vis)); milkyway(fr, cam, 3.0*(1-.9*vis), sat=1.1, floor=.004, tint=SKYTINT)
    x = norm(C); q = np.zeros(1, fl.SPR); q["c"] = sdir; h = math.tan(26*D2R); a = norm(np.cross(sdir, up)); q["ex"] = a*h; q["ey"] = np.cross(a, sdir)*h; q["uv"] = (0, 0, .5, .5); q["rgb"] = np.array([.75, .82, 1.])*.075*(near*.8+vis*.2); fr.sprites(cam, q, fl.tex("fx"))
    B = fl.Body(); B.C[:] = C; B.radius = 1737.4; B.flat = 1.0; B.M[:] = (rotm((0, 0, 1), 2.35)@rotm((1, 0, 0), .25)).ravel(); B.sun[:] = sdir; B.sunI = 5.0; B.amb[:] = (.0370, .0440, .0570); B.bump = 1.5; B.has_norm = 1; B.expo = 1.0; B.term = .02; B.minn = 0.; B.limb = 0.; fr.body(cam, B, fl.tex("moon"), fl.tex("moon_n"))
    glare(fr, cam, sdir, (.55*vis+.010*near), 1.0+.25*vis, (1, .96, .90), rays=.55, disc=.16*vis); fr.bloom(.08); return dict(expo=1.0)
# ---------------------------------------------------------------- outwards, through the real positions of the stars, to Andromeda
M31 = radec(10.6847, 41.2690)
def stars3d(fr, cam, pos_pc, gain=1.0, vmax=9.6, fade=1.0):
    """Stars at their measured distances (parsecs); unmeasured ones are placed far away."""
    n = int(np.searchsorted(SV, vmax)); f = fr.fmt; k = f.W/3840 if f.name == "wide" else f.W/4096
    if "d3" not in _T: p = SPLX[:len(SV)]; d = np.where(p > .8, 1000/np.maximum(p, .8), 900+1400*SPH[:, 0]); _T["d3"] = np.clip(d, 1.3, 2300).astype(np.float32)
    d = _T["d3"][:n]; P = SP[:n]*d[:, None]-np.asarray(pos_pc, np.float32); r = np.linalg.norm(P, axis=1); V = SV[:n]+5*np.log10(np.maximum(r, .4)/d); F = np.minimum((70.*k*k*gain*(.8 if f.dome else 1))*10**(-.32*V), 3000*k*k)*np.clip((r-.6)/2., 0, 1)*fade; sg = star_sigma(f)*(1+.2*np.clip(3.2-V, 0, 6)); q = P/r[:, None]; c = SCOL[:n]*F[:, None]; fr.points(cam, q, c.astype(np.float32), sg); b = V < 2.5; fr.points(cam, q[b], (c[b]*.10).astype(np.float32), sg[b]*5.5); fr.points(cam, q[b], (c[b]*.05).astype(np.float32), sg[b]*16)
def flat_sprite(fr, cam, tex, d, north, half_w, half_h, rgb=(1, 1, 1), roll=0.0, alpha=0.0, uv=(0, 0, 1, 1), offset=(0, 0)):
    """Image plane facing the viewer: up = celestial north, right = west (sky seen from inside)."""
    d = norm(d); n = norm(north-(north@d)*d); w = np.cross(d, n); w, n = w*math.cos(roll)+n*math.sin(roll), n*math.cos(roll)-w*math.sin(roll); q = np.zeros(1, fl.SPR); q["c"] = d+w*offset[0]+n*offset[1]; q["ex"] = w*half_w; q["ey"] = n*half_h; q["uv"] = uv; q["rgb"] = rgb; q["alpha"] = alpha; fr.sprites(cam, q, fl.tex(tex))
def andromeda(fr, f, u):
    k = fl.smoother(1.0, 21.0, u); up0 = norm(UP-(UP@M31)*M31); up = rotm(M31, (-14+{"wide": 44, "imax": 36, "dome": 42}[f.name]*k)*D2R)@up0; cam = rig(f, M31, up, tilt={"dome": 44.}); s = 380*k**2.6; stars3d(fr, cam, M31*s, 1.0, fade=1-.72*fl.smooth(.70, 1., k)); milkyway(fr, cam, 4.2*(1-k)**1.5, sat=1.15, floor=.004, tint=SKYTINT)
    w0 = math.tan(3.7/2*D2R); W1 = {"wide": .96, "imax": 1.20, "dome": 2.15}[f.name]; g = math.exp(math.log(w0)*(1-k)+math.log(W1)*k); b = .34+.50*fl.smooth(0, .35, k)+.12*k; asp = 2065/8192; flat_sprite(fr, cam, "m31", M31, UP, g, g*asp, (b, b, b*1.02), roll=127.7*D2R, offset=(-(.5083-.5)*2*g, (.540-.5)*2*g*asp))
    a = pulse(u, 9.5, 11.5, 17.5, 19.); caption(cap(), fr, cam, M31, up, "m31", "m31b", a, y={"wide": -14.2, "imax": -19.5, "dome": -27}[f.name]); fr.bloom(.07); return dict(expo=1.05)
# ---------------------------------------------------------------- above the air
def orbit(fr, f, u, U=50.0):
    """u 0..50: night coast of Yucatan to Florida; Roman's portrait in stars; sunrise and title."""
    s = u/U; lon, lat = -94.5+7.5*s, 13.6+7.8*s; alt = 420.; C = geo(lon, lat, alt); e, n, up = enu(lon, lat); az = (43+15*s)*D2R; pitch = {"wide": 15.5, "imax": 15.5, "dome": 20.}[f.name]-5.0*fl.smoother(.32, .62, s); h = e*math.sin(az)+n*math.cos(az); r = np.cross(h, up); look = h*math.cos(pitch*D2R)-up*math.sin(pitch*D2R); saz = az+(7.5-3*s)*D2R; dep = 30.5-10.75*fl.smoother(.16, .86, s)-.55*fl.smooth(.62, .80, s)*0; dep = float(np.interp(s, [0, .3, .60, .68, .80, 1.], [31, 27.5, 21.1, 20.35, 19.85, 19.3])); sun = (e*math.sin(saz)+n*math.cos(saz))*math.cos(dep*D2R)-up*math.sin(dep*D2R)
    Eq = np.eye(3); ga = 1.05; Rz = rotm((0, 0, 1), ga); toJ = lambda v: Rz@v; cam = rig(f, toJ(look), toJ(up), tilt={"dome": 26.}); dawn = fl.smooth(.60, .76, s); day = fl.smooth(.66, .95, s)
    P = SP@Rz.astype(np.float32); hC = np.linalg.norm(C); mu = P@(C/hC).astype(np.float32); tang = np.where(mu < 0, hC*np.sqrt(np.maximum(1-mu**2, 0)), 1e9)-RE; nearlimb = np.clip((70-tang)/45, 0, 1)*(tang < 1e8); ext = np.clip((tang-6)/38, 0, 1)
    milkyway(fr, cam, 4.6*(1-.8*dawn), sat=1.15, floor=.004, tint=SKYTINT); stars(fr, cam, (1-.62*dawn), keep=(ext*(nearlimb < .02)).astype(np.float32)); stars(fr, cam, 1-.62*dawn, twinkle=.8, t=u, keep=(ext*(nearlimb >= .02)).astype(np.float32), tint=(1.05, .92, .74))
    earth(fr, cam, toJ(-C), Rz.T, toJ(sun), night=1.35, nreg="nreg_gulf", sunI=3.4, expo=1.0, airglow=.12, mie=1.0, steps=18)
    vis = fl.smooth(20.32, 19.95, dep) if False else 1-fl.smooth(19.92, 20.34, dep); glare(fr, cam, toJ(sun), .62*vis+.02*dawn, .9+.35*day, (1, .90, .76), disc=.22*vis)
    # Nancy Grace Roman: the photograph gathers out of the star field, holds, and lets go
    a = pulse(u, 20.0, 23.4, 28.4, 30.6); y0 = {"wide": 9.6, "imax": 13.5, "dome": 27.}[f.name]; g = {"wide": .200, "imax": .265, "dome": .46}[f.name]; d = norm(toJ(look*math.cos(y0*D2R)+np.cross(r, look)*math.sin(y0*D2R)))
    if 19.0 < u < 31.4:
        if "pt" not in _T: z = np.load(fl.TEXD+"/ngr_pts.npz"); _T["pt"] = {k: z[k] for k in z}
        z = _T["pt"]; R_ = toJ(r); U_ = np.cross(R_, d); rs = np.random.RandomState(9); m = len(z["x"]); th = rs.rand(m)*2*math.pi; q = rs.rand(m); form = fl.smoother(19.0, 23.0, u); gone = fl.smoother(28.6, 31.2, u); sp = (1-form)*(.10+1.5*q**2)+gone*(.05+1.3*q**2); X = z["x"]+sp*np.cos(th); Y = z["y"]*z["asp"]+sp*np.sin(th)*.8+gone*.4*q; P = d+g*(X[:, None]*R_+Y[:, None]*U_); P /= np.linalg.norm(P, axis=1, keepdims=True); k = f.W/3840 if f.name == "wide" else f.W/4096; st = pulse(u, 19.0, 21.8, 29.6, 31.4)*(1-.80*pulse(u, 22.2, 24.4, 27.8, 29.6)); col = np.array([1., .985, .95])*(1.2*k*k*st*(.35+z["v"]))[:, None]*3.0; fr.points(cam, P.astype(np.float32), col.astype(np.float32), star_sigma(f)*(.9+.3*q))
        ph = pulse(u, 21.8, 24.6, 27.6, 29.8); q = np.zeros(1, fl.SPR); q["c"] = d; q["ex"] = R_*g; q["ey"] = U_*g*float(z["asp"]); q["uv"] = (0, 0, 1, 1); q["rgb"] = (.42*ph,)*3; fr.sprites(cam, q, fl.tex("ngr")); caption(cap(), fr, cam, d, toJ(up), "ngr", "ngrb", ph, y={"wide": -11.0, "imax": -14.6, "dome": -24.}[f.name], s=.86)
    t = pulse(u, 34.0, 37.5, 45.5, 48.0); y1 = {"wide": 7.5, "imax": 11.0, "dome": 21.}[f.name]; T = cap().on(cam); lk = toJ(norm(look*math.cos(y1*D2R)+np.cross(r, look)*math.sin(y1*D2R))); z = {"wide": 4.7, "imax": 5.7, "dome": 8.4}[f.name]; T.show(fr, lk, toJ(up), "title", size=z, a=t*1.5, rgb=(1, .985, .95), spread=1.0+.05*fl.smooth(34, 48, u)); T.show(fr, lk, toJ(up), "sub", y=-1.25*z, size=z*.50, a=fl.smooth(36.5, 39, u)*t*.95, rgb=(1, .97, .92))
    fr.bloom(.075); return dict(expo=1.05)
