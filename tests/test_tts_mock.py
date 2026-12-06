# -*- coding: utf-8 -*-
"""Prüft den Vorlese-Ablauf mit einer nachgebauten Windows-Schnittstelle (ohne Windows)."""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Voice:
    def __init__(self, n, l): self.display_name, self.language = n, l
class Opts: speaking_rate = 1.0
class Stream:
    size = 8
    def get_input_stream_at(self, pos): return "in"
async def _ret(v): return v
class Synth:
    all_voices = [Voice("Microsoft Hedda", "de-DE"), Voice("Microsoft Heami", "ko-KR")]
    def __init__(self): self.options = Opts(); self.voice = None
    def synthesize_text_to_stream_async(self, text):
        Synth.last = (text, self.voice.display_name, self.options.speaking_rate); return _ret(Stream())
class Reader:
    def __init__(self, s): pass
    def load_async(self, n): return _ret(n)
    def read_buffer(self, n): return b"RIFFdata"

m1 = types.ModuleType("winrt.windows.media.speechsynthesis"); m1.SpeechSynthesizer = Synth
m2 = types.ModuleType("winrt.windows.storage.streams"); m2.DataReader = Reader
for name in ["winrt", "winrt.windows", "winrt.windows.media", "winrt.windows.storage"]:
    sys.modules[name] = types.ModuleType(name)
sys.modules[m1.__name__] = m1; sys.modules[m2.__name__] = m2

from ttt_app import tts
fails = 0
def check(c, n):
    global fails; print(("OK   " if c else "FAIL ") + n); fails += (not c)
check(tts.winrt_voices() == [("Microsoft Hedda", "de-DE"), ("Microsoft Heami", "ko-KR")], "Stimmen gelistet")
wav = tts.winrt_synthesize("귀환석", "", 2)
check(wav == b"RIFFdata" and Synth.last[1] == "Microsoft Heami", "ohne Auswahl -> erste koreanische Stimme (Heami)")
check(abs(Synth.last[2] - 1.2) < 1e-9, "Tempo +2 -> 1,2")
tts.winrt_synthesize("x", "Microsoft Hedda", 0)
check(Synth.last[1] == "Microsoft Hedda", "ausgewählte Stimme wird benutzt")
Synth.all_voices = [Voice("Microsoft Hedda", "de-DE")]
try:
    tts.winrt_synthesize("귀환석"); check(False, "keine Koreanisch-Stimme -> Fehler")
except LookupError:
    check(True, "keine Koreanisch-Stimme -> Fehler (dann SAPI-Versuch)")
way = []
tts.sapi_speak = lambda t, v="", r=0: way.append(t)
check(tts.speak_now("귀환석") == "SAPI5" and way == ["귀환석"], "Rückfall auf SAPI5")
print("%d Fehler" % fails); sys.exit(1 if fails else 0)
