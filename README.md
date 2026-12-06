# Talk that Talk – Companion App

Optional voice helper for the WoW Forever addon **[Talk that Talk – Learn languages](https://www.curseforge.com/wow/addons/talk-that-talk-learn-languages)**.
Say the Korean word into your microphone and the app types it for you. The addon
also works without the app – then you simply type the words yourself.

**Languages:** Korean (available) · more languages planned.

**[⬇ Download the latest version](../../releases/latest)** (`TalkThatTalk-Setup.exe`, Windows 10/11)

🇩🇪 Deutsche Anleitung: [LIESMICH.md](LIESMICH.md)

---

## What the app does – and what it doesn't

| The app … | The app does NOT … |
|---|---|
| only listens **after** you press the key | read WoW's memory |
| recognizes speech **on your PC** (offline) | press keys or click in WoW |
| puts the word on the **clipboard** | switch to the WoW window |
| reads copied Korean words aloud | send any recordings to the internet |

You always paste (**Ctrl+V**) and send (**Enter**) yourself, so every key press in WoW stays yours.

## Installation

Requirement: the addon **Talk that Talk** is installed via **[CurseForge](https://www.curseforge.com/wow/addons/talk-that-talk-learn-languages)**.

1. Download **TalkThatTalk-Setup.exe** from [Releases](../../releases/latest).
2. Run it. No administrator rights needed. It installs to
   `%LOCALAPPDATA%\Programs\Talk that Talk`.
3. On first start a **setup assistant** guides you through everything: find the
   addon → download speech recognition (**about 1.5 GB**, once) → check the Korean voice.
   After that the app works offline.

**Windows shows "Windows protected your PC"?** The app is not signed with a paid
certificate. Click **More info** → **Run anyway**. The app is built publicly
from this source code (tab *Actions*).

**Updates:** The app shows a banner when a new version is available. Just install the
new setup over the old one. If app and addon don't match, both tell you which one to update.

**Uninstall:** Windows Settings → Apps → "Talk that Talk Companion".

## Usage

1. Start the app (it runs in the background, also from the system tray).
2. In WoW the practice window appears.
3. Press **F8** (no need to leave WoW) and say the word. Either tap F8 and stop
   talking (the app stops after a short pause), or hold F8 while talking.
4. The recognized word appears at the top of the screen.
5. In WoW: **Ctrl+V**, then **Enter**.

Read-aloud needs the free Windows voice "Heami": see [GUIDE_Voice_Heami.md](GUIDE_Voice_Heami.md).

## Problems?

Settings → **Open error report** opens `error.log`. Please attach it when you
[open an issue](../../issues).

## Building from source

The Windows build runs automatically on GitHub Actions
([build.yml](.github/workflows/build.yml)): tests → PyInstaller → self-test →
Inno Setup installer. Publishing a release attaches the setup file to it.

Local run: Python 3.12, `pip install -r requirements.txt`, then `python ttt_companion.py`.
Tests: `python tests/test_logic.py`.

## License

[MIT](LICENSE). The Windows build bundles third-party libraries under their own
licenses (MIT, BSD, LGPL, MPL). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Speech recognition: [whisper.cpp](https://github.com/ggml-org/whisper.cpp) models
from <https://huggingface.co/ggerganov/whisper.cpp> (MIT).
This app was developed with the help of AI (Claude).
