"""Act Three: worlds, the Pillars, the expanding universe, a black hole, the deep field, stretched light."""
from act2 import *
from act1 import _T
from prep_deep import cosmology
def body(C, R, M, sun, sunI=3., flat=1., **k):
    B = fl.Body(); B.C[:] = C; B.radius = R; B.flat = flat; B.M[:] = np.asarray(M).ravel(); B.sun[:] = norm(sun); B.sunI = sunI; B.expo = 1.; B.term = .02
    for a, v in k.items():
        if isinstance(v, (tuple, list, np.ndarray)): getattr(B, a)[:] = v
        else: setattr(B, a, v)
    return B
def jupiter(fr, f, u, U=12.0):
    """July 1994: Jupiter with the scars of comet Shoemaker-Levy 9."""
    k = u/U; look = norm([.62, -.55, .16]); r = norm(np.cross(look, UP)); up = np.cross(r, look); up = norm(up*math.cos(.28)+r*math.sin(.28)); r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 48.}); size = {"wide": 27., "imax": 31., "dome": 47.}[f.name]*(1+.10*fl.smoother(0, U, u)); D = 1/math.sin(size*D2R); C = (look*math.cos(.20)+r*math.sin(.20)*{"wide": .85, "imax": .5, "dome": .2}[f.name]+up*{"wide": .16, "imax": .10, "dome": .05}[f.name]); C = norm(C)*D
    ax = norm(up*.94+look*{"wide": .30, "imax": .30, "dome": .60}[f.name]-r*.10); x = norm(np.cross(ax, look)); y = np.cross(ax, x); M = np.stack([x, y, ax])      # rows: body axes
    sun = norm(-look*.50-r*.86+up*.06); stars(fr, cam, .35); milkyway(fr, cam, 1.4, sat=1.1, floor=.005, tint=SKYTINT)
    B = body(C, 1., M, sun, 1.30, .935, limb=.60, rotu=-.335+.030*k, flow=1, time=u*.0005, term=.06, haze=.05, hazew=.02, hazec=(.55, .62, .75), amb=(.0008, .0009, .0012)); fr.body(cam, B, fl.tex("jup9"))
    for a, d, s, c in ((-.98+.05*k, .55, .026, (1., .86, .52)), (1.22-.035*k, .28, .022, (.86, .82, .76))):
        P = C+(x*math.sin(a)*2.05-y*math.cos(a)*1.3+ax*.03*d); fr.body(cam, body(P, s, M, sun, 3.2, 1., amb=(.001, .001, .001)), solid("io" if s > .024 else "eu", c))
    label(fr, cam, look, up, "jup", "jup2", pulse(u, 1.6, 3.0, 7.6, 9.2), x={"wide": -19., "imax": -21., "dome": -50.}[f.name], y={"wide": -12.2, "imax": -18.2, "dome": -34.}[f.name], face=.5); fr.bloom(.06); return dict(expo=1.)
def solid(n, c):
    n = "sol_"+n
    if n not in _T:
        rs = np.random.RandomState(len(n)); import cv2; g = np.zeros((256, 512), np.float32)
        for o in range(5): q = rs.randn(4*2**o, 8*2**o).astype(np.float32); g += cv2.resize(np.c_[q, q[:, :1]], (512, 256), interpolation=cv2.INTER_CUBIC)*.6**o
        t = np.clip(.72+.10*g, .2, 1)[..., None]*np.array(c); fl.make_tex(n, (np.clip(t, 0, 1)*255).astype(np.uint8), 0, wrap=True, force=True); _T[n] = 1
    return fl.tex(n)
def saturn(fr, f, u, U=11.0):
    """Saturn: a slow pass above the ring plane."""
    k = fl.smoother(-3, U+3, u); look = norm([-.35, .85, -.12]); r = norm(np.cross(look, UP)); up = np.cross(r, look); roll = .20; up = norm(up*math.cos(roll)+r*math.sin(roll)); r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 50.}); tl = math.radians(11+13*k); D = {"wide": 4.6, "imax": 4.1, "dome": 3.0}[f.name]*(1-.14*k); C = look*D-r*{"wide": .30, "imax": .12, "dome": .0}[f.name]+up*.05
    ax = norm(up*math.cos(tl)-look*math.sin(tl)); x = norm(np.cross(ax, look)); y = np.cross(ax, x); M = np.stack([x, y, ax]); sun = norm(-look*.60+r*.76+ax*.27); stars(fr, cam, .5); milkyway(fr, cam, 2.0, sat=1.1, floor=.005, tint=SKYTINT)
    fr.body(cam, body(C, 1., M, sun, 1.35, .902, limb=.80, rotu=u*.004, term=.07, has_ring=1, ring0=74565/60268., ring1=136780/60268., ringI=.92, ringT=.80, haze=.04, hazew=.02, hazec=(.75, .66, .48), amb=(.0008, .0008, .0010)), fl.tex("sat"), None, fl.tex("ring")); fr.bloom(.06); return dict(expo=1.)
# ---------------------------------------------------------------- galaxies in depth
def gals():
    if "gals" not in _T:
        g = np.load(fl.TEXD+"/gals.npy"); z = g[:, 6]; D = cosmology(z); as_ = 1/33.45; W = 6200; _T["gals"] = dict(uv=g[:, :4], x=(g[:, 4]-W/2)*as_/92.6, y=-(g[:, 5]-W/2)*as_/92.6, D=D.astype(np.float32), R=g[:, 8]*as_/92.6, mag=g[:, 7], z=z)
    return _T["gals"]
def galaxy_field(fr, cam, look, up, travel, K, gain=1., reveal=None, tiles=0, red=0.0, seed=4, near=.55, zmax=99, fade=1.0, boost=0.):
    """Every galaxy of the deep field at its own distance (billions of light-years); K = half-width the picture is opened out to (equal-area, so the sky fills evenly).
    The centre is Hubble's real field. Round it, the same galaxies are dealt out again in random places. travel: how far we have flown."""
    G = gals(); f = fr.fmt; r = norm(np.cross(look, up)); u_ = np.cross(r, look); n = len(G["D"]); Q = []
    for ty in range(-tiles, tiles+1):
        for tx in range(-tiles, tiles+1):
            if tx == ty == 0: X, Y, D, hk, ro = G["x"], G["y"], G["D"], 1., np.zeros(n)
            else: rs = np.random.RandomState(1000+seed+97*tx+13*ty); X, Y = rs.rand(n)*2-1+2*tx, rs.rand(n)*2-1+2*ty; D = G["D"]*(.9+.2*rs.rand(n)); hk = .75+.4*rs.rand(n); ro = rs.rand(n)*2*math.pi
            X = X*K; Y = Y*K; rad = np.hypot(X, Y); m = (rad < 1.985) & (G["z"] < zmax); th = 2*np.arcsin(np.minimum(rad/2, .9999)); sr = np.sin(th)/np.maximum(rad, 1e-6); P = np.stack([X*sr*D, Y*sr*D, np.cos(th)*D-travel], 1); d = np.linalg.norm(P, axis=1); h = G["R"]*K*D*hk; app = h/np.maximum(d, 1e-3); m &= (d > near*.3); a = np.clip((d-near*.3)/(near*.9), 0, 1)*np.clip((.62-app)/.25, 0, 1)
            if reveal is not None: a = a*reveal
            m &= a > .003; i = np.flatnonzero(m); q = np.zeros(len(i), fl.SPR); P = P[i]; W_ = r*P[:, :1]+u_*P[:, 1:2]+look*P[:, 2:3]; q["c"] = W_; dn = W_/d[i][:, None]; e1 = np.cross(dn, u_); e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-6); e2 = np.cross(e1, dn); c, s_ = np.cos(ro[i])[:, None], np.sin(ro[i])[:, None]; q["ex"] = (e1*c+e2*s_)*h[i][:, None]; q["ey"] = (e2*c-e1*s_)*h[i][:, None]; q["uv"] = G["uv"][i]; b = (gain*a*fade*(1+boost*np.clip(1-app*30, 0, 1)))[i]; q["rgb"] = b[:, None]*np.array([1., 1-.55*red, 1-.85*red]); Q.append((d[i], q))
    d = np.concatenate([a for a, _ in Q]); q = np.concatenate([b for _, b in Q]); q = q[np.argsort(-d)]; fr.sprites(cam, q, fl.tex("gals")); return len(q)
KF = {"wide": .80, "imax": .95, "dome": 1.15}
FORNAX = radec(53.1625, -27.7914)
def deepfield(fr, f, u, U=40.0):
    """0-9 s: a true zoom into a dark patch in Fornax. 9-13: waiting. 13-19: galaxies rise out of the dark. 19-40: flight through them."""
    up0 = norm(UP-(UP@FORNAX)*FORNAX); up = rotm(FORNAX, (20-34*fl.smoother(0, U, u))*D2R)@up0; cam = rig(f, FORNAX, up, tilt={"dome": 50.}); s0 = fl.smooth(-1.6, 10.2, 0); k = (fl.smooth(-1.6, 10.2, u)-s0)/(1-s0); mag = math.exp(6.6*k); r = norm(np.cross(FORNAX, up)); v = np.cross(r, FORNAX); K_ = f.W/3840 if f.name == "wide" else f.W/4096
    if u < 11:  # the star field opens up as we close in
        n = len(SV); P = SP[:n]; c = P@FORNAX.astype(np.float32); kk = c > math.cos(2*math.atan(3.6/mag)); th = np.arccos(np.clip(c[kk], -1, 1)); th2 = 2*np.arctan(mag*np.tan(th/2));          # a zoom that keeps shapes and slows down towards the edges and behind the viewer
        e = P[kk]-c[kk][:, None]*FORNAX.astype(np.float32); e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-6); Q = np.cos(th2)[:, None]*FORNAX+np.sin(th2)[:, None]*e; V = SV[:n][kk]; x = (u+1.6)/11.8; trail = 6.6*6*x*(1-x)/11.8/(1-s0)*np.sin(th2)*.5/f.fps*(f.W/math.pi if f.dome else cam.f)*fl.smooth(1.9, 2.5, u); F = np.minimum(190*K_*K_*(.8 if f.dome else 1)*10**(-.33*(V-3.6*min(k*2.2, 1))), 3000*K_*K_)*(1+trail/(5*max(K_, .3)))*(1-fl.smooth(9, 11, u));      # the shutter draws every star out into a trail; it keeps its brightness
        g = th2 < 2.6; sg = np.maximum(star_sigma(f)*(1+.2*np.clip(3.2-V+3*k, 0, 5)), .5); fr.points(cam, Q[g].astype(np.float32), (SCOL[:n][kk]*F[:, None])[g].astype(np.float32), sg[g]); milkyway(fr, cam, 3.6*(1-fl.smooth(.0, .22, k)), sat=1.1, floor=.004, tint=SKYTINT)
        h = .0284*mag*D2R; a = pulse(u, 2.2, 4.0, 8.6, 10.2)*.55   # the square: 3.4 arcminutes across, as in the sky
        if a > .004 and h < 1.2:
            T = np.linspace(-1, 1, 900); E = np.concatenate([np.c_[T, np.ones(900)], np.c_[T, -np.ones(900)], np.c_[np.ones(900), T], np.c_[-np.ones(900), T]]); hh = max(h, 1.1*D2R*(1-fl.smooth(4, 6, u))+.0); Q = FORNAX+math.tan(hh)*(E[:, :1]*r+E[:, 1:]*v); Q /= np.linalg.norm(Q, axis=1, keepdims=True); px = math.tan(hh)*2*(cam.f if not f.dome else f.W/math.pi)/900; fr.points(cam, Q.astype(np.float32), np.tile(np.array([.75, .85, 1.])*a*max(px, .02)*1.6*max(K_, .4), (len(Q), 1)).astype(np.float32), np.array([.85*max(K_, .6)]))
    if u > 9:
        G = gals(); n = len(G["D"]); rs = np.random.RandomState(12); t0 = 12.0+4.6*np.clip((G["mag"]-22)/8.5, 0, 1)+rs.rand(n)*1.6; rev = np.clip((u-t0)/2.2, 0, 1); rev = rev*rev*(3-2*rev); s = fl.smoother(17.5, 47., u); tr = 12.5*s; galaxy_field(fr, cam, FORNAX, up, tr, KF[f.name], 1.15, rev, tiles=1, boost=.8)
        ph = pulse(u, 9.6, 12.4, 14.5, 17.5)      # single photons, arriving one by one
        if ph > 0: rs = np.random.RandomState(int(u*10)); m = int(900*ph*fl.smooth(9.5, 14, u))+3; a = rs.rand(m)*2*math.pi; t = np.sqrt(rs.rand(m))*{"wide": .66, "imax": .85, "dome": 1.5}[f.name]; r = norm(np.cross(FORNAX, up)); v = np.cross(r, FORNAX); Q = np.cos(t)[:, None]*FORNAX+np.sin(t)[:, None]*(np.cos(a)[:, None]*r+np.sin(a)[:, None]*v); fr.points(cam, Q.astype(np.float32), (np.array([1., .92, .8])*.55*ph*(f.W/4096)**2*rs.rand(m)[:, None]).astype(np.float32), star_sigma(f))
    label(fr, cam, FORNAX, up, "udf", "udf2", pulse(u, 22.6, 24.4, 29.6, 31.4), y=LOW[f.name]); fr.bloom(.07); return dict(expo=1.05)
def cosmos(fr, f, u, U=11.0):
    """Galaxies carried apart by the expansion of space, faster and faster."""
    look = norm([.25, .78, .42]); up = rotm(look, (-6+5*u/U)*D2R)@norm(UP-(UP@look)*look); r = norm(np.cross(look, up)); up = np.cross(r, look); cam = rig(f, look, up, tilt={"dome": 48.}); s = .62*math.exp(.010*u+.0046*u*u); galaxy_field(fr, cam, look, up, 2.2, KF[f.name]*s*1.12, .62, tiles=1, near=.5)
    H = [("m51", 2867/4132, (-.30, .10), .215, -.35, 1.2), ("n1300", 2348/4115, (.30, -.14), .225, .30, 1.35), ("m104", 2572/4589, (.17, .25), .135, .12, 1.2)]
    for n, a, (x, y), w, rot, g in H: S = {"wide": 1., "imax": 1.22, "dome": 1.85}[f.name]; z = norm(look+(r*x+up*y)*s*S*1.25); X = norm(np.cross(z, up)); Y = np.cross(X, z); X, Y = X*math.cos(rot)+Y*math.sin(rot), Y*math.cos(rot)-X*math.sin(rot); w2 = w*S*(.90+.12*s); fr.sprites(cam, quad(z, X*w2, Y*w2*a, (0, 0, 1, 1), np.ones(3)*g*fl.smooth(0, 1.5, u), 0), fl.tex(n))
    fr.bloom(.07); return dict(expo=1.)
def hole(fr, f, u, U=12.0):
    """A supermassive black hole: gas glows as it spirals in, and the hole's gravity bends the light of the disc's far side up over the top."""
    k = fl.smoother(-4, U+4, u); look = norm([.72, .30, -.22]); up = norm(UP-(UP@look)*look); up = rotm(look, (17-6*k)*D2R)@up; r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 50.}); D = {"wide": 25., "imax": 23., "dome": 15.5}[f.name]*(1.12-.32*k); inc = math.radians(9.5+3.5*k); C = look*D+up*{"wide": -.6, "imax": 0., "dome": 0.}[f.name]
    n = norm(up*math.cos(inc)-look*math.sin(inc)); ax = norm(np.cross(n, look)); H = fl.Hole(); H.C[:] = C; H.n[:] = n; H.ax[:] = ax; H.ay[:] = np.cross(n, ax); H.r0, H.r1, H.time, H.dens = 2.6, 13.5, u*1.0+40, .92; H.gain[:] = (1., .95, .92); H.bright = 1.75; H.sky, H.floor, H.sat, H.dopp, H.steps = 2.6, .004, 1.1, .75, 130; b = fl.smooth(0, 1., u); fr.hole(cam, H, fl.tex("milkyway")); label(fr, cam, look, up, "hol", "hol2", pulse(u, 2.0, 3.6, 7.6, 9.2), y=LOW[f.name]*1.03); fr.bloom(.10); return dict(expo=1.0)
def stretch(fr, f, u, U=24.0):
    """Light crossing an expanding universe: each wave leaves blue and arrives red, then slips out of sight."""
    look = norm([-.55, .60, .20]); up = norm(UP-(UP@look)*look); r = np.cross(look, up); cam = rig(f, look, up, tilt={"dome": 52.}); k = u/U; dim = 1-.55*fl.smooth(15, 22, u); galaxy_field(fr, cam, look, up, 3.0+1.3*k, KF[f.name]*(1+.10*k), .26*dim, tiles=1, near=.8, red=.25+.55*fl.smooth(4, 18, u))
    K = f.W/3840 if f.name == "wide" else f.W/4096; S = {"wide": 1., "imax": 1.18, "dome": 2.35}[f.name]; N = int(26000*max(K, .30)); q = np.linspace(0, 1, N); pix = (math.pi/2)/(f.W/2) if f.dome else 1/cam.f
    p0, p1, p2 = np.array([.335, .185]), np.array([-.02, .10]), np.array([-.62, -.205]); c = ((1-q)**2)[:, None]*p0+(2*q*(1-q))[:, None]*p1+(q**2)[:, None]*p2; c *= S; t = np.gradient(c, axis=0); L = np.hypot(t[:, 0], t[:, 1]); t /= L[:, None]; nn = np.stack([-t[:, 1], t[:, 0]], 1)
    shift = 1.05*fl.smooth(8.5, 21., u); wl = .415*np.exp((1.02*q+.02)*(1+.35*shift)+shift*.62); lam = S*.0105*np.exp(2.35*q)*(1+.45*shift); ph = np.cumsum(L/lam)*2*math.pi; col = spectrum(wl); head = fl.smooth(-1.0, 9.5, u)*1.12; env = np.clip((head-q)/.10, 0, 1)*np.clip(q/.02, 0, 1); amp = S*(.0035+.030*q**1.25); inten = np.linalg.norm(col, axis=1)
    for j in range(13):
        o = (j-6)/6.; tw = np.sin(q*7.5-u*.35+.6)*.9; w = np.sin(ph-u*4.6+o*tw*1.1)*amp*(1-.16*o*o); P = c+nn*(w+o*amp*.33*np.cos(q*5+u*.3))[:, None]; D = look+r*P[:, :1]+up*P[:, 1:2]; D /= np.linalg.norm(D, axis=1, keepdims=True); step = np.hypot(np.gradient(P[:, 0]), np.gradient(P[:, 1]))/pix; g = env*step*(.62 if j == 6 else .20*(1-.75*o*o))*(.7+.5*q)
        fr.points(cam, D.astype(np.float32), (col*g[:, None]).astype(np.float32), np.array([(1.5 if j == 6 else 1.05)*max(K, .55)]))
        if j == 6: fr.points(cam, D[::6].astype(np.float32), (col[::6]*g[::6, None]*3.4).astype(np.float32), np.array([7.*max(K, .4)]))
    d = norm(look+r*p0[0]*S+up*p0[1]*S); x = norm(np.cross(d, up)); y = np.cross(x, d); h = math.tan(1.0*D2R*S); a = fl.smooth(0, 2, u)*(1-.7*fl.smooth(14, 22, u)); fr.sprites(cam, np.concatenate([quad(d, x*h, y*h*.8, (.5, .5, 1, 1), np.array([.75, .85, 1.2])*1.1*a, 0), quad(d, x*h*4, y*h*4, (0, 0, .5, .5), np.array([.5, .65, 1.])*.45*a, 0)]), fl.tex("fx")); fr.bloom(.10); return dict(expo=1.05)
def spectrum(um):
    """Approximate colour of light by wavelength (microns); beyond 0.72 it fades to a faint, invisible-red ghost."""
    x = np.asarray(um); r = np.exp(-((x-.60)/.055)**2)+.35*np.exp(-((x-.43)/.025)**2)+np.where(x > .60, np.exp(-((x-.60)/.13)**2)-np.exp(-((x-.60)/.055)**2), 0); g = np.exp(-((x-.54)/.045)**2); b = np.exp(-((x-.455)/.035)**2)+.0; c = np.stack([r, g*.85, b*1.25], -1); ghost = np.clip((x-.66)/.2, 0, 1)[..., None]*np.exp(-np.clip(x-.9, 0, 9)[..., None]*.55)*np.array([.30, .030, .035]); return np.clip(c, 0, 1.4)+ghost
# ---------------------------------------------------------------- the Pillars of Creation
PIL = radec(274.70, -13.84)
def pil_frame(): up = norm(UP-(UP@PIL)*PIL); return PIL, up
def pil(which):
    k = "neb_pil_"+which
    if k not in _T: look, up = pil_frame(); _T[k] = {n: Nebula("pil_"+which, look, up, {"wide": 84., "imax": 92., "dome": 204.}[n], relief=.60, near=.55, v0=.53, edge={"dome": .16}.get(n, .10), seed=4) for n in ("wide", "imax", "dome")}
    return _T[k]
PIL_PATH = [(t, np.array(p)) for t, p in ((0., (.02, -.10, -.10)), (.33, (-.08, .04, .16)), (.67, (.02, .07, .24)), (1., (.10, .08, .32)))]
def pil_path(u, U): return fl.spline(PIL_PATH, min(max(fl.smoother(0, 1, u/U)*.35+.65*u/U, 0), 1))
def pillars_layer(fr, f, u, U, which, gain):
    look, up = pil_frame(); r = np.cross(look, up); k = u/U; tip = fl.lerp(9., 1., fl.smoother(0, U*.8, u))*D2R if not f.dome else 0; l2 = norm(look*math.cos(tip)+up*math.sin(tip)); cam = rig(f, l2, up, tilt={"dome": 46.}, roll=(-2+3*k)*D2R); p = pil_path(u, U); pos = r*p[0]+up*p[1]+look*p[2]
    milkyway(fr, cam, 3.2, sat=1.1, floor=.004, tint=SKYTINT); stars(fr, cam, .9); N = pil(which)[f.name]; N.gas(fr, cam, pos, gain); N.suns(fr, cam, pos, 1., 1.); fr.bloom(.07); return cam, l2, up
def pillars(fr, f, u, U=30.0):
    cam, l2, up = pillars_layer(fr, f, u, U, "h", 1.10); label(fr, cam, l2, up, "pil", "pil2", pulse(u, 17., 19., 25.5, 27.5), y=LOW[f.name]); return dict(expo=1.)
def pillars_webb(fr, f, u, U=25.0):
    """The same towers, first in Hubble's visible light, then dissolving into Webb's infrared."""
    w = fl.smoother(4.5, 9.5, u); v = 6+u*.9
    if w < 1: cam, l2, up = pillars_layer(fr, f, v, 30., "h", 1.10)
    if w > 0:
        k = "fr2_"+f.name+str(f.W); f2 = _T[k] if k in _T else _T.setdefault(k, fl.Frame(f)); f2.clear(); cam, l2, up = pillars_layer(f2, f, v, 30., "w", 1.10); fr.add(f2, 1-w, w)
    T = lab().on(cam); z = {"wide": .86, "imax": 1., "dome": 1.55}[f.name]; y = LOW[f.name]; a = pulse(u, 1.0, 2.4, 13.5, 15.5); T.show(fr, l2, up, "pil", 0, y, 2.5*z, a); T.show(fr, l2, up, "pil2", 0, y-2.35*z, 1.35*z, .82*a*(1-fl.smooth(.1, .5, w))); T.show(fr, l2, up, "pil3", 0, y-2.35*z, 1.35*z, .82*a*fl.smooth(.5, .9, w))
    return dict(expo=1.)
