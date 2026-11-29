"""List the parts of a score, to let the user pick one."""

from __future__ import annotations

from dataclasses import dataclass, field

from music21 import instrument, stream

from windfingerflow.instrument import SAX_OFFSET
from windfingerflow.score import best_octave_shift, extract_line, part_clef


@dataclass
class PartInfo:
    index: int
    name: str
    instrument: str
    notes: int
    is_sax: bool
    sax: str = ""  # soprano / alto / tenor / baritone when the part is written for one of them
    clef: str = "treble"  # first clef: treble / bass / c / other
    shifts: dict[str, int] = field(
        default_factory=dict
    )  # octaves to shift for each destination sax


SAX_KINDS = {
    instrument.SopranoSaxophone: "soprano",
    instrument.AltoSaxophone: "alto",
    instrument.TenorSaxophone: "tenor",
    instrument.BaritoneSaxophone: "baritone",
}


def sax_kind(inst) -> str:
    for cls, kind in SAX_KINDS.items():
        if isinstance(inst, cls):
            return kind
    return ""


def list_parts(score: stream.Score) -> list[PartInfo]:
    parts = list(getattr(score, "parts", None) or [score])
    out = []
    for i, part in enumerate(parts):
        inst = part.getInstrument(returnDefault=True)
        name = part.partName or inst.instrumentName or f"Part {i}"
        notes = len(part.flatten().notes)
        shifts = {}
        if notes:
            for sax in SAX_OFFSET:
                shifts[sax] = best_octave_shift([e.midi for e in extract_line(score, i, sax)])
        out.append(
            PartInfo(
                i,
                str(name),
                str(inst.instrumentName or ""),
                len(part.flatten().notes),
                isinstance(inst, instrument.Saxophone),
                sax_kind(inst),
                part_clef(part),
                shifts,
            )
        )
    return out


def default_part(parts: list[PartInfo]) -> int:
    """First saxophone part with notes, else the first part with notes, else 0."""
    for p in parts:
        if p.is_sax and p.notes:
            return p.index
    for p in parts:
        if p.notes:
            return p.index
    return 0
