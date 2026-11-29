"""Warnings about what happens to a part when it is transposed for a saxophone (clef, octaves)."""

from __future__ import annotations

from windfingerflow.i18n import ui


def conversion_notices(lang: str, clef_from: str, octave_shift: int, origin: str = "") -> list[str]:
    """Sentences for the user: the clef is changed to treble and/or the part is moved by whole octaves."""
    t = ui(lang, "web")
    out = []
    if clef_from in ("bass", "c", "other"):
        out.append(t["notice_clef"].format(clef=t[f"clef_{clef_from}"], origin=origin or "?"))
    if octave_shift:
        key = "notice_octave_up" if octave_shift > 0 else "notice_octave_down"
        out.append(t[key].format(n=abs(octave_shift)))
    return out
