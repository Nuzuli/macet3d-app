"""Uji asap headless Macet3D. Jalankan dari folder aplikasi:
xvfb-run -a python tests/smoke_ui.py
WAJIB lolos sebelum rilis (py_compile tidak menangkap error properti Kivy).
"""
import os
import sys
import traceback

sys.path.insert(0, os.getcwd())
from kivy.config import Config
Config.set("graphics", "headless", "1")
Config.set("graphics", "width", "420")
Config.set("graphics", "height", "800")


class FakeTouch:
    def __init__(self, pos, uid=1):
        self.pos = pos
        self.uid = uid
        self.ud = {}


try:
    import main as m
    from kivy.base import EventLoop
    from kivy.core.window import Window

    app = m.Macet3DApp()
    root = app.build()
    game = app.game
    Window.add_widget(root)
    for _ in range(10):
        EventLoop.idle()
    root.size = (420, 800)
    game.road.size = (420, 800)
    for _ in range(5):
        EventLoop.idle()

    # Menu tampil, tombol di dalam jendela
    assert game.state == "menu"
    assert "MACET" in game.center_label.text
    for btn in (game.start_button, game.left_button, game.right_button):
        assert 0 <= btn.x and btn.right <= 421, (btn.text, btn.pos, btn.size)
        assert 0 <= btn.y and btn.top <= 801, (btn.text, btn.pos, btn.size)
    print("MENU + TOMBOL OK")

    # Tekan MULAI lewat dispatch tombol asli
    game.start_button.dispatch("on_press")
    assert game.state == "main" and game.start_button.disabled
    print("MULAI OK")

    # Tombol kanan mengubah jalur pemain, lalu berhenti saat dilepas
    lane0 = game.player_lane
    game.right_button.dispatch("on_press")
    assert game.steer_dir == 1
    for _ in range(10):
        game.update(1.0 / 30.0)
    assert game.player_lane > lane0 + 0.5, game.player_lane
    game.right_button.dispatch("on_release")
    assert game.steer_dir == 0
    print("TOMBOL KANAN OK, jalur =", round(game.player_lane, 2))

    # Sentuh sisi kiri layar menggerakkan ke kiri, lepas = berhenti
    game.on_touch_down(FakeTouch((40, 400), uid=7))
    assert game.steer_dir == -1
    for _ in range(15):
        game.update(1.0 / 30.0)
    assert game.player_lane < 0, game.player_lane
    game.on_touch_up(FakeTouch((40, 400), uid=7))
    assert game.steer_dir == 0
    print("SENTUH KIRI OK, jalur =", round(game.player_lane, 2))

    # Jalur tidak pernah keluar jalan walau ditahan lama
    game.left_button.dispatch("on_press")
    for _ in range(120):
        game.update(1.0 / 30.0)
    assert game.player_lane >= -1.15, game.player_lane
    game.left_button.dispatch("on_release")
    print("BATAS JALUR OK")

    # Skor bertambah saat jalan, kendaraan muncul
    assert game.score > 0 and game.distance > 0
    for _ in range(90):
        game.update(1.0 / 30.0)
    assert len(game.traffic) >= 1, "tidak ada kendaraan muncul"
    print("SKOR + LALU LINTAS OK, skor =", game.score,
          "kendaraan =", len(game.traffic))

    # Screenshot saat bermain (kendaraan ditaruh terlihat) untuk inspeksi
    game.state = "main"
    game.player_lane = 0.0
    game.traffic = [
        {"lane": -1.0, "dist": 26.0, "kind": m.VEHICLES[3], "passed": False},
        {"lane": 1.0, "dist": 14.0, "kind": m.VEHICLES[4], "passed": False},
        {"lane": 0.0, "dist": 55.0, "kind": m.VEHICLES[0], "passed": False},
    ]
    game.road.draw()
    for _ in range(5):
        EventLoop.idle()
    Window.screenshot(name="screenshot-main.png")
    print("SCREENSHOT OK")

    # Tabrakan: kendaraan tepat di jalur pemain, jarak dekat
    game.traffic = [{"lane": 0.0, "dist": 2.0,
                     "kind": m.VEHICLES[0], "passed": False}]
    game.update(1.0 / 30.0)
    assert game.state == "tabrak", game.state
    assert "TABRAKAN" in game.center_label.text
    assert not game.start_button.disabled
    print("TABRAKAN OK, skor akhir =", game.score)

    # MAIN LAGI mengulang dari bersih
    game.start_button.dispatch("on_press")
    assert game.state == "main" and game.score == 0 and game.traffic == []
    print("MAIN LAGI OK")
except Exception:
    traceback.print_exc()
    print("SMOKE FAIL")
    sys.exit(1)
print("SMOKE OK")
