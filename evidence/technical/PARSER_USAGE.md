# Phase 3 — offline AssaultCube replay parser

The standalone [dmo_parser.py](../../dmo_parser.py) reads AssaultCube demo version 2,
protocol 1300 or -1300. It uses Python's standard library and needs Python 3.10
or newer. The game, Node.js, REA, and Ghidra are not runtime dependencies.

Its file layout comes from the actual REA/Ghidra investigation documented in
[PHASE2_FINDINGS.md](PHASE2_FINDINGS.md). S2C message bodies are corroborated
with the exact official release's clients2c.cpp. The generic C2S size table is
not used to skip server messages.

## Run the classroom example

From the project folder in PowerShell:

```powershell
python .\dmo_parser.py .\examples\synthetic_match.dmo --strict
```

The supplied example is **synthetic**, clearly marked in both its header and
terminal output. It is not a captured match, an authenticated replay, or a
gameplay-interoperability test. The final digest/signature are dummy zero bytes.

Expected summary excerpt:

```text
SYNTHETIC TEACHING FIXTURE - not a recorded game
Map: ac_desert | Mode: Deathmatch (2) | Revision: 7
Recorded game-time span: 02:00.000 (includes intermission)
Normal records: 6 | Channels: 1=6
Channel-1 message coverage: complete for this file
Decoded messages: 20 | Fully decoded message frames: 6/6
Event summary (decoded observations):
  Kills: 2 | Deaths: 3 | Suicides: 1
  Damage messages: 2 | Incoming hit damage: 38 (not health loss)
  Reloads: 1 | Shot-effect messages: 2
```

Full captured output: [examples/SAMPLE_OUTPUT.txt](../../examples/SAMPLE_OUTPUT.txt).
The example covers welcome/map metadata, client state/names, fixed-size combat
messages, a bounded nested CLIENT message, and finalization.

## Parse your own replay

```powershell
python .\dmo_parser.py .\match.dmo
python .\dmo_parser.py .\match.dmo --json
python .\dmo_parser.py .\match.dmo --strict
```

Quote paths containing spaces. The parser reads files and prints results; it
does not extract packet files or launch the game.

The default output reports header validation, map/mode/revision, recorded
game-time span, channel/frame counts, supported message counts, combat-event
observations, and the presence of the final digest/signature. JSON also includes
structured coverage information, issue locations, map changes, the latest
reported game clock, and client slots with their last decoded names.

Map and mode come from SV_MAPCHANGE, not from guessing delimiters in the header
description. Duration is the maximum minus minimum **normal-record game
timestamp**, including intermission. It is neither wall-clock duration nor the
nominal game limit. The special {-1,-1,88} final record is excluded.

## Coverage and interpretation

- Gzip integrity, exact 428-byte header, 16-byte magic without NUL, signed
  version/protocol fields, and normal/final record framing are checked.
- Channel 1 handles supported server messages, including the usual welcome
  sequence, map changes, names, state lists, damage/death/reload/shot-effect
  messages, flag metadata, and bounded CLIENT envelopes.
- Channels 0 and 2 are counted as opaque frames. Positions and embedded files
  are not decoded as message tokens.
- “Complete” means every channel-1 payload in this file used supported syntax.
  It does not mean every possible protocol feature is implemented or that the
  match has been authenticated.
- For an unsupported message, default mode stops at that message within its
  validated payload boundary and continues at later framed data. It prints
  PARTIAL coverage and counts only decoded observations. A known CLIENT
  envelope boundary allows outer decoding to continue after an unsupported
  nested body. No byte scanning is used to invent resynchronization.
- Strict mode rejects unsupported channel-1 messages. Malformed recognized
  messages and malformed/truncated files are fatal in either mode.
- Kills are attributed non-self death messages; suicides are self-death messages.
  Teamkills can be included among the non-self events. These observations are
  not an authoritative scoreboard. Damage totals sum incoming hit damage, not
  actual health removed. Shot-effect messages are not a complete shot counter.
- Header player-list text is preserved as text. Client slots/names are not
  authenticated identities; a slot may be reused or renamed.
- Signatures and Tiger hashes are preserved but not authenticated. A missing
  final record is reported as possibly unfinished. Negative protocol values
  are accepted like the analyzed reader and identified as a modified profile.
- Text is decoded as UTF-8 where valid; undecodable bytes are preserved with
  backslash escapes. Terminal control characters are escaped in human output.

There was no real .dmo in the workspace. Real-recording interoperability remains
untested; this deliverable validates the reconstructed layout with independent
wire fixtures and the classroom example.

## Limits and exit codes

Defaults: 256 MiB decompressed data, 16 MiB per payload, 1,000,000 normal
records, 2,000,000 decoded messages, nesting depth 8, and 1,024 map changes.
String/list processing also has fixed bounds. Data is streamed one frame at a
time. These limits bound decoded data/work counts, not elapsed time.

For a larger legitimate recording:

```powershell
python .\dmo_parser.py .\match.dmo --max-uncompressed-mib 512 --max-payload-mib 32
```

| Exit code | Meaning |
| ---: | --- |
| 0 | Header/gzip/framing passed; inspect the coverage field for partial decoding |
| 2 | I/O, format, corruption, incompatibility, malformed supported message, or limit error |
| 3 | Unsupported channel-1 message encountered with --strict |

With --json, parser failures also produce a JSON error object. Argument syntax
errors use argparse's normal diagnostic and exit code 2.

## Reproduce the fixture and tests

The [fixture generator](../../examples/make_sample_demo.py) constructs the format
independently of the parser. Its default output already exists; use --force
only when intentionally regenerating that synthetic file.

```powershell
python .\examples\make_sample_demo.py --force
python -m unittest discover -s tests -v
```

The 33 checks cover known integer wire vectors, header sizes/magic/padding,
gzip CRC/truncation, frame lengths/channels, actual S2C body lengths, raw
signature bytes, nested unknown boundaries, false-kill avoidance, resource
limits, partial/strict behavior, terminal controls, and CLI JSON/exit codes.
Validation metadata is saved in
[evidence/phase3/validation.json](../phase3/validation.json).

Phase 3 ends here. REPORT.md and SLIDES.md belong to the following confirmed
phases.
