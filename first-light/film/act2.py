"""Act Two: launch from Florida, release over the Caribbean, the flaw, the repair."""
from act1 import *
import craft
from act1 import _T
CAPE = (-80.6208, 28.6271)
def quad(c, ex, ey, uv, rgb, a): q = np.zeros(1, fl.SPR); q["c"] = c; q["ex"] = ex; q["ey"] = ey; q["uv"] = uv; q["rgb"] = rgb; q["alpha"] = a; return q
def facing(P, up, rx, ry, rot, cell, rgb, al, tex_n=4):
    """Many camera-facing puffs at once (P relative to the camera), sorted far to near; 'up' sets which way they are lit from."""
    r = np.linalg.norm(P, axis=1); o = np.argsort(-r); P, rx, ry, rot, cell, rgb, al, r = P[o], rx[o], ry[o], rot[o], cell[o], rgb[o], al[o], r[o]; d = P/r[:, None]; x = np.cross(d, up); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(x, d); c, s = np.cos(rot)[:, None], np.sin(rot)[:, None]; q = np.zeros(len(P), fl.SPR); q["c"] = P; q["ex"] = (x*c+y*s)*rx[:, None]; q["ey"] = (y*c-x*s)*ry[:, None]; j, i = cell % tex_n, cell//tex_n; e = .004; q["uv"] = np.stack([(j+e)/tex_n, (i+e)/tex_n, (j+1-e)/tex_n, (i+1-e)/tex_n], 1); q["rgb"] = rgb*al[:, None]; q["alpha"] = al; return q
# ---------------------------------------------------------------- lift-off
def ascent(T):
    """Shuttle climb-out: height and downrange (km) against seconds of flight."""
    t = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 125, 140]; h = [.06, .26, 1.15, 2.9, 5.6, 9.0, 13.2, 18.0, 23.4, 29.2, 35.4, 41.8, 51.0, 59.0]; x = [0, .0, .12, .55, 1.6, 3.4, 6.3, 10.3, 15.6, 22.2, 30.2, 39.6, 55.5, 73.]; from scipy.interpolate import PchipInterpolator as I
    if "asc" not in _T: _T["asc"] = (I(t, h), I(t, x))
    return _T["asc"][0](T), _T["asc"][1](T)
def traj(T, az=90.):
    h, x = ascent(np.asarray(T, float)); e, n, u = enu(*CAPE); C = geo(*CAPE); dr = e*math.sin(az*D2R)+n*math.cos(az*D2R); a = np.asarray(x)/RE; up = np.cos(a)[..., None]*u+np.sin(a)[..., None]*dr; return up*(RE+np.asarray(h))[..., None]
def climb(u): return np.interp(u, [0, 10.6, 13, 16, 19, 22, 25, 30, 34], [0, 0, 14, 36, 62, 86, 104, 118, 126])      # seconds since lift-off, at u of the shot: up to 8 times faster than life
def standoff(name, u):
    """How far the camera is from the Shuttle, in km (and how much of its fall is done)."""
    k = fl.smoother(7.0, 25.5, u); far = 84.*(1-.10*fl.smooth(0, 10, u)); near = {"wide": .118, "imax": .108, "dome": .068}[name]*(1+.10*(u-25)/5); return np.exp(np.log(far)*(1-k)+np.log(near)*k), k
_FLOW = {}
def smoke(name, u, s):
    """When was the Shuttle at the place where the smoke made at second s is shown now? Far away each puff simply hangs in the air where it was made. But the film runs faster than life,
    and beside the Shuttle real smoke would jump hundreds of metres between two pictures; there it drifts back only as fast as an eye can follow. The far end stays on the ground."""
    if name not in _FLOW: U = np.linspace(10.6, 34, 9361); T = climb(U); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(traj(T), axis=0), axis=1))]); X = np.concatenate([[0], np.cumsum(np.minimum(np.diff(L), (.15*standoff(name, U[1:])[0]+.03)*np.diff(U)))]); _FLOW[name] = U, T, L, X
    U, T, L, X = _FLOW[name]; l, x0 = np.interp(u, U, L), np.interp(u, U, X); x = x0-np.interp(s, T, X); return np.interp(l-(x+(l-x0)*(x/x0)**4), L, T)
def launch(fr, f, u):
    """u 0..30. The camera waits high over the Atlantic, then falls in beside the climbing Shuttle."""
    e, n, up0 = enu(*CAPE); T = float(climb(u)); P = traj(T); P1 = traj(T+.6); v = norm(P1-P); up = norm(P); (D, k) = map(float, standoff(f.name, u)); east = norm(np.cross(UP, up)); north = np.cross(up, east); w = fl.smooth(.0, 1., k)
    dA = norm(east*.86-north*.30+up*.56); dB = norm(east*.74-north*.52-up*.20+v*.16); o = norm(dA*(1-w)+dB*w); cam_p = P+o*D; look = norm(P+v*(.012 if D < 3 else 0)+up*(-.0)-cam_p)
    aim = norm(look+up*(1-k)*{"wide": .02, "imax": .02, "dome": .10}[f.name]); cam = rig(f, aim, up, tilt={"dome": 38.+4*w}, zoom={"wide": 1.0, "imax": 1.0}); R0 = np.eye(3); el = 23.; az = 84.; sun = norm(east*math.sin(az*D2R)*math.cos(el*D2R)+north*math.cos(az*D2R)*math.cos(el*D2R)+up*math.sin(el*D2R))
    alt = np.linalg.norm(cam_p)-RE; stars(fr, cam, .20*fl.smooth(34, 50, alt)); earth(fr, cam, -cam_p, np.eye(3), sun, region="reg_cape", region2="reg_gulf", sunI=4.5-.3*k, expo=1.0, steps=18, mie=.6+.2*k, veil=.40+.60*k)
    if T > .2:
        rs = np.random.RandomState(11); s = np.concatenate([[0], np.cumsum(1/np.linspace(1, 6., 1500)[::-1]**1.4)]); s = s/s[-1]*140; s = smoke(f.name, u, s[s < T-.02]); Q = traj(s); age = T-s; h = np.linalg.norm(Q, axis=1)-RE; m = len(s); rnd = rs.rand(1501, 6)[:m]; R = .009+.020*np.minimum(age, 6)**.8+.0085*age**1.05*(1+h/22.); wind = east*.012+north*.006; dq = np.linalg.norm(Q-cam_p, axis=1); sway = (rnd[:, :3]-.5)*R[:, None]*.9+np.outer(age*np.sin(h*.55)*.10, wind)+np.outer(age*np.cos(h*.9+1)*.06, north*.02)
        # hold back: thin the far column so each puff covers a few pixels, and add close, small puffs behind the boosters
        dn = np.linalg.norm(Q-P, axis=1); vis = dn > .085; g = np.exp(-np.minimum(age/1.1, dn/.45)); wd_ = fl.smooth(1.5, 6., D); nr = np.maximum(fl.smooth(.07, .75, dn), wd_); col = np.array([.98, .95, .92])*(1-.10*rnd[:, 3:4])+g[:, None]*(np.array([3.2, 1.7, .60])*wd_+np.array([1.75, .80, .22])*(1-wd_)); fog = np.clip(1-np.exp(-h/6.), 0, 1)[:, None]; col = col*(.72+.28*fog)*np.array([1., .985, .97])+np.array([.02, .035, .06])*(1-fog); al = np.clip(.95-.0040*age, .35, .95)*np.clip(age/.12, 0, 1); al = al*(np.clip((dn-.085)/.12, 0, 1)**.5*wd_+fl.smooth(.085, .32, dn)*(1-wd_)); sz = R*1.55*(.42+.58*nr)
        if f.name == "dome":                                                           # where puffs crowd, a few are enough (each covers a million pixels here); which ones stay is fixed, and they come and go softly
            gap = np.abs(np.gradient(dn)) if m > 2 else np.ones(m); p_ = np.clip(gap/(sz*.17)+wd_, 0, 1); order = sum(((np.arange(m) >> b) & 1)/2.**(b+1) for b in range(8)); al = al*np.clip((p_*1.12-order)/.12, 0, 1); vis = vis & (al > .003)
        q = facing((Q+sway-cam_p)[vis], sun, sz[vis], sz[vis], ((rnd[:, 4]-.5)*1.2)[vis], ((rnd[:, 5]*16).astype(int) % 16)[vis], (col*.98)[vis], al[vis]); fr.sprites(cam, q, fl.tex("puff"))
        # the stack itself, and its fire
        nose = v; ez = -nose; wing = -norm(np.cross(nose, up)); yy = np.cross(ez, wing); R_ = np.stack([wing, yy, ez], 1); M = craft.stack(); c = P-cam_p
        eng = P-v*.0385-cam_p; r = np.linalg.norm(eng); view = norm(eng); x = norm(np.cross(view, v)); L = .115*(1+.08*math.sin(u*31)+.05*math.sin(u*53)); tail = norm(-v+view*(-(-v)@view)*.0)
        def flame(c0, wd, ln, rgb, uv=(0, 0, .5, .5)): fr.sprites(cam, quad(c0-v*ln*.62, x*wd, v*ln, uv, np.array(rgb), 0), fl.tex("fx"))
        if D < 6:
            M.pose(R_*.001, c); w_ = fl.world(sun, sunI=3.4, spp={"wide": 3, "imax": 3, "dome": 4}[f.name], fill=(.05, .075, .12), lobes=[(norm(-up), 1.0, (.13, .17, .24)), (norm(-v), 3.0, (.55, .30, .12))], bounces=0)
            for sx in (-1, 1): flame(eng+wing*sx*.0063-yy*.0018, .030, .16, (5.5, 3.2, 1.35)); flame(eng+wing*sx*.0063-yy*.0018, .011, .085, (16, 11, 6.5))
            M.draw(fr, cam, w_, fl.tex("milkyway"), None); 
            for sx in (-1, 1): flame(eng+wing*sx*.0063-yy*.0018-v*.004, .0065, .050, (13, 10, 7), (.5, .5, 1, 1)); flame(eng+wing*sx*.0063-yy*.0018-v*.020, .017, .075, (6, 4., 2.0), (.5, .5, 1, 1))
            flame(eng+v*.0042+yy*.0022, .0040, .026, (1.3, 1.6, 2.6), (.5, .5, 1, 1))
        gl = min(1., (D/.5)**.35)*fl.smooth(0, 3, T); g0 = np.tan(np.radians(7.0+3.0*(1-k)))*(1+.05*math.sin(u*37)); y = np.cross(x, view)
        fr.sprites(cam, np.concatenate([quad(view, x*g0, y*g0, (0, 0, .5, .5), np.array([1.5, 1.0, .55])*.65*gl*(1-.75*k), 0), quad(view, x*g0*.9, y*g0*.9, (.5, 0, 1, .5), np.array([1.6, 1.2, .8])*.9*gl*(1-.95*k), 0)]), fl.tex("fx"))
    label(fr, cam, aim, up, "dis", "dis2", pulse(u, 1.6, 3.2, 7.4, 9.0), y=LOW[f.name]); fr.bloom(.075); return dict(expo=1.0)
# ---------------------------------------------------------------- release over the Caribbean
def release(fr, f, u):
    """u 0..30: Hubble floats free of Discovery, 618 km up."""
    H = craft.get("hubble"); D = craft.discovery(); lon, lat = -78.5+u*.055, 17.5+u*.03; C = geo(lon, lat, 618.); e, n, up = enu(lon, lat); a = 52*D2R; fwd = e*math.sin(a)+n*math.cos(a); side = np.cross(fwd, up); k = fl.smoother(0, 30, u)
    sep = 21+1.55*u+.045*u*u; bay = -(up*sep+fwd*.12*u)              # orbiter below the telescope, bay upwards
    Rh = np.stack([norm(fwd*.92+up*.30+side*.10), None, None], 1) if False else None; z = norm(fwd*.86+up*.42-side*.28); xh = norm(np.cross(up, z)); Rh = np.stack([xh, np.cross(z, xh), z], 1)@rotm((0, 0, 1), -.35+.010*u)
    th = (-58+34*k)*D2R; hgt = {"wide": .60-.10*k, "imax": .62-.10*k, "dome": .22}[f.name]; dist = {"wide": 47.-20*k, "imax": 42.-17*k, "dome": 23.-7*k}[f.name]; o = norm(side*math.cos(th)+fwd*math.sin(th)+up*hgt); cp = o*dist; tgt = -up*({"wide": 9.5, "imax": 9.0, "dome": 1.0}[f.name]*(1-k)+{"wide": 3.0, "imax": 3.0, "dome": 1.}[f.name]*k)+fwd*1.0; look = norm(tgt-cp); cam = rig(f, look, up, tilt={"dome": 52.})
    sun = norm(side*.40+fwd*.42+up*.86); Cc = C+cp*.001; stars(fr, cam, .22); earth(fr, cam, -Cc, np.eye(3), sun, region="reg_gulf", sunI=4.0, steps=18, mie=.7)
    W = fl.world(sun, sunI=3.9, spp={"wide": 3, "imax": 3, "dome": 4}[f.name], fill=(.004, .005, .007), Ec=-C, EM=np.eye(3), Eamb=1.0, skyk=0); ex, ey, ez = fwd, np.cross(up, fwd), up; Rd = np.stack([ex, ey, ez], 1); D.pose(Rd, bay-cp-ez*2.2); D.draw(fr, cam, W, fl.tex("milkyway"), fl.tex("day_apr"))
    H.pose(Rh, -(Rh@np.array([0, 0, 6.3]))-cp, sa=math.degrees(.5), door=0); H.M.draw(fr, cam, W, fl.tex("milkyway"), fl.tex("day_apr")); label(fr, cam, look, up, "hub", "hub2", pulse(u, 21.5, 23.2, 27.6, 29.2), x={"wide": 13., "imax": 14., "dome": 0.}[f.name], y={"wide": 11.5, "imax": 14.5, "dome": 20.}[f.name]); fr.bloom(.06); return dict(expo=1.0)
# ---------------------------------------------------------------- the flaw
def star_img(fr, cam, d, up, step, size, gain=1.0, rot=.6, tint=(1, .97, .92)):
    """Hubble's own picture of one star; step 0 = as launched, 1 = after the repair."""
    d = norm(d); x = norm(np.cross(d, up)); y = np.cross(x, d); x, y = x*math.cos(rot)+y*math.sin(rot), y*math.cos(rot)-x*math.sin(rot); h = math.tan(size*D2R); s = np.clip(step, 0, 1)*31; i0 = int(s); f = s-i0
    for i, w in ((i0, 1-f), (min(i0+1, 31), f)):
        if w > .001: r, c = divmod(i, 8); fr.sprites(cam, quad(d, x*h, y*h, (c/8+.0004, r/4+.0008, (c+1)/8-.0004, (r+1)/4-.0008), np.array(tint)*gain*w, 0), fl.tex("psf"))
def field(fr, cam, look, up, seed, n, step, spread, size, gain, u=0):
    rs = np.random.RandomState(seed); x = norm(np.cross(look, up)); y = np.cross(x, look)
    for i in range(n): a = rs.rand()*2*math.pi; r = spread*math.sqrt(.04+.96*rs.rand()); d = look+x*math.tan(r*D2R)*math.cos(a)+y*math.tan(r*D2R)*math.sin(a); m = rs.rand()**4; star_img(fr, cam, d, up, step, size*(.42+.4*m), gain*(.06+.55*m), tint=[(1, .86, .68), (.80, .90, 1.1), (1, .97, .92)][rs.randint(3)])
DEEP = norm([-.30, -.62, .18])
def flaw(fr, f, u):
    """The first pictures: stars that should be points."""
    cam = rig(f, DEEP, UP, tilt={"dome": 46.}); milkyway(fr, cam, 1.2, sat=1., floor=.006, tint=SKYTINT); z = 1+.012*u; b = fl.smooth(0, 1.6, u); S = {"wide": 19., "imax": 23., "dome": 38.}[f.name]; field(fr, cam, DEEP, UP, 5, 9, 0., {"wide": 27, "imax": 33, "dome": 62}[f.name], S, 1.5*b); star_img(fr, cam, DEEP, UP, 0., S*z, 2.6*b); fr.bloom(.05); return dict(expo=1.05)
def streaks(fr, cam, P0, P1, rgb, sig=1.0, step=1.0):
    """Many thin rays of light as dense points. P0, P1: Nx3 relative to the camera; rgb: Nx3 function of 0..1 along the ray or array."""
    f = fr.fmt; pix = (math.pi/2)/(f.W/2) if f.dome else 1/cam.f; a = P0/np.linalg.norm(P0, axis=1, keepdims=True); b = P1/np.linalg.norm(P1, axis=1, keepdims=True); ang = np.arccos(np.clip((a*b).sum(1), -1, 1)); n = np.clip((ang/(pix*step)).astype(int)+2, 2, 9000); D, Cc, T_ = [], [], []
    for i in range(len(P0)): t = (np.arange(n[i])+.5)/n[i]; l0, l1 = np.linalg.norm(P0[i]), np.linalg.norm(P1[i]); s = t*l0/(t*l0+(1-t)*l1); q = P0[i]*(1-s[:, None])+P1[i]*s[:, None]; D.append(q/np.linalg.norm(q, axis=1, keepdims=True)); Cc.append(rgb(i, s)); 
    fr.points(cam, np.concatenate(D).astype(np.float32), np.concatenate(Cc).astype(np.float32), np.array([sig]))
FOC = 5.52
def mirror_model():
    if "mir" not in _T:
        M = Mesh(); r = np.linspace(.30, 1.20, 40); p = [(a, a*a/(4*FOC)) for a in r]+[(1.20, -.10), (1.17, -.26), (.33, -.30), (.30, -.28), (.30, .004)]; M.add("mirror", "glass", lathe(p[:40], 160)); M.add("body", "edge", lathe(p[39:], 160)); n = {"glass": fl.mat((.94, .95, .96), 1., .035), "edge": fl.mat((.10, .12, .15), .2, .35)}; k = list(n); _T["mir"] = fl.Model(M.objs(k), [n[a] for a in k])
    return _T["mir"]
def optics(fr, f, u, fix=0.0, U=11.0):
    """Light falls on the mirror and climbs to a focus. The rim, a touch too flat, sends its light too far (exaggerated); corrected, every ray meets."""
    up = UP; look0 = norm([-.30, -.62, 0]); side = norm(np.cross(look0, up)); k = u/U; dist = {"wide": 12.2, "imax": 9.6, "dome": 5.0}[f.name]*(1-.07*k); th = (-.25+.30*k); o = -(look0*math.cos(th)+side*math.sin(th)); cp = o*dist+up*{"wide": 2.35, "imax": 2.5, "dome": 1.9}[f.name]; tgt = up*{"wide": 3.15, "imax": 3.05, "dome": 2.4}[f.name]; look = norm(tgt-cp); cam = rig(f, look, up, tilt={"dome": 40.}, zoom={"wide": .98, "imax": 1.0}); milkyway(fr, cam, 3.0, sat=1.05, floor=.006, tint=SKYTINT); stars(fr, cam, .8)
    M = mirror_model(); M.pose(np.eye(3), -cp); W = fl.world(norm([.3, .5, .9]), sunI=.25, spp=4, fill=(.012, .016, .024), lobes=[(up, 5.0, (1.3, 1.05, .70)), (norm(side+up*.4), 3., (.10, .14, .22))], skyk=6.0, bounces=0); M.draw(fr, cam, W, fl.tex("milkyway"), None)
    na = 28; R = np.array([.40, .56, .72, .88, 1.02, 1.16]); a = np.arange(na)/na*2*math.pi; r, a = np.meshgrid(R, a); a = a+r*.9; r, a = r.ravel(), a.ravel(); B = np.stack([r*np.cos(a), r*np.sin(a), r*r/(4*FOC)], 1); A_ = B.copy(); A_[:, 2] = 9.5; dz = 1.15*(r/1.2)**4*(1-fix); F = np.stack([0*r, 0*r, FOC+dz], 1); Eb = F+(F-B)/np.linalg.norm(F-B, axis=1, keepdims=True)*(.9*(1-fix)+.02); K = f.W/3840 if f.name == "wide" else f.W/4096; rim = np.clip((r-.85)/.3, 0, 1)*(1-fix); col = np.array([1., .80, .50])*(1-rim[:, None])+np.array([1., .40, .20])*rim[:, None]; on = fl.smooth(.0, 1.5, u); ph = np.random.RandomState(2).rand(len(r)); g = .062*K**.5*on*(1 if not f.dome else .8)
    v = 5.0; L1 = 9.5
    def pulse_(s, L, d0, i): x = ((s*L+d0)-(u*v)+ph[i]*3.0) % 3.0; return .35+1.9*np.exp(-((x-1.5)/.33)**2)
    streaks(fr, cam, A_-cp, B-cp, lambda i, s: col[i][None]*(g*pulse_(s, L1, 0, i)*np.clip(s*1.6, 0, 1))[:, None], 1.05*max(K, .6))
    lb = np.linalg.norm(Eb-B, axis=1); streaks(fr, cam, B-cp, Eb-cp, lambda i, s: col[i][None]*(g*1.25*pulse_(s, lb[i], L1, i)*np.where(s*lb[i] > np.linalg.norm(F[i]-B[i]), np.clip(1-(s*lb[i]-np.linalg.norm(F[i]-B[i]))/.9, 0, 1), 1))[:, None], 1.05*max(K, .6))
    # the image formed: a smear while the rays miss each other, a point when they meet
    c = up*(FOC+.35*(1-fix))-cp; d = norm(c); L = np.linalg.norm(c); x = norm(np.cross(d, up)); y = np.cross(x, d); h = math.atan(.42/L)*(1-fix)+math.atan(.30/L)*fix; fr.sprites(cam, np.concatenate([quad(d, x*h, y*h*(1+.6*(1-fix)), (.5, .5, 1, 1), np.array([1., .72, .42])*(.20*(1-fix)+.35*fix)*on, 0), quad(d, x*h*3, y*h*3, (.5, 0, 1, .5), np.array([1., .9, .75])*1.5*fix*on, 0), quad(d, x*h*4, y*h*4, (0, 0, .5, .5), np.array([1., .8, .5])*.5*fix*on, 0)]), fl.tex("fx"))
    t = np.linspace(0, 2*math.pi, 2600); ring = np.stack([1.2*np.cos(t), 1.2*np.sin(t), 0*t+1.44/(4*FOC)], 1)-cp; ring /= np.linalg.norm(ring, axis=1, keepdims=True); gl = pulse(u, 4.0, 5.5, 9.0, 10.5)*(1-fix); fr.points(cam, ring.astype(np.float32), (np.ones((2600, 1))*np.array([[1., .42, .20]])*(.10+.55*gl)*K).astype(np.float32), np.array([1.6*max(K, .6)]))
    a = pulse(u, 5.0, 6.4, 9.6, 10.8)*(1-fix); q = {"wide": .86, "imax": 1., "dome": 1.5}[f.name]
    if a > .003: T = lab().on(cam); T.show(fr, look, up, "err", {"wide": 14., "imax": 15., "dome": 28.}[f.name], {"wide": -14.2, "imax": -14.6, "dome": -32.}[f.name], 1.25*q, .8*a)
    fr.bloom(.09); return dict(expo=1.0)
# ---------------------------------------------------------------- the repair
def arm_model():
    if "arm" not in _T:
        M = Mesh(); mt = {"w": fl.mat((.74, .74, .72), 0, .62), "g": fl.mat((.18, .18, .19), .4, .4)}; S, E_, W_ = np.array([9.2, 2.75, .55]), np.array([2.6, 6.6, 6.6]), np.array([-3.75, 1.35, 2.72])
        for a, b in ((S, E_), (E_, W_)): M.add("arm", "w", tube(np.stack([a, b]), .165))
        for j in (S, E_, W_): M.add("arm", "g", tube(np.stack([j-np.array([0, .30, 0]), j+np.array([0, .30, 0])]), .21))
        M.add("arm", "g", tube(np.stack([W_, np.array([-4.35, .80, 2.70])]), .13)); M.add("arm", "g", box((-4.60, .62, 2.70), (.62, .50, .05))); k = list(mt); _T["arm"] = fl.Model(M.objs(k), [mt[q] for q in k])
    return _T["arm"]
def repair(fr, f, u, U=16.0):
    """December 1993: an astronaut on the end of the arm, working at Hubble's side above the payload bay."""
    H, D, S, A_ = craft.get("hubble"), craft.discovery(), craft.suit(), arm_model(); lon, lat = 8+u*.055, 21.0+u*.03; alt = 595.; C = geo(lon, lat, alt); e, n, up = enu(lon, lat); uo = norm([.30, .20, .93]); to = norm(np.cross(uo, [0, 1., 0])); tw = norm(e*.30+n*.95); Q = np.stack([up, tw, np.cross(up, tw)], 1)@np.stack([uo, to, np.cross(uo, to)], 1).T; k = fl.smoother(0, U, u)
    a = np.array([-4.55, .62, 2.76]); foc = a+np.array([-.15, 0, 1.15]); az = math.radians(28+20*k); el = math.radians(16-3*k); dist = {"wide": 6.2-1.3*k, "imax": 5.8-1.2*k, "dome": 3.4-.5*k}[f.name]; o = np.array([math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)]); cp = foc+o*dist; tg = foc+np.array([0, 0, {"wide": .30, "imax": .4, "dome": .3}[f.name]])+np.array([-math.sin(az), math.cos(az), 0])*{"wide": .55, "imax": .4, "dome": 0.}[f.name]
    look = norm(Q@(tg-cp)); roll = .0; upv = norm(Q[:, 2]*.80+up*.45); cam = rig(f, look, upv, tilt={"dome": 40.}); sun = norm(Q@np.array([.62, .52, .58])); stars(fr, cam, .22); earth(fr, cam, -C, np.eye(3), sun, day="day_dec", sunI=3.8, steps=16, mie=.8)
    W = fl.world(sun, sunI=3.6, spp={"wide": 3, "imax": 3, "dome": 4}[f.name], fill=(.004, .005, .007), Ec=-C, EM=np.eye(3), Eamb=1.0); T1, T2 = fl.tex("milkyway"), fl.tex("day_dec"); t0 = -(Q@cp)
    D.pose(Q, t0+Q@np.array([0, 0, -1.6])); D.draw(fr, cam, W, T1, T2)
    Rh = Q@rotm((0, 0, 1), 1.05); H.pose(Rh, t0+Q@np.array([-7.25, 0, .55]), sa=90, door=0); H.M.draw(fr, cam, W, T1, T2); A_.pose(Q, t0); A_.draw(fr, cam, W, T1, T2)
    fz = np.array([1., .10, 0]); fz = norm(fz); y_ = np.array([0, 0, 1.]); sway = .03*math.sin(u*.7); y_ = norm(y_+np.array([-.12+sway, .02, 0])); fz = norm(fz-(fz@y_)*y_); Rs = Q@np.stack([np.cross(y_, fz), y_, fz], 1); S.pose(Rs, t0+Q@a); S.draw(fr, cam, W, T1, T2); label(fr, cam, look, upv, "end", "end2", pulse(u, .8, 1.8, 4.6, 5.8), x={"wide": 23., "imax": 27.5, "dome": -56.}[f.name], y={"wide": 13., "imax": 17., "dome": 2.}[f.name], face=1.); fr.bloom(.06); return dict(expo=1.0)
def firstlight(fr, f, u, U=16.0):
    """The star snaps into focus (18 December 1993), then the spiral galaxy M100: before, and after."""
    cam = rig(f, DEEP, UP, tilt={"dome": 46.}); S = {"wide": 19., "imax": 23., "dome": 38.}[f.name]; st = fl.smoother(1.6, 4.0, u); k = fl.smooth(6.3, 8.4, u); b = 1-k; milkyway(fr, cam, 1.2*b+.0, sat=1., floor=.006, tint=SKYTINT)
    if b > 0: field(fr, cam, DEEP, UP, 5, 9, st, {"wide": 27, "imax": 33, "dome": 62}[f.name], S, 1.5*b); star_img(fr, cam, DEEP, UP, st, S*1.1, 2.6*b*(1-.55*st)); glare(fr, cam, DEEP, .10*st*b*(1+1.6*pulse(u, 3.0, 3.9, 4.2, 6.)), .55, (1, .95, .88))
    if k > 0:
        w = fl.smoother(9.6, 12.2, u); g = {"wide": .52, "imax": .66, "dome": 1.45}[f.name]*(1+.012*(u-6)); asp = 3645/3664.; fr.sprites(cam, quad(DEEP, norm(np.cross(DEEP, UP))*g, np.cross(norm(np.cross(DEEP, UP)), DEEP)*g*asp, (0, 0, 1, 1), np.ones(3)*1.25*k*(1-w), 0), fl.tex("m100a")); fr.sprites(cam, quad(DEEP, norm(np.cross(DEEP, UP))*g, np.cross(norm(np.cross(DEEP, UP)), DEEP)*g*asp, (0, 0, 1, 1), np.ones(3)*1.25*k*w, 0), fl.tex("m100b")); stars(fr, cam, .12*k, vmax=7); T = lab().on(cam); y = LOW[f.name]*1.04; z = {"wide": .86, "imax": 1., "dome": 1.55}[f.name]; T.show(fr, DEEP, UP, "m1", 0, y, 2.5*z, k); T.show(fr, DEEP, UP, "m1a", 0, y-2.35*z, 1.35*z, .82*k*(1-fl.smooth(0, .45, w))); T.show(fr, DEEP, UP, "m1b", 0, y-2.35*z, 1.35*z, .82*k*fl.smooth(.55, 1, w))
    fr.bloom(.06); return dict(expo=1.05)
