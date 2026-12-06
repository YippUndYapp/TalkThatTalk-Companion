# Talk that Talk – Sprach-App

Die Sprach-App ist ein **freiwilliger Helfer** für das WoW-Forever-Addon
**Talk that Talk – Learn languages**. Du sprichst das koreanische Wort ins
Mikrofon, die App schreibt es für dich auf. Das Addon funktioniert auch ohne
App – dann tippst du die Wörter selbst.

Version 1.0.0 · von Yipp und Yapp

---

## Was die App macht – und was nicht

| Die App …                                           | Die App … NICHT                                  |
|-----------------------------------------------------|--------------------------------------------------|
| hört nur zu, **nachdem** du die Taste gedrückt hast | liest **nie** den Speicher von WoW               |
| erkennt die Sprache **auf deinem PC** (offline)     | drückt **nie** Tasten und klickt **nie** in WoW  |
| legt das Wort in die **Zwischenablage**             | wechselt **nie** ins WoW-Fenster                 |
| liest kopierte koreanische Wörter vor               | schickt **keine** Aufnahmen ins Internet         |

Das Einfügen (**Strg+V**) und Abschicken (**Enter**) machst **immer du selbst**.
So bleibt jeder Tastendruck in WoW deiner – genau wie es Blizzard verlangt.

---

## Installation

Voraussetzung: Das Addon **Talk that Talk** ist über **[CurseForge](https://www.curseforge.com/wow/addons/talk-that-talk-learn-languages)** installiert.

1. Auf GitHub unter **Releases** die Datei **TalkThatTalk-Setup.exe** herunterladen.
2. Doppelklicken und dem Setup folgen. Vorgeschlagener Ordner:
   `C:\Users\<Name>\AppData\Local\Programs\Talk that Talk` (änderbar,
   keine Administrator-Rechte nötig). Startmenü-Eintrag kommt automatisch,
   ein Desktop-Symbol auf Wunsch.
3. **Beim ersten Start** führt ein **Einrichtungs-Assistent** durch alles:
   Addon im WoW-Ordner finden → Spracherkennung herunterladen (**ca. 1,5 GB**,
   einmalig, mit Fortschrittsbalken) → koreanische Stimme prüfen.
   Danach braucht die App kein Internet mehr.
4. Fertig, wenn bei **Spracherkennung** „bereit" steht.

**Passen App und Addon zusammen?** Im Reiter **Start** steht bei „Verbindung zum Addon“ „passt zur App“. Ist eines von beiden zu alt, steht dort (und im Addon im Chat und in den Einstellungen), was aktualisiert werden muss: das Addon über CurseForge oder die App über GitHub.

**Neue Version?** Die App zeigt oben ein blaues Banner, sobald es auf GitHub eine
neuere Version gibt. Einfach das neue Setup über die alte Version installieren.

**Deinstallieren:** Windows-Einstellungen → Apps → „Talk that Talk Companion".
Der Autostart-Eintrag wird mit entfernt; Einstellungen und Spracherkennung auf Wunsch auch.

### Warnung von Windows oder dem Virenscanner?

Die App ist neu und (noch) nicht mit einem teuren Zertifikat signiert. Darum
kann Folgendes passieren – das ist ein **bekannter Fehlalarm** bei Programmen,
die mit Python/PyInstaller gebaut werden:

- **„Der Computer wurde durch Windows geschützt" (SmartScreen):**
  auf **Weitere Informationen** → **Trotzdem ausführen** klicken.
- **Virenscanner meldet die Datei:** Die App wird öffentlich und nachvollziehbar
  auf GitHub gebaut (Reiter *Actions*). Du kannst den Fehlalarm bei Microsoft
  melden: <https://www.microsoft.com/wdsi/filesubmission> („Software developer" →
  „Incorrectly detected as malware").
- Lade die App **nur** von der offiziellen GitHub-Seite bzw. CurseForge-Seite.

---

## Nur zum Testen: direkt aus dem Quellcode starten (ohne GitHub)

Im Ordner `CompanionApp` die Datei **Sprach-App_Test_starten.bat**
doppelklicken. Sie richtet beim ersten Mal ein eigenes Python 3.12 im
Unterordner `_testumgebung` ein (dein normales Python bleibt unberührt),
installiert alles Nötige und startet die App. Ab dem zweiten Mal startet die
App sofort. Das schwarze Fenster dabei offen lassen.

---

## Benutzung

1. Sprach-App starten (sie muss im Hintergrund laufen).
2. WoW im Modus **Fenster-Vollbild** spielen (sonst ist die kleine
   Statusanzeige nicht über dem Spiel zu sehen – funktionieren tut es trotzdem).
3. In WoW erscheint das Lern-Fenster.
4. **F8** drücken (kurzer hoher Ton) und das Wort sprechen – du musst dafür
   **nicht** aus WoW herauswechseln, F8 funktioniert direkt im Spiel.
5. Entweder:
   - **F8 kurz drücken**, sprechen, kurz still sein → die App hört nach
     ca. 0,5 s Pause von selbst auf (tiefer Ton), **oder**
   - **F8 gedrückt halten**, sprechen, **loslassen** → sofort fertig
     (am schnellsten, gut bei lauter Spielmusik).
6. Oben am Bildschirm erscheint das erkannte Wort.
7. In WoW: **Strg+V**, dann **Enter**.

Tipps:
- Nochmal **F8** während der Aufnahme = sofort beenden.
- Im Addon gibt es bei aktiver Sprach-App automatisch **+10 s** pro Wort, und
  nach „Nicht ganz – versuch's nochmal!" bleiben mindestens **8 s** (2× pro Wort).
- Deutlich und in normalem Tempo sprechen. Vorher kurz Luft holen, dann sprechen.
- Im Lern-Fenster unten links steht „Sprach-App: aktiv", sobald das Addon ein
  Wort von der App bekommen hat.

---

## Einstellungen (Reiter „Spracherkennung")

**Taste zum Sprechen** – Standard **F8**. Mit **Ändern …** kannst du jede
F-Taste wählen, auch mit **Shift**, **Alt** oder **Strg** (z. B. Shift+F8).
Die Tasten werden sauber getrennt: Ist Shift+F8 eingestellt, löst das bloße F8
**nicht** aus – und umgekehrt. Die gewählte Taste kommt in WoW nicht mehr an
(damit sie dort nicht aus Versehen etwas anderes auslöst).

**Erkennungs-Modell** – Standard **large-v3-turbo** (am genauesten für
Koreanisch). Auswählen → **Wechseln**. Ist das Modell noch nicht da, wird es
heruntergeladen.

| Modell                 | Größe    | Wann?                                   |
|------------------------|----------|-----------------------------------------|
| large-v3-turbo         | 1,5 GB   | Standard, beste Genauigkeit             |
| large-v3-turbo q8      | 0,8 GB   | fast genauso gut, halb so groß          |
| large-v3-turbo q5      | 0,55 GB  | für schwächere PCs                      |
| medium / small / base  | 0,15–1,5 GB | nur zum Vergleichen                  |

**Test-Modus** – Haken setzen, dann F8 (oder **Testaufnahme starten**). Die App
zeigt den Rohtext und getrennte Zeiten – *gesprochen*, *Warten bis
Aufnahme-Ende*, *Erkennung*, *gesamt ab Tastendruck* –, **ohne** etwas in die
Zwischenablage zu legen. Gut zum Vergleichen von Modellen und Mikrofon.

**Schnell-Modus** (Standard an) – Whisper rechnet nur so lange, wie du
gesprochen hast, statt immer 30 Sekunden. Spürbar schneller. Falls die
Erkennung damit schlechter wird: im Test-Modus aus- und einschalten und vergleichen.

**Mikrofon** – Mikrofon auswählen; **Stille bis Aufnahme-Ende** (Standard 0,5 s);
**Empfindlichkeit** (kleiner = reagiert auf leisere Stimme).

**Wortliste** – Die App liest die Wortliste aus dem Addon-Ordner
(`…\Interface\AddOns\TalkThatTalk\items_database.lua`), um fast richtig
erkannte Wörter (höchstens 1 Laut daneben) auf das passende Item-Wort
einzurasten. Ob deine Antwort **richtig** ist, entscheidet weiterhin das Addon.
Wird der Ordner nicht automatisch gefunden: **Addon-Ordner wählen …**.

**Verbindung zum Addon** – Oben rechts im Fenster und im Reiter „Start“ steht,
ob das Addon gefunden wurde (grün = verbunden, gelb = gefunden, aber noch keine
Eingabe angekommen, rot = nicht gefunden). Dafür liest die App **nur lesend**
die `.toc` des Addons und seinen Speicherstand
(`…\WTF\Account\<Konto>\SavedVariables\TalkThatTalk.lua`). WoW schreibt diese
Datei nur bei `/reload` oder beim Ausloggen – die Zeitangabe zeigt also den Stand
von dann.

---

## Reiter „Einstellungen"

**Darstellung** – *Automatisch (wie Windows)* (Standard), *Hell* oder *Dunkel*.
„Automatisch“ folgt der Windows-Einstellung für Apps, auch wenn du sie umstellst,
während die App läuft.

**Klick auf X** – Beim ersten Klick auf X fragt die App, ob sie sich **beenden**
oder in den **Infobereich** (unten rechts neben der Uhr) **minimieren** soll.
Die Wahl wird gespeichert und lässt sich hier jederzeit ändern. Im Infobereich
läuft die App weiter (Taste und Vorlesen funktionieren). Doppelklick auf das
Symbol öffnet das Fenster, Rechtsklick → **Beenden** schließt die App.
Im Rechtsklick-Menü lassen sich außerdem **Vorlesen**, **Darstellung**,
**Klick auf X** und **Mit Windows starten** direkt umstellen.

**Windows-Start** – Startet die App beim Anmelden automatisch, direkt im
Infobereich. Dafür legt die App einen Eintrag nur für deinen Benutzer an
(`HKEY_CURRENT_USER\…\Run`, keine Admin-Rechte). Häkchen weg = Eintrag gelöscht.
Wichtig vor dem Löschen oder Verschieben der App: Häkchen vorher entfernen.

**Über** – Versionsnummer, Einrichtungs-Assistent erneut starten und
**Fehlerbericht öffnen**: Die App schreibt jeden Fehler in `error.log`.
Bei Problemen diese Datei mitschicken.

---

## Vorlesen (Reiter „Vorlesen")

Siehe **ANLEITUNG_Stimme_Heami.md** – dort steht, wie du die kostenlose
koreanische Windows-Stimme installierst und wie das Vorlesen in WoW klappt.

---

## Probleme?

| Problem | Lösung |
|---|---|
| „F8 ist schon von einem anderen Programm belegt" | Andere Taste wählen (z. B. Shift+F8) oder das andere Programm (z. B. Aufnahme-Software) umstellen. |
| „Nichts gehört" | Richtiges Mikrofon gewählt? Empfindlichkeit kleiner stellen. |
| Wort falsch erkannt | Langsamer und deutlicher sprechen; Test-Modus nutzen; Modell large-v3-turbo nehmen. |
| Erkennung sehr langsam | Modell **large-v3-turbo q5** wählen. |
| Download bricht ab | Nochmal **Wechseln** drücken – der Download macht dort weiter, wo er aufgehört hat. |
| „SHA256-Prüfung fehlgeschlagen" | Die Datei kam beschädigt an und wurde gelöscht. Einfach nochmal laden. |
| Etwas anderes geht nicht | Einstellungen → **Fehlerbericht öffnen** und die Datei mitschicken. |
| Statusanzeige nicht sichtbar | WoW auf **Fenster-Vollbild** stellen (Systemeinstellungen → Grafik → Anzeigemodus). |

Gespeichert wird:
- Einstellungen: `%APPDATA%\TalkThatTalkCompanion\settings.json`
- Fehlerbericht: `%APPDATA%\TalkThatTalkCompanion\error.log`
- Modelle: `%LOCALAPPDATA%\TalkThatTalkCompanion\models`

Zum vollständigen Entfernen: App-Ordner und diese beiden Ordner löschen.

---

## Technik (für Neugierige)

- Spracherkennung: [whisper.cpp](https://github.com/ggml-org/whisper.cpp) über
  [pywhispercpp](https://github.com/absadiki/pywhispercpp), Modelle von
  <https://huggingface.co/ggerganov/whisper.cpp> (MIT-Lizenz).
- Vorlesen: Windows-Sprachausgabe (OneCore bzw. SAPI5).
- Diese App wurde mit Unterstützung von KI (Claude) entwickelt.
