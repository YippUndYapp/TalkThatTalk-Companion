# -*- coding: utf-8 -*-
"""Sprache der App: folgt der Windows-Anzeigesprache (Deutsch, sonst Englisch).

Schreibweise im Code: T("Deutscher Text") – der deutsche Text ist zugleich der
Schlüssel. Ist Windows nicht auf Deutsch, liefert T() die englische Übersetzung
aus EN. Fehlt eine Übersetzung, schlägt tests/test_logic.py fehl.
Feste Wahl im Reiter "Einstellungen" (Einstellung "language": system | de | en),
zum Ausprobieren auch per Umgebungsvariable TTT_LANG=en bzw. TTT_LANG=de.
shortcut: nur Deutsch + Englisch, weitere Sprachen erst bei "Finalisiere Lokalisierung".
"""
import os
import sys


def _system_lang():
    forced = os.environ.get("TTT_LANG", "")
    if not forced:
        from . import config                     # gilt ab dem nächsten Start der App
        forced = config.load().get("language", "system")
        forced = "" if forced == "system" else forced
    if forced:
        return "de" if forced.lower().startswith("de") else "en"
    if sys.platform == "win32":
        try:
            import ctypes
            return "de" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07 else "en"
        except Exception:
            pass
    import locale
    name = (locale.getlocale()[0] or "").lower()
    return "de" if name.startswith(("de", "german")) else "en"


LANG = _system_lang()

# Tastennamen: intern (und in den Einstellungen) deutsch, angezeigt in der Systemsprache
_KEYS_EN = {"Strg": "Ctrl", "Einfg": "Ins", "Entf": "Del", "Pos1": "Home", "Ende": "End",
            "BildAuf": "PgUp", "BildAb": "PgDn", "Rollen": "ScrLk"}


def T(text):
    return text if LANG == "de" else EN.get(text, text)


def key(label):
    """'Strg+F8' -> 'Ctrl+F8' (nur zur Anzeige)."""
    if LANG == "de" or not label:
        return label
    return "+".join(_KEYS_EN.get(p, p) for p in label.split("+"))


EN = {
    # --- allgemein / Kopf ---
    "Talk that Talk – Sprach-App": "Talk that Talk – Voice App",
    "Sprach-App · Koreanisch": "Voice app · Korean",
    "von ": "by ",
    "Start": "Start",
    "Spracherkennung": "Speech recognition",
    "Vorlesen": "Read aloud",
    "Verlauf": "History",
    "Einstellungen": "Settings",
    "Startet …": "Starting …",
    "wird gesucht …": "searching …",
    "Jedes Mal fragen": "Ask every time",
    "In den Infobereich minimieren": "Minimize to the system tray",
    "App beenden": "Quit app",
    "Öffnen": "Open",
    "Beenden": "Quit",
    "Die Sprach-App läuft bereits (siehe Infobereich unten rechts).":
        "The voice app is already running (see the system tray, bottom right).",
    # --- Test-Zeiten ---
    "Taste %s": "key %s",
    "gesprochen %.1f s": "spoken %.1f s",
    "Warten bis Aufnahme-Ende %.1f s": "wait for end of recording %.1f s",
    "Erkennung %.1f s": "recognition %.1f s",
    "gesamt ab Tastendruck %.1f s": "total since key press %.1f s",
    "gehalten": "held",
    "kurz gedrückt": "tapped",
    # --- Reiter Start ---
    "So geht's": "How it works",
    "1.  In WoW erscheint das Lern-Fenster (Eingabefeld ist schon aktiv).\n"
    "2.  Taste drücken (siehe unten) und das koreanische Wort sprechen.\n"
    "3.  Die App hört von selbst auf, sobald du still bist.\n"
    "4.  In WoW: Strg+V drücken, dann Enter.  Fertig!":
        "1.  In WoW the practice window appears (the input field is already active).\n"
        "2.  Press the key (see below) and say the Korean word.\n"
        "3.  The app stops listening by itself as soon as you are quiet.\n"
        "4.  In WoW: press Ctrl+V, then Enter.  Done!",
    "Status": "Status",
    "Verbindung zum Addon:": "Connection to the addon:",
    "Taste zum Sprechen:": "Push-to-talk key:",
    "Spracherkennung:": "Speech recognition:",
    "Wortliste aus dem Addon:": "Word list from the addon:",
    "Gerade:": "Right now:",
    "Download abbrechen": "Cancel download",
    "Sicherheit: Die App liest keinen WoW-Speicher (nur die Dateien des Addons: Wortliste und "
    "Speicherstand), drückt keine Tasten und klickt nicht in WoW, "
    "wechselt nie ins WoW-Fenster und spricht mit dem Addon nur über die Zwischenablage.":
        "Safety: the app never reads WoW's memory (only the addon's files: word list and saved data), "
        "never presses keys or clicks in WoW, never switches to the WoW window and talks to the addon "
        "only through the clipboard.",
    # --- Reiter Spracherkennung ---
    "Taste zum Sprechen": "Push-to-talk key",
    "Ändern …": "Change …",
    "Zurück auf F8": "Reset to F8",
    "Erlaubt: F1–F24 (auch mit Shift / Alt / Strg), Buchstaben nur mit Zusatztaste. "
    "Ist z. B. Shift+F8 eingestellt, löst das bloße F8 nicht aus – und umgekehrt.":
        "Allowed: F1–F24 (also with Shift / Alt / Ctrl), letters only with a modifier. "
        "If e.g. Shift+F8 is set, plain F8 does not trigger – and vice versa.",
    "Erkennungs-Modell": "Recognition model",
    "Wechseln": "Switch",
    "Test-Modus": "Test mode",
    "Test-Modus an (nichts in die Zwischenablage – zeigt Rohtext und Dauer)":
        "Test mode on (nothing goes to the clipboard – shows raw text and timing)",
    "Schnell-Modus: Whisper rechnet nur so lange, wie gesprochen wurde (empfohlen)":
        "Fast mode: Whisper only processes as long as you spoke (recommended)",
    "🎙  Testaufnahme starten": "🎙  Start test recording",
    "Tipp: Taste kurz drücken = Ende nach kurzer Pause.  "
    "Taste gedrückt halten = Ende beim Loslassen (am schnellsten).":
        "Tip: tap the key = ends after a short pause.  Hold the key = ends when you release it (fastest).",
    "Mikrofon": "Microphone",
    "Windows-Standard": "Windows default",
    "Stille bis Aufnahme-Ende (s)": "Silence until recording ends (s)",
    "Empfindlichkeit (niedriger = empfindlicher)": "Sensitivity (lower = more sensitive)",
    "Signaltöne bei Start/Ende": "Beeps at start/end",
    "Statusanzeige über dem Spiel (nur Fenster-Vollbild)": "Status display over the game (windowed fullscreen only)",
    "Wortliste (Erkennungs-Hilfe)": "Word list (recognition aid)",
    "Fast-Treffer auf Item-Wörter einrasten (max. 1 Laut daneben)":
        "Snap near-misses to item words (max. 1 sound off)",
    "Addon-Ordner wählen …": "Choose addon folder …",
    "Automatisch suchen": "Search automatically",
    "heruntergeladen": "downloaded",
    "noch nicht heruntergeladen": "not downloaded yet",
    "%s  (ca. %d MB, %s)": "%s  (approx. %d MB, %s)",
    # Modelle
    "large-v3-turbo (Standard)": "large-v3-turbo (default)",
    "large-v3-turbo q8 (kompakt)": "large-v3-turbo q8 (compact)",
    "large-v3-turbo q5 (klein)": "large-v3-turbo q5 (small)",
    "Am genauesten für Koreanisch. Braucht ca. 2 GB RAM, 1–3 s pro Wort.":
        "Most accurate for Korean. Needs approx. 2 GB RAM, 1–3 s per word.",
    "Fast genauso genau, halb so groß.": "Almost as accurate, half the size.",
    "Etwas ungenauer, für schwächere PCs.": "Slightly less accurate, for weaker PCs.",
    "Älter und langsamer als turbo – nur zum Vergleich.": "Older and slower than turbo – for comparison only.",
    "Schnell, aber bei Koreanisch deutlich ungenauer.": "Fast, but much less accurate for Korean.",
    "Sehr schnell, nur zum Ausprobieren.": "Very fast, just for trying out.",
    "Unbekanntes Modell: %s": "Unknown model: %s",
    "Download abgebrochen": "Download cancelled",
    "Download unvollständig – bitte erneut versuchen.": "Download incomplete – please try again.",
    "Kein Modell geladen": "No model loaded",
    # --- Reiter Vorlesen ---
    "Markierst du in WoW ein koreanisches Wort und drückst Strg+C, liest die App es vor.\n"
    "Das klappt nach \"Zeit abgelaufen\" im Lern-Fenster und im Lexikon über \"Anhören\".":
        "If you select a Korean word in WoW and press Ctrl+C, the app reads it aloud.\n"
        "This works after \"time's up\" in the practice window and in the lexicon via \"Listen\".",
    "Vorlesen aktiv": "Read aloud enabled",
    "Stimme": "Voice",
    "(wird gesucht …)": "(searching …)",
    "Tempo": "Speed",
    "🔊 Stimme testen": "🔊 Test voice",
    "Stimmen neu suchen": "Search voices again",
    "Anleitung: Stimme Heami installieren": "Guide: install the Heami voice",
    "ANLEITUNG_Stimme_Heami.md": "GUIDE_Voice_Heami.md",
    "Vorgelesen über %s.": "Read aloud via %s.",
    "Automatisch (erste koreanische Stimme)": "Automatic (first Korean voice)",
    "Keine koreanische Stimme gefunden. Bitte die Anleitung unten befolgen.":
        "No Korean voice found. Please follow the guide below.",
    "✖ Noch keine koreanische Stimme installiert": "✖ No Korean voice installed yet",
    "Koreanische Stimme gefunden.": "Korean voice found.",
    "✓ Gefunden: %s": "✓ Found: %s",
    "Keine koreanische OneCore-Stimme gefunden": "No Korean OneCore voice found",
    "Nur unter Windows": "Windows only",
    "Keine koreanische SAPI-Stimme gefunden": "No Korean SAPI voice found",
    "Keine koreanische Stimme nutzbar.\n": "No usable Korean voice.\n",
    # --- Reiter Verlauf ---
    "Die letzten erkannten Wörter (nur in dieser Sitzung, wird nicht gespeichert):":
        "The last recognized words (this session only, not saved):",
    "Ausgewähltes erneut kopieren": "Copy selected again",
    "🔊 Ausgewähltes anhören": "🔊 Listen to selected",
    "'%s' wieder in der Zwischenablage.": "'%s' is back on the clipboard.",
    # --- Update ---
    "↑  Neue Version %s verfügbar – hier klicken zum Herunterladen":
        "↑  New version %s available – click here to download",
    # --- Einrichtungs-Assistent ---
    "Einrichtung – Talk that Talk": "Setup – Talk that Talk",
    "Talk that Talk – Einrichtung": "Talk that Talk – Setup",
    "Willkommen!": "Welcome!",
    "Die Sprach-App hört dir zu, wenn du im Addon ein koreanisches Item-Wort "
    "aussprichst, und liest Wörter vor. In drei kurzen Schritten ist alles bereit – "
    "die App erledigt das meiste selbst.":
        "The voice app listens when you say a Korean item word in the addon, and reads words aloud. "
        "Three short steps and everything is ready – the app does most of it by itself.",
    "1.  Addon finden\n2.  Spracherkennung herunterladen (einmalig)\n3.  Koreanische Stimme prüfen":
        "1.  Find the addon\n2.  Download speech recognition (once)\n3.  Check the Korean voice",
    "Schritt 1 von 3 · Addon finden": "Step 1 of 3 · Find the addon",
    "Das Addon „Talk that Talk“ installierst du wie gewohnt über CurseForge. "
    "Die App sucht es in deinem WoW-Ordner und liest nur seine Wortliste.":
        "Install the addon \"Talk that Talk\" as usual via CurseForge. "
        "The app looks for it in your WoW folder and only reads its word list.",
    "Ordner wählen …": "Choose folder …",
    "Addon bei CurseForge": "Addon on CurseForge",
    "Schritt 2 von 3 · Spracherkennung": "Step 2 of 3 · Speech recognition",
    "Einmalig werden ca. %d MB heruntergeladen. Danach läuft die Erkennung komplett auf deinem PC – "
    "ohne Internet. Du kannst schon weiterklicken, der Download läuft im Hintergrund weiter.":
        "Approx. %d MB are downloaded once. After that, recognition runs entirely on your PC – "
        "no internet needed. You can already click on, the download continues in the background.",
    "Erneut versuchen": "Try again",
    "Schritt 3 von 3 · Koreanische Stimme": "Step 3 of 3 · Korean voice",
    "Zum Vorlesen braucht Windows die koreanische Stimme „Heami“. Fehlt sie: Spracheinstellungen öffnen → "
    "„Sprache hinzufügen“ → Koreanisch (mit „Sprachausgabe“). Danach hier „Erneut prüfen“. "
    "Dieser Schritt ist freiwillig – die Spracherkennung funktioniert auch ohne.":
        "To read aloud, Windows needs the Korean voice \"Heami\". If it is missing: open the speech settings → "
        "\"Add a language\" → Korean (with \"Text-to-speech\"). Then click \"Check again\" here. "
        "This step is optional – speech recognition works without it.",
    "Windows-Spracheinstellungen": "Windows speech settings",
    "Erneut prüfen": "Check again",
    "🔊 Testen": "🔊 Test",
    "Fertig!": "Done!",
    "So geht's im Spiel: Im Lern-Fenster %s drücken, das Wort sprechen, dann Strg+V und "
    "Enter. Die Taste kannst du im Reiter „Spracherkennung“ ändern.":
        "In the game: press %s in the practice window, say the word, then Ctrl+V and Enter. "
        "You can change the key in the \"Speech recognition\" tab.",
    "Beim Hochfahren automatisch starten (im Infobereich)": "Start automatically with Windows (in the system tray)",
    "Diesen Assistenten findest du jederzeit wieder im Reiter „Einstellungen“.":
        "You can open this assistant again at any time in the \"Settings\" tab.",
    "Zurück": "Back",
    "Weiter": "Next",
    "Los geht's": "Let's go",
    # --- Verbindung zum Addon ---
    "nicht gefunden – im Reiter Spracherkennung wählen": "not found – choose it in the Speech recognition tab",
    "● Update nötig": "● Update needed",
    "⚠ Addon v%s ist zu alt für diese App – bitte das Addon über CurseForge aktualisieren.":
        "⚠ Addon v%s is too old for this app – please update the addon via CurseForge.",
    "⚠ Diese App ist zu alt für Addon v%s – bitte die neue App von GitHub installieren.":
        "⚠ This app is too old for addon v%s – please install the new app from GitHub.",
    "● Addon nicht gefunden": "● Addon not found",
    "nicht gefunden – im Reiter Spracherkennung den Addon-Ordner wählen":
        "not found – choose the addon folder in the Speech recognition tab",
    "● Addon gefunden": "● Addon found",
    "Addon v%s gefunden und passt zur App – noch keine Eingabe angekommen":
        "Addon v%s found and compatible with the app – no input received yet",
    "● Addon verbunden": "● Addon connected",
    "✓ verbunden – Addon v%s passt zur App, letzte Eingabe kam vor %s an (Stand: letztes /reload)":
        "✓ connected – addon v%s is compatible, last input arrived %s ago (as of the last /reload)",
    "%d T %d Std.": "%d d %d h",
    "%d Std. %d Min.": "%d h %d min",
    "%d Min.": "%d min",
    "%d Wörter geladen": "%d words loaded",
    "Fehler beim Laden": "Error while loading",
    "Wortliste nicht lesbar: %s": "Word list not readable: %s",
    "Ordner 'TalkThatTalk' im WoW-AddOns-Ordner wählen": "Choose the folder 'TalkThatTalk' in the WoW AddOns folder",
    "In diesem Ordner fehlt items_database.lua – bitte den Ordner 'TalkThatTalk' wählen.":
        "This folder has no items_database.lua – please choose the folder 'TalkThatTalk'.",
    "Nicht gefunden. Bitte über 'Addon-Ordner wählen …' auswählen.":
        "Not found. Please use 'Choose addon folder …'.",
    # --- Modell-Status ---
    "wird heruntergeladen (einmalig) …": "downloading (once) …",
    "wird geladen …": "loading …",
    "wird aufgewärmt …": "warming up …",
    "Dieses Modell ist schon aktiv.": "This model is already active.",
    "Modell ": "Model ",
    "%d von %d MB": "%d of %d MB",
    "Download: ": "Download: ",
    "bereit (%s)": "ready (%s)",
    "Bereit – drücke %s und sprich.": "Ready – press %s and speak.",
    "nicht bereit – %s (Internet prüfen, dann „Erneut versuchen“)":
        "not ready – %s (check your internet, then \"Try again\")",
    "Modell-Fehler: %s  (Internet prüfen und erneut 'Wechseln' drücken)":
        "Model error: %s  (check your internet and press 'Switch' again)",
    # --- Taste ---
    "Neue Taste": "New key",
    "Drücke jetzt die gewünschte Taste\n(z. B. F8, Shift+F8, Alt+F8, Strg+F8)":
        "Press the key you want now\n(e.g. F8, Shift+F8, Alt+F8, Ctrl+F8)",
    "Übernehmen": "Apply",
    "Gewählt:  %s\n\nÜbernehmen?": "Selected:  %s\n\nApply?",
    "Abbrechen": "Cancel",
    "Taste %s ist bereit.": "Key %s is ready.",
    "— nicht aktiv —": "— not active —",
    "Keine Taste angegeben.": "No key given.",
    "Ungültige Schreibweise: %s": "Invalid notation: %s",
    "Unbekannte Zusatztaste: %s": "Unknown modifier: %s",
    "Zusatztaste doppelt: %s": "Modifier used twice: %s",
    "Diese Taste wird nicht unterstützt: %s": "This key is not supported: %s",
    "Buchstaben und Ziffern gehen nur mit Strg, Shift oder Alt.": "Letters and digits only work with Ctrl, Shift or Alt.",
    "%s wird von Windows/WoW gebraucht und ist nicht erlaubt.": "%s is needed by Windows/WoW and is not allowed.",
    "Diese Taste wird nicht unterstützt.": "This key is not supported.",
    "Globale Tasten gibt es nur unter Windows.": "Global keys are only available on Windows.",
    "%s ist schon von einem anderen Programm belegt. Bitte eine andere Taste wählen.":
        "%s is already used by another program. Please choose a different key.",
    # --- Aufnahme / Ergebnis ---
    "Spracherkennung ist noch nicht bereit …": "Speech recognition is not ready yet …",
    "Nichts gehört": "Heard nothing",
    "Nicht verstanden": "Not understood",
    "Fehler: %s": "Error: %s",
    "Hört zu …": "Listening …",
    "🎙  Sprich jetzt …": "🎙  Speak now …",
    "Aufnahme endet automatisch": "Recording stops automatically",
    "Erkenne …": "Recognizing …",
    "Erkenne Sprache": "Recognizing speech",
    "  (Rohtext: %s)": "  (raw text: %s)",
    "TEST – ": "TEST – ",
    "%s%s – nochmal %s drücken.": "%s%s – press %s again.",
    "Nochmal %s drücken": "Press %s again",
    "  ·  eingerastet (gehört: %s)": "  ·  snapped (heard: %s)",
    "TEST – nicht kopiert.  Rohtext: %s  ·  %s\n%s": "TEST – not copied.  Raw text: %s  ·  %s\n%s",
    "Test · Warten %.1f s · Erkennung %.1f s": "Test · wait %.1f s · recognition %.1f s",
    "Test: '%s' – %s": "Test: '%s' – %s",
    "Strg+V, dann Enter": "Ctrl+V, then Enter",
    "%s   →   Strg+V, dann Enter": "%s   →   Ctrl+V, then Enter",
    "'%s' liegt in der Zwischenablage – in WoW Strg+V und Enter.": "'%s' is on the clipboard – in WoW press Ctrl+V and Enter.",
    "Zwischenablage war belegt – bitte nochmal versuchen.": "The clipboard was busy – please try again.",
    "✖  Fehler": "✖  Error",
    # --- Reiter Einstellungen ---
    "Darstellung": "Appearance",
    "Automatisch (wie Windows)": "Automatic (like Windows)",
    "Hell": "Light",
    "Dunkel": "Dark",
    "Klick auf X (Fenster schließen)": "Clicking X (closing the window)",
    "Im Infobereich (unten rechts neben der Uhr) läuft die App weiter: Taste und Vorlesen "
    "funktionieren. Doppelklick auf das Symbol öffnet das Fenster wieder.":
        "In the system tray (bottom right next to the clock) the app keeps running: the key and read-aloud "
        "keep working. Double-click the icon to open the window again.",
    "  (Infobereich nicht verfügbar – Baustein pystray fehlt.)": "  (System tray not available – pystray is missing.)",
    "Windows-Start": "Windows startup",
    "Über": "About",
    "Sprache": "Language",
    "Gilt nach einem Neustart der App.": "Takes effect after restarting the app.",
    "Fehlerbericht öffnen": "Open error report",
    "Mit Windows starten": "Start with Windows",
    "Bei Problemen: Diese Datei mitschicken.": "If something goes wrong: send this file along.",
    "Noch keine Fehler aufgezeichnet.": "No errors recorded yet.",
    "SHA256-Prüfung fehlgeschlagen – Datei verworfen, bitte erneut versuchen.": "Checksum (SHA256) failed – file discarded, please try again.",
    "%s %s · von %s": "%s %s · by %s",
    "Einrichtungs-Assistent erneut starten": "Run the setup assistant again",
    "Autostart eingeschaltet.": "Autostart turned on.",
    "Autostart ausgeschaltet.": "Autostart turned off.",
    "Autostart konnte nicht geändert werden.": "Autostart could not be changed.",
    # --- X / Infobereich ---
    "Fenster schließen": "Close window",
    "Was soll beim Klick auf X passieren?": "What should happen when you click X?",
    "Deine Wahl wird gespeichert. Ändern kannst du sie jederzeit im Reiter „Einstellungen“.":
        "Your choice is saved. You can change it at any time in the \"Settings\" tab.",
    "Läuft im Infobereich weiter": "Keeps running in the system tray",
    "Infobereich nicht verfügbar – App wurde in die Taskleiste minimiert.":
        "System tray not available – the app was minimized to the taskbar.",
}
