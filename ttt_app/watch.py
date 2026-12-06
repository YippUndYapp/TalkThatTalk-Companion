# -*- coding: utf-8 -*-
"""Beobachtet die Zwischenablage für die Vorlese-Funktion.

Wenn der Spieler in WoW ein koreanisches Wort markiert und Strg+C drückt
(z. B. nach "Zeit abgelaufen" oder im Lexikon über "Anhören"), liest die App
es mit der Stimme Heami vor.

Nicht vorgelesen wird:
  * was die App selbst in die Zwischenablage gelegt hat (unsichtbares Zeichen)
  * Text ohne koreanische Silben
  * sehr lange Texte (Einstellung "max. Länge")
"""
from . import APP_MARKER, vocab


def text_to_read(text, max_len=60):
    """Gibt den vorzulesenden Text zurück – oder None."""
    if not text or APP_MARKER in text:
        return None
    cleaned = vocab.clean(text)
    if not vocab.has_hangul(cleaned):
        return None
    if len(cleaned) > max_len:
        return None
    return cleaned


class ClipboardWatcher:
    def __init__(self, get_seq, get_text):
        self.get_seq = get_seq
        self.get_text = get_text
        self.last_seq = get_seq()
        self.own_seqs = set()

    def mark_own(self):
        """Nach eigenem Schreiben aufrufen: diese Änderung nicht vorlesen."""
        self.last_seq = self.get_seq()
        self.own_seqs.add(self.last_seq)

    def poll(self, max_len=60):
        """Regelmäßig aufrufen. Gibt neuen, vorlesbaren Text zurück – oder None."""
        seq = self.get_seq()
        if seq == self.last_seq:
            return None
        self.last_seq = seq
        if seq in self.own_seqs:
            return None
        return text_to_read(self.get_text(), max_len)
