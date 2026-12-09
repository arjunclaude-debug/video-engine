"""Regional map renderer (equirectangular, supersampled) for South Asia / Kashmir."""
import json, math
import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080
COSL = math.cos(math.radians(31))
D = "/home/claude/sindoor/data/"

OCEAN = (11, 16, 26)
LAND = (30, 34, 42)
LAND_FOCUS = (42, 46, 56)
BORDER = (96, 102, 118)
LOC = (235, 180, 80)
RIVER = (70, 135, 205)
GRID = (22, 28, 40)

FOCUS = {"India", "Pakistan"}
_c = json.load(open(D + "ne_50m_admin_0_countries.geojson"))
COUNTRIES = []
for f in _c["features"]:
    n = f["properties"]["NAME"]
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = []
    for p in polys:
        arr = np.array(p[0])
        if arr[:, 0].max() < 40 or arr[:, 0].min() > 110 or arr[:, 1].max() < 0 or arr[:, 1].min() > 50: continue
        rings.append(arr)
    if rings: COUNTRIES.append((n, rings))

_r = json.load(open(D + "ne_50m_rivers_lake_centerlines.geojson"))
RIVERS = []
for f in _r["features"]:
    n = f["properties"].get("name") or ""
    if n not in ("Indus", "Chenab", "Sutlej"): continue
    g = f["geometry"]
    for c in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
        RIVERS.append((n, np.array(c)))

def _loc_line():
    ind = max([r for n, rs in COUNTRIES if n == "India" for r in rs], key=len)
    pak = np.vstack([r for n, rs in COUNTRIES if n == "Pakistan" for r in rs])
    runs, cur = [], []
    for p in ind:
        near = np.min(np.hypot(pak[:, 0] - p[0], pak[:, 1] - p[1])) < 0.08
        if near and p[1] > 32.45 and p[0] < 77.9:
            cur.append(p)
        else:
            if len(cur) > 3: runs.append(np.array(cur))
            cur = []
    if len(cur) > 3: runs.append(np.array(cur))
    return runs
LOC_RUNS = _loc_line()

class Cam:
    def __init__(self, lon, lat, ppd): self.lon, self.lat, self.ppd = lon, lat, ppd
    def xy(self, lon, lat, s=1):
        return ((W / 2 + (lon - self.lon) * self.ppd * COSL) * s, (H / 2 - (lat - self.lat) * self.ppd) * s)
    def arr(self, a, s=1):
        return np.stack([(W / 2 + (a[:, 0] - self.lon) * self.ppd * COSL) * s, (H / 2 - (a[:, 1] - self.lat) * self.ppd) * s], 1)
    def lerp(self, o, f):
        # zoom interpolated in log space for natural motion
        z = math.exp(math.log(self.ppd) + (math.log(o.ppd) - math.log(self.ppd)) * f)
        return Cam(self.lon + (o.lon - self.lon) * f, self.lat + (o.lat - self.lat) * f, z)

def cam_path(t, keys):
    from engine import ease_io
    if t <= keys[0][0]: return keys[0][1]
    for (t0, c0), (t1, c1) in zip(keys, keys[1:]):
        if t <= t1: return c0.lerp(c1, ease_io((t - t0) / (t1 - t0)))
    return keys[-1][1]

def draw_map(cam, rivers=0.0, loc=1.0, highlight=None, dim=1.0, t=0.0):
    S = 2
    img = Image.new("RGB", (W * S, H * S), OCEAN)
    d = ImageDraw.Draw(img)
    # graticule
    step = 1 if cam.ppd > 150 else 5
    for lon in range(40, 111, step):
        x, _ = cam.xy(lon, 0, S)
        if 0 <= x <= W * S: d.line((x, 0, x, H * S), fill=GRID, width=S)
    for lat in range(0, 51, step):
        _, y = cam.xy(0, lat, S)
        if 0 <= y <= H * S: d.line((0, y, W * S, y), fill=GRID, width=S)
    for n, rings in COUNTRIES:
        col = LAND_FOCUS if n in FOCUS else LAND
        if highlight and n in highlight: col = highlight[n]
        col = tuple(int(c * dim) for c in col)
        for r in rings:
            P = cam.arr(r, S)
            if P[:, 0].max() < -50 or P[:, 0].min() > W * S + 50 or P[:, 1].max() < -50 or P[:, 1].min() > H * S + 50: continue
            pts = [tuple(p) for p in P]
            d.polygon(pts, fill=col)
            d.line(pts + [pts[0]], fill=tuple(int(c * dim) for c in BORDER), width=max(2, int(1.4 * S)))
    if rivers > 0:
        rc = tuple(int(OCEAN[i] + (RIVER[i] - OCEAN[i]) * rivers) for i in range(3))
        for n, a in RIVERS:
            P = cam.arr(a, S)
            d.line([tuple(p) for p in P], fill=rc, width=int(3 * S))
    if loc > 0:
        lc = tuple(int(LAND_FOCUS[i] + (LOC[i] - LAND_FOCUS[i]) * loc) for i in range(3))
        for run in LOC_RUNS:
            P = cam.arr(run, S)
            # dashed
            acc = 0.0; on = True; seg = []
            for k in range(len(P) - 1):
                a, b = P[k], P[k + 1]
                L = float(np.hypot(*(b - a)))
                if on: d.line((a[0], a[1], b[0], b[1]), fill=lc, width=int(3.2 * S))
                acc += L
                if acc > 14 * S: acc = 0; on = not on
    return img.reduce(S)
