# -*- coding: utf-8 -*-
"""
Aussprache-Umschrift für Koreanisch.

Zwei Schritte: Erst wird der Text in seine gesprochene Form umgeschrieben (Laute ändern
sich, wenn zwei Silben aufeinandertreffen, z. B. 밀림 -> "millim"), dann nach der
offiziellen Revidierten Romanisierung (Tabellen unten) in lateinische Buchstaben.
Eigener Code – bewusst ohne die GPL-Bibliothek korean-romanizer, damit alles MIT bleibt.
Abgedeckte Lautregeln (innerhalb eines Wortes):
  1. ㄹ-Angleichung:   ㄴ+ㄹ / ㄹ+ㄴ        -> ㄹ+ㄹ      (신라 -> silla, 설날 -> seollal)
  2. ㄹ nach ㅁ/ㅇ:     ㅁ+ㄹ / ㅇ+ㄹ        -> ㅁ+ㄴ / ㅇ+ㄴ (종로 -> jongno)
  3. Nasalierung:       ㄱ/ㄷ/ㅂ vor ㄴ/ㅁ/ㄹ -> ㅇ/ㄴ/ㅁ  (국물 -> gungmul, 독립 -> dongnip)
  4. Behauchung:        ㄱ/ㄷ/ㅂ/ㅈ + ㅎ     -> ㅋ/ㅌ/ㅍ/ㅊ (조잡한 -> jojapan)
  5. Palatalisierung:   ㄷ/ㅌ + 이          -> 지/치     (같이 -> gachi)
Hinweis: Die offizielle Umschrift behält bei Hauptwörtern das h (축하 = chukha).
Weil dies eine AUSSPRACHEHILFE ist, verwenden wir die gesprochene Form (chuka).
"""

BASE = 0xAC00

# Anfangskonsonanten
I_G, I_N, I_D, I_R, I_M, I_B, I_S, I_O, I_J, I_CH, I_K, I_T, I_P, I_H = 0, 2, 3, 5, 6, 7, 9, 11, 12, 14, 15, 16, 17, 18
# Endkonsonanten
F_NONE, F_G, F_N, F_D, F_L, F_M, F_B, F_S, F_NG, F_J, F_T = 0, 1, 4, 7, 8, 16, 17, 19, 21, 22, 25
V_I = 20  # Vokal ㅣ

# Endkonsonanten, die wie ㄱ / ㄷ / ㅂ klingen (vereinfachte Gruppen)
K_GROUP = {1, 2, 3, 9, 24}               # ㄱ ㄲ ㄳ ㄺ ㅋ
T_GROUP = {7, 19, 20, 22, 23, 25}        # ㄷ ㅅ ㅆ ㅈ ㅊ ㅌ
P_GROUP = {17, 18, 26, 14}               # ㅂ ㅄ ㅍ ㄿ
N_GROUP = {4, 5}                         # ㄴ ㄵ


def _split(ch):
    code = ord(ch) - BASE
    if 0 <= code < 11172:
        return [code // 588, (code % 588) // 28, code % 28]
    return None


def _join(parts):
    return chr(BASE + parts[0] * 588 + parts[1] * 28 + parts[2])


F_NH, F_LH, F_H = 6, 15, 27   # ㄶ ㅀ ㅎ
I_SS = 10                      # ㅆ


def _fix_h_finals(chars):
    """
    ㄶ/ㅀ/ㅎ vor einem Mitlaut, Leerzeichen oder Wortende in die gesprochene Form
    umschreiben. Vor einem Selbstlaut (ㅇ, z. B. 많은) regelt das die Bindung unten.
    """
    for i in range(len(chars)):
        a = _split(chars[i])
        if not a or a[2] not in (F_NH, F_LH, F_H):
            continue
        b = _split(chars[i + 1]) if i + 1 < len(chars) else None
        if b and b[0] == I_O:
            continue  # vor Selbstlaut: siehe LIAISON
        # ㄶ -> ㄴ, ㅀ -> ㄹ; ㅎ verstummt (vor ㄴ wird es zu ㄴ: 놓는 -> 논는)
        a[2] = {F_NH: F_N, F_LH: F_L}.get(a[2], F_N if b and b[0] == I_N else F_NONE)
        if b:
            # ㅎ verschmilzt mit dem nächsten Laut: ㄱ->ㅋ, ㄷ->ㅌ, ㅈ->ㅊ, ㅅ->ㅆ
            b[0] = {I_G: I_K, I_D: I_T, I_J: I_CH, I_S: I_SS}.get(b[0], b[0])
            chars[i + 1] = _join(b)
        chars[i] = _join(a)


def to_pronunciation(text: str) -> str:
    """Schreibt koreanischen Text in die gesprochene Form um (nur innerhalb von Wörtern)."""
    chars = list(text)
    _fix_h_finals(chars)
    for i in range(len(chars) - 1):
        a, b = _split(chars[i]), _split(chars[i + 1])
        if not a or not b:
            continue  # Leerzeichen, Satzzeichen, Zahlen: keine Regel über Wortgrenzen
        fin, ini = a[2], b[0]

        # 5. Palatalisierung: ㄷ/ㅌ + 이
        if ini == I_O and b[1] == V_I and fin in (F_D, F_T):
            b[0] = I_J if fin == F_D else I_CH
            a[2] = F_NONE

        # 4. Behauchung: ㄱ/ㄷ/ㅂ/ㅈ + ㅎ
        elif ini == I_H and fin in (F_G, F_D, F_B, F_J, F_S):
            b[0] = {F_G: I_K, F_D: I_T, F_S: I_T, F_B: I_P, F_J: I_CH}[fin]
            a[2] = F_NONE

        else:
            # 1./2. Regeln mit ㄹ
            if ini == I_R:
                if fin in N_GROUP:
                    a[2] = F_L                       # ㄴ+ㄹ -> ㄹ+ㄹ
                elif fin in (F_M, F_NG):
                    b[0] = I_N                       # ㅁ/ㅇ+ㄹ -> ㅁ/ㅇ+ㄴ
                elif fin in K_GROUP or fin in T_GROUP or fin in P_GROUP:
                    b[0] = I_N                       # ㄱ+ㄹ -> ㄱ+ㄴ (dann Nasalierung)
            elif ini == I_N and fin == F_L:
                b[0] = I_R                           # ㄹ+ㄴ -> ㄹ+ㄹ

            # 3. Nasalierung
            if b[0] in (I_N, I_M):
                if fin in K_GROUP:
                    a[2] = F_NG
                elif fin in T_GROUP:
                    a[2] = F_N
                elif fin in P_GROUP:
                    a[2] = F_M

        chars[i], chars[i + 1] = _join(a), _join(b)
    return "".join(chars)


# Revidierte Romanisierung des Koreanischen (Tabellen in Unicode-Reihenfolge)
INITIAL = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"]
VOWEL = ["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo",
         "u", "wo", "we", "wi", "yu", "eu", "ui", "i"]
# Endkonsonant vor Mitlaut oder Wortende (7 Grundlaute)
FINAL = ["", "k", "k", "k", "n", "n", "n", "t", "l", "k", "m", "l", "l", "l",
         "p", "l", "m", "p", "p", "t", "t", "ng", "t", "t", "k", "t", "p", "t"]
# Endkonsonant vor Selbstlaut (nächste Silbe beginnt mit ㅇ): (bleibt, rutscht als Anfangslaut nach)
# None = ㅎ verstummt (좋아 -> joa); ㅇ (21) rutscht nie.
LIAISON = {
    1: ("", 0), 2: ("", 1), 3: ("k", 9), 4: ("", 2), 5: ("n", 12), 6: ("", 2), 7: ("", 3), 8: ("", 5),
    9: ("l", 0), 10: ("l", 6), 11: ("l", 7), 12: ("l", 10), 13: ("l", 16), 14: ("l", 17), 15: ("", 5),
    16: ("", 6), 17: ("", 7), 18: ("p", 9), 19: ("", 9), 20: ("", 10), 22: ("", 12), 23: ("", 14),
    24: ("", 15), 25: ("", 16), 26: ("", 17), 27: ("", None),
}


def _romanize_pronounced(text):
    out = []
    parts = [_split(ch) for ch in text]
    carry = None                                   # Anfangslaut, der aus der Silbe davor nachrutscht
    for i, ch in enumerate(text):
        p = parts[i]
        if not p:
            out.append(ch)                         # Leerzeichen, Zahlen, lateinische Buchstaben
            carry = None
            continue
        ini, vow, fin = p
        if carry is not None and ini == I_O:
            out.append(INITIAL[carry] if carry != -1 else "")
        else:
            out.append(INITIAL[ini])
        out.append(VOWEL[vow])
        nxt = parts[i + 1] if i + 1 < len(text) else None
        carry = None
        if fin and nxt and nxt[0] == I_O and fin in LIAISON:
            stay, moved = LIAISON[fin]
            out.append(stay)
            carry = -1 if moved is None else moved
        else:
            out.append(FINAL[fin])
    return "".join(out).replace("lr", "ll")      # ㄹ+ㄹ wird "ll" gesprochen und geschrieben


def romanize(text: str):
    """Aussprache-Umschrift: erst Lautregeln, dann Revidierte Romanisierung. None bei Fehler."""
    try:
        return _romanize_pronounced(to_pronunciation(text))
    except Exception:  # noqa: BLE001 – nie abstürzen, Aufrufer zeigt dann nichts an
        return None
