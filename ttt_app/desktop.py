# -*- coding: utf-8 -*-
"""Windows-Einbindung: Hell/Dunkel-Erkennung, dunkle Titelleiste, Autostart, Infobereich.

Autostart: ein Eintrag unter HKEY_CURRENT_USER\\...\\Run (nur für den eigenen
Benutzer, keine Admin-Rechte). Die App startet dann mit --tray direkt im Infobereich.
Infobereich: über das Paket pystray. Fehlt es, minimiert die App in die Taskleiste.
"""
import os
import sys
import threading
from .i18n import T

IS_WINDOWS = sys.platform == "win32"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "TalkThatTalkCompanion"
PERSONALIZE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


# ---------------------------------------------------------------------------
# Hell / Dunkel
# ---------------------------------------------------------------------------
def system_prefers_dark():
    """True, wenn Windows für Apps den dunklen Modus eingestellt hat."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PERSONALIZE_KEY) as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def is_dark(mode):
    """mode: 'system' | 'light' | 'dark'."""
    if mode == "dark":
        return True
    if mode == "light":
        return False
    return system_prefers_dark()


def set_app_id():
    """Eigene App-Kennung für Windows: sonst zeigt die Taskleiste beim Start über
    pythonw.exe das Python-Symbol statt unseres Logos. Muss VOR dem ersten Fenster laufen."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("YippUndYapp.TalkThatTalk.Companion")
    except Exception:
        pass


def set_window_icon(tk_window, ico_path):
    """Tk gibt Windows nur 32/16 px; die Taskleiste zeichnet aber 24 px (bei 100 %) und
    skaliert dann unscharf. Darum die passende Größe direkt aus der .ico holen."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        from ctypes import wintypes
        from . import winutil
        u = ctypes.windll.user32
        u.LoadImageW.restype = wintypes.HANDLE
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        hwnd = winutil.root_hwnd(tk_window)
        scale = u.GetDpiForWindow(hwnd) / 96.0 if hasattr(u, "GetDpiForWindow") else 1.0
        for which, px in ((1, round(24 * scale)), (0, u.GetSystemMetrics(49))):   # ICON_BIG = Taskleiste, ICON_SMALL = Titel
            h = u.LoadImageW(None, ico_path, 1, px, px, 0x10)                       # IMAGE_ICON, LR_LOADFROMFILE
            if h:
                u.SendMessageW(hwnd, 0x80, which, h)                                # WM_SETICON
    except Exception:
        pass


def set_dark_title_bar(tk_window, dark):
    """Windows 10/11: Titelleiste des Fensters dunkel bzw. hell zeichnen."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        from . import winutil
        hwnd = winutil.root_hwnd(tk_window)
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):   # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE, 19 = ältere Windows-10-Versionen
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # Rahmen neu zeichnen lassen (sonst sieht man die Änderung erst nach dem nächsten Aktivieren)
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x1 | 0x2 | 0x4 | 0x10 | 0x20)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Autostart
# ---------------------------------------------------------------------------
def autostart_command():
    """Befehl, der die App beim Anmelden im Infobereich startet."""
    if getattr(sys, "frozen", False):                      # fertige .exe
        return '"%s" --tray' % sys.executable
    exe = sys.executable
    pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")   # ohne schwarzes Fenster
    if os.path.isfile(pythonw):
        exe = pythonw
    script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ttt_companion.py")
    return '"%s" "%s" --tray' % (exe, script)


def autostart_enabled():
    if not IS_WINDOWS:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled):
    """Gibt True bei Erfolg zurück."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, RUN_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Zweiter Start: das schon laufende Fenster nach vorne holen
# ---------------------------------------------------------------------------
SHOW_EVENT = "TalkThatTalkCompanion_Show"


def _kernel32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateEventW.restype = k.OpenEventW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k.SetEvent.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    return k


def create_show_event():
    """Die laufende App legt das Signal an. Gibt einen Griff zurück (oder None)."""
    if not IS_WINDOWS:
        return None
    try:
        return _kernel32().CreateEventW(None, False, False, SHOW_EVENT) or None
    except Exception:
        return None


def show_requested(handle):
    """True, wenn ein zweiter Start 'Fenster zeigen' angefordert hat (setzt sich selbst zurück)."""
    try:
        return bool(handle) and _kernel32().WaitForSingleObject(handle, 0) == 0
    except Exception:
        return False


def request_show():
    """Vom zweiten Start aufgerufen. Gibt True zurück, wenn die laufende App erreicht wurde."""
    if not IS_WINDOWS:
        return False
    try:
        k = _kernel32()
        h = k.OpenEventW(0x0002, False, SHOW_EVENT)      # EVENT_MODIFY_STATE
        if not h:
            return False
        ok = bool(k.SetEvent(h))
        k.CloseHandle(h)
        return ok
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Infobereich (Symbol unten rechts neben der Uhr)
# ---------------------------------------------------------------------------
def tray_available():
    try:
        import pystray  # noqa: F401
        from PIL import Image  # noqa: F401
        return True
    except Exception:
        return False


class Tray:
    """Symbol im Infobereich. on_show / on_quit werden im Tray-Thread aufgerufen."""

    def __init__(self, icon_path, title, on_show, on_quit, extra_items=None):
        self.icon_path, self.title = icon_path, title
        self.on_show, self.on_quit = on_show, on_quit
        self.extra_items = extra_items          # extra_items(pystray) -> Liste zusätzlicher Menüpunkte
        self._icon = None
        self._lock = threading.Lock()

    def ensure(self):
        """Symbol anzeigen (einmalig anlegen). Gibt False zurück, wenn es nicht geht."""
        with self._lock:
            if self._icon is not None:
                return True
            try:
                import pystray
                from PIL import Image
                image = Image.open(self.icon_path)
                extra = self.extra_items(pystray) if self.extra_items else []
                menu = pystray.Menu(
                    pystray.MenuItem(T("Öffnen"), lambda: self.on_show(), default=True),  # auch Doppelklick
                    *extra,
                    pystray.MenuItem(T("Beenden"), lambda: self.on_quit()),
                )
                self._icon = pystray.Icon(RUN_NAME, image, self.title, menu)
                self._icon.run_detached()
                return True
            except Exception:
                self._icon = None
                return False

    def refresh(self):
        """Häkchen neu einlesen (Windows baut das Menü nicht bei jedem Öffnen neu)."""
        if self._icon is not None:
            try:
                self._icon.update_menu()
            except Exception:
                pass

    def stop(self):
        with self._lock:
            if self._icon is not None:
                try:
                    self._icon.stop()
                except Exception:
                    pass
                self._icon = None
