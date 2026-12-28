# OverlayChat (ui.py) — settings/help dialogs and custom overlay chat widgets.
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

import webbrowser

from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QTextEdit, QTextBrowser,
    QLineEdit, QColorDialog, QDialog, QVBoxLayout, QFormLayout,
    QHBoxLayout, QComboBox, QLabel, QGraphicsOpacityEffect
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QRectF, QPointF, QPoint, QEvent,
    QPropertyAnimation, QEasingCurve
)
from PyQt6.QtGui import (
    QPainter, QColor, QPolygonF, QFont, QPen, QDesktopServices
)

from network import normalize_url

ROBLOX_COLORS = {
    "Красный (Bright red)": "#FD2943",
    "Синий (Bright blue)": "#01A2FF",
    "Зелёный (Earth green)": "#02B857",
    "Фиолетовый (Bright violet)": "#6B327C",
    "Оранжевый (Bright orange)": "#DA8541",
    "Жёлтый (Bright yellow)": "#F5CD30",
    "Розовый (Light reddish violet)": "#E8BAC8",
    "Бежевый (Brick yellow)": "#D7C59A",
    "Свой цвет (из палитры)...": "CUSTOM"
}

ROBLOX_COLOR_LIST = [
    ("Красный (Bright red)", "Red (Bright red)", "#FD2943"),
    ("Синий (Bright blue)", "Blue (Bright blue)", "#01A2FF"),
    ("Зелёный (Earth green)", "Green (Earth green)", "#02B857"),
    ("Фиолетовый (Bright violet)", "Violet (Bright violet)", "#6B327C"),
    ("Оранжевый (Bright orange)", "Orange (Bright orange)", "#DA8541"),
    ("Жёлтый (Bright yellow)", "Yellow (Bright yellow)", "#F5CD30"),
    ("Розовый (Light reddish violet)", "Pink (Light reddish violet)", "#E8BAC8"),
    ("Бежевый (Brick yellow)", "Beige (Brick yellow)", "#D7C59A"),
    ("Свой цвет (из палитры)...", "Custom color (from palette)...", "CUSTOM"),
]

INSTRUCTION_TEXT = """Как получить свой URL и KEY для OverlayChat

Чтобы чат заработал, нужно создать бесплатную базу данных на сайте Supabase. Это займёт пару минут. Делайте всё строго по пунктам:

Пункт 1. Регистрация и создание проекта

1. Перейдите на сайт supabase.com.
2. Нажмите зелёную кнопку Start your project и зарегистрируйтесь любым удобным способом (если аккаунт уже есть — просто войдите).
3. Нажмите кнопку + New organization.
4. Введите любое название (например, свой ник) и нажмите Create organization.
5. Подождите 10–30 секунд, пока загрузится следующая форма.
6. На строчке Database password придумайте и введите любой надёжный пароль в поле Type in a strong password (запоминать его не обязательно).
7. Нажмите зелёную кнопку Create new project и дождитесь создания проекта (около 1–2 минут).

Пункт 2. Проверяем Realtime

1. На боковой панели слева нажмите на иконку Realtime (или перейдите в Project Settings → Realtime).
2. Убедитесь, что переключатель Realtime включён (Enable Realtime). В новых проектах он включён по умолчанию.
3. Дополнительных таблиц и SQL-запросов создавать не нужно — чат работает через Broadcast-каналы.

Пункт 3. Получаем KEY

1. В самом низу левой боковой панели нажмите на Project Settings (иконка шестерёнки).
2. В появившемся меню слева выберите API Keys.
3. Найдите блок Publishable key и скопируйте ключ (он начинается с sb_publishable_...), нажав на кнопку копирования справа от поля.

Пункт 4. Получаем URL и запускаем чат

1. Снова откройте Project Settings (шестерёнка в левом нижнем углу).
2. В меню слева нажмите Data API.
3. Скопируйте ссылку под заголовком API URL с помощью кнопки справа (хвост /rest/v1/ в конце можно не удалять — программа обрежет его автоматически).
4. Вернитесь в окно настроек OverlayChat, вставьте скопированные значения в поля URL и KEY и нажмите Сохранить.

Пункт 5. Как подключить чат друзей

Чтобы подключить чат друзей и ваш Key и URL — скиньте им эти значения, чтобы они подключились к вашему чату.

Если вам скинули скачать данную программу — попросите у друга URL и Key. Если ваш друг не знает, что скидывать — создайте ключ и URL сами и скиньте другу.
"""

INSTRUCTION_TEXT_EN = """How to get your URL and KEY for OverlayChat

For the chat to work, you need to create a free database project on Supabase. It takes a couple of minutes. Follow these steps carefully:

Step 1. Sign up and create a project

1. Go to supabase.com.
2. Click the green Start your project button and sign up in any convenient way (or just sign in if you already have an account).
3. Click + New organization.
4. Enter any name (for example, your nickname) and click Create organization.
5. Wait 10–30 seconds for the next form to load.
6. On the Database password line, enter any strong password in Type in a strong password (you don't need to memorize it).
7. Click the green Create new project button and wait for the project to be created (about 1–2 minutes).

Step 2. Check Realtime

1. On the left sidebar, click the Realtime icon (or go to Project Settings → Realtime).
2. Make sure the Enable Realtime toggle is turned on. In new projects it is enabled by default.
3. No extra tables or SQL queries are required — the chat works via Broadcast channels.

Step 3. Get your KEY

1. At the bottom of the left sidebar, click Project Settings (gear icon).
2. In the left menu, select API Keys.
3. Find the Publishable key section and copy the key (it starts with sb_publishable_...) using the copy button on the right.

Step 4. Get your URL and start the chat

1. Open Project Settings again (gear icon in the bottom-left corner).
2. In the left menu, click Data API.
3. Copy the link under API URL using the button on the right (no need to remove /rest/v1/ at the end — the app trims it automatically).
4. Return to the OverlayChat Settings window, paste the copied values into the URL and KEY fields, and click Save.

Step 5. How to connect your friends

To connect your friends to your chat, send them your URL and KEY so they can enter them on their side.

If a friend sent you this program — ask them for their URL and KEY. If your friend doesn't know what to send — create a URL and KEY yourself and share them with your friend.
"""

COMMANDS = [("/clear", "/clear"), ("/help", "/help")]


def _next_connection_name(profiles, lang="ru"):
    existing = {p.get("name", "") for p in profiles}
    prefix = "Connection" if lang == "en" else "Подключение"
    n = 1
    while f"{prefix} {n}" in existing:
        n += 1
    return f"{prefix} {n}"


def center_dialog_on_screen(dlg):
    screen = QApplication.primaryScreen()
    if screen is None:
        return
    geo = screen.availableGeometry()
    dlg.adjustSize()
    x = geo.x() + (geo.width() - dlg.width()) // 2
    y = geo.y() + (geo.height() - dlg.height()) // 2
    dlg.move(x, y)


class HelpDialog(QDialog):
    def __init__(self, parent=None, lang="ru"):
        super().__init__(parent)
        self.lang = lang if lang in ("ru", "en") else "ru"
        self.setWindowTitle(
            "How to get your URL and KEY" if self.lang == "en" else "Как сделать свой URL и KEY"
        )
        self.setMinimumWidth(560)
        self.resize(560, 500)

        lay = QVBoxLayout(self)
        text = QTextEdit(self)
        text.setReadOnly(True)
        text.setPlainText(INSTRUCTION_TEXT_EN if self.lang == "en" else INSTRUCTION_TEXT)
        lay.addWidget(text)

        row = QHBoxLayout()
        btn_site = QPushButton("Open website" if self.lang == "en" else "Перейти на сайт")
        btn_site.clicked.connect(self.open_site)
        btn_ok = QPushButton("Got it" if self.lang == "en" else "Понятно")
        btn_ok.clicked.connect(self.accept)

        row.addWidget(btn_site)
        row.addStretch(1)
        row.addWidget(btn_ok)
        lay.addLayout(row)

    def open_site(self):
        try:
            webbrowser.open("https://supabase.com", new=2)
        except Exception:
            pass


class SwitchConnectionDialog(QDialog):
    def __init__(self, profiles, active_idx, parent=None, lang="ru"):
        super().__init__(parent)
        self.lang = lang if lang in ("ru", "en") else "ru"
        self.setModal(False)
        self.setWindowTitle(
            "OverlayChat — Connection error" if self.lang == "en" else "OverlayChat — Ошибка подключения"
        )
        self.setMinimumWidth(420)
        self.profiles = profiles
        self.selected_idx = active_idx

        lay = QVBoxLayout(self)
        lbl = QLabel(
            (
                "Failed to connect to the current connection.\n"
                "It may not be working right now, but you can select it again or switch to another:"
            ) if self.lang == "en" else (
                "Не удалось подключиться к текущему подключению.\n"
                "Оно может не работать сейчас, но вы можете выбрать его снова или переключиться на другое:"
            ),
            self
        )
        lbl.setWordWrap(True)
        lay.addWidget(lbl)

        self.cmb = QComboBox(self)
        for i, p in enumerate(profiles):
            default_name = f"Connection {i + 1}" if self.lang == "en" else f"Подключение {i + 1}"
            name = p.get("name", default_name)
            if i == active_idx:
                self.cmb.addItem(
                    f"⚠️ {name} (not working now)" if self.lang == "en" else f"⚠️ {name} (не работает сейчас)"
                )
            else:
                self.cmb.addItem(name)
        if 0 <= active_idx < len(profiles):
            self.cmb.setCurrentIndex(active_idx)
        lay.addWidget(self.cmb)

        btns = QHBoxLayout()
        btn_ok = QPushButton("Select" if self.lang == "en" else "Выбрать")
        btn_ok.clicked.connect(self.on_choose)
        btn_cancel = QPushButton("Cancel" if self.lang == "en" else "Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)

    def on_choose(self):
        self.selected_idx = self.cmb.currentIndex()
        self.accept()


class SettingsDialog(QDialog):
    def __init__(self, settings, overlay=None, is_first_setup=False, parent=None, lang=None):
        super().__init__(parent)
        self.setModal(False)
        self.settings = settings
        self.overlay = overlay
        self.is_first_setup = is_first_setup
        chosen_lang = lang if lang is not None else settings.get("lang", "ru")
        self.lang = chosen_lang if chosen_lang in ("ru", "en") else "ru"
        self._custom_color = settings.get("color", "#01A2FF")
        self._profiles = [dict(p) for p in settings.get("profiles", [])]
        self._help_dlg = None
        self.setWindowTitle(self._tr("OverlayChat — Настройки", "OverlayChat — Settings"))
        self.setMinimumWidth(520)

        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.ed_nick = QLineEdit(settings.get("display", ""))
        self.cmb_color = QComboBox()
        for ru_label, en_label, hex_val in ROBLOX_COLOR_LIST:
            self.cmb_color.addItem(en_label if self.lang == "en" else ru_label, hex_val)

        cur = settings.get("color", "#01A2FF")
        matched = False
        for i, (_, _, v) in enumerate(ROBLOX_COLOR_LIST):
            if v != "CUSTOM" and v.lower() == cur.lower():
                self.cmb_color.setCurrentIndex(i)
                matched = True
                break
        if not matched:
            self._custom_color = cur
            self.cmb_color.setCurrentIndex(self.cmb_color.count() - 1)
        self.cmb_color.currentIndexChanged.connect(self.on_color_changed)

        cur_name = ""
        if self._profiles and 0 <= settings.get("active_profile", 0) < len(self._profiles):
            cur_name = self._profiles[settings.get("active_profile", 0)].get("name", "")
        self.ed_name = QLineEdit(cur_name)
        self.ed_url = QLineEdit(settings.get("url", ""))
        self.ed_key = QLineEdit(settings.get("key", ""))

        form.addRow(self._tr("Ник:", "Nickname:"), self.ed_nick)
        form.addRow(self._tr("Цвет ника:", "Nickname color:"), self.cmb_color)
        form.addRow(self._tr("Имя подключения:", "Connection name:"), self.ed_name)
        form.addRow("URL:", self.ed_url)
        form.addRow("KEY:", self.ed_key)

        self.cmb_profiles = None
        self.btn_del_prof = None
        self.btn_add_prof = None
        if not self.is_first_setup:
            prof_row = QHBoxLayout()
            self.cmb_profiles = QComboBox()
            self.btn_del_prof = QPushButton(self._tr("Удалить подключение", "Delete connection"))
            self.btn_add_prof = QPushButton(self._tr("+ Добавить подключение", "+ Add connection"))
            self.btn_del_prof.setAutoDefault(False)
            self.btn_add_prof.setAutoDefault(False)
            self.btn_del_prof.clicked.connect(self.on_delete_profile)
            self.btn_add_prof.clicked.connect(self.on_add_profile)
            prof_row.addWidget(self.cmb_profiles, 1)
            prof_row.addWidget(self.btn_add_prof)
            prof_row.addWidget(self.btn_del_prof)
            form.addRow(self._tr("Сохранённые подключения:", "Saved connections:"), prof_row)
            self._refresh_profiles_combo(settings.get("active_profile", 0))
            self.cmb_profiles.currentIndexChanged.connect(self.on_profile_selected)
            self.ed_name.textEdited.connect(self._on_name_edited)

        lay.addLayout(form)

        self.link = QLabel(
            f'<a href="help">{self._tr("Как сделать свой URL и KEY", "How to get your URL and KEY")}</a>',
            self
        )
        self.link.setOpenExternalLinks(False)
        self.link.linkActivated.connect(self.open_help)
        lay.addWidget(self.link)

        btns = QHBoxLayout()
        self.btn_ok = QPushButton(self._tr("Сохранить", "Save"))
        self.btn_ok.setDefault(True)
        self.btn_ok.setAutoDefault(True)
        self.btn_ok.clicked.connect(self.on_save)
        btn_cancel = QPushButton(self._tr("Отмена", "Cancel"))
        btn_cancel.setAutoDefault(False)
        btn_cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(self.btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)

        self.ed_nick.textChanged.connect(self._update_save_enabled)
        self.ed_url.textChanged.connect(self._update_save_enabled)
        self.ed_key.textChanged.connect(self._update_save_enabled)
        self._update_save_enabled()
        self.btn_ok.setFocus()

    def _tr(self, ru, en):
        return en if self.lang == "en" else ru

    def _update_save_enabled(self):
        ok = bool(self.ed_nick.text().strip() and self.ed_url.text().strip() and self.ed_key.text().strip())
        self.btn_ok.setEnabled(ok)

    def _refresh_profiles_combo(self, select_idx=0):
        if self.cmb_profiles is None:
            return
        self.cmb_profiles.blockSignals(True)
        self.cmb_profiles.clear()
        for p in self._profiles:
            self.cmb_profiles.addItem(p["name"])
        if self._profiles:
            idx = max(0, min(select_idx, len(self._profiles) - 1))
            self.cmb_profiles.setCurrentIndex(idx)
            self.btn_del_prof.setEnabled(True)
        else:
            self.btn_del_prof.setEnabled(False)
        self.cmb_profiles.blockSignals(False)

    def _on_name_edited(self, text):
        if self.cmb_profiles is None or not self._profiles:
            return
        idx = self.cmb_profiles.currentIndex()
        if 0 <= idx < len(self._profiles):
            t = text.strip()
            auto = self._profiles[idx].get("_auto_name")
            if not auto:
                others = self._profiles[:idx] + self._profiles[idx + 1:]
                auto = _next_connection_name(others, self.lang)
                self._profiles[idx]["_auto_name"] = auto
            disp = t if t else auto
            self._profiles[idx]["name"] = disp
            self.cmb_profiles.setItemText(idx, disp)

    def on_profile_selected(self, idx):
        if idx < 0 or idx >= len(self._profiles):
            return
        p = self._profiles[idx]
        if p.get("_is_new_empty"):
            self.ed_name.clear()
        else:
            self.ed_name.setText(p.get("name", ""))
        self.ed_url.setText(p.get("url", ""))
        self.ed_key.setText(p.get("key", ""))

    def on_delete_profile(self):
        if not self._profiles or self.cmb_profiles is None:
            return
        idx = self.cmb_profiles.currentIndex()
        if 0 <= idx < len(self._profiles):
            self._profiles.pop(idx)
        self._refresh_profiles_combo(min(idx, len(self._profiles) - 1))
        if self._profiles:
            self.on_profile_selected(self.cmb_profiles.currentIndex())
        else:
            self.ed_name.clear()
            self.ed_url.clear()
            self.ed_key.clear()

    def on_add_profile(self):
        auto_name = _next_connection_name(self._profiles, self.lang)
        self._profiles.append({
            "name": auto_name,
            "url": "",
            "key": "",
            "_auto_name": auto_name,
            "_is_new_empty": True,
        })
        new_idx = len(self._profiles) - 1
        self._refresh_profiles_combo(new_idx)
        self.ed_name.clear()
        self.ed_url.clear()
        self.ed_key.clear()
        self.ed_name.setFocus()

    def on_color_changed(self, idx):
        if self.cmb_color.itemData(idx) == "CUSTOM":
            col = QColorDialog.getColor(
                QColor(self._custom_color), self, self._tr("Выберите цвет", "Choose color")
            )
            if col.isValid():
                self._custom_color = col.name()
            else:
                self._custom_color = self.settings.get("color", "#01A2FF")

    def open_help(self, _):
        if self._help_dlg is not None and self._help_dlg.isVisible():
            self._help_dlg.raise_()
            self._help_dlg.activateWindow()
            return
        dlg = HelpDialog(self, lang=self.lang)
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        self._help_dlg = dlg
        center_dialog_on_screen(dlg)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if self.overlay is not None:
            self.overlay._register_service_window(dlg)
            dlg.finished.connect(lambda _: self.overlay._unregister_service_window(dlg))
        dlg.finished.connect(lambda _: setattr(self, "_help_dlg", None))
        dlg.show()

    def on_save(self):
        nick = self.ed_nick.text().strip()
        url = normalize_url(self.ed_url.text().strip())
        key = self.ed_key.text().strip()
        if not nick or not url or not key:
            return
        name = self.ed_name.text().strip() or _next_connection_name(self._profiles, self.lang)
        color = self.cmb_color.currentData() or "#01A2FF"
        if color == "CUSTOM":
            color = self._custom_color

        idx = self.cmb_profiles.currentIndex() if self.cmb_profiles is not None else 0
        if 0 <= idx < len(self._profiles):
            self._profiles[idx] = {"name": name, "url": url, "key": key}
            active_idx = idx
        else:
            self._profiles.append({"name": name, "url": url, "key": key})
            active_idx = len(self._profiles) - 1

        clean_profiles = []
        new_active = 0
        for i, p in enumerate(self._profiles):
            pu = normalize_url(p.get("url", ""))
            pk = str(p.get("key", "")).strip()
            pn = str(p.get("name", "")).strip() or _next_connection_name(clean_profiles, self.lang)
            if pu and pk:
                if i == active_idx:
                    new_active = len(clean_profiles)
                clean_profiles.append({"name": pn, "url": pu, "key": pk})

        self.settings["display"] = nick
        self.settings["color"] = color
        self.settings["url"] = url
        self.settings["key"] = key
        self.settings["profiles"] = clean_profiles
        self.settings["active_profile"] = new_active
        self.accept()


class ChatIconBtn(QPushButton):
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.setBrush(QColor(52, 55, 64, 240) if self.underMouse() else QColor(28, 30, 36, 235))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, w, h)
        p.setBrush(QColor(255, 255, 255, 240))
        bw, bh = w * 0.48, h * 0.38
        bx, by = (w - bw) / 2, (h - bh) / 2 - h * 0.03
        p.drawRoundedRect(QRectF(bx, by, bw, bh), w * 0.09, w * 0.09)
        tail = QPolygonF([
            QPointF(bx + bw * 0.20, by + bh - 0.5),
            QPointF(bx + bw * 0.44, by + bh - 0.5),
            QPointF(bx + bw * 0.16, by + bh + h * 0.09)
        ])
        p.drawPolygon(tail)
        p.setBrush(QColor(28, 30, 36, 255))
        r = max(1.2, w * 0.033)
        cy = by + bh / 2
        for dx in (-0.23, 0.0, 0.23):
            p.drawEllipse(QPointF(w / 2 + bw * dx, cy), r, r)


class BackdropWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(18, 18, 22, 215))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(self.rect(), 10, 10)


class CommandPopup(QWidget):
    chosen = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._items = []
        self._selected = 0
        self._scales = []
        self._target_scales = []
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._anim_step)
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(1.0)
        self.setGraphicsEffect(self._opacity)
        self._anchor_widget = None
        self._prefer_bottom = True
        self._hover_row = -1
        self._fade = None
        self._slide = None
        self._was_visible = False
        self.setMouseTracking(True)
        self.hide()

    def _base_row_h(self):
        return 28

    def _row_scale(self, row, cur):
        return 1.0 if row == cur else 0.7

    def _rebuild_scales(self):
        n = len(self._items)
        self._target_scales = [self._row_scale(i, self._selected) for i in range(n)]
        if len(self._scales) != n:
            self._scales = list(self._target_scales)
        self._anim_timer.start(30)

    def _anim_step(self):
        done = True
        for i in range(len(self._scales)):
            cur = self._scales[i]
            tgt = self._target_scales[i]
            if abs(cur - tgt) > 0.01:
                self._scales[i] = cur + (tgt - cur) * 0.25
                done = False
            else:
                self._scales[i] = tgt
        self._relayout_rows()
        self.update()
        if done:
            self._anim_timer.stop()

    def _total_height(self):
        total = 8
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            total += max(16, int(round(self._base_row_h() * s)))
        return total

    def _relayout_rows(self):
        new_h = self._total_height()
        if new_h != self.height():
            self.setFixedHeight(new_h)
        if self._anchor_widget is not None:
            self._reposition()

    def _reposition(self):
        if self._anchor_widget is None:
            return
        g_top = self._anchor_widget.mapToGlobal(QPoint(0, 0))
        g_bot = self._anchor_widget.mapToGlobal(QPoint(0, self._anchor_widget.height()))
        h = self.height()
        x = g_bot.x()
        y = g_bot.y() + 6 if self._prefer_bottom else g_top.y() - h - 6
        self.move(x, y)

    def _same_items(self, items):
        return len(items) == len(self._items) and all(a[1] == b[1] for a, b in zip(items, self._items))

    def show_items(self, items, anchor_widget, prefer_bottom=True):
        items = list(items)
        if not items:
            self.hide()
            self._was_visible = False
            return
        if self._was_visible and self._same_items(items) and self.isVisible():
            self._anchor_widget = anchor_widget
            self._prefer_bottom = prefer_bottom
            self._reposition()
            return
        self._items = items
        if self._fade:
            self._fade.stop()
        if self._slide:
            self._slide.stop()
        self._selected = 0
        self._anchor_widget = anchor_widget
        self._prefer_bottom = prefer_bottom
        w = max(anchor_widget.width(), 240)
        self.setFixedWidth(w)
        self._scales = []
        self._rebuild_scales()
        self._relayout_rows()
        self._opacity.setOpacity(0.0)
        self.show()
        self.raise_()
        self._fade = QPropertyAnimation(self._opacity, b"opacity", self)
        self._fade.setDuration(140)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.start()
        g_top = anchor_widget.mapToGlobal(QPoint(0, 0))
        g_bot = anchor_widget.mapToGlobal(QPoint(0, anchor_widget.height()))
        x = g_bot.x()
        h = self.height()
        y = g_bot.y() + 6 if prefer_bottom else g_top.y() - h - 6
        self._slide = QPropertyAnimation(self, b"pos", self)
        self._slide.setDuration(140)
        self._slide.setStartValue(QPoint(x, y + (8 if prefer_bottom else -8)))
        self._slide.setEndValue(QPoint(x, y))
        self._slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._slide.start()
        self._was_visible = True

    def move_selection(self, delta):
        if not self.isVisible() or not self._items:
            return
        self._selected = (self._selected + delta) % len(self._items)
        self._rebuild_scales()
        self.update()

    def accept_current(self):
        if not self.isVisible() or not self._items:
            return None
        val = self._items[self._selected][1]
        self.hide()
        self._was_visible = False
        return val

    def hide(self):
        self._was_visible = False
        super().hide()

    def _row_at(self, pos):
        y = 4
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            h = max(16, int(round(self._base_row_h() * s)))
            if y <= pos.y() < y + h:
                return i
            y += h
        return -1

    def mouseMoveEvent(self, e):
        r = self._row_at(e.position().toPoint())
        if r != self._hover_row:
            self._hover_row = r
            if r >= 0 and r != self._selected:
                self._selected = r
                self._rebuild_scales()
                self.update()
        super().mouseMoveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            r = self._row_at(e.position().toPoint())
            if r >= 0:
                self._selected = r
                self.chosen.emit(self._items[r][1])
                self.hide()
                return
        super().mousePressEvent(e)

    def leaveEvent(self, e):
        self._hover_row = -1
        super().leaveEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(30, 32, 38, 250))
        p.drawRoundedRect(self.rect(), 10, 10)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#3a3d46"), 1))
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 10, 10)
        y = 4
        for i in range(len(self._items)):
            s = self._scales[i] if i < len(self._scales) else 1.0
            h = max(16, int(round(self._base_row_h() * s)))
            row_rect = QRectF(4, y, self.width() - 8, h)
            if i == self._selected:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(1, 162, 255, 70))
                p.drawRoundedRect(row_rect, 6, 6)
            elif i == self._hover_row:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(1, 162, 255, 40))
                p.drawRoundedRect(row_rect, 6, 6)
            f = QFont("Segoe UI")
            px = max(8, int(round(12 * s)))
            f.setPixelSize(px)
            f.setWeight(QFont.Weight.Bold if i == self._selected else QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(QColor("#ffffff"))
            p.drawText(row_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "  " + self._items[i][0])
            y += h
        p.end()


class ChatWin(QWidget):
    HIDE_INPUT_DURATION = 800
    HIDE_MSGS_DURATION = 1000
    hovered = pyqtSignal(bool)
    focus_changed = pyqtSignal(bool)

    def __init__(self, on_send, on_act, on_return_focus):
        super().__init__()
        self.on_send = on_send
        self.on_act = on_act
        self.on_return_focus = on_return_focus

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.backdrop = BackdropWidget(self)
        self.backdrop.lower()

        self.box = QTextBrowser()
        self.box.setParent(self)
        self.box.setReadOnly(True)
        self.box.setOpenLinks(False)
        self.box.setOpenExternalLinks(False)
        self.box.anchorClicked.connect(self._on_link)

        self.inp = QLineEdit(placeholderText="To chat click here or press / key")
        self.inp.setParent(self)
        self.inp.returnPressed.connect(self.send)
        self.inp.textEdited.connect(lambda _: self.on_act())

        self.backdrop.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._eff_box = QGraphicsOpacityEffect(self.box)
        self._eff_box.setOpacity(1.0)
        self.box.setGraphicsEffect(self._eff_box)

        self._eff_backdrop = QGraphicsOpacityEffect(self.backdrop)
        self._eff_backdrop.setOpacity(1.0)
        self.backdrop.setGraphicsEffect(self._eff_backdrop)

        self._eff_inp = QGraphicsOpacityEffect(self.inp)
        self._eff_inp.setOpacity(1.0)
        self.inp.setGraphicsEffect(self._eff_inp)

        self._anim_box = QPropertyAnimation(self._eff_box, b"opacity", self)
        self._anim_box.setDuration(self.HIDE_MSGS_DURATION)
        self._anim_box.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._anim_backdrop = QPropertyAnimation(self._eff_backdrop, b"opacity", self)
        self._anim_backdrop.setDuration(self.HIDE_INPUT_DURATION)
        self._anim_backdrop.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._anim_inp = QPropertyAnimation(self._eff_inp, b"opacity", self)
        self._anim_inp.setDuration(self.HIDE_INPUT_DURATION)
        self._anim_inp.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self.box.setStyleSheet(
            "QTextEdit{background:transparent;color:#fff;"
            "padding:8px;font:13px 'Segoe UI';border:none}"
            "QScrollBar:vertical{width:0}"
        )
        self.inp.setStyleSheet(
            "QLineEdit{background:rgba(28,30,36,235);color:#fff;border-radius:8px;"
            "padding:0 12px;font:13px 'Segoe UI';border:none}"
        )

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))

    def _on_link(self, url):
        try:
            QDesktopServices.openUrl(url)
        except Exception:
            pass

    def enterEvent(self, e):
        self.on_act()
        self.hovered.emit(True)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.hovered.emit(False)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        self.on_act()

    def event(self, e):
        if e.type() == QEvent.Type.WindowActivate:
            self.focus_changed.emit(True)
        elif e.type() == QEvent.Type.WindowDeactivate:
            self.focus_changed.emit(False)
        return super().event(e)

    def _animate_to(self, anim, effect, value):
        anim.stop()
        anim.setStartValue(effect.opacity())
        anim.setEndValue(value)
        anim.start()

    def _set_instant(self, anim, effect, value):
        anim.stop()
        effect.setOpacity(value)

    def hide_input(self):
        self._animate_to(self._anim_inp, self._eff_inp, 0.0)
        self._animate_to(self._anim_backdrop, self._eff_backdrop, 0.0)

    def show_input(self):
        self._animate_to(self._anim_inp, self._eff_inp, 1.0)
        self._animate_to(self._anim_backdrop, self._eff_backdrop, 1.0)

    def show_input_instant(self):
        self._set_instant(self._anim_inp, self._eff_inp, 1.0)
        self._set_instant(self._anim_backdrop, self._eff_backdrop, 1.0)

    def hide_msgs(self):
        self._animate_to(self._anim_box, self._eff_box, 0.0)

    def show_msgs(self):
        self._animate_to(self._anim_box, self._eff_box, 1.0)

    def show_msgs_instant(self):
        self._set_instant(self._anim_box, self._eff_box, 1.0)

    def show_all_instant(self):
        self.show_input_instant()
        self.show_msgs_instant()

    def apply_geoms(self, box_abs, inp_abs):
        bx, by, bw, bh = box_abs
        ix, iy, iw, ih = inp_abs
        min_x = min(bx, ix)
        min_y = min(by, iy)
        w = max(bw, iw)
        h_box = bh
        h_inp = ih
        total_h = h_box + h_inp
        rel_bx = int(round(bx - min_x))
        rel_by = int(round(by - min_y))
        rel_bw = int(round(bw))
        rel_bh = int(round(bh))
        self.backdrop.setGeometry(0, 0, int(round(w)), int(round(total_h)))
        self.box.setGeometry(rel_bx, rel_by, rel_bw, rel_bh)
        self.inp.setGeometry(int(round(ix - min_x)), int(round(h_box)), int(round(iw)), int(round(ih)))
        self.backdrop.lower()
        return (int(round(min_x)), int(round(min_y)),
                int(round(w)), int(round(total_h)))

    def send(self):
        self.on_act()
        t = self.inp.text().strip()
        if t:
            self.on_send(t)
            self.inp.clear()
        self.on_return_focus()
