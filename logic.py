# -*- coding: utf-8 -*-
"""Malikane v2 - oyun mantigi (Panda3D'den bagimsiz, test edilebilir).

Katlar: 0 Bodrum, 1 Zemin (+bahce), 2 1.Kat, 3 2.Kat, 4 Cati Kati.
Hucreler: ' ' bos, '#' duvar, '.' zemin, 'd' kapi, 'L' kilitli kapi, 'T' rampa, 'U' yukari tetik,
'V' delik, 'v' delik ust tetik, 'g' cim, 'w' su (hendek), 'B' kopru, 'G' demir kapi.
"""
import math
import random
from collections import deque

TILE = 2.0
FH = 3.2
OX, OY = 8, 6              # malikane (30x22) bahcenin icinde bu kadar kaymis
HW, HH = 30, 22
W, H = 46, 34
LEVELS = 5
EYE = 1.35                 # ana karakter kisa boylu
PLAYER_R = 0.33
LEVEL_NAMES = ["Bodrum", "Zemin Kat", "1. Kat", "2. Kat", "Çatı Katı"]

FLOORLIKE = set(".dLTUVvgB")
HOUSE_FLOOR = set(".dLTUVv")
SOLID_CH = set("# VwG")


class Stair:
    def __init__(self, level, bx, by, dx, dy, n=4):
        self.level, self.bx, self.by, self.dx, self.dy, self.n = level, bx, by, dx, dy, n
        self.cells = [(bx + dx * i, by + dy * i) for i in range(n)]
        self.u = (bx + dx * n, by + dy * n)
        self.top = self.cells[-1]
        cx, cy = (bx + 0.5) * TILE, (by + 0.5) * TILE
        self.sx = cx - dx * TILE / 2
        self.sy = cy - dy * TILE / 2

    def progress(self, x, y):
        t = ((x - self.sx) * self.dx + (y - self.sy) * self.dy) / (self.n * TILE)
        return max(0.0, min(1.0, t))


# (kat, x, y, dx, dy)  -- malikane yerel koordinatlari
_STAIR_DEFS = [(0, 7, 14, -1, 0), (1, 14, 11, 0, -1), (2, 28, 8, 0, 1), (3, 1, 8, 0, 1)]
STAIRS = [Stair(l, x + OX, y + OY, dx, dy) for (l, x, y, dx, dy) in _STAIR_DEFS]

# kilitli kapi: (kat, x, y) -> anahtar no
LOCKS = {(0, 8 + OX, 14 + OY): 1}
KEY_NAMES = {1: "Bodrum Anahtarı"}

PART_NAMES = {1: "Tornavida", 2: "Buji takımı", 3: "Araba aküsü", 4: "Benzin bidonu",
              5: "Radyatör hortumu", 6: "Fan kayışı", 7: "Motor yağı"}

HOUSE_ROOMS = {
    0: [(9, 11, 14, 16, "hol_b"), (16, 10, 28, 19, "garaj"), (9, 5, 14, 9, "hapis"),
        (17, 2, 28, 8, "makine"), (9, 18, 14, 20, "depo")],
    1: [(1, 12, 9, 20, "yemek"), (20, 12, 28, 20, "kutuphane"), (1, 4, 9, 10, "mutfak"),
        (20, 4, 28, 10, "calisma"), (11, 1, 18, 5, "salon"), (11, 12, 18, 20, "hol"), (1, 1, 4, 2, "tuvalet")],
    2: [(1, 1, 8, 4, "yatak"), (10, 1, 18, 4, "yatak"), (20, 1, 28, 4, "yatak"), (1, 9, 12, 14, "yatak"),
        (1, 16, 12, 20, "oda"), (16, 9, 26, 14, "yatak"), (16, 16, 26, 20, "oda")],
    3: [(1, 1, 9, 4, "kutuphane"), (11, 1, 19, 4, "oda"), (21, 1, 28, 4, "oda"), (3, 9, 12, 14, "yatak"),
        (3, 16, 12, 20, "oda"), (14, 9, 18, 14, "oda"), (14, 16, 18, 20, "yatak"), (20, 9, 25, 14, "oda"),
        (20, 16, 25, 20, "yatak")],
    4: [(1, 12, 8, 18, "sandik"), (10, 10, 27, 18, "sandik"), (10, 4, 16, 8, "sandik"), (19, 4, 27, 8, "sandik")],
}
ROOMS = {l: [(x0 + OX, y0 + OY, x1 + OX, y1 + OY, t) for (x0, y0, x1, y1, t) in lst] for l, lst in HOUSE_ROOMS.items()}
KINDS = {"yemek": "masa", "kutuphane": "raf", "mutfak": "tezgah", "calisma": "masa", "salon": "koltuk",
         "hol": "heykel", "yatak": "yatak", "oda": "dolap", "sandik": "sandik", "tuvalet": ("klozet", "lavabo"),
         "hol_b": "sandik", "makine": "sandik", "depo": "raf", "garaj": None, "hapis": None}
TUR_NAMES = {"yemek": "Yemek Odası", "kutuphane": "Kütüphane", "mutfak": "Mutfak", "calisma": "Çalışma Odası",
             "salon": "Salon", "hol": "Giriş Holü", "yatak": "Yatak Odası", "oda": "Oda", "sandik": "Çatı Odası",
             "tuvalet": "Tuvalet", "hol_b": "Bodrum Holü", "garaj": "Garaj", "hapis": "Hapishane",
             "makine": "Makine Odası", "depo": "Depo"}

# bahce nesneleri (buyuk grid koordinati, kat 1)
GARDEN_DECOR = {}
for p in [(4, 5), (6, 10), (4, 16), (5, 22), (4, 28), (12, 4), (30, 4), (38, 5), (40, 12), (40, 19), (39, 26),
          (41, 29), (33, 29), (11, 29), (7, 29), (16, 29), (28, 30)]:
    GARDEN_DECOR[p] = "agac"
for p in [(14, 4), (16, 4), (18, 4), (26, 4), (28, 4), (24, 5)]:
    GARDEN_DECOR[p] = "mezar"
GARDEN_DECOR[(22, 4)] = "cesme"
GARDEN_DECOR[(40, 22)] = "kulube"
GARDEN_DECOR[(5, 13)] = "kuyu"

# bodrum nesneleri (yerel koordinat)
BASEMENT_DECOR_LOCAL = {
    (21, 14): "araba", (22, 14): "araba", (23, 14): "araba",
    (22, 2): "kol",
    (9, 6): "iskelet", (14, 7): "iskelet", (9, 9): "iskelet",
    (27, 18): "sandik", (17, 18): "sandik", (13, 20): "sandik", (10, 19): "raf",
}
CAR_CENTER = (22 + OX, 14 + OY)

BATTERIES_L = [(1, 24, 16), (2, 3, 11), (2, 24, 18), (3, 16, 18), (4, 20, 14), (4, 24, 6), (1, 3, 18), (0, 11, 13)]
NOTES_L = [
    (1, 16, 14, "Üst katlara çıkma. Merdivenler artık onun."),
    (1, 7, 8, "Mutfakta bir şey var... Hortumu oraya bıraktım."),
    (2, 14, 2, "Çatıdaki şey tavandan yürüyor. Işığı yüzüne tut, bayılır."),
    (3, 8, 11, "Koşma! Tahtalar gıcırdıyor, o duyuyor."),
    (4, 20, 16, "Anahtar onun boynunda. Bodrum kapısını o açar."),
    (0, 12, 13, "Köprüyü indiren kol makine odasında. Arabayı da unutma."),
]
START = (1, 13 + OX, 17 + OY)
MONSTER_A_START = (2, 4 + OX, 11 + OY)
SPIDER_HOME = (4, 22 + OX, 6 + OY)

BRIDGE_CELLS = [(22, 31), (23, 31), (22, 32), (23, 32)]
GATE_CELLS = [(22, 33), (23, 33)]

DECOR_MSG = {
    "masa": "Çekmece gıcırdayarak açıldı. Toz.",
    "raf": "Eski kitaplar... Hiçbiri okunmuyor.",
    "tezgah": "Paslı, yapış yapış bir tezgah.",
    "koltuk": "Yırtık bir koltuk. Altı boş.",
    "heykel": "Heykelin gözleri seni izliyor gibi...",
    "yatak": "Yatağın altına baktın. Boş.",
    "dolap": "Dolap acı bir sesle açıldı. İçi boş.",
    "sandik": "Sandığın kapağını kaldırdın. Boş.",
    "klozet": "Sifonu çektin. Ses her yerde yankılandı!",
    "lavabo": "Musluk damlıyor... kan gibi kokuyor.",
    "iskelet": "Zincirli bir iskelet. Çoktan ölmüş.",
    "mezar": "Mezar taşındaki isim silinmiş.",
    "cesme": "Çeşmede su yok. Sadece yosun.",
    "kuyu": "Kuyunun dibi simsiyah.",
    "kulube": "Kulübenin içi küf kokuyor.",
}
NOISY = {"masa": 6.0, "dolap": 7.0, "sandik": 6.0, "klozet": 16.0}


def _rect(g, l, x0, y0, x1, y1, ch="."):
    for y in range(y0 + OY, y1 + OY + 1):
        for x in range(x0 + OX, x1 + OX + 1):
            g[l][y][x] = ch


def build_levels():
    g = [[[" "] * W for _ in range(H)] for _ in range(LEVELS)]
    # ---- Bodrum
    _rect(g, 0, 9, 11, 14, 16)
    _rect(g, 0, 16, 10, 28, 19)
    _rect(g, 0, 9, 5, 14, 9)
    _rect(g, 0, 17, 2, 28, 8)
    _rect(g, 0, 9, 18, 14, 20)
    # ---- Zemin
    _rect(g, 1, 11, 12, 18, 20)
    _rect(g, 1, 1, 12, 9, 20)
    _rect(g, 1, 20, 12, 28, 20)
    _rect(g, 1, 1, 4, 9, 10)
    _rect(g, 1, 20, 4, 28, 10)
    _rect(g, 1, 11, 1, 18, 5)
    _rect(g, 1, 1, 1, 4, 2)
    # ---- 1. kat
    _rect(g, 2, 2, 6, 28, 7)
    for r in [(1, 1, 8, 4), (10, 1, 18, 4), (20, 1, 28, 4), (1, 9, 12, 14), (1, 16, 12, 20), (16, 9, 26, 14),
              (16, 16, 26, 20)]:
        _rect(g, 2, *r)
    # ---- 2. kat
    _rect(g, 3, 1, 6, 27, 7)
    for r in [(1, 1, 9, 4), (11, 1, 19, 4), (21, 1, 28, 4), (3, 9, 12, 14), (3, 16, 12, 20), (14, 9, 18, 14),
              (14, 16, 18, 20), (20, 9, 25, 14), (20, 16, 25, 20), (27, 12, 28, 20)]:
        _rect(g, 3, *r)
    # ---- Cati
    for r in [(1, 12, 8, 18), (10, 10, 27, 18), (10, 4, 16, 8), (19, 4, 27, 8)]:
        _rect(g, 4, *r)
    # ---- merdivenler
    for s in STAIRS:
        L = s.level
        for (cx, cy) in s.cells:
            g[L][cy][cx] = "T"
        g[L][s.u[1]][s.u[0]] = "U"
        for i, (cx, cy) in enumerate(s.cells):
            g[L + 1][cy][cx] = "v" if i == s.n - 1 else "V"
        assert g[L + 1][s.u[1]][s.u[0]] == ".", ("inis sahanligi yok", s.level)
    # ---- malikane duvarlari
    for l in range(LEVELS):
        for y in range(OY, OY + HH):
            for x in range(OX, OX + HW):
                if g[l][y][x] != " ":
                    continue
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        xx, yy = x + dx, y + dy
                        if OX <= xx < OX + HW and OY <= yy < OY + HH and g[l][yy][xx] in HOUSE_FLOOR:
                            g[l][y][x] = "#"
    # ---- kapilar (yerel)
    doors = {
        0: [(11, 10), (15, 14), (20, 9), (11, 17)],
        1: [(10, 16), (19, 16), (5, 11), (24, 11), (10, 4), (19, 5), (2, 3), (14, 21), (15, 21)],
        2: [(4, 5), (14, 5), (26, 5), (6, 8), (6, 15), (21, 8), (21, 15)],
        3: [(5, 5), (15, 5), (24, 5), (7, 8), (7, 15), (16, 8), (16, 15), (22, 8), (22, 15), (26, 13), (26, 18)],
        4: [(9, 15), (23, 9)],
    }
    for l, lst in doors.items():
        for (x, y) in lst:
            x, y = x + OX, y + OY
            assert g[l][y][x] == "#", ("kapi duvarda degil", l, x, y, g[l][y][x])
            g[l][y][x] = "d"
    for (l, x, y) in LOCKS:
        assert g[l][y][x] == "#"
        g[l][y][x] = "L"
    # ---- bahce + hendek (kat 1)
    for y in range(H):
        for x in range(W):
            if g[1][y][x] != " ":
                continue
            if x < 3 or x >= W - 3 or y < 3 or y >= H - 3:
                g[1][y][x] = "w"
            else:
                g[1][y][x] = "g"
    for (x, y) in BRIDGE_CELLS:
        g[1][y][x] = "B"
    for (x, y) in GATE_CELLS:
        g[1][y][x] = "G"
    return g


class Door:
    def __init__(self, level, x, y, ch):
        self.level, self.x, self.y = level, x, y
        self.locked = ch == "L"
        self.key = LOCKS.get((level, x, y))
        self.open = False


class Monster:
    def __init__(self, kind, level, x, y):
        self.kind = kind            # 'stalker' | 'spider'
        self.level = level
        self.x = (x + 0.5) * TILE
        self.y = (y + 0.5) * TILE
        self.home = (level, x, y)
        self.state = "ceil" if kind == "spider" else "patrol"
        self.path = []
        self.repath = 0.0
        self.target = None
        self.timer = 0.0
        self.speed = 1.7
        self.facing = 0.0
        self.stun_acc = 0.0
        self.stun_cd = 0.0
        self.has_key = kind == "spider"
        self.step_t = 0.0


class World:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.grid = build_levels()
        self.doors = {}
        for l in range(LEVELS):
            for y in range(H):
                for x in range(W):
                    ch = self.grid[l][y][x]
                    if ch in "dL":
                        self.doors[(l, x, y)] = Door(l, x, y, ch)
        self.stair_by_cell = {}
        self.stair_top_v = {}
        for s in STAIRS:
            for c in s.cells:
                self.stair_by_cell[(s.level,) + c] = s
            self.stair_top_v[(s.level + 1,) + s.top] = s
        self.bridge_down = False
        self.base_items = self._base_items()
        self.decor = {}
        self._place_decor()
        self.part_spots = self._choose_part_spots()
        self._make_creaks()
        self.reset()

    # ------------------------------------------------------------ yerlesim
    def _base_items(self):
        out = []
        for (l, x, y) in BATTERIES_L:
            out.append((l, x + OX, y + OY))
        return out

    def room_at(self, l, x, y):
        for (x0, y0, x1, y1, tur) in ROOMS.get(l, []):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return tur
        if l == 1 and self.grid[1][y][x] in "gB":
            return "bahce"
        return None

    def _place_decor(self):
        rng = random.Random(7)
        self.decor = {}
        taken = set()
        for (l, x, y) in self.base_items:
            taken.add((l, x, y))
        for (l, x, y, t) in [(a, b + OX, c + OY, d) for (a, b, c, d) in NOTES_L]:
            taken.add((l, x, y))
        # elle yerlestirilenler
        for (x, y), k in BASEMENT_DECOR_LOCAL.items():
            self.decor[(0, x + OX, y + OY)] = k
        for (x, y), k in GARDEN_DECOR.items():
            self.decor[(1, x, y)] = k
        self.items_taken_cells = taken
        total = self._count_walkable()
        for l, rooms in ROOMS.items():
            for (x0, y0, x1, y1, tur) in rooms:
                kind = KINDS[tur]
                if kind is None:
                    continue
                area = (x1 - x0 + 1) * (y1 - y0 + 1)
                rad = 1 if area < 20 else 2
                cand = []
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        if not (x in (x0, x1) or y in (y0, y1)):
                            continue
                        if self.grid[l][y][x] != "." or (l, x, y) in self.decor:
                            continue
                        near_door = any(self.grid[l][y + dy][x + dx] in "dL"
                                        for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1)
                                        if 0 <= x + dx < W and 0 <= y + dy < H)
                        near_item = any((l, x + dx, y + dy) in taken for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                        near_stair = any(self.grid[l][y + dy][x + dx] in "TUVv"
                                         for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1)
                                         if 0 <= x + dx < W and 0 <= y + dy < H)
                        if near_door or near_item or near_stair:
                            continue
                        cand.append((x, y))
                rng.shuffle(cand)
                want = max(1, area // 14)
                if tur == "tuvalet":
                    want = 2
                placed = 0
                for (x, y) in cand:
                    if placed >= want:
                        break
                    if any((l, x + dx, y + dy) in self.decor for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                        continue
                    k = kind if isinstance(kind, str) else kind[placed % len(kind)]
                    self.decor[(l, x, y)] = k
                    if self._count_walkable_reach() != total:
                        del self.decor[(l, x, y)]
                        continue
                    placed += 1

    def _count_walkable(self):
        self._base_reach = self.reach(START, ignore_locks=True, decor=False)
        return len(self._base_reach)

    def _count_walkable_reach(self):
        """Mobilya sonrasi ulasilabilir hucre sayisi + mobilya hucreleri = taban sayisi ise hicbir yer kapanmamis."""
        seen = self.reach(START, ignore_locks=True, decor=True)
        n_dec = sum(1 for c in self.decor if c in self._base_reach)
        return len(seen) + n_dec

    def _choose_part_spots(self):
        rng = random.Random(21)
        spots = {}
        prefs = {
            1: (1, "calisma", "masa"), 2: (2, None, "yatak"), 3: (1, "bahce", "kulube"),
            4: (1, "bahce", "kuyu"), 5: (1, "mutfak", "tezgah"), 6: (3, "kutuphane", "raf"),
            7: (4, None, "sandik"),
        }
        used = set()
        for no, (lvl, tur, kind) in prefs.items():
            cand = sorted(c for c, k in self.decor.items()
                          if c[0] == lvl and k == kind and c not in used and (tur is None or self.room_at(*c) == tur))
            if not cand:
                cand = sorted(c for c, k in self.decor.items() if c[0] == lvl and k == kind and c not in used)
            assert cand, ("parca yeri yok", no)
            c = rng.choice(cand)
            used.add(c)
            spots[no] = c
        return spots

    def _make_creaks(self):
        rng = random.Random(99)
        self.creak = set()
        for l in range(1, LEVELS):
            for y in range(OY, OY + HH):
                for x in range(OX, OX + HW):
                    if self.grid[l][y][x] != "." or (l, x, y) in self.decor:
                        continue
                    if any(self.grid[l][y + dy][x + dx] in "dLTUVv" for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                        continue
                    if rng.random() < 0.10:
                        self.creak.add((l, x, y))

    def _make_items(self):
        items = []
        for (l, x, y) in self.base_items:
            items.append({"type": "battery", "level": l, "x": x, "y": y, "taken": False, "hidden": False})
        for (l, x, y, t) in NOTES_L:
            items.append({"type": "note", "text": t, "level": l, "x": x + OX, "y": y + OY, "taken": False,
                          "hidden": False})
        for no in range(1, 8):
            l, x, y = self.part_spots[no]
            items.append({"type": "part", "no": no, "level": l, "x": x, "y": y, "taken": False,
                          "hidden": no == 1, "installed": False, "home": (l, x, y)})
        items.append({"type": "key", "no": 1, "level": 0, "x": 0, "y": 0, "taken": True, "hidden": False,
                      "installed": False, "home": None})
        return items

    # ------------------------------------------------------------ durum
    def reset(self):
        self.bridge_down = False
        for d in self.doors.values():
            d.open = False
            d.locked = (d.level, d.x, d.y) in LOCKS
        self.items = self._make_items()
        self.carry = None
        self.installed = set()
        self.battery = 100.0
        self.stamina = 100.0
        self.level, self.px, self.py = START[0], (START[1] + 0.5) * TILE, (START[2] + 0.5) * TILE
        self.heading = 180.0
        self.flash_on = True
        self.monsters = [Monster("stalker", *MONSTER_A_START), Monster("spider", *SPIDER_HOME)]
        self.dead = False
        self.killer = None
        self.won = False
        self.msg = ""
        self.msg_t = 0.0
        self.list_t = 0.0
        self.sprinting = False
        self.moving = False
        self.events = []
        self.creak_cd = {}
        self.last_cell = None
        self.engine_started = False

    @property
    def monster(self):      # eski kod uyumu: ilk canavar
        return self.monsters[0]

    def say(self, text, t=4.0):
        self.msg, self.msg_t = text, t

    def emit(self, name, x=None, y=None, level=None, vol=1.0):
        self.events.append(("sound", name, (self.px if x is None else x), (self.py if y is None else y),
                            (self.level if level is None else level), vol))

    # ------------------------------------------------------------ yardimcilar
    def cell(self, x, y):
        return int(math.floor(x / TILE)), int(math.floor(y / TILE))

    def ch(self, l, cx, cy):
        if 0 <= l < LEVELS and 0 <= cx < W and 0 <= cy < H:
            return self.grid[l][cy][cx]
        return " "

    def solid(self, l, cx, cy):
        c = self.ch(l, cx, cy)
        if c in SOLID_CH:
            return True
        if c == "B":
            return not self.bridge_down
        if c in "dL":
            return not self.doors[(l, cx, cy)].open
        if (l, cx, cy) in self.decor:
            return True
        return False

    def collides(self, l, x, y, r=PLAYER_R):
        for ox in (-r, r):
            for oy in (-r, r):
                cx, cy = self.cell(x + ox, y + oy)
                if self.solid(l, cx, cy):
                    return True
        return False

    def floor_z(self, l, x, y):
        base = l * FH
        cx, cy = self.cell(x, y)
        s = self.stair_by_cell.get((l, cx, cy))
        if s is not None:
            return base + s.progress(x, y) * FH
        return base

    def area_name(self):
        cx, cy = self.cell(self.px, self.py)
        if self.level == 1 and self.ch(1, cx, cy) in "gB":
            return "Bahçe"
        t = self.room_at(self.level, cx, cy)
        return LEVEL_NAMES[self.level] + (" - " + TUR_NAMES[t] if t in TUR_NAMES else "")

    # ------------------------------------------------------------ oyuncu
    def move_player(self, dx, dy):
        l = self.level
        nx = self.px + dx
        if not self.collides(l, nx, self.py):
            self.px = nx
        ny = self.py + dy
        if not self.collides(l, self.px, ny):
            self.py = ny
        cx, cy = self.cell(self.px, self.py)
        c = self.ch(l, cx, cy)
        if c == "U":
            self.level = l + 1
        elif c == "v" and (l, cx, cy) in self.stair_top_v:
            self.level = l - 1

    # ------------------------------------------------------------ gurultu
    def make_noise(self, level, x, y, radius):
        for m in self.monsters:
            if m.state in ("stunned",):
                continue
            d = math.hypot(m.x - x, m.y - y) * (1.0 if m.level == level else 1.8)
            if d > radius:
                continue
            node = (level,) + self.cell(x, y)
            if m.kind == "stalker":
                if m.state in ("patrol", "search", "investigate"):
                    m.state = "investigate"
                    m.target = node
                    m.timer = 12.0
                    m.path = self.find_path(self.monster_node(m), node, True) or []
            else:
                if m.state == "ceil" and m.level == level and d < 12:
                    m.state = "chase"
                    m.timer = 4.0
                    self.events.append(("monster_alert", m))

    # ------------------------------------------------------------ etkilesim
    def car_parts_missing(self):
        return [n for n in range(1, 8) if n not in self.installed]

    def interact_targets(self):
        out = []
        lv = self.level
        for d in self.doors.values():
            if d.level == lv:
                out.append(("door", d, (d.x + 0.5) * TILE, (d.y + 0.5) * TILE, 2.6))
        for it in self.items:
            if it["taken"] or it["hidden"] or it["level"] != lv or it["type"] == "key" and it["x"] == 0:
                continue
            out.append(("item", it, (it["x"] + 0.5) * TILE, (it["y"] + 0.5) * TILE, 2.6))
        for (dl, x, y), k in self.decor.items():
            if dl != lv:
                continue
            if k in ("agac",):
                continue
            if k == "araba":
                if (x, y) != CAR_CENTER:
                    continue
                out.append(("car", (dl, x, y), (x + 0.5) * TILE, (y + 0.5) * TILE, 3.6))
            else:
                out.append(("decor", (dl, x, y), (x + 0.5) * TILE, (y + 0.5) * TILE, 2.5))
        for m in self.monsters:
            if m.state == "stunned" and m.has_key and m.level == lv:
                out.append(("monster", m, m.x, m.y, 2.6))
        return out

    def nearest_target(self, reach=None):
        hx = -math.sin(math.radians(self.heading))
        hy = math.cos(math.radians(self.heading))
        best, bd = None, 1e9
        for kind, obj, tx, ty, rch in self.interact_targets():
            dx, dy = tx - self.px, ty - self.py
            d = math.hypot(dx, dy)
            if d > rch:
                continue
            if d > 0.8 and (dx * hx + dy * hy) / max(d, 1e-6) < 0.35:
                continue
            # parcalar ve anahtar one gecsin
            score = d - (0.5 if kind in ("item", "monster") else 0.0)
            if score < bd:
                best, bd = (kind, obj), score
        return best

    def carry_name(self):
        c = self.carry
        if not c:
            return None
        if c["type"] == "key":
            return KEY_NAMES[1]
        return PART_NAMES[c["no"]]

    def interact(self):
        t = self.nearest_target()
        if not t:
            return None
        kind, obj = t
        if kind == "door":
            return self._use_door(obj)
        if kind == "item":
            return self._use_item(obj)
        if kind == "monster":
            return self._take_key(obj)
        if kind == "car":
            return self._use_car()
        return self._use_decor(obj)

    def _use_door(self, d):
        if d.locked:
            if self.carry and self.carry["type"] == "key" and d.key == 1:
                d.locked = False
                d.open = True
                self.carry["taken"] = True
                self.carry = None
                self.say("Anahtar uydu! Bodrum kapısı açıldı.", 4.0)
                self.events.append(("door", d))
                self.make_noise(d.level, (d.x + 0.5) * TILE, (d.y + 0.5) * TILE, 8)
                return ("door", d)
            self.say("Kilitli. " + KEY_NAMES.get(d.key, "Anahtar") + " gerekiyor.", 3.0)
            self.events.append(("locked", d))
            return ("locked", d)
        d.open = not d.open
        self.events.append(("door", d))
        self.make_noise(d.level, (d.x + 0.5) * TILE, (d.y + 0.5) * TILE, 5)
        return ("door", d)

    def _use_item(self, it):
        if it["type"] == "battery":
            it["taken"] = True
            self.battery = min(100.0, self.battery + 45.0)
            self.say("Pil alındı.", 2.5)
        elif it["type"] == "note":
            self.say(it["text"], 8.0)
        else:
            if self.carry:
                self.say("Elin dolu! Önce elindekini bırak (G) ya da arabaya götür.", 3.5)
                return ("full", it)
            it["taken"] = True
            self.carry = it
            nm = PART_NAMES[it["no"]] if it["type"] == "part" else KEY_NAMES[1]
            self.say(nm + " alındı. (Bırakmak için G)", 3.5)
        self.events.append(("item", it))
        return ("item", it)

    def _take_key(self, m):
        if self.carry:
            self.say("Elin dolu! Anahtarı alamazsın. Önce elindekini bırak (G).", 3.5)
            return ("full", m)
        key = [i for i in self.items if i["type"] == "key"][0]
        m.has_key = False
        key["taken"] = True
        self.carry = key
        self.say("Canavarın boynundan Bodrum Anahtarı'nı aldın! Çabuk ol!", 5.0)
        self.events.append(("item", key))
        return ("item", key)

    def drop(self):
        if not self.carry:
            return None
        cx, cy = self.cell(self.px, self.py)
        if (self.level, cx, cy) in self.decor or self.ch(self.level, cx, cy) not in ".g":
            self.say("Buraya bırakamazsın.", 2.0)
            return None
        for it in self.items:
            if not it["taken"] and not it["hidden"] and it["level"] == self.level and (it["x"], it["y"]) == (cx, cy):
                self.say("Buraya bırakamazsın, yerde başka bir şey var.", 2.5)
                return None
        it = self.carry
        it["taken"] = False
        it["level"], it["x"], it["y"] = self.level, cx, cy
        self.carry = None
        self.say("Bıraktın.", 1.5)
        self.events.append(("item", it))
        return ("drop", it)

    def checklist(self):
        lines = ["TOYOTA - Eksikler:"]
        for n in range(1, 8):
            lines.append(("[x] " if n in self.installed else "[ ] ") + PART_NAMES[n])
        lines.append(("[x] " if self.bridge_down else "[ ] ") + "Köprü indirildi (bodrumdaki kol)")
        return "\n".join(lines)

    def _use_car(self):
        c = self.carry
        if c and c["type"] == "part":
            self.installed.add(c["no"])
            c["installed"] = True
            c["taken"] = True
            self.carry = None
            self.say(PART_NAMES[c["no"]] + " takıldı!", 3.0)
            self.list_t = 8.0
            self.events.append(("install", c))
            self.make_noise(self.level, self.px, self.py, 8)
            return ("install", c)
        if c:
            self.say("Bu arabaya takılmaz.", 2.5)
            return None
        if not self.car_parts_missing():
            if not self.bridge_down:
                self.say("Araba hazır ama köprü kalkık! Bodrumdaki kolu bul.", 5.0)
                self.list_t = 8.0
                return ("car", None)
            self.won = True
            self.events.append(("win", None))
            return ("win", None)
        self.list_t = 9.0
        self.events.append(("click", None))
        return ("car", None)

    def _use_decor(self, key):
        l, x, y = key
        k = self.decor[key]
        if k == "kol":
            if self.bridge_down:
                self.say("Kol zaten aşağıda. Köprü inik.", 3.0)
            else:
                self.bridge_down = True
                self.say("Kolu çektin... Uzaktan zincir sesleri geliyor. Köprü indi!", 5.0)
                self.events.append(("bridge", None))
                self.make_noise(l, (x + 0.5) * TILE, (y + 0.5) * TILE, 40)
            return ("lever", key)
        for it in self.items:
            if it["type"] == "part" and it["hidden"] and (it["level"], it["x"], it["y"]) == key:
                it["hidden"] = False
                self.say("Çekmecede bir şey var: " + PART_NAMES[it["no"]] + "!", 4.0)
                self.events.append(("sound", "drawer", (x + 0.5) * TILE, (y + 0.5) * TILE, l, 0.7))
                return ("reveal", it)
        self.say(DECOR_MSG.get(k, "..."), 3.0)
        nm = "flush" if k == "klozet" else ("drawer" if k in NOISY else "click")
        self.events.append(("sound", nm, (x + 0.5) * TILE, (y + 0.5) * TILE, l, 0.8))
        if k in NOISY:
            self.make_noise(l, (x + 0.5) * TILE, (y + 0.5) * TILE, NOISY[k])
        return ("decor", key)

    # ------------------------------------------------------------ gezinme grafigi
    def walkable(self, l, cx, cy, monster=False, ignore_locks=False, decor=True):
        c = self.ch(l, cx, cy)
        if c in "# VwG":
            return False
        if c == "B":
            return self.bridge_down or ignore_locks
        if c == "L":
            d = self.doors[(l, cx, cy)]
            return d.open or ignore_locks
        if decor and (l, cx, cy) in self.decor:
            return False
        return True

    def neighbors(self, node, monster=True, ignore_locks=False, decor=True):
        l, x, y = node
        res = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if self.walkable(l, nx, ny, monster, ignore_locks, decor):
                res.append((l, nx, ny))
        c = self.ch(l, x, y)
        if c == "U":
            res.append((l + 1, x, y))
        if c == "v" and (l, x, y) in self.stair_top_v:
            res.append((l - 1, x, y))
        return res

    def reach(self, start, ignore_locks=False, decor=True):
        seen = {start}
        q = deque([start])
        while q:
            n = q.popleft()
            for m in self.neighbors(n, False, ignore_locks, decor):
                if m not in seen:
                    seen.add(m)
                    q.append(m)
        return seen

    def find_path(self, a, b, monster=True):
        if a == b:
            return []
        prev = {a: None}
        q = deque([a])
        while q:
            n = q.popleft()
            if n == b:
                break
            for m in self.neighbors(n, monster):
                if m not in prev:
                    prev[m] = n
                    q.append(m)
        if b not in prev:
            return None
        path = []
        n = b
        while n != a:
            path.append(n)
            n = prev[n]
        path.reverse()
        return path

    def player_node(self):
        cx, cy = self.cell(self.px, self.py)
        return (self.level, cx, cy)

    def monster_node(self, m=None):
        m = m or self.monsters[0]
        cx, cy = self.cell(m.x, m.y)
        return (m.level, cx, cy)

    def los(self, l, x0, y0, x1, y1):
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(d / 0.4))
        for i in range(1, steps):
            t = i / steps
            cx, cy = self.cell(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            c = self.ch(l, cx, cy)
            if c in "# VG":
                return False
            if c in "dL" and not self.doors[(l, cx, cy)].open:
                return False
        return True

    # ------------------------------------------------------------ canavar yapay zekasi
    def reach_monster(self, start):
        seen = {start}
        q = deque([start])
        while q:
            n = q.popleft()
            for m in self.neighbors(n, True):
                if m not in seen:
                    seen.add(m)
                    q.append(m)
        return seen

    def random_waypoint(self, m):
        start = self.monster_node(m)
        cells = list(self.reach_monster(start))
        far = [c for c in cells if abs(c[1] - start[1]) + abs(c[2] - start[2]) > 8 or c[0] != start[0]]
        return self.rng.choice(far or cells)

    def update_stun(self, dt):
        """Fener isigi canavari bayiltir."""
        hx = -math.sin(math.radians(self.heading))
        hy = math.cos(math.radians(self.heading))
        lit = False
        for m in self.monsters:
            m.stun_cd = max(0.0, m.stun_cd - dt)
            if m.state == "stunned":
                continue
            dx, dy = m.x - self.px, m.y - self.py
            d = math.hypot(dx, dy)
            ok = (self.flash_on and self.battery > 0 and m.level == self.level and d < 7.5 and m.stun_cd <= 0
                  and (dx * hx + dy * hy) / max(d, 1e-6) > 0.92 and self.los(m.level, self.px, self.py, m.x, m.y))
            if ok:
                m.stun_acc += dt
                lit = True
                if m.stun_acc >= 1.4:
                    m.stun_acc = 0.0
                    m.state = "stunned"
                    m.timer = 10.0
                    m.path = []
                    m.level_before = m.level
                    self.events.append(("stun", m))
                    self.say("Canavar ışıkta sersemledi!" + (" Boynundaki anahtarı al (E)!" if m.has_key else ""), 4.0)
            else:
                m.stun_acc = max(0.0, m.stun_acc - dt * 1.5)
        if lit:
            self.battery = max(0.0, self.battery - 3.0 * dt)

    def update_monsters(self, dt):
        self.update_stun(dt)
        for m in self.monsters:
            if m.kind == "stalker":
                self._ai_stalker(m, dt)
            else:
                self._ai_spider(m, dt)
            self._walk(m, dt)
            dist = math.hypot(self.px - m.x, self.py - m.y)
            if (m.state != "stunned" and m.level == self.level and dist < 1.15
                    and abs(self.floor_z(m.level, m.x, m.y) - self.floor_z(self.level, self.px, self.py)) < 1.6):
                self.dead = True
                self.killer = m
                self.events.append(("caught", m))
                return

    def _detect(self, m):
        pn = self.player_node()
        dist = math.hypot(self.px - m.x, self.py - m.y)
        same = pn[0] == m.level
        seen = same and dist < 17 and self.los(m.level, m.x, m.y, self.px, self.py)
        heard = (self.sprinting and self.moving and same and dist < 13) or (same and dist < 3.5)
        return seen, heard, pn

    def _ai_stalker(self, m, dt):
        mn = self.monster_node(m)
        seen, heard, pn = self._detect(m)
        if m.state == "stunned":
            m.timer -= dt
            if m.timer <= 0:
                m.state = "chase"
                m.timer = 5.0
                m.stun_cd = 8.0
            return
        if seen or heard:
            if m.state != "chase":
                self.events.append(("monster_alert", m))
            m.state = "chase"
            m.timer = 6.0
            m.target = pn
        elif m.state == "chase":
            m.timer -= dt
            if m.timer <= 0:
                m.state = "search"
                m.timer = 5.0
                m.path = []
        elif m.state in ("search", "investigate"):
            m.timer -= dt
            if m.timer <= 0 or (m.state == "investigate" and not m.path):
                if m.state == "investigate":
                    m.state = "search"
                    m.timer = 4.0
                    m.path = []
                else:
                    m.state = "patrol"
                    m.path = []
        m.repath -= dt
        if m.state == "chase":
            m.speed = 3.9
            if m.repath <= 0:
                m.repath = 0.35
                m.path = self.find_path(mn, pn, True) or []
        elif m.state == "investigate":
            m.speed = 2.6
        elif m.state == "search":
            m.speed = 2.2
            if not m.path and m.target:
                m.path = self.find_path(mn, m.target, True) or []
                m.target = None
        else:
            m.speed = 1.7
            if not m.path:
                m.path = self.find_path(mn, self.random_waypoint(m), True) or []

    def _ai_spider(self, m, dt):
        mn = self.monster_node(m)
        seen, heard, pn = self._detect(m)
        dist = math.hypot(self.px - m.x, self.py - m.y)
        if m.state == "stunned":
            m.timer -= dt
            if m.timer <= 0:
                m.state = "chase"
                m.timer = 5.0
                m.stun_cd = 8.0
            return
        if m.state == "ceil":
            m.speed = 0.0
            if pn[0] == m.level:
                m.facing = math.degrees(math.atan2(-(self.px - m.x), self.py - m.y))
            if pn[0] == m.level and ((seen and dist < 7.5) or (self.sprinting and self.moving and dist < 11)):
                m.state = "chase"
                m.timer = 7.0
                self.events.append(("monster_alert", m))
            return
        if m.state == "chase":
            if seen or heard:
                m.timer = 7.0
            else:
                m.timer -= dt
                if m.timer <= 0:
                    m.state = "return"
                    m.path = []
            m.speed = 4.5
            m.repath -= dt
            if m.repath <= 0:
                m.repath = 0.35
                m.path = self.find_path(mn, pn, True) or []
        elif m.state == "return":
            m.speed = 2.4
            if mn == m.home:
                m.state = "ceil"
                m.x, m.y = (m.home[1] + 0.5) * TILE, (m.home[2] + 0.5) * TILE
                m.path = []
            elif not m.path:
                m.path = self.find_path(mn, m.home, True) or []
                if not m.path:
                    m.state = "ceil"
            if seen and dist < 6 and m.level == pn[0]:
                m.state = "chase"
                m.timer = 7.0

    def _walk(self, m, dt):
        if m.state in ("ceil", "stunned"):
            return
        step = m.speed * dt
        while step > 1e-4 and m.path:
            nl, nx, ny = m.path[0]
            tx, ty = (nx + 0.5) * TILE, (ny + 0.5) * TILE
            if nl != m.level:
                m.level, m.x, m.y = nl, tx, ty
                m.path.pop(0)
                continue
            dx, dy = tx - m.x, ty - m.y
            d = math.hypot(dx, dy)
            dd = self.doors.get((nl, nx, ny))
            if dd and not dd.open and not dd.locked and d < 1.6:
                dd.open = True
                self.events.append(("door", dd))
            elif dd and dd.locked:
                m.path = []
                break
            if d <= step:
                m.x, m.y = tx, ty
                m.path.pop(0)
                step -= d
            else:
                m.x += dx / d * step
                m.y += dy / d * step
                m.facing = math.degrees(math.atan2(-dx, dy))
                step = 0

    # ------------------------------------------------------------ ana adim
    def step(self, dt, forward, strafe, sprint_wanted):
        self.events = []
        if self.dead or self.won:
            return
        speed = 2.8
        moving = abs(forward) + abs(strafe) > 0.01
        self.moving = moving
        self.sprinting = False
        if sprint_wanted and moving and self.stamina > 3:
            speed = 4.9
            self.sprinting = True
            self.stamina = max(0.0, self.stamina - 22.0 * dt)
        else:
            self.stamina = min(100.0, self.stamina + 14.0 * dt)
        if moving:
            n = math.hypot(forward, strafe)
            f, s = forward / n, strafe / n
            hr = math.radians(self.heading)
            fx, fy = -math.sin(hr), math.cos(hr)
            rx, ry = math.cos(hr), math.sin(hr)
            self.move_player((fx * f + rx * s) * speed * dt, (fy * f + ry * s) * speed * dt)
        # gicirdayan tahtalar
        for k in list(self.creak_cd):
            self.creak_cd[k] -= dt
            if self.creak_cd[k] <= 0:
                del self.creak_cd[k]
        cur = self.player_node()
        if moving and cur != self.last_cell and cur in self.creak and cur not in self.creak_cd:
            self.creak_cd[cur] = 4.0
            self.emit("creak", vol=0.9)
            self.make_noise(self.level, self.px, self.py, 15.0)
        self.last_cell = cur
        if self.flash_on:
            self.battery = max(0.0, self.battery - dt / 3.2)
            if self.battery <= 0:
                self.flash_on = False
                self.say("Fenerin pili bitti!", 3.0)
        if self.msg_t > 0:
            self.msg_t -= dt
        if self.list_t > 0:
            self.list_t -= dt
        self.update_monsters(dt)

    def monster_path_len(self):
        best = 99
        pn = self.player_node()
        for m in self.monsters:
            if m.state in ("ceil", "stunned"):
                d = math.hypot(self.px - m.x, self.py - m.y) * (1.0 if m.level == self.level else 2.0)
                best = min(best, d / TILE)
                continue
            if m.level == self.level and math.hypot(self.px - m.x, self.py - m.y) < 7:
                best = min(best, math.hypot(self.px - m.x, self.py - m.y) / TILE)
                continue
            p = self.find_path(self.monster_node(m), pn, True)
            if p is not None:
                best = min(best, len(p))
        return best
