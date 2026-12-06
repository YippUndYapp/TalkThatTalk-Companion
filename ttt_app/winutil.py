# -*- coding: utf-8 -*-
"""Kleine Windows-Helfer für die Statusanzeige (Overlay).

Das Overlay darf WoW NIE den Fokus wegnehmen. Darum:
  * WS_EX_NOACTIVATE  – Fenster wird beim Anzeigen/Anklicken nicht aktiv
  * WS_EX_TRANSPARENT – Mausklicks gehen durch das Fenster hindurch
  * WS_EX_TOOLWINDOW  – kein Eintrag in der Taskleiste / Alt+Tab
  * Anzeigen nur mit SW_SHOWNOACTIVATE
"""
import sys

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x1, 0x2, 0x10, 0x40
GA_ROOT = 2

IS_WINDOWS = sys.platform == "win32"


def _user32():
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    u.GetAncestor.restype = wintypes.HWND
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    # 64-Bit-sicher: GetWindowLongPtrW / SetWindowLongPtrW
    get = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
    put = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
    get.argtypes = [wintypes.HWND, ctypes.c_int]
    get.restype = ctypes.c_ssize_t
    put.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    put.restype = ctypes.c_ssize_t
    return u, get, put


def root_hwnd(tk_window):
    if not IS_WINDOWS:
        return None
    u, _, _ = _user32()
    return u.GetAncestor(tk_window.winfo_id(), GA_ROOT)


def make_passive_overlay(tk_window):
    """Fenster in ein 'passives' Overlay verwandeln (nie aktiv, klick-durchlässig)."""
    if not IS_WINDOWS:
        return None
    u, get, put = _user32()
    hwnd = root_hwnd(tk_window)
    style = get(hwnd, GWL_EXSTYLE)
    style |= WS_EX_NOACTIVATE | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_LAYERED
    put(hwnd, GWL_EXSTYLE, style)
    return hwnd


def show_no_activate(hwnd):
    if not IS_WINDOWS or not hwnd:
        return
    u, _, _ = _user32()
    u.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    u.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_SHOWWINDOW)


def hide(hwnd):
    if not IS_WINDOWS or not hwnd:
        return
    u, _, _ = _user32()
    u.ShowWindow(hwnd, SW_HIDE)
