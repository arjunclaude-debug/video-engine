"""Globe engine: continents as rigid blocks on a sphere, drawn in orthographic projection."""
import json, math
from .paths import DATA as DATAD
import numpy as np
from PIL import Image, ImageDraw

DATA = str(DATAD / "ne_110m_admin_0_countries.geojson")

INDIA = {"India", "Pakistan", "Nepal", "Bhutan", "Bangladesh", "Sri Lanka"}
ARABIA = {"Saudi Arabia", "Yemen", "Oman", "United Arab Emirates", "Qatar", "Kuwait", "Jordan", "Israel", "Palestine"}
AUSTRALIA = {"Australia", "Papua New Guinea"}
SKIP = {"Fiji", "New Caledonia", "New Zealand", "Solomon Is.", "Vanuatu", "Fr. S. Antarctic Lands", "Madagascar"}

def ll2v(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=-1)

def v2ll(v):
    return math.degrees(math.asin(max(-1, min(1, v[2])))), math.degrees(math.atan2(v[1], v[0]))

def rot_axis(axis, ang):
    axis = axis / np.linalg.norm(axis)
    x, y, z = axis; c, s = math.cos(ang), math.sin(ang); C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s],
                     [y*x*C + z*s, c + y*y*C, y*z*C - x*s],
                     [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])

def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    ax = np.cross(a, b); s = np.linalg.norm(ax)
    if s < 1e-9: return np.eye(3)
    return rot_axis(ax, math.atan2(s, float(np.dot(a, b))))

def slerp(a, b, f):
    d = float(np.clip(np.dot(a, b), -1, 1)); om = math.acos(d)
    if om < 1e-9: return a
    return (math.sin((1 - f) * om) * a + math.sin(f * om) * b) / math.sin(om)

def densify(ring, step=2.0):
    out = []
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / step))
        for k in range(n):
            out.append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n))
    out.append(ring[-1])
    return out

def load_blocks():
    d = json.load(open(DATA))
    blocks = {k: [] for k in ["india", "madagascar", "africa", "antarctica", "australia", "samerica", "namerica", "eurasia"]}
    for f in d["features"]:
        p = f["properties"]; name, cont = p["NAME"], p["CONTINENT"]
        if name in INDIA: b = "india"
        elif name == "Madagascar": b = "madagascar"
        elif name in ARABIA or cont == "Africa": b = "africa"
        elif cont == "Antarctica": b = "antarctica"
        elif name in AUSTRALIA: b = "australia"
        elif name in SKIP: continue
        elif cont == "South America": b = "samerica"
        elif cont == "North America": b = "namerica"
        elif cont in ("Asia", "Europe"): b = "eurasia"
        else: continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            ring = poly[0]
            ring = densify(ring)
            arr = np.array(ring)
            blocks[b].append(ll2v(arr[:, 1], arr[:, 0]))
    return blocks

class Track:
    """Keyframes: {age_Ma: (lat, lon, spin_deg)} for where the block's reference point sits."""
    def __init__(self, ref, keys):
        self.ref = ll2v(*ref)
        self.ages = sorted(keys)
        self.keys = {a: (ll2v(k[0], k[1]), k[2]) for a, k in keys.items()}
    def matrix(self, age):
        ages = self.ages
        if age <= ages[0]: v, sp = self.keys[ages[0]]
        elif age >= ages[-1]: v, sp = self.keys[ages[-1]]
        else:
            for i in range(len(ages) - 1):
                a0, a1 = ages[i], ages[i + 1]
                if a0 <= age <= a1:
                    f = (age - a0) / (a1 - a0)
                    v0, s0 = self.keys[a0]; v1, s1 = self.keys[a1]
                    v = slerp(v0, v1, f); sp = s0 + (s1 - s0) * f
                    break
        # spin about the reference point, then carry it to its target
        return rot_between(self.ref, v) @ rot_axis(self.ref, math.radians(sp))
    def point(self, age, ll):
        return self.matrix(age) @ ll2v(*ll)

class Camera:
    def __init__(self, lat, lon, R, cx, cy):
        self.lat, self.lon, self.R, self.cx, self.cy = lat, lon, R, cx, cy
    def basis(self):
        c = ll2v(self.lat, self.lon)
        east = np.array([-math.sin(math.radians(self.lon)), math.cos(math.radians(self.lon)), 0.0])
        north = np.cross(c, east)
        return c, east, north
    def project(self, V, clamp=True):
        c, e, n = self.basis()
        z = V @ c; x = V @ e; y = V @ n
        if clamp:
            back = z < 0
            if np.any(back):
                r = np.sqrt(x[back] ** 2 + y[back] ** 2) + 1e-9
                x = x.copy(); y = y.copy()
                x[back] /= r; y[back] /= r
        return np.stack([self.cx + x * self.R, self.cy - y * self.R], axis=-1), z
    def lerp(self, other, f):
        return Camera(self.lat + (other.lat - self.lat) * f, self.lon + (other.lon - self.lon) * f,
                      self.R + (other.R - self.R) * f, self.cx + (other.cx - self.cx) * f,
                      self.cy + (other.cy - self.cy) * f)
