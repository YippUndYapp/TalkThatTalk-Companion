# -*- coding: utf-8 -*-
"""Logik-Tests der Sprach-App (laufen ohne Windows, ohne Mikrofon, ohne Modell).

Start:  py -m pytest tests   oder   py tests/test_logic.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from ttt_app import APP_MARKER, audio, config, hotkey, models, updates, vocab, watch  # noqa: E402

# Echte Addon-Datenbank (falls daneben vorhanden), sonst die mitgelieferte Kopie
ADDON_DB = os.environ.get("TTT_ADDON_DB", os.path.join(HERE, "..", "..", "TalkThatTalk", "items_database.lua"))
if not os.path.isfile(ADDON_DB):
    ADDON_DB = os.path.join(HERE, "fixtures", "items_database.lua")
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond)))
    print(("OK   " if cond else "FAIL ") + name)


# ---------------------------------------------------------------- Hotkey
def test_hotkey():
    f8 = hotkey.parse("F8")
    sf8 = hotkey.parse("shift+f8")
    af8 = hotkey.parse("Alt+F8")
    cf8 = hotkey.parse("strg+F8")
    ctl = hotkey.parse("Ctrl+F8")
    check("F8 ohne Zusatztaste", f8 == (0, 0x77, "F8"))
    check("Shift+F8 Flag", sf8 == (hotkey.MOD_SHIFT, 0x77, "Shift+F8"))
    check("Alt+F8 Flag", af8 == (hotkey.MOD_ALT, 0x77, "Alt+F8"))
    check("Strg+F8 Flag", cf8 == (hotkey.MOD_CONTROL, 0x77, "Strg+F8"))
    check("Ctrl = Strg", ctl == cf8)
    check("alle vier Varianten verschieden (keine Überschneidung)",
          len({f8[:2], sf8[:2], af8[:2], cf8[:2]}) == 4)
    check("Reihenfolge egal", hotkey.parse("Shift+Strg+F8")[2] == "Strg+Shift+F8")
    for bad in ["A", "5", "Strg+C", "Strg+V", "Alt+F4", "Shift+Shift+F8", "Super+F8", "", "F25", "F8+"]:
        try:
            hotkey.parse(bad)
            check("abgelehnt: %r" % bad, False)
        except hotkey.HotkeyError:
            check("abgelehnt: %r" % bad, True)
    check("Strg+A abgelehnt, Alt+A erlaubt", hotkey.parse("Alt+A")[2] == "Alt+A")
    check("Num+ lesbar", hotkey.parse("Shift+Num+")[2] == "Shift+Num+")
    check("Aufnahme: nur Shift -> None", hotkey.from_capture(0x10, True, False, False) is None)
    check("Aufnahme: Shift+F8", hotkey.from_capture(0x77, True, False, False) == "Shift+F8")
    check("Aufnahme: F8", hotkey.from_capture(0x77, False, False, False) == "F8")
    check("Aufnahme: Strg+Alt+F9", hotkey.from_capture(0x78, False, True, True) == "Strg+Alt+F9")


# ---------------------------------------------------------------- Aufnahme-Ende
def _feed(det, signal):
    for i in range(0, len(signal) - audio.FRAME + 1, audio.FRAME):
        if det.feed(signal[i:i + audio.FRAME]):
            return True
    return False


def _noise(sec, amp, seed):
    rng = np.random.default_rng(seed)
    return (rng.standard_normal(int(sec * audio.SAMPLE_RATE)) * amp).astype(np.float32)


def _speech(sec=1.0, amp=0.15):
    sr = audio.SAMPLE_RATE
    t = np.arange(int(sec * sr)) / sr
    return (amp * np.sin(2 * np.pi * 220 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))).astype(np.float32)


def _music(sec, amp, seed):
    """Schwankendes Hintergrundgeräusch (wie Spielmusik/Lüfter): mal lauter, mal leiser."""
    sr = audio.SAMPLE_RATE
    t = np.arange(int(sec * sr)) / sr
    env = 1.0 + 0.9 * np.sin(2 * np.pi * 0.7 * t + seed)
    return (_noise(sec, amp, seed) * env).astype(np.float32)


def test_endpoint():
    sr = audio.SAMPLE_RATE
    speech = _speech()
    sig = np.concatenate([_noise(0.6, 0.003, 1), speech, _noise(2.0, 0.003, 2)])
    det = audio.EndpointDetector()
    done = _feed(det, sig)
    check("Sprache + Stille -> endet von selbst", done and det.result == "ok")
    ended_at = len(det.frames) * audio.FRAME_SEC
    check("Ende ca. 0,5 s nach Sprechende (%.2f s)" % ended_at, 2.0 <= ended_at <= 2.3)
    st = det.stats()
    check("Test-Zeiten: gesprochen ~1 s, Warten ~0,5 s (%.2f / %.2f)" % (st["speech"], st["wait"]),
          0.8 <= st["speech"] <= 1.2 and 0.4 <= st["wait"] <= 0.65)
    a = det.audio()
    check("Ausschnitt enthält Sprache mit Rand (%.2f s)" % (a.size / sr), 1.2 <= a.size / sr <= 1.8)

    # Das gemeldete Problem: Hintergrund mit schwankender Lautstärke
    # (Mit der alten Logik lief genau dieses Beispiel bis zur Notbremse nach 6 s.)
    sig = np.concatenate([_music(0.6, 0.01, 3), _speech() + _music(1.0, 0.01, 13), _music(4.0, 0.01, 23)])
    det_m = audio.EndpointDetector()
    _feed(det_m, sig)
    t_m = len(det_m.frames) * audio.FRAME_SEC
    check("schwankende Hintergrundmusik: Ende trotzdem nach ~0,5 s Pause (%.2f s)" % t_m,
          det_m.result == "ok" and t_m <= 2.5)

    det2 = audio.EndpointDetector()
    _feed(det2, _noise(6, 0.003, 3))
    check("nur Stille -> 'nichts gehört' nach 3 s", det2.result == "nospeech"
          and abs(len(det2.frames) * audio.FRAME_SEC - 3.0) < 0.1)

    det3 = audio.EndpointDetector()
    _feed(det3, np.concatenate([_noise(0.3, 0.003, 4), np.tile(speech, 9)]))
    check("Dauersprechen -> Abbruch bei 4 s", det3.result == "ok"
          and abs(len(det3.frames) * audio.FRAME_SEC - 4.0) < 0.1)

    det4 = audio.EndpointDetector()
    _feed(det4, np.concatenate([_noise(0.6, 0.003, 5), speech[: sr // 2]]))
    check("zweiter Tastendruck beendet sofort", det4.finish() == "ok" and det4.audio().size > 0)

    det5 = audio.EndpointDetector()
    _feed(det5, _noise(5, 0.03, 6))
    check("lautes Rauschen gilt nicht als Sprache", det5.result == "nospeech")

    # Gedrückt halten: Pausen beenden die Aufnahme NICHT, Loslassen schon
    det6 = audio.EndpointDetector()
    det6.hold = True
    done6 = _feed(det6, np.concatenate([_noise(0.4, 0.003, 10), speech, _noise(1.5, 0.003, 11), speech]))
    check("Halten: lange Pause beendet nicht", not done6 and det6.result is None)
    check("Halten: Loslassen -> fertig", det6.finish() == "ok" and det6.audio().size > 2 * sr)
    det7 = audio.EndpointDetector()
    det7.hold = True
    _feed(det7, np.concatenate([_noise(0.4, 0.003, 12), _speech(0.8, 0.004)]))   # sehr leise
    check("Halten: auch leise Sprache wird genommen", det7.finish() == "ok" and det7.audio().size > 0)

    p = audio.prepare_for_whisper(speech[:1000])
    check("Whisper-Vorbereitung: min. 1,5 s, max. 0.9 Pegel", p.size >= 1.5 * sr and np.max(np.abs(p)) <= 0.91)
    r = audio.resample(np.ones(48000, dtype=np.float32), 48000)
    check("Umrechnen 48 kHz -> 16 kHz", r.size == 16000)
    check("Signalton ist gültiges WAV", audio.BEEPS["start"][:4] == b"RIFF")


def test_hold_detection():
    """Kurz drücken vs. gedrückt halten (mit nachgebauter Uhr und Taste)."""
    clock = {"t": 100.0}
    key = {"down": True}
    real_time = audio.time.time
    audio.time.time = lambda: clock["t"]
    try:
        rec = audio.Recorder({}, key_down=lambda: key["down"], pressed_at=100.0)
        det = audio.EndpointDetector()
        clock["t"] = 100.2
        check("0,2 s gehalten -> noch offen", rec._check_hold(det) is False and rec.mode == "kurz")
        clock["t"] = 100.45
        check("0,45 s gehalten -> Modus 'halten'", rec._check_hold(det) is False and rec.mode == "halten" and det.hold)
        key["down"] = False
        check("Loslassen -> beenden", rec._check_hold(det) is True)

        rec2 = audio.Recorder({}, key_down=lambda: key["down"], pressed_at=100.0)
        det2 = audio.EndpointDetector()
        clock["t"] = 100.15
        key["down"] = False
        rec2._check_hold(det2)
        check("schnell losgelassen -> Auto-Ende bleibt", rec2.mode == "kurz_fest" and not det2.hold)
        key["down"] = True
        clock["t"] = 101.0
        check("…späteres Drücken ändert nichts mehr", rec2._check_hold(det2) is False and not det2.hold)

        rec3 = audio.Recorder({}, key_down=None)
        check("Test-Knopf (ohne Taste) -> nie 'halten'", rec3._check_hold(det2) is False)
    finally:
        audio.time.time = real_time


def test_speed_settings():
    from ttt_app import recognizer
    check("Schnell-Modus: 2 s Audio -> kleiner Rechenbereich", recognizer.audio_ctx_for(32000) == 256)
    check("Schnell-Modus: 8 s Audio -> passend größer", recognizer.audio_ctx_for(8 * 16000) == 464)
    check("Schnell-Modus: nie über 1500", recognizer.audio_ctx_for(60 * 16000) == 1500)
    check("Schnell-Modus aus -> volle 30 s", recognizer.audio_ctx_for(32000, fast=False) == 0)


# ---------------------------------------------------------------- Wortliste
def test_vocab():
    v = vocab.Vocabulary()
    with open(ADDON_DB, encoding="utf-8") as fh:
        v.load_text(fh.read())
    check("Wortliste geladen (%d Wörter)" % len(v.words), len(v.words) >= 400)
    check("Umschrift vorhanden", v.romanization("귀환석") != "")
    check("exakt -> unverändert", v.snap("귀환석") == ("귀환석", False))
    check("gleich klingend -> DB-Schreibweise", v.snap("말근 샘물") == ("맑은 샘물", True))
    check("1 Laut daneben -> eingerastet", v.snap("최하급 치유 물략") == ("최하급 치유 물약", True))
    check("Verwechslung bleibt falsch (큰 statt 작은)",
          v.snap("희미하게 빛나는 큰 결정")[0] == "희미하게 빛나는 큰 결정")
    check("weit daneben -> unverändert", v.snap("안녕 친구") == ("안녕 친구", False))
    check("kurzes Wort wird nicht geraten", v.snap("물")[1] is False)
    check("Aufräumen", vocab.clean("  귀환석. ") == "귀환석" and vocab.clean("Hello!") == "")
    check("Halluzination erkannt", vocab.is_hallucination("감사합니다.".replace(".", "")))
    check("Text ohne Lua-Ausführung gelesen", vocab.parse_database('[1] = { ko = "os.exit()" },') == {})


def test_jamo_same_as_addon():
    """Python-Laut-Zerlegung muss exakt der des Addons (Matcher.lua) entsprechen."""
    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:
        print("SKIP Lua-Vergleich (lupa fehlt)")
        return
    addon = os.path.dirname(ADDON_DB)
    if not os.path.isfile(os.path.join(addon, "Matcher.lua")):
        print("SKIP Lua-Vergleich (Addon-Ordner nicht daneben)")
        return
    lua = LuaRuntime(unpack_returned_tuples=True)
    load = lua.eval("function(c,n) local f,e=loadstring(c,n); if not f then error(e) end; return f end")
    ttt = lua.table(APP_MARKER=APP_MARKER)
    for f in ("items_database.lua", "Matcher.lua"):
        with open(os.path.join(addon, f), encoding="utf-8") as fh:
            load(fh.read(), f)("TalkThatTalk", ttt)
    diff = 0
    words = [e["ko"] for e in ttt.DB["items"].values()] + ["20칸 가방", "맑은", "닭"]
    for w in words:
        lua_tokens = list(ttt.Matcher.Jamo(w).values())
        if lua_tokens != vocab.jamo(w):
            diff += 1
    check("Laut-Zerlegung identisch mit Addon (%d Wörter)" % len(words), diff == 0)


# ---------------------------------------------------------------- Vorlesen
def test_watch():
    check("koreanisch wird vorgelesen", watch.text_to_read("귀환석") == "귀환석")
    check("App-Text (mit Marker) nicht", watch.text_to_read("귀환석" + APP_MARKER) is None)
    check("Deutsch nicht", watch.text_to_read("Ruhestein") is None)
    check("zu lang nicht", watch.text_to_read("가" * 61) is None)
    check("Mischtext -> nur Koreanisch", watch.text_to_read("귀환석 (gwihwanseok)") == "귀환석")
    state = {"seq": 1, "text": ""}
    w = watch.ClipboardWatcher(lambda: state["seq"], lambda: state["text"])
    check("keine Änderung -> nichts", w.poll() is None)
    state.update(seq=2, text="맑은 샘물")
    check("neue Kopie -> vorlesen", w.poll() == "맑은 샘물")
    check("gleiche Nummer -> nicht doppelt", w.poll() is None)
    state.update(seq=3, text="맑은 샘물")
    w.mark_own()
    check("eigene Änderung -> nicht vorlesen", w.poll() is None)


# ---------------------------------------------------------------- Sonstiges
def test_config_models(tmp_path):
    tmp = str(tmp_path)
    os.environ["APPDATA"] = tmp
    os.environ["LOCALAPPDATA"] = tmp
    s = config.load()
    check("Standard-Taste F8", s["hotkey"] == "F8")
    check("Standard-Modell large-v3-turbo", s["model"] == "large-v3-turbo" == models.DEFAULT)
    s["hotkey"] = "Shift+F8"
    s["beeps"] = "kaputt"            # falscher Typ -> Standardwert
    config.save(s)
    s2 = config.load()
    check("Einstellung gespeichert", s2["hotkey"] == "Shift+F8")
    check("falscher Typ -> Standardwert", s2["beeps"] is True)
    with open(config.settings_path(), "w") as fh:
        fh.write("{kaputt")
    check("kaputte Datei -> Standardwerte", config.load()["hotkey"] == "F8")
    import json
    with open(config.settings_path(), "w") as fh:
        json.dump({"hotkey": "Shift+F8", "silence_end": 0.8, "max_record": 6.0, "no_speech_timeout": 4.0}, fh)
    s3 = config.load()
    check("alter Teststand: langsame Zeiten -> neue Standards (0,5 / 4 / 3 s)",
          (s3["silence_end"], s3["max_record"], s3["no_speech_timeout"]) == (0.5, 4.0, 3.0))
    check("…eigene Taste bleibt erhalten", s3["hotkey"] == "Shift+F8")
    s3["silence_end"] = 0.7
    config.save(s3)
    check("neuer Stand: eigene Pausenlänge bleibt", config.load()["silence_end"] == 0.7)
    check("Schnell-Modus standardmäßig an", s3["fast_mode"] is True)
    check("Modell-URL (feste Version)", models.BASE_URL % "large-v3-turbo"
          == "https://huggingface.co/ggerganov/whisper.cpp/resolve/%s/ggml-large-v3-turbo.bin" % models.REVISION)
    check("Modelle in pywhispercpp bekannt", _models_known())
    check("Prüfsumme für jedes Modell", set(models.SHA256) == set(models.NAMES))
    # Kaputter Download (falsche Bytes) -> verworfen, keine Modell-Datei
    import io, urllib.request
    class Resp(io.BytesIO):
        status, headers = 200, {"Content-Length": "11"}
        def __enter__(self): return self
        def __exit__(self, *a): pass
    real = urllib.request.urlopen
    urllib.request.urlopen = lambda *a, **k: Resp(b"kaputt12345")
    try:
        models.download("base", config.models_dir())
        failed = False
    except IOError:
        failed = True
    finally:
        urllib.request.urlopen = real
    target = models.path_for("base", config.models_dir())
    check("falsche Prüfsumme -> Fehler, Datei gelöscht",
          failed and not os.path.exists(target) and not os.path.exists(target + ".part"))
    check("Fehlerprotokoll-Pfad", config.error_log_path().endswith(os.path.join("TalkThatTalkCompanion", "error.log")))
    log = config.open_error_log()
    log.write("x\n"); log.close()
    check("Fehlerprotokoll schreibbar", os.path.getsize(config.error_log_path()) > 0)


def _models_known():
    try:
        from pywhispercpp.constants import AVAILABLE_MODELS
    except ImportError:
        return True
    return all(n in AVAILABLE_MODELS for n in models.NAMES)


def test_recognizer_mock():
    from ttt_app import recognizer

    class Seg:
        def __init__(self, t):
            self.text = t

    class FakeModel:
        def transcribe(self, audio_in, **params):
            self.params = params
            return [Seg(" 귀환석."), Seg("")]

    r = recognizer.Recognizer()
    r.model = FakeModel()
    text, raw, secs = r.transcribe(np.zeros(16000, dtype=np.float32))
    check("Erkennung: Text bereinigt", text == "귀환석" and raw == "귀환석.")
    check("Erkennung: Sprache ko", r.model.params["language"] == "ko")
    check("Erkennung: Schnell-Modus aktiv", r.model.params["audio_ctx"] == 256 and r.model.params["max_tokens"] == 32)
    r.transcribe(np.zeros(16000, dtype=np.float32), fast=False)
    check("Erkennung: Schnell-Modus abschaltbar", r.model.params["audio_ctx"] == 0)


# ---------------------------------------------------------------- Update-Hinweis
def test_updates():
    check("Update: v0.2.10 > 0.2.9", updates.is_newer("v0.2.10", "0.2.9"))
    check("Update: gleiche Version -> nein", not updates.is_newer("v0.2.0", "0.2.0"))
    check("Update: ältere -> nein", not updates.is_newer("0.1.9", "0.2.0"))
    check("Update: unlesbarer Tag -> nein", not updates.is_newer("nightly", "0.2.0"))
    check("Update: ohne Projekt keine Anfrage", updates.latest_release(repo="") is None)
    check("Einstellung setup_done Standard aus", config.DEFAULTS["setup_done"] is False)


# ---------------------------------------------------------------- Zusammenspiel App <-> Addon
def test_protocol(d):
    import ttt_app
    addon = os.path.join(d, "Interface", "AddOns", "TalkThatTalk")
    os.makedirs(addon)
    toc = os.path.join(addon, "TalkThatTalk.toc")
    open(toc, "w", encoding="utf-8").write("## Version: 0.1.6\n## X-Companion-Protocol: 2\n")
    check("Schnittstelle aus .toc gelesen", vocab.addon_link(addon) == ("0.1.6", None, 2))
    open(toc, "w", encoding="utf-8").write("## Version: 0.1.4\n")
    check("Altes Addon ohne Angabe = Schnittstelle 1", vocab.addon_link(addon)[2] == 1)
    check("Kein Addon -> nichts", vocab.addon_link(os.path.join(d, "fehlt")) == (None, None, None))
    check("Marker = Schnittstellen-Nummer x Zeichen", APP_MARKER == "​" * ttt_app.PROTOCOL)



# ---------------------------------------------------------------- Übersetzung
def test_i18n():
    import ast, glob
    from ttt_app import i18n
    root = os.path.dirname(HERE)
    missing = []
    for f in glob.glob(os.path.join(root, "ttt_app", "*.py")) + [os.path.join(root, "ttt_companion.py")]:
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "T" and n.args:
                a = n.args[0]
                if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
                    missing.append("%s:%d nicht-konstanter Text" % (os.path.basename(f), n.lineno))
                elif a.value not in i18n.EN:
                    missing.append("%s:%d %r" % (os.path.basename(f), n.lineno, a.value[:40]))
    for m in missing:
        print("     fehlt:", m)
    check("Übersetzung: jeder T()-Text hat Englisch", not missing)
    check("Übersetzung: %-Platzhalter gleich", all(k.count("%") == v.count("%") for k, v in i18n.EN.items()))
    old = i18n.LANG
    i18n.LANG = "en"
    check("Übersetzung: Englisch aktiv", i18n.T("Einstellungen") == "Settings" and i18n.key("Strg+F8") == "Ctrl+F8")
    i18n.LANG = "de"
    check("Übersetzung: Deutsch unverändert", i18n.T("Einstellungen") == "Einstellungen" and i18n.key("Strg+F8") == "Strg+F8")
    i18n.LANG = old
    check("Englische Stimmen-Anleitung vorhanden", os.path.isfile(os.path.join(root, i18n.EN["ANLEITUNG_Stimme_Heami.md"])))

def test_romanize():
    import re
    from ttt_app.ko_pronounce import romanize
    pairs = re.findall(r'ko = "([^"]+)", ko_rom = "([^"]+)"', open(ADDON_DB, encoding="utf-8").read())
    bad = [(k, r, romanize(k)) for k, r in pairs if romanize(k) != r]
    for x in bad[:5]:
        print("     anders:", x)
    check("Umschrift = Addon-Datenbank (%d Wörter)" % len(pairs), pairs and not bad)
    cases = {"좋아": "joa", "앉아": "anja", "닭이": "dalgi", "값이": "gapsi", "많은": "maneun", "싫어": "sireo",
             "국물": "gungmul", "독립": "dongnip", "같이": "gachi", "신라": "silla", "종로": "jongno",
             "놓는": "nonneun", "옷 2개": "ot 2gae", "A급": "Ageup"}
    got = {w: romanize(w) for w in cases}
    check("Umschrift: Lautregeln und Bindung", got == cases or print("     ", {w: g for w, g in got.items() if g != cases[w]}))


if __name__ == "__main__":
    import tempfile
    test_romanize()
    test_hotkey()
    test_endpoint()
    test_hold_detection()
    test_speed_settings()
    test_vocab()
    test_jamo_same_as_addon()
    test_watch()
    with tempfile.TemporaryDirectory() as d:
        test_config_models(d)
    test_recognizer_mock()
    test_updates()
    test_i18n()
    with tempfile.TemporaryDirectory() as d:
        test_protocol(d)
    fails = [n for n, ok in RESULTS if not ok]
    print("\n%d Tests, %d Fehler" % (len(RESULTS), len(fails)))
    sys.exit(1 if fails else 0)
