import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logic as L

w = L.World(seed=1)
seen = w.reach(L.START, ignore_locks=True)


def adj(c):
    l, x, y = c
    return any((l, x + dx, y + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))


for no, c in w.part_spots.items():
    assert adj(c), ("parca ulasilamaz", no)
assert adj((0,) + L.CAR_CENTER)
lever = [c for c, k in w.decor.items() if k == "kol"][0]
assert adj(lever)
assert len(w.part_spots) == 7

# --- oynanis akisi (dogrudan cagrilarla)
def near(cell):
    """oyuncuyu hucrenin yanina isinla ve ona dogru baktir"""
    l, x, y = cell
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if w.ch(l, nx, ny) in L.FLOORLIKE and (l, nx, ny) not in w.decor:
            w.level, w.px, w.py = l, (nx + 0.5) * L.TILE, (ny + 0.5) * L.TILE
            w.heading = math.degrees(math.atan2(-(x - nx), (y - ny)))
            return
    raise AssertionError("yanina gelinemedi")


for m in w.monsters:      # test sirasinda rahatsiz etmesinler
    m.state = "stunned"; m.timer = 1e9
# anahtar: ornegin sersemlemis ortumcekten
sp = [m for m in w.monsters if m.kind == "spider"][0]
w.level, w.px, w.py = sp.level, sp.x - 1.5, sp.y
w.heading = -90.0 + 180.0 if False else math.degrees(math.atan2(-(sp.x - w.px), (sp.y - w.py)))
r = w.interact()
assert r and r[0] == "item" and w.carry and w.carry["type"] == "key", r
# tek esya kurali
other = [i for i in w.items if i["type"] == "part" and i["no"] == 2][0]
w.level, w.px, w.py = other["level"], (other["x"] + 0.5) * L.TILE, (other["y"] + 0.5) * L.TILE
w.drop()                                   # decor uzerinde birakamaz
assert w.carry is not None
near((other["level"], other["x"], other["y"]))
r = w.interact()
assert r[0] == "full", r
# bodrum kapisi
door = [d for d in w.doors.values() if d.locked][0]
near((door.level, door.x, door.y))
r = w.interact()
assert r[0] == "door" and door.open and w.carry is None, r
# parcalar
for no in range(1, 8):
    it = [i for i in w.items if i["type"] == "part" and i["no"] == no][0]
    near((it["level"], it["x"], it["y"]))
    if it["hidden"]:
        assert w.interact()[0] == "reveal"
    r = w.interact()
    assert r[0] == "item" and w.carry is it, (no, r)
    near((0,) + L.CAR_CENTER)
    r = w.interact()
    assert r[0] == "install", r
assert not w.car_parts_missing()
r = w.interact()
assert r[0] == "car" and not w.won                       # kopru kalkik
near(lever)
assert w.interact()[0] == "lever" and w.bridge_down
near((0,) + L.CAR_CENTER)
assert w.interact()[0] == "win" and w.won

# --- kopru acilinca gecilebilir mi
w.reset()
for d in w.doors.values():
    d.open = True
a = w.player_node()
assert w.find_path(a, (1, 22, 32), True) is None
w.bridge_down = True
assert w.find_path(a, (1, 22, 32), True) is not None

# --- gicirdayan tahta canavari ceker
w.reset()
st = w.monsters[0]
c = sorted(k for k in w.creak if k[0] == 1)[0]
w.level, w.px, w.py = c[0], (c[1] + 0.5) * L.TILE, (c[2] + 0.5) * L.TILE
w.last_cell = None
st.level, st.x, st.y = 1, (c[1] + 6.5) * L.TILE, (c[2] + 0.5) * L.TILE
st.state = "patrol"; st.path = []
w.step(0.02, 1, 0, False)
assert any(e[0] == "sound" and e[1] == "creak" for e in w.events) or c != w.player_node(), "gicirti"

# --- rastgele yuruyus: hata cikmasin
w.reset()
rnd = random.Random(3)
for i in range(6000):
    if i % 40 == 0:
        w.heading += rnd.uniform(-90, 90)
    w.step(0.05, 1, 0, rnd.random() < 0.3)
    if i % 77 == 0:
        w.interact()
    if w.dead:
        w.reset()
print("TESTLER TAMAM")
