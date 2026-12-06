# -*- coding: utf-8 -*-
"""Mikrofon-Aufnahme mit automatischem Ende (Sprach-Erkennung per Lautstärke).

Zwei Arten, die Taste zu benutzen:
  * KURZ DRÜCKEN: Die App erkennt selbst, wann du fertig bist.
      1. Die ersten ~0,24 s misst sie das Grundrauschen (Lüfter, Spielmusik).
      2. Wird es deutlich lauter, beginnt "Sprache".
      3. Fällt die Lautstärke danach ~0,5 s lang deutlich unter deine Stimme,
         endet die Aufnahme.
      4. Sicherheitsgrenzen: höchstens 4 s; sagst du 3 s lang nichts, Abbruch.
  * GEDRÜCKT HALTEN: Aufnahme läuft, solange die Taste unten ist.
    Loslassen = sofort fertig (kein Warten auf eine Pause).
Aufgenommen wird nur nach dem Tastendruck – nie dauerhaft im Hintergrund.
"""
import io
import math
import queue
import struct
import sys
import threading
import time
import wave

import numpy as np

SAMPLE_RATE = 16000          # Whisper erwartet 16 kHz Mono
FRAME = 480                  # 30 ms pro Messschritt
FRAME_SEC = FRAME / SAMPLE_RATE
HOLD_MIN = 0.4               # ab so langem Halten gilt "gedrückt halten"
HOLD_MAX_RECORD = 10.0       # Notbremse beim Halten


class EndpointDetector:
    """Reine Rechenlogik ohne Mikrofon – dadurch auch ohne Windows testbar."""

    CALIBRATION_FRAMES = 8       # ~0,24 s Grundrauschen messen
    START_FRAMES = 3             # ~90 ms laut = Sprache beginnt
    MIN_THRESHOLD = 0.006        # untere Grenze (sehr leise Umgebung)
    PEAK_RATIO = 0.2             # "Stille" = unter 20 % der eigenen Stimme …
    FLOOR_RATIO = 0.7            # … und unter 70 % der Start-Schwelle (je nachdem, was höher ist)
    PRE_ROLL = 0.3               # so viel Ton VOR dem Sprechbeginn behalten
    TAIL_KEEP = 0.25             # so viel Stille am Ende behalten

    def __init__(self, silence_end=0.5, max_record=4.0, no_speech_timeout=3.0, sensitivity=3.0):
        self.silence_end = float(silence_end)
        self.max_record = float(max_record)
        self.no_speech_timeout = float(no_speech_timeout)
        self.sensitivity = max(1.5, float(sensitivity))
        self.frames = []
        self.levels = []
        self.floor = None
        self.peak = 0.0              # lautester (geglätteter) Wert der eigenen Stimme
        self._smooth = 0.0
        self.started_at = None       # Frame-Nummer, an der Sprache begann
        self.loud_run = 0
        self.quiet_run = 0
        self.last_loud = None
        self.hold = False            # True = Taste wird gehalten -> kein Auto-Ende
        self.result = None           # None | "ok" | "nospeech"

    @property
    def threshold(self):
        return max(self.MIN_THRESHOLD, (self.floor or 0.0) * self.sensitivity)

    @property
    def quiet_level(self):
        return max(self.threshold * self.FLOOR_RATIO, self.peak * self.PEAK_RATIO)

    def feed(self, frame):
        """Einen 30-ms-Block verarbeiten. Gibt True zurück, sobald Schluss ist."""
        if self.result is not None:
            return True
        frame = np.asarray(frame, dtype=np.float32).reshape(-1)
        rms = float(np.sqrt(np.mean(frame * frame))) if frame.size else 0.0
        self.frames.append(frame)
        self.levels.append(rms)
        n = len(self.frames)

        # 1) Grundrauschen messen: MITTLERER Wert (Median) der ersten Blöcke.
        #    (Früher: leisester Wert – der war bei Musik/Lüfter zu niedrig,
        #    dadurch wurde "Stille" nie erreicht und die Aufnahme lief bis 6 s.)
        if n <= self.CALIBRATION_FRAMES:
            self.floor = float(np.median(self.levels))
            return False

        if self.started_at is None:
            if rms > self.threshold:
                self.loud_run += 1
                if self.loud_run >= self.START_FRAMES:
                    self.started_at = n - self.START_FRAMES
                    self.last_loud = n
                    self._smooth = rms
                    self.peak = rms
            else:
                self.loud_run = 0
                # Grundrauschen langsam nachführen (nur in leisen Momenten)
                self.floor = 0.95 * self.floor + 0.05 * rms
            if not self.hold and n * FRAME_SEC >= self.no_speech_timeout:
                self.result = "nospeech"
                return True
        else:
            # Lautstärke der Stimme leicht geglättet merken (einzelne Knackser zählen nicht)
            self._smooth = 0.6 * self._smooth + 0.4 * rms
            self.peak = max(self.peak, self._smooth)
            if rms > self.quiet_level:
                self.last_loud = n
                self.quiet_run = 0
            else:
                self.quiet_run += 1
            if not self.hold and self.quiet_run * FRAME_SEC >= self.silence_end:
                self.result = "ok"
                return True

        limit = HOLD_MAX_RECORD if self.hold else self.max_record
        if n * FRAME_SEC >= limit:
            self.result = "ok" if (self.started_at is not None or self.hold) else "nospeech"
            return True
        return False

    def finish(self):
        """Aufnahme beenden (Taste losgelassen oder zweiter Tastendruck)."""
        if self.result is None:
            if self.started_at is not None:
                self.result = "ok"
            elif self.hold and len(self.frames) > self.CALIBRATION_FRAMES:
                self.result = "ok"       # beim Halten auch leise Sprache nehmen
            else:
                self.result = "nospeech"
        return self.result

    def audio(self):
        """Den gesprochenen Teil (mit etwas Rand) als ein Array zurückgeben."""
        if not self.frames:
            return np.zeros(0, dtype=np.float32)
        if self.started_at is None:
            if self.hold and self.result == "ok":
                return np.concatenate(self.frames).astype(np.float32)
            return np.zeros(0, dtype=np.float32)
        pre = int(self.PRE_ROLL / FRAME_SEC)
        tail = int(self.TAIL_KEEP / FRAME_SEC)
        start = max(0, self.started_at - pre)
        end = min(len(self.frames), (self.last_loud or len(self.frames)) + tail)
        return np.concatenate(self.frames[start:end]).astype(np.float32)

    def stats(self):
        """Zeiten für den Test-Modus (Sekunden)."""
        total = len(self.frames) * FRAME_SEC
        if self.started_at is None:
            return {"total": total, "speech": 0.0, "wait": 0.0}
        speech_end = (self.last_loud or len(self.frames)) * FRAME_SEC
        return {
            "total": total,
            "speech": speech_end - self.started_at * FRAME_SEC,
            "wait": max(0.0, total - speech_end),   # Wartezeit nach dem Sprechen
        }


def prepare_for_whisper(audio):
    """Lautstärke angleichen und Stille-Rand anfügen (Whisper mag sehr kurze Stücke nicht)."""
    audio = np.asarray(audio, dtype=np.float32)
    if audio.size == 0:
        return audio
    peak = float(np.max(np.abs(audio)))
    if peak > 1e-4:
        audio = audio * min(10.0, 0.9 / peak)
    # Kurzer Stille-Rand vorne/hinten (bewusst knapp: jede Sekunde kostet Rechenzeit)
    out = np.concatenate([np.zeros(int(0.2 * SAMPLE_RATE), dtype=np.float32), audio,
                          np.zeros(int(0.3 * SAMPLE_RATE), dtype=np.float32)])
    if out.size < SAMPLE_RATE * 1.5:
        out = np.concatenate([out, np.zeros(int(SAMPLE_RATE * 1.5) - out.size, dtype=np.float32)])
    return out


def resample(audio, src_rate, dst_rate=SAMPLE_RATE):
    """Einfaches Umrechnen der Abtastrate (falls das Mikrofon kein 16 kHz kann)."""
    audio = np.asarray(audio, dtype=np.float32)
    if src_rate == dst_rate or audio.size == 0:
        return audio
    n_out = int(round(audio.size * dst_rate / float(src_rate)))
    x_old = np.linspace(0.0, 1.0, num=audio.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=n_out, endpoint=False)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def list_input_devices():
    """[(Nummer, Name), …] aller Mikrofone."""
    try:
        import sounddevice as sd
        out = []
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                api = sd.query_hostapis(dev["hostapi"])["name"]
                if api in ("MME", "Windows WASAPI") or sys.platform != "win32":
                    out.append((idx, "%s (%s)" % (dev["name"], api)))
        return out
    except Exception:
        return []


class Recorder:
    """Nimmt EINMAL auf, bis der EndpointDetector 'fertig' meldet
    oder die gehaltene Taste losgelassen wird."""

    def __init__(self, settings, on_level=None, key_down=None, pressed_at=None):
        self.settings = settings
        self.on_level = on_level or (lambda level, speaking: None)
        self.key_down = key_down          # Funktion: ist die Sprechtaste noch unten?
        self.pressed_at = pressed_at or time.time()
        self.mode = "kurz"                # "kurz" (Auto-Ende) oder "halten"
        self._stop = threading.Event()
        self.detector = None

    def stop(self):
        self._stop.set()

    def _check_hold(self, det):
        """Gedrückt halten erkennen / Loslassen erkennen. True = jetzt beenden."""
        if not self.key_down or self.mode == "kurz_fest":
            return False
        down = self.key_down()
        held = time.time() - self.pressed_at
        if self.mode == "kurz":
            if not down:
                self.mode = "kurz_fest"   # schnell losgelassen -> Auto-Ende
            elif held >= HOLD_MIN:
                self.mode = "halten"
                det.hold = True
            return False
        return not down                   # Modus "halten": Loslassen = fertig

    def record(self):
        """Blockiert bis zum Ende. Gibt (Ergebnis, audio) zurück."""
        import sounddevice as sd
        s = self.settings
        self.detector = det = EndpointDetector(s["silence_end"], s["max_record"],
                                               s["no_speech_timeout"], s["sensitivity"])
        q = queue.Queue()
        device = s.get("mic_device")
        rate = SAMPLE_RATE

        def callback(indata, frames, time_info, status):
            q.put(indata[:, 0].copy())

        try:
            stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                    blocksize=FRAME, device=device, callback=callback)
        except Exception:
            # Mikrofon kann kein 16 kHz -> mit eigener Rate aufnehmen und umrechnen
            info = sd.query_devices(device, "input")
            rate = int(info["default_samplerate"])
            stream = sd.InputStream(samplerate=rate, channels=1, dtype="float32",
                                    blocksize=int(FRAME * rate / SAMPLE_RATE),
                                    device=device, callback=callback)
        buffer = np.zeros(0, dtype=np.float32)
        with stream:
            while not self._stop.is_set():
                if self._check_hold(det):
                    break
                try:
                    chunk = q.get(timeout=0.05)
                except queue.Empty:
                    continue
                if rate != SAMPLE_RATE:
                    chunk = resample(chunk, rate)
                buffer = np.concatenate([buffer, chunk])
                done = False
                while buffer.size >= FRAME:
                    frame, buffer = buffer[:FRAME], buffer[FRAME:]
                    if det.feed(frame):
                        done = True
                        break
                    self.on_level(det.levels[-1], det.started_at is not None)
                if done:
                    break
        result = det.finish()
        return result, det.audio()


# ---------------------------------------------------------------------------
# Kurze Signaltöne (selbst erzeugt, keine fremden Dateien)
# ---------------------------------------------------------------------------
def make_beep(freq, duration=0.09, volume=0.25, rate=22050):
    n = int(rate * duration)
    samples = []
    for i in range(n):
        env = min(1.0, i / (rate * 0.008), (n - i) / (rate * 0.02))   # weich ein-/ausblenden
        samples.append(int(32767 * volume * env * math.sin(2 * math.pi * freq * i / rate)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<%dh" % n, *samples))
    return buf.getvalue()


BEEPS = {
    "start": make_beep(880, 0.06),
    "stop": make_beep(587),
    "ok": make_beep(1175, 0.07),
    "error": make_beep(220, 0.18),
}


def play_wav_bytes(data, wait=False):
    """WAV aus dem Speicher abspielen (Windows: winsound)."""
    if sys.platform != "win32" or not data:
        return

    def _play():
        try:
            import winsound
            winsound.PlaySound(data, winsound.SND_MEMORY)
        except Exception:
            pass

    if wait:
        _play()
    else:
        threading.Thread(target=_play, daemon=True).start()
