"""
++++++++++++++++++++++++++++++++++
  ______   __                       _
 | __ ) \ / /  ___ _ __   ___ _ __ | |_   _ ____
 |  _ \\ V /  / __| '_ \ / _ \ '_ \| | | | |_  /
 | |_) || |   \__ \ | | |  __/ |_) | | |_| |/ /
 |____/ |_|   |___/_| |_|\___| .__/|_|\__, /___|
                             |_|      |___/

++++++++++++++++++++++++++++++++++
Telegram - https://t.me/resourcessneplyz
"""

import sys
import os
import json
import keyboard
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QSlider, QPushButton, QComboBox, QCheckBox, QColorDialog,
    QSpinBox, QFileDialog, QSystemTrayIcon, QMenu, QInputDialog,
    QMessageBox, QLineEdit, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QTimer, QRectF
from PyQt6.QtGui import (
    QPainter, QPen, QColor, QBrush, QPixmap, QIcon, QAction, QLinearGradient
)

APP_NAME = "Crosshair Overlay"
BASE_DIR = os.path.dirname(
    sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
)
CONFIG_FILE = os.path.join(BASE_DIR, "crosshair_profiles.json")

STYLE_PNG = "PNG-картинка"
STYLES = [
    "Крест", "Крест + Точка", "Т-образный", "Точка",
    "Круг", "Круг + Точка", "Квадрат", STYLE_PNG,
]

DEFAULT_PROFILE = {
    "style": "Крест",
    "size": 12,
    "thickness": 2,
    "gap": 4,
    "dot_size": 2,
    "color": "#00ff00",
    "opacity": 100,
    "rotation": 0,
    "outline": True,
    "outline_color": "#000000",
    "outline_thickness": 1,
    "offset_x": 0,
    "offset_y": 0,
    "monitor": 0,
    "image_path": "",
}


def _seg(painter: QPainter, x1: int, y1: int, x2: int, y2: int, grow: int):
    dx = (x2 > x1) - (x2 < x1)
    dy = (y2 > y1) - (y2 < y1)
    painter.drawLine(x1 - dx * grow, y1 - dy * grow, x2 + dx * grow, y2 + dy * grow)


def _draw_shape(painter: QPainter, p: dict, color: QColor, thickness: int, grow: int):
    style = p["style"]
    size, gap = p["size"], p["gap"]

    pen = QPen(color, thickness, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap,
               Qt.PenJoinStyle.MiterJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if style in ("Крест", "Крест + Точка", "Т-образный"):
        if style != "Т-образный":
            _seg(painter, 0, -gap, 0, -gap - size, grow)
        _seg(painter, 0, gap, 0, gap + size, grow)
        _seg(painter, -gap, 0, -gap - size, 0, grow)
        _seg(painter, gap, 0, gap + size, 0, grow)

    if style in ("Круг", "Круг + Точка"):
        painter.drawEllipse(-size, -size, size * 2, size * 2)

    if style == "Квадрат":
        painter.drawRect(-size, -size, size * 2, size * 2)

    if style in ("Точка", "Крест + Точка", "Круг + Точка"):
        r = p["dot_size"] + grow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(-r, -r, r * 2, r * 2)


def draw_crosshair(painter: QPainter, cx: float, cy: float, p: dict, pixmap=None):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setOpacity(p["opacity"] / 100.0)
    painter.save()
    painter.translate(cx, cy)
    painter.rotate(p["rotation"])

    if p["style"] == STYLE_PNG:
        if pixmap is not None:
            target = max(8, p["size"] * 3)
            scaled = pixmap.scaled(
                target, target,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(-scaled.width() // 2, -scaled.height() // 2, scaled)
        painter.restore()
        return

    if p["outline"]:
        ot = p["outline_thickness"]
        _draw_shape(painter, p, QColor(p["outline_color"]), p["thickness"] + 2 * ot, ot)
    _draw_shape(painter, p, QColor(p["color"]), p["thickness"], 0)
    painter.restore()


def create_tray_icon() -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#00ff00"), 3))
    painter.drawLine(16, 4, 16, 12)
    painter.drawLine(16, 20, 16, 28)
    painter.drawLine(4, 16, 12, 16)
    painter.drawLine(20, 16, 28, 16)
    painter.end()
    return QIcon(pixmap)


def style_color_button(btn: QPushButton, hex_color: str):
    c = QColor(hex_color)
    lum = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
    fg = "#000000" if lum > 150 else "#ffffff"
    btn.setStyleSheet(
        f"QPushButton {{ background-color: {c.name()}; color: {fg};"
        f" border: 1px solid #3f3f46; border-radius: 5px; padding: 6px 10px; }}"
    )


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = sys.executable
    pyw = exe.replace("python.exe", "pythonw.exe")
    if os.path.exists(pyw):
        exe = pyw
    return f'"{exe}" "{os.path.abspath(__file__)}"'


def is_autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
        return True
    except OSError:
        return False


def set_autostart(enabled: bool) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


class HotkeyBridge(QObject):
    toggle_signal = pyqtSignal()
    show_signal = pyqtSignal()


class CrosshairOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.profile = dict(DEFAULT_PROFILE)
        self.pixmap = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self.resize(400, 400)
        self.reposition()

        self.raise_timer = QTimer(self)
        self.raise_timer.setInterval(1500)
        self.raise_timer.timeout.connect(self._keep_on_top)
        self.raise_timer.start()

    def _keep_on_top(self):
        if self.isVisible():
            self.raise_()

    def showEvent(self, event):
        super().showEvent(event)
        self._make_click_through()

    def _make_click_through(self):
        if sys.platform != "win32":
            return
        try:
            import ctypes
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_NOACTIVATE = 0x08000000
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE,
                style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            )
        except Exception:
            pass

    def load_image(self, path: str):
        self.profile["image_path"] = path
        if path and os.path.exists(path):
            pix = QPixmap(path)
            self.pixmap = pix if not pix.isNull() else None
        else:
            self.pixmap = None
        self.update()

    def reposition(self):
        screens = QApplication.screens()
        idx = min(max(0, self.profile.get("monitor", 0)), len(screens) - 1)
        geo = screens[idx].geometry()
        x = geo.x() + (geo.width() - self.width()) // 2 + self.profile["offset_x"]
        y = geo.y() + (geo.height() - self.height()) // 2 + self.profile["offset_y"]
        self.move(x, y)

    def paintEvent(self, event):
        painter = QPainter(self)
        draw_crosshair(painter, self.width() / 2, self.height() / 2, self.profile, self.pixmap)


class PreviewWidget(QWidget):
    def __init__(self, overlay: CrosshairOverlay):
        super().__init__()
        self.overlay = overlay
        self.setFixedHeight(130)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#33463a"))
        grad.setColorAt(1.0, QColor("#1b2230"))
        painter.setBrush(QBrush(grad))
        painter.setPen(QPen(QColor("#2e2e34")))
        painter.drawRoundedRect(QRectF(self.rect().adjusted(0, 0, -1, -1)), 8, 8)

        p = self.overlay.profile
        if p["style"] == STYLE_PNG:
            extent = max(8, p["size"] * 3) / 2
        else:
            extent = max(p["size"] + p["gap"], p["size"]) + p["thickness"] + p["outline_thickness"] + 2
        scale = min(1.0, (self.height() / 2 - 8) / max(extent, 1))

        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(scale, scale)
        draw_crosshair(painter, 0, 0, p, self.overlay.pixmap)


class SettingsWindow(QWidget):
    def __init__(self, overlay: CrosshairOverlay):
        super().__init__()
        self.overlay = overlay
        self.is_loading_profile = False
        self.sliders = {}
        self.config = self.load_config()

        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(400)
        self.save_timer.timeout.connect(self.save_config)

        self.bridge = HotkeyBridge()
        self.bridge.toggle_signal.connect(self.toggle_overlay_hotkey)
        self.bridge.show_signal.connect(self.show_window)

        self.init_ui()
        self.init_tray()
        self.apply_profile(self.config["active_profile"])
        self.register_hotkeys()

    def load_config(self) -> dict:
        default = {
            "active_profile": "Default",
            "hotkey": "insert",
            "settings_hotkey": "ctrl+shift+c",
            "profiles": {"Default": dict(DEFAULT_PROFILE)},
        }
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data.get("profiles"), dict) and data["profiles"]:
                    data["profiles"] = {
                        n: {**DEFAULT_PROFILE, **pr} for n, pr in data["profiles"].items()
                    }
                    data.setdefault("hotkey", default["hotkey"])
                    data.setdefault("settings_hotkey", default["settings_hotkey"])
                    if data.get("active_profile") not in data["profiles"]:
                        data["active_profile"] = next(iter(data["profiles"]))
                    return data
            except (json.JSONDecodeError, OSError, AttributeError):
                pass
        return default

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except OSError as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))

    def init_ui(self):
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(create_tray_icon())
        self.setFixedWidth(390)
        self.setStyleSheet("""
            QWidget { background-color: #121214; color: #e4e4e7; font-family: Segoe UI, sans-serif; font-size: 13px; }
            QComboBox, QSpinBox, QLineEdit {
                background-color: #1e1e22; border: 1px solid #2e2e34; border-radius: 5px; padding: 4px 8px;
            }
            QComboBox QAbstractItemView { background-color: #1e1e22; selection-background-color: #3f3f46; }
            QPushButton {
                background-color: #27272a; border: 1px solid #3f3f46; border-radius: 5px; padding: 6px 10px;
            }
            QPushButton:hover { background-color: #3f3f46; }
            QSlider::groove:horizontal { height: 4px; background: #2e2e34; border-radius: 2px; }
            QSlider::handle:horizontal { background: #e4e4e7; width: 12px; margin: -4px 0; border-radius: 6px; }
            QSlider::sub-page:horizontal { background: #22c55e; border-radius: 2px; }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(9)
        layout.setContentsMargins(14, 14, 14, 14)

        self.preview = PreviewWidget(self.overlay)
        layout.addWidget(self.preview)

        layout.addWidget(self._section("Профиль"))
        prof_row = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(list(self.config["profiles"].keys()))
        self.profile_combo.setCurrentText(self.config["active_profile"])
        self.profile_combo.currentTextChanged.connect(self.on_profile_changed)
        prof_row.addWidget(self.profile_combo, 1)
        for text, tip, slot in (
                ("+", "Создать профиль (копия текущего)", self.create_profile),
                ("✕", "Удалить профиль", self.delete_profile),
                ("⭳", "Импорт профиля из JSON", self.import_profile),
                ("⭱", "Экспорт профиля в JSON", self.export_profile),
        ):
            b = QPushButton(text)
            b.setFixedWidth(32)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            prof_row.addWidget(b)
        layout.addLayout(prof_row)

        layout.addWidget(self._divider())

        self.toggle_cb = QCheckBox("Показывать прицел")
        self.toggle_cb.setChecked(True)
        self.toggle_cb.stateChanged.connect(self.toggle_overlay)
        layout.addWidget(self.toggle_cb)

        layout.addWidget(self._section("Внешний вид"))
        self.style_combo = QComboBox()
        self.style_combo.addItems(STYLES)
        self.style_combo.currentTextChanged.connect(self.update_settings)
        layout.addWidget(self.style_combo)

        png_row = QHBoxLayout()
        self.png_btn = QPushButton("Выбрать PNG-прицел...")
        self.png_btn.clicked.connect(self.pick_png)
        png_row.addWidget(self.png_btn)
        self.png_label = QLabel("Не выбран")
        self.png_label.setStyleSheet("color: #a1a1aa; font-size: 11px;")
        png_row.addWidget(self.png_label, 1)
        layout.addLayout(png_row)

        self._add_slider(layout, "size", "Размер", 2, 100)
        self._add_slider(layout, "thickness", "Толщина", 1, 15)
        self._add_slider(layout, "gap", "Зазор", 0, 40)
        self._add_slider(layout, "dot_size", "Размер точки", 1, 12)
        self._add_slider(layout, "rotation", "Поворот (°)", 0, 90)
        self._add_slider(layout, "opacity", "Прозрачность (%)", 10, 100)

        color_row = QHBoxLayout()
        self.color_btn = QPushButton("Цвет прицела")
        self.color_btn.clicked.connect(self.pick_color)
        color_row.addWidget(self.color_btn)
        self.outline_color_btn = QPushButton("Цвет обводки")
        self.outline_color_btn.clicked.connect(self.pick_outline_color)
        color_row.addWidget(self.outline_color_btn)
        layout.addLayout(color_row)

        self.outline_cb = QCheckBox("Обводка")
        self.outline_cb.stateChanged.connect(self.update_settings)
        layout.addWidget(self.outline_cb)
        self._add_slider(layout, "outline_thickness", "Толщина обводки", 1, 4)

        layout.addWidget(self._divider())

        layout.addWidget(self._section("Положение"))
        offset_layout = QHBoxLayout()
        offset_layout.addWidget(QLabel("Смещение X:"))
        self.offset_x_spin = QSpinBox()
        self.offset_x_spin.setRange(-1000, 1000)
        self.offset_x_spin.valueChanged.connect(self.update_settings)
        offset_layout.addWidget(self.offset_x_spin)
        offset_layout.addWidget(QLabel("Y:"))
        self.offset_y_spin = QSpinBox()
        self.offset_y_spin.setRange(-1000, 1000)
        self.offset_y_spin.valueChanged.connect(self.update_settings)
        offset_layout.addWidget(self.offset_y_spin)
        layout.addLayout(offset_layout)

        mon_row = QHBoxLayout()
        mon_row.addWidget(QLabel("Монитор:"))
        self.monitor_combo = QComboBox()
        for i, s in enumerate(QApplication.screens()):
            g = s.geometry()
            self.monitor_combo.addItem(f"{i + 1} ({g.width()}×{g.height()})")
        self.monitor_combo.currentIndexChanged.connect(self.update_settings)
        mon_row.addWidget(self.monitor_combo, 1)
        layout.addLayout(mon_row)

        layout.addWidget(self._divider())

        layout.addWidget(self._section("Горячие клавиши"))
        self.hotkey_input = self._hotkey_row(layout, "Вкл/Выкл прицел:", self.config["hotkey"],
                                             "insert, f8, alt+x")
        self.settings_hotkey_input = self._hotkey_row(layout, "Открыть настройки:",
                                                      self.config["settings_hotkey"], "ctrl+shift+c")
        hk_btn = QPushButton("Применить клавиши")
        hk_btn.clicked.connect(self.apply_hotkeys_from_input)
        layout.addWidget(hk_btn)

        layout.addWidget(self._divider())

        self.autostart_cb = QCheckBox("Запускать вместе с Windows")
        if sys.platform == "win32":
            self.autostart_cb.setChecked(is_autostart_enabled())
            self.autostart_cb.stateChanged.connect(self.on_autostart_changed)
        else:
            self.autostart_cb.setEnabled(False)
        layout.addWidget(self.autostart_cb)

        reset_btn = QPushButton("Сбросить профиль к стандартному")
        reset_btn.clicked.connect(self.reset_profile)
        layout.addWidget(reset_btn)

        note = QLabel("Работает в игре в режиме «Окно без рамки» (Borderless).")
        note.setStyleSheet("color: #71717a; font-size: 11px;")
        note.setWordWrap(True)
        layout.addWidget(note)

        self.setLayout(layout)

    def _section(self, text: str) -> QLabel:
        lbl = QLabel(text.upper())
        lbl.setStyleSheet("color: #22c55e; font-size: 10px; font-weight: bold; letter-spacing: 1px;")
        return lbl

    def _divider(self) -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #2e2e34;")
        return line

    def _hotkey_row(self, layout, label, value, placeholder) -> QLineEdit:
        row = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setFixedWidth(130)
        row.addWidget(lbl)
        edit = QLineEdit(value)
        edit.setPlaceholderText(f"например: {placeholder}")
        row.addWidget(edit)
        layout.addLayout(row)
        return edit

    def _add_slider(self, layout, key, label_text, min_val, max_val):
        row = QHBoxLayout()
        default_val = DEFAULT_PROFILE[key]
        label = QLabel(f"{label_text}: {default_val}")
        label.setFixedWidth(150)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(min_val, max_val)
        slider.setValue(default_val)
        slider.valueChanged.connect(lambda v, l=label, t=label_text: l.setText(f"{t}: {v}"))
        slider.valueChanged.connect(self.update_settings)
        row.addWidget(label)
        row.addWidget(slider)
        layout.addLayout(row)
        self.sliders[key] = (slider, label)

    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(create_tray_icon(), self)
        self.tray_icon.setToolTip(APP_NAME)

        menu = QMenu()
        a_show = QAction("Настройки", self)
        a_show.triggered.connect(self.show_window)
        menu.addAction(a_show)

        a_toggle = QAction("Вкл / Выкл прицел", self)
        a_toggle.triggered.connect(self.toggle_overlay_hotkey)
        menu.addAction(a_toggle)

        menu.addSeparator()
        a_quit = QAction("Выход", self)
        a_quit.triggered.connect(self.quit_app)
        menu.addAction(a_quit)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.Trigger):
            self.show_window()

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            APP_NAME,
            "Приложение свёрнуто в трей. Для выхода нажмите ПКМ по иконке в трее.",
            QSystemTrayIcon.MessageIcon.Information, 2000,
        )

    def quit_app(self):
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        self.save_config()
        self.tray_icon.hide()
        self.overlay.close()
        QApplication.quit()

    def register_hotkeys(self):
        try:
            keyboard.unhook_all_hotkeys()
            toggle = self.config["hotkey"].strip()
            show = self.config["settings_hotkey"].strip()
            if toggle:
                keyboard.add_hotkey(toggle, lambda: self.bridge.toggle_signal.emit())
            if show:
                keyboard.add_hotkey(show, lambda: self.bridge.show_signal.emit())
        except Exception as e:
            QMessageBox.warning(self, "Ошибка клавиши", f"Не удалось назначить клавиши:\n{e}")

    def apply_hotkeys_from_input(self):
        self.config["hotkey"] = self.hotkey_input.text().strip()
        self.config["settings_hotkey"] = self.settings_hotkey_input.text().strip()
        self.register_hotkeys()
        self.save_config()

    def toggle_overlay_hotkey(self):
        self.toggle_cb.setChecked(not self.toggle_cb.isChecked())

    def on_autostart_changed(self):
        if not set_autostart(self.autostart_cb.isChecked()):
            QMessageBox.warning(self, "Автозапуск", "Не удалось изменить автозапуск.")

    def apply_profile(self, name: str):
        saved = self.config["profiles"].get(name)
        if saved is None:
            return
        self.is_loading_profile = True
        self.overlay.profile = {**DEFAULT_PROFILE, **saved}
        p = self.overlay.profile

        self.style_combo.setCurrentText(p["style"])
        for key, (slider, _) in self.sliders.items():
            slider.setValue(int(p[key]))
        self.outline_cb.setChecked(p["outline"])
        self.offset_x_spin.setValue(p["offset_x"])
        self.offset_y_spin.setValue(p["offset_y"])
        self.monitor_combo.setCurrentIndex(min(p["monitor"], self.monitor_combo.count() - 1))
        style_color_button(self.color_btn, p["color"])
        style_color_button(self.outline_color_btn, p["outline_color"])

        self.overlay.load_image(p["image_path"])
        self.png_label.setText(os.path.basename(p["image_path"]) if p["image_path"] else "Не выбран")

        self.is_loading_profile = False
        self.update_settings()

    def on_profile_changed(self, name: str):
        if not name or self.is_loading_profile:
            return
        self.config["active_profile"] = name
        self.apply_profile(name)
        self.save_config()

    def create_profile(self):
        name, ok = QInputDialog.getText(self, "Новый профиль", "Введите название профиля:")
        if not (ok and name.strip()):
            return
        name = name.strip()
        if name in self.config["profiles"]:
            QMessageBox.warning(self, "Ошибка", "Профиль с таким именем уже существует.")
            return
        self.config["profiles"][name] = dict(self.overlay.profile)
        self.config["active_profile"] = name
        self.profile_combo.addItem(name)
        self.profile_combo.setCurrentText(name)
        self.save_config()

    def delete_profile(self):
        if len(self.config["profiles"]) <= 1:
            QMessageBox.information(self, "Нельзя удалить", "Должен остаться хотя бы один профиль.")
            return
        current = self.profile_combo.currentText()
        answer = QMessageBox.question(self, "Удаление", f"Удалить профиль «{current}»?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        del self.config["profiles"][current]
        self.is_loading_profile = True
        self.profile_combo.removeItem(self.profile_combo.currentIndex())
        new_active = self.profile_combo.currentText()
        self.config["active_profile"] = new_active
        self.is_loading_profile = False
        self.apply_profile(new_active)
        self.save_config()

    def export_profile(self):
        name = self.profile_combo.currentText()
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт профиля", f"{name}.json", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.overlay.profile, f, indent=4, ensure_ascii=False)
        except OSError as e:
            QMessageBox.warning(self, "Ошибка экспорта", str(e))

    def import_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, "Импорт профиля", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Файл не похож на профиль прицела.")
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Ошибка импорта", str(e))
            return

        base = os.path.splitext(os.path.basename(path))[0] or "Imported"
        name, i = base, 2
        while name in self.config["profiles"]:
            name = f"{base} ({i})"
            i += 1
        self.config["profiles"][name] = {**DEFAULT_PROFILE, **data}
        self.profile_combo.addItem(name)
        self.profile_combo.setCurrentText(name)

    def reset_profile(self):
        answer = QMessageBox.question(self, "Сброс", "Сбросить настройки текущего профиля?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        name = self.config["active_profile"]
        self.config["profiles"][name] = dict(DEFAULT_PROFILE)
        self.apply_profile(name)

    def toggle_overlay(self):
        if self.toggle_cb.isChecked():
            self.overlay.show()
        else:
            self.overlay.hide()

    def pick_color(self):
        color = QColorDialog.getColor(QColor(self.overlay.profile["color"]), self, "Цвет прицела")
        if color.isValid():
            self.overlay.profile["color"] = color.name()
            style_color_button(self.color_btn, color.name())
            self.update_settings()

    def pick_outline_color(self):
        color = QColorDialog.getColor(QColor(self.overlay.profile["outline_color"]), self, "Цвет обводки")
        if color.isValid():
            self.overlay.profile["outline_color"] = color.name()
            style_color_button(self.outline_color_btn, color.name())
            self.update_settings()

    def pick_png(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите PNG-прицел", "", "Изображения (*.png *.webp *.ico)"
        )
        if path:
            self.overlay.load_image(path)
            self.png_label.setText(os.path.basename(path))
            self.style_combo.setCurrentText(STYLE_PNG)
            self.update_settings()

    def update_settings(self):
        if self.is_loading_profile:
            return

        p = self.overlay.profile
        p["style"] = self.style_combo.currentText()
        for key, (slider, _) in self.sliders.items():
            p[key] = slider.value()
        p["outline"] = self.outline_cb.isChecked()
        p["offset_x"] = self.offset_x_spin.value()
        p["offset_y"] = self.offset_y_spin.value()
        p["monitor"] = max(0, self.monitor_combo.currentIndex())

        self.overlay.reposition()
        self.overlay.update()
        self.preview.update()

        self.config["profiles"][self.config["active_profile"]] = dict(p)
        self.save_timer.start()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    overlay = CrosshairOverlay()
    overlay.show()

    settings = SettingsWindow(overlay)
    settings.show()

    sys.exit(app.exec())
