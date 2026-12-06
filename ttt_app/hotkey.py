# -*- coding: utf-8 -*-
"""Globale Taste zum Sprechen (Standard: F8).

Technik: Windows-Funktion RegisterHotKey. Windows meldet die Taste nur, wenn
GENAU die eingestellten Zusatztasten gedrückt sind:
  * eingestellt "F8"       -> Shift+F8 / Alt+F8 / Strg+F8 lösen NICHT aus
  * eingestellt "Shift+F8" -> das bloße F8 löst NICHT aus
Die App liest dabei keine anderen Tasten mit (kein Tastatur-Mitschnitt) und
schickt selbst keine Tastendrücke an WoW.

Hinweis: Eine so belegte Taste kommt in WoW nicht mehr an. Das ist gewollt –
so kann F8 in WoW nicht versehentlich noch etwas anderes auslösen.
"""
import sys
import threading
from .i18n import T

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT = 0x0001, 0x0002, 0x0004, 0x4000

# Reihenfolge, in der Zusatztasten angezeigt werden
MODIFIERS = [("Strg", MOD_CONTROL), ("Shift", MOD_SHIFT), ("Alt", MOD_ALT)]
MOD_ALIASES = {
    "strg": "Strg", "ctrl": "Strg", "control": "Strg",
    "shift": "Shift", "umschalt": "Shift",
    "alt": "Alt",
}

# Erlaubte Haupttasten: Name -> Windows-Tastencode (Virtual Key)
KEYS = {}
for _n in range(1, 25):
    KEYS["F%d" % _n] = 0x6F + _n                 # F1 = 0x70 … F24 = 0x87
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    KEYS[_c] = ord(_c)
for _d in "0123456789":
    KEYS[_d] = ord(_d)
    KEYS["Num" + _d] = 0x60 + int(_d)
KEYS.update({
    "Pause": 0x13, "Einfg": 0x2D, "Entf": 0x2E, "Pos1": 0x24, "Ende": 0x23,
    "BildAuf": 0x21, "BildAb": 0x22, "Num*": 0x6A, "Num+": 0x6B, "Num-": 0x6D,
    "Num/": 0x6F, "Rollen": 0x91,
})
VK_TO_NAME = {vk: name for name, vk in KEYS.items()}

# Tasten, die nur MIT Zusatztaste erlaubt sind (sonst wäre normales Tippen blockiert)
NEEDS_MODIFIER = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

# Kombinationen, die Windows/WoW selbst braucht – werden abgelehnt
FORBIDDEN = {
    "Strg+C", "Strg+V", "Strg+X", "Strg+A", "Strg+Z", "Strg+Y",
    "Alt+F4", "Strg+F4", "Strg+Alt+Entf",
}

# Zusatztasten-Codes (werden beim Aufnehmen einer neuen Taste ignoriert)
MODIFIER_VKS = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}


class HotkeyError(ValueError):
    pass


def parse(text):
    """'shift+f8' -> (MOD_SHIFT, 0x77, 'Shift+F8'). Wirft HotkeyError bei Unsinn."""
    if not text or not text.strip():
        raise HotkeyError(T("Keine Taste angegeben."))
    parts = [p.strip() for p in text.replace(" ", "").split("+")]
    # "Num+" enthält selbst ein Plus -> leeres Teilstück am Ende wieder zusammenfügen
    if len(parts) >= 2 and parts[-1] == "" and parts[-2].lower() == "num":
        parts = parts[:-2] + ["Num+"]
    if any(p == "" for p in parts):
        raise HotkeyError(T("Ungültige Schreibweise: %s") % text)
    mods = set()
    for p in parts[:-1]:
        name = MOD_ALIASES.get(p.lower())
        if not name:
            raise HotkeyError(T("Unbekannte Zusatztaste: %s") % p)
        if name in mods:
            raise HotkeyError(T("Zusatztaste doppelt: %s") % p)
        mods.add(name)
    key = _normalize_key(parts[-1])
    if key is None:
        raise HotkeyError(T("Diese Taste wird nicht unterstützt: %s") % parts[-1])
    return _build(mods, key)


def _normalize_key(raw):
    for name in KEYS:
        if name.lower() == raw.lower():
            return name
    return None


def _build(mods, key):
    if key in NEEDS_MODIFIER and not mods:
        raise HotkeyError(T("Buchstaben und Ziffern gehen nur mit Strg, Shift oder Alt."))
    flags = 0
    names = []
    for name, flag in MODIFIERS:
        if name in mods:
            flags |= flag
            names.append(name)
    label = "+".join(names + [key])
    if label in FORBIDDEN:
        raise HotkeyError(T("%s wird von Windows/WoW gebraucht und ist nicht erlaubt.") % label)
    return flags, KEYS[key], label


def from_capture(vk, shift, ctrl, alt):
    """Beim 'Taste drücken'-Dialog: Tastencode + gedrückte Zusatztasten -> Text.
    Gibt None zurück, solange nur eine Zusatztaste gedrückt ist."""
    if vk in MODIFIER_VKS:
        return None
    key = VK_TO_NAME.get(vk)
    if key is None:
        raise HotkeyError(T("Diese Taste wird nicht unterstützt."))
    mods = set()
    if ctrl:
        mods.add("Strg")
    if shift:
        mods.add("Shift")
    if alt:
        mods.add("Alt")
    return _build(mods, key)[2]


def modifier_state():
    """Welche Zusatztasten sind gerade gedrückt? (nur Windows, für den Aufnahme-Dialog)"""
    if sys.platform != "win32":
        return False, False, False
    import ctypes
    gks = ctypes.windll.user32.GetKeyState
    down = lambda vk: bool(gks(vk) & 0x8000)
    return down(0x10), down(0x11), down(0x12)


class GlobalHotkey:
    """Eigener Hintergrund-Thread mit Windows-Nachrichtenschleife."""

    WM_HOTKEY, WM_QUIT, WM_APP_REBIND = 0x0312, 0x0012, 0x8001
    HOTKEY_ID = 0x7174

    def __init__(self, on_press, on_status=None):
        self.on_press = on_press            # wird im Hotkey-Thread aufgerufen
        self.on_status = on_status or (lambda ok, msg: None)
        self._thread = None
        self._thread_id = None
        self._ready = threading.Event()
        self._wanted = None                 # (flags, vk, label)
        self._paused = False                # während "Neue Taste aufnehmen" aus
        self._lock = threading.Lock()

    def start(self, text):
        self._wanted = parse(text)
        if sys.platform != "win32":
            self.on_status(False, T("Globale Tasten gibt es nur unter Windows."))
            return
        self._thread = threading.Thread(target=self._run, name="ttt-hotkey", daemon=True)
        self._thread.start()
        self._ready.wait(3)

    def change(self, text):
        """Neue Taste setzen. Wirft HotkeyError bei ungültiger Eingabe."""
        wanted = parse(text)
        with self._lock:
            self._wanted = wanted
        if self._thread_id:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, self.WM_APP_REBIND, 0, 0)

    def pause(self, paused=True):
        """Taste vorübergehend freigeben (z. B. damit man sie neu aufnehmen kann)."""
        with self._lock:
            self._paused = paused
        if self._thread_id:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, self.WM_APP_REBIND, 0, 0)

    def is_down(self):
        """Ist die Haupttaste (z. B. F8) gerade gedrückt? Für "gedrückt halten".
        Fragt nur den Zustand DIESER einen Taste ab – kein Mitschneiden anderer Tasten."""
        if sys.platform != "win32" or not self._wanted:
            return False
        import ctypes
        return bool(ctypes.windll.user32.GetAsyncKeyState(self._wanted[1]) & 0x8000)

    def stop(self):
        if self._thread_id:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, self.WM_QUIT, 0, 0)

    def _register(self, user32):
        user32.UnregisterHotKey(None, self.HOTKEY_ID)
        with self._lock:
            flags, vk, label = self._wanted
            paused = self._paused
        if paused:
            return
        if user32.RegisterHotKey(None, self.HOTKEY_ID, flags | MOD_NOREPEAT, vk):
            self.on_status(True, label)
        else:
            self.on_status(False, T("%s ist schon von einem anderen Programm belegt. "
                                  "Bitte eine andere Taste wählen.") % label)

    def _run(self):  # pragma: no cover - nur unter Windows ausführbar
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        msg = wintypes.MSG()
        # Nachrichtenwarteschlange anlegen, bevor andere Threads etwas schicken
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._thread_id = kernel32.GetCurrentThreadId()
        self._register(user32)
        self._ready.set()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == self.WM_HOTKEY and msg.wParam == self.HOTKEY_ID:
                try:
                    self.on_press()
                except Exception as exc:  # Fehler nie den Thread beenden lassen
                    print("Hotkey-Fehler:", exc, file=sys.stderr)
            elif msg.message == self.WM_APP_REBIND:
                self._register(user32)
        user32.UnregisterHotKey(None, self.HOTKEY_ID)
