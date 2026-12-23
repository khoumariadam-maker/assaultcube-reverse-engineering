# Phase 2 — static reverse-engineering findings

Date: 2026-11-16. Scope: the supplied ac_client.exe, educational static analysis and offline file-format reconstruction. No game execution, attachment, or memory modification was performed.

**Status:** the requested static findings are established. A real replay was not supplied, so recording-specific validation remains for Phase 3. The parser, main REPORT.md, and SLIDES.md have not been created ahead of their confirmation checkpoints.

## Evidence conventions

- **REA Evidence** means canonical records returned by the REA 6.9.0 MCP server.
- **Independent binary reads** are reproducible PE/byte/RTTI inspections, explicitly labeled; they are not assigned invented REA IDs.
- **Source corroboration** uses official v1.3.0.2 commit [1ece5af7533983bb8f827616381d282470793d90](https://github.com/assaultcube/AC/commit/1ece5af7533983bb8f827616381d282470793d90). Matching fields do not prove whole-binary source equivalence.

Every saved decompiler C file names its Evidence ID in its first comment. Full IDs and entry addresses are indexed in [dossier-index.json](../phase2/dossier-index.json) and [pseudocode-index.json](../phase2/pseudocode-index.json). Function labels below are analyst interpretations; Ghidra normally retains names such as FUN_004c7200.

## 1. Binary triage

| Property | Observation |
| --- | --- |
| Target | AssaultCube 1.3.0.2/bin_win32/ac_client.exe |
| SHA-256 | 5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb |
| File length | 1,631,744 bytes |
| Format / machine | PE32, x86; machine 0x014C, optional-header magic 0x010B |
| Image base | 0x00400000 |
| Entry RVA / VA | 0x0002E5F3 / 0x0042E5F3 |
| Linker field | 14.31 |
| COFF timestamp | 1648207479, representing 2022-03-25 11:24:39 UTC |
| File sections | .text, .rdata, .data, _RDATA, .rsrc |
| Debug metadata | PDB path ending source/vcpp/Release/ac_client.pdb; PDB not loaded |
| C++ indicators | Rich header, MSVC-style RTTI, virtual tables and adjustment thunks |

The toolchain indicators support an MSVC ABI/toolchain inference, not identification of the exact compiler invocation. The timestamp is producer-supplied metadata, not an authenticated build date.

REA import inspection observes 13 DLLs. Key imports include SDL2 window/input/threading functions, OpenGL rendering, OpenAL/Vorbis audio, zlib inflateInit2_/deflateInit2_/crc32, Winsock transport, and Windows file/runtime support. Import presence alone does not establish runtime reachability.

Import Evidence: ev_7b491d8183d00eb42f42fc651dda24811eaa04a226164fb83141161b13cf2604.
Files: [REA imports](../phase2/pe-imports.json), [independent PE headers](../phase2/pe-header-independent.json).

REA's completed overview reports 3,416 procedures and 3,927 defined strings, Evidence ev_0489b4e0f3bd371ab4fd77dba6a66113699a9307a62ad22ed5f0bb2b36912a6d. These are provider inventory counts with discovery coverage unknown, not proof of exhaustive discovery.

## 2. Player and weapon structures

### Inheritance established by independent RTTI reads

| Item | Value |
| --- | --- |
| playerent TypeDescriptor | 0x0057C5BC |
| Primary CompleteObjectLocator / vtable | 0x00565EC0 / 0x0054D0A4 |
| Secondary CompleteObjectLocator / vtable | 0x00565F9C / 0x0054D0B4 |
| Base displacements | dynent +0, physent +0, playerstate +0xE8 |
| Secondary destructor thunk | 0x0041C514 subtracts 0xE8 from this, then jumps to 0x0041C240 |

The hierarchy's PMD displacement and executable adjustment thunk independently corroborate multiple inheritance. See [RTTI summary](../phase2/rtti-summary.md), [raw results](../phase2/rtti-results.json), and [reproduction script](../phase2/rtti-read.py).

### Ordinary members confirmed by Ghidra code and instruction widths

Offsets in the Player rows are relative to a complete playerent.

| Base | Offset | Type / meaning | Compiled evidence |
| --- | ---: | --- | --- |
| Player | 0x004 / 0x008 / 0x00C | Three float32 origin coordinates | 0x004C7200 copies owner+4 as two components and owner+0xC as the third into the shot origin |
| Player | 0x010 / 0x014 / 0x018 | Float32 velocity | 0x004C8BA0 performs floating-point additions here |
| Player | 0x0E8 | Secondary playerstate vtable/base | RTTI and adjustment thunk |
| Player | 0x0EC | int32 health | 0x0047FB09: MOV ECX, dword ptr [ESI + 0xEC], in the health branch |
| Player | 0x0F0 | int32 armour | 0x0047FB4E: MOV ECX, dword ptr [ESI + 0xF0], in the armour branch |
| Player | 0x0F4 / 0x0F8 | Primary / next primary IDs | Named property branches in 0x0047F8B0 |
| Player | 0x364 | Selected weapon pointer32 | Property lookup and 0x004C8840 selection test |
| Weapon | 0x004 | int32 type ID | Property/firing code |
| Weapon | 0x008 | Owning player pointer32 | Firing and physics |
| Weapon | 0x00C | Address backing guninfo reference | Firing, spread, recoil, damage |
| Weapon | 0x010 | Address backing ammo reference | Property code dereferences it |
| Weapon | 0x014 | Address backing magazine reference | Firing tests/decrements the pointed-to int |
| Weapon | 0x018 | Address backing cooldown reference | Firing reads/writes the pointed-to int |
| Weapon | 0x01C | int32 shot counter | Firing increments; spread/recoil read |
| Weapon | 0x020 | Reload state/timer member | Firing clears it when the cooldown permits action |

Property Evidence: ev_87d7581f5a04b8adb6021f9577832d435d5f16752a572b076e03e4808d7a1f56.
The property decompiler output has misleading char casts for a return helper. Assembly confirms DWORD field loads, so inferred casts were not used as field-width evidence.

Files: [property C](../phase2/player-properties.c), [assembly](../phase2/player-properties.asm.txt), [selection C](../phase2/weapon-selectable.c), [fixed-width C++ views](../phase2/reconstructed_layouts.h).

These are verified prefixes, with explicit gaps. The Player view's size 0x368 is not a claim about the full sizeof(playerent).

Analyst reconstruction of the accesses:

~~~cpp
int32_t health = load_i32(player + 0xEC);
int32_t armour = load_i32(player + 0xF0);
uint32_t selected = load_u32(player + 0x364);
int32_t type = load_i32(selected + 4);
~~~

### Weapon parameter records

The table starts at VA 0x0056BCC0 and contains nine records of 104 (0x68) bytes. Damage helper 0x0041C130 indexes it by gun*0x68 and copies 26 DWORDs. Important field reads below are confirmed in code; semantic names for the remaining fields are corroborated with the matching release source.

| Offset | Width | Field |
| ---: | ---: | --- |
| 0x00 | 23 | Model name buffer |
| 0x17 | 42 | Display title buffer |
| 0x41 | 1 | Alignment padding |
| 0x42 / 0x44 | 2 each | Fire/reload sound |
| 0x46 | 2 | Reload milliseconds |
| 0x48 | 2 | Attack-delay milliseconds |
| 0x4A / 0x4C | 2 each | Damage / piercing |
| 0x4E / 0x50 | 2 each | Projectile speed / particle selector |
| 0x52 / 0x54 | 2 each | Base spread / recoil |
| 0x56 | 2 | Magazine size |
| 0x58–0x64 | 7 × 2 | Model kick, recoil progression/fade, push factor |
| 0x66 / 0x67 | 1 each | Automatic flag / tail padding |

| Record | VA | Delay | Damage | Spread | Recoil | Magazine | Automatic |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Subgun | 0x0056BE60 | 80 ms | 16 | 45 | 15 | 30 | Yes |
| Assault rifle | 0x0056BF30 | 120 ms | 22 | 18 | 30 | 20 | Yes |

REA read all 936 bytes, Evidence ev_3074eec9c68d8cc4b2471271d7fb91c52f5563ec5d68bdde8032cf6e826d7f96. They exactly match the original PE file bytes in that region. See [all records](../phase2/gun-table-independent.json), [REA bytes](../phase2/gun-table-bytes.json), and [cross-checks](../phase2/layout-crosschecks.json).

## 3. Weapon and combat mathematics

| Analyst label | Entry VA | Saved decompilation |
| --- | --- | --- |
| gun::attack | 0x004C7200 | [C](../phase2/gun-attack.c) |
| weapon::attackphysics | 0x004C8BA0 | [C](../phase2/weapon-attackphysics.c) |
| Assault spread / recoil | 0x004C66E0 / 0x004C66A0 | [spread](../phase2/assault-dynspread.c), [recoil](../phase2/assault-dynrecoil.c) |
| Subgun spread | 0x004C6E50 | [C](../phase2/subgun-dynspread.c) |
| Hit/ray damage | 0x004C9510 | [C](../phase2/ray-damage.c) |
| playerstate damage reduction | 0x0041C130 | [C](../phase2/playerstate-damage.c) |

### Timing and C++ references

The firing method tests now - owner_last_action - *gunwait_reference. An allowed shot increments shots, invokes virtual physics/effects, loads signed int16(info+0x48) into the cooldown, and decrements the magazine integer. The reference members are addresses, so writing weapon+0x14 itself would not describe what this code does: it dereferences that address. The automatic flag is read at info+0x66. Empty-magazine handling adds 250 ms and can invoke autoreload.

Simplified analyst reconstruction, omitting other branches:

~~~cpp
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
~~~

The stored delays imply theoretical rates of 60000/120 = 500 rounds/min for the rifle and 60000/80 = 750 for the subgun. These are calculations, not measured gameplay rates.

### Spread and recoil

| Shot-counter s | s <= 0 | s == 1 | s == 2 | s > 2 |
| --- | ---: | ---: | ---: | ---: |
| Assault spread | 18 | 23 | 33 | 55 |
| Subgun spread | 45 | 50 | 55 | 70 |

The firing method increments shots before physics. A fresh zero counter therefore reaches s==1 on its first allowed shot. Base-table spread and effective firing spread are distinct stages of the compiled calculation.

For D=|to-from|>0, physics adds independent coordinate perturbations (random(spread)-spread/2)*D*0.001. It adds velocity kickback along (to-from) with factor -0.01*dynrecoil/D and a crouching multiplier of 0.75. The spread/2 term uses integer division (for example, 23/2 becomes 11). Assault dynamic recoil is 30 - 0.01*(rng & 7).

The normal camera-pitch branch is min((shots/recoil_increase)^2 + recoil_base/10, max_recoil/10). For the rifle's stored parameters this is min((shots/3)^2 + 2.5, 5). The full C file retains the separate test/debug branch.

### Damage reduction

The ray helper reads signed base damage through player+0x364 -> weapon+0x0C -> info+0x4A. The reduction helper receives input damage and gun ID, reads piercing from the indexed record, and operates on the playerstate subobject. Its health/armour offsets this+4/+8 become full-player +0xEC/+0xF0.

~~~text
armour <= 25: ad = trunc(0.64 * armour)
armour <= 50: ad = trunc(0.68 * armour) - 1
otherwise:    ad = trunc(0.16 * armour) + 25
armour_loss  = trunc(ad * damage / 100)
damage_saved = trunc(armour_loss - armour_loss * piercing / 100)
health_loss  = damage - damage_saved
~~~

Worked helper example: damage 22, armour 100, piercing 0 produce armour_loss 9 and health_loss 13. From health/armour 100/100, the helper leaves 87/91. Hit-location/mode logic elsewhere can change the input damage. Its INT_MAX branch clears health and armour.

## 4. Replay format established in the executable

| Role | Entry VA | Compiled observations |
| --- | --- | --- |
| Playback setup | 0x00497E10 | Reads 0x1AC, compares 16 magic bytes, checks version/protocol |
| Recording setup | 0x00498990 | Emits 0x1AC header; records welcome data on channel 1 |
| Frame writer | 0x004991D0 | Queues a 12-byte stamp followed by payload bytes |
| Playback loop within server tick | 0x00489720 | Reads channel/length, exact payload, then next timestamp |
| Worker/finalization | 0x00499320 | Emits {-1,-1,0x58}, 24 digest bytes, 64 signature bytes |
| Welcome metadata | 0x004909F0 | Writes 3, count, 42, map string, mode, size, revision, salt |
| Gzip open | 0x0042B6C0 | Uses raw DEFLATE plus explicit gzip framing |
| Gzip header read | 0x0042B480 | Checks 1F 8B 08 and optional gzip fields |

Raw C files are linked by label in [pseudocode-index.json](../phase2/pseudocode-index.json).

### Compression envelope

~~~text
gzip header | DEFLATE(demo header + records) | gzip CRC32 / ISIZE trailer
~~~

The demo magic is inside the decompressed stream. Gzip-open calls inflateInit2_/deflateInit2_ with windowBits=-15 because gzstream handles the gzip envelope itself. The gzip reader explicitly tests bytes 1F,8B,08 and processes optional fields. A parser should use gzip decompression and validate the complete stream.

### Decompressed header: 428 bytes

| Offset decimal / hex | Size | Field |
| --- | ---: | --- |
| 0 / 0x000 | 16 | ASCII ASSAULTCUBE_DEMO, **no terminating NUL** |
| 16 / 0x010 | 4 | Signed LE demo version; writer emits 2 |
| 20 / 0x014 | 4 | Signed LE protocol; official writer emits 1300 / 0x514 |
| 24 / 0x018 | 80 | Description buffer |
| 104 / 0x068 | 322 | Player-list buffer |
| 426 / 0x1AA | 2 | ABI tail padding |
| 428 / 0x1AC | — | First record |

The compiled reader requires read(...)==0x1AC, and the writer feeds exactly 0x1AC bytes into recording. This confirms the padding instead of relying only on source sizes. The reader accepts 1300 and -1300; retain/report the signed value.

Magic-byte Evidence ev_5f9ef0c4e07fc4454073a14cfaa5b72c1382595e26db9b95996f2d57032aa934 observes hex 41535341554c54435542455f44454d4f. The executable's C string literal has a storage terminator; the 16-byte file field does not contain it.

Analyst reconstruction:

~~~cpp
if (read(header, 428) != 428) reject();
if (memcmp(header.magic, "ASSAULTCUBE_DEMO", 16) != 0) reject();
if (header.version != 2) reject();
if (header.protocol != 1300 && header.protocol != -1300) reject();
~~~

Description and player-list strings must be bounded by their respective buffers. Padding is not a semantic field.

### Normal frames and special final record

| Relative offset | Size | Interpretation |
| ---: | ---: | --- |
| 0 | 4 | Signed LE game milliseconds |
| 4 | 4 | Signed LE channel |
| 8 | 4 | Signed LE payload length |
| 12 | length | Raw recorded channel payload |

The writer's contiguous locals are {game_millis,channel,len}, queued with size0xC. Source corroboration labels channel 0 as positions, channel 1 as messages, channel 2 as file data.

Finalization explicitly writes {-1,-1,88}, then 24 digest bytes and 64 signature bytes: 100 bytes including stamp. Exclude this record from duration and match-event counts. Structural presence does not verify the signature. Source indicates the hash state can reset at intermission, so the final digest is not necessarily a whole-file hash.

### Initial metadata and payload encoding

Recording setup calls the welcome builder and records it on channel 1. The compiled prefix is:

~~~text
putint(3)             SV_WELCOME
putint(client_count)
putint(42)            SV_MAPCHANGE
sendstring(map_name)  each char through putint, followed by zero
putint(game_mode)
putint(map_download_size)
putint(map_revision)
putint(game_salt)
... more messages can follow in this same payload
~~~

Recover map/mode from this structured data. Header description is supplementary text. Derive recorded duration from normal timestamps and state whether intermission is included.

The integer writer at 0x0051DB60 uses:
- one signed byte for -126..127;
- 0x80 plus LE int16 for other int16 values;
- 0x81 plus LE int32 otherwise.

These are 1/3/5-byte forms. Ghidra omitted some local-byte assignments in this writer's C, so sentinel stores were verified in [putint.asm.txt](../phase2/putint.asm.txt). At0x0051DC30, putuint uses up to four continuation-encoded bytes; at 0x0051DDA0, sendstring repeatedly calls putint then writes zero. Source corroboration supplies decoder details: getuint's fourth byte is full-width with bit 28 sign extension and no fifth byte; getstring narrows decoded values to characters.

A payload can contain multiple messages. Source identifies SV_CLIENT 89 envelopes with client number and bounded subpayload length. Unknown variable-size messages cannot safely be skipped by scanning for plausible later IDs; Phase 3 must report incomplete decoding accurately.

The recorder is linked into this client. Its setup guard restricts recording with local clients and non-multiplayer modes. A working offline single-player recorder has not been assumed. Existing files can be parsed offline; a synthetic classroom fixture can be explicitly labeled.

Full source references, mode/message enums, framing and encoding details: [source-reference.md](../phase2/source-reference/source-reference.md).

## 5. Toolchain, validation, and limitations

The originally connected REA process retained its old environment. A fresh REA 6.9.0 MCP stdio process used the installed Node 24/JDK 25/Ghidra 12.2 paths and opened this exact target.

The first 330,000 ms startup attempt timed out and cleaned up. REA recommended a longer budget; ghidra.startup_timeout_ms was raised to 900,000 ms. A shorter client deadline expired during the next attempt; the client helper was corrected and its late response retained while the same provider attempt continued. Ghidra ultimately reported analysis succeeded, with 721 seconds of analyzer time. Decompiler Switch Analysis cost 209.830 s and Decompiler Parameter ID 173.783 s. No analyzers were disabled.

The [analysis log](../phase2/ghidra-analysis.log) reports a parameter-analysis timeout for FUN_00482390. Global auto-analysis success is not a claim of perfect recovery of every function. The selected findings have saved decompilation/assembly evidence. Ghidra types/calling conventions remain inferred; indirect flows and undiscovered functions can remain unresolved.

Validation performed:
- exact target SHA-256 and PE metadata recorded;
- RTTI hierarchy and adjustment thunk cross-checked independently;
- property field widths checked against instructions;
- nine gun records read through REA and compared byte-for-byte with the PE file;
- header length independently confirmed in compiled reader and writer;
- 16-byte magic inspected directly;
- record framing, welcome prefix and final record checked in compiled routines;
- official source correspondence and limitations documented.

The canonical [REA evidence bundle](../phase2/rea-evidence-bundle.json) contains 40 records (2,919,784 bytes), including all 20 indexed function records. Local links and indexed Evidence IDs were checked, and the executable SHA-256 still matches the pre-analysis value. Ghidra was closed with cleanup_pending=false, and REA cleared its 40 in-memory records after export. The fixed-width reconstruction is a static-analysis artifact; no executable bytes were modified. No real .dmo sample was parsed, no signature was authenticated, and complete protocol decoding has not been claimed.

## Phase 2 checkpoint

All four requested static-analysis topics are documented: binary triage; key Player/Weapon offsets; firing/physics/damage logic; and replay reader/writer format. Phase 3 is the standalone Python parser and sample demonstration, after the user's confirmation.
