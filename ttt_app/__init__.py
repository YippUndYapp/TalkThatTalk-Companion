# -*- coding: utf-8 -*-
"""Talk that Talk – Sprach-App (Companion App) für das WoW-Forever-Addon.

SICHERHEITS-RAHMEN (strikt eingehalten, siehe LIESMICH.md):
  * kein Lesen des WoW-Speichers
  * keine Tastendrücke oder Klicks in WoW
  * kein Wechsel ins WoW-Fenster (die App holt sich auch selbst nie den Fokus)
  * Kommunikation mit dem Addon ausschließlich über die Zwischenablage
"""

from .i18n import T  # noqa: E402  (Sprache der App, siehe i18n.py)

APP_NAME = T("Talk that Talk – Sprach-App")
APP_VERSION = "0.2.8"
APP_AUTHOR = "Yipp und Yapp"

# Unsichtbares Zeichen (Zero Width Space, U+200B). Das Addon erkennt daran,
# dass der eingefügte Text von der App kommt (Mikrofon-Anzeige "aktiv").
# Schnittstellen-Nummer zwischen App und Addon. Nur erhöhen, wenn sich das Zusammenspiel
# ändert (nicht bei neuen Wörtern/Sprachen). Muss zu "## X-Companion-Protocol" in der
# TalkThatTalk.toc passen. Das Addon erkennt sie an der Anzahl der Marker-Zeichen.
PROTOCOL = 1
APP_MARKER = "​" * PROTOCOL
