"""Lettering as light: strings are set in OFL typefaces, packed into one texture and hung in the scene as sprites."""
from stage import *
import json
FONTS = {"jost": "jost/package/files/jost-latin-{w}-normal.woff2", "corm": "cormorant-garamond/package/files/cormorant-garamond-latin-{w}-normal.woff2", "cormi": "cormorant-garamond/package/files/cormorant-garamond-latin-{w}-italic.woff2"}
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
    for ch, q in zip(txt, pos): d.text((q, m), ch, font=F, fill=255)
    return np.asarray(im, np.float32)/255., (m, asc, desc, px)
class Type:
    """Atlas of named lines. show() hangs a line at angular offsets (degrees right/up) from a direction in the camera frame."""
    def __init__(s, name, items, W=8192):
        s.rect = {}; ims = {}; 
        for k, v in items.items(): ims[k] = line(*v) if isinstance(v, tuple) else line(**v)
        x = y = rh = 0; pl = {}
        for k in sorted(ims, key=lambda k: -ims[k][0].shape[0]):
            h, w = ims[k][0].shape
            if x+w+8 > W: x = 0; y += rh+8; rh = 0
            pl[k] = (x, y); x += w+8; rh = max(rh, h)
        H = 1 << int(math.ceil(math.log2(y+rh+8))); T = np.zeros((H, W), np.float32)
        for k, (x, y) in pl.items(): a = ims[k][0]; h, w = a.shape; T[y:y+h, x:x+w] = a; s.rect[k] = ((x+.5)/W, (y+.5)/H, (x+w-.5)/W, (y+h-.5)/H, w/ims[k][1][3], h/ims[k][1][3])
        v = np.where(T <= .0031308, T*12.92, 1.055*np.maximum(T, 1e-9)**(1/2.4)-.055); t = np.empty((H, W, 4), np.uint8); t[..., :3] = (np.clip(v, 0, 1)*255+.5).astype(np.uint8)[..., None]; t[..., 3] = (T*255+.5).astype(np.uint8); fl.make_tex(name, t, 0, force=True); s.T = fl.tex(name)
    def show(s, fr, look, up, key, x=0.0, y=0.0, size=2.0, a=1.0, rgb=(1, 1, 1), align="c", glow=0.0, over=1.0, spread=1.0):
        """size: em height in degrees. The line keeps its true shape on the dome because it hangs on a plane facing the viewer."""
        if a <= 0.002: return
        f = norm(look); r = norm(np.cross(f, up)); u = np.cross(r, f); u0, v0, u1, v1, w, h = s.rect[key]; em = math.radians(size); wd, hd = w*em*spread, h*em; X = math.radians(x)+(0 if align == "c" else wd/2 if align == "l" else -wd/2); d = norm(f*math.cos(X)*math.cos(math.radians(y))+r*math.sin(X)*math.cos(math.radians(y))+u*math.sin(math.radians(y))); r2 = norm(np.cross(d, u)); u2 = np.cross(r2, d); q = np.zeros(1, fl.SPR); q["c"] = d; q["ex"] = r2*wd/2; q["ey"] = u2*hd/2; q["uv"] = (u0, v0, u1, v1); q["rgb"] = np.array(rgb)*a; q["alpha"] = a*over
        fr.sprites(s._cam, q, s.T)
    def on(s, cam): s._cam = cam; return s
