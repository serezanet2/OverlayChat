# OverlayChat (overlay.py) — WinAPI hooks, Roblox window tracking, tray menu, and Overlay.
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
import sys
import json
import uuid
import ctypes
import html
from collections import deque

import win32gui
import win32api
import win32process
from PyQt6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QTextCursor, QIcon, QAction, QPixmap, QImage

from network import normalize_url, linkify_text, Bridge, SupabaseWSClient
from ui import (
    COMMANDS, SwitchConnectionDialog, SettingsDialog,
    ChatIconBtn, CommandPopup, ChatWin, center_dialog_on_screen
)

EVENT_OBJECT_LOCATIONCHANGE = 0x800B
EVENT_SYSTEM_FOREGROUND = 0x0003
EVENT_SYSTEM_MINIMIZESTART = 0x0016
EVENT_SYSTEM_MINIMIZEEND = 0x0017
EVENT_OBJECT_SHOW = 0x8002
EVENT_OBJECT_HIDE = 0x8003
WINEVENT_OUTOFCONTEXT = 0x0000
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
VK_OEM_2 = 0xBF

FOCUS_GRACE_MS = 80

WinEventProcType = ctypes.WINFUNCTYPE(
    None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p,
    ctypes.c_long, ctypes.c_long, ctypes.c_uint, ctypes.c_uint
)

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
user32.CallNextHookEx.restype = ctypes.c_longlong
user32.UnhookWinEvent.argtypes = [ctypes.c_void_p]
user32.UnhookWinEvent.restype = ctypes.c_bool
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
user32.UnhookWindowsHookEx.restype = ctypes.c_bool
user32.BeginDeferWindowPos.argtypes = [ctypes.c_int]
user32.BeginDeferWindowPos.restype = ctypes.c_void_p
user32.DeferWindowPos.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint
]
user32.DeferWindowPos.restype = ctypes.c_void_p
user32.EndDeferWindowPos.argtypes = [ctypes.c_void_p]
user32.EndDeferWindowPos.restype = ctypes.c_bool


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", ctypes.c_uint32),
        ("scanCode", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


def get_window_dpi_scale(hwnd):
    try:
        if hasattr(user32, "GetDpiForWindow"):
            v = user32.GetDpiForWindow(hwnd)
            if v:
                return v / 96.0
        hdc = user32.GetDC(hwnd)
        if hdc:
            v = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)
            user32.ReleaseDC(hwnd, hdc)
            if v:
                return v / 96.0
    except Exception:
        pass
    return 1.0


def _resolve_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def build_app_icon():
    base_dir = _resolve_app_dir()
    candidates = [
        os.path.join(getattr(sys, "_MEIPASS", base_dir), "icon.ico"),
        os.path.join(base_dir, "icon.ico"),
    ]
    for p in candidates:
        if os.path.exists(p):
            ic = QIcon(p)
            if not ic.isNull():
                return ic

    if getattr(sys, "frozen", False):
        try:
            shell32 = ctypes.windll.shell32
            gdi32 = ctypes.windll.gdi32
            hicon = shell32.ExtractIconW(0, sys.executable, 0)
            if hicon:
                size = 256
                hdc_screen = user32.GetDC(0)
                hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
                hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, size, size)
                gdi32.SelectObject(hdc_mem, hbmp)
                user32.DrawIconEx(hdc_mem, 0, 0, hicon, size, size, 0, None, 0x0003)

                class BITMAPINFOHEADER(ctypes.Structure):
                    _fields_ = [
                        ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                        ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                        ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                        ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                        ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                        ("biClrImportant", ctypes.c_uint32),
                    ]
                bmi = BITMAPINFOHEADER()
                bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bmi.biWidth = size
                bmi.biHeight = -size
                bmi.biPlanes = 1
                bmi.biBitCount = 32
                bmi.biCompression = 0
                buf = ctypes.create_string_buffer(size * size * 4)
                gdi32.GetDIBits(hdc_mem, hbmp, 0, size, buf, ctypes.byref(bmi), 0)
                gdi32.DeleteObject(hbmp)
                gdi32.DeleteDC(hdc_mem)
                user32.ReleaseDC(0, hdc_screen)
                user32.DestroyIcon(hicon)
                img = QImage(buf, size, size, QImage.Format.Format_ARGB32).copy()
                return QIcon(QPixmap.fromImage(img))
        except Exception:
            pass

    return QIcon()


def force_focus(hwnd):
    if not hwnd:
        return
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    cur_tid = kernel32.GetCurrentThreadId()
    target_tid = user32.GetWindowThreadProcessId(hwnd, None)
    if fg_tid != cur_tid:
        user32.AttachThreadInput(cur_tid, fg_tid, True)
    if target_tid != cur_tid and target_tid != fg_tid:
        user32.AttachThreadInput(cur_tid, target_tid, True)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.SetFocus(hwnd)
    if fg_tid != cur_tid:
        user32.AttachThreadInput(cur_tid, fg_tid, False)
    if target_tid != cur_tid and target_tid != fg_tid:
        user32.AttachThreadInput(cur_tid, target_tid, False)


def is_roblox_fullscreen(hwnd, client_w, client_h):
    try:
        mon = win32api.MonitorFromWindow(hwnd, 2)
        rect = win32api.GetMonitorInfo(mon)["Monitor"]
        return (
            abs(client_w - (rect[2] - rect[0])) <= 2
            and abs(client_h - (rect[3] - rect[1])) <= 2
        )
    except Exception:
        return False


class Overlay(QWidget):
    def __init__(self, settings, save_settings_fn=None, defaults=None):
        super().__init__()
        self.settings = settings
        self._save_settings_fn = save_settings_fn
        defaults = defaults or {}
        self._box_geom = defaults.get("box_geom", {"x": 8, "y": 62, "w": 475, "h": 228})
        self._inp_geom = defaults.get("inp_geom", {"x": 8, "y": 280, "w": 475, "h": 38})
        self._default_btn_y = defaults.get("btn_y", 13)
        self._default_btn_size = defaults.get("btn_size", 42)
        self._default_btn_x = defaults.get("btn_x", {
            "full": {"left": 66, "right": 120},
            "win": {"left": 66, "right": 120},
        })
        self._default_btn_x_mode = defaults.get("btn_x_mode", "right")
        self._default_layout = defaults.get("layout", "old")
        self._default_lang = defaults.get("lang", "ru")

        lang = settings.get("lang", self._default_lang)
        self.lang = lang if lang in ("ru", "en") else "ru"

        self.display = settings.get("display", "user")
        self.color = settings.get("color", "#01A2FF")
        self.url = normalize_url(settings.get("url", ""))
        self.key = settings.get("key", "")
        self.open = True
        self.geom = None
        self.pid = os.getpid()
        self.seen = deque(maxlen=500)
        self.seen_map = {}
        self.enabled = True
        self.ui_layout = settings.get("ui_layout", self._default_layout)
        self.btn_x = settings.get("btn_x", json.loads(json.dumps(self._default_btn_x)))
        self.btn_x_mode = settings.get("btn_x_mode", self._default_btn_x_mode)
        self.btn_y = settings.get("btn_y", self._default_btn_y)
        self.btn_size = settings.get("btn_size", self._default_btn_size)

        self._roblox_hwnd = win32gui.FindWindow(None, "Roblox")
        self._service_windows = set()
        self._switch_dlg = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.btn = ChatIconBtn(self)
        self.btn.clicked.connect(self.toggle)
        self.chat = ChatWin(self.pub, self.wake, self.focus_roblox)
        self.chat.hovered.connect(self._on_chat_hovered)
        self.chat.focus_changed.connect(self._on_chat_focus_changed)
        self.br = Bridge()
        self.br.msg.connect(self.append_msg)
        self.br.slash.connect(self.on_slash)
        self.br.conn_failed.connect(self._on_conn_failed)

        self.ws_client = SupabaseWSClient(self.url, self.key, self.display, self.br)
        self.ws_client.start()

        self.cmd_popup = CommandPopup(self)
        self.cmd_popup.chosen.connect(self._apply_popup_choice)
        self.chat.inp.textEdited.connect(self._update_cmd_popup)
        self.chat.inp.installEventFilter(self)

        app_icon = build_app_icon()
        self.setWindowIcon(app_icon)
        self.tray = QSystemTrayIcon(app_icon, self)
        self.tray_menu = QMenu()

        self.act_toggle = QAction(self)
        self.act_toggle.triggered.connect(self.toggle_enabled)
        self.tray_menu.addAction(self.act_toggle)

        self.act_settings = QAction(self)
        self.act_settings.triggered.connect(self.open_settings)
        self.tray_menu.addAction(self.act_settings)

        self.tray_menu.addSeparator()

        self.lang_menu = QMenu(self)
        self.act_lang_ru = QAction("Русский", self)
        self.act_lang_en = QAction("English", self)
        self.act_lang_ru.setCheckable(True)
        self.act_lang_en.setCheckable(True)
        self.act_lang_ru.triggered.connect(lambda: self.set_lang("ru"))
        self.act_lang_en.triggered.connect(lambda: self.set_lang("en"))
        self.lang_menu.addAction(self.act_lang_ru)
        self.lang_menu.addAction(self.act_lang_en)
        self.tray_menu.addMenu(self.lang_menu)

        self.pos_menu = QMenu(self)
        self.act_left = QAction(self)
        self.act_right = QAction(self)
        self.act_left.setCheckable(True)
        self.act_right.setCheckable(True)
        self.act_left.triggered.connect(lambda: self.set_btn_x_mode("left"))
        self.act_right.triggered.connect(lambda: self.set_btn_x_mode("right"))
        self.pos_menu.addAction(self.act_left)
        self.pos_menu.addAction(self.act_right)
        self.tray_menu.addMenu(self.pos_menu)

        self.tray_menu.addSeparator()

        self.act_quit = QAction(self)
        self.act_quit.triggered.connect(QApplication.quit)
        self.tray_menu.addAction(self.act_quit)

        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()
        self._update_lang_checks()
        self._update_pos_checks()
        self._retranslate_tray()

        # ---- событийная модель: без таймеров-циклов ----
        self._win_event_cb = WinEventProcType(self._on_win_event)
        self._hook = user32.SetWinEventHook(
            EVENT_OBJECT_LOCATIONCHANGE, EVENT_OBJECT_LOCATIONCHANGE,
            0, self._win_event_cb, 0, 0, WINEVENT_OUTOFCONTEXT
        )
        self._fg_cb = WinEventProcType(self._on_foreground)
        self._fg_hook = user32.SetWinEventHook(
            EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_FOREGROUND,
            0, self._fg_cb, 0, 0, WINEVENT_OUTOFCONTEXT
        )
        self._state_cb = WinEventProcType(self._on_state_event)
        self._state_hook = user32.SetWinEventHook(
            EVENT_SYSTEM_MINIMIZESTART, EVENT_SYSTEM_MINIMIZEEND,
            0, self._state_cb, 0, 0, WINEVENT_OUTOFCONTEXT
        )
        self._show_cb = WinEventProcType(self._on_state_event)
        self._show_hook = user32.SetWinEventHook(
            EVENT_OBJECT_SHOW, EVENT_OBJECT_HIDE,
            0, self._show_cb, 0, 0, WINEVENT_OUTOFCONTEXT
        )

        self._install_slash_hook()

        self.flush_t = QTimer(self, timeout=self.ws_client.flush_out)
        self.flush_t.start(100)

        self._find_timer = QTimer(self, timeout=self._refresh_roblox_hwnd)
        self._find_timer.start(5000)

        self._focus_grace = QTimer(self)
        self._focus_grace.setSingleShot(True)
        self._focus_grace.timeout.connect(self._on_focus_grace_timeout)

        self._timer_hide_input = QTimer(self)
        self._timer_hide_input.setSingleShot(True)
        self._timer_hide_input.timeout.connect(self._on_hide_input_timeout)

        self._timer_hide_msgs = QTimer(self)
        self._timer_hide_msgs.setSingleShot(True)
        self._timer_hide_msgs.timeout.connect(self._on_hide_msgs_timeout)

        self._chat_focused = False
        self._chat_hovered = False

        self._update_visibility()

    def _tr(self, ru, en):
        return en if self.lang == "en" else ru

    def _save_settings(self):
        if self._save_settings_fn is not None:
            self._save_settings_fn(self.settings)

    def _update_lang_checks(self):
        self.act_lang_ru.setChecked(self.lang == "ru")
        self.act_lang_en.setChecked(self.lang == "en")

    def _retranslate_tray(self):
        self.act_toggle.setText(
            self._tr("Выключить чат", "Disable chat")
            if self.enabled else
            self._tr("Включить чат", "Enable chat")
        )
        self.act_settings.setText(self._tr("Сменить ник, цвет или ключ", "Change nick, color or key"))
        self.lang_menu.setTitle(self._tr("Язык", "Language"))
        self.pos_menu.setTitle(self._tr("Позиция чата", "Chat position"))
        self.act_left.setText(self._tr("Левее", "Left"))
        self.act_right.setText(self._tr("Правее", "Right"))
        self.act_quit.setText(self._tr("Выход", "Exit"))

    def set_lang(self, lang: str):
        if lang not in ("ru", "en"):
            return
        self.lang = lang
        self.settings["lang"] = lang
        self._save_settings()
        self._update_lang_checks()
        self._retranslate_tray()

    def _register_service_window(self, win):
        self._service_windows.add(win)
        self.chat.inp.hide()
        self.cmd_popup.hide()

    def _unregister_service_window(self, win):
        self._service_windows.discard(win)
        if not self._service_windows:
            self.chat.inp.show()

    def _on_conn_failed(self):
        if self._switch_dlg is not None and self._switch_dlg.isVisible():
            return
        profiles = self.settings.get("profiles", [])
        if not profiles:
            return
        active_idx = self.settings.get("active_profile", 0)
        dlg = SwitchConnectionDialog(profiles, active_idx, parent=None, lang=self.lang)
        self._switch_dlg = dlg
        center_dialog_on_screen(dlg)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._register_service_window(dlg)
        dlg.accepted.connect(lambda: self._on_switch_accepted(dlg))
        dlg.finished.connect(lambda _: self._unregister_service_window(dlg))
        dlg.finished.connect(lambda _: setattr(self, "_switch_dlg", None))
        dlg.show()

    def _on_switch_accepted(self, dlg):
        idx = dlg.selected_idx
        profiles = self.settings.get("profiles", [])
        if 0 <= idx < len(profiles):
            p = profiles[idx]
            new_url = normalize_url(p.get("url", ""))
            new_key = p.get("key", "")
            creds_changed = self.ws_client.update_credentials(new_url, new_key, self.display)
            self.settings["active_profile"] = idx
            self.settings["url"] = new_url
            self.settings["key"] = new_key
            self._save_settings()
            self.url = new_url
            self.key = new_key
            if creds_changed:
                self.chat.box.clear()
                self.seen.clear()
                self.seen_map.clear()
            self.ws_client.restart()

    # ---------- событийная модель ----------
    def _on_win_event(self, hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
        if idObject != 0 or not hwnd:
            return
        try:
            if win32gui.GetWindowText(hwnd) != "Roblox":
                return
        except Exception:
            return
        self.update_position(hwnd)

    def _on_foreground(self, hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
        self._refresh_roblox_hwnd()
        self._update_visibility()

    def _on_state_event(self, hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
        try:
            if hwnd and win32gui.GetWindowText(hwnd) == "Roblox":
                self._refresh_roblox_hwnd()
        except Exception:
            pass
        self._update_visibility()

    def _refresh_roblox_hwnd(self):
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            self._roblox_hwnd = hw

    def _update_visibility(self):
        if not self.enabled:
            return
        hw = self._roblox_hwnd
        if not hw or not win32gui.IsWindow(hw) or not win32gui.IsWindowVisible(hw) or win32gui.IsIconic(hw) or not self.focused():
            if self.isVisible():
                self.hide()
                self.chat.hide()
                self.cmd_popup.hide()
            return
        if not self.isVisible():
            self.show()
            if self.open:
                self.chat.show()
                self.geom = None
        if self.geom is None:
            self.update_position(hw)

    def _on_chat_hovered(self, h):
        self._chat_hovered = h
        if h:
            self._focus_grace.stop()
            if not self._chat_focused:
                self._reset_focus_timers()
                self.chat.show_input()
                self.chat.show_msgs()
        else:
            if not self._chat_focused:
                self._start_focus_timers()

    def _on_chat_focus_changed(self, f):
        if f == self._chat_focused:
            return
        self._chat_focused = f
        if f:
            self._focus_grace.stop()
            self._reset_focus_timers()
            self.chat.show_all_instant()
        else:
            if self._chat_hovered:
                self._reset_focus_timers()
                self.chat.show_input()
                self.chat.show_msgs()
            else:
                self._start_focus_timers()
                self.cmd_popup.hide()
                self._focus_grace.start(FOCUS_GRACE_MS)

    def _on_focus_grace_timeout(self):
        if self._chat_focused or self._chat_hovered:
            return
        if self.focused() and win32gui.GetForegroundWindow() == self._roblox_hwnd:
            return
        self.chat.hide_input()
        self.chat.hide_msgs()

    def closeEvent(self, e):
        try:
            for h in (getattr(self, "_hook", None), getattr(self, "_fg_hook", None),
                      getattr(self, "_state_hook", None), getattr(self, "_show_hook", None)):
                if h:
                    user32.UnhookWinEvent(h)
            if getattr(self, "_ll_hook", None):
                user32.UnhookWindowsHookEx(self._ll_hook)
        except Exception:
            pass
        try:
            self.ws_client.stop()
        except Exception:
            pass
        try:
            self.chat.close()
        except Exception:
            pass
        super().closeEvent(e)

    def _update_cmd_popup(self, text):
        if not self.chat.inp.hasFocus() or self._service_windows:
            self.cmd_popup.hide()
            return
        t = text
        if not t.startswith("/"):
            self.cmd_popup.hide()
            return
        if " " in t:
            self.cmd_popup.hide()
            return
        items = [(c, c) for c, _ in COMMANDS if c.startswith(t.lower())]
        if items:
            self.cmd_popup.show_items(items, self.chat)
        else:
            self.cmd_popup.hide()

    def _apply_popup_choice(self, val):
        self.chat.inp.setText(val)
        self.chat.inp.setCursorPosition(len(val))
        self.chat.inp.setFocus()
        self.cmd_popup.hide()

    def eventFilter(self, obj, ev):
        if obj is self.chat.inp and self.cmd_popup.isVisible():
            if ev.type() == ev.Type.KeyPress:
                k = ev.key()
                if k == Qt.Key.Key_Down:
                    self.cmd_popup.move_selection(1)
                    return True
                if k == Qt.Key.Key_Up:
                    self.cmd_popup.move_selection(-1)
                    return True
                if k in (Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    val = self.cmd_popup.accept_current()
                    if val:
                        self._apply_popup_choice(val)
                        return True
                if k == Qt.Key.Key_Escape:
                    self.cmd_popup.hide()
                    return True
        return super().eventFilter(obj, ev)

    def _handle_command(self, t):
        low = t.strip().lower()
        if low == "/clear":
            self.chat.box.clear()
            self.seen.clear()
            self.seen_map.clear()
            return True
        if low == "/help":
            self._append_system(self._tr("Доступные команды:", "Available commands:"))
            for c, _ in COMMANDS:
                self._append_system(f"  {c}", "#9ad1ff")
            return True
        return False

    def _append_system(self, text: str, color="#8a8f98"):
        esc = html.escape(text)
        self.chat.box.append(
            f'<span style="color:{color};font-style:italic;">{esc}</span>'
        )
        self.chat.box.moveCursor(QTextCursor.MoveOperation.End)
        self.chat.box.ensureCursorVisible()
        if not self._chat_focused and not self._chat_hovered:
            self._timer_hide_msgs.start(30000)
        self.chat.show_msgs()

    def _update_pos_checks(self):
        self.act_left.setChecked(self.btn_x_mode == "left")
        self.act_right.setChecked(self.btn_x_mode == "right")

    def set_btn_x_mode(self, mode: str):
        if mode not in ("left", "right"):
            return
        self.btn_x_mode = mode
        self.settings["btn_x_mode"] = mode
        self._save_settings()
        self._update_pos_checks()
        self.apply_btn_x_now()

    def _current_btn_x(self, is_fullscreen: bool):
        mode = "full" if is_fullscreen else "win"
        side = self.btn_x_mode if self.btn_x_mode in ("left", "right") else "right"
        return int(self.btn_x.get(mode, {}).get(side, self._default_btn_x[mode][side]))

    def apply_btn_x_now(self):
        if not self.geom:
            return
        cx, cy, cw, ch, fs, dpi = self.geom
        bx = self._current_btn_x(fs)
        target_bx = int(round(cx + bx * dpi))
        target_by = int(round(cy + self.btn_y * dpi))
        bs = int(round(self.btn_size * dpi))
        self.setGeometry(target_bx, target_by, bs, bs)
        self.btn.setGeometry(0, 0, bs, bs)

    def open_settings(self):
        dlg = SettingsDialog(self.settings, overlay=self, is_first_setup=False, parent=None, lang=self.lang)
        center_dialog_on_screen(dlg)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._register_service_window(dlg)
        dlg.accepted.connect(self._on_settings_accepted)
        dlg.finished.connect(lambda _: self._unregister_service_window(dlg))
        dlg.show()

    def _on_settings_accepted(self):
        self.apply_settings()
        self._save_settings()

    def apply_settings(self):
        self.display = self.settings.get("display", self.display)
        self.color = self.settings.get("color", self.color)
        new_url = normalize_url(self.settings.get("url", self.url))
        new_key = self.settings.get("key", self.key)
        creds_changed = self.ws_client.update_credentials(new_url, new_key, self.display)
        self.url = new_url
        self.key = new_key
        if creds_changed:
            self.chat.box.clear()
            self.seen.clear()
            self.seen_map.clear()
            self.ws_client.restart()

    def _install_slash_hook(self):
        self._ll_hook_proc = ctypes.WINFUNCTYPE(
            ctypes.c_longlong, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p
        )(self._ll_keyboard_proc)
        self._ll_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._ll_hook_proc, None, 0)

    def _ll_keyboard_proc(self, nCode, wParam, lParam):
        try:
            if nCode == 0 and wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                kbd = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if kbd.vkCode == VK_OEM_2 or kbd.scanCode == 53:
                    fg = win32gui.GetForegroundWindow()
                    if fg and win32gui.IsWindowVisible(fg):
                        fg_title = win32gui.GetWindowText(fg)
                        fg_pid = win32process.GetWindowThreadProcessId(fg)[1]
                        if fg_title == "Roblox":
                            self.br.slash.emit()
                            return 1
                        if fg_pid == self.pid:
                            try:
                                chat_hwnd = int(self.chat.winId())
                            except Exception:
                                chat_hwnd = 0
                            if fg == chat_hwnd:
                                return user32.CallNextHookEx(None, nCode, wParam, lParam)
                            self._return_to_roblox()
                            return 1
        except Exception:
            pass
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _return_to_roblox(self):
        self.chat.hide()
        self.cmd_popup.hide()
        self.open = False
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            force_focus(hw)

    def _get_chat_geoms(self, cx, cy, cw, ch, dpi):
        scale_w = cw / 1600.0
        scale_h = ch / 900.0
        box, inp = self._box_geom, self._inp_geom
        bw = box["w"] * dpi * scale_w
        bh = box["h"] * dpi * scale_h
        iw = inp["w"] * dpi * scale_w
        ih = inp["h"] * dpi
        box_abs = (cx + box["x"] * dpi, cy + box["y"] * dpi, bw, bh)
        inp_y = box_abs[1] + box_abs[3]
        inp_abs = (cx + inp["x"] * dpi, inp_y, iw, ih)
        return box_abs, inp_abs

    def toggle_enabled(self):
        self.enabled = not self.enabled
        self._retranslate_tray()
        if not self.enabled:
            self.hide()
            self.chat.hide()
            self.cmd_popup.hide()
        else:
            self.geom = None
            self._update_visibility()

    def append_msg(self, mid, u, t, color="#01A2FF"):
        prev = self.seen_map.get(mid)
        if prev is not None:
            if prev == (u, t, color):
                return
            u_disp = f"{u} ⚠"
            self.seen_map[mid] = (u, t, color)
        else:
            u_disp = u
            self.seen_map[mid] = (u, t, color)
            self.seen.append(mid)
            while len(self.seen) > 500:
                old = self.seen.popleft()
                self.seen_map.pop(old, None)

        esc_u = html.escape(u_disp)
        c = html.escape(color or "#01A2FF")
        text_html = linkify_text(t)
        self.chat.box.append(
            f'<span style="color:{c};font-weight:700;">{esc_u}</span>: '
            f'<span style="color:#fff;">{text_html}</span>'
        )
        self.chat.box.moveCursor(QTextCursor.MoveOperation.End)
        self.chat.box.ensureCursorVisible()
        if not self._chat_focused and not self._chat_hovered:
            self._timer_hide_msgs.start(30000)
            self._timer_hide_input.start(3500)
        self.chat.show_msgs()

    def pub(self, t):
        if t.startswith("/"):
            if self._handle_command(t):
                return
        mid = uuid.uuid4().hex
        self.append_msg(mid, self.display, t, self.color)
        self.ws_client.send_message(mid, self.display, t, self.color)

    def focus_roblox(self):
        hw = win32gui.FindWindow(None, "Roblox")
        if hw:
            force_focus(hw)

    def wake(self):
        pass

    def _on_hide_input_timeout(self):
        if self._chat_focused or self._chat_hovered:
            return
        self.chat.hide_input()

    def _on_hide_msgs_timeout(self):
        if self._chat_focused or self._chat_hovered:
            return
        self.chat.hide_msgs()

    def _reset_focus_timers(self):
        self._timer_hide_input.stop()
        self._timer_hide_msgs.stop()
        self._focus_grace.stop()

    def _start_focus_timers(self):
        self._timer_hide_input.start(3500)
        self._timer_hide_msgs.start(30000)

    def on_slash(self, focus_input=True):
        if not self.enabled:
            return
        self.open = True
        self.chat.show()
        hw = self._roblox_hwnd or win32gui.FindWindow(None, "Roblox")
        if hw:
            self.update_position(hw)
        self.sync(force=True)
        try:
            force_focus(int(self.chat.winId()))
            if focus_input and not self._service_windows:
                self.chat.inp.setFocus(Qt.FocusReason.ShortcutFocusReason)
            else:
                self.chat.inp.clearFocus()
                self.chat.setFocus()
        except Exception:
            pass
        self._chat_focused = True
        self._reset_focus_timers()
        self.chat.show_all_instant()
        if focus_input:
            self._update_cmd_popup(self.chat.inp.text())

    def toggle(self):
        if not self.enabled:
            return
        if self.open and self.chat.isVisible():
            self._return_to_roblox()
        else:
            self.on_slash(focus_input=False)

    def focused(self):
        fg = win32gui.GetForegroundWindow()
        if not fg:
            return False
        try:
            fg_pid = win32process.GetWindowThreadProcessId(fg)[1]
        except Exception:
            fg_pid = 0
        if fg_pid == self.pid:
            return True
        return win32gui.GetWindowText(fg) == "Roblox"

    def update_position(self, hw):
        if not self.enabled or not hw:
            return
        try:
            l, t, r, b = win32gui.GetClientRect(hw)
            sx, sy = win32gui.ClientToScreen(hw, (0, 0))
            cw, ch = r - l, b - t
            if cw <= 0 or ch <= 0:
                return
            fs = is_roblox_fullscreen(hw, cw, ch)
            dpi = get_window_dpi_scale(hw)
            g = (sx, sy, cw, ch, fs, dpi)
            if g == self.geom:
                return
            old = (self.geom[2], self.geom[3], self.geom[4], self.geom[5]) if self.geom else None
            self.geom = g
            self.sync(size_changed=(old != (cw, ch, fs, dpi)))
        except Exception:
            pass

    def sync(self, force=False, size_changed=False):
        if not self.geom:
            return
        cx, cy, cw, ch, fs, dpi = self.geom
        bx = self._current_btn_x(fs)
        target_bx = int(round(cx + bx * dpi))
        target_by = int(round(cy + self.btn_y * dpi))
        bs = int(round(self.btn_size * dpi))
        box_abs, inp_abs = self._get_chat_geoms(cx, cy, cw, ch, dpi)
        chat_win_geom = self.chat.apply_geoms(box_abs, inp_abs)

        hdwp = user32.BeginDeferWindowPos(2)
        if not hdwp:
            return
        flags = SWP_NOZORDER | SWP_NOACTIVATE
        if size_changed or force:
            hdwp = user32.DeferWindowPos(
                hdwp, int(self.winId()), 0,
                target_bx, target_by, bs, bs, flags
            )
            self.btn.setGeometry(0, 0, bs, bs)
            if self.open or force:
                hdwp = user32.DeferWindowPos(
                    hdwp, int(self.chat.winId()), 0,
                    chat_win_geom[0], chat_win_geom[1],
                    chat_win_geom[2], chat_win_geom[3], flags
                )
        else:
            hdwp = user32.DeferWindowPos(
                hdwp, int(self.winId()), 0,
                target_bx, target_by, 0, 0, flags | SWP_NOSIZE
            )
            if self.open:
                hdwp = user32.DeferWindowPos(
                    hdwp, int(self.chat.winId()), 0,
                    chat_win_geom[0], chat_win_geom[1],
                    0, 0, flags | SWP_NOSIZE
                )
        user32.EndDeferWindowPos(hdwp)
