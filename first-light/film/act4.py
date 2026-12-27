"""Act Four: Webb leaves Earth, unfolds, and opens its golden eye; the first deep field, the Cliffs, another world's air, the edge of time; finale and credits."""
from act3 import *
from act1 import _T
import cv2
# ---------------------------------------------------------------- Christmas Day, 2021: Ariane 5 climbs out of the clouds above Kourou
def vol3(): 
    if "vol3" not in _T: _T["vol3"] = np.load(fl.TEXD+"/cloud3d.npy")
    return _T["vol3"]
KSUN = np.array([math.sin(123.6*D2R)*math.cos(35.4*D2R), math.cos(123.6*D2R)*math.cos(35.4*D2R), math.sin(35.4*D2R)])     # where the Sun really stood: 12:20 UTC, 25 December 2021
def cloudsea(P, sun, t, **k):
    K = fl.Cloud(); K.P[:] = P; K.t = t; K.sun[:] = norm(sun); K.sunI = 3.6; K.z0 = 850; K.z1 = 2050; K.cover = .74; K.dens = .052; K.glow[:] = (0, 0, -1e6); K.glowR = 100; K.haze = 36000; K.skyz[:] = (.030, .085, .250); K.skyh[:] = (.27, .40, .56); K.scale = 3900; K.dscale = 560; K.amb[:] = (.10, .15, .24); K.erode = .50; K.sea[:] = (.010, .028, .050); K.steps = 170; K.n = 128; K.maxd = 60000; K.wscale = 14500; K.bright = .92
    for a, v in k.items():
        if isinstance(v, (tuple, list, np.ndarray)): getattr(K, a)[:] = v
        else: setattr(K, a, v)
    return K
def low(fr, key, fn, k=.5):
    """Draw something soft at reduced size, smooth it and enlarge it into the frame (replaces what is there)."""
    f = fr.fmt; s = f.scaled(k); q = _T.setdefault(f"low_{key}_{f.name}_{f.W}", fl.Frame(s)); q.clear(); fn(q, s)
    for c in range(3): fr.b[c] = cv2.resize(cv2.GaussianBlur(q.b[c], (0, 0), .75), (f.W, f.H), interpolation=cv2.INTER_CUBIC)
    np.maximum(fr.b, 0, out=fr.b)
UZ = np.array([0, 0, 1.])
SITE = np.array([2300., 7000., 0.])                                   # a thick, unbroken part of the cloud field
def climb(name):
    """Heights of rocket and camera over the shot, integrated once: the camera falls in with the rocket, then lets it go."""
    k = "climb_"+name
    if k not in _T:
        t = np.arange(0, 16, 1/240.); h = 1500+88*(t-3.0)+5.2*np.maximum(t-3.0, 0)**2; v = np.gradient(h, t); a = {"wide": .87, "imax": .87, "dome": .55}[name]; z0 = {"wide": 2000., "imax": 2000., "dome": 2030.}[name]; st = {"wide": (5.6, 8.8), "imax": (5.4, 8.8), "dome": (5.4, 9.6)}[name]; s_ = a*fl.smoother(*st, t)*(1-.42*fl.smooth(10.0, 13.0, t)); z = z0+np.cumsum(v*s_)/240.; _T[k] = (t, h, v, z)
    return _T[k]
def ariane(fr, f, u, U=13.0):
    """Metres, east-north-up. The clouds glow, then the rocket breaks through and the camera lifts with it."""
    tt, hh, vv, zz_ = climb(f.name); t = u-3.0; h = float(np.interp(u, tt, hh)); v = float(np.interp(u, tt, vv)); zc = float(np.interp(u, tt, zz_)); k = fl.smoother(3.6, 12.5, u); D = {"wide": 430., "imax": 380., "dome": 210.}[f.name]*(1-.22*k); a = (222+13*k)*D2R; cp = np.array([math.sin(a)*D, math.cos(a)*D, zc]); R0 = np.array([0, 0, h]); el = math.degrees(math.atan2(h+22-zc, D)); lo = {"wide": -17., "imax": -19., "dome": 0.}[f.name]
    pit = lo+(({"wide": 3.5, "imax": 5., "dome": 0.}[f.name])-lo)*fl.smoother(3.2, 9.0, u); hd = -cp*[1, 1, 0]; hd /= np.linalg.norm(hd); look = norm(hd*math.cos(pit*D2R)+UZ*math.sin(pit*D2R)); tl = {"dome": 23.}; cam = rig(f, look, UZ, tilt=tl); gl = fl.smooth(-1.7, 1.6, t)*(1-.75*fl.smooth(2.6, 6., t)); tail = R0-[0, 0, 2.]; dm = .62 if f.dome else 1.
    K = cloudsea(cp+SITE, KSUN, u, glow=tail-[0, 0, 30]+SITE, glowR=170., glowc=np.array([7.5, 4.3, 1.9])*gl, cover=.80, sunI=5.6, amb=(.075, .115, .185), skyz=np.array([.026, .078, .240])*dm, skyh=np.array([.25, .38, .54])*dm); low(fr, "cl", lambda q, s: q.cloud(rig(s, look, UZ, tilt=tl), K, vol3()))
    top = 1700.; 
    if h > top-40:
        rs = np.random.RandomState(7); n = 1500; s = (np.arange(n)+.5)/n; zz = tail[2]-(tail[2]-top+140)*s**1.6; keep = zz > top-120; zz = zz[keep]; m = len(zz); q = rs.rand(n, 6)[keep]; age = (tail[2]-zz)/v; r = 4.5+8.5*np.minimum(age, 1.6)**.75+4.6*age; side = np.where(q[:, 5] < .5, -1, 1)*4.4*np.exp(-age*1.6); wv = np.stack([side+(q[:, 0]-.5)*r*1.1+age*2.2, (q[:, 1]-.5)*r*1.1+age*1.1, zz*0], 1); P = wv+np.stack([0*zz, 0*zz, zz], 1)-cp; g = np.exp(-age/.30)[:, None]; col = np.array([1.02, .98, .93])*.74*(1-.16*q[:, 2:3])+g*np.array([4.6, 2.7, 1.15]); al = np.clip(.93-.05*age, .3, .93)*np.clip((zz-(top-110))/90, 0, 1)*np.clip(age/.05, 0, 1); fr.sprites(cam, facing(P, KSUN, r*1.55, r*1.55, (q[:, 3]-.5)*1.4, (q[:, 4]*16).astype(int) % 16, col, al), fl.tex("puff"))
        x = norm(np.cross(look, UZ)); vis = fl.smooth(top-10, top+70, h)
        def flame(c0, wd, ln, rgb, uv): fr.sprites(cam, quad(c0-cp-UZ*ln*.55, x*wd, UZ*ln, uv, np.array(rgb)*vis, 0), fl.tex("fx"))
        fk = 1+.07*math.sin(u*41)+.05*math.sin(u*67); Q = rotm(UZ, -.55)
        for sx in (-1, 1): e = R0+Q@np.array([sx*4.36, 0, -.5]); flame(e, 26, 95*fk, (4.0, 2.5, 1.1), (0, 0, .5, .5)); flame(e, 8.5, 58*fk, (11, 7.6, 3.9), (0, 0, .5, .5))
        M = craft.ariane(); M.pose(Q, R0-cp); W = fl.world(KSUN, sunI=3.3, spp={"wide": 4, "imax": 4, "dome": 5}[f.name], fill=(.10, .15, .23), lobes=[(-UZ, 1.2, (.42, .44, .48)), (-UZ, 9., (.9, .5, .2))], bounces=0)
        if h > top-20: M.draw(fr, cam, W, fl.tex("milkyway"), None)
        for sx in (-1, 1): e = R0+Q@np.array([sx*4.36, 0, .3]); flame(e, 3.4, 26*fk, (12, 9.2, 5.6), (.5, .5, 1, 1)); flame(e-UZ*16, 8, 40*fk, (6, 4.2, 2.1), (.5, .5, 1, 1))
        te = max(0., (h-top)/v); n = 90; rs = np.random.RandomState(21); q = rs.rand(n, 6); th = q[:, 0]*2*math.pi; push = 1-math.exp(-te*.9); rr = 9+34*q[:, 1]+push*(26+46*q[:, 2]); P = np.stack([np.cos(th)*rr, np.sin(th)*rr, top-26+34*q[:, 3]+push*(16*q[:, 4]-6)], 1)-cp; r = 17+13*q[:, 5]+push*22; lit = np.exp(-te/1.3); col = np.array([.60, .60, .62])*(1-.18*q[:, 2:3])+lit*np.array([.85, .55, .28]); al = np.full(n, .80*fl.smooth(top-60, top-10, h)*(1-fl.smooth(1.6, 4.2, te))); fr.sprites(cam, facing(P, KSUN, r, r*.86, (q[:, 3]-.5)*1.2, (q[:, 4]*16).astype(int) % 16, col, al), fl.tex("puff"))    # cloud torn open as it passes
        d = norm(tail-UZ*14-cp); y = np.cross(x, d); g0 = math.tan(7.5*D2R)*fk; fr.sprites(cam, np.concatenate([quad(d, x*g0, y*g0, (0, 0, .5, .5), np.array([1.4, .95, .5])*.42*vis, 0), quad(d, x*g0*1.1, y*g0*1.1, (.5, 0, 1, .5), np.array([1.5, 1.15, .75])*.55*vis, 0)]), fl.tex("fx"))
    fr.bloom(.075); return dict(expo=.80 if f.dome else .76)
# ---------------------------------------------------------------- separation above the Gulf of Aden
def upper():
    if "esc" not in _T:
        M = Mesh(); mt = {"w": fl.mat((.72, .72, .70), .1, .5), "d": fl.mat((.05, .05, .055), .2, .5), "m": fl.mat((.60, .61, .63), .9, .3, .02, 3., kind=1)}; M.add("e", "d", lathe([(0, 0), (.9, 0), (1.35, -.35), (1.38, -.55)], 96)); M.add("e", "w", lathe([(1.38, -.55), (1.42, -.62), (2.68, -1.9), (2.70, -2.1), (2.70, -2.9)], 128)); M.add("e", "m", lathe([(2.70, -2.9), (2.70, -6.4)], 128)); k = list(mt); _T["esc"] = fl.Model(M.objs(k), [mt[q] for q in k])
    return _T["esc"]
def farewell(fr, f, u, U=13.0):
    """The last view of Webb: folded, sunlit, drifting away from the rocket that carried it, 1,400 km above the Gulf of Aden."""
    H = craft.get("webb"); lon, lat = 45.5+u*.06, 6.2+u*.035; C = geo(lon, lat, 1400.); e, n, up = enu(lon, lat); az = 38*D2R; hd = e*math.sin(az)+n*math.cos(az); side = np.cross(hd, up); pit = {"wide": -33., "imax": -34., "dome": -50.}[f.name]*D2R; look = norm(hd*math.cos(pit)+up*math.sin(pit)); vu = norm(np.cross(np.cross(look, up), look)); cam = rig(f, look, vu, tilt={"dome": 44.}, roll=-.05+.004*u); r = np.cross(look, vu)
    ls, ds = -11.75*D2R, -23.4*D2R; sun = np.array([math.cos(ds)*math.cos(ls), math.cos(ds)*math.sin(ls), math.sin(ds)]); stars(fr, cam, .2); earth(fr, cam, -C, np.eye(3), sun, day="day_dec", region="reg_aden", sunI=3.9, steps=18, mie=.7)
    W = fl.world(sun, sunI=3.7, spp={"wide": 4, "imax": 4, "dome": 5}[f.name], fill=(.006, .007, .010), Ec=-C, EM=np.eye(3), Eamb=1.0, bounces=1); D = {"wide": 15., "imax": 14., "dome": 8.}[f.name]+1.15*u+.045*u*u; ax = norm(look*.90+vu*.36+r*.10); y0 = ax; x0 = norm(r-(r@y0)*y0); z0 = np.cross(x0, y0); R = np.stack([x0, y0, z0], 1)@rotm((0, 1, 0), -.9+.035*u); c = look*D+vu*{"wide": .5, "imax": .7, "dome": 0.}[f.name]*(1+.03*u)+r*{"wide": .8, "imax": .4, "dome": 0.}[f.name]
    H.pose(R, c-R@np.array([0, 3.0, 0]), tower=0., wings=(0, 0), sm=0., pal=(0, 0), booms=(0, 0), ten=(0,)*5, flap=0); H.M.draw(fr, cam, W, fl.tex("milkyway"), fl.tex("day_dec"))
    fr.bloom(.06); return dict(expo=1.)
# ---------------------------------------------------------------- the unfolding (body axes: +x is where Webb looks, -y towards the Sun)
def craft_sky(v0=0.0):
    """Orientation of the craft among the stars: Milky Way behind the sunlit side."""
    b = norm(gal(28, 8)); y = norm(np.cross(gal(0, 90), b)); return np.stack([b, y, np.cross(b, y)], 1)
UNF = {"d": [(0, (.86, -.34, .60)), (7, (.62, -.70, .66)), (14, (.66, -.66, .74)), (20.5, (.98, -.02, .50)), (27, (1., .22, .56)), (35, (1., .20, .44))], "r": [(0, 17.), (7, 23.5), (14, 25.), (20.5, 19.5), (27, 22.), (35, 18.5)], "l": [(0, (0, 0.2, 0)), (7, (0, -.4, 0)), (14, (0, -1.0, 0)), (20.5, (0, -1.5, 0)), (27, (0, .2, 0)), (35, (0, .9, 0))]}
def unfold(fr, f, u, U=35.0):
    """Two weeks of real unfolding in thirty seconds, in the true order: pallets, tower, booms, five layers drawn tight one by one, secondary mirror, wings."""
    H = craft.get("webb"); R = mirror_sky((1, .10, .16)); d = norm(fl.spline([(t, np.array(v)) for t, v in UNF["d"]], u)); D = fl.spline(UNF["r"], u)*{"wide": 1.0, "imax": .90, "dome": .40}[f.name]; lk = fl.spline([(t, np.array(v)) for t, v in UNF["l"]], u); cp = lk+d*D; cam = rig(f, R@norm(lk-cp), R@np.array([0, 1., 0]), tilt={"dome": 46.}); milkyway(fr, cam, 4.0, sat=1.12, floor=.004, tint=SKYTINT); stars(fr, cam, .9)
    s = lambda a, b: fl.smoother(a, b, u); ten = tuple(s(15.2+1.35*i, 18.2+1.35*i) for i in range(5)); H.pose(R, -(R@cp), tower=s(4.6, 7.6), wings=(s(27.2, 30.6), s(29.6, 33.2)), sm=s(22.6, 27.4), pal=(s(.6, 4.4), s(1.8, 5.6)), booms=(s(7.4, 12.6), s(9.4, 14.6)), ten=ten, flap=s(6.6, 8.6))
    W = fl.world(R@norm([-.16, -1., .10]), sunI=3.1, spp={"wide": 4, "imax": 4, "dome": 5}[f.name], fill=(.020, .024, .034), skyk=9., lobes=[(R@norm((.5, .9, -.7)), 2.5, (.34, .36, .42)), (R@norm((.1, .5, 1)), 2., (.14, .16, .22)), (R@norm((-.35, -1., .45)), 5., (1.15, 1.08, .98)), (R@norm((.75, -.55, -.75)), 3., (.26, .30, .38))], bounces=1, frame=0); H.M.draw(fr, cam, W, fl.tex("milkyway"), None); fr.bloom(.065); return dict(expo=1.)
def mirror_sky(dirv):
    """Turn the craft so that a viewer in direction dirv sees the centre of the Milky Way in the gold."""
    d = norm(dirv); b1 = norm(2*d[0]*np.array([1, 0, 0])-d); b2 = norm(np.cross(b1, [0.2, 1, 0.1])); b3 = np.cross(b1, b2); pole = gal(0, 90); g2 = norm(np.cross(pole, GC)); a = 35*D2R; g2r = math.cos(a)*g2+math.sin(a)*pole; g3 = np.cross(GC, g2r); return np.outer(GC, b1)+np.outer(g2r, b2)+np.outer(g3, b3)
def gold(fr, f, u, U=23.0):
    """Up over the edge of the shield: the mirror, with the Milky Way in it."""
    H = craft.get("webb"); R = mirror_sky((1, .10, .16)); k = u/U; d = norm(fl.spline([(0, np.array((1, .02, .46))), (.35, np.array((1, .085, .27))), (.7, np.array((1, .10, .175))), (1., np.array((1, .095, .135)))], k)); D = fl.lerp(17.5, 11.2, fl.smoother(-.15, 1.08, k))*{"wide": 1., "imax": .88, "dome": .62}[f.name]; lk = np.array([0, fl.lerp(1.0, 1.75, fl.smooth(0, .6, k)), 0]); cp = lk+d*D; cam = rig(f, R@norm(lk-cp), R@np.array([0, 1., 0]), tilt={"dome": 46.}); milkyway(fr, cam, 5., sat=1.12, floor=.004, tint=SKYTINT); stars(fr, cam)
    H.pose(R, -(R@cp)); W = fl.world(R@norm([-.2, -1., .15]), sunI=2.2, spp={"wide": 6, "imax": 6, "dome": 7}[f.name], fill=(.016, .018, .024), skyk=16., lobes=[(R@norm((.5, .9, -.7)), 2.5, (.34, .36, .42)), (R@norm((.1, .5, 1)), 2., (.14, .16, .22))], bounces=1, frame=0); H.M.draw(fr, cam, W, fl.tex("milkyway"), None); fr.bloom(.075); return dict(expo=1.)
