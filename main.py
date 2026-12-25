"""Macet3D - game pseudo-3D macet Jakarta, ringan untuk HP kelas bawah.

Jalan digambar perspektif dengan canvas Kivy biasa (bukan mesin 3D),
jadi build dan jalan di HP sama ringannya dengan game 2D kita.
Mobil pemain menghindari kendaraan lain: sentuh/tahan sisi kiri atau
kanan layar (atau tombol < >) untuk pindah jalur. Skor = jarak meter,
kecepatan naik pelan-pelan. Offline, tanpa izin apa pun.
"""
import random

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Quad, Rectangle, RoundedRectangle, Triangle
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

LANES = (-1.0, 0.0, 1.0)
# (nama, lebar relatif, tinggi relatif, warna bodi)
VEHICLES = [
    ("mobil", 1.0, 0.62, (0.85, 0.25, 0.20)),
    ("mobil", 1.0, 0.62, (0.20, 0.45, 0.85)),
    ("mobil", 1.0, 0.62, (0.92, 0.92, 0.92)),
    ("bus", 1.18, 1.05, (0.10, 0.55, 0.75)),      # bus kota biru
    ("bajaj", 0.72, 0.72, (0.95, 0.55, 0.10)),    # bajaj oranye
    ("truk", 1.15, 0.95, (0.25, 0.65, 0.35)),
]


class RoadView(Widget):
    """Seluruh gambar game di satu canvas; state TIDAK memakai nama
    properti Kivy (x/y/pos/size) supaya tidak tertimpa layout."""

    def __init__(self, game, **kwargs):
        super().__init__(**kwargs)
        self.game = game

    # ---------- proyeksi perspektif ----------
    def project(self, dist):
        """dist 0 = di bumper pemain, makin besar makin jauh.
        Balik (y layar, setengah lebar jalan di y itu, skala)."""
        w, h = self.width, self.height
        horizon = h * 0.62
        scale = 1.0 / (1.0 + dist * 0.055)
        y = horizon * (1.0 - scale)
        half = w * (0.055 + 0.415 * scale)
        return y, half, scale

    def lane_x(self, lane, dist):
        y, half, scale = self.project(dist)
        return self.width / 2.0 + lane * 0.62 * half, y, half, scale

    # ---------- gambar ----------
    def draw(self):
        g = self.game
        w, h = self.width, self.height
        if w < 50 or h < 50:
            return
        horizon = h * 0.62
        cx = w / 2.0
        self.canvas.clear()
        with self.canvas:
            # Langit senja berlapis
            for i, col in enumerate([
                (0.98, 0.55, 0.30), (0.96, 0.65, 0.38),
                (0.55, 0.45, 0.65), (0.25, 0.30, 0.55),
            ]):
                Color(*col)
                Rectangle(pos=(0, horizon + (h - horizon) * i / 4.0),
                          size=(w, (h - horizon) / 4.0 + 1))
            # Matahari rendah
            Color(1.0, 0.85, 0.45)
            r = w * 0.09
            Ellipse(pos=(cx - r, horizon + h * 0.02), size=(2 * r, 2 * r))
            # Siluet Monas di kejauhan (kiri tengah)
            Color(0.16, 0.14, 0.28)
            mx, mw, mh = cx - w * 0.17, w * 0.055, h * 0.15
            Triangle(points=[mx - mw, horizon, mx + mw, horizon,
                             mx, horizon + mh])
            Ellipse(pos=(mx - mw * 0.35, horizon + mh),
                    size=(mw * 0.7, mw * 0.7))
            # Tanah / trotoar
            Color(0.30, 0.42, 0.30)
            Rectangle(pos=(0, 0), size=(w, horizon))

            # Gedung-gedung pinggir jalan, bergeser mengikuti jarak
            seg = 12.0
            base = int(g.distance // seg)
            frac = g.distance % seg
            for side in (-1, 1):
                for i in range(9, -1, -1):
                    dist = i * seg - frac + seg
                    y, half, scale = self.project(dist)
                    rng = random.Random((base + i) * 7 + (3 if side > 0 else 11))
                    bw = w * 0.16 * scale + 4
                    bh = h * rng.uniform(0.10, 0.30) * scale + 4
                    bx = cx + side * (half + bw * rng.uniform(0.25, 0.8))
                    if side < 0:
                        bx -= bw
                    shade = rng.uniform(0.18, 0.38)
                    Color(shade, shade * 0.95, shade + 0.12)
                    Rectangle(pos=(bx, y), size=(bw, bh))
                    # jendela menyala
                    Color(1.0, 0.85, 0.45, 0.9)
                    for wy in range(1, 4):
                        for wx in range(1, 3):
                            if rng.random() < 0.55:
                                Rectangle(
                                    pos=(bx + bw * wx / 3.0, y + bh * wy / 4.0),
                                    size=(max(2, bw * 0.12), max(2, bh * 0.08)))

            # Badan jalan (trapesium perspektif)
            y0, half0, _ = self.project(0)
            y1, half1, _ = self.project(160)
            Color(0.22, 0.22, 0.25)
            Quad(points=[cx - half0, 0, cx + half0, 0,
                         cx + half1, y1, cx - half1, y1])
            # Garis tepi merah-putih + garis jalur putus-putus bergerak
            dash = 6.0
            off = g.distance % (dash * 2)
            for i in range(14):
                d_near = i * dash * 2 - off
                d_far = d_near + dash
                if d_far < 0:
                    continue
                yn, hn, _ = self.project(max(d_near, 0))
                yf, hf, _ = self.project(d_far)
                for side in (-1, 1):
                    Color(0.85, 0.20, 0.20) if i % 2 == 0 else Color(0.95, 0.95, 0.95)
                    Quad(points=[
                        cx + side * hn, yn, cx + side * hn * 1.045, yn,
                        cx + side * hf * 1.045, yf, cx + side * hf, yf])
                Color(0.95, 0.90, 0.55)
                for lane_edge in (-0.333, 0.333):
                    Quad(points=[
                        cx + lane_edge * 2 * hn * 0.62, yn,
                        cx + lane_edge * 2 * hn * 0.62 + max(2, hn * 0.02), yn,
                        cx + lane_edge * 2 * hf * 0.62 + max(1, hf * 0.02), yf,
                        cx + lane_edge * 2 * hf * 0.62, yf])

            # Kendaraan lain, jauh dulu baru dekat
            for car in sorted(g.traffic, key=lambda c: -c["dist"]):
                self._draw_vehicle(car)

            # Mobil pemain
            self._draw_player()

    def _draw_vehicle(self, car):
        w = self.width
        x, y, half, scale = self.lane_x(car["lane"], car["dist"])
        name, rel_w, rel_h, col = car["kind"]
        cw = w * 0.20 * rel_w * scale
        ch = cw * rel_h
        if cw < 3:
            return
        # bayangan
        Color(0, 0, 0, 0.35)
        Ellipse(pos=(x - cw * 0.55, y - ch * 0.06), size=(cw * 1.1, ch * 0.16))
        # roda
        Color(0.08, 0.08, 0.08)
        for s in (-1, 1):
            Rectangle(pos=(x + s * cw * 0.42 - cw * 0.07, y),
                      size=(cw * 0.14, ch * 0.28))
        # bodi
        Color(*col)
        RoundedRectangle(pos=(x - cw / 2, y + ch * 0.10),
                         size=(cw, ch * 0.90), radius=[cw * 0.10])
        # kaca belakang
        Color(0.12, 0.18, 0.28)
        RoundedRectangle(pos=(x - cw * 0.36, y + ch * 0.58),
                         size=(cw * 0.72, ch * 0.30), radius=[cw * 0.06])
        # lampu belakang
        Color(1.0, 0.15, 0.15)
        for s in (-1, 1):
            Rectangle(pos=(x + s * cw * 0.38 - cw * 0.08, y + ch * 0.30),
                      size=(cw * 0.16, ch * 0.12))
        # plat nomor
        Color(0.95, 0.95, 0.95)
        Rectangle(pos=(x - cw * 0.14, y + ch * 0.24), size=(cw * 0.28, ch * 0.10))

    def _draw_player(self):
        g = self.game
        w, h = self.width, self.height
        x, y, half, scale = self.lane_x(g.player_lane, 0)
        cw = w * 0.23
        ch = cw * 0.62
        base_y = h * 0.045
        lean = g.steer_dir * cw * 0.05
        Color(0, 0, 0, 0.40)
        Ellipse(pos=(x - cw * 0.58, base_y - ch * 0.05),
                size=(cw * 1.16, ch * 0.18))
        Color(0.08, 0.08, 0.08)
        for s in (-1, 1):
            Rectangle(pos=(x + s * cw * 0.44 - cw * 0.08, base_y),
                      size=(cw * 0.16, ch * 0.34))
        # bodi merah
        Color(0.80, 0.12, 0.14)
        RoundedRectangle(pos=(x - cw / 2, base_y + ch * 0.12),
                         size=(cw, ch * 0.62), radius=[cw * 0.12])
        # kabin
        Color(0.65, 0.08, 0.10)
        RoundedRectangle(pos=(x - cw * 0.38 + lean, base_y + ch * 0.66),
                         size=(cw * 0.76, ch * 0.40), radius=[cw * 0.10])
        Color(0.12, 0.18, 0.28)
        RoundedRectangle(pos=(x - cw * 0.32 + lean, base_y + ch * 0.74),
                         size=(cw * 0.64, ch * 0.26), radius=[cw * 0.06])
        # spoiler + lampu
        Color(0.15, 0.15, 0.18)
        Rectangle(pos=(x - cw * 0.52, base_y + ch * 0.86),
                  size=(cw * 1.04, ch * 0.09))
        Color(1.0, 0.20, 0.20)
        for s in (-1, 1):
            Rectangle(pos=(x + s * cw * 0.40 - cw * 0.09, base_y + ch * 0.38),
                      size=(cw * 0.18, ch * 0.13))
        Color(0.95, 0.95, 0.95)
        Rectangle(pos=(x - cw * 0.15, base_y + ch * 0.30),
                  size=(cw * 0.30, ch * 0.12))


class MacetGame(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = "menu"          # menu | main | tabrak
        self.player_lane = 0.0       # -1 kiri .. 1 kanan (kontinu)
        self.steer_dir = 0           # -1, 0, 1
        self.speed_val = 0.0         # meter/detik semu
        self.distance = 0.0
        self.score = 0
        self.bonus = 0
        self.best = 0
        self.traffic = []
        self.spawn_timer = 0.0
        self._touch_dirs = {}

        self.road = RoadView(self, size_hint=(1, 1))
        self.add_widget(self.road)

        self.hud = Label(text="", font_size="20sp", bold=True,
                         color=(1, 1, 1, 1), halign="left", valign="top",
                         size_hint=(1, 0.16), pos_hint={"x": 0.03, "top": 0.99})
        self.hud.bind(size=lambda *_: setattr(self.hud, "text_size", self.hud.size))
        self.add_widget(self.hud)

        self.center_label = Label(
            text="MACET JAKARTA 3D\n\nHindari kendaraan di depan!\n"
                 "Sentuh/tahan kiri atau kanan layar\nuntuk pindah jalur.",
            font_size="24sp", bold=True, color=(1, 1, 1, 1),
            halign="center", valign="middle",
            size_hint=(0.95, 0.45), pos_hint={"center_x": 0.5, "center_y": 0.72})
        self.center_label.bind(
            size=lambda *_: setattr(self.center_label, "text_size",
                                    self.center_label.size))
        self.add_widget(self.center_label)

        self.start_button = Button(
            text="MULAI", font_size="24sp", bold=True,
            background_normal="", background_color=(0.10, 0.55, 0.30, 1),
            size_hint=(0.55, 0.09), pos_hint={"center_x": 0.5, "y": 0.30})
        self.start_button.bind(on_press=lambda *_: self.start_game())
        self.add_widget(self.start_button)

        self.left_button = Button(
            text="<", font_size="34sp", bold=True,
            background_normal="", background_color=(0, 0, 0, 0.35),
            size_hint=(0.22, 0.13), pos_hint={"x": 0.02, "y": 0.02})
        self.right_button = Button(
            text=">", font_size="34sp", bold=True,
            background_normal="", background_color=(0, 0, 0, 0.35),
            size_hint=(0.22, 0.13), pos_hint={"right": 0.98, "y": 0.02})
        for btn, direction in ((self.left_button, -1), (self.right_button, 1)):
            btn.bind(on_press=lambda *_a, d=direction: self.set_steer(d))
            btn.bind(on_release=lambda *_a, d=direction: self.clear_steer(d))
            self.add_widget(btn)

        Window.bind(on_keyboard=self._on_keyboard)
        Clock.schedule_interval(self.update, 1.0 / 30.0)
        self._refresh_hud()

    # ---------- kendali ----------
    def set_steer(self, direction):
        self.steer_dir = direction

    def clear_steer(self, direction):
        if self.steer_dir == direction:
            self.steer_dir = 0

    def _on_keyboard(self, _win, key, *_args):
        if key == 276:      # kiri
            self.set_steer(-1)
        elif key == 275:    # kanan
            self.set_steer(1)
        elif key in (13, 32) and self.state != "main":
            self.start_game()
        return True

    def on_touch_down(self, touch):
        # Tombol-tombol menangani sentuhannya sendiri lebih dulu.
        for btn in (self.start_button, self.left_button, self.right_button):
            if btn.collide_point(*touch.pos) and btn.opacity > 0:
                return super().on_touch_down(touch)
        if self.state == "main":
            direction = -1 if touch.pos[0] < self.width / 2.0 else 1
            self._touch_dirs[touch.uid] = direction
            self.set_steer(direction)
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        direction = self._touch_dirs.pop(touch.uid, None)
        if direction is not None:
            self.clear_steer(direction)
            return True
        return super().on_touch_up(touch)

    # ---------- alur game ----------
    def start_game(self):
        self.state = "main"
        self.player_lane = 0.0
        self.steer_dir = 0
        self.speed_val = 14.0
        self.distance = 0.0
        self.score = 0
        self.bonus = 0
        self.traffic = []
        self.spawn_timer = 0.6
        self.center_label.opacity = 0
        self.start_button.opacity = 0
        self.start_button.disabled = True
        self._refresh_hud()

    def game_over(self):
        self.state = "tabrak"
        self.best = max(self.best, self.score)
        self.steer_dir = 0
        self.center_label.text = (
            "TABRAKAN!\n\nSkor: %d\nTerbaik: %d" % (self.score, self.best))
        self.center_label.opacity = 1
        self.start_button.text = "MAIN LAGI"
        self.start_button.opacity = 1
        self.start_button.disabled = False
        self._refresh_hud()

    def _spawn(self):
        lane = random.choice(LANES)
        # Jangan menutup semua jalur pada jarak yang sama.
        near = [c for c in self.traffic if c["dist"] > 85]
        if len({c["lane"] for c in near}) >= 2 and lane not in {c["lane"] for c in near}:
            lane = random.choice([c["lane"] for c in near])
        self.traffic.append({
            "lane": lane,
            "dist": 110.0,
            "kind": random.choice(VEHICLES),
            "passed": False,
        })

    def update(self, dt):
        if self.state == "main":
            dt = min(dt, 0.05)
            self.speed_val = min(38.0, self.speed_val + dt * 0.55)
            self.distance += self.speed_val * dt
            self.score = int(self.distance) + self.bonus
            # Pindah jalur halus, dibatasi tepi jalan.
            self.player_lane = max(-1.15, min(1.15,
                self.player_lane + self.steer_dir * dt * 2.6))
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self._spawn()
                gap = max(0.55, 1.35 - self.speed_val * 0.018)
                self.spawn_timer = gap * random.uniform(0.8, 1.25)
            for car in self.traffic:
                # Kendaraan lain lebih lambat dari pemain.
                car["dist"] -= (self.speed_val * 0.72) * dt
                if not car["passed"] and car["dist"] < -2:
                    car["passed"] = True
                    self.bonus += 25
                    self.score += 25
                if (car["dist"] < 3.2 and car["dist"] > -2.0
                        and abs(car["lane"] - self.player_lane) < 0.55):
                    self.game_over()
                    break
            self.traffic = [c for c in self.traffic if c["dist"] > -6]
            self._refresh_hud()
        self.road.draw()

    def _refresh_hud(self):
        kmh = int(self.speed_val * 3.2) if self.state == "main" else 0
        self.hud.text = "Skor: %d   Terbaik: %d\n%d km/jam" % (
            self.score, max(self.best, self.score), kmh)


class Macet3DApp(App):
    title = "Macet3D"

    def build(self):
        self.game = MacetGame()
        return self.game


if __name__ == "__main__":
    Macet3DApp().run()
