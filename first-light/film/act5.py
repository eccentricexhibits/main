"""Act Five: the telescopes at work today, colliding stars, the golden mirror, the sky from home, and the credits."""
from act4 import *
from act1 import _T
from act2 import _T as _T2
import ruins
from act4 import _T as _T4
def cap5():
    if "cap5" not in _T: _T["cap5"] = Type("type5", {"rom": ("Nancy Grace Roman Space Telescope", "corm", 500, 170, .02), "romb": ("Launched 30 August 2026", "jost", 300, 110, .06), "car": ("Carina Nebula", "corm", 500, 170, .02), "carb": ("One of Roman\u2019s first pictures, December 2026", "jost", 300, 110, .06)})
    return _T["cap5"]
# ---------------------------------------------------------------- three telescopes, still looking
def still(fr, f, u, U=6.5):
    """Hubble at sunrise, thirty-six years on."""
    H = craft.get("hubble"); lon, lat = -92+u*.07, 19+u*.04; C = geo(lon, lat, 485.); e, n, up = enu(lon, lat); a = 62*D2R; fwd = e*math.sin(a)+n*math.cos(a); side = np.cross(fwd, up); pit = {"wide": -13., "imax": -14., "dome": -10.}[f.name]*D2R; look = norm(fwd*math.cos(pit)+up*math.sin(pit)); vu = norm(np.cross(np.cross(look, up), look)); cam = rig(f, look, vu, tilt={"dome": 34.}, roll=.05); r = np.cross(look, vu)
    sun = norm(-fwd*.10+side*.90+up*.40); stars(fr, cam, .35); earth(fr, cam, -C, np.eye(3), sun, region="reg_gulf", sunI=4.2, steps=18, mie=.8)
    W = fl.world(sun, sunI=3.7, spp={"wide": 3, "imax": 3, "dome": 4}[f.name], fill=(.010, .013, .019), Ec=-C, EM=np.eye(3), Eamb=1.0, skyk=0, lobes=[(norm(-look*.3+up*.7-side*.6), 2., (.10, .12, .17))], bounces=0)
    z = norm(r*.74+vu*.50+look*.46); x = norm(np.cross(vu, z)); R = np.stack([x, np.cross(z, x), z], 1)@rotm((0, 0, 1), .9+.012*u); D = {"wide": 25.5, "imax": 22.5, "dome": 13.0}[f.name]+.35*u; c = look*D+vu*{"wide": 2.4, "imax": 2.6, "dome": 3.4}[f.name]+r*(-1.2+.12*u); H.pose(R, c-R@np.array([0, 0, 6.3]), sa=math.degrees(.6), door=1); H.M.draw(fr, cam, W, fl.tex("milkyway"), fl.tex("day_apr")); fr.bloom(.07); return dict(expo=1.)
def webb_still(fr, f, u, U=6.5):
    """Webb, a million miles out, with its back to the Sun."""
    H = craft.get("webb"); R = mirror_sky((1, .10, .16)); d = norm(np.array([.62-.01*u, .50, .80+.012*u])); D = {"wide": 25., "imax": 22.5, "dome": 13.}[f.name]-.12*u; lk = np.array([0, .6, 0]); cp = lk+d*D; cam = rig(f, R@norm(lk-cp), R@np.array([.10, 1., 0]), tilt={"dome": 46.}); milkyway(fr, cam, 5.0, sat=1.14, floor=.004, tint=SKYTINT); stars(fr, cam)
    H.pose(R, -(R@cp)); W = fl.world(R@norm([-.25, -1., .30]), sunI=3.0, spp={"wide": 4, "imax": 4, "dome": 5}[f.name], fill=(.016, .019, .027), skyk=14., lobes=[(R@norm((.7, .9, .1)), 2.5, (.30, .33, .40)), (R@norm((.2, .4, 1)), 2., (.16, .18, .24)), (R@norm((.1, -.4, 1)), 6., (.7, .66, .60))], bounces=1, frame=0); G = [m for m in H.M.mats if m.metal == 1. and m.rough < .02]
    for m in G: m.rough = .12                                                    # seen from the side the concave mirror draws the Milky Way out into streaks; soften them
    H.M.draw(fr, cam, W, fl.tex("milkyway"), None)
    for m in G: m.rough = .012
    fr.bloom(.075); return dict(expo=1.)
ROM = radec(161.3, -59.7)
def portrait(fr, cam, d, R_, U_, g, k_form, k_gone, k_ph, seed=9):
    """Nancy Grace Roman's photograph as a cloud of stars that gathers and lets go."""
    f = fr.fmt
    if "pt" not in _T: z = np.load(fl.TEXD+"/ngr_pts.npz"); _T["pt"] = {k: z[k] for k in z}
    z = _T["pt"]; rs = np.random.RandomState(seed); m = len(z["x"]); th = rs.rand(m)*2*math.pi; q = rs.rand(m); sp = (1-k_form)*(.10+1.5*q**2)+k_gone*(.05+1.3*q**2); X = z["x"]+sp*np.cos(th); Y = z["y"]*z["asp"]+sp*np.sin(th)*.8+k_gone*.4*q; P = d+g*(X[:, None]*R_+Y[:, None]*U_); P /= np.linalg.norm(P, axis=1, keepdims=True); k = f.W/3840 if f.name == "wide" else f.W/4096; st = min(1, k_form*1.4)*(1-k_gone)*stardust(z, min(k_ph/.9, 1)); shade(fr, cam, d, R_, U_, g, z, k_ph); col = np.array([1., .985, .95])*(1.2*k*k*st*(.35+z["v"]))[:, None]*3.0; fr.points(cam, P.astype(np.float32), col.astype(np.float32), star_sigma(f)*(.9+.3*q))
    if k_ph > .002: q = np.zeros(1, fl.SPR); q["c"] = d; q["ex"] = R_*g; q["ey"] = U_*g*float(z["asp"]); q["uv"] = (0, 0, 1, 1); q["rgb"] = (.64*k_ph,)*3; fr.sprites(cam, q, fl.tex("ngr"))
def roman(fr, f, u, U=9.0):
    """The telescope that carries her name, and above it, in the stars, the astronomer."""
    M = craft.roman(); look = ROM; up = norm(UP-(UP@look)*look); r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 46.}, roll=(3-.5*u)*D2R); milkyway(fr, cam, 4.4, sat=1.14, floor=.004, tint=SKYTINT); stars(fr, cam)
    k = fl.smoother(-2, U+2, u); x = norm(-look*(.62-.10*k)-r*(.74+.06*k)+up*.24); z = norm(up*.80+r*.26-look*.40); z = norm(z-(z@x)*x); R = np.stack([x, np.cross(z, x), z], 1); D = {"wide": 26., "imax": 24., "dome": 14.}[f.name]*(1.04-.12*k); c = look*D+r*{"wide": -5.6, "imax": -2.6, "dome": -.6}[f.name]*(1-.10*k)+up*{"wide": -1.6, "imax": -4.6, "dome": -3.2}[f.name]
    W = fl.world(R@norm([.10, -.55, 1.]), sunI=3.6, sunc=(1., .95, .87), spp={"wide": 5, "imax": 5, "dome": 6}[f.name], fill=(.018, .021, .030), skyk=12., lobes=[(norm(-look+up*.05+r*.9), 3., (.42, .43, .47)), (norm(-look*.6-up*.9-r*.5), 4., (.16, .22, .36))], bounces=0, frame=0); M.pose(R, c); M.draw(fr, cam, W, fl.tex("milkyway"), None)
    y0, x0 = {"wide": (5.2, 17.0), "imax": (14.5, 8.), "dome": (27., 0.)}[f.name]; d = plane(look, up, [(x0, y0)])[0]; R_ = norm(np.cross(d, up)); U_ = np.cross(R_, d); portrait(fr, cam, d, R_, U_, {"wide": .175, "imax": .20, "dome": .38}[f.name], fl.smoother(2.6, 5.6, u), fl.smoother(7.6, 9.4, u), pulse(u, 4.6, 6.2, 7.2, 8.4)*.9); T = cap5(); T.on(cam); a = pulse(u, 1.0, 2.6, 7.2, 8.6); q = {"wide": .80, "imax": .92, "dome": 1.35}[f.name]; y1, x1 = {"wide": (-13.6, 3.), "imax": (-20., 0.), "dome": (-26., 0.)}[f.name]; T.show(fr, look, up, "rom", x1, y1, 2.3*q, a); T.show(fr, look, up, "romb", x1, y1-2.2*q, 1.3*q, .82*a); fr.bloom(.075); return dict(expo=1.)
def neb_carina(f):
    if "ncar" not in _T: _T["ncar"] = {n: Nebula("carina", ROM, UP, a, relief=.55, near=.6, u0=u0, v0=v0, edge=.10) for n, a, u0, v0 in (("wide", 128., .50, .52), ("imax", 146., .50, .52), ("dome", 262., .50, .55))}
    return _T["ncar"][f.name]
def carina(fr, f, u, U=8.0, gain=1.0, k0=0., k1=.35, cap=True):
    N = neb_carina(f); m = N.m; k = fl.lerp(k0, k1, u/U); pos = m.ax*fl.lerp(-.12, .16, k)+m.ay*fl.lerp(-.05, .06, k)+m.az*fl.lerp(-.12, .36, k); cam = rig(f, m.az, m.ay, tilt={"dome": 50.}, roll=(-3+7*k)*D2R); N.gas(fr, cam, pos, gain=.92*gain, steps=20); N.suns(fr, cam, pos, gain); fr.bloom(.07)
    if cap: caption(cap5(), fr, cam, m.az, m.ay, "car", "carb", pulse(u, 1.6, 3., 5.6, 7.2), y={"wide": -12.0, "imax": -17., "dome": -24.}[f.name], s=.92)
    return dict(expo=1.)
# ---------------------------------------------------------------- where gold comes from
def ejecta(N):
    """Directions and speeds of the debris: lumpy streams, thickest near the plane of the orbit."""
    rs = np.random.RandomState(5); v = rs.randn(N, 3); v /= np.linalg.norm(v, axis=1, keepdims=True); nb = 420; B = rs.randn(nb, 3)*[1, 1, .55]; B /= np.linalg.norm(B, axis=1, keepdims=True); p = rs.rand(nb)**2+.05; j = rs.choice(nb, N, p=p/p.sum()); w = rs.rand(N)**2.2; q = B[j]+v*(.05+.55*w)[:, None]; q /= np.linalg.norm(q, axis=1, keepdims=True); return q, (.25+.75*rs.rand(nb)[j])*(.55+.55*rs.rand(N)**.6), rs.rand(N), rs.rand(N)
def forge(fr, f, u, U=9.0):
    """Two dead stars fall together. The collision throws out new, heavy elements, gold among them."""
    look = norm([.42, -.70, .36]); up = norm(UP-(UP@look)*look); up = rotm(look, .5)@up; r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 50.}); tc = 4.7; K = f.W/3840 if f.name == "wide" else f.W/4096; Z = {"wide": 1., "imax": 1.12, "dome": 1.9}[f.name]; dim = 1-.80*pulse(u, tc-.05, tc+.15, tc+.8, tc+3.5); milkyway(fr, cam, 3.0*dim, sat=1.1, floor=.004, tint=SKYTINT); stars(fr, cam, .8*dim)
    n = norm(up*.80-look*.50+r*.18); a1 = norm(np.cross(n, look)); a2 = np.cross(n, a1); A3 = np.stack([a1, a2, n], 1); sep = lambda t: .36*Z*np.maximum((tc-t)/6.2, 0)**.42; ph = lambda t: -21*np.maximum(tc-t, 0)**.60; fx = fl.tex("fx"); C = look*1.0; x0 = r; hot = fl.smooth(tc-3, tc, u)
    if u < tc:
        s, p = float(sep(u)), float(ph(u)); T = np.linspace(0, 1.2, 1500); tt = u-T; S = sep(tt); Ph = ph(tt); back = np.abs(Ph-p)      # angle travelled since
        for sg, cl in ((1, (.55, .78, 1.30)), (-1, (1.0, .95, 1.10))):
            for w_, (gn, sm, lag) in enumerate(((30, 1.2, .95), (15, 7., .62))):   # a stream of torn-off matter trailing each star, less than half a turn long
                q = C+((np.cos(Ph)[:, None]*a1+np.sin(Ph)[:, None]*a2)*(sg*S/2*(1+.075*back))[:, None]); w = np.exp(-back*lag)*np.clip(1-back/3.4, 0, 1)*np.clip(back/.05, 0, 1); fr.points(cam, (q/np.linalg.norm(q, axis=1, keepdims=True)).astype(np.float32), (np.array(cl)*(w*gn*K*K*(.45+.9*hot))[:, None]).astype(np.float32), ((sm+2.2*back)*max(K, .4)*Z**.6).astype(np.float32))
            c = C+(a1*math.cos(p)+a2*math.sin(p))*(sg*s/2); d = norm(c); x = norm(np.cross(d, up)); y = np.cross(x, d); g = .010*Z; fr.sprites(cam, np.concatenate([quad(d, x*g, y*g, (.5, .5, 1, 1), np.array(cl)*5.0, 0), quad(d, x*g*7, y*g*7, (0, 0, .5, .5), np.array(cl)*(.55+.9*hot), 0), quad(d, x*g*13, y*g*13, (.5, 0, 1, .5), np.array(cl)*(.30+.5*hot), 0)]), fx)
        g = s*3.4; fr.sprites(cam, quad(C, a1*g, a2*g, (0, 0, .5, .5), np.array([.34, .40, .62])*(.10+.55*hot**2), 0), fx)
    else:
        t = u-tc
        if "ej" not in _T: _T["ej"] = ejecta(120000)
        v, sp, q, q2 = _T["ej"]; way = lambda t: 1.05*Z*(1-math.exp(-t*.55))+.10*Z*t; R = way(t); cool = fl.smooth(.1, 1.7, t); bl = np.array([.72, .86, 1.30]); go = np.array([1.35, .78, .22]); em = np.array([1.00, .34, .09]); front = v@A3.T
        for sm, wt, thin in ((1., 1., 1), (5.5, .55, 7)):       # sharp sparks over soft, glowing gas
            i = np.arange(0, len(q), thin); P = C+front[i]*(sp[i]*R)[:, None]; d = np.linalg.norm(P, axis=1); ok = (P@look > .07) & (d > .07); i, P, d = i[ok], P[ok], d[ok]; e = q2[i][:, None]; col = bl*(1-cool)+(go*(1-e*.7)+em*e*.7)*cool; tw = .8+.45*np.sin(q[i]*60+u*(3+5*q[i])); I = 5.2*wt*K*K*Z**.9*(math.exp(-t*.95)*2.2+.55*math.exp(-t*.12))*(.10+3.2*q[i]**14 if sm < 2 else .5)*tw/np.maximum(d, .2)**1.2*fl.smooth(0, .3, t); sg = np.clip(sm*(.55+1.1*q[i]**10)*Z**.4/np.maximum(d, .2)*max(K, .45), .5, 16*max(K, .4)); I = I*(sg/np.maximum(.6*max(K, .45), .4))**(1.1 if sm > 2 else .6); m = 4 if f.dome and fl.OPEN[0] > 0 else 1
            for j in range(m): x = P if m == 1 else C+front[i]*(sp[i]*way(max(t+((j+.5)/m-.5)*fl.OPEN[0], 0)))[:, None]; fr.points(cam, (x/np.linalg.norm(x, axis=1)[:, None]).astype(np.float32), (col*I[:, None]/m).astype(np.float32), sg.astype(np.float32))      # on the dome, finer steps between the samples of the motion blur: the fastest sparks draw lines, not dots
        fl_ = math.exp(-t*1.7)*fl.smooth(0, .16, t); g = R*1.5+.03; amb = math.exp(-t*.42)*fl.smooth(0, .5, t); fr.sprites(cam, np.concatenate([quad(C, x0*g, up*g, (0, 0, .5, .5), (np.array([1.1, .60, .20])*cool+np.array([.7, .85, 1.3])*(1-cool))*.42*amb, 0), quad(C, x0*.95*Z, up*.95*Z, (.5, 0, 1, .5), np.array([.95, .95, 1.15])*1.5*fl_, 0), quad(C, x0*1.5*Z, up*1.5*Z, (0, 0, .5, .5), np.array([.80, .90, 1.2])*.62*fl_, 0), quad(C, x0*.05*Z, up*.05*Z, (.5, .5, 1, 1), np.array([1.2, 1.0, .8])*2.6*math.exp(-t*.6), 0), quad(C, x0*.22*Z, up*.22*Z, (0, 0, .5, .5), np.array([1.2, .85, .5])*.8*math.exp(-t*.5), 0)]), fx)
    fr.bloom(.10); return dict(expo=1.)
def ashes(fr, f, u, U=11.5):
    """Close over the gold: old starlight sliding across a mirror made of the ashes of stars."""
    H = craft.get("webb"); R = mirror_sky(norm(np.array([5.6, -1.0, -1.7]))); k = fl.smoother(-.12, 1.10, u/U); P = fl.spline([(0, np.array((3.9, .10, -3.5))), (.4, np.array((6.3, .90, -3.2))), (.75, np.array((10.4, 2.0, -2.0))), (1., np.array((12.4, 2.7, -.55)))] if not f.dome else [(0, np.array((2.75, .10, -3.5))), (.4, np.array((3.5, 1.0, -3.4))), (.75, np.array((4.6, 1.9, -3.05))), (1., np.array((5.6, 2.6, -2.7)))], k)      # round the outside of the struts; on the dome, close beside them
    L_ = fl.spline([(0, np.array((0, 3.3, .9))), (.4, np.array((0, 3.0, .35))), (1., np.array((0, 2.35, 0)))], k); P = P*np.array([{"wide": 1., "imax": .94, "dome": 1.}[f.name], 1, 1]); cam = rig(f, R@norm(L_-P), R@np.array([0, 1., .12*(1-k)]), tilt={"dome": 46.}); milkyway(fr, cam, 5., sat=1.14, floor=.004, tint=SKYTINT); stars(fr, cam)
    H.pose(R, -(R@P)); W = fl.world(R@norm([-.2, -1., .15]), sunI=2.0, spp={"wide": 6, "imax": 6, "dome": 7}[f.name], fill=(.014, .016, .022), skyk=20., lobes=[(R@norm((.5, .9, -.7)), 2.5, (.30, .32, .38)), (R@norm((.1, .5, 1)), 2., (.14, .16, .22))], bounces=1, frame=0); H.M.draw(fr, cam, W, fl.tex("milkyway"), None); fr.bloom(.08); return dict(expo=1.)
# ---------------------------------------------------------------- home again
def last(fr, f, u, U=9.0):
    """The same terrace, a thousand years later: the same sky, and one new light crossing it."""
    lst = 291+u*.08; Q = local(lst, LAT); az = {"wide": 196., "imax": 196., "dome": 187.}[f.name]+1.2*u/U; alt = {"wide": 21.0, "imax": 20.0, "dome": 20.}[f.name]+{"wide": 1.5, "imax": 1.5, "dome": .3}[f.name]*u; d = lambda A, h: Q@np.array([math.sin(A*D2R)*math.cos(h*D2R), math.cos(A*D2R)*math.cos(h*D2R), math.sin(h*D2R)]); look = d(az, alt); cam = rig(f, look, Q[:, 2], tilt={"dome": 20.}); milkyway(fr, cam, 5.6, sat=1.15, floor=.004, tint=SKYTINT); stars(fr, cam, 1.05, twinkle=.16, t=u); fr.sky(in_frame(cam, Q), hglow(), gain=.026)
    S = ruins.model(False); eye = np.array([-3.0+.06*u, 60-.25*u, 1.8+.02*u]) if not f.dome else np.array([-6.5+.06*u, 27-.12*u, 7.75]); S.pose(Q, -(Q@eye)); w = fl.world(d(300, 40), sunI=.17, sunc=(.74, .88, 1.20), sunr=.02, spp=4, fill=(.0046, .0060, .0090), skyk=2.2, bounces=0, frame=0); S.draw(fr, cam, w, fl.tex("milkyway"), None)
    A = np.linspace(0, 1, 2); s = u/U; p = norm(fl.lerp(1, 0, s)*d({"wide": 168., "imax": 165., "dome": 130.}[f.name], {"wide": 26., "imax": 26., "dome": 22.}[f.name])+s*d({"wide": 214., "imax": 218., "dome": 245.}[f.name], {"wide": 46., "imax": 50., "dome": 74.}[f.name])); K = f.W/3840 if f.name == "wide" else f.W/4096; a = fl.smooth(.2, 1.5, u); g = 1.4*a*K*K; fr.points(cam, np.tile(p[None], (3, 1)).astype(np.float32), (np.array([[150.], [55.], [26.]])*np.array([1., .97, .90])*g).astype(np.float32), np.array([1.5*max(K, .4), 7*max(K, .4), 20*max(K, .4)])); fr.bloom(.08); return dict(expo=1.12)
# ---------------------------------------------------------------- credits, over Roman's Carina
CARDS = [
    (2.2, 8.0, "FIRST LIGHT", ["Written, animated and scored with Claude", "Every scene is computer animation built on real data and real pictures", "Narrated by a computer-generated voice"]),
    (8.4, 15.8, "Pictures", ["Hubble and Webb: NASA, ESA, CSA, STScI, ESA/Hubble and ESA/Webb", "Behind these words: Roman\u2019s view of the Carina Nebula. NASA, STScI, Caltech/IPAC", "Jupiter and Saturn: NASA, ESA, STScI (OPAL) and NASA/JPL/Space Science Institute", "Andromeda: Local Group Survey Team, T.A. Rector (UAA), NOIRLab/NSF/AURA", "MoM-z14 field: NASA, ESA, CSA, STScI, Rohan Naidu (MIT)"]),
    (16.2, 23.6, "Data and models", ["Stars and Milky Way: ESA/Gaia/DPAC and NASA", "Earth: NASA Earth Observatory, GIBS, HLS (modified Copernicus Sentinel data 2023)", "Moon: NASA Scientific Visualization Studio", "Hubble, Webb, Roman and Shuttle: NASA 3D Resources", "WASP-39 b: JWST Transiting Exoplanet Community Early Release Science team"]),
    (24.0, 29.0, "Voices from the archive", ["Discovery, April 1990 \u00b7 Baltimore, December 1993 \u00b7 Kourou, December 2021", "NASA, ESA, CNES, Arianespace"]),
    (29.4, 34.6, None, ["Licences and sources are listed in the show notes", "NASA, ESA and the other organisations named here did not make or endorse this film"]),
]
def cap7():
    if "cap7" not in _T:
        I = {}
        for i, (_, _, h, L_) in enumerate(CARDS):
            if h: I[f"h{i}"] = (h, "jost", 200, 210, .30) if i == 0 else (h, "corm", 500, 170, .02)
            for j, t in enumerate(L_): I[f"l{i}{j}"] = (t, "jost", 300, 104, .035)
        _T["cap7"] = Type("type7", I)
    return _T["cap7"]
def credits(fr, f, u, U=33.8):
    carina(fr, f, u, U=U, gain=.15, k0=.05, k1=.95, cap=False); m = neb_carina(f).m; T = cap7()
    cam = rig(f, m.az, m.ay, tilt={"dome": 42.}); T.on(cam); z = {"wide": .98, "imax": 1.12, "dome": 1.6}[f.name]
    for i, (a, b, h, L_) in enumerate(CARDS):
        k = pulse(u, a, a+.9, b-.9, b)
        if k <= .003: continue
        n = len(L_); y = z*(1.05*n+(1.6 if h else 0))
        if h: T.show(fr, m.az, m.ay, f"h{i}", 0, y, (2.5 if i else 2.9)*z, k, (1, .985, .95)); y -= 2.9*z
        for j in range(n): T.show(fr, m.az, m.ay, f"l{i}{j}", 0, y-2.05*z*j, 1.22*z, .90*k)
    return dict(expo=1.)
