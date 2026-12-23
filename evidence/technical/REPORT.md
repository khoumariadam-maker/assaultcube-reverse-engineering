# Static Reverse Engineering of AssaultCube and an Offline Replay Parser

**Academic mini-project — Windows / x86**  
**Analysis date:** 16 November 2026  
**Target:** `AssaultCube 1.3.0.2/bin_win32/ac_client.exe`  
**Deliverable:** a documented binary investigation and standalone Python replay parser

## 1. Abstract and project objectives

This project investigates a supplied AssaultCube Windows executable to understand how compiled C++ represents player state, weapon parameters, combat calculations, and recorded match data. REA (Reverse Engineer Anything) provided an MCP interface to Ghidra for static analysis. Decompilation was checked against instruction widths, executable bytes, independent PE/RTTI inspections, and the official release source. The resulting evidence supports selected player and weapon offsets, a 104-byte weapon-parameter record, and a gzip-compressed replay format with a 428-byte decompressed header.

The practical result is [dmo_parser.py](../../dmo_parser.py), a Python standard-library command-line tool that validates replay framing and reports map/mode metadata, recorded game-time span, message coverage, and supported combat-event observations. An independently generated, explicitly synthetic fixture demonstrates the format. All 33 automated checks passed under Python 3.14.4. No real match recording was supplied; therefore real-recording interoperability and cryptographic authentication remain unvalidated.

The objectives were to:

1. Establish target identity, architecture, and relevant compiler/library indicators.
2. Recover evidence-backed portions of player and weapon layouts.
3. Explain firing timing, spread/recoil, and armour-dependent damage reduction.
4. Specify replay compression, header, record framing, and relevant message encodings.
5. Validate those findings with an offline parser and reproducible classroom example.

The investigation used static analysis and local file parsing. It did not execute the game, attach to a game process, modify executable bytes, or implement cheats, injectors, or multiplayer modifications. The workstation's stated 6th-generation Intel CPU and Intel HD Graphics were context supplied by the student, not independently measured hardware results. This workflow required CPU-based analysis, not GPU acceleration.

## 2. Tools and methodology

### 2.1 Toolchain and responsibilities

| Component | Observed version | Role |
| --- | --- | --- |
| Windows / PowerShell | Local workspace environment | Commands, evidence storage, parser demonstration |
| Codex | Agent interface | Investigation orchestration and artifact preparation |
| REA / `rea-agents` | 6.9.0 | MCP tools, binary session, evidence retention/export |
| Node.js used by REA | 24.22.3 | REA server runtime; separate from shell Node 20.20.2 |
| Ghidra | 12.2 PUBLIC | Headless PE import, auto-analysis, disassembly, decompilation |
| Temurin JDK | 25.0.5+8 | Java runtime required by the installed Ghidra release |
| Python | 3.14.4 tested; parser requires 3.10+ | Independent byte checks, parser, fixture generation, tests |

The REA skill applied was [reverse-engineer-anything/SKILL.md](C:\Users\<user>/.agents/skills/reverse-engineer-anything/SKILL.md), version 62. The environment setup and exact installed paths are preserved in [PHASE1_SETUP.md](PHASE1_SETUP.md). The selected doctor checks passed 12/12 after configuration.

```mermaid
flowchart LR
    A[Codex] -->|MCP requests| B[REA server / Node.js]
    B --> C[Ghidra headless / JDK]
    D[Unmodified PE executable] --> C
    C --> E[Disassembly and decompiled C]
    B --> F[Canonical REA evidence bundle]
    E --> G[Layout and format specification]
    H[Independent PE reads and release source] --> G
    G --> I[Standalone Python parser]
    J[Offline .dmo file] --> I
    I --> K[Human-readable or JSON observations]
```

The parser has no runtime dependency on REA, Ghidra, Node.js, or the game.

### 2.2 Investigation procedure

First, the executable was identified by SHA-256 and its PE headers/imports were inspected. Strings associated with health, armour, weapons, and demo recording provided navigation seeds. Cross-references led to property accessors, weapon methods, and replay reader/writer code. Selected functions were decompiled and their underlying instructions inspected where types or byte assignments were ambiguous.

Player inheritance was checked through independent MSVC RTTI reads and an adjustment thunk. Weapon-table bytes read through REA were compared directly with the PE file. Replay header length was confirmed in both compiled reading and writing paths. The official v1.3.0.2 source at commit [`1ece5af7533983bb8f827616381d282470793d90`](https://github.com/assaultcube/AC/commit/1ece5af7533983bb8f827616381d282470793d90) supplied semantic names and detailed server-to-client message syntax. Source agreement corroborates particular findings; it does not prove that the entire executable was built from those exact files/settings.

Three evidence categories are kept distinct:

| Category | What it establishes | Boundary |
| --- | --- | --- |
| Canonical REA evidence | What the provider returned for this target and selected addresses | Static recovery can contain inferred types or unresolved control flow |
| Independent binary reads | Exact PE bytes, table values, RTTI records, and identity checks | These are local checks, not invented REA Evidence records |
| Official source corroboration | Names, protocol semantics, and matching implementation patterns | Exact whole-binary/source equivalence is unproved |

Addresses below are preferred-image **virtual addresses**, unless explicitly described as member or decompressed-file offsets. Function names are analyst labels; an address such as `0x004C7200` originally appears as `FUN_004c7200`. Pseudocode excerpts in this report are simplified analyst reconstructions. Unmodified Ghidra output remains linked separately.

### 2.3 Analysis completion and reproducibility

The existing registered REA process retained its earlier environment. A fresh REA MCP stdio process used the configured Node/JDK/Ghidra paths. A first 330,000 ms startup attempt timed out and cleaned up; the provider startup budget was increased to 900,000 ms. A client deadline expired during the next attempt, but the still-running attempt was retained and its eventual response collected rather than duplicated. Ghidra reported successful default auto-analysis with 721 seconds of analyzer time. No analyzers were disabled.

The [analysis log](../phase2/ghidra-analysis.log) also reports a parameter-analysis timeout for `FUN_00482390`. Successful global analysis therefore does not imply perfect recovery of every function. REA additionally reported that Ghidra 12.2 was accepted although its bridge had been verified against 12.1.4. These provider limitations are retained in the evidence.

The [canonical bundle](../phase2/rea-evidence-bundle.json) preserves 40 REA records, including all 20 indexed function records. Ghidra was closed after export, cleanup completed, and the executable hash remained unchanged. Reproduce the environment check with `.\evidence\technical\check_rea.ps1`; consult [PHASE2_FINDINGS.md](PHASE2_FINDINGS.md) and the evidence indexes to inspect the saved analysis without repeating the expensive import.

## 3. Binary analysis findings

### 3.1 Target triage

| Property | Observed value |
| --- | --- |
| File length | 1,631,744 bytes |
| SHA-256 | `5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb` |
| Format / instruction set | PE32 / x86 |
| PE machine / optional-header magic | `0x014C` / `0x010B` |
| Preferred image base | `0x00400000` |
| Entry RVA / VA | `0x0002E5F3` / `0x0042E5F3` |
| Linker version field | 14.31 |
| COFF timestamp | 1648207479; represents 2022-03-25 11:24:39 UTC |
| Five file sections | `.text`, `.rdata`, `.data`, `_RDATA`, `.rsrc` |
| Debug information | Embedded PDB path ends in `source/vcpp/Release/ac_client.pdb`; PDB unavailable |

Rich-header metadata, MSVC-style RTTI, virtual tables, and adjustment thunks support an MSVC ABI/toolchain interpretation. They do not identify a unique compiler command. The COFF timestamp is producer-supplied metadata, not an authenticated build date. Ghidra's additional `Headers` and `tdb` memory regions should not be confused with additional PE file sections.

REA identified imports from 13 DLLs. Relevant families include SDL2 for platform/input/thread support, OpenGL rendering, OpenAL/Vorbis audio, zlib compression/CRC functions, Winsock, and Windows runtime/file support. In particular, `inflateInit2_`, `deflateInit2_`, and `crc32` guided replay-compression analysis. An import proves a declared dependency, not that every execution reaches it. See [PE headers](../phase2/pe-header-independent.json) and [imports](../phase2/pe-imports.json).

The completed provider inventory contains 3,416 procedures and 3,927 defined strings. These are discovery counts, with exhaustive coverage unknown.

### 3.2 Player layout and multiple inheritance

The reconstructed view uses the target's 32-bit addresses. RTTI identifies `playerent`, with `dynent`/`physent` at displacement zero and a secondary `playerstate` base at `+0xE8`. The secondary destructor thunk at `0x0041C514` subtracts `0xE8` from `this`, then transfers to `0x0041C240`, independently supporting the base adjustment. Supporting RTTI addresses are TypeDescriptor `0x0057C5BC`, primary locator/vtable `0x00565EC0` / `0x0054D0A4`, and secondary locator/vtable `0x00565F9C` / `0x0054D0B4`. See [RTTI summary](../phase2/rtti-summary.md).

| Complete-player offset | Width | Recovered meaning | Principal support |
| ---: | ---: | --- | --- |
| `0x000` | 4 | Primary virtual-table pointer | RTTI / virtual dispatch |
| `0x004`, `0x008`, `0x00C` | 4 each | Origin x, y, z; float32 | Firing method copies shot origin |
| `0x010`, `0x014`, `0x018` | 4 each | Velocity x, y, z; float32 | Floating-point additions in physics |
| `0x0E8` | 4 | Secondary `playerstate` virtual-table pointer | RTTI and adjustment thunk |
| `0x0EC` | 4 | Health; int32 | Property instruction at `0x0047FB09` |
| `0x0F0` | 4 | Armour; int32 | Property instruction at `0x0047FB4E` |
| `0x0F4`, `0x0F8` | 4 each | Primary / next-primary weapon IDs | Property branches |
| `0x364` | 4 | Selected weapon address | Property and selection methods |

At `0x0047FB09`, the property routine loads health using `MOV ECX, dword ptr [ESI + 0xEC]`; its armour branch uses `[ESI + 0xF0]`. These DWORD loads resolve misleading `char` casts in the decompiler's return-helper expression. See [property C](../phase2/player-properties.c), [assembly](../phase2/player-properties.asm.txt), and [selection C](../phase2/weapon-selectable.c).

```cpp
// Analyst's fixed-width partial view; gaps remain deliberately uninterpreted.
struct PlayerEntityPrefix32 {
    uint32_t primary_vfptr;                       // 0x000
    float x, y, z;                               // 0x004..0x00C
    float vx, vy, vz;                            // 0x010..0x018
    uint8_t gap1[0xE8 - 0x1C];
    uint32_t playerstate_vfptr;                   // 0x0E8
    int32_t health, armour;                      // 0x0EC, 0x0F0
    int32_t primary_id, next_primary_id;         // 0x0F4, 0x0F8
    uint8_t gap2[0x364 - 0xFC];
    uint32_t selected_weapon;                    // 0x364
};
```

This view covers bytes through `0x367`. Its `0x368` prefix size is **not** the recovered full `sizeof(playerent)`. The [fixed-width layout artifact](../phase2/reconstructed_layouts.h) includes explicit gaps and offset assertions.

### 3.3 Weapon object and parameter table

| Weapon-object offset | Width | Meaning |
| ---: | ---: | --- |
| `0x00` | 4 | Virtual-table pointer |
| `0x04` | 4 | Weapon type ID |
| `0x08` | 4 | Owning player address |
| `0x0C` | 4 | Address backing the `guninfo` reference |
| `0x10` | 4 | Address backing ammunition integer reference |
| `0x14` | 4 | Address backing magazine integer reference |
| `0x18` | 4 | Address backing cooldown integer reference |
| `0x1C` | 4 | Shot counter |
| `0x20` | 4 | Reload state/timer member |

```cpp
struct WeaponPrefix32 {
    uint32_t vfptr;
    int32_t type;
    uint32_t owner, info;
    uint32_t ammo_reference, magazine_reference, gunwait_reference;
    int32_t shots, reloading;
}; // 0x24-byte partial view, not a complete class declaration
```

C++ reference members appear as addresses in this ABI. For example, magazine consumption changes the integer **pointed to** by the member at `+0x14`; treating that member as an inline ammunition count would misread the code.

The parameter table begins at VA `0x0056BCC0`: nine records, each `0x68` (104) bytes. The damage helper indexes by `gun_id * 0x68` and copies 26 DWORDs. All 936 table bytes read through REA matched independent PE-file reads. Important field accesses are confirmed in compiled routines; names for additional fields are corroborated with [the release declaration](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/entity.h#L88) and [initializer table](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/server.h#L523).

| Record offset | Bytes | Field |
| ---: | ---: | --- |
| `0x00` | 23 | Model-name buffer |
| `0x17` | 42 | Display-title buffer |
| `0x41` | 1 | Alignment padding |
| `0x42`, `0x44` | 2 each | Fire sound, reload sound |
| `0x46`, `0x48` | 2 each | Reload time, attack delay; milliseconds |
| `0x4A`, `0x4C` | 2 each | Damage, piercing |
| `0x4E`, `0x50` | 2 each | Projectile speed, particle selector |
| `0x52`, `0x54`, `0x56` | 2 each | Spread, recoil, magazine size |
| `0x58`, `0x5A` | 2 each | Model kick rotation, model kick back |
| `0x5C`, `0x5E`, `0x60` | 2 each | Recoil increase, recoil base, maximum recoil |
| `0x62`, `0x64` | 2 each | Recoil fade, push factor |
| `0x66`, `0x67` | 1 each | Automatic flag, tail padding |

Numeric two-byte fields are represented as signed int16 in the reconstruction. Selected records read from the binary are:

| Parameter | Subgun, ID 4 / VA `0x0056BE60` | Assault rifle, ID 6 / VA `0x0056BF30` |
| --- | ---: | ---: |
| Reload time (ms) | 1650 | 2000 |
| Attack delay (ms) | 80 | 120 |
| Base damage | 16 | 22 |
| Piercing | 0 | 0 |
| Stored spread | 45 | 18 |
| Stored recoil | 15 | 30 |
| Magazine size | 30 | 20 |
| Automatic flag | 1 | 1 |

### 3.4 Firing timing, spread, and recoil

The firing method at `0x004C7200` follows references from the weapon to the owner, magazine, cooldown, and parameter record. A simplified successful-shot branch is:

```cpp
elapsed = now - owner_last_action - *w.gunwait_reference;
if (elapsed < 0) return false;
*w.gunwait_reference = 0;
if (attacking && *w.magazine_reference != 0) {
    ++w.shots;
    attackphysics(from, to);
    attack_effects(from, to);
    *w.gunwait_reference = w.info->attack_delay_ms;
    --*w.magazine_reference;
    return true;
}
```

Other branches clear reload state, use the automatic flag, or handle an empty magazine with a 250 ms delay and possible autoreload. See the complete [firing C](../phase2/gun-attack.c) and [instructions](../phase2/gun-attack.asm.txt). The parameter delays imply theoretical rates of `60000 / 120 = 500` rounds/min for the rifle and `60000 / 80 = 750` for the subgun. These are arithmetic consequences, not measured gameplay rates.

The [rifle spread function](../phase2/assault-dynspread.c) at `0x004C66E0` and [subgun spread function](../phase2/subgun-dynspread.c) at `0x004C6E50` depend on shot counter `s`:

| Counter | `s <= 0` | `s == 1` | `s == 2` | `s > 2` |
| --- | ---: | ---: | ---: | ---: |
| Rifle spread | 18 | 23 | 33 | 55 |
| Subgun spread | 45 | 50 | 55 | 70 |

Because firing increments `shots` before physics, a fresh zero counter reaches the `s == 1` branch for its first permitted shot. Stored base spread alone does not describe effective firing spread.

In [attack physics](../phase2/weapon-attackphysics.c), VA `0x004C8BA0`, let `delta = to - from` and `D = length(delta)` before spread modifies the endpoint. For nonzero distance, each target-coordinate perturbation is `((rng & 0xFFFFFF) % spread - spread/2) * D * 0.001` when spread exceeds one, with a separate random draw per coordinate. Here `spread/2` uses integer division, so `23/2` is 11. This is discrete endpoint perturbation. Velocity kickback adds the original `delta * (-0.01 * dynamic_recoil / D)`, scaled by 0.75 while crouching. The rifle's [dynamic recoil](../phase2/assault-dynrecoil.c), VA `0x004C66A0`, is `30 - 0.01 * (rng & 7)`.

The normal camera-pitch branch calculates `min((shots / recoil_increase)^2 + recoil_base/10, max_recoil/10)` with floating-point division. Rifle parameters give `min((shots / 3.0)^2 + 2.5, 5.0)`. The full routine also contains a separate test/debug branch; the simplified formula describes the normal branch, not every control-flow path.

### 3.5 Damage and armour

The [ray-damage helper](../phase2/ray-damage.c), VA `0x004C9510`, obtains signed base damage through `player+0x364 -> weapon+0x0C -> info+0x4A`. The [damage-reduction helper](../phase2/playerstate-damage.c), VA `0x0041C130`, operates on the secondary `playerstate` base. Its `this+4` health and `this+8` armour correspond to complete-player `+0xEC` and `+0xF0`.

For ordinary nonnegative armour `A`, its piecewise calculation can be expressed as:

```text
A <= 25: ad = trunc(0.64 * A)
A <= 50: ad = trunc(0.68 * A) - 1
otherwise: ad = trunc(0.16 * A) + 25

armour_loss  = trunc(ad * incoming_damage / 100)
damage_saved = trunc(armour_loss - armour_loss * piercing / 100)
health_loss  = incoming_damage - damage_saved
armour      -= armour_loss
health      -= health_loss
```

`trunc` denotes conversion toward zero. The implementation multiplies `ad * incoming_damage` as integers before floating-point scaling; saved damage is truncated after the entire subtraction, not by truncating the piercing term separately. These formulas explain the compiled calculation rather than promise bit-identical floating-point emulation on every platform. With incoming damage 22, armour 100, and piercing zero, `ad = 41`, armour loss is 9, and health loss is 13. Starting at health/armour 100/100 leaves 87/91. Other hit-location or mode logic may change incoming damage before this helper. The helper does not clamp resulting health/armour to zero; its `INT_MAX` special branch separately clears both.

The replay `SV_DAMAGE` field carries original incoming damage, whereas its health/armour fields describe post-reduction state. The parser therefore labels its sum **incoming hit damage**, not health removed. This distinction connects the reverse-engineered calculation to the interpretation of file statistics.

## 4. Replay file-format specification

### 4.1 Compression envelope

```text
compressed file:
    gzip header | DEFLATE(decompressed demo stream) | CRC32 + ISIZE

decompressed demo stream:
    428-byte header | normal records ... | optional final digest/signature record
```

The compiled gzip reader at `0x0042B480` checks magic `1F 8B` and method `08` and handles optional gzip-header fields. The opener at `0x0042B6C0` uses zlib with `windowBits = -15`: raw DEFLATE is appropriate because the surrounding implementation handles gzip framing itself. A standalone reader should use a gzip implementation, not treat the file as an arbitrary zlib-wrapped stream. See [header-reader C](../phase2/gzip-read-header.c), [open C](../phase2/gzip-open.c), and [release stream implementation](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/stream.cpp#L628).

| Gzip-relative position | Bytes | Meaning |
| --- | ---: | --- |
| 0..1 | 2 | `1F 8B` |
| 2 | 1 | Compression method `08` |
| 3 | 1 | Flags controlling optional fields |
| 4..7 | 4 | Modification-time field |
| 8..9 | 2 | Extra flags and operating-system identifier |
| After base header | Variable | Optional gzip fields followed by DEFLATE data |
| Final 8 bytes of member | 4 + 4 | Little-endian CRC32 and uncompressed size modulo 2^32 |

CRC32 provides corruption detection, not author authentication. The demo magic appears inside the decompressed stream.

### 4.2 Exact decompressed header

| Offset decimal / hex | Bytes | Field and interpretation |
| --- | ---: | --- |
| 0 / `0x000` | 16 | ASCII `ASSAULTCUBE_DEMO`, exactly 16 bytes, **no terminating NUL** |
| 16 / `0x010` | 4 | Signed little-endian demo version; supported value 2 |
| 20 / `0x014` | 4 | Signed little-endian protocol; official writer uses 1300 |
| 24 / `0x018` | 80 | Bounded description character buffer |
| 104 / `0x068` | 322 | Bounded player-list character buffer |
| 426 / `0x1AA` | 2 | ABI tail padding; no semantic interpretation |
| 428 / `0x1AC` | — | First record starts here |

The magic bytes are `41 53 53 41 55 4C 54 43 55 42 45 5F 44 45 4D 4F`. The C literal has a storage terminator, but the file field copies only 16 bytes. Declared fields sum to 426 bytes; the analyzed ABI adds two bytes of tail padding. Both [playback setup](../phase2/demo-playback-setup.c), VA `0x00497E10`, and [recording setup](../phase2/demo-record-setup.c), VA `0x00498990`, use exactly `0x1AC` bytes. This compiled evidence resolves the size rather than relying solely on source packing assumptions.

The analyzed playback reader accepts protocol `1300` and `-1300`; the negative profile is retained and identified by the parser. Other versions/protocols are rejected. Header strings are bounded within their fields; padding need not be zero. Equivalent Python declaration:

```python
HEADER = struct.Struct("<16sii80s322s2x")  # size = 428
```

### 4.3 Normal record framing and final record

Each normal record starts with three signed little-endian 32-bit integers:

| Record-relative offset | Bytes | Meaning |
| ---: | ---: | --- |
| 0 | 4 | Game-clock timestamp in milliseconds |
| 4 | 4 | Channel |
| 8 | 4 | Payload length `N` |
| 12 | `N` | Exactly `N` payload bytes |

The [frame writer](../phase2/demo-frame-writer.c), VA `0x004991D0`, queues this 12-byte stamp and payload. Playback reads the corresponding fields in the [server-tick routine](../phase2/demo-frame-reader.c), VA `0x00489720`. Channel 0 is position data, channel 1 message data, and channel 2 file data; the parser decodes supported channel-1 messages and counts the other channels as opaque records.

Finalization in [the worker](../phase2/demo-worker.c), VA `0x00499320`, emits:

| Final-record-relative offset | Bytes | Meaning |
| ---: | ---: | --- |
| 0 | 4 | Timestamp `-1` |
| 4 | 4 | Channel `-1` |
| 8 | 4 | Length 88 (`0x58`) |
| 12 | 24 | Tiger digest bytes |
| 36 | 64 | Signature bytes |

This special record totals 100 decompressed bytes. It is excluded from match duration and event counts. Recognizing its shape does not authenticate either field. The release source resets hash state around intermission, so the final digest must not automatically be described as a whole-file hash. A missing final record is reported as possibly unfinished, rather than silently called authenticated or complete.

### 4.4 Message integers and strings

Physical record fields use fixed-width int32. Message payload integers use a different encoding, confirmed in [the writer](../phase2/putint.c), VA `0x0051DB60`, and its [assembly](../phase2/putint.asm.txt):

| First byte | Remaining bytes | Decoded value | Total encoded width |
| --- | --- | --- | ---: |
| Except `80` / `81` | None | Signed int8 | 1 |
| `80` | Two little-endian bytes | Signed int16 | 3 |
| `81` | Four little-endian bytes | Signed int32 | 5 |

The writer's compact range is -126 through 127. For example, 127 encodes as `7F`, -126 as `82`, 128 as `80 80 00`, -127 as `80 81 FF`, and 32768 as `81 00 80 00 00`. Sentinel stores were checked in assembly because decompiled C omitted some local-byte assignments.

The unsigned-style length encoding has up to four bytes. The first three contribute seven-bit groups and use bit 7 for continuation; the fourth contributes all eight bits and never requests a fifth byte. Bit 28 triggers sign extension. The exact source-corresponding decoder arithmetic is:

```python
n = read_byte()
if n & 0x80:
    n += (read_byte() << 7) - 0x80
    if n & (1 << 14):
        n += (read_byte() << 14) - (1 << 14)
    if n & (1 << 21):
        n += (read_byte() << 21) - (1 << 21)
    if n & (1 << 28):
        n |= 0xF0000000
return n - (1 << 32) if n & 0x80000000 else n
```

This reproduces Cube's `getuint` convention, not general unsigned LEB128. Negative decoded lengths are invalid for a bounded subpayload. See [putuint C](../phase2/putuint.c), VA `0x0051DC30`, and [official encoding routines](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/protocol.cpp#L13).

An encoded string repeats signed integer decoding, narrows each result to a character byte, and stops at a zero character. ASCII often resembles ordinary NUL-terminated bytes, but the wire operation is per-character `putint`, not a length-prefixed UTF-8 field. [sendstring](../phase2/sendstring.c), VA `0x0051DDA0`, confirms the writer. The parser bounds string processing and renders valid UTF-8 text where possible, preserving invalid bytes with escapes.

### 4.5 Metadata, event messages, and nested boundaries

The compiled [welcome builder](../phase2/demo-welcome.c), VA `0x004909F0`, emits `SV_WELCOME` (3), client count, `SV_MAPCHANGE` (42), encoded map string, mode, downloadable-map size, revision, and salt. More messages can follow in the same physical payload. Map/mode must therefore be read structurally, rather than guessed from header-description text. The source defines mode 2 as Deathmatch.

Use `I` for a signed message integer, `U` for the four-byte length convention, and `S` for an encoded terminated string. Representative server-to-client layouts **after the message token** are:

| Message | Body |
| --- | --- |
| `SV_WELCOME` (3) | `I client_count` |
| `SV_MAPCHANGE` (42) | `S map`, then `I mode, size, revision, salt` |
| `SV_RELOAD` (24) | Two `I` values |
| `SV_DIED` (26), `SV_GIBDIED` (25) | `I victim, actor, reported_actor_frags, gun` |
| `SV_DAMAGE` (28), `SV_GIBDAMAGE` | `I victim, actor, gun, incoming_damage, armour, health` |
| `SV_SHOTFX` | Five `I` values |
| `SV_TIMEUP` (39) | `I current_game_ms, game_limit_ms` |
| `SV_CLIENT` (89) | `I client_number`, `U byte_length`, then exactly that many nested bytes |
| `SV_DEMOCHECKSUM` (92) | 24 raw bytes |
| `SV_DEMOSIGNATURE` (93) | `I port`, four raw IP bytes, 64 raw signature bytes |

The offline decoder uses [the actual client receive handlers](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/clients2c.cpp), not the generic C2S size table. The directions have different message bodies; a plausible fixed size can falsely turn trailing data into invented events. C2S-only `PING` and `PRIMARYWEAP` guesses were removed during review. The 97 embedded message-name IDs were checked against the exact release enum; a known token name does not imply a supported body decoder.

`SV_CLIENT` provides a validated nested boundary. Unsupported syntax stops decoding the affected bounded region. A nested region can be skipped to its known end so outer decoding continues; an unsupported top-level message ends decoding of that frame's remainder. Later physical frames still have independent length boundaries. Scanning arbitrary bytes for plausible message IDs would create false events and is not used.

The recorder is present in the supplied client because server code is linked into it. Its setup guards restrict local-client/non-multiplayer recording. Static presence does not establish a working offline single-player recording path. The delivered tool instead parses existing files offline, and the classroom fixture makes no gameplay-recording claim.

## 5. Proof-of-concept tool and validation

### 5.1 Parser design and commands

[dmo_parser.py](../../dmo_parser.py) streams gzip data through a bounded reader, validates the header, reads each exact-length record, then dispatches supported channel-1 messages using bounded cursors. It reads through the gzip end so CRC/trailer failures are detected. It checks payload size before allocation and limits decoded data/work counts. Defaults are 256 MiB decompressed data, 16 MiB per payload, 1,000,000 normal records, 2,000,000 decoded messages, nesting depth 8, and 1,024 map changes; strings and lists also have limits. These are data/work bounds, not a wall-clock deadline.

From the project directory in PowerShell:

```powershell
# Reproducible classroom demonstration
python .\dmo_parser.py .\examples\synthetic_match.dmo --strict

# Existing recording, when available
python .\dmo_parser.py .\match.dmo
python .\dmo_parser.py .\match.dmo --json

# Reproduce the verification suite
python -m unittest discover -s tests -v
```

The tool reports map/mode/revision, header text, channel and message counts, supported event observations, coverage, and final-record presence. JSON additionally includes structured issue locations and map history. Recorded duration is `max(normal timestamps) - min(normal timestamps)`, including intermission; it is not wall-clock duration or the nominal game limit. Timestamp regressions are reported explicitly. If no map message was decoded, the map remains unknown.

Default mode can return partial message coverage while preserving validated framing. It labels that limitation explicitly and counts only decoded observations. `--strict` rejects unsupported channel-1 syntax. Known malformed messages, truncation, corruption, incompatible headers, and limit violations are errors in both modes.

| Exit status | Meaning |
| ---: | --- |
| 0 | Framing/header/gzip validation passed; inspect coverage for possible partial decoding |
| 2 | I/O, malformed/corrupt/incompatible data, or resource-limit error |
| 3 | Unsupported channel-1 syntax encountered in strict mode |

Detailed usage and interpretation are in [PARSER_USAGE.md](PARSER_USAGE.md).

### 5.2 Demonstration result

The 289-byte [synthetic fixture](../../examples/synthetic_match.dmo) was constructed by [an independent generator](../../examples/make_sample_demo.py) that does not import the parser. It contains six normal channel-1 frames at 0, 1000, 2000, 5000, 60000, and 120000 ms, followed by a structurally correct final record with dummy zero digest/signature bytes. It includes welcome/map metadata, two client names/state, damage/death/reload/shot-effect messages, and a bounded nested `SV_CLIENT` body. It is not a captured match or a claim of game-playable interoperability.

Excerpt from [actual captured CLI output](../../examples/SAMPLE_OUTPUT.txt):

```text
SYNTHETIC TEACHING FIXTURE - not a recorded game
Validation: gzip integrity, 428-byte header and record framing passed
Format: demo version 2, protocol 1300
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

The 20 decoded messages include the enclosing `SV_CLIENT` token and its nested messages. “Complete for this file” means every channel-1 byte in this fixture used supported syntax; channels 0/2 and all possible protocol features are outside that claim. Kills are attributed non-self death events, deaths include suicides, and teamkills can be included. These are event observations, not an authoritative scoreboard. Shot-effect messages are not a complete shot count. Names identify last-observed client slots, which can be renamed or reused.

### 5.3 Verification evidence and limits

[Validation metadata](../phase3/validation.json) records **33 passing tests, zero failures**, Python 3.14.4, strict-fixture exit status 0, and exact agreement of the 97 embedded message IDs with the release source. The [test suite](../../tests/test_dmo_parser.py) checks:

- Known integer wire vectors, 428-byte header layout, exact magic, signed protocol, and nonzero padding.
- Gzip CRC/trailer failures, truncated data, invalid channels/lengths, and special final records.
- Actual S2C body lengths, opaque signature bytes, nested boundaries, and avoidance of false death events after unsupported syntax.
- Resource limits, partial/strict behavior, incoming-damage interpretation, escaped terminal controls, and CLI JSON/error statuses.

| Artifact | SHA-256 at Phase 3 validation |
| --- | --- |
| Parser | `95b1c87f0524af1b3d1e69d4e4f5eb79a23570a0efb708eab74dd80f81837f63` |
| Synthetic fixture | `e62b9be6340a9114e567bae9ddf319e00908fd9454d4cbc32acee207cdd9a278` |

The tests validate implementation behavior and agreement with reconstructed wire layouts. They do not replace testing against a real replay. No real `.dmo` was present, signatures/Tiger digests are not authenticated, position/file channels remain opaque, and unsupported message bodies can produce partial coverage. Terminal control characters are escaped for readable output; this is a display policy rather than a claim to reproduce every in-game text-rendering rule.

## 6. Conclusion and lessons learned

The project connects compiled C++ representation to a useful offline file tool. The strongest findings are backed by independent forms of evidence: RTTI plus an adjustment thunk establishes a secondary base; assembly resolves field widths obscured by decompiler casts; executable table bytes confirm weapon parameters; and both reader and writer establish the replay header's 428-byte size. REA and Ghidra supplied inspectable static evidence, while official source helped assign semantics without being treated as proof of exact build identity.

Several details materially affect correctness. Reference members contain addresses. Structure padding changes the replay's first-record offset. The demo magic occupies exactly 16 bytes without NUL. Physical stamps and message integers use different encodings. Server-to-client bodies must be decoded in the correct direction, and unknown payloads require honest coverage reporting. Damage-message totals represent incoming hits rather than health removed.

The resulting parser and synthetic demonstration satisfy the educational proof-of-concept objective. The principal next validation step is to run the existing tool against a legitimately obtained real recording, compare metadata and event observations with independent known results, and document any unsupported message bodies. Complete protocol coverage, full C++ class reconstruction, and cryptographic verification would require additional work beyond the findings established here.

### Objective status

| Question | Status supported by the evidence |
| --- | --- |
| Binary identity, architecture, imports, compiler indicators | Answered for this executable; exact compiler invocation unknown |
| Player/weapon layout | Requested key fields answered; complete class layouts remain partial |
| Firing, spread/recoil, damage helper | Selected compiled paths answered; no gameplay measurements |
| Replay header/compression/framing | Answered for analyzed demo version/protocol profile |
| Offline parser and classroom example | Implemented; 33 tests passed; synthetic fixture demonstrated |
| Real-recording interoperability / authentication | Unvalidated / not implemented |

## Evidence and references

### Local evidence map

The [function dossier index](../phase2/dossier-index.json) and [pseudocode index](../phase2/pseudocode-index.json) retain full Evidence IDs, addresses, and provider limitations for the selected routines. Each saved decompiler C file starts with its Evidence ID. The [canonical bundle](../phase2/rea-evidence-bundle.json) preserves the original records. Key claim-to-evidence anchors are:

| Claim | REA Evidence ID / independent support |
| --- | --- |
| Imports | `ev_7b491d8183d00eb42f42fc651dda24811eaa04a226164fb83141161b13cf2604` |
| Completed binary inventory | `ev_0489b4e0f3bd371ab4fd77dba6a66113699a9307a62ad22ed5f0bb2b36912a6d` |
| Player property accesses | `ev_87d7581f5a04b8adb6021f9577832d435d5f16752a572b076e03e4808d7a1f56` |
| Firing logic | `ev_47e2de892bfac7316f9005bbc29edf2ea045f6a67ad2265932cbd84761e6af5d` |
| Attack physics | `ev_aa04819d960b975ca7b8c8df566294da9d32d42f85d81604ae2cd99dfee53e70` |
| Damage reduction | `ev_de27b6e65237d2205562a41ed9904c24b8aefc1101c8be700f1ca8cdf308edca` |
| Gun table bytes | `ev_3074eec9c68d8cc4b2471271d7fb91c52f5563ec5d68bdde8032cf6e826d7f96`; [independent read](../phase2/gun-table-independent.json) |
| Sixteen-byte demo magic | `ev_5f9ef0c4e07fc4454073a14cfaa5b72c1382595e26db9b95996f2d57032aa934` |
| Replay playback/header | `ev_ef0fb3bc06ce5eabcb0ac85a3aa41f368b73b742ed6c5940988526ecb5905c21` |
| Replay frame writer | `ev_f545d6fac1f2221ac72fe571c8ff4e214323483df148a879a8fd42732353da93` |
| Replay finalization | `ev_cb70693444745dadb57368a4a9c3a85a779aa979062b200e49dec013e1707709` |
| Integer sentinel/widths | `ev_31ae57c868d6ec5279b32dd3c1874bfd5f34d23e7081788336c373779ba0effb`; [assembly](../phase2/putint.asm.txt) |
| Multiple inheritance | [RTTI results](../phase2/rtti-results.json), [reproduction script](../phase2/rtti-read.py); independent binary reads |
| Parser behavior | [tests](../../tests/test_dmo_parser.py), [validation](../phase3/validation.json), [captured JSON](../../examples/synthetic_summary.json) |

### Primary source references

All AssaultCube references below are pinned to commit `1ece5af7533983bb8f827616381d282470793d90`. The downloaded source and detailed provenance notes are in [source-reference.md](../phase2/source-reference/source-reference.md).

1. [Protocol constants and message/mode enums — protocol.h](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/protocol.h).
2. [Demo header declaration — protos.h](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/protos.h#L1116).
3. [Recording, finalization, welcome, and playback — server.cpp](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/server.cpp#L859).
4. [Message integer/string encoding — protocol.cpp](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/protocol.cpp#L13).
5. [Actual S2C decoding and channel dispatch — clients2c.cpp](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/clients2c.cpp#L398).
6. [Gzip framing — stream.cpp](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/stream.cpp#L628).
7. [Weapon declarations — entity.h](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/entity.h#L88) and [parameter initializers — server.h](https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/server.h#L523).
8. [Installed Ghidra release requirements](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/README.md#install).
