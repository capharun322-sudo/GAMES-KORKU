# -*- coding: utf-8 -*-
"""
MALIKANE - bodrum, 3 kat, cati kati ve bahceli korku oyunu (Panda3D)
Kontroller: W A S D yuru | SHIFT kos | Fare bak | F fener | E etkilesim | G birak | ESC cikis
"""
import os
import sys
import math
import random
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)


def log_error(text):
    for p in (os.path.join(BASE, "malikane_hata.txt"), os.path.join(os.path.expanduser("~"), "malikane_hata.txt")):
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write(text + "\n")
            return
        except Exception:
            continue


try:
    import numpy as np
    from panda3d.core import (loadPrcFileData, Filename, AmbientLight, Spotlight, PerspectiveLens, Fog,
                              GeomVertexArrayFormat, GeomVertexFormat, GeomVertexData, GeomVertexWriter,
                              Geom, GeomTriangles, GeomNode, InternalName, SamplerState, WindowProperties,
                              CardMaker, TransparencyAttrib, TextNode, KeyboardButton, ClockObject,
                              Point3, AntialiasAttrib)

    loadPrcFileData("", """
window-title Malikane
win-size 1280 720
sync-video true
audio-library-name p3openal_audio
framebuffer-multisample true
multisamples 4
show-frame-rate-meter false
""")
    from direct.showbase.ShowBase import ShowBase
    from direct.gui.OnscreenText import OnscreenText
    from direct.gui.OnscreenImage import OnscreenImage
    from direct.interval.LerpInterval import LerpPosInterval, LerpHprInterval
    import logic as L
    import meshbuild as M
except Exception:
    log_error("IMPORT HATASI:\n" + traceback.format_exc())
    raise


def enum(cls, *names):
    for n in names:
        if hasattr(cls, n):
            return getattr(cls, n)
    raise AttributeError(names)


UH_STATIC = enum(Geom, "UH_static", "UHStatic")
NT_F32 = enum(Geom, "NT_float32", "NTFloat32")
NT_U32 = enum(Geom, "NT_uint32", "NTUint32")
C_POINT = enum(Geom, "C_point", "CPoint")
C_NORMAL = enum(Geom, "C_normal", "CNormal")
C_TEXCOORD = enum(Geom, "C_texcoord", "CTexcoord")
C_COLOR = enum(Geom, "C_color", "CColor")
FT_NEAREST = enum(SamplerState, "FT_nearest", "FTNearest")
FT_NEAREST_MIP = enum(SamplerState, "FT_nearest_mipmap_linear", "FTNearestMipmapLinear")
M_ALPHA = enum(TransparencyAttrib, "M_alpha", "MAlpha")

_FMT = None


def get_format():
    global _FMT
    if _FMT is None:
        arr = GeomVertexArrayFormat()
        arr.addColumn(InternalName.getVertex(), 3, NT_F32, C_POINT)
        arr.addColumn(InternalName.getNormal(), 3, NT_F32, C_NORMAL)
        arr.addColumn(InternalName.getTexcoord(), 2, NT_F32, C_TEXCOORD)
        arr.addColumn(InternalName.getColor(), 4, NT_F32, C_COLOR)
        f = GeomVertexFormat()
        f.addArray(arr)
        _FMT = GeomVertexFormat.registerFormat(f)
    return _FMT


def make_geom_node(name, arrs):
    V, N, T, C, I = arrs
    fmt = get_format()
    n = len(V)
    inter = np.ascontiguousarray(np.concatenate([V, N, T, C], axis=1).astype("<f4"))
    vdata = None
    # --- hizli yol
    try:
        vd = GeomVertexData(name, fmt, UH_STATIC)
        vd.uncleanSetNumRows(n)
        mv = memoryview(vd.modifyArray(0)).cast("B")
        mv[:] = inter.tobytes()
        vdata = vd
    except Exception:
        vdata = None
    # --- yavas ama garanti yol
    if vdata is None:
        vdata = GeomVertexData(name, fmt, UH_STATIC)
        vdata.setNumRows(n)
        vw = GeomVertexWriter(vdata, "vertex")
        nw = GeomVertexWriter(vdata, "normal")
        tw = GeomVertexWriter(vdata, "texcoord")
        cw = GeomVertexWriter(vdata, "color")
        for v, nn, t, c in zip(V.tolist(), N.tolist(), T.tolist(), C.tolist()):
            vw.addData3(v[0], v[1], v[2])
            nw.addData3(nn[0], nn[1], nn[2])
            tw.addData2(t[0], t[1])
            cw.addData4(c[0], c[1], c[2], c[3])
    prim = GeomTriangles(UH_STATIC)
    prim.setIndexType(NT_U32)
    ok = False
    try:
        idx = np.ascontiguousarray(I.reshape(-1).astype("<u4"))
        arr = prim.modifyVertices(len(idx))
        mv = memoryview(arr).cast("B")
        mv[:] = idx.tobytes()
        ok = prim.getNumVertices() == len(idx)
    except Exception:
        ok = False
    if not ok:
        prim = GeomTriangles(UH_STATIC)
        prim.setIndexType(NT_U32)
        for a, b, c in I.tolist():
            prim.addVertices(a, b, c)
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


def clamp(v, a, b):
    return max(a, min(b, v))


class Game(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)
        self.disableMouse()
        self.setBackgroundColor(0, 0, 0)
        self.render.setAntialias(AntialiasAttrib.MAuto)
        self.clock = ClockObject.getGlobalClock()
        self.camLens.setFov(80)
        self.camLens.setNearFar(0.05, 120)

        props = WindowProperties()
        props.setCursorHidden(True)
        try:
            props.setMouseMode(enum(WindowProperties, "M_confined", "MConfined"))
        except Exception:
            pass
        self.win.requestProperties(props)

        self.font = self.loader.loadFont(Filename.fromOsSpecific(os.path.join(BASE, "assets", "font.ttf")))
        self.font.setPixelsPerUnit(72)

        self.state = "loading"
        self.pitch = 0.0
        self.mouse_ready = False
        self.bob = 0.0
        self.step_t = 0.0
        self.mstep_t = 0.0
        self.near = 0.0
        self.near_t = 0.0
        self.scare_t = 0.0
        self.flick = 1.0

        self.build_overlays()
        self.loading_text = OnscreenText(text="Malikane yükleniyor...", pos=(0, 0), scale=0.09,
                                         fg=(0.8, 0.1, 0.1, 1), font=self.font, parent=self.aspect2d)
        self.graphicsEngine.renderFrame()
        self.graphicsEngine.renderFrame()

        self.world = L.World(seed=11)
        self.load_sounds()
        self.build_lights()
        self.build_world()
        self.build_hud()
        self.loading_text.destroy()
        self.show_menu()

        self.accept("escape", self.userExit)
        self.accept("enter", self.on_enter)
        self.accept("e", self.on_e)
        self.accept("f", self.on_f)
        self.accept("r", self.on_r)
        self.accept("g", self.on_g)
        self.taskMgr.add(self.update, "update")

    # ------------------------------------------------------------ kurulum
    def tex(self, name):
        path = os.path.join(BASE, "assets", name + ".png")
        t = self.loader.loadTexture(Filename.fromOsSpecific(path))
        t.setMagfilter(FT_NEAREST)
        t.setMinfilter(FT_NEAREST_MIP)
        t.setAnisotropicDegree(4)
        return t

    def load_sounds(self):
        self.snd = {}
        for n in ("ambient", "heartbeat", "breath", "step1", "step2", "monster_step", "door_open", "door_locked",
                  "pickup", "click", "growl", "scream", "win", "creak", "drawer", "flush", "lever", "engine"):
            try:
                self.snd[n] = self.loader.loadSfx(Filename.fromOsSpecific(os.path.join(BASE, "sounds", n + ".wav")))
            except Exception:
                self.snd[n] = None
        for n, v in (("ambient", 0.5), ("heartbeat", 0.0), ("breath", 0.0)):
            s = self.snd.get(n)
            if s:
                s.setLoop(True)
                s.setVolume(v)
        self.snd_started = False

    def play(self, name, vol=1.0, rate=1.0):
        s = self.snd.get(name)
        if s:
            s.setVolume(clamp(vol, 0, 1))
            s.setPlayRate(rate)
            s.play()

    def build_lights(self):
        amb = AmbientLight("amb")
        amb.setColor((0.07, 0.07, 0.09, 1))
        self.render.setLight(self.render.attachNewNode(amb))
        spot = Spotlight("flash")
        spot.setColor((1.0, 0.93, 0.78, 1))
        lens = PerspectiveLens()
        lens.setFov(58)
        spot.setLens(lens)
        spot.setExponent(12)
        spot.setAttenuation((1.0, 0.03, 0.022))
        self.spot = spot
        self.flashNP = self.camera.attachNewNode(spot)
        self.render.setLight(self.flashNP)
        fog = Fog("fog")
        fog.setColor(0, 0, 0)
        fog.setExpDensity(0.05)
        self.render.setFog(fog)

    def build_world(self):
        w = self.world
        static = M.build_static(w)
        matmap = {"floor_wood": "floor_wood", "floor_tile": "floor_tile", "floor_conc": "floor_conc",
                  "ceiling": "ceiling", "wood": "wood", "fabric": "fabric", "stone": "stone", "crate": "crate",
                  "door": "door", "grass": "grass", "water": "water", "leaf": "leaf",
                  "wall0": "wallb", "wall1": "wall0", "wall2": "wall1", "wall3": "wall2", "wall4": "wall3"}
        self.textures = {}
        self.level_np = []
        for l in range(L.LEVELS):
            root = self.render.attachNewNode("level%d" % l)
            for mat, arrs in static[l].items():
                np_ = root.attachNewNode(make_geom_node("%s_%d" % (mat, l), arrs))
                tn = matmap.get(mat)
                if tn:
                    if tn not in self.textures:
                        self.textures[tn] = self.tex(tn)
                    np_.setTexture(self.textures[tn])
            self.level_np.append(root)
        # kapilar
        self.door_np = {}
        door_tex = self.tex("door")
        for key, d in w.doors.items():
            pos, off, arrs = M.door_geometry(w, d)
            n = self.level_np[d.level].attachNewNode(make_geom_node("door", arrs))
            n.setTexture(door_tex)
            n.setPos(*pos)
            closed = Point3(*pos)
            opened = Point3(pos[0] + off[0], pos[1] + off[1], pos[2] + off[2])
            self.door_np[key] = {"np": n, "closed": closed, "open": opened, "is_open": False, "ival": None}
        # kopru ve demir kapi
        bpos, barrs = M.bridge_geometry()
        self.bridge_np = self.level_np[1].attachNewNode(make_geom_node("bridge", barrs))
        self.bridge_np.setTexture(self.tex("wood"))
        self.bridge_np.setPos(*bpos)
        self.bridge_np.setP(72)
        self.bridge_state = False
        self.bridge_ival = None
        garrs = M.gate_geometry()
        if garrs is not None:
            self.level_np[1].attachNewNode(make_geom_node("gate", garrs))
        # esyalar
        self.item_np = []
        names = ["battery", "note", "key"] + ["part%d" % i for i in range(1, 8)]
        meshes = {k: M.item_mesh(k) for k in names}
        for it in w.items:
            nm = it["type"] if it["type"] in ("battery", "note", "key") else "part%d" % it["no"]
            n = self.render.attachNewNode(make_geom_node(nm, meshes[nm]))
            n.setLightOff()
            if it["type"] == "key":
                n.setScale(1.6)
            elif it["type"] == "part":
                n.setScale(1.5)
            self.item_np.append(n)
        # canavarlar
        self.monster_nps = []
        for i, fn in enumerate(("monster.npz", "monster2.npz")):
            arrs = M.monster_arrays(os.path.join(BASE, fn))
            n = self.render.attachNewNode(make_geom_node("monster%d" % i, arrs))
            if i == 0:
                mamb = AmbientLight("mamb")
                mamb.setColor((0.20, 0.19, 0.19, 1))
                n.setLight(self.render.attachNewNode(mamb))
            n.setTwoSided(False)
            self.monster_nps.append(n)

    def build_overlays(self):
        cm = CardMaker("dark")
        cm.setFrame(-6, 6, -4, 4)
        self.dark = self.aspect2d.attachNewNode(cm.generate())
        self.dark.setTransparency(M_ALPHA)
        self.dark.setColor(0, 0, 0, 1)
        cm2 = CardMaker("flash")
        cm2.setFrame(-6, 6, -4, 4)
        self.redflash = self.aspect2d.attachNewNode(cm2.generate())
        self.redflash.setTransparency(M_ALPHA)
        self.redflash.setColor(0.6, 0, 0, 0)

    def txt(self, text, pos, scale, parent, align=TextNode.ALeft, fg=(0.9, 0.9, 0.9, 1)):
        return OnscreenText(text=text, pos=pos, scale=scale, fg=fg, shadow=(0, 0, 0, 1), align=align,
                            font=self.font, parent=parent, mayChange=True)

    def bar(self, parent, x, y, w, h, color):
        cm = CardMaker("bar")
        cm.setFrame(0, w, 0, h)
        bg = parent.attachNewNode(cm.generate())
        bg.setPos(x, 0, y)
        bg.setColor(0.1, 0.1, 0.1, 0.8)
        bg.setTransparency(M_ALPHA)
        fg = parent.attachNewNode(cm.generate())
        fg.setPos(x, 0, y)
        fg.setColor(*color)
        return bg, fg

    def build_hud(self):
        self.hud_nodes = []
        tl, bl, tr, bc = self.a2dTopLeft, self.a2dBottomLeft, self.a2dTopRight, self.a2dBottomCenter
        self.t_goal = self.txt("", (0.04, -0.09), 0.05, tl)
        self.t_keys = self.txt("", (0.04, -0.16), 0.045, tl, fg=(1, 0.85, 0.3, 1))
        self.t_level = self.txt("", (-0.04, -0.09), 0.055, tr, align=TextNode.ARight)
        self.t_pil = self.txt("PİL", (0.04, 0.115), 0.04, bl)
        self.t_gu = self.txt("GÜÇ", (0.04, 0.05), 0.04, bl)
        self.b_pil = self.bar(bl, 0.2, 0.115, 0.4, 0.03, (0.9, 0.8, 0.2, 1))
        self.b_gu = self.bar(bl, 0.2, 0.05, 0.4, 0.03, (0.3, 0.8, 0.4, 1))
        self.t_hint = self.txt("", (0, 0.28), 0.055, bc, align=TextNode.ACenter, fg=(1, 1, 1, 1))
        self.t_list = self.txt("", (0.06, 0.25), 0.05, self.a2dLeftCenter, fg=(0.95, 0.9, 0.7, 1))
        self.t_msg = self.txt("", (0, 0.45), 0.06, bc, align=TextNode.ACenter, fg=(1, 0.9, 0.6, 1))
        self.cross = OnscreenText(text="·", pos=(0, -0.02), scale=0.12, fg=(1, 1, 1, 0.7), parent=self.aspect2d,
                                  font=self.font)
        self.hud_nodes = [self.t_goal, self.t_keys, self.t_level, self.t_pil, self.t_gu, self.b_pil[0],
                          self.b_pil[1], self.b_gu[0], self.b_gu[1], self.t_hint, self.t_msg, self.t_list, self.cross]
        self.t_title = OnscreenText(text="MALİKANE", pos=(0, 0.35), scale=0.2, fg=(0.75, 0.05, 0.05, 1),
                                    shadow=(0, 0, 0, 1), font=self.font, parent=self.aspect2d, mayChange=True)
        self.t_sub = OnscreenText(text="", pos=(0, 0.1), scale=0.055, fg=(0.85, 0.85, 0.85, 1),
                                  font=self.font, parent=self.aspect2d, mayChange=True)
        self.t_big = OnscreenText(text="", pos=(0, -0.7), scale=0.075, fg=(0.9, 0.1, 0.1, 1),
                                  font=self.font, parent=self.aspect2d, mayChange=True)

    def set_hud(self, visible):
        for n in self.hud_nodes:
            (n.show if visible else n.hide)()

    # ------------------------------------------------------------ ekranlar
    def show_menu(self):
        self.state = "menu"
        self.dark.setColor(0, 0, 0, 1)
        self.set_hud(False)
        self.t_title.setText("MALİKANE")
        self.t_title.show()
        self.t_sub.setText(
            "Malikanenin bodrumunda eski bir Toyota var. Eksik parçaları bul, köprüyü indir, kaç.\n"
            "Çatı katındaki şeyin boynunda bodrumun anahtarı var. Ona ışık tut, bayılt, anahtarı al.\n"
            "Aynı anda sadece 1 eşya taşıyabilirsin. Gıcırdayan tahtalara dikkat!\n\n"
            "W A S D: yürü   SHIFT: koş   Fare: bak   F: fener   E: kullan   G: bırak   ESC: çıkış\n\n"
            "Başlamak için ENTER")
        self.t_sub.show()
        self.t_big.setText("")
        self.redflash.setColor(0.6, 0, 0, 0)
        if not hasattr(self, "hero_img"):
            try:
                self.hero_img = OnscreenImage(image=self.tex("hero"), pos=(1.05, 0, 0.0), scale=0.4,
                                              parent=self.aspect2d)
            except Exception:
                self.hero_img = None
        if self.hero_img:
            self.hero_img.show()

    def start_game(self):
        self.state = "play"
        self.dark.setColor(0, 0, 0, 0)
        self.t_title.hide()
        self.t_sub.hide()
        if getattr(self, "hero_img", None):
            self.hero_img.hide()
        self.t_big.setText("")
        self.set_hud(True)
        self.world.say("Bodrumdaki eski Toyota'yı bul... ama önce bodrumun anahtarı lazım.", 7.0)
        self.mouse_ready = False
        self.pitch = 0.0
        self.camLens.setFov(80)
        for n in self.monster_nps:
            n.reparentTo(self.render)
            n.setScale(1)
            n.setHpr(0, 0, 0)
        self.bridge_np.setP(72)
        self.bridge_state = False
        if not self.snd_started:
            self.snd_started = True
            for n in ("ambient", "heartbeat", "breath"):
                if self.snd.get(n):
                    self.snd[n].play()

    def restart(self):
        self.world.reset()
        for key, d in self.door_np.items():
            if d["ival"]:
                d["ival"].pause()
            d["np"].setPos(d["closed"])
            d["is_open"] = False
        self.scare_t = 0.0
        self.start_game()

    def on_enter(self):
        if self.state == "menu":
            self.start_game()

    def on_r(self):
        if self.state in ("dead", "won"):
            self.restart()

    def on_f(self):
        if self.state != "play":
            return
        w = self.world
        if w.battery > 0:
            w.flash_on = not w.flash_on
            self.play("click", 0.6)
        else:
            w.say("Pil bitti.", 2.0)

    def on_e(self):
        if self.state != "play":
            return
        self.world.interact()
        self.handle_events()

    def on_g(self):
        if self.state != "play":
            return
        self.world.drop()
        self.handle_events()

    # ------------------------------------------------------------ yardimcilar
    def down(self, ch):
        return self.mouseWatcherNode.isButtonDown(KeyboardButton.asciiKey(ch))

    def door_sound_vol(self, d):
        dx = (d.x + 0.5) * L.TILE - self.world.px
        dy = (d.y + 0.5) * L.TILE - self.world.py
        dist = math.hypot(dx, dy) + abs(d.level - self.world.level) * 8
        return clamp(1.0 - dist / 30.0, 0.05, 1.0)

    def handle_events(self):
        w = self.world
        for ev in w.events:
            kind = ev[0]
            if kind == "sound":
                _, name, x, y, lvl, vol = ev
                dist = math.hypot(x - w.px, y - w.py) + abs(lvl - w.level) * 8
                self.play(name, clamp(vol * (1.0 - dist / 38.0), 0.05, 1.0))
            elif kind == "door":
                self.play("door_open", self.door_sound_vol(ev[1]))
            elif kind == "locked":
                self.play("door_locked", 0.9)
            elif kind in ("item", "install"):
                self.play("pickup", 0.7)
            elif kind == "click":
                self.play("click", 0.8)
            elif kind == "bridge":
                self.play("lever", 1.0)
            elif kind == "stun":
                self.play("growl", 0.6, 0.7)
            elif kind == "monster_alert":
                self.play("growl", 0.9)
            elif kind == "caught":
                self.start_jumpscare(ev[1])
            elif kind == "win":
                self.state = "won"
                self.play("engine", 1.0)
                self.play("win", 0.9)
                self.dark.setColor(0, 0, 0, 0.85)
                self.set_hud(False)
                self.t_title.setText("KAÇTIN!")
                self.t_title.show()
                self.t_sub.setText("Toyota'yı çalıştırdın, köprüyü geçip demir kapıyı kırdın.\n"
                                   "Malikaneden sağ çıktın... şimdilik.\n\nTekrar oynamak için R")
                self.t_sub.show()
        w.events = []

    def start_jumpscare(self, m):
        self.state = "dead"
        self.scare_t = 0.0
        w = self.world
        self.set_hud(False)
        for n in ("heartbeat", "breath", "ambient"):
            if self.snd.get(n):
                self.snd[n].setVolume(0)
        self.play("scream", 1.0)
        self.scare_np = self.monster_nps[0 if m.kind == "stalker" else 1]
        for n in self.monster_nps:
            n.hide()
        hr = math.radians(w.heading)
        fx, fy = -math.sin(hr), math.cos(hr)
        z = w.floor_z(w.level, w.px, w.py)
        self.scare_np.setHpr(w.heading + 180, 0, 0)
        self.scare_np.setPos(w.px + fx * 1.15, w.py + fy * 1.15, z - 1.2)
        self.scare_np.show()
        self.camLens.setFov(70)
        self.spot.setColor((1, 1, 1, 1))
        w.flash_on = True
        self.render.setLight(self.flashNP)

    # ------------------------------------------------------------ ana dongu
    def update(self, task):
        dt = min(self.clock.getDt(), 0.05)
        w = self.world
        if self.state == "play":
            self.update_play(dt)
        elif self.state == "dead":
            self.update_dead(dt)
        self.update_visibility()
        self.sync_doors()
        return task.cont

    def update_play(self, dt):
        w = self.world
        # fare
        wp = self.win.getProperties()
        cx, cy = wp.getXSize() // 2, wp.getYSize() // 2
        if wp.getForeground():
            md = self.win.getPointer(0)
            if self.mouse_ready:
                w.heading -= (md.getX() - cx) * 0.11
                self.pitch = clamp(self.pitch - (md.getY() - cy) * 0.11, -80, 80)
            self.win.movePointer(0, cx, cy)
            self.mouse_ready = True
        # klavye
        fwd = (1 if self.down("w") else 0) - (1 if self.down("s") else 0)
        strafe = (1 if self.down("d") else 0) - (1 if self.down("a") else 0)
        sprint = self.mouseWatcherNode.isButtonDown(KeyboardButton.lshift()) or \
            self.mouseWatcherNode.isButtonDown(KeyboardButton.rshift())
        w.step(dt, fwd, strafe, sprint)
        self.handle_events()
        if self.state != "play":
            return
        # kamera
        z = w.floor_z(w.level, w.px, w.py)
        if w.moving:
            self.bob += dt * (11 if w.sprinting else 7.5)
        by = math.sin(self.bob) * (0.07 if w.sprinting else 0.04)
        self.camera.setPos(w.px, w.py, z + L.EYE + by)
        self.camera.setHpr(w.heading, self.pitch, math.sin(self.bob * 0.5) * 0.4 if w.moving else 0)
        # adim sesleri
        if w.moving:
            self.step_t -= dt
            if self.step_t <= 0:
                self.play(random.choice(("step1", "step2")), 0.55 if w.sprinting else 0.35)
                self.step_t = 0.34 if w.sprinting else 0.55
        else:
            self.step_t = 0.0
        # fener
        if w.flash_on:
            self.render.setLight(self.flashNP)
            v = 1.0
            if w.battery < 22:
                self.flick -= dt
                if self.flick <= 0:
                    self.flick = random.uniform(0.05, 0.5)
                    v = random.choice((0.0, 0.4, 1.0, 0.7))
                    self._flick_v = v
                v = getattr(self, "_flick_v", 1.0)
            self.spot.setColor((v, v * 0.93, v * 0.78, 1))
        else:
            self.render.clearLight(self.flashNP)
        # canavarlar
        for i, m in enumerate(w.monsters):
            n = self.monster_nps[i]
            mz = w.floor_z(m.level, m.x, m.y)
            if m.kind == "spider" and m.state == "ceil":
                n.setPos(m.x, m.y, (m.level + 1) * L.FH + 0.02)
                n.setHpr(m.facing, 0, 180)
            elif m.state == "stunned":
                n.setPos(m.x, m.y, mz + 0.6)
                n.setHpr(m.facing, 0, 90)
            else:
                n.setPos(m.x, m.y, mz + (math.sin(self.clock.getFrameTime() * 9) * 0.04 if m.kind == "spider" else 0))
                n.setHpr(m.facing, 0, 0)
            if m.path and m.state not in ("stunned", "ceil"):
                m.step_t -= dt
                if m.step_t <= 0:
                    dist = math.hypot(w.px - m.x, w.py - m.y)
                    vol = clamp(1 - dist / 26, 0, 1) * (1.0 if m.level == w.level else 0.55)
                    self.play("monster_step", vol, 1.0 if m.kind == "stalker" else 1.5)
                    m.step_t = 0.4 if m.state == "chase" else 0.75
        # kalp atisi / nefes
        self.near_t -= dt
        if self.near_t <= 0:
            self.near_t = 0.5
            plen = w.monster_path_len()
            self.near = clamp(1 - plen / 22.0, 0, 1)
        hb, br = self.snd.get("heartbeat"), self.snd.get("breath")
        if hb:
            hb.setVolume(self.near * 0.95)
            hb.setPlayRate(1.0 + self.near * 0.9)
        if br:
            br.setVolume(max(0.0, self.near - 0.4) * 1.3)
        # HUD
        self.update_hud()

    def update_dead(self, dt):
        self.scare_t += dt
        w = self.world
        n = self.scare_np
        z = w.floor_z(w.level, w.px, w.py)
        sh = max(0.0, 1.2 - self.scare_t) * 0.06
        self.camera.setPos(w.px + random.uniform(-sh, sh), w.py + random.uniform(-sh, sh),
                           z + L.EYE + random.uniform(-sh, sh))
        self.camera.lookAt(n.getPos() + Point3(0, 0, 1.6))
        a = 0.55 if int(self.scare_t * 18) % 2 == 0 and self.scare_t < 0.9 else 0.0
        self.redflash.setColor(0.7, 0, 0, a)
        n.setZ(n.getZ() + math.sin(self.scare_t * 30) * 0.002)
        if self.scare_t > 3.0:
            self.dark.setColor(0, 0, 0, min(0.8, (self.scare_t - 3.0) * 0.8))
            self.t_big.setText("YAKALANDIN\nYeniden denemek için R")

    def update_hud(self):
        w = self.world
        miss = len(w.car_parts_missing())
        if w.carry is None and not w.installed and w.doors and not any(d.open and d.key for d in w.doors.values()) \
                and w.level != 0:
            goal = "Hedef: çatı katındaki canavarı bayılt, anahtarı al, bodruma in"
        elif miss:
            goal = "Hedef: Toyota için %d parça daha bul (garajdaki arabaya dokun)" % miss
        elif not w.bridge_down:
            goal = "Hedef: makine odasındaki kolu çek, köprüyü indir"
        else:
            goal = "Hedef: Toyota'ya git ve kaç!"
        self.t_goal.setText(goal)
        cn = w.carry_name()
        self.t_keys.setText("Elindeki: " + (cn if cn else "-") + "    (G: bırak)")
        self.t_level.setText(w.area_name())
        self.b_pil[1].setSx(max(0.001, w.battery / 100.0))
        self.b_gu[1].setSx(max(0.001, w.stamina / 100.0))
        self.t_msg.setText(w.msg if w.msg_t > 0 else "")
        self.t_list.setText(w.checklist() if w.list_t > 0 else "")
        tgt = w.nearest_target()
        hint = ""
        if tgt:
            kind, obj = tgt
            if kind == "door":
                hint = "E: Aç" if not obj.open else "E: Kapat"
                if obj.locked:
                    hint = "E: Kilitli kapı"
            elif kind == "item":
                if obj["type"] == "part":
                    hint = "E: " + L.PART_NAMES[obj["no"]] + " al"
                else:
                    hint = {"key": "E: Anahtarı al", "battery": "E: Pili al", "note": "E: Notu oku"}[obj["type"]]
            elif kind == "monster":
                hint = "E: Boynundaki anahtarı al"
            elif kind == "car":
                hint = "E: Parçayı tak" if (w.carry and w.carry["type"] == "part") else "E: Toyota'yı incele"
            else:
                k = w.decor.get(obj)
                hint = "E: Kolu çek" if k == "kol" else "E: Bak"
        self.t_hint.setText(hint)

    def update_visibility(self):
        w = self.world
        lv = w.level
        for l, n in enumerate(self.level_np):
            if abs(l - lv) <= 1:
                n.show()
            else:
                n.hide()
        if self.state == "play":
            for i, m in enumerate(w.monsters):
                if abs(m.level - lv) <= 1:
                    self.monster_nps[i].show()
                else:
                    self.monster_nps[i].hide()
        t = self.clock.getFrameTime()
        for i, it in enumerate(w.items):
            n = self.item_np[i]
            if it["taken"] or it["hidden"] or abs(it["level"] - lv) > 1:
                n.hide()
                continue
            n.show()
            key = (it["level"], it["x"], it["y"])
            on_top = key in w.decor
            n.setPos((it["x"] + 0.5) * L.TILE, (it["y"] + 0.5) * L.TILE,
                     it["level"] * L.FH + (1.0 if on_top else 0.15) + math.sin(t * 2 + i) * 0.03)
            if it["type"] in ("battery", "note", "key"):
                n.setH(t * 90)
        # kopru
        if w.bridge_down != self.bridge_state:
            self.bridge_state = w.bridge_down
            if self.bridge_ival:
                self.bridge_ival.pause()
            self.bridge_ival = LerpHprInterval(self.bridge_np, 3.5, Point3(0, 0 if w.bridge_down else 72, 0),
                                               blendType="easeInOut")
            self.bridge_ival.start()

    def sync_doors(self):
        for key, d in self.world.doors.items():
            st = self.door_np[key]
            if d.open != st["is_open"]:
                st["is_open"] = d.open
                if st["ival"]:
                    st["ival"].pause()
                target = st["open"] if d.open else st["closed"]
                st["ival"] = LerpPosInterval(st["np"], 0.8, target, blendType="easeInOut")
                st["ival"].start()


def main():
    try:
        Game().run()
    except SystemExit:
        raise
    except Exception:
        log_error("OYUN HATASI:\n" + traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
