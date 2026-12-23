# AI-assisted reverse engineering of AssaultCube 1.3.0.2

A Master 2 ESE mini-project: can an LLM assistant, using the **REA** (Reverse Engineer Anything) skill connected through **MCP** to a **Ghidra** server, help us understand a Windows executable *reliably and verifiably*? The target was the Windows client of the open-source FPS **AssaultCube 1.3.0.2**, analysed statically and locally (no debugger attached to the game, no injection, no cheating, no multiplayer). The game binary was never modified.

**Team:** KHOUMARI Adam, SELLAMI Houssem, HAMZA Sofiane, BELARIBI Mohamed. <!-- TODO (owner): who did what -->

> **Not included:** AssaultCube itself (game files and executable), Ghidra decompiler output and a copy of the game's source. This repository contains only our own report, slides, tools, tests and notes. To use the maze editor you need your own copy of AssaultCube 1.3.0.2.

## What we found (from the report)

- Binary identification: x86 Windows PE, 3,416 functions and 3,927 strings found by Ghidra auto-analysis.
- Player structure and weapon table, shooting logic (spread, recoil) and damage calculation.
- File formats of replays (`.dmo`) and maps (`.cgz`).

The proof of understanding is that we could **write** these formats: the stock game accepted the files our tools produced. The full evidence chain is in the report and in [evidence/technical/REPORT.md](evidence/technical/REPORT.md).

## Tools we built

| Tool | What it does |
|---|---|
| [dmo_parser.py](dmo_parser.py) | Offline reader for AssaultCube replay (`.dmo`) files |
| [showcase/](showcase) (`python -m showcase.maze`) | Maze editor that builds a map the original game can load. **Needs a local AssaultCube folder** next to it, see [showcase/README.md](showcase/README.md) |
| [examples/make_sample_demo.py](examples/make_sample_demo.py) | Generates a synthetic replay for testing (no real match data) |
| [examples/make_choreography.py](examples/make_choreography.py) | Synthetic choreography demo, see [CHOREOGRAPHIE.md](examples/CHOREOGRAPHIE.md) |

Synthetic choreography example output: ![choreography](examples/choreography.gif)

## Run it

Python 3 standard library only for the parser and tests.

```text
python dmo_parser.py examples/synthetic_match.dmo
python -B -m unittest discover -s tests -q      # 38 tests
```

Both commands were run while preparing this repository: the 38 tests pass **without** the game installed, and the parser prints the summary of the synthetic fixture.

Regenerating slides and report PDFs (`presentation/.build/build_deck.py`, `build_report.py`) needs extra Python packages that are not documented here. TODO (owner): list them.

## Documents (in French)

| File | Content |
|---|---|
| [output/Rapport_REA_AssaultCube.pdf](output/Rapport_REA_AssaultCube.pdf) | Report, 36 pages ([source](RAPPORT.md)) |
| [output/Presentation_REA_AssaultCube.pdf](output/Presentation_REA_AssaultCube.pdf) / [.pptx](output/Presentation_REA_AssaultCube.pptx) | 45 slides with speaker notes |
| [output/showcase_backup.mp4](output/showcase_backup.mp4) | Backup demo video |
| [README_FR.md](README_FR.md) | Original French README |

The French documents link to `evidence/phase2/` and a few other files that were intentionally left out (raw Ghidra exports and game source), so some links in them are broken.

## Layout

```
dmo_parser.py   replay reader        examples/      synthetic samples
showcase/       maze editor          tests/         unit tests
evidence/       our notes, figures   presentation/  slide and report build scripts, fonts
output/         PDFs, PPTX, video    RAPPORT.md     report source
```

## Safety and legal notes

Educational, local, static analysis of an open-source game, in line with the interoperability purpose of the report (section 2.2). Do not use these tools on online servers or to cheat.

## What I learned

TODO (owner): write your own lessons. Per the report: an LLM alone can state wrong things with confidence, so every claim was tied to traceable evidence, and "understanding a format means being able to write it".

## License

TODO (owner): choose a license for your own code and documents. AssaultCube and its assets keep their own licenses and are not distributed here. The Inter font in `presentation/assets` keeps its SIL OFL license ([Inter-OFL.txt](presentation/assets/Inter-OFL.txt)).
