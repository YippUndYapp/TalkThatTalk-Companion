# Die .exe auf GitHub bauen lassen (einmalig einrichten)

Du musst auf deinem PC **nichts** installieren. GitHub baut die App auf
einem eigenen Windows-Rechner (mit Python 3.12) und gibt dir eine fertige Setup-Datei (TalkThatTalk-Setup.exe).

## 1. GitHub-Konto und neues Projekt

1. Auf <https://github.com> anmelden (oder kostenloses Konto erstellen).
2. Oben rechts **+** → **New repository**.
3. **Repository name:** `TalkThatTalk-Companion`
4. **Public** auswählen (dann ist das Bauen kostenlos und jeder kann den Code prüfen).
5. **Create repository** klicken.

## 2. Dateien hochladen

1. Auf der neuen Seite auf **uploading an existing file** klicken.
2. Den **Inhalt** des Ordners `CompanionApp` (nicht den Ordner selbst)
   ins Browserfenster ziehen – also `ttt_companion.py`, `ttt_app`, `tests`,
   `assets`, `installer`, `requirements.txt`, `ttt_companion.spec`, `version_info.txt`,
   die `.md`-Dateien.
3. **Achtung:** Der Ordner `.github` ist bei Windows oft unsichtbar und wird beim
   Ziehen manchmal nicht mitgenommen. Prüfe nach dem Hochladen, ob er da ist.
   Falls nicht:
   - **Add file** → **Create new file**
   - Als Name genau `.github/workflows/build.yml` eintippen
   - Den Inhalt der Datei `build.yml` hineinkopieren
4. Unten **Commit changes** klicken.

## 3. Bauen starten

1. Oben auf den Reiter **Actions** klicken.
2. Falls gefragt: **I understand my workflows, go ahead and enable them**.
3. Links **Sprach-App bauen** → rechts **Run workflow** → grüner Knopf **Run workflow**.
4. Ca. 10–15 Minuten warten. Ein grüner Haken = fertig. Rotes X = Fehler
   (dann draufklicken und mir den Text vom roten Schritt schicken).

## 4. Fertige App herunterladen

1. Auf den fertigen Lauf (grüner Haken) klicken.
2. Ganz unten bei **Artifacts**: **TalkThatTalk-Setup** herunterladen.
3. GitHub packt das in eine ZIP. Entpacken → **TalkThatTalk-Setup.exe** starten.

## 5. Später: Version für andere veröffentlichen

1. Rechts auf **Releases** → **Create a new release**.
2. **Choose a tag** → `v0.2.0` eintippen → **Create new tag**.
3. **Publish release**. GitHub baut automatisch und hängt **TalkThatTalk-Setup.exe** an das Release an.
   Die Nummer im Tag muss zur Version in der App passen (`ttt_app/__init__.py`),
   sonst zeigt der Update-Hinweis falsch an.
