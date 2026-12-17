import math
"""Flow mode: a still map that changes on the spoken word.

The camera holds; the map carries the motion. Each scene may list beats:
    {"at": "Maan", "do": "fill", "id": "south", "region": {...}, "color": "#ce1126"}
"at" is a word of that scene's line (prefix, case and suffix ignored) or seconds
from the scene start. Elements stay on the map until a "remove" beat fades them.
"""
import re
import numpy as np
import skia as sk
from math import exp, pi, atan2, cos, sin
from art import S, cl, color, pen, font, spring, W, Y

TR = str.maketrans("İIŞĞÜÖÇÂ", "iışğüöçâ")


def norm(w):
    return re.sub(r"[^\wçğıöşüâ]", "", w.translate(TR).lower()).split("'")[0]


def hexcol(v, d=0xCE1126):
    if isinstance(v, int):
        return v
    return int(str(v).lstrip("#"), 16) if v else d


def clip(poly, axis, val, less):
    out = []
    for k in range(len(poly)):
        a, b = poly[k - 1], poly[k]
        ia, ib = (a[axis] < val) == less, (b[axis] < val) == less
        if ia != ib:
            u = (val - a[axis]) / (b[axis] - a[axis])
            out.append(a + (b - a) * u)
        if ib:
            out.append(b)
    return np.array(out) if out else np.zeros((0, 2))


def region(spec, land):
    """A region: a country, optionally cut by lat/lon half-planes, or a raw polygon."""
    if "poly" in spec:
        return [np.array(spec["poly"], "f8")]
    out = []
    for p in land(spec["country"])[:12]:
        for ax, op, v in spec.get("clip", []):
            if len(p) < 3:
                break
            p = clip(p, 0 if ax == "lon" else 1, v, op == "<")
        if len(p) >= 3:
            out.append(p)
    return out


def dense(pts, n=90):
    pts = np.array(pts, "f8")
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    g = np.linspace(0, seg[-1], n)
    return np.c_[np.interp(g, seg, pts[:, 0]), np.interp(g, seg, pts[:, 1])]


class Flow:
    """Mixin for Story: resolves beats to times and draws the live elements."""

    def flow_setup(self, land):
        self.words = [(t, norm(w)) for g in self.caps for t, w in g]
        ends = [*self.hits[1:], self.duration]
        self.items, self.years, self.yr = {}, self.j.get("timeline"), []
        self.beat_times = []
        for i, s in enumerate(self.j["scenes"]):
            for b in s.get("beats", []):
                at = b.get("at", 0)
                if isinstance(at, (int, float)):
                    t0 = self.hits[i] + at
                else:
                    key, nth = norm(at), b.get("nth", 0)
                    hit = [t for t, w in self.words if self.hits[i] - 0.05 <= t < ends[i] and w.startswith(key)]
                    if len(hit) <= nth:
                        raise ValueError(f"beat word not found in scene {i + 1}: {at!r}")
                    t0 = hit[nth]
                t0 += b.get("delay", 0)
                self.beat_times.append(t0)
                do = b["do"]
                if do == "remove":
                    for k in b["ids"]:
                        self.items[k]["t1"] = t0
                    continue
                if do == "year":
                    self.yr.append((t0, b["value"]))
                    continue
                e = dict(b, t0=t0, t1=1e9)
                if do == "fill":
                    e["parts"] = region(b["region"], land)
                self.items[b.get("id", f"_{len(self.items)}")] = e

    def gaps(self):
        marks = sorted({0, *self.hits, *self.beat_times, self.duration})
        return [(round(a, 1), round(b - a, 1)) for a, b in zip(marks, marks[1:]) if b - a > 5]

    # ---------- drawing ----------
    def screen(self, pts, alt=0.0):
        pts = np.asarray(pts, "f8")
        return self.poly(pts[:, 0], pts[:, 1], alt)

    def flow_draw(self, t, layer):
        for e in sorted(self.items.values(), key=lambda e: e.get("z", 0)):
            if e.get("layer", "map" if e["do"] == "fill" else "top") != layer:
                continue
            d = t - e["t0"]
            if d <= 0:
                continue
            a = cl(d / 0.3) * (1 - cl((t - e["t1"]) / 0.5))
            if a <= 0:
                continue
            getattr(self, "fx_" + e["do"])(e, d, a)
        if layer == "top" and self.years and self.yr and t >= self.yr[0][0]:
            self.timeline(t)
        if layer == "top" and self.j.get("note") and any(t >= e["t0"] for e in self.items.values() if e.get("note")):
            self.text(self.j["note"], 540, 1262, 30, 0xFFFFFF, 1, 0.75, 900)

    def fx_fill(self, e, d, a):
        col = hexcol(e.get("color"))
        flash = exp(-d * 3.5)
        for p in e["parts"]:
            xy, ok = self.screen(p, 1.5 / self.r)
            if ok.mean() < 0.5 and getattr(self.v, "lon", None) is not None:   # close-ups: cut the shape to the view first
                w = math.degrees(1.5 * 1920 / self.v.r)
                for ax, c in ((0, self.v.lon), (1, self.v.lat)):
                    if len(p) >= 3:
                        p = clip(clip(p, ax, c - w, False), ax, c + w, True)
                if len(p) < 3:
                    continue
                xy, ok = self.screen(p, 1.5 / self.r)
            if ok.mean() < 0.5:
                continue
            path = sk.Path()
            path.addPoly(list(map(tuple, xy.tolist())), True)
            self.c.drawPath(path, pen(col, a * (e.get("alpha", 0.62) + 0.3 * flash)))
            self.c.drawPath(path, pen(0xFFFFFF, a * (0.85 + 0.15 * flash), 3.2 + 5 * flash))
            if e.get("hatch"):
                self.c.save()
                self.c.clipPath(path, doAntiAlias=True)
                for x in range(-1920, 1920, 26):
                    self.c.drawLine(x, 0, x + 1920, 1920, pen(0xFFFFFF, a * 0.35, 4))
                self.c.restore()

    def _line(self, e, d, a, head=False):
        pts = dense(e["points"])
        xy, ok = self.screen(pts, 2 / self.r)
        p = S(d, 0, e.get("dur", 0.9))
        n = max(2, int(round(p * len(xy))))
        xy = xy[:n][ok[:n]]
        if len(xy) < 2:
            return
        col = hexcol(e.get("color"), Y)
        path = sk.Path()
        path.addPoly(list(map(tuple, xy.tolist())), False)
        glow = pen(col, a * 0.55, 22, 12)
        core = pen(col, a, e.get("w", 8))
        if e.get("dash"):
            core.setPathEffect(sk.DashPathEffect.Make([30, 18], -d * 60))
        self.c.drawPath(path, glow)
        self.c.drawPath(path, pen(0xFFFFFF, a * 0.9, e.get("w", 8) + 6) if not e.get("dash") else pen(0x000000, 0))
        self.c.drawPath(path, core)
        x, y = xy[-1]
        if p < 1:
            self.c.drawCircle(x, y, 16, pen(0xFFFFFF, a * 0.9, 0, 8))
        if head and p > 0.85:
            (x0, y0), k = xy[max(0, len(xy) - 6)], S(p, 0.85, 0.15)
            ang = atan2(y - y0, x - x0)
            L = 46 * k
            tri = sk.Path()
            tri.moveTo(x + cos(ang) * L * 0.6, y + sin(ang) * L * 0.6)
            tri.lineTo(x + cos(ang + 2.4) * L, y + sin(ang + 2.4) * L)
            tri.lineTo(x + cos(ang - 2.4) * L, y + sin(ang - 2.4) * L)
            tri.close()
            self.c.drawPath(tri, pen(0xFFFFFF, a, 6))
            self.c.drawPath(tri, pen(col, a))

    def fx_line(self, e, d, a):
        self._line(e, d, a)

    def fx_arrow(self, e, d, a):
        self._line(e, d, a, head=True)

    def anchor(self, e):
        if "xy" in e:
            return e["xy"]
        xy, ok = self.screen([e["pt"]], 3 / self.r)
        return xy[0][0] + e.get("dx", 0), xy[0][1] + e.get("dy", 0)

    def fx_stamp(self, e, d, a):
        x, y = self.anchor(e)
        k = 1 + 0.9 * exp(-d * 14) if d < 0.5 else 1
        col = hexcol(e.get("color"), 0xE0242B)
        sz = e.get("size", 64)
        f = font(e["text"], sz, 2)
        w = f.measureText(e["text"])
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(e.get("rot", -9))
        self.c.scale(k, k)
        r = sk.Rect.MakeLTRB(-w / 2 - 22, -sz * 0.72, w / 2 + 22, sz * 0.62)
        self.c.drawRoundRect(r, 10, 10, pen(0xFFFFFF, a * 0.92))
        self.c.drawRoundRect(r, 10, 10, pen(col, a, 7))
        self.c.drawString(e["text"], -w / 2, sz * 0.32, f, pen(col, a))
        self.c.restore()

    def fx_ring(self, e, d, a):
        x, y = self.anchor(e)
        rx, ry = e.get("rx", 120), e.get("ry", 90)
        p = S(d, 0, 0.7)
        path = sk.Path()
        path.addArc(sk.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), -100, 350 * p)
        col = hexcol(e.get("color"), 0xFFFFFF)
        self.c.drawPath(path, pen(col, a * 0.5, 14, 8))
        self.c.drawPath(path, pen(col, a, 6))

    def fx_cross(self, e, d, a):
        x, y = self.anchor(e)
        L, col = e.get("size", 48), hexcol(e.get("color"), 0xE0242B)
        for k, (sx, sy) in enumerate(((1, 1), (1, -1))):
            p = S(d, 0.12 * k, 0.2)
            if p <= 0:
                continue
            x0, y0 = x - sx * L, y - sy * L
            x1, y1 = x0 + 2 * sx * L * p, y0 + 2 * sy * L * p
            self.c.drawLine(x0, y0, x1, y1, pen(0xFFFFFF, a, 24))
            self.c.drawLine(x0, y0, x1, y1, pen(col, a, 14))

    def timeline(self, t):
        ys = self.years["years"]
        y0, x0, x1 = self.years.get("y", 440), 150, 930
        X = lambda v: x0 + (x1 - x0) * float(np.interp(v, ys, np.linspace(0, 1, len(ys))))   # even ticks, readable labels
        a = cl((t - self.yr[0][0]) / 0.4)
        v = self.yr[0][1]
        for tk, val in self.yr[1:]:
            if t >= tk:
                v = v + (val - v) * S(t, tk, 0.7) if t < tk + 0.7 else val
        self.c.drawRoundRect(sk.Rect.MakeLTRB(x0, y0 - 5, x1, y0 + 5), 5, 5, pen(0xFFFFFF, a * 0.35))
        self.c.drawRoundRect(sk.Rect.MakeLTRB(x0, y0 - 5, X(v), y0 + 5), 5, 5, pen(Y, a))
        for yv in ys:
            on = yv <= v + 0.01
            self.c.drawCircle(X(yv), y0, 11 if on else 8, pen(Y if on else 0xFFFFFF, a * (1 if on else 0.6)))
            f = font(str(yv), 30, 2)
            self.c.drawString(str(yv), X(yv) - f.measureText(str(yv)) / 2, y0 + 50, f, pen(0xFFFFFF, a * (1 if on else 0.55)))
        self.c.drawCircle(X(v), y0, 18, pen(Y, a * 0.5, 0, 9))
