# -*- coding: utf-8 -*-
"""Malikane - geometri uretimi (numpy). Panda3D'ye bagimli degil."""
import math
import numpy as np
import logic as LG
from logic import TILE, FH, W, H, LEVELS, FLOORLIKE, STAIRS, ROOMS, BRIDGE_CELLS, GATE_CELLS

SUB = 4  # her karo yuzu SUB x SUB parcaya bolunur (fener isigi vertex bazli)
TEXM = 2.0  # dokunun bir tekrari (metre)


class Mesh:
    def __init__(self):
        self.V, self.N, self.T, self.C, self.I = [], [], [], [], []
        self.n = 0

    def add_grid(self, origin, eu, ev, nu, nv, normal, color, rng, tex=True, jitter=0.07):
        origin = np.array(origin, np.float32)
        eu = np.array(eu, np.float32)
        ev = np.array(ev, np.float32)
        normal = np.array(normal, np.float32)
        if np.dot(np.cross(eu, ev), normal) < 0:
            eu, ev = ev, eu
            nu, nv = nv, nu
        i = (np.arange(nu + 1) / nu)[:, None, None]
        j = (np.arange(nv + 1) / nv)[None, :, None]
        P = origin[None, None, :] + eu[None, None, :] * i + ev[None, None, :] * j
        P = P.reshape(-1, 3)
        lu, lv = float(np.linalg.norm(eu)), float(np.linalg.norm(ev))
        U = np.broadcast_to((np.arange(nu + 1) / nu)[:, None] * lu / TEXM, (nu + 1, nv + 1)).reshape(-1)
        Vt = np.broadcast_to((np.arange(nv + 1) / nv)[None, :] * lv / TEXM, (nu + 1, nv + 1)).reshape(-1)
        br = 1.0 + rng.uniform(-jitter, jitter)
        col = np.zeros((len(P), 4), np.float32)
        col[:, :3] = np.clip(np.array(color, np.float32) * br, 0, 1)
        col[:, 3] = 1.0
        a = (np.arange(nu)[:, None] * (nv + 1) + np.arange(nv)[None, :]).reshape(-1)
        b = a + (nv + 1)
        c = b + 1
        d = a + 1
        I = np.stack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)], 1).reshape(-1, 3) + self.n
        self.V.append(P)
        self.N.append(np.broadcast_to(normal, P.shape).copy())
        self.T.append(np.stack([U, Vt], 1).astype(np.float32))
        self.C.append(col)
        self.I.append(I.astype(np.uint32))
        self.n += len(P)

    def arrays(self):
        if not self.V:
            return None
        return (np.concatenate(self.V), np.concatenate(self.N), np.concatenate(self.T),
                np.concatenate(self.C), np.concatenate(self.I))


class Scene:
    def __init__(self):
        self.mats = {}

    def m(self, name):
        if name not in self.mats:
            self.mats[name] = Mesh()
        return self.mats[name]

    def out(self):
        return {k: v.arrays() for k, v in self.mats.items() if v.arrays() is not None}


def add_box(sc, mat, center, size, color, rng, sub=2, skip=()):
    cx, cy, cz = center
    sx, sy, sz = size
    x0, x1, y0, y1, z0, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2
    m = sc.m(mat)
    faces = [
        ((x1, y0, z0), (0, sy, 0), (0, 0, sz), (1, 0, 0)),
        ((x0, y0, z0), (0, sy, 0), (0, 0, sz), (-1, 0, 0)),
        ((x0, y1, z0), (sx, 0, 0), (0, 0, sz), (0, 1, 0)),
        ((x0, y0, z0), (sx, 0, 0), (0, 0, sz), (0, -1, 0)),
        ((x0, y0, z1), (sx, 0, 0), (0, sy, 0), (0, 0, 1)),
        ((x0, y0, z0), (sx, 0, 0), (0, sy, 0), (0, 0, -1)),
    ]
    for k, (o, eu, ev, n) in enumerate(faces):
        if k in skip:
            continue
        nu = max(1, int(round(np.linalg.norm(eu) / 0.6))) if sub else 1
        nv = max(1, int(round(np.linalg.norm(ev) / 0.6))) if sub else 1
        m.add_grid(o, eu, ev, nu, nv, n, color, rng, jitter=0.05)


def floor_kind(world):
    kind = {}
    for l, rooms in ROOMS.items():
        for (x0, y0, x1, y1, tur) in rooms:
            if l == 0:
                k = "floor_conc"
            elif tur in ("hol", "mutfak", "tuvalet") and l == 1:
                k = "floor_tile"
            else:
                k = "floor_wood"
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    kind[(l, x, y)] = k
    return kind


DIRS4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
OUTDOOR = ("agac", "mezar", "cesme", "kuyu", "kulube")


def build_static(world, seed=3):
    rng = np.random.default_rng(seed)
    fk = floor_kind(world)
    levels = []
    for l in range(LEVELS):
        sc = Scene()
        z0 = l * FH
        z1 = z0 + FH
        g = world.grid[l]
        tint = (0.85, 0.85, 0.85) if l == 4 else (1.0, 1.0, 1.0)
        for cy in range(H):
            for cx in range(W):
                ch = g[cy][cx]
                if ch not in FLOORLIKE:
                    continue
                x0, y0 = cx * TILE, cy * TILE
                x1, y1 = x0 + TILE, y0 + TILE
                # zemin
                if ch in ".dL":
                    mat = fk.get((l, cx, cy), "floor_conc" if l == 0 else "floor_wood")
                    sc.m(mat).add_grid((x0, y0, z0), (TILE, 0, 0), (0, TILE, 0), SUB, SUB, (0, 0, 1), tint, rng)
                elif ch == "g":
                    sc.m("grass").add_grid((x0, y0, z0), (TILE, 0, 0), (0, TILE, 0), SUB, SUB, (0, 0, 1), (1, 1, 1), rng)
                    for dx, dy in DIRS4:   # hendek kenari
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < W and 0 <= ny < H and g[ny][nx] in "wBG":
                            if dx == 1:
                                o, eu, n = (x1, y0, z0 - 0.9), (0, TILE, 0), (-1, 0, 0)
                            elif dx == -1:
                                o, eu, n = (x0, y0, z0 - 0.9), (0, TILE, 0), (1, 0, 0)
                            elif dy == 1:
                                o, eu, n = (x0, y1, z0 - 0.9), (TILE, 0, 0), (0, -1, 0)
                            else:
                                o, eu, n = (x0, y0, z0 - 0.9), (TILE, 0, 0), (0, 1, 0)
                            sc.m("stone").add_grid(o, eu, (0, 0, 0.9), SUB, 3, n, (0.8, 0.8, 0.8), rng)
                # tavan
                hole_above = l + 1 < LEVELS and world.grid[l + 1][cy][cx] in "Vv"
                outdoor = ch in "gB"
                if not hole_above and not outdoor:
                    sc.m("ceiling").add_grid((x0, y0, z1), (TILE, 0, 0), (0, TILE, 0), SUB, SUB, (0, 0, -1),
                                             (0.8, 0.8, 0.8), rng)
                # duvar yuzleri
                for dx, dy in DIRS4:
                    nx, ny = cx + dx, cy + dy
                    nch = g[ny][nx] if 0 <= nx < W and 0 <= ny < H else " "
                    if nch in "# ":
                        if dx == 1:
                            o, eu, n = (x1, y0, z0), (0, TILE, 0), (-1, 0, 0)
                        elif dx == -1:
                            o, eu, n = (x0, y0, z0), (0, TILE, 0), (1, 0, 0)
                        elif dy == 1:
                            o, eu, n = (x0, y1, z0), (TILE, 0, 0), (0, -1, 0)
                        else:
                            o, eu, n = (x0, y0, z0), (TILE, 0, 0), (0, 1, 0)
                        sc.m("wall%d" % l).add_grid(o, eu, (0, 0, FH), SUB, 6, n, (1, 1, 1), rng, jitter=0.1)
                # kapi lintosu
                if ch in "dL":
                    add_box(sc, "wood", (x0 + TILE / 2, y0 + TILE / 2, z0 + 2.5 + (FH - 2.5) / 2),
                            (TILE - 0.04, TILE - 0.04, FH - 2.5), (0.8, 0.8, 0.8), rng, sub=0)
        # su (hendek)
        if l == 1:
            for cy in range(H):
                for cx in range(W):
                    if g[cy][cx] in "wBG":
                        sc.m("water").add_grid((cx * TILE, cy * TILE, z0 - 0.45), (TILE, 0, 0), (0, TILE, 0), 2, 2,
                                               (0, 0, 1), (1, 1, 1), rng, jitter=0.02)
        # merdiven basamaklari
        for s in STAIRS:
            if s.level != l:
                continue
            M = 16
            run = s.n * TILE / M
            rise = FH / M
            d = np.array([s.dx, s.dy, 0.0])
            p = np.array([-s.dy, s.dx, 0.0])
            base = np.array([s.sx, s.sy, z0]) - p * (TILE / 2)
            for i in range(M):
                zt = z0 + (i + 0.5) * rise
                zprev = z0 if i == 0 else z0 + (i - 0.5) * rise
                o = base + d * (i * run)
                sc.m("floor_wood").add_grid(o + [0, 0, zt], d * run, p * TILE, 2, SUB, (0, 0, 1), (1, 1, 1), rng)
                sc.m("floor_wood").add_grid(o + [0, 0, zprev], p * TILE, (0, 0, zt - zprev), SUB, 1,
                                            (-s.dx, -s.dy, 0), (0.7, 0.7, 0.7), rng)
        # mobilya
        for (dl, cx, cy), kind in world.decor.items():
            if dl != l:
                continue
            _decor(sc, world, l, cx, cy, kind, z0, rng)
        levels.append(sc.out())
    return levels


def _decor(sc, world, l, cx, cy, kind, z0, rng):
    g = world.grid[l]
    px, py = (cx + 0.5) * TILE, (cy + 0.5) * TILE
    # en yakin duvar yonu
    wd = None
    if kind not in OUTDOOR:
        for dx, dy in DIRS4:
            if g[cy + dy][cx + dx] in "# ":
                wd = (dx, dy)
                break

    def put(mat, along, depth, height, color, off_along=0.0, off_depth=None, zoff=0.0):
        """along: duvar boyunca, depth: duvara dik."""
        if off_depth is None:
            off_depth = TILE / 2 - depth / 2 - 0.08 if wd else 0.0
        if wd:
            wx, wy = wd
            ax, ay = -wy, wx  # duvar boyunca yon
            c = (px + wx * off_depth + ax * off_along, py + wy * off_depth + ay * off_along)
            size = (depth, along, height) if wx != 0 else (along, depth, height)
        else:
            c = (px + off_along, py)
            size = (along, depth, height)
        add_box(sc, mat, (c[0], c[1], z0 + zoff + height / 2), size, color, rng)

    if kind == "araba":
        if world.decor.get((l, cx - 1, cy)) == "araba" and world.decor.get((l, cx + 1, cy)) == "araba":
            _car(sc, px, py, z0, rng)
        return
    if kind == "kol":
        put("stone", 0.7, 0.3, 1.2, (0.7, 0.7, 0.7))
        put("wood", 0.12, 0.12, 0.8, (0.8, 0.2, 0.2), off_depth=0.0, zoff=1.1)
        put("stone", 0.3, 0.3, 0.2, (0.9, 0.9, 0.2), off_depth=0.0, zoff=1.9)
        return
    if kind == "iskelet":
        _skeleton(sc, px, py, z0, wd, rng)
        return
    if kind == "klozet":
        put("stone", 0.6, 0.7, 0.45, (1, 1, 1))
        put("stone", 0.6, 0.2, 0.9, (0.9, 0.9, 0.9), off_depth=TILE / 2 - 0.2 if wd else 0.0, zoff=0.45)
        return
    if kind == "lavabo":
        put("stone", 0.7, 0.45, 0.85, (1, 1, 1))
        return
    if kind == "agac":
        add_box(sc, "wood", (px, py, z0 + 1.2), (0.45, 0.45, 2.4), (0.6, 0.5, 0.45), rng)
        add_box(sc, "leaf", (px, py, z0 + 3.2), (2.2, 2.2, 1.9), (0.16, 0.26, 0.14), rng)
        add_box(sc, "leaf", (px, py, z0 + 4.4), (1.4, 1.4, 1.2), (0.14, 0.22, 0.12), rng)
        return
    if kind == "mezar":
        add_box(sc, "stone", (px, py, z0 + 0.55), (0.9, 0.22, 1.1), (0.75, 0.75, 0.75), rng)
        add_box(sc, "stone", (px, py + 0.7, z0 + 0.08), (0.9, 1.2, 0.16), (0.65, 0.7, 0.65), rng)
        return
    if kind == "cesme":
        add_box(sc, "stone", (px, py, z0 + 0.4), (1.7, 1.7, 0.8), (0.8, 0.8, 0.8), rng)
        add_box(sc, "stone", (px, py, z0 + 1.1), (0.4, 0.4, 1.4), (0.8, 0.8, 0.8), rng)
        add_box(sc, "stone", (px, py, z0 + 1.9), (1.0, 1.0, 0.2), (0.7, 0.75, 0.7), rng)
        return
    if kind == "kuyu":
        add_box(sc, "stone", (px, py, z0 + 0.5), (1.5, 1.5, 1.0), (0.7, 0.7, 0.7), rng)
        add_box(sc, "wood", (px - 0.7, py, z0 + 1.5), (0.12, 0.12, 1.3), (0.5, 0.4, 0.3), rng)
        add_box(sc, "wood", (px + 0.7, py, z0 + 1.5), (0.12, 0.12, 1.3), (0.5, 0.4, 0.3), rng)
        add_box(sc, "wood", (px, py, z0 + 2.2), (1.7, 0.2, 0.16), (0.45, 0.35, 0.28), rng)
        return
    if kind == "kulube":
        add_box(sc, "wood", (px, py, z0 + 1.1), (1.9, 1.9, 2.2), (0.55, 0.45, 0.35), rng)
        add_box(sc, "wood", (px, py, z0 + 2.35), (2.2, 2.2, 0.3), (0.35, 0.28, 0.22), rng)
        return
    if kind == "masa":
        put("wood", 1.3, 1.3, 0.85, (1, 1, 1), off_depth=0.0)
    elif kind == "raf":
        put("wood", 1.8, 0.5, 2.4, (0.9, 0.9, 0.9))
        put("fabric", 1.5, 0.52, 0.3, (0.6, 0.6, 0.7), zoff=1.2)
    elif kind == "tezgah":
        put("stone", 1.8, 0.8, 0.95, (1, 1, 1))
    elif kind == "koltuk":
        put("fabric", 1.7, 0.9, 0.5, (1, 1, 1))
        put("fabric", 1.7, 0.25, 0.9, (0.9, 0.9, 0.9), off_depth=TILE / 2 - 0.2 if wd else 0.0)
    elif kind == "heykel":
        put("stone", 0.7, 0.7, 0.8, (1, 1, 1), off_depth=0.0)
        put("stone", 0.4, 0.4, 1.1, (0.9, 0.9, 0.9), off_depth=0.0, zoff=0.8)
        put("stone", 0.3, 0.3, 0.3, (0.9, 0.9, 0.9), off_depth=0.0, zoff=1.9)
    elif kind == "yatak":
        put("wood", 1.6, 1.9, 0.35, (0.9, 0.9, 0.9))
        put("fabric", 1.5, 1.8, 0.28, (1, 1, 1), zoff=0.35)
        put("wood", 1.6, 0.12, 1.0, (0.9, 0.9, 0.9), off_depth=TILE / 2 - 0.1 if wd else 0.0)
    elif kind == "dolap":
        put("wood", 1.5, 0.6, 2.3, (0.9, 0.9, 0.9))
    else:  # sandik
        put("crate", 1.0, 1.0, 0.9, (1, 1, 1))
        put("crate", 0.6, 0.6, 0.6, (0.9, 0.9, 0.9), off_along=0.2, off_depth=0.0, zoff=0.9)


def _car(sc, px, py, z0, rng):
    """Eski, paslı, ezik kirmizi Toyota Corolla (x ekseni boyunca, on taraf +x)."""
    RED = (0.52, 0.09, 0.11)
    RED2 = (0.44, 0.08, 0.10)
    RUST = (0.42, 0.20, 0.10)
    DARK = (0.07, 0.08, 0.10)
    GREY = (0.45, 0.45, 0.46)

    def B(dx, dy, dz, sx, sy, sz, col, mat="carbody", sub=1):
        add_box(sc, mat, (px + dx, py + dy, z0 + dz), (sx, sy, sz), col, rng, sub=sub)

    # alt kasa + bagaj + kaput
    B(0.0, 0.0, 0.62, 4.3, 1.72, 0.52, RED)
    B(-1.65, 0.0, 0.98, 1.0, 1.66, 0.22, RED2)               # bagaj kapagi (ezik)
    B(-1.9, 0.35, 1.0, 0.45, 0.6, 0.06, RUST, sub=0)         # pas lekesi
    B(1.55, 0.0, 0.94, 1.1, 1.66, 0.10, RED)                 # on panel
    # kabin
    for sy in (-0.78, 0.78):
        B(-0.1, sy, 1.33, 2.0, 0.08, 0.52, RED, sub=0)       # dikmeler arasi gövde
        B(-1.0, sy, 1.33, 0.1, 0.1, 0.56, RED, sub=0)
        B(0.85, sy, 1.30, 0.1, 0.1, 0.5, RED, sub=0)
        B(-0.1, sy * 0.99, 1.33, 1.7, 0.04, 0.34, DARK, sub=0)  # yan camlar
    B(-0.15, 0.0, 1.62, 2.0, 1.6, 0.07, RED2)                # tavan
    B(0.9, 0.0, 1.32, 0.06, 1.5, 0.4, DARK, sub=0)           # on cam
    # kirik arka cam: icerisi gorunur
    B(-1.0, 0.0, 1.32, 0.04, 1.4, 0.34, (0.12, 0.14, 0.16), sub=0)
    B(-0.5, 0.0, 1.05, 0.5, 1.2, 0.35, (0.35, 0.1, 0.1), mat="fabric", sub=0)   # koltuk
    # acik kaput (dik duruyor) + motor
    B(0.95, 0.0, 1.55, 0.07, 1.55, 0.9, RED2)
    B(1.55, 0.0, 1.05, 1.0, 1.3, 0.28, (0.16, 0.15, 0.14), mat="tire")
    B(1.3, 0.3, 1.25, 0.35, 0.35, 0.25, (0.5, 0.35, 0.1), mat="tire", sub=0)
    B(1.8, -0.3, 1.25, 0.3, 0.3, 0.2, GREY, mat="tire", sub=0)
    # tamponlar: arka tampon sarkik
    B(-2.2, 0.0, 0.5, 0.18, 1.7, 0.22, GREY, sub=0)
    B(-2.24, 0.78, 0.3, 0.12, 0.2, 0.22, GREY, sub=0)
    B(2.17, 0.0, 0.5, 0.14, 1.7, 0.2, GREY, sub=0)
    # farlar / stoplar / plaka
    for sy in (-0.62, 0.62):
        B(-2.14, sy, 0.86, 0.05, 0.4, 0.2, (0.95, 0.5, 0.1), sub=0)
        B(2.14, sy, 0.8, 0.05, 0.34, 0.18, (0.9, 0.85, 0.6), sub=0)
    B(-2.2, 0.0, 0.62, 0.04, 0.5, 0.14, (0.85, 0.85, 0.8), sub=0)
    B(-2.14, 0.0, 0.98, 0.04, 0.2, 0.1, (0.8, 0.8, 0.82), sub=0)
    # paslar
    for dx, sy in ((0.4, -0.87), (-0.6, -0.87), (0.9, 0.87), (-1.3, 0.87)):
        B(dx, sy, 0.62, 0.7, 0.03, 0.25, RUST, sub=0)
    # tekerlekler: jantlar acik, arka sol patlak
    for sx in (-1.4, 1.4):
        for sy in (-0.9, 0.9):
            flat = sx < 0 and sy < 0
            h = 0.5 if flat else 0.66
            B(sx, sy, h / 2, 0.72 if not flat else 0.8, 0.26, h, (0.08, 0.08, 0.08), mat="tire", sub=0)
            B(sx, sy * 1.06, h / 2, 0.4, 0.03, 0.4, (0.55, 0.55, 0.55), mat="tire", sub=0)


def _skeleton(sc, px, py, z0, wd, rng):
    bone = (0.88, 0.85, 0.74)
    chain = (0.25, 0.25, 0.27)
    if wd:
        wx, wy = wd
    else:
        wx, wy = 0, -1
    ax, ay = -wy, wx   # duvar boyunca

    def P(a, d, z):  # a: yan, d: duvara dogru
        return (px + wx * d + ax * a, py + wy * d + ay * a, z0 + z)

    def B(a, d, z, sa, sd, sz, col=bone):
        c = P(a, d, z)
        size = (sd, sa, sz) if wx != 0 else (sa, sd, sz)
        add_box(sc, "bone", c, size, col, rng, sub=0)

    d0 = 0.55
    B(0, d0 - 0.2, 0.3, 0.42, 0.28, 0.12)                 # leğen
    for i in range(5):
        B(0, d0 - 0.2, 0.5 + i * 0.12, 0.34 - i * 0.02, 0.22, 0.05)  # kaburga
    B(0, d0 - 0.2, 0.55, 0.06, 0.08, 0.7)                 # omurga
    B(0, d0 - 0.2, 1.28, 0.2, 0.22, 0.22)                 # kafatasi
    B(0, d0 - 0.3, 1.2, 0.12, 0.06, 0.08, (0.1, 0.1, 0.1))
    for s_ in (-1, 1):
        B(s_ * 0.22, d0 - 0.2, 0.18, 0.1, 0.1, 0.4)       # bacak
        B(s_ * 0.22, d0 + 0.0, 0.0, 0.1, 0.35, 0.08)
        B(s_ * 0.34, d0 + 0.1, 1.05, 0.07, 0.07, 0.5)     # kol yukari (zincirli)
        B(s_ * 0.38, d0 + 0.3, 1.6, 0.05, 0.05, 0.4, chain)
        B(s_ * 0.38, d0 + 0.5, 1.9, 0.05, 0.14, 0.05, chain)


def bridge_geometry():
    """Kopru: pivot (yerel 0,0,0) = garden tarafi kenari. Guverte +y yonunde uzanir."""
    rng = np.random.default_rng(5)
    xs = [c[0] for c in BRIDGE_CELLS]
    ys = [c[1] for c in BRIDGE_CELLS]
    x0, x1 = min(xs) * TILE, (max(xs) + 1) * TILE
    y0, y1 = min(ys) * TILE, (max(ys) + 1) * TILE
    sc = Scene()
    add_box(sc, "wood", ((x1 - x0) / 2, (y1 - y0) / 2, -0.08), (x1 - x0, y1 - y0, 0.16), (0.85, 0.85, 0.85), rng, sub=2)
    for sx in (0.1, x1 - x0 - 0.1):
        add_box(sc, "wood", (sx, (y1 - y0) / 2, 0.45), (0.12, y1 - y0, 0.6), (0.7, 0.7, 0.7), rng, sub=0)
    return (x0, y0, 1 * FH), sc.out()["wood"]


def gate_geometry():
    rng = np.random.default_rng(6)
    xs = [c[0] for c in GATE_CELLS]
    ys = [c[1] for c in GATE_CELLS]
    x0, x1 = min(xs) * TILE, (max(xs) + 1) * TILE
    y0 = min(ys) * TILE
    z0 = 1 * FH
    sc = Scene()
    for px in (x0 + 0.1, x1 - 0.1):
        add_box(sc, "stone", (px, y0 + 1.0, z0 + 1.6), (0.35, 0.35, 3.2), (0.75, 0.75, 0.75), rng)
    add_box(sc, "metal", ((x0 + x1) / 2, y0 + 1.0, z0 + 3.0), (x1 - x0, 0.2, 0.2), (0.25, 0.25, 0.27), rng)
    n = 9
    for i in range(n):
        xx = x0 + 0.35 + i * (x1 - x0 - 0.7) / (n - 1)
        add_box(sc, "metal", (xx, y0 + 1.0, z0 + 1.3), (0.08, 0.1, 2.6), (0.22, 0.22, 0.24), rng, sub=0)
    add_box(sc, "metal", ((x0 + x1) / 2, y0 + 1.0, z0 + 0.8), (x1 - x0 - 0.5, 0.1, 0.1), (0.22, 0.22, 0.24), rng, sub=0)
    return sc.out()["metal"] if "metal" in sc.out() else None


# ---------------------------------------------------------------- dinamik parcalar
def door_geometry(world, door, seed=0):
    """(merkez, acilma_vektoru, mesh_arrays) -- kapi yerel koordinatta (0,0,0) merkez, taban z=0."""
    rng = np.random.default_rng(seed)
    g = world.grid[door.level]
    along_x = g[door.y][door.x - 1] in FLOORLIKE and g[door.y][door.x + 1] in FLOORLIKE
    sc = Scene()
    if along_x:
        size = (0.14, TILE - 0.02, 2.5)
        off = (0.0, TILE - 0.1, 0.0)
    else:
        size = (TILE - 0.02, 0.14, 2.5)
        off = (TILE - 0.1, 0.0, 0.0)
    add_box(sc, "door", (0, 0, 1.25), size, (1, 1, 1), rng, sub=0)
    cx, cy = (door.x + 0.5) * TILE, (door.y + 0.5) * TILE
    return (cx, cy, door.level * FH), off, sc.out()["door"]


def item_mesh(kind):
    rng = np.random.default_rng(1)
    sc = Scene()
    m = "flat"
    if kind.startswith("part"):
        no = int(kind[4:])
        if no == 1:    # tornavida
            add_box(sc, m, (0, 0, 0.15), (0.05, 0.05, 0.28), (0.8, 0.8, 0.85), rng, sub=0)
            add_box(sc, m, (0, 0, 0.36), (0.09, 0.09, 0.16), (0.9, 0.2, 0.15), rng, sub=0)
        elif no == 2:  # buji
            for i in (-0.1, 0.0, 0.1):
                add_box(sc, m, (i, 0, 0.08), (0.05, 0.05, 0.16), (0.95, 0.95, 0.9), rng, sub=0)
                add_box(sc, m, (i, 0, 0.19), (0.07, 0.07, 0.05), (0.6, 0.6, 0.62), rng, sub=0)
        elif no == 3:  # aku
            add_box(sc, m, (0, 0, 0.12), (0.34, 0.2, 0.24), (0.12, 0.12, 0.15), rng, sub=0)
            add_box(sc, m, (-0.1, 0, 0.27), (0.05, 0.05, 0.06), (0.9, 0.15, 0.15), rng, sub=0)
            add_box(sc, m, (0.1, 0, 0.27), (0.05, 0.05, 0.06), (0.7, 0.7, 0.7), rng, sub=0)
        elif no == 4:  # benzin bidonu
            add_box(sc, m, (0, 0, 0.18), (0.3, 0.14, 0.36), (0.8, 0.12, 0.1), rng, sub=0)
            add_box(sc, m, (0.08, 0, 0.4), (0.07, 0.07, 0.07), (0.95, 0.85, 0.2), rng, sub=0)
        elif no == 5:  # hortum
            add_box(sc, m, (0, 0, 0.05), (0.34, 0.06, 0.06), (0.1, 0.1, 0.1), rng, sub=0)
            add_box(sc, m, (0.17, 0, 0.15), (0.06, 0.06, 0.2), (0.1, 0.1, 0.1), rng, sub=0)
            add_box(sc, m, (-0.17, 0, 0.15), (0.06, 0.06, 0.2), (0.1, 0.1, 0.1), rng, sub=0)
            add_box(sc, m, (0, 0, 0.25), (0.34, 0.06, 0.06), (0.1, 0.1, 0.1), rng, sub=0)
        elif no == 6:  # kayis
            for dx, dz, sx, sz in ((0, 0.04, 0.3, 0.03), (0, 0.24, 0.3, 0.03), (-0.15, 0.14, 0.03, 0.2), (0.15, 0.14, 0.03, 0.2)):
                add_box(sc, m, (dx, 0, dz), (sx, 0.05, sz), (0.08, 0.08, 0.08), rng, sub=0)
        else:          # yag
            add_box(sc, m, (0, 0, 0.12), (0.14, 0.14, 0.24), (0.9, 0.65, 0.1), rng, sub=0)
            add_box(sc, m, (0, 0, 0.26), (0.06, 0.06, 0.05), (0.1, 0.1, 0.1), rng, sub=0)
        return sc.out()[m]
    if kind == "key":
        gold = (1.0, 0.8, 0.2)
        add_box(sc, m, (0, 0, 0.17), (0.20, 0.04, 0.04), gold, rng, sub=0)
        add_box(sc, m, (0, 0, 0.29), (0.20, 0.04, 0.04), gold, rng, sub=0)
        add_box(sc, m, (-0.08, 0, 0.23), (0.04, 0.04, 0.16), gold, rng, sub=0)
        add_box(sc, m, (0.08, 0, 0.23), (0.04, 0.04, 0.16), gold, rng, sub=0)
        add_box(sc, m, (0, 0, -0.02), (0.045, 0.045, 0.34), gold, rng, sub=0)
        add_box(sc, m, (0.05, 0, -0.14), (0.08, 0.045, 0.045), gold, rng, sub=0)
        add_box(sc, m, (0.05, 0, -0.06), (0.06, 0.045, 0.045), gold, rng, sub=0)
    elif kind == "battery":
        add_box(sc, m, (0, 0, 0.1), (0.13, 0.13, 0.22), (0.25, 1.0, 0.35), rng, sub=0)
        add_box(sc, m, (0, 0, 0.23), (0.06, 0.06, 0.05), (0.9, 0.9, 0.9), rng, sub=0)
    else:  # not
        add_box(sc, m, (0, 0, 0.1), (0.30, 0.22, 0.012), (0.95, 0.93, 0.8), rng, sub=0)
        add_box(sc, m, (0, 0, 0.112), (0.22, 0.14, 0.004), (0.5, 0.4, 0.3), rng, sub=0)
    return sc.out()[m]


def monster_arrays(path, S=0.0215, CX=32.0, CY=20.0, brighten=1.25):
    d = np.load(path)
    K = int(d["K"])
    qpos = d["qpos"].astype(np.float32)
    qdir = d["qdir"].astype(np.int64)
    qcol = d["qcol"].astype(np.float32) / 255.0 * brighten
    N6 = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], np.float32)
    U6 = np.array([(0, 1, 0), (0, 0, 1), (0, 0, 1), (1, 0, 0), (1, 0, 0), (0, 1, 0)], np.float32)
    V6 = np.array([(0, 0, 1), (0, 1, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0)], np.float32)
    nrm, u, v = N6[qdir], U6[qdir], V6[qdir]
    o = qpos + np.maximum(nrm, 0)
    corners = np.stack([o, o + u, o + u + v, o + v], 1) / K  # (n,4,3) birim cinsinden
    x = -(corners[..., 0] - CX) * S
    y = -(corners[..., 1] - CY) * S
    z = corners[..., 2] * S
    V = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)
    nn = np.stack([-nrm[:, 0], -nrm[:, 1], nrm[:, 2]], 1)
    N = np.repeat(nn, 4, axis=0).astype(np.float32)
    C = np.ones((len(V), 4), np.float32)
    C[:, :3] = np.repeat(np.clip(qcol, 0, 1), 4, axis=0)
    base = (np.arange(len(qpos)) * 4).astype(np.uint32)
    I = np.stack([np.stack([base, base + 1, base + 2], 1), np.stack([base, base + 2, base + 3], 1)], 1).reshape(-1, 3)
    T = np.zeros((len(V), 2), np.float32)
    return V, N, T, C, I
