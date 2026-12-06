# -*- coding: utf-8 -*-
"""Einstellungen laden und speichern (JSON-Datei im Benutzerordner).

Ort unter Windows: %APPDATA%\\TalkThatTalkCompanion\\settings.json
Modelle liegen getrennt in: %LOCALAPPDATA%\\TalkThatTalkCompanion\\models
"""
import json
import os
import sys

SETTINGS_VERSION = 2

# Diese Werte wurden mit Version 2 schneller gemacht. Alte gespeicherte Werte
# (aus dem ersten Test) werden einmalig auf die neuen Standards gesetzt.
SPEED_KEYS = ("silence_end", "max_record", "no_speech_timeout")

DEFAULTS = {
    "settings_version": SETTINGS_VERSION,
    "hotkey": "F8",                 # Taste zum Sprechen (auch Shift+F8, Alt+F8, Strg+F8 …)
    "model": "large-v3-turbo",      # genauestes Modell für Koreanisch (Standard)
    "mic_device": None,             # None = Windows-Standardmikrofon
    "threads": 0,                   # 0 = automatisch
    "silence_end": 0.5,             # Sekunden Stille, nach denen die Aufnahme endet
    "max_record": 4.0,              # längste Aufnahme in Sekunden (beim Kurz-Drücken)
    "no_speech_timeout": 3.0,       # abbrechen, wenn so lange gar nichts gesagt wird
    "fast_mode": True,              # Whisper rechnet nur so lange, wie gesprochen wurde
    "sensitivity": 3.0,             # wie viel lauter als das Grundrauschen Sprache sein muss
    "beeps": True,                  # kurze Töne bei Start/Ende der Aufnahme
    "overlay": True,                # kleine Statusanzeige oben auf dem Bildschirm
    "overlay_pos": "top",           # "top" oder "bottom"
    "vocab_help": True,             # Wortliste aus dem Addon als Erkennungs-Hilfe
    "addon_dir": "",                # Pfad zum Addon-Ordner (für die Wortliste)
    "tts_enabled": True,            # koreanischen Text nach Strg+C vorlesen
    "tts_voice": "",                # leer = erste koreanische Stimme (Heami)
    "tts_rate": 0,                  # Sprechtempo -5 … +5
    "tts_max_len": 60,              # längere Texte werden nicht vorgelesen
    "theme": "system",              # "system" (wie Windows) | "light" | "dark"
    "close_action": "ask",          # Klick auf X: "ask" (beim ersten Mal fragen) | "tray" | "quit"
    "setup_done": False,            # Einrichtungs-Assistent schon durchlaufen?
    "language": "system",           # "system" (wie Windows) | "de" | "en" – gilt nach Neustart
}


def _base_dir(env_name, fallback):
    base = os.environ.get(env_name)
    if not base:
        base = os.path.join(os.path.expanduser("~"), fallback)
    return os.path.join(base, "TalkThatTalkCompanion")


def settings_dir():
    return _base_dir("APPDATA", ".config")


def models_dir():
    return os.path.join(_base_dir("LOCALAPPDATA", ".cache"), "models")


def error_log_path():
    return os.path.join(settings_dir(), "error.log")


def open_error_log():
    """Fertige .exe hat kein Konsolenfenster: Fehlermeldungen (auch aus Fenster und
    Threads, die alle nach stderr schreiben) landen stattdessen in error.log."""
    path = error_log_path()
    try:
        os.makedirs(settings_dir(), exist_ok=True)
        if os.path.isfile(path) and os.path.getsize(path) > 1024 * 1024:   # nicht endlos wachsen
            os.replace(path, path + ".old")
        return open(path, "a", encoding="utf-8", buffering=1)
    except OSError:
        return None


def settings_path():
    return os.path.join(settings_dir(), "settings.json")


def load():
    """Lädt die Einstellungen. Fehlende oder kaputte Werte -> Standardwerte."""
    data = dict(DEFAULTS)
    try:
        with open(settings_path(), "r", encoding="utf-8") as fh:
            stored = json.load(fh)
        if isinstance(stored, dict):
            old = stored.get("settings_version", 1)
            for key, default in DEFAULTS.items():
                if key == "settings_version":
                    continue
                if old < 2 and key in SPEED_KEYS:
                    continue                 # alte, langsamere Werte nicht übernehmen
                if key in stored and _same_kind(stored[key], default):
                    data[key] = stored[key]
    except (OSError, ValueError):
        pass
    return data


def _same_kind(value, default):
    # None-Standardwerte dürfen alles sein (z. B. Mikrofon-Nummer oder Name)
    if default is None:
        return True
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, (int, float)):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, type(default))


def save(data):
    """Speichert sicher: erst in eine Hilfsdatei, dann umbenennen."""
    try:
        os.makedirs(settings_dir(), exist_ok=True)
        tmp = settings_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, settings_path())
        return True
    except OSError as exc:  # pragma: no cover - nur bei Schreibproblemen
        print("Einstellungen konnten nicht gespeichert werden:", exc, file=sys.stderr)
        return False
