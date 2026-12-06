# Third-party notices

The source code of Talk that Talk Companion is licensed under the MIT License
(see `LICENSE`). The Windows build (`TalkThatTalk-Setup.exe`) also bundles the
following libraries. Their license texts are included in the installed app
(folder `_internal`, one `*.dist-info` folder per library).

| Library | License | Source |
|---|---|---|
| [pystray](https://pypi.org/project/pystray/) | LGPL-3.0 | <https://github.com/moses-palmer/pystray> |
| [pywhispercpp](https://pypi.org/project/pywhispercpp/) / whisper.cpp | MIT | <https://github.com/absadiki/pywhispercpp> |
| [numpy](https://pypi.org/project/numpy/) | BSD-3-Clause (and others) | <https://github.com/numpy/numpy> |
| [sounddevice](https://pypi.org/project/sounddevice/) | MIT | <https://github.com/spatialaudio/python-sounddevice> |
| [Pillow](https://pypi.org/project/Pillow/) | MIT-CMU | <https://github.com/python-pillow/Pillow> |
| [sv-ttk](https://pypi.org/project/sv-ttk/) | MIT | <https://github.com/rdbende/Sun-Valley-ttk-theme> |
| [winrt (pywinrt)](https://pypi.org/project/winrt-runtime/) | MIT | <https://github.com/pywinrt/pywinrt> |
| [tqdm](https://pypi.org/project/tqdm/) | MPL-2.0 AND MIT | <https://github.com/tqdm/tqdm> |
| Python | PSF License | <https://www.python.org> |

pystray is LGPL-3.0: it is bundled unmodified as a separate Python package and
can be replaced; its source code is available at the link above.

Speech recognition models are downloaded separately on first start from
<https://huggingface.co/ggerganov/whisper.cpp> (MIT License) and are not part
of the build.
