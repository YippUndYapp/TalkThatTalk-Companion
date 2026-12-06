# -*- coding: utf-8 -*-
"""Fenster der Sprach-App (tkinter, in Python eingebaut).

Aufbau:
  * Hauptfenster mit Reitern: Start · Spracherkennung · Vorlesen · Verlauf
  * Overlay: kleine Statuszeile oben auf dem Bildschirm, nimmt WoW nie den Fokus

Wichtig: Alles, was aus Hintergrund-Threads kommt (Taste, Aufnahme, Erkennung),
läuft über eine Warteschlange in den Fenster-Thread. tkinter darf nur aus dem
Fenster-Thread bedient werden.
"""
import os
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, ttk

from . import APP_AUTHOR, APP_MARKER, APP_NAME, APP_VERSION, PROTOCOL
from . import audio, clipboard, config, desktop, hotkey, models, tts, updates, vocab, watch, winutil
from .recognizer import Recognizer
from .i18n import T, key

try:
    from .ko_pronounce import romanize as _romanize
except Exception:  # Umschrift ist nur eine Anzeige-Hilfe
    _romanize = None
try:
    import sv_ttk  # "Sun Valley": Windows-11-Look für die Bedienelemente
except Exception:
    sv_ttk = None

# Addon gibt es nur über CurseForge – die App sucht es, installiert es aber nicht
ADDON_PAGE = "https://www.curseforge.com/wow/search?search=Talk%20that%20Talk"

KO_FONT = ("Malgun Gothic", 20, "bold")
UI_FONT = ("Segoe UI", 10)
PURPLE, CYAN, GREEN, RED, DARK = "#6B46C1", "#00D4FF", "#10B981", "#EF4444", "#1B1530"

# Farben für Hell / Dunkel: Hintergrund, Felder, Text, Hinweistext, Rahmen
THEMES = {
    False: {"bg": "SystemButtonFace" if sys.platform == "win32" else "#F0F0F0", "field": "white",
            "fg": "black", "hint": "#666666", "border": "#ADADAD"},
    True: {"bg": "#1C1C1C", "field": "#2B2B2B", "fg": "#E6E6EA", "hint": "#A0A0AA", "border": "#3A3A3A"},
}
THEME_CHOICES = [("system", T("Automatisch (wie Windows)")), ("light", T("Hell")), ("dark", T("Dunkel"))]
CLOSE_CHOICES = [("ask", T("Jedes Mal fragen")), ("tray", T("In den Infobereich minimieren")), ("quit", T("App beenden"))]


def romanize(word, vocabulary):
    rom = vocabulary.romanization(word)
    if rom and rom != "TODO: verify":
        return rom
    if _romanize:
        try:
            return _romanize(word) or ""
        except Exception:
            return ""
    return ""


def resource_path(name):
    """Pfad zu mitgelieferten Dateien (auch in der fertigen .exe)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(base, name)
    if not os.path.exists(path) and os.path.exists(os.path.join(base, "assets", name)):
        path = os.path.join(base, "assets", name)
    return path


def format_timing(t):
    """Zeiten für den Test-Modus lesbar machen."""
    parts = [T("Taste %s") % t.get("mode", "?"),
             T("gesprochen %.1f s") % t.get("speech", 0.0),
             T("Warten bis Aufnahme-Ende %.1f s") % t.get("wait", 0.0)]
    if "recognize" in t:
        parts.append(T("Erkennung %.1f s") % t["recognize"])
    if "overall" in t:
        parts.append(T("gesamt ab Tastendruck %.1f s") % t["overall"])
    return "  ·  ".join(parts)


# ===========================================================================
# Overlay (Statuszeile)
# ===========================================================================
class Overlay:
    def __init__(self, root, settings):
        self.settings = settings
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.0)
        self.win.configure(bg=DARK, highlightthickness=2, highlightbackground=PURPLE)
        self.main = tk.Label(self.win, text="", font=KO_FONT, fg="white", bg=DARK, padx=18, pady=4)
        self.main.pack()
        self.sub = tk.Label(self.win, text="", font=("Segoe UI", 11), fg=CYAN, bg=DARK, padx=18, pady=2)
        self.sub.pack()
        self.level = tk.Canvas(self.win, height=6, bg=DARK, highlightthickness=0)
        self.level.pack(fill="x", padx=18, pady=(0, 8))
        self.win.update_idletasks()
        self.hwnd = winutil.make_passive_overlay(self.win)
        winutil.hide(self.hwnd) if self.hwnd else self.win.withdraw()
        self.win.attributes("-alpha", 0.93)
        self._hide_job = None
        self._visible = False

    def show(self, main, sub="", color="white", hide_after=None):
        if not self.settings.get("overlay", True):
            return
        self.main.configure(text=main, fg=color)
        self.sub.configure(text=sub)
        self.level.delete("all")
        self.win.update_idletasks()
        w = max(360, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        y = 40 if self.settings.get("overlay_pos", "top") == "top" else sh - h - 120
        self.win.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, y))
        if not self._visible:
            if self.hwnd:
                winutil.show_no_activate(self.hwnd)
            else:
                self.win.deiconify()
            self._visible = True
        if self._hide_job:
            self.win.after_cancel(self._hide_job)
            self._hide_job = None
        if hide_after:
            self._hide_job = self.win.after(int(hide_after * 1000), self.hide)

    def set_level(self, level, speaking):
        if not self._visible:
            return
        self.level.delete("all")
        width = self.level.winfo_width() or 300
        frac = min(1.0, level / 0.15)
        self.level.create_rectangle(0, 0, int(width * frac), 6, fill=GREEN if speaking else CYAN, width=0)

    def hide(self):
        self._hide_job = None
        if self._visible:
            if self.hwnd:
                winutil.hide(self.hwnd)
            else:
                self.win.withdraw()
            self._visible = False


# ===========================================================================
# Hauptfenster
# ===========================================================================
class App:
    def __init__(self, start_hidden=False):
        self.settings = config.load()
        self.events = queue.Queue()
        self.recognizer = Recognizer()
        self.vocabulary = vocab.Vocabulary()
        self.state = "idle"                  # idle | loading | recording | recognizing
        self.recorder = None
        self.test_mode = False
        self.download_cancel = False
        self.history = []

        desktop.set_app_id()
        self.root = tk.Tk()
        self.root.title("%s %s" % (APP_NAME, APP_VERSION))
        self.root.geometry("640x600")
        self.root.minsize(420, 300)
        self.root.option_add("*Font", UI_FONT)
        try:
            self.root.iconbitmap(default=resource_path("icon.ico"))   # default: gilt auch für alle Dialoge
        except Exception:
            pass
        self.root.update_idletasks()
        desktop.set_window_icon(self.root, resource_path("icon.ico"))  # scharf in der Taskleiste
        self._dark = None
        self.tray = desktop.Tray(resource_path("icon.ico"), T("Talk that Talk – Sprach-App"),
                                 on_show=lambda: self.events.put(("tray_show",)),
                                 on_quit=lambda: self.events.put(("tray_quit",)),
                                 extra_items=self._tray_items)
        self._build_ui()
        self._apply_theme()
        self.overlay = Overlay(self.root, self.settings)

        self.watcher = watch.ClipboardWatcher(clipboard.sequence_number, clipboard.get_text)
        self.speaker = tts.Speaker(on_result=lambda ok, info: self.events.put(("tts", ok, info)))
        self.hotkey = hotkey.GlobalHotkey(
            on_press=lambda: self.events.put(("hotkey", time.time())),   # Zeitpunkt des Drückens merken
            on_status=lambda ok, msg: self.events.put(("hotkey_status", ok, msg)),
        )
        try:
            self.hotkey.start(self.settings["hotkey"])
        except hotkey.HotkeyError:
            self.settings["hotkey"] = "F8"
            self.hotkey.start("F8")

        self._show_event = desktop.create_show_event()   # zweiter Start holt dieses Fenster nach vorne
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        if desktop.autostart_enabled():
            desktop.set_autostart(True)      # Pfad auffrischen, falls die App verschoben wurde
        if start_hidden:
            self.root.after(0, self._hide_to_tray)
        self.root.after(3000, self._follow_system_theme)
        self.root.after(50, self._pump)
        self.root.after(400, self._poll_clipboard)
        self.root.after(200, self._startup)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self._tk_themed = []                 # klassische tk-Elemente, die _apply_theme umfärbt
        head = tk.Frame(self.root, bg=PURPLE)
        head.pack(fill="x")
        tk.Label(head, text="Talk that Talk", font=("Segoe UI", 16, "bold"), fg="white", bg=PURPLE,
                 padx=12, pady=6).pack(side="left")
        tk.Label(head, text=T("Sprach-App · Koreanisch"), font=("Segoe UI", 10), fg=CYAN, bg=PURPLE).pack(side="left")
        tk.Label(head, text=T("von ") + APP_AUTHOR, font=("Segoe UI", 9), fg="white", bg=PURPLE, padx=10).pack(side="right")
        # Verbindungs-Anzeige, auf jedem Reiter sichtbar
        self.lbl_link = tk.Label(head, text="● Addon: …", font=("Segoe UI", 10, "bold"), fg="white", bg=PURPLE, padx=6)
        self.lbl_link.pack(side="right")
        # Update-Hinweis (nur sichtbar, wenn es auf GitHub eine neuere Version gibt)
        self.update_bar = tk.Label(self.root, text="", font=("Segoe UI", 10, "bold"), fg=DARK, bg=CYAN,
                                   pady=4, cursor="hand2")
        self._head = head

        self._scroll_canvases = {}
        self.root.bind_all("<MouseWheel>", self._on_wheel)
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_start = self._scroll_tab(nb, T("Start"))
        self.tab_rec = self._scroll_tab(nb, T("Spracherkennung"))
        self.tab_tts = self._scroll_tab(nb, T("Vorlesen"))
        self.tab_hist = self._scroll_tab(nb, T("Verlauf"))
        self.tab_settings = self._scroll_tab(nb, T("Einstellungen"))
        self._build_start()
        self._build_rec()
        self._build_tts()
        self._build_hist()
        self._build_settings()

        self.status = tk.StringVar(value=T("Startet …"))
        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="w", padding=4).pack(fill="x", side="bottom")

    def _scroll_tab(self, nb, title):
        """Reiter mit senkrechtem Scrollbalken (für kleine Fenster). Gibt den Inhalts-Rahmen zurück."""
        outer = ttk.Frame(nb)
        nb.add(outer, text=title)
        canvas = tk.Canvas(outer, highlightthickness=0, borderwidth=0)
        self._tk_themed.append(canvas)
        bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas, padding=10)
        win = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        def fit(_=None):
            # Inhalt so breit wie das Fenster, mindestens so hoch wie es (damit "unten" unten bleibt)
            canvas.itemconfigure(win, width=canvas.winfo_width(),
                                 height=max(inner.winfo_reqheight(), canvas.winfo_height()))
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", fit)
        inner.bind("<Configure>", fit)

        self._scroll_canvases[str(canvas)] = (canvas, inner)
        return inner

    def _on_wheel(self, event):
        """Mausrad: den Reiter scrollen, über dem die Maus gerade steht (Listen scrollen selbst)."""
        w = event.widget
        if isinstance(w, tk.Listbox) or not hasattr(w, "winfo_parent"):
            return
        name = str(w)
        while name:
            hit = self._scroll_canvases.get(name)
            if hit:
                canvas, inner = hit
                if inner.winfo_reqheight() > canvas.winfo_height():
                    canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
                return
            name = name.rsplit(".", 1)[0]

    def _build_start(self):
        f = self.tab_start
        self.var_state = tk.StringVar(value="—")
        self.var_model_state = tk.StringVar(value="—")
        self.var_key = tk.StringVar(value=key(self.settings["hotkey"]))
        self.var_vocab = tk.StringVar(value="—")
        self.var_link = tk.StringVar(value="—")
        self.var_progress = tk.DoubleVar(value=0.0)
        self.var_dl = tk.StringVar(value="")
        self.var_voice = tk.StringVar(value=T("wird gesucht …"))

        box = ttk.LabelFrame(f, text=T("So geht's"), padding=8)
        box.pack(fill="x")
        steps = (T("1.  In WoW erscheint das Lern-Fenster (Eingabefeld ist schon aktiv).\n"
                 "2.  Taste drücken (siehe unten) und das koreanische Wort sprechen.\n"
                 "3.  Die App hört von selbst auf, sobald du still bist.\n"
                 "4.  In WoW: Strg+V drücken, dann Enter.  Fertig!"))
        ttk.Label(box, text=steps, justify="left").pack(anchor="w")

        grid = ttk.LabelFrame(f, text=T("Status"), padding=8)
        grid.pack(fill="x", pady=8)
        rows = [(T("Verbindung zum Addon:"), self.var_link), (T("Taste zum Sprechen:"), self.var_key), (T("Spracherkennung:"), self.var_model_state),
                (T("Wortliste aus dem Addon:"), self.var_vocab), (T("Gerade:"), self.var_state)]
        for i, (label, var) in enumerate(rows):
            ttk.Label(grid, text=label).grid(row=i, column=0, sticky="w", pady=2)
            ttk.Label(grid, textvariable=var, font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="w", padx=8)

        self.progress = ttk.Progressbar(f, mode="determinate", maximum=100, variable=self.var_progress)
        self.progress.pack(fill="x", pady=(4, 0))
        self.btn_cancel_dl = ttk.Button(f, text=T("Download abbrechen"), command=self._cancel_download)

        self.big_result = tk.Label(f, text="", font=KO_FONT, fg=PURPLE)
        self._tk_themed.append(self.big_result)
        self.big_result.pack(pady=(12, 0))
        self.small_result = ttk.Label(f, text="", style="Hint.TLabel", wraplength=590, justify="center")
        self.small_result.pack()

        safe = (T("Sicherheit: Die App liest keinen WoW-Speicher (nur die Dateien des Addons: Wortliste und "
                "Speicherstand), drückt keine Tasten und klickt nicht in WoW, "
                "wechselt nie ins WoW-Fenster und spricht mit dem Addon nur über die Zwischenablage."))
        ttk.Label(f, text=safe, wraplength=580, style="Hint.TLabel", justify="left").pack(side="bottom", anchor="w")

    def _build_rec(self):
        f = self.tab_rec
        # Taste
        kb = ttk.LabelFrame(f, text=T("Taste zum Sprechen"), padding=8)
        kb.pack(fill="x")
        ttk.Label(kb, textvariable=self.var_key, font=("Segoe UI", 12, "bold"), width=14).pack(side="left")
        ttk.Button(kb, text=T("Ändern …"), command=self._capture_key).pack(side="left", padx=6)
        ttk.Button(kb, text=T("Zurück auf F8"), command=lambda: self._set_hotkey("F8")).pack(side="left")
        ttk.Label(f, text=T("Erlaubt: F1–F24 (auch mit Shift / Alt / Strg), Buchstaben nur mit Zusatztaste. "
                          "Ist z. B. Shift+F8 eingestellt, löst das bloße F8 nicht aus – und umgekehrt."),
                  wraplength=580, style="Hint.TLabel").pack(anchor="w", pady=(2, 8))

        # Modell
        mb = ttk.LabelFrame(f, text=T("Erkennungs-Modell"), padding=8)
        mb.pack(fill="x")
        self.var_model = tk.StringVar()
        labels = [c[1] for c in models.CATALOG]
        self.cmb_model = ttk.Combobox(mb, values=labels, state="readonly", width=32)
        self.cmb_model.current(max(0, models.NAMES.index(self.settings["model"])) if self.settings["model"] in models.NAMES else 0)
        self.cmb_model.pack(side="left")
        self.cmb_model.bind("<<ComboboxSelected>>", lambda e: self._show_model_hint())
        ttk.Button(mb, text=T("Wechseln"), command=self._switch_model).pack(side="left", padx=6)
        self.lbl_model_hint = ttk.Label(f, text="", wraplength=580, style="Hint.TLabel")
        self.lbl_model_hint.pack(anchor="w", pady=(2, 8))
        self._show_model_hint()

        # Test-Modus
        tb = ttk.LabelFrame(f, text=T("Test-Modus"), padding=8)
        tb.pack(fill="x")
        self.var_test = tk.BooleanVar(value=False)
        ttk.Checkbutton(tb, text=T("Test-Modus an (nichts in die Zwischenablage – zeigt Rohtext und Dauer)"),
                        variable=self.var_test, command=lambda: setattr(self, "test_mode", self.var_test.get())).pack(anchor="w")
        self.var_fast = tk.BooleanVar(value=self.settings["fast_mode"])
        ttk.Checkbutton(tb, text=T("Schnell-Modus: Whisper rechnet nur so lange, wie gesprochen wurde (empfohlen)"),
                        variable=self.var_fast,
                        command=lambda: self._set("fast_mode", self.var_fast.get())).pack(anchor="w")
        ttk.Button(tb, text=T("🎙  Testaufnahme starten"), command=self._on_hotkey).pack(anchor="w", pady=(6, 0))
        ttk.Label(tb, text=T("Tipp: Taste kurz drücken = Ende nach kurzer Pause.  "
                           "Taste gedrückt halten = Ende beim Loslassen (am schnellsten)."),
                  style="Hint.TLabel", wraplength=560).pack(anchor="w", pady=(4, 0))

        # Mikrofon
        mic = ttk.LabelFrame(f, text=T("Mikrofon"), padding=8)
        mic.pack(fill="x", pady=8)
        self.devices = [(None, T("Windows-Standard"))] + audio.list_input_devices()
        self.cmb_mic = ttk.Combobox(mic, values=[d[1] for d in self.devices], state="readonly", width=50)
        cur = next((i for i, d in enumerate(self.devices) if d[0] == self.settings["mic_device"]), 0)
        self.cmb_mic.current(cur)
        self.cmb_mic.bind("<<ComboboxSelected>>", self._mic_changed)
        self.cmb_mic.grid(row=0, column=0, columnspan=3, sticky="w")
        self._scale(mic, 1, T("Stille bis Aufnahme-Ende (s)"), "silence_end", 0.3, 2.0)
        self._scale(mic, 2, T("Empfindlichkeit (niedriger = empfindlicher)"), "sensitivity", 1.5, 8.0)
        self.var_beeps = tk.BooleanVar(value=self.settings["beeps"])
        ttk.Checkbutton(mic, text=T("Signaltöne bei Start/Ende"), variable=self.var_beeps,
                        command=lambda: self._set("beeps", self.var_beeps.get())).grid(row=3, column=0, sticky="w")
        self.var_overlay = tk.BooleanVar(value=self.settings["overlay"])
        ttk.Checkbutton(mic, text=T("Statusanzeige über dem Spiel (nur Fenster-Vollbild)"), variable=self.var_overlay,
                        command=lambda: self._set("overlay", self.var_overlay.get())).grid(row=4, column=0, columnspan=3, sticky="w")

        # Wortliste
        vb = ttk.LabelFrame(f, text=T("Wortliste (Erkennungs-Hilfe)"), padding=8)
        vb.pack(fill="x")
        self.var_vocab_help = tk.BooleanVar(value=self.settings["vocab_help"])
        ttk.Checkbutton(vb, text=T("Fast-Treffer auf Item-Wörter einrasten (max. 1 Laut daneben)"),
                        variable=self.var_vocab_help,
                        command=lambda: self._set("vocab_help", self.var_vocab_help.get())).pack(anchor="w")
        row = ttk.Frame(vb)
        row.pack(fill="x", pady=(4, 0))
        ttk.Button(row, text=T("Addon-Ordner wählen …"), command=self._choose_addon_dir).pack(side="left")
        ttk.Button(row, text=T("Automatisch suchen"), command=self._auto_addon_dir).pack(side="left", padx=6)

    def _scale(self, parent, row, label, key, lo, hi):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w")
        var = tk.DoubleVar(value=self.settings[key])
        val = ttk.Label(parent, text="%.1f" % var.get(), width=4)

        def changed(_=None):
            v = round(var.get(), 1)
            val.configure(text="%.1f" % v)
            self._set(key, v)

        ttk.Scale(parent, from_=lo, to=hi, variable=var, command=changed, length=180).grid(row=row, column=1, sticky="w")
        val.grid(row=row, column=2, sticky="w")

    def _build_tts(self):
        f = self.tab_tts
        ttk.Label(f, text=T("Markierst du in WoW ein koreanisches Wort und drückst Strg+C, liest die App es vor.\n"
                          "Das klappt nach \"Zeit abgelaufen\" im Lern-Fenster und im Lexikon über \"Anhören\"."),
                  justify="left").pack(anchor="w")
        self.var_tts = tk.BooleanVar(value=self.settings["tts_enabled"])
        ttk.Checkbutton(f, text=T("Vorlesen aktiv"), variable=self.var_tts,
                        command=lambda: self._set("tts_enabled", self.var_tts.get())).pack(anchor="w", pady=6)
        vb = ttk.LabelFrame(f, text=T("Stimme"), padding=8)
        vb.pack(fill="x")
        self.cmb_voice = ttk.Combobox(vb, values=[T("(wird gesucht …)")], state="readonly", width=50)
        self.cmb_voice.current(0)
        self.cmb_voice.bind("<<ComboboxSelected>>", self._voice_changed)
        self.cmb_voice.grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(vb, text=T("Tempo")).grid(row=1, column=0, sticky="w", pady=4)
        self.var_rate = tk.IntVar(value=self.settings["tts_rate"])
        ttk.Scale(vb, from_=-5, to=5, variable=self.var_rate, length=180,
                  command=lambda _=None: self._set("tts_rate", int(round(self.var_rate.get())))).grid(row=1, column=1, sticky="w")
        ttk.Button(vb, text=T("🔊 Stimme testen"), command=lambda: self._speak("체력 물약")).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Button(vb, text=T("Stimmen neu suchen"), command=self._load_voices).grid(row=2, column=1, sticky="w")
        self.lbl_tts = ttk.Label(f, text="", wraplength=580, style="Hint.TLabel", justify="left")
        self.lbl_tts.pack(anchor="w", pady=8)
        ttk.Button(f, text=T("Anleitung: Stimme Heami installieren"), command=self._open_heami_guide).pack(anchor="w")

    def _build_hist(self):
        f = self.tab_hist
        ttk.Label(f, text=T("Die letzten erkannten Wörter (nur in dieser Sitzung, wird nicht gespeichert):")).pack(anchor="w")
        self.lst = tk.Listbox(f, font=("Malgun Gothic", 12), height=16)
        self._tk_themed.append(self.lst)
        self.lst.pack(fill="both", expand=True, pady=6)
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Button(row, text=T("Ausgewähltes erneut kopieren"), command=self._recopy).pack(side="left")
        ttk.Button(row, text=T("🔊 Ausgewähltes anhören"), command=self._speak_selected).pack(side="left", padx=6)

    # ------------------------------------------------------------ helpers
    def _set(self, key, value):
        self.settings[key] = value
        config.save(self.settings)
        self.tray.refresh()

    def _tray_items(self, ps):
        """Rechtsklick-Menü im Infobereich. Läuft im Tray-Thread -> Änderungen über die Ereignis-Schlange."""
        s = self.settings

        def put(key, value):
            return lambda: self.events.put(("tray_set", key, value))

        def radio(key, choices):
            return ps.Menu(*[ps.MenuItem(text, put(key, value), radio=True,
                                         checked=lambda _i, v=value: s[key] == v) for value, text in choices])
        return [
            ps.Menu.SEPARATOR,
            ps.MenuItem(T("Vorlesen aktiv"), lambda: self.events.put(("tray_set", "tts_enabled", not s["tts_enabled"])),
                        checked=lambda _i: s["tts_enabled"]),
            ps.MenuItem(T("Darstellung"), radio("theme", THEME_CHOICES)),
            ps.MenuItem(T("Klick auf X (Fenster schließen)"), radio("close_action", CLOSE_CHOICES)),
            ps.MenuItem(T("Mit Windows starten"), lambda: self.events.put(("tray_set", "autostart", not desktop.autostart_enabled())),
                        checked=lambda _i: desktop.autostart_enabled(), enabled=desktop.IS_WINDOWS),
            ps.Menu.SEPARATOR,
        ]

    def _ev_tray_set(self, key, value):
        """Wie ein Klick im Reiter Einstellungen (Anzeige dort bleibt synchron)."""
        var = {"theme": self.var_theme, "close_action": self.var_close,
               "tts_enabled": self.var_tts, "autostart": self.var_autostart}[key]
        var.set(value)
        {"theme": self._theme_changed, "autostart": self._autostart_changed}.get(key, lambda: self._set(key, value))()

    def _show_model_hint(self):
        name = models.NAMES[self.cmb_model.current()]
        _, _, size, hint = models.info(name)
        state = T("heruntergeladen") if models.is_downloaded(name, config.models_dir()) else T("noch nicht heruntergeladen")
        self.lbl_model_hint.configure(text=T("%s  (ca. %d MB, %s)") % (hint, size, state))

    def _set_state(self, text):
        self.var_state.set(text)
        self.status.set(text)

    # ------------------------------------------------------------ startup
    def _startup(self):
        self._load_vocab_initial()
        self._update_link(repeat=True)
        self._load_voices()
        self._prepare_model(self.settings["model"])
        threading.Thread(target=self._update_worker, daemon=True).start()
        if not self.settings["setup_done"]:
            self._open_wizard()

    # ------------------------------------------------------------ Update-Hinweis
    def _update_worker(self):
        try:
            found = updates.latest_release()
        except Exception:
            return                                   # kein Internet / GitHub nicht erreichbar -> still
        if found and updates.is_newer(found[0], APP_VERSION):
            self.events.put(("update", found[0], found[1]))

    def _ev_update(self, tag, url):
        self.update_bar.configure(text=T("↑  Neue Version %s verfügbar – hier klicken zum Herunterladen") % tag)
        self.update_bar.bind("<Button-1>", lambda e: webbrowser.open(url))
        self.update_bar.pack(fill="x", after=self._head)

    # ------------------------------------------------------------ Einrichtungs-Assistent
    def _open_wizard(self):
        """Führt beim ersten Start durch: Addon finden, Spracherkennung laden, Stimme prüfen."""
        if getattr(self, "_wizard", None) and self._wizard.winfo_exists():
            self._wizard.lift()
            return
        if self.root.state() == "withdrawn":
            self._ev_tray_show()
        dlg = self._wizard = tk.Toplevel(self.root)
        dlg.title(T("Einrichtung – Talk that Talk"))
        dlg.transient(self.root)
        dlg.geometry("560x400")
        dlg.minsize(480, 360)
        outer = ttk.Frame(dlg)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text=T("Talk that Talk – Einrichtung"), font=("Segoe UI", 14, "bold"), fg="white",
                 bg=PURPLE, anchor="w", padx=16, pady=10).pack(fill="x")
        body = ttk.Frame(outer, padding=(20, 14))
        body.pack(fill="both", expand=True)
        nav = ttk.Frame(outer, padding=(20, 0, 20, 16))
        nav.pack(fill="x", side="bottom")

        def title(page, text, sub):
            ttk.Label(page, text=text, font=("Segoe UI", 13, "bold")).pack(anchor="w")
            ttk.Label(page, text=sub, wraplength=500, justify="left", style="Hint.TLabel").pack(anchor="w", pady=(4, 12))

        def buttons(page, *items):
            row = ttk.Frame(page)
            row.pack(anchor="w", pady=(10, 0))
            for text, cmd in items:
                ttk.Button(row, text=text, command=cmd).pack(side="left", padx=(0, 6))

        def value(page, var):
            ttk.Label(page, textvariable=var, font=("Segoe UI", 10, "bold"), wraplength=500,
                      justify="left").pack(anchor="w", pady=2)

        pages = [ttk.Frame(body) for _ in range(5)]
        p = pages[0]
        title(p, T("Willkommen!"), T("Die Sprach-App hört dir zu, wenn du im Addon ein koreanisches Item-Wort "
                                  "aussprichst, und liest Wörter vor. In drei kurzen Schritten ist alles bereit – "
                                  "die App erledigt das meiste selbst."))
        ttk.Label(p, text=T("1.  Addon finden\n2.  Spracherkennung herunterladen (einmalig)\n3.  Koreanische Stimme prüfen"),
                  justify="left").pack(anchor="w")

        p = pages[1]
        title(p, T("Schritt 1 von 3 · Addon finden"),
              T("Das Addon „Talk that Talk“ installierst du wie gewohnt über CurseForge. "
              "Die App sucht es in deinem WoW-Ordner und liest nur seine Wortliste."))
        value(p, self.var_link)
        value(p, self.var_vocab)
        buttons(p, (T("Automatisch suchen"), self._auto_addon_dir), (T("Ordner wählen …"), self._choose_addon_dir),
                (T("Addon bei CurseForge"), lambda: webbrowser.open(ADDON_PAGE)))

        p = pages[2]
        size = models.info(self.settings["model"])[2]
        title(p, T("Schritt 2 von 3 · Spracherkennung"),
              T("Einmalig werden ca. %d MB heruntergeladen. Danach läuft die Erkennung komplett auf deinem PC – "
              "ohne Internet. Du kannst schon weiterklicken, der Download läuft im Hintergrund weiter.") % size)
        value(p, self.var_model_state)
        ttk.Progressbar(p, mode="determinate", maximum=100, variable=self.var_progress).pack(fill="x", pady=6)
        ttk.Label(p, textvariable=self.var_dl, style="Hint.TLabel").pack(anchor="w")
        buttons(p, (T("Download abbrechen"), self._cancel_download),
                (T("Erneut versuchen"), lambda: self._prepare_model(self.settings["model"])))

        p = pages[3]
        title(p, T("Schritt 3 von 3 · Koreanische Stimme"),
              T("Zum Vorlesen braucht Windows die koreanische Stimme „Heami“. Fehlt sie: Spracheinstellungen öffnen → "
              "„Sprache hinzufügen“ → Koreanisch (mit „Sprachausgabe“). Danach hier „Erneut prüfen“. "
              "Dieser Schritt ist freiwillig – die Spracherkennung funktioniert auch ohne."))
        value(p, self.var_voice)
        buttons(p, (T("Windows-Spracheinstellungen"), lambda: webbrowser.open("ms-settings:speech")),
                (T("Erneut prüfen"), self._load_voices), (T("🔊 Testen"), lambda: self._speak("체력 물약")))

        p = pages[4]
        title(p, T("Fertig!"), T("So geht's im Spiel: Im Lern-Fenster %s drücken, das Wort sprechen, dann Strg+V und "
                              "Enter. Die Taste kannst du im Reiter „Spracherkennung“ ändern.") % key(self.settings["hotkey"]))
        ttk.Checkbutton(p, text=T("Beim Hochfahren automatisch starten (im Infobereich)"),
                        variable=self.var_autostart, command=self._autostart_changed).pack(anchor="w")
        ttk.Label(p, text=T("Diesen Assistenten findest du jederzeit wieder im Reiter „Einstellungen“."),
                  style="Hint.TLabel").pack(anchor="w", pady=(12, 0))

        btn_back = ttk.Button(nav, text=T("Zurück"))
        btn_next = ttk.Button(nav, text=T("Weiter"), style="Accent.TButton" if sv_ttk else "TButton")
        btn_next.pack(side="right")
        btn_back.pack(side="right", padx=6)
        step = ttk.Label(nav, text="", style="Hint.TLabel")
        step.pack(side="left")
        current = {"i": 0}

        def finish():
            self._set("setup_done", True)
            dlg.destroy()

        def show(i):
            pages[current["i"]].pack_forget()
            current["i"] = i
            pages[i].pack(fill="both", expand=True)
            step.configure(text="%d / %d" % (i + 1, len(pages)))
            btn_back.configure(state="normal" if i else "disabled")
            last = i == len(pages) - 1
            btn_next.configure(text=T("Los geht's") if last else T("Weiter"),
                               command=finish if last else lambda: show(i + 1))

        btn_back.configure(command=lambda: show(max(0, current["i"] - 1)))
        dlg.protocol("WM_DELETE_WINDOW", finish)        # Schließen = später über "Einstellungen" erneut
        dlg.configure(bg=THEMES[bool(self._dark)]["bg"])
        desktop.set_dark_title_bar(dlg, bool(self._dark))
        show(0)

    def _load_vocab_initial(self):
        d = self.settings.get("addon_dir") or ""
        if not d or not os.path.isfile(os.path.join(d, "items_database.lua")):
            found = vocab.guess_addon_dirs()
            d = found[0] if found else ""
        if d:
            self._load_vocab(d, quiet=True)
        else:
            self.var_vocab.set(T("nicht gefunden – im Reiter Spracherkennung wählen"))

    def _update_link(self, repeat=False):
        """Zeigt, ob das Addon gefunden wurde und wann es zuletzt eine App-Eingabe empfangen hat."""
        d = self.settings.get("addon_dir") or ""
        version, last, protocol = vocab.addon_link(d) if d else (None, None, None)
        if version and protocol != PROTOCOL:
            # Addon und App sprechen eine andere "Sprache" -> wer zu alt ist, muss aktualisieren
            short, color = T("● Update nötig"), "#FCA5A5"
            self.var_link.set((T("⚠ Addon v%s ist zu alt für diese App – bitte das Addon über CurseForge aktualisieren.")
                               if protocol < PROTOCOL else
                               T("⚠ Diese App ist zu alt für Addon v%s – bitte die neue App von GitHub installieren."))
                              % version)
        elif not version:
            short, color = T("● Addon nicht gefunden"), "#FCA5A5"
            self.var_link.set(T("nicht gefunden – im Reiter Spracherkennung den Addon-Ordner wählen"))
        elif not last:
            short, color = T("● Addon gefunden"), "#FDE68A"
            self.var_link.set(T("Addon v%s gefunden und passt zur App – noch keine Eingabe angekommen") % version)
        else:
            short, color = T("● Addon verbunden"), "#6EE7B7"
            self.var_link.set(T("✓ verbunden – Addon v%s passt zur App, letzte Eingabe kam vor %s an (Stand: letztes /reload)")
                              % (version, vocab.format_ago(time.time() - last)))
        self.lbl_link.configure(text=short, fg=color)
        if repeat:
            self.root.after(15000, self._update_link, True)

    def _load_vocab(self, d, quiet=False):
        try:
            n = self.vocabulary.load_dir(d)
            self._set("addon_dir", d)
            self.var_vocab.set(T("%d Wörter geladen") % n)
            self._update_link()
        except Exception as exc:
            self.var_vocab.set(T("Fehler beim Laden"))
            if not quiet:
                self.status.set(T("Wortliste nicht lesbar: %s") % exc)

    def _choose_addon_dir(self):
        d = filedialog.askdirectory(title=T("Ordner 'TalkThatTalk' im WoW-AddOns-Ordner wählen"))
        if d:
            if not os.path.isfile(os.path.join(d, "items_database.lua")):
                self.status.set(T("In diesem Ordner fehlt items_database.lua – bitte den Ordner 'TalkThatTalk' wählen."))
                return
            self._load_vocab(d)

    def _auto_addon_dir(self):
        found = vocab.guess_addon_dirs()
        if found:
            self._load_vocab(found[0])
        else:
            self.status.set(T("Nicht gefunden. Bitte über 'Addon-Ordner wählen …' auswählen."))

    # ------------------------------------------------------------ model
    def _prepare_model(self, name):
        if self.state in ("recording", "recognizing", "loading"):
            return
        self.state = "loading"
        self.download_cancel = False
        threading.Thread(target=self._model_worker, args=(name,), daemon=True).start()

    def _model_worker(self, name):
        put = self.events.put
        try:
            mdir = config.models_dir()
            if not models.is_downloaded(name, mdir):
                put(("model_state", T("wird heruntergeladen (einmalig) …"), True))
                last = [0.0]

                def progress(done, total):
                    if time.time() - last[0] > 0.2:
                        last[0] = time.time()
                        put(("progress", done, total))

                models.download(name, mdir, progress, lambda: self.download_cancel)
            put(("model_state", T("wird geladen …"), False))
            self.recognizer.load(name, models.path_for(name, mdir), self.settings.get("threads", 0))
            put(("model_state", T("wird aufgewärmt …"), False))
            self.recognizer.warm_up(self.settings["fast_mode"])
            put(("model_ready", name))
        except InterruptedError:
            put(("model_fail", T("Download abgebrochen")))
        except Exception as exc:
            put(("model_fail", str(exc)))

    def _switch_model(self):
        name = models.NAMES[self.cmb_model.current()]
        if name == self.recognizer.model_name:
            self.status.set(T("Dieses Modell ist schon aktiv."))
            return
        self._set("model", name)
        self._prepare_model(name)

    def _cancel_download(self):
        self.download_cancel = True

    # ------------------------------------------------------------ hotkey
    def _set_hotkey(self, text):
        try:
            label = hotkey.parse(text)[2]
            self.hotkey.change(label)
            self._set("hotkey", label)
            self.var_key.set(key(label))
        except hotkey.HotkeyError as exc:
            self.status.set(str(exc))

    def _capture_key(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(T("Neue Taste"))
        dlg.transient(self.root)
        dlg.geometry("380x150")
        dlg.resizable(False, False)
        msg = tk.StringVar(value=T("Drücke jetzt die gewünschte Taste\n(z. B. F8, Shift+F8, Alt+F8, Strg+F8)"))
        ttk.Label(dlg, textvariable=msg, justify="center", padding=14).pack()
        chosen = {"label": None}
        btns = ttk.Frame(dlg)
        btns.pack()
        ok = ttk.Button(btns, text=T("Übernehmen"), state="disabled")
        ok.pack(side="left", padx=4)
        self.hotkey.pause(True)                  # alte Taste freigeben, damit man sie wieder wählen kann

        def close(apply):
            self.hotkey.pause(False)
            if apply and chosen["label"]:
                self._set_hotkey(chosen["label"])
            dlg.destroy()

        def on_key(event):
            if sys.platform == "win32":
                shift, ctrl, alt = hotkey.modifier_state()
                vk = event.keycode
            else:  # nur zum Ausprobieren außerhalb von Windows
                shift, ctrl, alt = bool(event.state & 1), bool(event.state & 4), bool(event.state & 8)
                vk = hotkey.KEYS.get(event.keysym.upper() if len(event.keysym) == 1 else event.keysym, 0)
            try:
                label = hotkey.from_capture(vk, shift, ctrl, alt)
            except hotkey.HotkeyError as exc:
                msg.set(str(exc))
                ok.configure(state="disabled")
                return "break"
            if label:
                chosen["label"] = label
                msg.set(T("Gewählt:  %s\n\nÜbernehmen?") % label)
                ok.configure(state="normal")
            return "break"

        ok.configure(command=lambda: close(True))
        ttk.Button(btns, text=T("Abbrechen"), command=lambda: close(False)).pack(side="left", padx=4)
        dlg.protocol("WM_DELETE_WINDOW", lambda: close(False))
        dlg.bind("<KeyPress>", on_key)
        dlg.focus_force()
        try:
            dlg.wait_visibility()
            dlg.grab_set()
        except tk.TclError:
            pass

    def _on_hotkey(self, pressed_at=None, from_key=False):
        if self.state == "recording" and self.recorder:
            self.recorder.stop()             # zweiter Druck = sofort beenden
            return
        if self.state == "recognizing":
            return
        if self.state == "loading" or not self.recognizer.ready:
            self.overlay.show("⏳", T("Spracherkennung ist noch nicht bereit …"), CYAN, hide_after=2.5)
            return
        self.state = "recording"
        pressed_at = pressed_at or time.time()
        # Recorder schon hier anlegen: Ein schneller zweiter Druck (noch während des
        # Start-Pieptons) findet ihn so sicher und stoppt – statt eine zweite Aufnahme zu starten.
        # "Gedrückt halten" nur bei echter Taste (nicht beim Test-Knopf im Fenster)
        self.recorder = audio.Recorder(self.settings,
                                       on_level=lambda lv, sp: self.events.put(("level", lv, sp)),
                                       key_down=self.hotkey.is_down if from_key else None,
                                       pressed_at=pressed_at)
        threading.Thread(target=self._listen_worker, args=(self.recorder, pressed_at),
                         daemon=True).start()

    # ------------------------------------------------------------ listen
    def _listen_worker(self, rec, pressed_at):
        put = self.events.put
        try:
            put(("listening",))
            if self.settings["beeps"]:
                audio.play_wav_bytes(audio.BEEPS["start"], wait=True)
            result, data = rec.record()
            self.recorder = None
            if self.settings["beeps"]:
                audio.play_wav_bytes(audio.BEEPS["stop"])
            timing = rec.detector.stats()
            timing["mode"] = T("gehalten") if rec.mode == "halten" else T("kurz gedrückt")
            timing["pressed_at"] = pressed_at
            if result != "ok" or data.size == 0:
                put(("nothing", T("Nichts gehört"), "", timing))
                return
            put(("recognizing",))
            text, raw, secs = self.recognizer.transcribe(audio.prepare_for_whisper(data),
                                                         self.settings["fast_mode"])
            timing["recognize"] = secs
            timing["overall"] = time.time() - pressed_at
            if not text or vocab.is_hallucination(text):
                put(("nothing", T("Nicht verstanden"), raw, timing))
                return
            snapped = False
            if self.settings["vocab_help"]:
                text, snapped = self.vocabulary.snap(text)
            put(("result", text, raw, timing, snapped))
        except Exception as exc:
            self.recorder = None
            put(("error", str(exc)))

    # ------------------------------------------------------------ event pump
    def _pump(self):
        try:
            while True:
                ev = self.events.get_nowait()
                handler = getattr(self, "_ev_" + ev[0], None)
                if handler:
                    try:
                        handler(*ev[1:])
                    except Exception as exc:
                        self.status.set(T("Fehler: %s") % exc)
        except queue.Empty:
            pass
        if desktop.show_requested(self._show_event):
            self._ev_tray_show()
        self.root.after(30, self._pump)

    def _ev_hotkey(self, pressed_at=None):
        self._on_hotkey(pressed_at, from_key=True)

    def _ev_hotkey_status(self, ok, msg):
        if ok:
            self.var_key.set(key(msg))
            self.status.set(T("Taste %s ist bereit.") % key(msg))
        else:
            self.var_key.set(T("— nicht aktiv —"))
            self.status.set(msg)

    def _ev_model_state(self, text, downloading):
        self.var_model_state.set(text)
        self._set_state(T("Modell ") + text)
        if downloading:
            self.var_progress.set(0)
            self.btn_cancel_dl.pack(pady=4)

    def _ev_progress(self, done, total):
        if total:
            self.var_progress.set(100.0 * done / total)
            self.var_dl.set(T("%d von %d MB") % (done // 1048576, total // 1048576))
            self.status.set(T("Download: ") + self.var_dl.get())

    def _ev_model_ready(self, name):
        self.state = "idle"
        self.var_progress.set(100)
        self.var_dl.set("")
        self.btn_cancel_dl.pack_forget()
        self.var_model_state.set(T("bereit (%s)") % name)
        self._set_state(T("Bereit – drücke %s und sprich.") % key(self.settings["hotkey"]))
        self._show_model_hint()

    def _ev_model_fail(self, msg):
        self.state = "idle"
        self.btn_cancel_dl.pack_forget()
        self.var_model_state.set(T("nicht bereit – %s (Internet prüfen, dann „Erneut versuchen“)") % msg)
        self._set_state(T("Modell-Fehler: %s  (Internet prüfen und erneut 'Wechseln' drücken)") % msg)

    def _ev_listening(self):
        self._set_state(T("Hört zu …"))
        self.overlay.show(T("🎙  Sprich jetzt …"), T("Aufnahme endet automatisch"), "white")

    def _ev_level(self, level, speaking):
        self.overlay.set_level(level, speaking)

    def _ev_recognizing(self):
        self.state = "recognizing"
        self._set_state(T("Erkenne …"))
        self.overlay.show("…", T("Erkenne Sprache"), CYAN)

    def _ev_nothing(self, why, raw="", timing=None):
        self.state = "idle"
        extra = (T("  (Rohtext: %s)") % raw) if raw and self.test_mode else ""
        if self.test_mode and timing:
            self.small_result.configure(text=T("TEST – ") + format_timing(timing))
        self._set_state(T("%s%s – nochmal %s drücken.") % (why, extra, key(self.settings["hotkey"])))
        self.overlay.show("✖  " + why, T("Nochmal %s drücken") % key(self.settings["hotkey"]), RED, hide_after=2.5)
        if self.settings["beeps"]:
            audio.play_wav_bytes(audio.BEEPS["error"])

    def _ev_result(self, text, raw, timing, snapped):
        self.state = "idle"
        secs = timing.get("overall", timing.get("recognize", 0.0))
        rom = romanize(text, self.vocabulary)
        self.big_result.configure(text=text)
        info = "%s  ·  %.1f s" % (rom, secs) if rom else "%.1f s" % secs
        if snapped:
            info += T("  ·  eingerastet (gehört: %s)") % (raw or "?")
        if self.test_mode:
            self.small_result.configure(text=T("TEST – nicht kopiert.  Rohtext: %s  ·  %s\n%s")
                                        % (raw, info, format_timing(timing)))
            self.overlay.show(text, T("Test · Warten %.1f s · Erkennung %.1f s")
                              % (timing.get("wait", 0), timing.get("recognize", 0)), CYAN, hide_after=4)
            self._set_state(T("Test: '%s' – %s") % (text, format_timing(timing)))
        else:
            if clipboard.set_text(text + APP_MARKER):
                self.watcher.mark_own()
                self.small_result.configure(text=info)
                self.overlay.show(text, T("%s   →   Strg+V, dann Enter") % rom if rom else T("Strg+V, dann Enter"),
                                  GREEN, hide_after=6)
                self._set_state(T("'%s' liegt in der Zwischenablage – in WoW Strg+V und Enter.") % text)
                if self.settings["beeps"]:
                    audio.play_wav_bytes(audio.BEEPS["ok"])
            else:
                self._set_state(T("Zwischenablage war belegt – bitte nochmal versuchen."))
        self.history.insert(0, (time.strftime("%H:%M:%S"), text, rom, secs))
        del self.history[30:]
        self.lst.delete(0, "end")
        for t, w, r, s in self.history:
            self.lst.insert("end", "%s   %s   %s   (%.1f s)" % (t, w, r, s))

    def _ev_error(self, msg):
        self.state = "idle"
        self._set_state(T("Fehler: %s") % msg)
        self.overlay.show(T("✖  Fehler"), msg[:60], RED, hide_after=4)

    def _ev_tts(self, ok, info):
        self.lbl_tts.configure(text=(T("Vorgelesen über %s.") % info) if ok else info)

    def _ev_voices(self, voices):
        self.voices = voices
        names = [T("Automatisch (erste koreanische Stimme)")] + ["%s  [%s, %s]" % v for v in voices]
        self.cmb_voice.configure(values=names)
        idx = 0
        for i, v in enumerate(voices):
            if v[0] == self.settings["tts_voice"]:
                idx = i + 1
        self.cmb_voice.current(idx)
        korean = [v for v in voices if str(v[1]).lower().startswith("ko")]
        if not korean:
            self.lbl_tts.configure(text=T("Keine koreanische Stimme gefunden. Bitte die Anleitung unten befolgen."))
            self.var_voice.set(T("✖ Noch keine koreanische Stimme installiert"))
        else:
            self.lbl_tts.configure(text=T("Koreanische Stimme gefunden."))
            self.var_voice.set(T("✓ Gefunden: %s") % korean[0][0])

    # ------------------------------------------------------------ tts
    def _load_voices(self):
        threading.Thread(target=lambda: self.events.put(("voices", tts.list_voices())), daemon=True).start()

    def _voice_changed(self, _=None):
        i = self.cmb_voice.current()
        self._set("tts_voice", "" if i <= 0 else self.voices[i - 1][0])

    def _speak(self, text):
        self.speaker.say(text, self.settings["tts_voice"], self.settings["tts_rate"])

    def _poll_clipboard(self):
        try:
            text = self.watcher.poll(self.settings["tts_max_len"])
            if text and self.settings["tts_enabled"]:
                self._speak(text)
        except Exception:
            pass
        self.root.after(300, self._poll_clipboard)

    def _open_heami_guide(self):
        path = resource_path(T("ANLEITUNG_Stimme_Heami.md"))
        try:
            os.startfile(path)  # öffnet die Datei mit dem Standardprogramm
        except Exception:
            webbrowser.open("ms-settings:speech")

    # ------------------------------------------------------------ history
    def _selected_word(self):
        sel = self.lst.curselection()
        return self.history[sel[0]][1] if sel else None

    def _recopy(self):
        w = self._selected_word()
        if w and clipboard.set_text(w + APP_MARKER):
            self.watcher.mark_own()
            self.status.set(T("'%s' wieder in der Zwischenablage.") % w)

    def _speak_selected(self):
        w = self._selected_word()
        if w:
            self._speak(w)

    def _mic_changed(self, _=None):
        self._set("mic_device", self.devices[self.cmb_mic.current()][0])

    # ------------------------------------------------------------ Einstellungen
    def _build_settings(self):
        f = self.tab_settings
        look = ttk.LabelFrame(f, text=T("Darstellung"), padding=8)
        look.pack(fill="x")
        self.var_theme = tk.StringVar(value=self.settings["theme"])
        for value, text in THEME_CHOICES:
            ttk.Radiobutton(look, text=text, value=value, variable=self.var_theme,
                            command=self._theme_changed).pack(anchor="w")

        lang = ttk.LabelFrame(f, text=T("Sprache"), padding=8)
        lang.pack(fill="x", pady=(8, 0))
        self.var_lang = tk.StringVar(value=self.settings["language"])
        for value, text in (("system", T("Automatisch (wie Windows)")), ("de", "Deutsch"), ("en", "English")):
            ttk.Radiobutton(lang, text=text, value=value, variable=self.var_lang,
                            command=lambda: self._set("language", self.var_lang.get())).pack(anchor="w")
        ttk.Label(lang, text=T("Gilt nach einem Neustart der App."), style="Hint.TLabel").pack(anchor="w", pady=(4, 0))

        close = ttk.LabelFrame(f, text=T("Klick auf X (Fenster schließen)"), padding=8)
        close.pack(fill="x", pady=8)
        self.var_close = tk.StringVar(value=self.settings["close_action"])
        tray_ok = desktop.tray_available()
        for value, text in CLOSE_CHOICES:
            rb = ttk.Radiobutton(close, text=text, value=value, variable=self.var_close,
                                 command=lambda: self._set("close_action", self.var_close.get()))
            rb.pack(anchor="w")
            if value == "tray" and not tray_ok:
                rb.configure(state="disabled")
        ttk.Label(close, text=T("Im Infobereich (unten rechts neben der Uhr) läuft die App weiter: Taste und Vorlesen "
                              "funktionieren. Doppelklick auf das Symbol öffnet das Fenster wieder.")
                              + ("" if tray_ok else T("  (Infobereich nicht verfügbar – Baustein pystray fehlt.)")),
                  style="Hint.TLabel", wraplength=560, justify="left").pack(anchor="w", pady=(4, 0))

        boot = ttk.LabelFrame(f, text=T("Windows-Start"), padding=8)
        boot.pack(fill="x")
        self.var_autostart = tk.BooleanVar(value=desktop.autostart_enabled())
        cb = ttk.Checkbutton(boot, text=T("Beim Hochfahren automatisch starten (im Infobereich)"),
                             variable=self.var_autostart, command=self._autostart_changed)
        cb.pack(anchor="w")
        if not desktop.IS_WINDOWS:
            cb.configure(state="disabled")

        about = ttk.LabelFrame(f, text=T("Über"), padding=8)
        about.pack(fill="x", pady=8)
        ttk.Label(about, text=T("%s %s · von %s") % (APP_NAME, APP_VERSION, APP_AUTHOR)).pack(anchor="w")
        ttk.Button(about, text=T("Einrichtungs-Assistent erneut starten"), command=self._open_wizard).pack(anchor="w", pady=(6, 0))
        ttk.Button(about, text=T("Fehlerbericht öffnen"), command=self._open_error_log).pack(anchor="w", pady=(6, 0))
        ttk.Label(about, text=T("Bei Problemen: Diese Datei mitschicken."), style="Hint.TLabel").pack(anchor="w")

    def _open_error_log(self):
        path = config.error_log_path()
        if not os.path.isfile(path):
            self.status.set(T("Noch keine Fehler aufgezeichnet."))
            return
        try:
            os.startfile(path)
        except Exception:
            self.status.set(path)

    def _theme_changed(self):
        self._set("theme", self.var_theme.get())
        self._apply_theme()

    def _autostart_changed(self):
        want = self.var_autostart.get()
        if desktop.set_autostart(want):
            self.status.set(T("Autostart eingeschaltet.") if want else T("Autostart ausgeschaltet."))
        else:
            self.var_autostart.set(desktop.autostart_enabled())
            self.status.set(T("Autostart konnte nicht geändert werden."))
        self.tray.refresh()

    def _follow_system_theme(self):
        """Bei 'Automatisch' Windows-Umstellungen hell/dunkel mitmachen."""
        if self.settings["theme"] == "system":
            self._apply_theme()
        self.root.after(3000, self._follow_system_theme)

    def _apply_theme(self):
        dark = desktop.is_dark(self.settings["theme"])
        if dark == self._dark:
            return
        self._dark = dark
        c = THEMES[dark]
        style = ttk.Style(self.root)
        use_sv = False
        if sv_ttk:
            try:
                sv_ttk.set_theme("dark" if dark else "light", self.root)
                c = dict(c, bg="#1C1C1C" if dark else "#FAFAFA")   # Hintergrund von sv-ttk (theme/*.tcl)
                use_sv = True
            except Exception:
                pass
        if not use_sv:
            try:
                # "vista" sieht hell am besten aus, lässt sich aber nicht umfärben -> dunkel: "clam"
                style.theme_use("clam" if dark or sys.platform != "win32" else "vista")
            except tk.TclError:
                pass
        if dark and not use_sv:
            active = "#3A3A46"
            style.configure(".", background=c["bg"], foreground=c["fg"], fieldbackground=c["field"],
                            bordercolor=c["border"], lightcolor=c["bg"], darkcolor=c["bg"],
                            troughcolor=c["field"], insertcolor=c["fg"], arrowcolor=c["fg"],
                            selectbackground=PURPLE, selectforeground="white")
            style.map(".", background=[("active", active), ("disabled", c["bg"])],
                      foreground=[("disabled", "#70707A")])
            style.configure("TNotebook", background=c["bg"])
            style.configure("TNotebook.Tab", background=c["field"], foreground=c["fg"], padding=(10, 3))
            style.map("TNotebook.Tab", background=[("selected", c["bg"]), ("active", active)])
            style.configure("TButton", background=c["field"])
            # Häkchen/Punkt weiß auf Lila, damit die Auswahl im Dunkeln gut sichtbar ist
            for kind in ("TCheckbutton", "TRadiobutton"):
                style.configure(kind, indicatorbackground=c["field"], indicatorforeground="white")
                style.map(kind, indicatorbackground=[("selected", PURPLE), ("active", "#3A3A46")])
            style.map("TCombobox", fieldbackground=[("readonly", c["field"])], foreground=[("readonly", c["fg"])])
            style.configure("Horizontal.TProgressbar", background=PURPLE)
        style.configure("Hint.TLabel", foreground=c["hint"])
        # Aufklappliste der Auswahlfelder (gilt für neu geöffnete Listen)
        self.root.option_add("*TCombobox*Listbox.background", c["field"])
        self.root.option_add("*TCombobox*Listbox.foreground", c["fg"])
        self.root.configure(bg=c["bg"])
        for w in self._tk_themed:
            try:
                w.configure(bg=c["field"] if isinstance(w, tk.Listbox) else c["bg"])
                if isinstance(w, tk.Listbox):
                    w.configure(fg=c["fg"])
            except tk.TclError:
                pass
        desktop.set_dark_title_bar(self.root, dark)
        if getattr(self, "_wizard", None) and self._wizard.winfo_exists():
            self._wizard.configure(bg=c["bg"])
            desktop.set_dark_title_bar(self._wizard, dark)

    # ------------------------------------------------------------ X / Infobereich
    def _on_close(self):
        action = self.settings["close_action"]
        if action == "ask":
            action = self._ask_close_action()
            if not action:
                return                                   # abgebrochen
            self._set("close_action", action)
            self.var_close.set(action)
        if action == "tray":
            self._hide_to_tray()
        else:
            self.quit()

    def _ask_close_action(self):
        """Fragt beim ersten Klick auf X. Gibt 'tray', 'quit' oder None (abgebrochen) zurück."""
        result = {"value": None}
        dlg = tk.Toplevel(self.root)
        dlg.title(T("Fenster schließen"))
        dlg.transient(self.root)
        dlg.resizable(False, False)
        dlg.configure(bg=THEMES[bool(self._dark)]["bg"])
        box = ttk.Frame(dlg, padding=14)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text=T("Was soll beim Klick auf X passieren?"), font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(box, text=T("Deine Wahl wird gespeichert. Ändern kannst du sie jederzeit im Reiter „Einstellungen“."),
                  style="Hint.TLabel", wraplength=360, justify="left").pack(anchor="w", pady=(4, 10))
        row = ttk.Frame(box)
        row.pack(fill="x")

        def pick(value):
            result["value"] = value
            dlg.destroy()

        tray_btn = ttk.Button(row, text=T("In den Infobereich minimieren"), command=lambda: pick("tray"))
        tray_btn.pack(side="left")
        if not desktop.tray_available():
            tray_btn.configure(state="disabled")
        ttk.Button(row, text=T("App beenden"), command=lambda: pick("quit")).pack(side="left", padx=6)
        ttk.Button(row, text=T("Abbrechen"), command=dlg.destroy).pack(side="left")
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        desktop.set_dark_title_bar(dlg, bool(self._dark))
        try:
            dlg.wait_visibility()
            dlg.grab_set()
        except tk.TclError:
            pass
        dlg.focus_force()
        self.root.wait_window(dlg)
        return result["value"]

    def _hide_to_tray(self):
        if self.tray.ensure():
            self.root.withdraw()
            self.overlay.show("Talk that Talk", T("Läuft im Infobereich weiter"), CYAN, hide_after=2.5)
        else:
            self.root.iconify()                          # Ersatz: in die Taskleiste
            self.status.set(T("Infobereich nicht verfügbar – App wurde in die Taskleiste minimiert."))

    def _ev_tray_show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _ev_tray_quit(self):
        self.quit()

    # ------------------------------------------------------------ run
    def quit(self):
        self.tray.stop()
        config.save(self.settings)
        self.hotkey.stop()
        if self.recorder:
            self.recorder.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main(start_hidden=False):
    App(start_hidden).run()
