# -*- coding: utf-8 -*-
"""Whisper-Modelle: Auswahl-Liste und Download beim ersten Start.

Quelle der Modelle: https://huggingface.co/ggerganov/whisper.cpp
Die Modelle werden NICHT mit der App ausgeliefert (zu groß), sondern einmalig
heruntergeladen und dann lokal gespeichert. Danach läuft alles offline.
"""
import hashlib
import os
import urllib.request
from .i18n import T

# Feste Version (Commit) statt "main", damit die Prüfsummen unten immer passen.
REVISION = "5359861c739e955e79d9a303bcbc70fb988958b1"
BASE_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/" + REVISION + "/ggml-%s.bin"
# SHA256 laut Hugging Face: kaputte oder manipulierte Downloads werden verworfen.
SHA256 = {
    "large-v3-turbo": "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69",
    "large-v3-turbo-q8_0": "317eb69c11673c9de1e1f0d459b253999804ec71ac4c23c17ecf5fbe24e259a1",
    "large-v3-turbo-q5_0": "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2",
    "medium": "6c14d5adee5f86394037b4e4e8b59f1673b6cee10e3cf0b11bbdbee79c156208",
    "small": "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",
    "base": "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe",
}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

# Name, Anzeige, ungefähre Größe in MB, Hinweis
CATALOG = [
    ("large-v3-turbo", T("large-v3-turbo (Standard)"), 1550,
     T("Am genauesten für Koreanisch. Braucht ca. 2 GB RAM, 1–3 s pro Wort.")),
    ("large-v3-turbo-q8_0", T("large-v3-turbo q8 (kompakt)"), 835,
     T("Fast genauso genau, halb so groß.")),
    ("large-v3-turbo-q5_0", T("large-v3-turbo q5 (klein)"), 550,
     T("Etwas ungenauer, für schwächere PCs.")),
    ("medium", "medium", 1500, T("Älter und langsamer als turbo – nur zum Vergleich.")),
    ("small", "small", 470, T("Schnell, aber bei Koreanisch deutlich ungenauer.")),
    ("base", "base", 145, T("Sehr schnell, nur zum Ausprobieren.")),
]
NAMES = [c[0] for c in CATALOG]
DEFAULT = "large-v3-turbo"


def info(name):
    for entry in CATALOG:
        if entry[0] == name:
            return entry
    return (name, name, 0, "")


def path_for(name, models_dir):
    return os.path.join(models_dir, "ggml-%s.bin" % name)


def is_downloaded(name, models_dir):
    p = path_for(name, models_dir)
    return os.path.isfile(p) and os.path.getsize(p) > 10 * 1024 * 1024


def download(name, models_dir, on_progress=None, should_cancel=None):
    """Lädt ein Modell herunter (mit Fortsetzen nach Abbruch).

    on_progress(fertig_bytes, gesamt_bytes) wird regelmäßig aufgerufen.
    Gibt den Dateipfad zurück. Wirft eine Ausnahme bei Fehlern.
    """
    if name not in NAMES:
        raise ValueError(T("Unbekanntes Modell: %s") % name)
    os.makedirs(models_dir, exist_ok=True)
    target = path_for(name, models_dir)
    if is_downloaded(name, models_dir):
        return target
    part = target + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(BASE_URL % name, headers={"User-Agent": "TalkThatTalk-Companion"})
    if have:
        req.add_header("Range", "bytes=%d-" % have)
    with urllib.request.urlopen(req, timeout=30) as resp:
        if have and resp.status != 206:      # Server kann nicht fortsetzen -> neu anfangen
            have = 0
        total = have + int(resp.headers.get("Content-Length") or 0)
        mode = "ab" if have else "wb"
        with open(part, mode) as fh:
            done = have
            while True:
                if should_cancel and should_cancel():
                    raise InterruptedError(T("Download abgebrochen"))
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                if on_progress:
                    on_progress(done, total)
    if total and os.path.getsize(part) < total:
        raise IOError(T("Download unvollständig – bitte erneut versuchen."))
    if sha256_of(part) != SHA256[name]:
        os.remove(part)                       # sonst würde "Fortsetzen" den Fehler behalten
        raise IOError(T("SHA256-Prüfung fehlgeschlagen – Datei verworfen, bitte erneut versuchen."))
    os.replace(part, target)
    return target
