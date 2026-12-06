# -*- coding: utf-8 -*-
"""Spracherkennung mit whisper.cpp (über das Paket pywhispercpp).

Alles läuft lokal auf dem eigenen PC – es wird keine Aufnahme ins Internet
geschickt. Internet braucht es nur einmal für den Modell-Download.
"""
import os
import threading
import time

import numpy as np

from . import vocab
from .i18n import T

SAMPLE_RATE = 16000
CTX_PER_SECOND = 50        # Whisper: 1500 Rechenschritte für 30 s = 50 pro Sekunde
CTX_MARGIN = 64            # etwas Reserve
CTX_MIN = 256              # nie zu knapp rechnen (sonst erfindet Whisper Text)


def audio_ctx_for(n_samples, fast=True):
    """Schnell-Modus: Whisper rechnet normalerweise IMMER 30 s durch, auch für
    1 s Sprache. Mit audio_ctx rechnet es nur so lange, wie die Aufnahme ist.
    0 = volle 30 s (langsamer, aber Whisper-Standard)."""
    if not fast:
        return 0
    seconds = n_samples / float(SAMPLE_RATE)
    ctx = int(seconds * CTX_PER_SECOND) + CTX_MARGIN
    return max(CTX_MIN, min(1500, ctx))

# Kurzer koreanischer Hinweis an Whisper: "Name eines Gegenstands aus World of Warcraft."
INITIAL_PROMPT = "월드 오브 워크래프트 아이템 이름."


def default_threads():
    n = os.cpu_count() or 4
    return max(1, min(8, n - 1))


class Recognizer:
    def __init__(self):
        self.model = None
        self.model_name = None
        self._lock = threading.Lock()

    @property
    def ready(self):
        return self.model is not None

    def warm_up(self, fast=True):
        """Einmal "kalt" rechnen, damit der erste echte Versuch nicht langsamer ist."""
        try:
            self.transcribe(np.zeros(SAMPLE_RATE * 2, dtype=np.float32), fast)
        except Exception:
            pass

    def load(self, name, model_path, threads=0):
        """Modell in den Arbeitsspeicher laden (dauert einige Sekunden)."""
        from pywhispercpp.model import Model
        with self._lock:
            self.model = None
            self.model_name = None
            model = Model(
                model_path,
                redirect_whispercpp_logs_to=False,  # nicht umleiten (die .exe hat keine Konsole)
                n_threads=threads or default_threads(),
                print_progress=False,
                print_realtime=False,
                print_timestamps=False,
            )
            self.model = model
            self.model_name = name

    def transcribe(self, audio, fast=True):
        """Gibt (bereinigter Text, Rohtext, Sekunden) zurück."""
        with self._lock:
            if self.model is None:
                raise RuntimeError(T("Kein Modell geladen"))
            t0 = time.time()
            segments = self.model.transcribe(
                audio,
                language="ko",
                initial_prompt=INITIAL_PROMPT,
                no_context=True,
                single_segment=True,
                suppress_blank=True,
                temperature=0.0,
                no_timestamps=True,
                max_tokens=32,                      # Item-Namen sind kurz
                audio_ctx=audio_ctx_for(len(audio), fast),
            )
            raw = " ".join(seg.text for seg in segments).strip()
            return vocab.clean(raw), raw, time.time() - t0
