# -*- coding: utf-8 -*-
"""Doku, ses ve canavar modelini uretir (bir kere calistirilir, sonuclar assets/ ve sounds/ icinde)."""
import os, wave
import numpy as np
from PIL import Image
from scipy.signal import lfilter, butter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(BASE, "assets")
SOUNDS = os.path.join(BASE, "sounds")
os.makedirs(ASSETS, exist_ok=True)
os.makedirs(SOUNDS, exist_ok=True)
rng = np.random.default_rng(42)

# ============================================================ DOKULAR (64x64, piksel tarzi)
S = 64


def save_tex(name, arr):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(ASSETS, name + ".png"))


def base(color, noise=7):
    a = np.zeros((S, S, 3), float) + np.array(color, float)
    a += rng.normal(0, noise, (S, S, 1))
    return a


def stains(a, n=5, dark=0.55):
    for _ in range(n):
        cx, cy = rng.integers(0, S, 2)
        r = rng.integers(4, 11)
        yy, xx = np.mgrid[0:S, 0:S]
        d = np.hypot((xx - cx + S / 2) % S - S / 2, (yy - cy + S / 2) % S - S / 2)
        m = np.clip(1 - d / r, 0, 1)[..., None]
        a *= 1 - m * (1 - dark) * rng.uniform(0.4, 1.0)
    return a


def tex_floor_wood():
    a = base((74, 46, 28))
    for i in range(4):
        tint = rng.uniform(0.8, 1.15)
        a[:, i * 16:(i + 1) * 16] *= tint
        a[:, i * 16] *= 0.45
        for _ in range(3):  # damar
            x = i * 16 + rng.integers(2, 14)
            a[:, x] *= rng.uniform(0.85, 0.95)
        for _ in range(2):  # tahta birlesimi
            y = rng.integers(0, S)
            a[y, i * 16:(i + 1) * 16] *= 0.5
    return stains(a, 6)


def tex_floor_tile():
    a = base((120, 118, 112), 5)
    for ty in range(4):
        for tx in range(4):
            dark = (tx + ty) % 2 == 0
            sl = (slice(ty * 16, ty * 16 + 16), slice(tx * 16, tx * 16 + 16))
            a[sl] = (np.array([26, 26, 30]) if dark else np.array([150, 146, 136])) + rng.normal(0, 6, (16, 16, 1))
            a[ty * 16, tx * 16:tx * 16 + 16] *= 0.5
            a[ty * 16:ty * 16 + 16, tx * 16] *= 0.5
    return stains(a, 7, 0.45)


def tex_wall(color, stripe, dot):
    a = base(color, 5)
    for x in range(0, S, 8):
        a[:, x:x + 3] += np.array(stripe)
    for cy in range(8, S, 16):
        for cx in range(4, S, 16):
            for d in range(-3, 4):
                w = 3 - abs(d)
                a[cy + d, max(cx - w, 0):cx + w + 1] += np.array(dot)
    # alt lambri
    a[48:, :] = a[48:, :] * 0.55 + np.array([20, 12, 8])
    a[47, :] *= 0.35
    # sizinti
    for _ in range(4):
        x = rng.integers(0, S)
        l = rng.integers(10, 40)
        a[:l, x:x + 2] *= rng.uniform(0.45, 0.7)
    return stains(a, 5, 0.5)


def tex_wall_attic():
    a = base((78, 60, 44), 6)
    for i in range(8):
        a[:, i * 8:(i + 1) * 8] *= rng.uniform(0.8, 1.1)
        a[:, i * 8] *= 0.4
        y = rng.integers(0, S)
        a[y:y + 2, i * 8 + 2:i * 8 + 6] *= 0.4
    return stains(a, 5, 0.5)


def tex_ceiling():
    a = base((112, 106, 94), 6)
    for _ in range(3):
        x, y = rng.integers(0, S, 2)
        for k in range(30):
            x = (x + rng.integers(-1, 2)) % S
            y = (y + 1) % S
            a[y, x] *= 0.4
    return stains(a, 8, 0.5)


def tex_door():
    a = base((100, 62, 36), 6)
    for (x0, y0, x1, y1) in ((8, 6, 28, 30), (36, 6, 56, 30), (8, 36, 28, 58), (36, 36, 56, 58)):
        a[y0:y1, x0:x1] *= 0.78
        a[y0, x0:x1] *= 1.25
        a[y0:y1, x0] *= 1.25
    a[:, :3] *= 0.6
    a[:, -3:] *= 0.6
    a[30:34, 52:58] = np.array([200, 170, 60])
    return a


def tex_wood_dark():
    a = base((60, 38, 24), 6)
    for y in range(0, S, 4):
        a[y, :] *= rng.uniform(0.8, 0.95)
    for i in range(2):
        a[:, i * 32] *= 0.5
    return stains(a, 3, 0.7)


def tex_fabric():
    a = base((100, 28, 34), 10)
    a[::2, :] *= 0.9
    a[:, ::2] *= 0.93
    return stains(a, 5, 0.5)


def tex_stone():
    a = base((112, 112, 106), 8)
    for y in range(0, S, 16):
        a[y, :] *= 0.5
        off = 0 if (y // 16) % 2 == 0 else 16
        for x in range(off, S, 32):
            a[y:y + 16, x] *= 0.5
    return stains(a, 6, 0.5)


def tex_crate():
    a = base((126, 92, 52), 7)
    for i in range(4):
        a[i * 16, :] *= 0.45
        a[:, :3] *= 0.6
        a[:, -3:] *= 0.6
    for i in range(S):
        a[i, i] *= 0.6
        a[i, S - 1 - i] *= 0.6
    return stains(a, 3, 0.7)


for name, fn in {
    "floor_wood": tex_floor_wood, "floor_tile": tex_floor_tile,
    "wall0": lambda: tex_wall((86, 22, 26), (14, 4, 4), (30, 8, 10)),
    "wall1": lambda: tex_wall((30, 58, 46), (4, 12, 8), (8, 26, 16)),
    "wall2": lambda: tex_wall((46, 52, 72), (6, 8, 14), (14, 18, 30)),
    "wall3": tex_wall_attic, "ceiling": tex_ceiling, "door": tex_door,
    "wood": tex_wood_dark, "fabric": tex_fabric, "stone": tex_stone, "crate": tex_crate,
}.items():
    save_tex(name, fn())


def tex_floor_conc():
    a = base((92, 92, 90), 7)
    for y in range(0, S, 32):
        a[y, :] *= 0.5
    for x in range(0, S, 32):
        a[:, x] *= 0.5
    return stains(a, 9, 0.45)


def tex_wall_b():
    a = base((74, 72, 68), 6)
    for y in range(0, S, 8):
        a[y, :] *= 0.55
        off = 0 if (y // 8) % 2 == 0 else 8
        for x in range(off, S, 16):
            a[y:y + 8, x] *= 0.55
    for _ in range(5):
        x = rng.integers(0, S)
        l = rng.integers(14, 50)
        a[:l, x:x + 2] *= rng.uniform(0.4, 0.65)
    return stains(a, 8, 0.4)


def tex_grass():
    a = base((34, 58, 28), 9)
    for _ in range(260):
        x, y = rng.integers(0, S, 2)
        a[y, x] = a[y, x] * rng.uniform(0.6, 1.5) + np.array([0, 10, -4])
    return stains(a, 4, 0.7)


def tex_water():
    a = base((14, 30, 38), 3)
    for y in range(S):
        a[y] += 6 * np.sin(y / 5.0)
    for _ in range(14):
        x, y = rng.integers(0, S, 2)
        a[y, x:x + 5] += np.array([14, 22, 26])
    return a


def tex_leaf():
    a = base((26, 46, 22), 10)
    for _ in range(200):
        x, y = rng.integers(0, S, 2)
        a[y, x] *= rng.uniform(0.5, 1.4)
    return a


for name, fn in {"floor_conc": tex_floor_conc, "wallb": tex_wall_b, "grass": tex_grass, "water": tex_water,
                 "leaf": tex_leaf}.items():
    save_tex(name, fn())

# ============================================================ SESLER
SR = 22050


def t_(sec):
    return np.arange(int(SR * sec)) / SR


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def lowpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "low")
    return lfilter(b, a, x)


def highpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "high")
    return lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], "band")
    return lfilter(b, a, x)


def save_wav(name, x):
    x = np.clip(x, -1, 1)
    data = (x * 32767).astype("<i2").tobytes()
    with wave.open(os.path.join(SOUNDS, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)


def loopify(x, cf):
    n = len(x) - cf
    out = x[:n].copy()
    fi = np.linspace(0, 1, cf)
    out[:cf] = out[:cf] * fi + x[n:] * (1 - fi)
    return out


# ambiyans (16 sn dongu)
dur = 16.0
t = t_(dur + 1.0)
drone = (np.sin(2 * np.pi * 55 * t) * 0.35 + np.sin(2 * np.pi * 82.5 * t + 0.8 * np.sin(2 * np.pi * t / 16)) * 0.2
         + np.sin(2 * np.pi * 110 * t + 1.5 * np.sin(2 * np.pi * 2 * t / 16)) * 0.1)
wind = lowpass(rng.normal(0, 1, len(t)), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 8 + 1))
wind = norm(wind, 0.5)
amb = drone * (0.8 + 0.2 * np.sin(2 * np.pi * t / 16)) + wind * 0.45
for _ in range(5):  # uzak gicirtilar
    st = rng.uniform(1, dur - 2)
    L = int(SR * rng.uniform(0.5, 1.1))
    i0 = int(st * SR)
    f = np.linspace(rng.uniform(300, 500), rng.uniform(180, 700), L)
    ph = np.cumsum(f) / SR * 2 * np.pi
    seg = np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.5
    seg = lowpass(seg, 1500) * np.hanning(L) * 0.10
    amb[i0:i0 + L] += seg
save_wav("ambient", norm(loopify(amb, SR), 0.7))

# kalp atisi
t = t_(0.9)
hb = np.zeros_like(t)
for off, amp in ((0.0, 1.0), (0.26, 0.75)):
    tt = np.clip(t - off, 0, None)
    hb += amp * np.sin(2 * np.pi * (70 - 40 * tt) * tt) * np.exp(-tt / 0.07) * (t >= off)
save_wav("heartbeat", norm(hb, 0.95))


def step(freq, dec, color):
    t = t_(0.32)
    n = lowpass(rng.normal(0, 1, len(t)), color) * np.exp(-t / dec)
    th = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.07)
    return norm(n * 0.7 + th * 0.8, 0.8)


save_wav("step1", step(90, 0.05, 1200))
save_wav("step2", step(80, 0.055, 900))
save_wav("monster_step", norm(step(42, 0.11, 500) * 1.0, 0.95))

# kapi gicirtisi
t = t_(1.4)
f = 110 + 60 * np.sin(np.pi * t / 1.4) + 8 * np.sin(2 * np.pi * 9 * t)
ph = np.cumsum(f) / SR * 2 * np.pi
saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
door = lowpass(saw, 900) * np.sin(np.pi * t / 1.4) ** 0.7 * 0.6 + lowpass(rng.normal(0, 1, len(t)), 700) * 0.15 * np.sin(np.pi * t / 1.4)
save_wav("door_open", norm(door, 0.8))

# kilitli
t = t_(0.5)
lk = np.sin(2 * np.pi * 75 * t) * np.exp(-t / 0.08)
for off in (0.12, 0.2, 0.3):
    m = (t >= off)
    lk += highpass(rng.normal(0, 1, len(t)), 1500) * np.exp(-(np.clip(t - off, 0, None)) / 0.015) * m * 0.5
save_wav("door_locked", norm(lk, 0.85))

# alma
t = t_(0.7)
pk = (np.sin(2 * np.pi * 880 * t) * np.exp(-t / 0.25) + np.sin(2 * np.pi * 1320 * np.clip(t - 0.09, 0, None)) * np.exp(-np.clip(t - 0.09, 0, None) / 0.3) * (t > 0.09)) * 0.5
save_wav("pickup", norm(pk, 0.7))

# fener
t = t_(0.06)
save_wav("click", norm(highpass(rng.normal(0, 1, len(t)), 800) * np.exp(-t / 0.01), 0.6))

# homurti (canavar fark etti)
t = t_(1.8)
f = 52 + 6 * np.sin(2 * np.pi * 5 * t)
ph = np.cumsum(f) / SR * 2 * np.pi
g = np.tanh(3 * (2 * ((ph / (2 * np.pi)) % 1) - 1))
g = lowpass(g, 600) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t))
g += bandpass(rng.normal(0, 1, len(t)), 100, 500) * 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t))
save_wav("growl", norm(g * np.sin(np.pi * t / 1.8) ** 0.5, 0.95))

# cigliga
t = t_(2.4)
f = 650 + 900 * (1 - np.exp(-t / 0.3)) + 60 * np.sin(2 * np.pi * 14 * t)
ph = np.cumsum(f) / SR * 2 * np.pi
sc = np.zeros_like(t)
for dt_, a in ((1.0, 1.0), (1.013, 0.8), (0.987, 0.8), (2.0, 0.4)):
    p2 = np.cumsum(f * dt_) / SR * 2 * np.pi
    sc += a * (2 * ((p2 / (2 * np.pi)) % 1) - 1)
sc = np.tanh(2.5 * sc)
sc += highpass(rng.normal(0, 1, len(t)), 1200) * 0.7
sc *= np.exp(-t / 1.4) * np.clip(t / 0.01, 0, 1)
boom = np.sin(2 * np.pi * 45 * t) * np.exp(-t / 0.3) * 1.5
save_wav("scream", norm(sc + boom, 0.98))

# nefes (canavar yakinda)
t = t_(2.6 + 0.3)
br = bandpass(rng.normal(0, 1, len(t)), 300, 2200)
env = np.sin(np.pi * ((t % 2.6) / 2.6)) ** 2
save_wav("breath", norm(loopify(br * env[:len(br)], int(0.3 * SR)), 0.8))


# gicirdayan tahta
t = t_(0.9)
f = 180 + 520 * np.sin(np.pi * t / 0.9) ** 2 * (1 + 0.15 * np.sin(2 * np.pi * 23 * t))
ph = np.cumsum(f) / SR * 2 * np.pi
saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
cr = bandpass(saw, 250, 1800) * np.sin(np.pi * t / 0.9) ** 0.6
cr += highpass(rng.normal(0, 1, len(t)), 2500) * 0.12 * (rng.random(len(t)) > 0.985)
save_wav("creak", norm(cr, 0.9))

# cekmece
t = t_(0.55)
dr = bandpass(rng.normal(0, 1, len(t)), 150, 900) * np.sin(np.pi * np.clip(t / 0.5, 0, 1)) ** 0.8 * 0.7
dr += np.sin(2 * np.pi * 70 * t) * np.exp(-np.clip(t - 0.45, 0, None) / 0.03) * (t > 0.45)
save_wav("drawer", norm(dr, 0.8))

# sifon
t = t_(2.2)
fl = bandpass(rng.normal(0, 1, len(t)), 300, 3000) * np.sin(np.pi * t / 2.2) ** 0.5
fl *= 0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)
save_wav("flush", norm(fl, 0.8))

# kol cekme + zincir
t = t_(2.6)
lv = np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.07) * 1.2
ch = np.zeros_like(t)
for off in np.arange(0.3, 2.4, 0.11):
    m = t >= off
    ch += highpass(rng.normal(0, 1, len(t)), 1200) * np.exp(-np.clip(t - off, 0, None) / 0.02) * m * rng.uniform(0.3, 0.8)
ch += lowpass(rng.normal(0, 1, len(t)), 200) * np.sin(np.pi * t / 2.6) * 0.4
save_wav("lever", norm(lv + ch, 0.9))

# motor calisiyor
t = t_(3.0)
f = 38 + 22 * (1 - np.exp(-t / 0.5)) + 3 * np.sin(2 * np.pi * 12 * t)
ph = np.cumsum(f) / SR * 2 * np.pi
en = np.tanh(2.0 * (2 * ((ph / (2 * np.pi)) % 1) - 1)) * (0.7 + 0.3 * (rng.random(len(t)) > 0.2))
en = lowpass(en, 500) * np.clip(t / 0.3, 0, 1) * np.clip((3.0 - t) / 0.6, 0, 1)
save_wav("engine", norm(en, 0.9))

# kazandin
t = t_(3.0)
win = np.zeros_like(t)
for i, fr in enumerate((261.6, 329.6, 392.0, 523.3)):
    tt = np.clip(t - i * 0.4, 0, None)
    win += np.sin(2 * np.pi * fr * tt) * np.exp(-tt / 1.2) * (t >= i * 0.4)
save_wav("win", norm(win, 0.7))

# ============================================================ CANAVAR MODELLERI (sikistirilmis)
def pack_model(src_name, out_name):
    src = os.path.join(BASE, "tools", src_name)
    if not os.path.exists(src):
        print("yok:", src_name)
        return
    d = np.load(src)
    shape = tuple(int(v) for v in d["shape"])
    filled = np.unpackbits(d["filled"])[:np.prod(shape)].reshape(shape).astype(bool)
    pos = d["pos"].astype(np.int32)
    col = d["col"]
    DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    qpos, qdir, qcol = [], [], []
    for di, (dx, dy, dz) in enumerate(DIRS):
        nb = pos + np.array([dx, dy, dz])
        ok = ~filled[nb[:, 0], nb[:, 1], nb[:, 2]]
        qpos.append(pos[ok].astype(np.uint16))
        qdir.append(np.full(ok.sum(), di, np.uint8))
        qcol.append(col[ok])
    np.savez_compressed(os.path.join(BASE, out_name), qpos=np.concatenate(qpos), qdir=np.concatenate(qdir),
                        qcol=np.concatenate(qcol), K=int(d["K"]))
    print(out_name, "yuz sayisi", sum(len(a) for a in qpos))


pack_model("karakter_korku2.npz", "monster.npz")
pack_model("karakter_korku3.npz", "monster2.npz")
print("tamam")
