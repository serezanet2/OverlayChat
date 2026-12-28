# OverlayChat (main.py) — entry point, default settings, and Settings.json loader.
# Copyright (C) 2026 serezanet2
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import os
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
os.environ["QT_SCALE_FACTOR"] = "1"

import sys
import json

from PyQt6.QtWidgets import QApplication, QDialog

from network import normalize_url
from ui import SettingsDialog, center_dialog_on_screen, _next_connection_name
from overlay import Overlay, build_app_icon

APP_VERSION = "1.0.0"

DEFAULT_BOX_GEOM = {"x": 8, "y": 62, "w": 475, "h": 228}
DEFAULT_INP_GEOM = {"x": 8, "y": 280, "w": 475, "h": 38}
DEFAULT_BTN_Y = 13
DEFAULT_BTN_SIZE = 42
BTN_X = {
    "full": {"left": 66, "right": 120},
    "win": {"left": 66, "right": 120},
}
DEFAULT_BTN_X_MODE = "right"
DEFAULT_LAYOUT = "old"
DEFAULT_LANG = "ru"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


APP_DIR = app_dir()
SETTINGS_FILE = os.path.join(APP_DIR, "Settings.json")


def _default_settings():
    return {
        "display": "",
        "color": "#01A2FF",
        "url": "",
        "key": "",
        "profiles": [],
        "active_profile": 0,
        "ui_layout": DEFAULT_LAYOUT,
        "btn_x": json.loads(json.dumps(BTN_X)),
        "btn_x_mode": DEFAULT_BTN_X_MODE,
        "btn_y": DEFAULT_BTN_Y,
        "btn_size": DEFAULT_BTN_SIZE,
        "lang": DEFAULT_LANG,
    }


def load_settings():
    base = _default_settings()
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            lang = d.get("lang", DEFAULT_LANG)
            base["lang"] = lang if lang in ("ru", "en") else DEFAULT_LANG
            base["display"] = d.get("display", "")
            base["color"] = d.get("color", "#01A2FF")
            base["url"] = normalize_url(d.get("url", ""))
            base["key"] = d.get("key", "")
            profs = d.get("profiles")
            if isinstance(profs, list):
                clean = []
                for p in profs:
                    if isinstance(p, dict):
                        u = normalize_url(p.get("url", ""))
                        k = str(p.get("key", "")).strip()
                        n = str(p.get("name", "")).strip() or _next_connection_name(clean, base["lang"])
                        if u and k:
                            clean.append({"name": n, "url": u, "key": k})
                base["profiles"] = clean
            if not base["profiles"] and base["url"] and base["key"]:
                default_name = "Connection 1" if base["lang"] == "en" else "Подключение 1"
                base["profiles"] = [{"name": default_name, "url": base["url"], "key": base["key"]}]
            ap = d.get("active_profile", 0)
            if isinstance(ap, int) and 0 <= ap < len(base["profiles"]):
                base["active_profile"] = ap
            else:
                base["active_profile"] = 0
            base["ui_layout"] = d.get("ui_layout", DEFAULT_LAYOUT)
            m = d.get("btn_x_mode", DEFAULT_BTN_X_MODE)
            base["btn_x_mode"] = m if m in ("left", "right") else DEFAULT_BTN_X_MODE
            bx = d.get("btn_x")
            if isinstance(bx, dict):
                for mode in ("full", "win"):
                    if isinstance(bx.get(mode), dict):
                        for side in ("left", "right"):
                            v = bx[mode].get(side)
                            if isinstance(v, (int, float)):
                                base["btn_x"][mode][side] = int(v)
            by = d.get("btn_y")
            if isinstance(by, (int, float)):
                base["btn_y"] = int(by)
            bs = d.get("btn_size")
            if isinstance(bs, (int, float)):
                base["btn_size"] = int(bs)
        except Exception:
            pass
    return base


def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    app_icon = build_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    st = load_settings()
    if not st.get("display") or not st.get("url") or not st.get("key"):
        dlg = SettingsDialog(st, overlay=None, is_first_setup=True, parent=None, lang=st.get("lang", DEFAULT_LANG))
        center_dialog_on_screen(dlg)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)
        save_settings(st)

    defaults = {
        "box_geom": DEFAULT_BOX_GEOM,
        "inp_geom": DEFAULT_INP_GEOM,
        "btn_y": DEFAULT_BTN_Y,
        "btn_size": DEFAULT_BTN_SIZE,
        "btn_x": BTN_X,
        "btn_x_mode": DEFAULT_BTN_X_MODE,
        "layout": DEFAULT_LAYOUT,
        "lang": DEFAULT_LANG,
    }
    ov = Overlay(st, save_settings_fn=save_settings, defaults=defaults)
    ov.show()
    sys.exit(app.exec())
