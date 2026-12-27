import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prep_misc import *
import cv2, tifffile
def moon():
    c = tifffile.imread(A+"moon/color_16k.tif"); c = c[..., :3] if c.ndim == 3 else np.repeat(c[..., None], 3, 2); c = cv2.resize(c, (8192, 4096), interpolation=cv2.INTER_AREA); c = c.astype(f32)/(65535. if c.dtype == np.uint16 else 255.); c = c/np.percentile(c, 99.7); g = c.mean(-1, keepdims=True); c = g+(c-g)*.8; fl.make_tex("moon", (np.clip(c, 0, 1)*255+.5).astype(np.uint8), 0, wrap=True, force=True)
    h = tifffile.imread(A+"moon/ldem_64.tif").astype(f32); h = cv2.resize(h, (12288, 6144), interpolation=cv2.INTER_AREA); H, W = h.shape; km = 1.0 if abs(h).max() < 50 else .001; h = h*km; dy = math.pi*1737.4/H; lat = (90-(np.arange(H)+.5)/H*180)*D2R; dx = (2*math.pi*1737.4/W)*np.maximum(np.cos(lat), .05)[:, None]; gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*dx); gy = -(np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*dy); S = .5; fl.make_tex("moon_n", np.dstack([np.clip(gx/S*.5+.5, 0, 1), np.clip(gy/S*.5+.5, 0, 1)]).astype(f32), 2, wrap=True, force=True); print("moon", c.shape, h.min(), h.max())
moon()
