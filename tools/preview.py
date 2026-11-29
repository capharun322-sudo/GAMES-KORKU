# -*- coding: utf-8 -*-
"""Panda3D olmadan basit yazilim rasterlestirici ile ic mekan onizlemesi (test amacli)."""
import os, sys, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logic as L, meshbuild as M

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = {}


def tex(name):
    if name not in TEX:
        p = os.path.join(BASE, "assets", name + ".png")
        TEX[name] = np.array(Image.open(p).convert("RGB"), np.float32) / 255 if os.path.exists(p) else None
    return TEX[name]


MATTEX = {"floor_wood": "floor_wood", "floor_tile": "floor_tile", "floor_conc": "floor_conc", "ceiling": "ceiling",
          "wood": "wood", "fabric": "fabric", "stone": "stone", "crate": "crate", "door": "door", "grass": "grass",
          "water": "water", "leaf": "leaf", "wall0": "wallb", "wall1": "wall0", "wall2": "wall1", "wall3": "wall2",
          "wall4": "wall3"}


def render(world, levels_geo, level, pos, heading, pitch=0, size=(640, 400), fov=80, flash=True, extra=()):
    Wd, Hd = size
    f = (Wd / 2) / math.tan(math.radians(fov) / 2)
    hr, pr = math.radians(heading), math.radians(pitch)
    fwd = np.array([-math.sin(hr) * math.cos(pr), math.cos(hr) * math.cos(pr), math.sin(pr)])
    right = np.array([math.cos(hr), math.sin(hr), 0.0])
    up = np.cross(right, fwd)
    cam = np.array(pos, float)
    img = np.zeros((Hd, Wd, 3), np.float32)
    zb = np.full((Hd, Wd), 1e9, np.float32)
    geos = []
    for l in (level - 1, level, level + 1):
        if 0 <= l < len(levels_geo):
            geos += list(levels_geo[l].items())
    geos += list(extra)
    for mat, (V, N, T, C, I) in geos:
        d = V - cam
        dist = np.linalg.norm(d, axis=1)
        dl = d / np.maximum(dist[:, None], 1e-6)
        # vertex isigi (sabit fonksiyonlu boru hatti gibi)
        Ldir = -dl
        diff = np.clip(np.sum(N * Ldir, 1), 0, 1)
        spot = np.clip(np.sum(-Ldir * fwd, 1), 0, 1) ** 14 if flash else 0
        att = 1.0 / (1 + 0.05 * dist + 0.035 * dist ** 2)
        light = 0.05 + (1.6 * diff * spot * att if flash else 0)
        fog = np.exp(-0.05 * dist)
        cam_space = np.stack([np.sum(d * right, 1), np.sum(d * up, 1), np.sum(d * fwd, 1)], 1)
        z = cam_space[:, 2]
        sx = Wd / 2 + cam_space[:, 0] / np.maximum(z, 1e-3) * f
        sy = Hd / 2 - cam_space[:, 1] / np.maximum(z, 1e-3) * f
        tx = tex(MATTEX.get(mat, ""))
        tri = I
        ok = (z[tri] > 0.08).all(1) & (dist[tri].min(1) < 45)
        # arka yuz
        a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
        gn = np.cross(b - a, c - a)
        facing = np.sum(gn * (cam - a), 1) > 0
        ok &= facing
        for t in np.nonzero(ok)[0]:
            i0, i1, i2 = tri[t]
            x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
            minx, maxx = int(max(0, math.floor(min(x0, x1, x2)))), int(min(Wd - 1, math.ceil(max(x0, x1, x2))))
            miny, maxy = int(max(0, math.floor(min(y0, y1, y2)))), int(min(Hd - 1, math.ceil(max(y0, y1, y2))))
            if minx > maxx or miny > maxy:
                continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            xs, ys = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            w0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den
            w1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            zz = 1 / (w0 / z[i0] + w1 / z[i1] + w2 / z[i2])
            # perspektif duzeltmeli ara deger
            pw0, pw1, pw2 = w0 / z[i0] * zz, w1 / z[i1] * zz, w2 / z[i2] * zz
            sub = zb[miny:maxy + 1, minx:maxx + 1]
            m &= zz < sub
            if not m.any():
                continue
            uv = pw0[..., None] * T[i0] + pw1[..., None] * T[i1] + pw2[..., None] * T[i2]
            if tx is not None:
                ti = (uv[..., 0] * 64).astype(int) % 64
                tj = (uv[..., 1] * 64).astype(int) % 64
                base = tx[tj, ti]
            else:
                base = np.ones(uv.shape[:2] + (3,), np.float32)
            vc = pw0[..., None] * C[i0, :3] + pw1[..., None] * C[i1, :3] + pw2[..., None] * C[i2, :3]
            li = pw0 * (light[i0] if flash else light) + pw1 * (light[i1] if flash else light) + pw2 * (light[i2] if flash else light)
            fg = pw0 * fog[i0] + pw1 * fog[i1] + pw2 * fog[i2]
            col = base * vc * li[..., None] * fg[..., None]
            sub[m] = zz[m]
            region = img[miny:maxy + 1, minx:maxx + 1]
            region[m] = col[m]
    out = np.clip(img ** 0.8 * 1.25, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8))


if __name__ == "__main__":
    w = L.World(seed=1)
    geo = M.build_static(w)
    OX, OY = L.OX, L.OY
    c = lambda x, y: ((x + 0.5) * 2, (y + 0.5) * 2)
    shots = [
        ("garaj", 0, c(17 + OX, 14 + OY) + (1.35,), -90, 0),
        ("araba_yan", 0, c(22 + OX, 17 + OY) + (1.35,), 180, -4),
        ("bahce_kopru", 1, c(22 + 0, 28) + (3.2 + 1.35,), 0, 0),
        ("tuvalet", 1, c(10, 7) + (3.2 + 1.35,), -90, 0),
    ]
    imgs = []
    for name, lv, p, h, pi in shots:
        im = render(w, geo, lv, p, h, pi, size=(560, 350))
        imgs.append(im)
        print("ok", name)
    sheet = Image.new("RGB", (1120, 700))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % 2) * 560, (i // 2) * 350))
    sheet.save(os.path.join(BASE, "..", "oyun_onizleme.png"))
