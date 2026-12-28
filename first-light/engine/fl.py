"""Python face of the First Light renderer: formats, cameras, textures, layers, grading and encoding."""
import ctypes as C, numpy as np, os, json, math, subprocess
SCR = os.environ.get("FL_WORK") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work"); BUILD = os.environ.get("FL_BUILD", SCR + "/build"); TEXD = SCR + "/tex"; os.makedirs(TEXD, exist_ok=True)
L = C.CDLL(os.path.join(BUILD, "libfl.so")); f32 = np.float32
fp = C.POINTER(C.c_float)
def P(a, t=C.c_float): return a.ctypes.data_as(C.POINTER(t))
class Cam(C.Structure): _fields_ = [("W", C.c_int), ("H", C.c_int), ("proj", C.c_int), ("pad", C.c_int), ("cx", C.c_float), ("cy", C.c_float), ("f", C.c_float), ("rad", C.c_float), ("right", C.c_float*3), ("up", C.c_float*3), ("fwd", C.c_float*3)]
class Tex(C.Structure): _fields_ = [("data", C.c_void_p), ("w", C.c_int), ("h", C.c_int), ("nlev", C.c_int), ("fmt", C.c_int), ("wrapx", C.c_int), ("pad", C.c_int), ("off", C.c_int*16), ("lw", C.c_int*16), ("lh", C.c_int*16)]
class Earth(C.Structure): _fields_ = [("C", C.c_float*3), ("pad0", C.c_float), ("M", C.c_float*9), ("sun", C.c_float*3), ("sunI", C.c_float), ("expo", C.c_float), ("night", C.c_float), ("airglow", C.c_float), ("amb", C.c_float), ("lon0", C.c_float), ("lon1", C.c_float), ("lat0", C.c_float), ("lat1", C.c_float), ("glint", C.c_float), ("cloudk", C.c_float), ("mie", C.c_float), ("hazek", C.c_float), ("moon", C.c_float*3), ("moonI", C.c_float), ("steps", C.c_int), ("has_night", C.c_int), ("has_cloud", C.c_int), ("has_region", C.c_int), ("cloud_rot", C.c_float), ("bump", C.c_float), ("veil", C.c_float), ("pad1", C.c_float), ("r2", C.c_float*4)]
class Body(C.Structure): _fields_ = [("C", C.c_float*3), ("radius", C.c_float), ("flat", C.c_float), ("minn", C.c_float), ("limb", C.c_float), ("expo", C.c_float), ("M", C.c_float*9), ("sun", C.c_float*3), ("sunI", C.c_float), ("amb", C.c_float*3), ("bump", C.c_float), ("ring0", C.c_float), ("ring1", C.c_float), ("ringI", C.c_float), ("ringT", C.c_float), ("has_norm", C.c_int), ("has_ring", C.c_int), ("flow", C.c_int), ("pad", C.c_int), ("rotu", C.c_float), ("time", C.c_float), ("haze", C.c_float), ("hazew", C.c_float), ("hazec", C.c_float*3), ("term", C.c_float)]
class Cloud(C.Structure): _fields_ = [("P", C.c_float*3), ("t", C.c_float), ("sun", C.c_float*3), ("sunI", C.c_float), ("z0", C.c_float), ("z1", C.c_float), ("cover", C.c_float), ("dens", C.c_float), ("glow", C.c_float*3), ("glowR", C.c_float), ("glowc", C.c_float*3), ("haze", C.c_float), ("skyz", C.c_float*3), ("scale", C.c_float), ("skyh", C.c_float*3), ("dscale", C.c_float), ("amb", C.c_float*3), ("erode", C.c_float), ("sea", C.c_float*3), ("steps", C.c_int), ("n", C.c_int), ("maxd", C.c_float), ("wscale", C.c_float), ("bright", C.c_float)]
class Transit(C.Structure): _fields_ = [("C", C.c_float*3), ("as_", C.c_float), ("ax", C.c_float*3), ("ap", C.c_float), ("ay", C.c_float*3), ("t", C.c_float), ("P", C.c_float*3), ("H", C.c_float), ("col", C.c_float*3), ("I", C.c_float), ("tau", C.c_float*3), ("corona", C.c_float), ("scat", C.c_float*3), ("gran", C.c_float), ("night", C.c_float*3), ("spots", C.c_float), ("dim", C.c_float), ("fwdw", C.c_float), ("pad", C.c_float*2)]
class Hole(C.Structure): _fields_ = [("C", C.c_float*3), ("time", C.c_float), ("n", C.c_float*3), ("r0", C.c_float), ("ax", C.c_float*3), ("r1", C.c_float), ("ay", C.c_float*3), ("dens", C.c_float), ("gain", C.c_float*3), ("bright", C.c_float), ("sky", C.c_float), ("floor", C.c_float), ("sat", C.c_float), ("dopp", C.c_float), ("steps", C.c_int), ("pad", C.c_int*3)]
class Shell(C.Structure): _fields_ = [("C", C.c_float*3), ("R0", C.c_float), ("ax", C.c_float*3), ("ku", C.c_float), ("ay", C.c_float*3), ("kv", C.c_float), ("az", C.c_float*3), ("relief", C.c_float), ("gain", C.c_float*3), ("alpha", C.c_float), ("u0", C.c_float), ("v0", C.c_float), ("edge", C.c_float), ("dmid", C.c_float), ("soft", C.c_float), ("sat", C.c_float), ("floor", C.c_float), ("fog", C.c_float), ("fogc", C.c_float*3), ("gam", C.c_float), ("steps", C.c_int), ("over", C.c_int), ("pad", C.c_int*2)]
class Wrap(C.Structure): _fields_ = [("ax", C.c_float*3), ("ku", C.c_float), ("ay", C.c_float*3), ("kv", C.c_float), ("az", C.c_float*3), ("u0", C.c_float), ("v0", C.c_float), ("gain", C.c_float), ("alpha", C.c_float), ("turn", C.c_float), ("c0", C.c_float), ("c1", C.c_float), ("tile", C.c_int), ("pad", C.c_int)]
class Grade(C.Structure): _fields_ = [("expo", C.c_float), ("knee", C.c_float), ("maxw", C.c_float), ("sat", C.c_float), ("gamma", C.c_float), ("lift", C.c_float), ("vign", C.c_float), ("grain", C.c_float), ("fade", C.c_float), ("tint", C.c_float*3), ("frame", C.c_float), ("bits", C.c_float), ("proj", C.c_int), ("cx", C.c_float), ("cy", C.c_float), ("rad", C.c_float)]
class Mat(C.Structure): _fields_ = [("col", C.c_float*3), ("metal", C.c_float), ("rough", C.c_float), ("bump", C.c_float), ("freq", C.c_float), ("emis", C.c_float), ("col2", C.c_float*3), ("p0", C.c_float), ("kind", C.c_int), ("pad", C.c_int*3)]
class Lobe(C.Structure): _fields_ = [("dir", C.c_float*3), ("sharp", C.c_float), ("col", C.c_float*3), ("pad", C.c_float)]
class Lamp(C.Structure): _fields_ = [("pos", C.c_float*3), ("rad", C.c_float), ("col", C.c_float*3), ("pad", C.c_float)]
class World(C.Structure): _fields_ = [("sun", C.c_float*3), ("sunI", C.c_float), ("sunc", C.c_float*3), ("sunr", C.c_float), ("Ec", C.c_float*3), ("Er", C.c_float), ("EM", C.c_float*9), ("Eon", C.c_float), ("Eamb", C.c_float), ("skyk", C.c_float), ("skyM", C.c_float*9), ("fill", C.c_float*3), ("pad", C.c_float), ("nlobe", C.c_int), ("frame", C.c_int), ("spp", C.c_int), ("bounces", C.c_int), ("lobes", Lobe*6), ("nlamp", C.c_int), ("smin", C.c_int), ("padl", C.c_int*2), ("lamps", Lamp*4)]
class Geo(C.Structure): _fields_ = [(k, C.c_void_p) for k in ("V", "N", "P0", "I", "mid", "pbase", "xf", "mats", "UV", "texs")]
SPR = np.dtype([("c", "3f4"), ("ex", "3f4"), ("ey", "3f4"), ("uv", "4f4"), ("rgb", "3f4"), ("alpha", "f4")])
L.fl_model.restype = C.c_void_p; L.fl_model_draw.restype = C.c_long

# ---- vector helpers ----
def v3(*a): return np.array(a if len(a) > 1 else a[0], dtype=np.float64)
def norm(a): a = np.asarray(a, float); return a/np.linalg.norm(a)
def rotm(axis, ang):
    a = norm(axis); c, s = math.cos(ang), math.sin(ang); x, y, z = a
    return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s], [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s], [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])
def radec(ra_deg, dec_deg): r, d = math.radians(ra_deg), math.radians(dec_deg); return np.array([math.cos(d)*math.cos(r), math.cos(d)*math.sin(r), math.sin(d)])
def smooth(a, b, x): t = min(max((x-a)/(b-a), 0.0), 1.0) if np.isscalar(x) else np.clip((np.asarray(x)-a)/(b-a), 0.0, 1.0); return t*t*(3-2*t)
def smoother(a, b, x): t = min(max((x-a)/(b-a), 0.0), 1.0) if np.isscalar(x) else np.clip((np.asarray(x)-a)/(b-a), 0.0, 1.0); return t*t*t*(t*(t*6-15)+10)
def lerp(a, b, t): return a+(b-a)*t
def pulse(t, a, b, c, d): return smooth(a, b, t)*(1-smooth(c, d, t))
def spline(keys, t):
    """Smooth (C2 natural cubic) interpolation of [(time, value-or-vector), ...]; holds ends."""
    from scipy.interpolate import CubicSpline
    k = [q[0] for q in keys]; v = np.array([np.atleast_1d(np.asarray(q[1], float)) for q in keys]); t = min(max(t, k[0]), k[-1]); r = CubicSpline(k, v, bc_type="clamped")(t); return float(r[0]) if r.size == 1 else r

# ---- the three delivery formats ----
class Fmt:
    def __init__(s, name, W, H, proj, hfov=None, fps=30, tilt=0.0, low=0.0): s.name, s.W, s.H, s.proj, s.hfov, s.fps, s.tilt, s.low = name, W, H, proj, hfov, fps, tilt, low
    def scaled(s, k): W = int(round(s.W*k/2))*2; H = int(round(s.H*k/2))*2; return Fmt(s.name, W, H, s.proj, s.hfov, s.fps, s.tilt, s.low)
    @property
    def dome(s): return s.proj == 1
    @property
    def imax(s): return s.name == "imax"
FORMATS = {
    "wide": Fmt("wide", 3840, 2160, 0, hfov=62.0, fps=24),                 # 16:9 flat screens
    "imax": Fmt("imax", 4096, 2864, 0, hfov=76.0, fps=24, low=0.045),      # 1.43:1, wider lens, action sits slightly below centre
    "dome": Fmt("dome", 4096, 4096, 1, fps=30, tilt=34.0),                 # 180-degree fisheye; subject ~34 deg above the spring line
}
def camera(fmt, look, up=(0, 0, 1), zoom=1.0, tilt=None, roll=0.0, fov=None):
    """look = direction of the subject. Flat formats aim at it; the dome puts it in the audience's comfortable sight line."""
    f = norm(look); r = np.cross(f, up); r = norm(r); u = np.cross(r, f)
    if roll: q = rotm(f, roll); r, u = q@r, q@u
    c = Cam(); c.W, c.H, c.proj = fmt.W, fmt.H, fmt.proj; c.cx, c.cy = fmt.W/2, fmt.H/2
    if fmt.proj == 0:
        h = math.radians(fov or fmt.hfov); c.f = (fmt.W/2)/math.tan(h/2)*zoom; c.cy = fmt.H*(0.5+fmt.low); c.rad = math.hypot(fmt.W, fmt.H)/2
        c.right[:] = r; c.up[:] = u; c.fwd[:] = f
    else:
        e = math.radians(fmt.tilt if tilt is None else tilt); front = math.cos(e)*f - math.sin(e)*u; zen = math.sin(e)*f + math.cos(e)*u
        c.rad = fmt.W/2; c.f = 1; c.right[:] = r; c.up[:] = -front; c.fwd[:] = zen   # bottom of the disc = front of the theatre
    return c

# ---- textures ----
_LIN = None
def _luts():
    global _LIN
    if _LIN is None:
        x = np.arange(256)/255.; lin = np.where(x <= 0.04045, x/12.92, ((x+0.055)/1.055)**2.4); y = np.arange(65536)/65535.; s = np.where(y <= 0.0031308, y*12.92, 1.055*y**(1/2.4)-0.055); _LIN = (np.round(lin*65535).astype(np.uint16), np.round(s*255).astype(np.uint8))
    return _LIN
def rgb9e5(a):
    a = np.clip(np.nan_to_num(a.astype(f32)), 0, 65408.); mx = a.max(-1); e = np.maximum(-16, np.floor(np.log2(np.maximum(mx, 1e-20))))+1+15; d = np.exp2(e-15-9); bump = np.floor(mx/d+0.5) == 512; e = np.where(bump, e+1, e); d = np.exp2(e-24)[..., None]; q = np.minimum(np.floor(a/d+0.5), 511).astype(np.uint32)
    return q[..., 0] | (q[..., 1] << 9) | (q[..., 2] << 18) | (e.astype(np.uint32) << 27)
def make_tex(name, img, fmt=0, wrap=False, force=False):
    """img: uint8 HxWx3/4 (fmt 0), float HxWx3 linear (fmt 1), float HxWx2 in 0..1 (fmt 2)."""
    import cv2
    p = f"{TEXD}/{name}.bin"
    if os.path.exists(p) and os.path.exists(p+".json") and not force: return
    levs = []; h, w = img.shape[:2]; lin, srgb = _luts()
    def pack(a):
        if fmt == 0: a = a.astype(np.uint32); al = a[..., 3] if a.shape[-1] == 4 else 255; return a[..., 0] | (a[..., 1] << 8) | (a[..., 2] << 16) | (np.uint32(al) << 24 if np.isscalar(al) else al << 24)
        if fmt == 1: return rgb9e5(a)
        q = np.round(np.clip(a, 0, 1)*65535).astype(np.uint32); return q[..., 0] | (q[..., 1] << 16)
    cur = img; hi = None
    with open(f"{p}.{os.getpid()}", "wb") as fo:
        while True:
            pack(cur).astype(np.uint32).tofile(fo); levs.append(cur.shape[1::-1])
            if min(cur.shape[:2]) <= 4 or len(levs) >= 14: break
            nw, nh = max(1, cur.shape[1]//2), max(1, cur.shape[0]//2)
            if fmt == 0:
                if hi is None: hi = np.dstack([lin[cur[..., :3]]] + ([cur[..., 3].astype(np.uint16)*257] if cur.shape[-1] == 4 else []))
                hi = cv2.resize(hi, (nw, nh), interpolation=cv2.INTER_AREA); c3 = srgb[hi[..., :3]]; cur = np.dstack([c3, (hi[..., 3]//257).astype(np.uint8)]) if hi.shape[-1] == 4 else c3
            else: cur = cv2.resize(cur, (nw, nh), interpolation=cv2.INTER_AREA)
    with open(f"{p}.json.{os.getpid()}", "w") as fo: json.dump(dict(fmt=fmt, wrap=bool(wrap), levs=[list(map(int, l)) for l in levs]), fo)
    os.replace(f"{p}.{os.getpid()}", p); os.replace(f"{p}.json.{os.getpid()}", p+".json")
_TC = {}
def tex(name):
    if name in _TC: return _TC[name][0]
    p = f"{TEXD}/{name}.bin"; m = json.load(open(p+".json")); d = np.memmap(p, np.uint32, "r"); t = Tex(); t.data = d.ctypes.data; t.fmt = m["fmt"]; t.wrapx = int(m["wrap"]); t.nlev = len(m["levs"]); o = 0
    for i, (w, h) in enumerate(m["levs"]): t.off[i] = o; t.lw[i] = w; t.lh[i] = h; o += w*h
    t.w, t.h = m["levs"][0]; _TC[name] = (t, d); return t
def drop_tex(*names):
    for n in names: _TC.pop(n, None)

# ---- frame ----
class Frame:
    def __init__(s, fmt): s.fmt = fmt; s.n = fmt.W*fmt.H; s.b = np.zeros((3, fmt.H, fmt.W), f32)
    @property
    def ch(s): return P(s.b[0]), P(s.b[1]), P(s.b[2])
    def clear(s): L.fl_clear(P(s.b), C.c_long(3*s.n)); return s
    def add(s, o, a=1.0, b=1.0): L.fl_axpy(P(s.b), P(o.b), C.c_float(a), C.c_float(b), C.c_long(3*s.n)); return s
    def scale(s, k): s.b *= f32(k); return s
    def mix(s, o, w, e=1.0): L.fl_mix(P(s.b), P(o.b), C.c_float(w), C.c_float(e), C.c_long(3*s.n)); return s      # dissolve to o
    # layers
    def sky(s, c, T, gain=1.0, sat=1.0, floor=0.0, tint=(1, 1, 1)): g = (np.array(tint, f32)*f32(gain)).astype(f32); L.fl_sky(C.byref(c), *s.ch, C.byref(T), P(g), C.c_float(sat), C.c_float(floor)); return s
    def points(s, c, pos, rgb, sig, gain=1.0):
        pos = np.ascontiguousarray(pos, f32); rgb = np.ascontiguousarray(rgb, f32); sig = np.ascontiguousarray(np.broadcast_to(np.asarray(sig, f32), (len(pos),)), f32)
        if len(pos): L.fl_points(C.byref(c), *s.ch, C.c_long(len(pos)), P(pos), P(rgb), P(sig), C.c_float(0), C.c_float(gain))
        return s
    def sprites(s, c, arr, T, soft=0, minpx=0.3):
        arr = np.ascontiguousarray(arr, SPR)
        if len(arr): L.fl_sprites(C.byref(c), *s.ch, len(arr), arr.ctypes.data_as(C.c_void_p), C.byref(T), T.w, soft, C.c_float(minpx))
        return s
    def earth(s, c, E, day, region=None, cloud=None, night=None): L.fl_earth(C.byref(c), *s.ch, C.byref(E), C.byref(day), C.byref(region or day), C.byref(cloud or day), C.byref(night or day)); return s
    def body(s, c, B, T, NT=None, RT=None): L.fl_body(C.byref(c), *s.ch, C.byref(B), C.byref(T), C.byref(NT or T), C.byref(RT or T)); return s
    def cloud(s, c, K, V): L.fl_cloud(C.byref(c), *s.ch, C.byref(K), V.ctypes.data_as(C.c_void_p)); return s
    def transit(s, c, S): L.fl_transit(C.byref(c), *s.ch, C.byref(S)); return s
    def hole(s, c, H, sky): L.fl_hole(C.byref(c), *s.ch, C.byref(H), C.byref(sky)); return s
    def shell(s, c, S, T, D): L.fl_shell(C.byref(c), *s.ch, C.byref(S), C.byref(T), C.byref(D)); return s
    def wrap(s, c, S, T): L.fl_wrap(C.byref(c), *s.ch, C.byref(S), C.byref(T)); return s
    def bloom(s, amount=0.06, levels=7, wt=None, thresh=0.0):
        w = np.array(wt or [1.0, 0.9, 0.8, 0.7, 0.55, 0.4, 0.3, 0.2][:levels+1], f32); w = w/w[:levels].sum(); pp = (fp*3)(*s.ch); L.fl_bloom(pp, s.fmt.W, s.fmt.H, levels, P(w), C.c_float(amount), C.c_float(thresh)); return s
def grade(fmt, cam=None, expo=1.0, knee=0.62, sat=1.0, vign=0.22, grain=0.006, fade=1.0, tint=(1, 1, 1), frame=0, bits=1023.):
    g = Grade(); g.expo, g.knee, g.maxw, g.sat, g.gamma, g.vign, g.grain, g.fade, g.frame, g.bits = expo, knee, 4.0, sat, 2.2, vign, grain, fade, frame % 997, bits; g.tint[:] = tint; g.proj = fmt.proj; g.cx, g.cy = fmt.W/2, fmt.H/2; g.rad = fmt.W/2 if fmt.proj else math.hypot(fmt.W, fmt.H)/2; return g
def to_rgb8(fr, g): o = np.empty((fr.fmt.H, fr.fmt.W, 3), np.uint8); g.bits = 255.; L.fl_rgb8(C.byref(g), *fr.ch, P(o, C.c_uint8), fr.fmt.W, fr.fmt.H); return o
def to_yuv10(fr, g, buf=None):
    W, H = fr.fmt.W, fr.fmt.H; buf = np.empty(W*H*3//2, np.uint16) if buf is None else buf; y, u, v = buf[:W*H], buf[W*H:W*H*5//4], buf[W*H*5//4:]; L.fl_yuv10(C.byref(g), *fr.ch, P(y, C.c_uint16), P(u, C.c_uint16), P(v, C.c_uint16), W, H); return buf
def save(img, path, q=92):
    import cv2; cv2.imwrite(path, img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q] if path.endswith("jpg") else [])

# ---- nebula shells ----
class ShellMap:
    """An image wrapped on a sphere of radius R round `centre`; `angle` is the horizontal field it covers in degrees."""
    def __init__(s, T, D, look, up, angle, R=1.0, relief=0.35, dmid=0.5, u0=0.5, v0=0.5, edge=0.04):
        z = norm(look); x = norm(np.cross(z, up)); y = np.cross(x, z); s.ax, s.ay, s.az, s.T, s.D, s.R, s.relief, s.dmid, s.u0, s.v0, s.edge = x, y, z, T, D, R, relief, dmid, u0, v0, edge
        s.ku = 0.5/math.tan(math.radians(angle)/4); s.kv = s.ku*T.w/T.h
    def params(s, cam_pos, gain=1.0, alpha=1.0, over=1, sat=1.0, floor=0.0, fog=0.0, fogc=(0, 0, 0), gam=1.0, steps=18, tint=(1, 1, 1)):
        q = Shell(); q.C[:] = -np.asarray(cam_pos, float); q.R0 = s.R; q.ax[:], q.ay[:], q.az[:] = s.ax, s.ay, s.az; q.ku, q.kv, q.relief, q.u0, q.v0, q.edge, q.dmid = s.ku, s.kv, s.relief, s.u0, s.v0, s.edge, s.dmid
        q.gain[:] = [gain*x for x in tint]; q.alpha, q.over, q.sat, q.floor, q.fog, q.gam, q.steps = alpha, over, sat, floor, fog, gam, steps; q.fogc[:] = fogc; return q
    def dirs(s, u, v):
        """Unit directions (from the shell centre) of image coordinates u, v in 0..1."""
        a = (np.asarray(u)-s.u0)/s.ku; b = -(np.asarray(v)-s.v0)/s.kv; q = 1+a*a+b*b; return ((2*a/q)[..., None]*s.ax + (2*b/q)[..., None]*s.ay + ((2-q)/q)[..., None]*s.az)
    def scale(s, u, v): a = (np.asarray(u)-s.u0)/s.ku; b = -(np.asarray(v)-s.v0)/s.kv; return 2/(1+a*a+b*b)/s.ku   # radians per unit u
    def radius(s, D): Ro = s.R*(1+s.relief*s.dmid); Ri = s.R*(1-s.relief*(1-s.dmid)); return Ro-(Ro-Ri)*np.asarray(D)

# ---- spacecraft models ----
def mat(col, metal=0.0, rough=0.5, bump=0.0, freq=8.0, emis=0.0, kind=0, col2=(0, 0, 0), p0=0.1): return dict(col=col, metal=metal, rough=rough, bump=bump, freq=freq, emis=emis, kind=kind, col2=col2, p0=p0)
class Model:
    """Rigid groups of triangles. objs: list of (name, verts Nx3, normals Nx3, faces Mx3, material index array M)."""
    def __init__(s, objs, mats, dynamic=False, uv=None, texs=()):
        s.UV = None if uv is None else np.ascontiguousarray(uv, f32); s.tn = list(texs); s.names = [o[0] for o in objs]; nv = 0; V, N, I, M, pb = [], [], [], [], [0]
        for _, v, n, f, m in objs: V.append(v); N.append(n); I.append(np.asarray(f, np.int64)+nv); M.append(np.broadcast_to(m, (len(f),))); nv += len(v); pb.append(pb[-1]+len(f))
        s.V = np.ascontiguousarray(np.concatenate(V), f32); s.V = np.vstack([s.V, np.zeros((2, 3), f32)]).copy(); s.N = np.ascontiguousarray(np.concatenate(N), f32); s.I = np.ascontiguousarray(np.concatenate(I), np.int32); s.mid = np.ascontiguousarray(np.concatenate(M), np.int32); s.pb = np.array(pb, np.int32); s.n = len(objs); s.vb = np.cumsum([0]+[len(o[1]) for o in objs]); s.P0 = s.V.copy()
        s.mats = (Mat*len(mats))()
        for q, m in zip(s.mats, mats): q.col[:] = m["col"]; q.metal, q.rough, q.bump, q.freq, q.emis, q.p0, q.kind = m["metal"], m["rough"], m["bump"], m["freq"], m["emis"], m["p0"], m["kind"]; q.col2[:] = m["col2"]; q.pad[0] = m.get("tex", 0); q.pad[1] = m.get("axes", 0)
        s.h = L.fl_model(P(s.V), len(s.V)-2, P(s.I, C.c_int), P(s.pb, C.c_int), s.n, int(dynamic)); s.xf = np.tile(np.eye(3, 4, dtype=f32), (s.n, 1, 1)); s.vis = np.ones(s.n, np.int32)
    def pose(s, R, t, local=None, vis=None):
        """World pose (R, t camera-relative) times optional per-object local 3x4 matrices."""
        R = np.asarray(R, float); t = np.asarray(t, float); l = local if local is not None else np.tile(np.eye(3, 4), (s.n, 1, 1)); s.xf[:, :, :3] = np.einsum("ij,njk->nik", R, l[:, :, :3]); s.xf[:, :, 3] = np.einsum("ij,nj->ni", R, l[:, :, 3]) + t; s.vis[:] = 1 if vis is None else vis
        L.fl_model_xf(C.c_void_p(s.h), P(s.xf), P(s.vis, C.c_int)); return s
    def reshape(s, o, verts, normals): a, b = s.vb[o], s.vb[o+1]; s.V[a:b] = verts; s.N[a:b] = normals; L.fl_model_rebuild(C.c_void_p(s.h), o)
    def draw(s, fr, c, w, sky, earth, expo=1.0):
        g = Geo(); g.V, g.N, g.P0, g.I, g.mid, g.pbase, g.xf = (a.ctypes.data for a in (s.V, s.N, s.P0, s.I, s.mid, s.pb, s.xf)); g.mats = C.addressof(s.mats); g.UV = s.UV.ctypes.data if s.UV is not None else None; tp = (C.c_void_p*max(len(s.tn), 1))(*[C.addressof(tex(n)) for n in s.tn]); g.texs = C.addressof(tp); return L.fl_model_draw(C.byref(c), C.c_void_p(s.h), C.byref(g), C.byref(w), C.byref(sky), C.byref(earth if earth is not None else sky), *fr.ch, C.c_float(expo))
OPEN = [0.]                                                                        # seconds between two such samples, 0 when there is only one
SUB = [0, 1]                                                                       # which shutter sample of how many is being drawn (see film.compose)
def world(sun, sunI=3.0, sunc=(1, 0.97, 0.92), sunr=0.0047, spp=6, frame=0, fill=(0, 0, 0), skyk=0.0, lobes=(), Ec=None, EM=None, Eamb=1.0, bounces=1, lamps=(), smin=2):
    i, n = SUB
    if n > 1: spp, smin, frame = max(2, -(-spp*5//(4*n))), 1, i                     # the shutter samples share the smoothing work
    w = World(); w.smin = max(1, min(smin, spp)); w.bounces = bounces; w.sun[:] = norm(sun); w.sunI = sunI; w.sunc[:] = sunc; w.sunr = sunr; w.spp = spp; w.frame = frame; w.fill[:] = fill; w.skyk = skyk; w.skyM[:] = np.eye(3).ravel(); w.Er = 6371.
    if Ec is not None: w.Ec[:] = Ec; w.EM[:] = np.asarray(EM).ravel(); w.Eon = 1; w.Eamb = Eamb
    w.nlobe = len(lobes); w.nlamp = len(lamps)
    for q, (p, r, col) in zip(w.lamps, lamps): q.pos[:] = p; q.rad = r; q.col[:] = col
    for q, (d, sh, col) in zip(w.lobes, lobes): q.dir[:] = norm(d); q.sharp = sh; q.col[:] = col
    return w
