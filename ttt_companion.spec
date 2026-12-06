# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Bauplan der Sprach-App.
# Ordner-Version (onedir) statt Einzel-Datei: startet schneller und wird von
# Virenscannern deutlich seltener fälschlich gemeldet.
import glob
import os
import site

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules, collect_data_files, copy_metadata

# whisper.cpp-Bibliotheken (DLLs) von pywhispercpp einsammeln – egal wo das Paket sie ablegt
binaries = collect_dynamic_libs("pywhispercpp")
for sp in site.getsitepackages():
    for pattern in ("*whisper*.dll", "*ggml*.dll", "pywhispercpp.libs/*.dll", "pywhispercpp/*.dll"):
        for dll in glob.glob(os.path.join(sp, pattern)):
            target = "pywhispercpp.libs" if "pywhispercpp.libs" in dll else "."
            binaries.append((dll, target))

binaries += collect_dynamic_libs("winrt")

hiddenimports = ["_pywhispercpp"] + collect_submodules("pywhispercpp") + collect_submodules("winrt")
hiddenimports += collect_submodules("pystray")

datas = [
    ("assets/icon.ico", "."),
    ("ANLEITUNG_Stimme_Heami.md", "."),
    ("GUIDE_Voice_Heami.md", "."),
    ("LIESMICH.md", "."),
    ("LICENSE", "."),
    ("THIRD_PARTY_NOTICES.md", "."),
]
# Lizenztexte der eingebauten Bibliotheken mitliefern (Pflicht u. a. für LGPL)
for pkg in ("numpy", "sounddevice", "pywhispercpp", "pystray", "Pillow", "sv-ttk", "winrt-runtime", "tqdm"):
    datas += copy_metadata(pkg)
datas += collect_data_files("pywhispercpp")
datas += collect_data_files("sv_ttk")

a = Analysis(
    ["ttt_companion.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["matplotlib", "pandas", "scipy", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="TalkThatTalk-Companion",
    icon="assets/icon.ico",
    console=False,          # kein schwarzes Konsolenfenster
    upx=False,              # UPX-Packen löst oft Fehlalarme aus -> aus
    version="version_info.txt",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    upx=False,
    name="TalkThatTalk-Companion",
)
