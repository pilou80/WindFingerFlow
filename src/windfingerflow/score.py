"""Read a score and extract one monophonic line, converted to written sax pitch."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from music21 import clef as m21clef
from music21 import converter, instrument, note, stream

from windfingerflow.instrument import (
    ALTISSIMO_RANGE,
    SAX_OFFSET,
    WRITTEN_RANGE,
    in_written_range,
    midi_to_name,
)


@dataclass
class NoteEvent:
    element: note.NotRest  # the music21 note or chord, kept for annotation
    pitch: str  # written pitch, e.g. "Bb4", "F#4"
    duration: float  # quarter lengths
    midi: int
    is_chord: bool = False
    measure: int | None = None


def load_score(path: str | Path) -> stream.Score:
    parsed = converter.parse(str(path))
    if isinstance(parsed, stream.Score):
        return parsed
    score = stream.Score()
    score.insert(0, parsed)
    return score


def part_clef(part: stream.Stream) -> str:
    """Kind of the first clef of a part: ``treble``, ``bass``, ``c`` (alto, tenor... clefs) or ``other``."""
    for c in part.recurse().getElementsByClass(m21clef.Clef):
        if isinstance(c, m21clef.FClef):
            return "bass"
        if isinstance(c, m21clef.CClef):
            return "c"
        if isinstance(c, m21clef.TrebleClef):
            return "treble"
        return "other"
    return "treble"


def best_octave_shift(midis: list[int], altissimo: bool = False) -> int:
    """Whole octaves (+ up, - down) that bring the most notes into the written saxophone range.

    Returns 0 unless a shift strictly reduces the number of notes outside the range.
    """
    low = WRITTEN_RANGE[0]
    high = ALTISSIMO_RANGE[1] if altissimo else WRITTEN_RANGE[1]

    def outside(shift: int) -> int:
        return sum(1 for m in midis if not low <= m + 12 * shift <= high)

    best = min(range(-6, 7), key=lambda k: (outside(k), abs(k)))
    return best if outside(best) < outside(0) else 0


def extract_line(
    score: stream.Score,
    part_index: int = 0,
    target_sax: str | None = None,
    octave_shift: int = 0,
) -> list[NoteEvent]:
    """Notes of one part, as written pitch.

    - ``target_sax=None``: keep the part as written (a sax part stays as is, a non-transposing
      part is read as is).
    - ``target_sax="alto"`` etc.: convert the sounding pitch to that saxophone's written pitch.
    Chords keep only their top note (top-voice rule).
    """
    parts = getattr(score, "parts", None)
    part = parts[part_index] if parts else score
    inst = part.getInstrument(returnDefault=True)
    transposition = inst.transposition.semitones if inst.transposition is not None else 0
    in_file_is_sounding = getattr(part, "atSoundingPitch", "unknown") is True
    to_sounding = 0 if in_file_is_sounding else transposition

    events: list[NoteEvent] = []
    for el in part.flatten().notes:
        top = max(el.pitches, key=lambda p: p.midi) if el.isChord else el.pitch
        sounding = top.midi + to_sounding
        written = (
            sounding + SAX_OFFSET[target_sax] + 12 * octave_shift
            if target_sax
            else sounding - transposition
        )
        events.append(
            NoteEvent(
                el,
                midi_to_name(written),
                float(el.quarterLength),
                written,
                el.isChord,
                el.measureNumber,
            )
        )
    return events


SAX_CLASSES = {
    "soprano": instrument.SopranoSaxophone,
    "alto": instrument.AltoSaxophone,
    "tenor": instrument.TenorSaxophone,
    "baritone": instrument.BaritoneSaxophone,
}


def retarget_part(
    score: stream.Score,
    part_index: int,
    target_sax: str,
    name: str | None = None,
    octave_shift: int = 0,
) -> None:
    """Rewrite the displayed notes as written for ``target_sax`` and name the instrument accordingly.

    The part goes to its sounding pitch first (using its own instrument), then to the written pitch of the
    target saxophone, so key signatures follow and the MusicXML carries the right transposition. The note
    objects are kept (in place), so the events extracted earlier still point at the displayed notes.
    """
    parts = getattr(score, "parts", None)
    part = parts[part_index] if parts else score
    if getattr(part, "atSoundingPitch", "unknown") is not True:
        part.toSoundingPitch(inPlace=True)
    for old in list(part.recurse().getElementsByClass(instrument.Instrument)):
        site = old.activeSite
        if site is not None:
            site.remove(old)
    new = SAX_CLASSES[target_sax]()
    if name:
        new.instrumentName = name
        new.partName = name
    part.insert(0, new)
    part.toWrittenPitch(inPlace=True)
    if octave_shift:
        part.transpose(12 * octave_shift, inPlace=True)
    _use_treble_clef(part)
    if name and hasattr(part, "partName"):
        part.partName = name
        part.partAbbreviation = None


def _use_treble_clef(part: stream.Stream) -> None:
    """Saxophone parts are written in treble clef: replace every other clef of the part."""
    clefs = list(part.recurse().getElementsByClass(m21clef.Clef))
    if clefs and all(isinstance(c, m21clef.TrebleClef) and not c.octaveChange for c in clefs):
        return
    for c in clefs:
        if c.activeSite is not None:
            c.activeSite.remove(c)
    first = part.recurse().getElementsByClass(stream.Measure).first()
    (first if first is not None else part).insert(0, m21clef.TrebleClef())


def is_sax_part(part: stream.Stream) -> bool:
    return isinstance(part.getInstrument(returnDefault=True), instrument.Saxophone)


def range_warnings(events: list[NoteEvent], altissimo: bool = False) -> list[str]:
    out = []
    for e in events:
        if not in_written_range(e.midi, altissimo):
            out.append(f"{e.pitch} (offset {e.element.offset}) is outside the written sax range")
        if e.is_chord:
            out.append(f"chord at offset {e.element.offset}: only the top note ({e.pitch}) is used")
    return out
