# -*- coding: utf-8 -*-
"""Wortliste aus dem Addon + Aufräumen des erkannten Textes.

Die Wortliste (items_database.lua) dient nur als HILFE: Hat Whisper ein Wort
fast richtig erkannt (höchstens 1 Laut daneben, z. B. weil zwei Schreibweisen
gleich klingen), wird es auf das passende Item-Wort "eingerastet".
Die eigentliche Prüfung (richtig/falsch) macht weiterhin das Addon selbst.
Die Laut-Zerlegung ist 1:1 dieselbe wie in Matcher.lua des Addons.
"""
import glob
import os
import re
from .i18n import T

# Gleiche Laut-Tabellen wie im Addon (Matcher.lua)
LEADS = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"]
TAILS = [
    ["g"], ["kk"], ["g", "s"], ["n"], ["n", "j"], ["n", "h"], ["d"], ["r"],
    ["r", "g"], ["r", "m"], ["r", "b"], ["r", "s"], ["r", "t"], ["r", "p"], ["r", "h"],
    ["m"], ["b"], ["b", "s"], ["s"], ["ss"], ["ng"], ["j"], ["ch"], ["k"], ["t"], ["p"], ["h"],
]

# Typische Whisper-"Halluzinationen" bei kurzen/leisen Aufnahmen (aus Videountertiteln gelernt)
HALLUCINATIONS = {
    "감사합니다", "시청해주셔서감사합니다", "시청해주셔서고맙습니다", "구독과좋아요",
    "구독과좋아요부탁드립니다", "좋아요와구독부탁드립니다", "다음영상에서만나요", "안녕하세요",
    "네", "아", "음", "어",
}


def is_hangul(ch):
    return 0xAC00 <= ord(ch) <= 0xD7A3


def has_hangul(text):
    return any(is_hangul(c) for c in text or "")


def jamo(text):
    tokens = []
    for ch in text or "":
        cp = ord(ch)
        if 0xAC00 <= cp <= 0xD7A3:
            s = cp - 0xAC00
            lead, vowel, tail = s // 588, (s % 588) // 28, s % 28
            if LEADS[lead]:
                tokens.append("C:" + LEADS[lead])
            tokens.append("V:%d" % vowel)
            if tail:
                tokens.extend("C:" + t for t in TAILS[tail - 1])
        elif "0" <= ch <= "9":
            tokens.append("D%d" % cp)
    return tokens


def distance(a, b):
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def clean(text):
    """Satzzeichen weg, nur koreanische Silben, Ziffern und Leerzeichen behalten."""
    text = (text or "").replace("\u200b", "")
    text = "".join(c if (is_hangul(c) or c.isdigit() or c == " ") else " " for c in text)
    return re.sub(r"\s+", " ", text).strip()


def is_hallucination(text):
    return text.replace(" ", "") in HALLUCINATIONS


# ---------------------------------------------------------------------------
# Wortliste laden
# ---------------------------------------------------------------------------
_KO_RE = re.compile(r'\bko\s*=\s*"((?:[^"\\]|\\.)*)"')
_ROM_RE = re.compile(r'\bko_rom\s*=\s*"((?:[^"\\]|\\.)*)"')
_ID_RE = re.compile(r'\[(\d+)\]\s*=\s*\{')


def parse_database(lua_text):
    """items_database.lua -> {koreanisches Wort: Umschrift}. Liest nur Text, führt nichts aus."""
    words = {}
    for line_match in _ID_RE.finditer(lua_text):
        start = line_match.end()
        end = lua_text.find("\n", start)
        chunk = lua_text[start: end if end != -1 else None]
        ko = _KO_RE.search(chunk)
        if not ko:
            continue
        rom = _ROM_RE.search(chunk)
        word = ko.group(1).strip()
        if has_hangul(word):
            words[word] = rom.group(1) if rom else ""
    return words


def guess_addon_dirs():
    """Sucht typische WoW-Installationsordner nach dem Addon (nur Dateinamen, kein Spiel-Speicher)."""
    found = []
    patterns = [
        r"%s:\Program Files (x86)\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
        r"%s:\Program Files\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
        r"%s:\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
        r"%s:\Games\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
        r"%s:\Spiele\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
        r"%s:\Battle.net\World of Warcraft\*\Interface\AddOns\TalkThatTalk",
    ]
    import string
    # Alle vorhandenen Laufwerke durchsuchen (z. B. auch W:\World of Warcraft\_forever_)
    drives = [d for d in string.ascii_uppercase if os.path.exists("%s:\\" % d)]
    for drive in drives:
        for pat in patterns:
            for path in glob.glob(pat % drive):
                if os.path.isfile(os.path.join(path, "items_database.lua")):
                    found.append(path)
    return found


_VERSION_RE = re.compile(r"^##\s*Version:\s*(\S+)", re.M)
_LAST_INPUT_RE = re.compile(r'\["lastAppInput"\]\s*=\s*(\d+)')
_PROTOCOL_RE = re.compile(r"^##\s*X-Companion-Protocol:\s*(\d+)", re.M)


def addon_link(addon_dir):
    """Liest NUR Dateien des Addons: Version aus der .toc und den Zeitpunkt, an dem das
    Addon zuletzt eine App-Eingabe empfangen hat (aus seinem Speicherstand im WTF-Ordner).
    Gibt (Version oder None, Unix-Zeit oder None, Schnittstellen-Nummer) zurück.
    Addons ohne "## X-Companion-Protocol" (Stand vor der Veröffentlichung) zählen als 1.
    shortcut: WoW schreibt den Speicherstand nur bei /reload oder Ausloggen – der Wert kann älter sein."""
    version = last = None
    try:
        with open(os.path.join(addon_dir, "TalkThatTalk.toc"), "r", encoding="utf-8") as fh:
            toc = fh.read()
        m = _VERSION_RE.search(toc)
        version = m.group(1) if m else None
        p = _PROTOCOL_RE.search(toc)
        protocol = int(p.group(1)) if p else 1
    except OSError:
        return None, None, None
    # ...\Interface\AddOns\TalkThatTalk -> Spielordner -> WTF\Account\<Konto>\SavedVariables
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(addon_dir))))
    for path in glob.glob(os.path.join(root, "WTF", "Account", "*", "SavedVariables", "TalkThatTalk.lua")):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                m = _LAST_INPUT_RE.search(fh.read())
        except OSError:
            continue
        if m:
            last = max(last or 0, int(m.group(1)))
    return version, last, protocol


def format_ago(seconds):
    """Sekunden -> '4 T 16 Std.' / '2 Std. 5 Min.' / '7 Min.' / '42 s' (wie im Addon)."""
    s = max(0, int(seconds))
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    if d:
        return T("%d T %d Std.") % (d, h)
    if h:
        return T("%d Std. %d Min.") % (h, m)
    if m:
        return T("%d Min.") % m
    return "%d s" % s


class Vocabulary:
    def __init__(self):
        self.words = {}          # Wort -> Umschrift
        self._tokens = {}        # Wort -> Laut-Liste
        self.source = ""

    def load_dir(self, addon_dir):
        path = os.path.join(addon_dir or "", "items_database.lua")
        with open(path, "r", encoding="utf-8") as fh:
            self.load_text(fh.read())
        self.source = path
        return len(self.words)

    def load_text(self, lua_text):
        self.words = parse_database(lua_text)
        self._tokens = {w: jamo(w) for w in self.words}

    def romanization(self, word):
        return self.words.get(word, "")

    def snap(self, text):
        """Fast-Treffer auf ein Item-Wort einrasten.

        Gibt (Ergebnis, eingerastet?) zurück. Eingerastet wird nur, wenn
        * genau 1 Laut abweicht,
        * das Wort lang genug ist (mind. 4 Laute) und
        * kein zweites Item genauso nah ist (sonst wäre es geraten).
        """
        if not self.words or not text:
            return text, False
        got = jamo(text)
        if not got:
            return text, False
        best, best_words = None, []
        for word, want in self._tokens.items():
            if abs(len(want) - len(got)) > 1:
                continue
            d = distance(got, want)
            if best is None or d < best:
                best, best_words = d, [word]
            elif d == best:
                best_words.append(word)
        if best == 0:
            # Klingt exakt wie ein Item -> Schreibweise aus der Datenbank übernehmen
            return best_words[0], best_words[0] != text
        if best == 1 and len(best_words) == 1 and len(got) >= 4:
            return best_words[0], True
        return text, False
