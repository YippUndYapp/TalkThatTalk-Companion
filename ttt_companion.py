# -*- coding: utf-8 -*-
"""Startdatei der Talk-that-Talk-Sprach-App.

Start aus dem Quellcode:   py ttt_companion.py
Fertige Version:           TalkThatTalk-Companion.exe (wird auf GitHub automatisch gebaut)

Nur für den automatischen Bau auf GitHub:
  TalkThatTalk-Companion.exe --selftest bericht.txt [--model PFAD]
prüft, ob alle Bausteine in der .exe enthalten sind, und beendet sich sofort.
"""
import sys

_MUTEX = None


def _single_instance():
    """Verhindert, dass die App zweimal läuft (sonst wäre die Taste doppelt belegt)."""
    if sys.platform != "win32":
        return True
    import ctypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    global _MUTEX                                # Griff festhalten, solange die App läuft
    _MUTEX = kernel32.CreateMutexW(None, False, "TalkThatTalkCompanion_SingleInstance")
    return ctypes.get_last_error() != 183        # 183 = existiert schon


def _selftest(args):
    """Prüft die Bausteine ohne Fenster. Rückgabe 0 = alles gut."""
    report = args[0] if args else "selftest.txt"
    model = args[args.index("--model") + 1] if "--model" in args else None
    lines, ok = [], True

    def step(name, fn):
        nonlocal ok
        try:
            lines.append("OK   %s: %s" % (name, fn()))
        except Exception as exc:  # jeden Fehler notieren, nicht abbrechen
            ok = False
            lines.append("FAIL %s: %r" % (name, exc))

    import numpy as np
    from ttt_app import APP_VERSION, audio, hotkey, tts, vocab
    step("Version", lambda: APP_VERSION)
    step("Python", lambda: sys.version.split()[0])
    step("Fenster (tkinter)", lambda: __import__("tkinter").TkVersion)
    step("numpy", lambda: np.__version__)
    step("sounddevice", lambda: __import__("sounddevice").__version__)
    step("pywhispercpp", lambda: __import__("_pywhispercpp") and __import__("pywhispercpp").__name__)
    step("Hotkey F8", lambda: hotkey.parse("F8"))
    step("Umschrift", lambda: __import__("ttt_app.ko_pronounce", fromlist=["x"]).romanize("귀환석"))
    step("Wortliste-Parser", lambda: vocab.parse_database('[6948] = { ko = "귀환석", ko_rom = "gwihwanseok" },'))
    step("Signalton", lambda: len(audio.BEEPS["start"]))
    step("Design (sv-ttk)", lambda: __import__("sv_ttk").TCL_THEME_FILE_PATH.is_file() or 1 / 0)
    step("Infobereich (pystray)", lambda: __import__("pystray").__name__ and "verfügbar")
    step("WinRT-Vorlese-Baustein", lambda: tts._winrt_modules() and "geladen (%d Stimmen)" % len(tts.winrt_voices()))
    if model:
        def run_model():
            from ttt_app.recognizer import Recognizer
            r = Recognizer()
            r.load("test", model, 2)
            text, raw, secs = r.transcribe(audio.prepare_for_whisper(np.zeros(16000, dtype=np.float32)))
            return "Modell läuft (%.1f s, Text: %r)" % (secs, raw)
        step("Whisper", run_model)
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    # Die fertige .exe hat kein Konsolenfenster -> Ausgaben ins Leere leiten,
    # damit Bibliotheken, die etwas ausgeben wollen, nicht abstürzen.
    import os
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        sys.exit(_selftest(sys.argv[2:]))
    if sys.stderr is None:   # Fehler (Abstürze, Fenster, Threads) in error.log statt ins Leere
        import time
        from ttt_app import APP_VERSION, config
        sys.stderr = config.open_error_log() or open(os.devnull, "w", encoding="utf-8")
        sys.stderr.write("=== Start %s · v%s ===\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), APP_VERSION))
    if not _single_instance():
        from ttt_app import desktop
        if "--tray" not in sys.argv[1:] and not desktop.request_show():   # laufendes Fenster nach vorne holen
            import tkinter.messagebox as mb
            mb.showinfo("Talk that Talk", "Die Sprach-App läuft bereits (siehe Infobereich unten rechts).")
        sys.exit(0)
    from ttt_app.gui import main
    main(start_hidden="--tray" in sys.argv[1:])   # --tray: Autostart, direkt im Infobereich
