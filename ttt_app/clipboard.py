# -*- coding: utf-8 -*-
"""Zwischenablage (Windows) – der EINZIGE Weg, auf dem App und Addon "reden".

Die App legt das erkannte Wort in die Zwischenablage. Der Spieler fügt es in
WoW selbst mit Strg+V ein und drückt selbst Enter. Die App drückt nie Tasten.
"""
import sys
import time

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

_api = None


def _win():
    """Windows-Funktionen mit korrekten 64-Bit-Typen vorbereiten (einmalig)."""
    global _api
    if _api is not None:
        return _api
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    _api = (ctypes, user32, kernel32)
    return _api


def _open(user32, tries=10):
    # Ein anderes Programm kann die Zwischenablage kurz belegt haben -> mehrmals versuchen
    for _ in range(tries):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.03)
    return False


def sequence_number():
    """Zähler, der sich bei jeder Änderung der Zwischenablage erhöht."""
    if sys.platform != "win32":
        return 0
    return _win()[1].GetClipboardSequenceNumber()


def set_text(text):
    if sys.platform != "win32":
        return False
    ctypes, user32, kernel32 = _win()
    data = (text + "\0").encode("utf-16-le")
    if not _open(user32):
        return False
    try:
        user32.EmptyClipboard()
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not handle:
            return False
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            kernel32.GlobalFree(handle)
            return False
        ctypes.memmove(ptr, data, len(data))
        kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            kernel32.GlobalFree(handle)     # nur bei Fehler selbst freigeben
            return False
        return True
    finally:
        user32.CloseClipboard()


def get_text():
    if sys.platform != "win32":
        return None
    ctypes, user32, kernel32 = _win()
    if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return None
    if not _open(user32):
        return None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()
