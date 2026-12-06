# -*- coding: utf-8 -*-
"""Vorlesen mit der koreanischen Windows-Stimme "Heami".

Windows hat zwei Stimmen-Systeme:
  1. "OneCore" (modern, Windows 10/11)  -> hier ist Heami nach Installation
     des koreanischen Sprachpakets fast immer vorhanden.
  2. "SAPI5" (klassisch)                -> manchmal als "Heami Desktop".
Die App probiert zuerst 1, dann 2. Im Einstellungsfenster zeigt "Stimme testen",
welcher Weg funktioniert.
"""
import base64
import queue
import subprocess
import sys
import threading

from . import audio
from .i18n import T

CREATE_NO_WINDOW = 0x08000000


# ---------------------------------------------------------------------------
# Weg 1: Windows.Media.SpeechSynthesis (OneCore) über das Paket "winrt"
# ---------------------------------------------------------------------------
def _winrt_modules():
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    from winrt.windows.storage.streams import DataReader
    return SpeechSynthesizer, DataReader


def _all_voices(SpeechSynthesizer):
    # Je nach Paketversion Eigenschaft oder Funktion
    voices = getattr(SpeechSynthesizer, "all_voices", None)
    if voices is None or callable(voices):
        voices = SpeechSynthesizer.get_all_voices() if voices is None else voices()
    return list(voices)


def winrt_voices():
    try:
        SpeechSynthesizer, _ = _winrt_modules()
        return [(v.display_name, v.language) for v in _all_voices(SpeechSynthesizer)]
    except Exception:
        return []


def _buffer_to_bytes(reader, size):
    # Je nach Paketversion klappt ein anderer Weg – alle nacheinander probieren
    try:
        buf = reader.read_buffer(size)
        return bytes(memoryview(buf))
    except Exception:
        pass
    data = bytearray(size)
    reader.read_bytes(data)
    return bytes(data)


def winrt_synthesize(text, voice_name="", rate=0):
    """Gibt WAV-Bytes zurück (oder wirft eine Ausnahme)."""
    import asyncio
    SpeechSynthesizer, DataReader = _winrt_modules()

    async def run():
        synth = SpeechSynthesizer()
        chosen = None
        for v in _all_voices(SpeechSynthesizer):
            if voice_name and v.display_name == voice_name:
                chosen = v
                break
            if not voice_name and chosen is None and str(v.language).lower().startswith("ko"):
                chosen = v
        if chosen is None:
            raise LookupError(T("Keine koreanische OneCore-Stimme gefunden"))
        synth.voice = chosen
        try:
            synth.options.speaking_rate = max(0.5, min(3.0, 1.0 + 0.1 * rate))
        except Exception:
            pass
        stream = await synth.synthesize_text_to_stream_async(text)
        size = int(stream.size)
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        return _buffer_to_bytes(reader, size)

    return asyncio.run(run())


# ---------------------------------------------------------------------------
# Weg 2: System.Speech (SAPI5) über PowerShell
# ---------------------------------------------------------------------------
def _b64(text):
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _powershell(script):
    if sys.platform != "win32":
        raise OSError(T("Nur unter Windows"))
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, timeout=30, creationflags=CREATE_NO_WINDOW,
    )


def sapi_voices():
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$o=($s.GetInstalledVoices()|%{$_.VoiceInfo.Name+'|'+$_.VoiceInfo.Culture.Name}) -join \"`n\";"
        "[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($o))"
    )
    try:
        res = _powershell(script)
        text = base64.b64decode(res.stdout.strip() or b"").decode("utf-8")
        return [tuple(line.split("|", 1)) for line in text.splitlines() if "|" in line]
    except Exception:
        return []


def sapi_speak(text, voice_name="", rate=0):
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$t=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s'));"
        "$n=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s'));"
        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$v=$s.GetInstalledVoices()|?{$_.Enabled}|%%{$_.VoiceInfo};"
        "$c=$null; if($n){$c=$v|?{$_.Name -eq $n}|select -First 1};"
        "if(-not $c){$c=$v|?{$_.Culture.Name -like 'ko*'}|select -First 1};"
        "if(-not $c){exit 3};"
        "$s.SelectVoice($c.Name); $s.Rate=%d; $s.Speak($t)"
    ) % (_b64(text), _b64(voice_name or ""), max(-10, min(10, int(rate) * 2)))
    res = _powershell(script)
    if res.returncode == 3:
        raise LookupError(T("Keine koreanische SAPI-Stimme gefunden"))
    if res.returncode != 0:
        raise OSError(res.stderr.decode("utf-8", "replace")[:300])


# ---------------------------------------------------------------------------
# Gemeinsame Schnittstelle
# ---------------------------------------------------------------------------
def list_voices():
    """[(Anzeigename, Sprache, Weg)] – koreanische Stimmen zuerst."""
    out = [(n, l, "OneCore") for n, l in winrt_voices()]
    known = {n for n, _, _ in out}
    out += [(n, l, "SAPI5") for n, l in sapi_voices() if n not in known]
    out.sort(key=lambda v: (not str(v[1]).lower().startswith("ko"), v[0]))
    return out


def speak_now(text, voice_name="", rate=0):
    """Spricht sofort (blockiert). Gibt den genutzten Weg zurück oder wirft eine Ausnahme."""
    errors = []
    try:
        wav = winrt_synthesize(text, voice_name, rate)
        audio.play_wav_bytes(wav, wait=True)
        return "OneCore"
    except Exception as exc:
        errors.append("OneCore: %s" % exc)
    try:
        sapi_speak(text, voice_name, rate)
        return "SAPI5"
    except Exception as exc:
        errors.append("SAPI5: %s" % exc)
    raise RuntimeError(T("Keine koreanische Stimme nutzbar.\n") + "\n".join(errors))


class Speaker:
    """Spricht nacheinander in einem Hintergrund-Thread (nie zwei Texte gleichzeitig)."""

    def __init__(self, on_result=None):
        self.on_result = on_result or (lambda ok, info: None)
        self._q = queue.Queue()
        threading.Thread(target=self._loop, name="ttt-tts", daemon=True).start()

    def say(self, text, voice_name="", rate=0):
        # Alte, noch nicht gesprochene Texte verwerfen – nur der neueste zählt
        try:
            while True:
                self._q.get_nowait()
        except queue.Empty:
            pass
        self._q.put((text, voice_name, rate))

    def _loop(self):
        while True:
            text, voice, rate = self._q.get()
            try:
                way = speak_now(text, voice, rate)
                self.on_result(True, way)
            except Exception as exc:
                self.on_result(False, str(exc))
