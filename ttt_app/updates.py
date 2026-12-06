# -*- coding: utf-8 -*-
"""Update-Hinweis: fragt beim Start einmal bei GitHub nach der neuesten Version.

Es wird nichts automatisch heruntergeladen oder installiert – die App zeigt nur
einen Hinweis mit Link zur Download-Seite. Ohne Internet passiert einfach nichts.
"""
import json
import re
import urllib.request

try:  # wird beim Bau auf GitHub angelegt (GITHUB_REPO = "besitzer/projekt")
    from .build_info import GITHUB_REPO
except ImportError:
    GITHUB_REPO = ""


def parse_version(text):
    """'v0.2.10' -> (0, 2, 10). Unlesbares -> ()."""
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", text or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def is_newer(latest, current):
    a, b = parse_version(latest), parse_version(current)
    return bool(a) and a > b


def latest_release(repo=GITHUB_REPO, timeout=8):
    """Gibt (Version, Download-Seite) der neuesten Veröffentlichung zurück oder None."""
    if not repo:
        return None
    req = urllib.request.Request("https://api.github.com/repos/%s/releases/latest" % repo,
                                 headers={"User-Agent": "TalkThatTalk-Companion",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    tag, url = data.get("tag_name"), data.get("html_url")
    return (tag, url) if tag and url else None
