<img src="src/windfingerflow/web/static/logo.svg" alt="WindFingerFlow logo" width="96" align="right">

# WindFingerFlow

Reads a score (MusicXML first), analyses the melodic line and **suggests alternate woodwind
fingerings**, then returns an **annotated PDF** and an annotated MusicXML.

Starts with the saxophone; the instrument is a data definition so other woodwinds can follow.

> **AI-assisted project.** This code was written with an AI assistant under the direction of an
> amateur saxophonist who is also a software developer. See [How this was made](#how-this-was-made) before relying on it.

> Status: pre-development. See [docs/design-notes.md](docs/design-notes.md).

## Technologies

| Area | What is used |
|---|---|
| Language, tooling | Python 3.12+ (3.13 in the container), [uv](https://docs.astral.sh/uv/) for environments and lock file, [ruff](https://docs.astral.sh/ruff/) for lint and format, pytest, GitHub Actions CI |
| Score reading and transposition | [music21](https://www.music21.org/): MusicXML, MEI, kern, ABC and MIDI input, sax transposition, annotations |
| Choice of fingerings | A dynamic-programming search (Viterbi) over the candidates of each note: key changes, finger slides, intonation, effort |
| Score engraving | [Verovio](https://www.verovio.org/) renders the annotated score to SVG; [CairoSVG](https://cairosvg.org/) and [pypdf](https://pypdf.readthedocs.io/) build the PDF |
| Fingering diagrams and notation | [Fiati](https://github.com/eduardomourar/fiati) font for the key diagrams (OFL) and [Bravura](https://github.com/steinbergmedia/bravura) (SMuFL) for the staves of the charts |
| Data | YAML files validated with [pydantic](https://docs.pydantic.dev/) v2 (strict models), one git submodule per instrument family; player results kept apart in `trials/`; UI texts in one file per language |
| Web | [FastAPI](https://fastapi.tiangolo.com/) + Jinja2 + [HTMX](https://htmx.org/), SVG previews in sandboxed iframes, EN/FR interface with a language selector |
| Deployment | Docker (compose), behind a Caddy reverse proxy |

## How this was made

WindFingerFlow was built almost entirely with an AI coding assistant: [Claude Code](https://claude.com/claude-code)
(Anthropic). The AI wrote the Python code,
the tests, the web pages, the Docker setup, the documentation and the first versions of the
fingering data. The author is an amateur alto/tenor saxophonist and also a software developer; they set the goals,
made the design decisions, reviewed the code and the results, and played the fingerings on a real instrument.

**How the work went.** Short conversations, one feature at a time: the author asked for a
behaviour (alternate fingerings, colour legend, transposition, translations...), the assistant
proposed and implemented it, ran the checks, deployed it to a private server, and the author tried it
on real scores and reported what was wrong. Many fixes in the history come from such real-score
feedback. Every change is a small commit; the assistant does not push to GitHub without being asked.

**What is checked automatically.** The test suite (pytest) and the linter (ruff) run on every
commit and in GitHub Actions. They cover the data models (strict pydantic validation), the choice of
fingerings, transposition, clef and octave conversion, the web pages, the translations and the
download names. They prove that the program behaves as designed. They cannot prove that a fingering
sounds right.

**What is checked by a player.** Only the fingerings the author has tried are marked as validated,
with the level (beginner, advanced, expert, experimental) and the intonation measured on their tenor
saxophone (A = 440 Hz). Those results live in `trials/`, apart from the fingering definitions. Fingerings
that nobody has tried yet are labelled **to test** and shown in orange; altissimo fingerings are
opt-in.

**What to keep in mind.**

- The first fingering data came from the AI's general knowledge of saxophone charts, not from a
  checked source. Treat anything not validated as a suggestion, and report errors.
- Only one player and one instrument (a tenor) have been measured so far. Intonation varies between
  instruments, mouthpieces and players.
- The code is AGPL-3.0 and the data CC BY-SA 4.0. Contributions, including AI-assisted ones, are welcome;
  see [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

If you try the fingerings on your own instrument, results are the most useful contribution: see
`trials/` in the data repository.

## Licenses

- Code: AGPL-3.0 (see `LICENSE`)
- Data (one repository per instrument family, git submodules in `data/`, e.g. `data/saxophone`): CC BY-SA 4.0
- Fonts in `fonts/` keep their own licenses (Fiati: OFL 1.1)

## Contributing

Clone with `git clone --recurse-submodules` (the data are submodules). See [CONTRIBUTING.md](CONTRIBUTING.md). Coding agents (LLMs): start with [AGENTS.md](AGENTS.md). Contributions use the DCO (`Signed-off-by`), no CLA.
