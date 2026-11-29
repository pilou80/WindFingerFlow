"""The whole job in one call, shared by the CLI and the web app."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from music21 import stream

from windfingerflow.annotate import annotate
from windfingerflow.appendix import appendix_svg_pages, collect_entries
from windfingerflow.buildinfo import add_watermark, watermark_text
from windfingerflow.chooser import Step, choose
from windfingerflow.database import load_database
from windfingerflow.i18n import ui
from windfingerflow.models import Fingering
from windfingerflow.profile import Profile
from windfingerflow.render import render_pdf
from windfingerflow.score import (
    NoteEvent,
    best_octave_shift,
    extract_line,
    load_score,
    part_clef,
    range_warnings,
    retarget_part,
)


@dataclass
class Result:
    events: list[NoteEvent]
    chosen: list[Fingering | None]
    warnings: list[str]
    annotations: int = 0
    pages: int = 0
    score: stream.Score | None = field(default=None, repr=False)
    watermark: str = ""
    clef_from: str = "treble"  # clef of the original part, when it was converted for a sax
    octave_shift: int = 0  # whole octaves the part was moved when transposed for a sax


def run(
    source: str | Path,
    *,
    part: int = 0,
    sax: str | None = None,
    profile: Profile | None = None,
    lang: str = "en",
    all_notes: bool = False,
    style: str = "text",
    appendix: bool = False,
    musicxml_out: str | Path | None = None,
    pdf_out: str | Path | None = None,
) -> Result:
    db = load_database("saxophone")
    score = load_score(source)
    parts = getattr(score, "parts", None)
    if parts and not 0 <= part < len(parts):
        raise ValueError(f"part {part} does not exist (the score has {len(parts)} part(s))")
    used = profile or Profile()
    events = extract_line(score, part, sax)
    octave_shift = 0
    if sax:
        octave_shift = best_octave_shift([e.midi for e in events], used.allow_altissimo)
        if octave_shift:
            events = extract_line(score, part, sax, octave_shift)
    clef_from = part_clef(parts[part] if parts else score) if sax else "treble"
    chosen = choose(db, [Step(e.pitch, e.duration) for e in events], profile)
    result = Result(events, chosen, range_warnings(events, used.allow_altissimo), score=score)
    result.clef_from, result.octave_shift = clef_from, octave_shift
    result.watermark = watermark_text(
        "score",
        part=part,
        sax=sax or "written",
        octave=octave_shift or False,
        level=used.level.value,
        style=style,
        lang=lang,
        all_notes=all_notes,
        unconfirmed=used.allow_unconfirmed,
        altissimo=used.allow_altissimo,
        exclude=",".join(sorted(used.excluded_fingerings)),
        unavailable=",".join(sorted(f.value for f in used.unavailable_fingers)),
        appendix=appendix,
    )
    if musicxml_out or pdf_out:
        if sax:
            retarget_part(score, part, sax, ui(lang, "score").get(f"part_{sax}"), octave_shift)
        result.annotations = annotate(events, chosen, lang, all_notes, style)
        xml = Path(musicxml_out) if musicxml_out else Path(str(pdf_out) + ".musicxml")
        score.write("musicxml", fp=str(xml))
        if pdf_out:
            extra = []
            if appendix:
                pages = appendix_svg_pages(collect_entries(events, chosen), lang)
                extra = [add_watermark(p, result.watermark) for p in pages]
            result.pages = render_pdf(xml, pdf_out, extra, result.watermark)
            if not musicxml_out:
                xml.unlink(missing_ok=True)
    return result
