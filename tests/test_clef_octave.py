from fastapi.testclient import TestClient
from music21 import clef, converter, instrument, note, stream

from windfingerflow.notices import conversion_notices
from windfingerflow.pipeline import run
from windfingerflow.score import best_octave_shift, load_score, part_clef
from windfingerflow.score_parts import list_parts
from windfingerflow.web import app as webapp


def cello_file(tmp_path):
    part = stream.Part()
    part.insert(0, instrument.Violoncello())
    measure = stream.Measure()
    measure.insert(0, clef.BassClef())
    for p in ("C2", "E2", "G2", "C3"):
        measure.append(note.Note(p, quarterLength=1))
    part.append(measure)
    score = stream.Score()
    score.insert(0, part)
    path = tmp_path / "cello.musicxml"
    score.write("musicxml", fp=str(path))
    return path


def test_best_octave_shift():
    assert best_octave_shift([60, 70, 80]) == 0  # already in the sax range
    assert best_octave_shift([36, 40, 43]) == 2  # low notes go up
    assert best_octave_shift([100, 102]) == -1  # high notes go down
    assert best_octave_shift([60, 62], altissimo=True) == 0


def test_part_clef_kinds(tmp_path):
    assert part_clef(load_score(cello_file(tmp_path)).parts[0]) == "bass"
    assert part_clef(stream.Part()) == "treble"


def test_bass_clef_part_goes_to_treble_clef_and_moves_octaves(tmp_path):
    src = cello_file(tmp_path)
    out = tmp_path / "out.musicxml"
    result = run(src, sax="tenor", lang="fr", musicxml_out=out)
    assert result.clef_from == "bass" and result.octave_shift == 1
    shown = converter.parse(str(out))
    assert [n.pitch.midi for n in shown.recurse().notes] == [e.midi for e in result.events]
    assert all(58 <= e.midi <= 90 for e in result.events)
    clefs = list(shown.recurse().getElementsByClass(clef.Clef))
    assert clefs and all(isinstance(c, clef.TrebleClef) for c in clefs)


def test_notices_are_worded_in_the_user_language():
    fr = conversion_notices("fr", "bass", 2, "Violoncelle")
    assert any("clé de Fa" in s and "Violoncelle" in s for s in fr)
    assert any("2 octave(s) vers le haut" in s for s in fr)
    assert conversion_notices("en", "treble", 0) == []
    assert any("down by 1" in s for s in conversion_notices("en", "treble", -1))


def test_parts_listing_reports_clef_and_octave_shifts(tmp_path):
    info = list_parts(load_score(cello_file(tmp_path)))[0]
    assert info.clef == "bass" and info.shifts["tenor"] == 1


def test_selection_form_warns_before_processing(tmp_path):
    client = TestClient(webapp.app)
    with cello_file(tmp_path).open("rb") as fh:
        html = client.post(
            "/parts", files={"file": ("cello.musicxml", fh)}, headers={"accept-language": "fr"}
        ).text
    assert 'data-clef="bass"' in html and "data-shifts" in html
    page = client.get("/?ui=fr").text
    assert 'id="sax-notice"' in page and "Pour le saxophone" in page
