"""Lettering as light: strings are set in OFL typefaces, packed into one texture and hung in the scene as sprites."""
from stage import *
import json, cv2
FONTS = {"jost": "jost/package/files/jost-latin-{w}-normal.woff2", "corm": "cormorant-garamond/package/files/cormorant-garamond-latin-{w}-normal.woff2", "cormi": "cormorant-garamond/package/files/cormorant-garamond-latin-{w}-italic.woff2"}
try: from PIL import features as _f; RAQM = _f.check("raqm")
except Exception: RAQM = False
def ttf(key, w):
    p = f"{fl.SCR}/assets/fonts/{key}{w}.ttf"
    if not os.path.exists(p):
        from fontTools.ttLib import TTFont
        f = TTFont(f"{fl.SCR}/assets/fonts/npm/"+FONTS[key].format(w=w)); f.flavor = None; f.save(p)
    return p
def line(txt, key="jost", w=300, px=220, track=0.0):
    """One line of text -> coverage image with a soft margin; track = letterspacing in ems."""
    from PIL import Image, ImageFont, ImageDraw
    F = ImageFont.truetype(ttf(key, w), px); asc, desc = F.getmetrics(); m = px//4; x = float(m); pos = []
    for i, ch in enumerate(txt): pos.append(x); k = F.getlength(txt[i:i+2])-F.getlength(txt[i+1:i+2]) if i+1 < len(txt) else F.getlength(ch); x += k+track*px
    W = int(x-track*px+m)+2; im = Image.new("L", (W, asc+desc+2*m), 0); d = ImageDraw.Draw(im)
    ft = ["lnum"] if RAQM and key.startswith("corm") else None      # modern, full-height numerals
    for ch, q in zip(txt, pos): d.text((q, m), ch, font=F, fill=255, features=ft)
    return np.asarray(im, np.float32)/255., (m, asc, desc, px)
class Type:
    """Atlas of named lines. show() hangs a line at angular offsets (degrees right/up) from a direction in the camera frame."""
    def __init__(s, name, items, W=8192):
        s.rect = {}; ims = {}; 
        for k, v in items.items(): ims[k] = line(*v) if isinstance(v, tuple) else line(**v)
        for k in list(ims):      # a soft shadow in the shape of the words, small and blurred, so they read over stars and bright gas
            a, (m, asc, desc, px) = ims[k]; q = 8; p_ = px; b = np.pad(a, p_); h, w = (b.shape[0]//q)*q, (b.shape[1]//q)*q; b = b[:h, :w].reshape(h//q, q, w//q, q).mean((1, 3)); b = cv2.GaussianBlur(b, (0, 0), px*.17/q)*.6+cv2.GaussianBlur(b, (0, 0), px*.42/q)*.9; b = 1-np.exp(-b*3.4); e = np.minimum(np.minimum(np.arange(b.shape[0]), np.arange(b.shape[0])[::-1])[:, None], np.minimum(np.arange(b.shape[1]), np.arange(b.shape[1])[::-1])[None]); ims[k+"~"] = (b*np.clip(e/5., 0, 1), (m, asc, desc, px/q))
        x = y = rh = 0; pl = {}
        for k in sorted(ims, key=lambda k: -ims[k][0].shape[0]):
            h, w = ims[k][0].shape
            if x+w+8 > W: x = 0; y += rh+8; rh = 0
            pl[k] = (x, y); x += w+8; rh = max(rh, h)
        H = 1 << int(math.ceil(math.log2(y+rh+8))); T = np.zeros((H, W), np.float32)
        for k, (x, y) in pl.items(): a = ims[k][0]; h, w = a.shape; T[y:y+h, x:x+w] = a; s.rect[k] = ((x+.5)/W, (y+.5)/H, (x+w-.5)/W, (y+h-.5)/H, w/ims[k][1][3], h/ims[k][1][3])
        v = np.where(T <= .0031308, T*12.92, 1.055*np.maximum(T, 1e-9)**(1/2.4)-.055); t = np.empty((H, W, 4), np.uint8); t[..., :3] = (np.clip(v, 0, 1)*255+.5).astype(np.uint8)[..., None]; t[..., 3] = (T*255+.5).astype(np.uint8); fl.make_tex(name, t, 0, force=True); s.T = fl.tex(name)
    def show(s, fr, look, up, key, x=0.0, y=0.0, size=2.0, a=1.0, rgb=(1, 1, 1), align="c", over=1.0, spread=1.0, shade=.62, az=True, face=.35, under=None, dy=0.):
        """size: em height in degrees. x, y: degrees right of and above the direction 'look'.
        Flat screens: the line lies parallel to the picture's edges. Dome: parallel to the horizon of the theatre, turned a little towards people who face the front
        (face: 0 = level where it hangs, 1 = level for a viewer facing front); az=False: square to 'look'."""
        if a <= 0.002: return None
        c = s._cam; u0, v0, u1, v1, w, h = s.rect[key]; em = math.radians(size); wd, hd = w*em*spread, h*em; al = {"c": 0, "l": wd/2, "r": -wd/2}[align]; f = norm(look); X, Y = math.radians(x), math.radians(y)
        if under is not None: d, r2, u2 = under; d = d+u2*math.radians(dy)+r2*al      # a second line, hung below the first
        elif c.proj == 0: F, r2, u2 = (np.array(v[:], float) for v in (c.fwd, c.right, c.up)); p = f/max(f@F, 1e-3); d = F+r2*(p@r2+math.tan(X)+al)+u2*(p@u2+math.tan(Y))
        elif az:
            Z = np.array(c.fwd[:], float); e = math.asin(max(-1, min(1, f@Z))); h0 = norm(f-Z*(f@Z)); r0 = np.cross(h0, Z); X += al/max(math.cos(e+Y), .2); d = math.cos(e+Y)*(h0*math.cos(X)+r0*math.sin(X))+math.sin(e+Y)*Z; R = np.array(c.right[:], float); r2 = norm(norm(np.cross(d, Z))*(1-face)+norm(R-d*(R@d))*face); u2 = np.cross(r2, d)
        else: r = norm(np.cross(f, up)); u = np.cross(r, f); X += al; d = norm(f*math.cos(X)*math.cos(Y)+r*math.sin(X)*math.cos(Y)+u*math.sin(Y)); r2 = norm(np.cross(d, u)); u2 = np.cross(r2, d)
        q = np.zeros(1, fl.SPR); q["c"] = d; q["ex"] = r2*wd/2; q["ey"] = u2*hd/2; q["uv"] = (u0, v0, u1, v1); q["rgb"] = np.array(rgb)*a; q["alpha"] = a*over
        if shade > 0: _, _, _, _, w1, h1 = z = s.rect[key+"~"]; b = q.copy(); b["ex"] = r2*w1*em*spread/2; b["ey"] = u2*h1*em/2; b["uv"] = z[:4]; b["rgb"] = 0; b["alpha"] = min(a, 1.)*shade; fr.sprites(c, b, s.T)
        fr.sprites(c, q, s.T); return d-r2*al, r2, u2
    def on(s, cam): s._cam = cam; return s
