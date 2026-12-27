"""Fetch real satellite imagery from NASA GIBS (VIIRS corrected reflectance, Black Marble night lights) and build the Earth textures."""
import sys, os, subprocess, numpy as np, cv2; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine")); import fl, joins
from concurrent.futures import ThreadPoolExecutor
D = fl.SCR + "/assets/earth/t"; D2 = fl.SCR + "/assets/earth/n20"; os.makedirs(D, exist_ok=True); os.makedirs(D2, exist_ok=True)
VI, VJ, BM = "VIIRS_SNPP_CorrectedReflectance_TrueColor", "VIIRS_NOAA20_CorrectedReflectance_TrueColor", "VIIRS_Black_Marble"
PHASE = {"2020-04-21": -7.545, "2021-12-25": -9.252}                                # where the passes of that day meet (degrees), fitted to the pictures: see joins.py
SETS = {  # name: layer, date, lon0, lat0, lon1, lat1, degrees per pixel, tile size
    "day_apr": (VI, "2020-04-21", -180, -90, 180, 90, 360/16384, 4096), "day_dec": (VI, "2021-12-25", -180, -90, 180, 90, 360/16384, 4096), "night": (BM, "2016-01-01", -180, -90, 180, 90, 360/16384, 4096),
    "reg_gulf": (VI, "2020-04-21", -98.24, 13.6, -67.52, 39.2, 0.0025, 4096), "reg_aden": (VI, "2021-12-25", 35.0, -2.0, 65.72, 23.6, 0.0025, 4096), "reg_guiana": (VI, "2021-12-25", -64.0, -6.24, -43.52, 14.24, 0.0025, 4096), "nreg_gulf": (BM, "2016-01-01", -104.0, 8.0, -65.68, 43.0, 0.00428, 4096)}
def fetch(a):
    p, lay, t, bb, w, h = a
    for k in range(5):
        if os.path.exists(p) and cv2.imread(p) is not None: return True
        subprocess.run(["curl", "-sS", "-m", "240", "-G", "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi", "-d", "SERVICE=WMS", "-d", "REQUEST=GetMap", "-d", "VERSION=1.3.0", "-d", "CRS=EPSG:4326", "-d", "STYLES=", "-d", "LAYERS="+lay, "-d", "TIME="+t, "-d", "BBOX=%.6f,%.6f,%.6f,%.6f" % bb, "-d", f"WIDTH={w}", "-d", f"HEIGHT={h}", "-d", "FORMAT=image/jpeg", "-o", p])
    print("FAILED", p); return False
def mosaic(n, lay, d):
    _, t, lo0, la0, lo1, la1, dpp, T = SETS[n]; W, H = int(round((lo1-lo0)/dpp)), int(round((la1-la0)/dpp)); jobs = []
    for y in range(0, H, T):
        for x in range(0, W, T): w, h = min(T, W-x), min(T, H-y); jobs.append((f"{d}/{n}_{y}_{x}.jpg", lay, t, (la1-(y+h)*dpp, lo0+x*dpp, la1-y*dpp, lo0+(x+w)*dpp), w, h))
    with ThreadPoolExecutor(6) as ex: ok = list(ex.map(fetch, jobs))
    if not all(ok): return None
    im = np.zeros((H, W, 3), np.uint8)
    for j in jobs: y, x = map(int, j[0][:-4].split("_")[-2:]); im[y:y+j[5], x:x+j[4]] = cv2.imread(j[0])[..., ::-1]
    return im
def build(n):
    lay, t, lo0, la0, lo1, la1, dpp, T = SETS[n]; im = mosaic(n, lay, D)
    if im is None: return
    H, W = im.shape[:2]
    if lay == VI:                                                                           # passes meet along straight lines: cover those with the sister satellite's view of the same day
        other = mosaic(n, VJ, D2); joins.heal(im, other, (lo0, la0, lo1, la1), PHASE[t], lat=(max(-58, la0+.02), min(61, la1-.02))); del other
    if n.startswith("day"):  # polar night has no daylight imagery: continue the last lit row
        for rows in (range(H//2, H), range(H//2, -1, -1)):
            last = None
            for y in rows:
                k = im[y].max(1) > 6
                if last is not None: im[y][~k] = last[~k]
                last = im[y].copy()
    fl.make_tex(n+"_new", im, 0, wrap=n.startswith(("day", "night")), force=True); [os.replace(f"{fl.TEXD}/{n}_new{e}", f"{fl.TEXD}/{n}{e}") for e in (".bin", ".bin.json")]; cv2.imwrite(f"{fl.SCR}/thumbs/e_{n}.jpg", cv2.resize(im, (900, int(900*H/W)), interpolation=cv2.INTER_AREA)[..., ::-1]); print(n, W, H, "done", flush=True)
for n in (sys.argv[1:] or SETS): build(n)
