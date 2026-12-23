# Phase 1 — REA and Ghidra environment

Date: 2026-11-16 (Africa/Algiers).

## Scope and checkpoint

This project uses educational static analysis and offline replay parsing only.
No game execution, process attachment, injection, memory editing, or multiplayer
modification is part of this workflow. Phase 2 requires the user's confirmation.

The environment investigation has not opened or decompiled the game executable.
The parser, main report, and presentation belong to the later requested phases.

## Target located

- Workspace: `D:\telechargement\9raya\TP_RE\miniprojet`
- Executable: `AssaultCube 1.3.0.2\bin_win32\ac_client.exe`
- File size observed: 1,631,744 bytes.
- No `.dmo` file was returned by the workspace file scan.
- The directory name is a version label; the executable's build identity and
  architecture still require Phase 2 evidence.

## Initial observations

| Component | Observation |
| --- | --- |
| Shell Node.js | `C:\Program Files\nodejs\node.exe`, version 20.20.2 |
| REA's configured Node.js | `C:\Users\<user>\AppData\Local\Programs\nodejs-v24.22.3\node.exe`, version 24.22.3 |
| REA package | `rea-agents` 6.9.0, already cached and registered for Codex |
| MCP connection | `binary_session` returned successfully; no target open |
| Codex registration | Existing registration reported aligned by the CLI doctor |
| Initial Ghidra availability | Unavailable: `GHIDRA_INSTALL_DIR` unset |
| Initial Java availability | `JAVA_HOME` unset; `java` absent from the shell PATH |
| Python | `C:\Python314\python.exe` available |

The shell's Node 20 is not the runtime used by the connected REA server. Reuse
the installed Node 24 and REA entry point; registration setup is not needed.
The complete initial MCP diagnostic is saved in
[`evidence/phase1/rea-session-before.json`](../phase1/rea-session-before.json).
This is a readiness diagnostic, not binary-analysis Evidence.

## Portable prerequisites

Installation root: `C:\Users\<user>\AppData\Local\Programs\rea-tools`.

- Ghidra: `ghidra_12.2_PUBLIC`.
- Java: Temurin JDK 25.0.5+8, directory `jdk-25.0.5+8`.
- Downloads and expected SHA-256 digests:
  [`evidence/phase1/download-manifest.json`](../phase1/download-manifest.json).
- Resumable installer: [`setup_rea_tools.py`](setup_rea_tools.py).

Ghidra 12.2 requires a 64-bit JDK 25, according to its
[official release README](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.2_build/README.md#install).
The Ghidra archive checksum is published in the
[official releases](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build).
The Java archive and checksum were selected from the
[official Adoptium API](https://api.adoptium.net/v3/assets/latest/25/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse).
Both archives must match their saved digests before extraction.

Both archives were downloaded, matched their saved SHA-256 digests, and were
extracted successfully. `java -version` and `javac -version` report 25.0.5.

To resume prerequisite installation if interrupted:

```powershell
python .\evidence\technical\setup_rea_tools.py
```

## REA configuration and repeatable verification

REA needs the following scoped environment in
`C:\Users\<user>\.codex\config.toml`. Preserve the existing server command,
arguments, timeouts, and other configuration. A backup is made before editing.

```toml
[mcp_servers.rea.env]
GHIDRA_INSTALL_DIR = 'C:\Users\<user>\AppData\Local\Programs\rea-tools\ghidra_12.2_PUBLIC'
JAVA_HOME = 'C:\Users\<user>\AppData\Local\Programs\rea-tools\jdk-25.0.5+8'
```

Run this from the project workspace:

```powershell
.\evidence\technical\check_rea.ps1
```

The checker uses the existing Node 24 runtime and runs the installed equivalent
of `rea doctor --client codex --provider ghidra --json`. It saves full diagnostics
to `evidence/phase1/doctor-ghidra.json` and prints the selected checks. Its
temporary PATH change affects the checker's process and children only.
Unavailable engines outside the selected scope are not prerequisites for this
project.

### Verification result

The selected-scope doctor completed with exit code 0 and `healthy: true`.
All 12 selected checks passed, including Node, Ghidra version, headless launcher,
Windows x64 native decompiler, Java/JDK, native Windows authority controls,
temporary-directory access, and the Codex registration. Full output is in
[`evidence/phase1/doctor-ghidra.json`](../phase1/doctor-ghidra.json).

The headless launcher also started with `JAVA_HOME` set and without adding Java
to the shell PATH. It returned its usage banner because no project or import was
requested. Its exit code 1 is the expected missing-arguments outcome, not a
successful binary-analysis run. See
[`evidence/phase1/headless-startup.txt`](../phase1/headless-startup.txt).

REA accepts Ghidra 12.2 as compatible; its doctor names 12.1.4 as the previously
verified build. Importing this particular target through MCP remains a Phase 2
check after reconnection and confirmation.

Only `[mcp_servers.rea.env]` was added to the existing Codex configuration.
The original was backed up to
`C:\Users\<user>\.codex\config.toml.phase1-20261116-005029.backup`.
Parsing and comparison confirmed that all other configuration values were
preserved. No system-wide environment variables were changed.

Restart/reconnect Codex after changing the REA server environment. A CLI doctor
success checks its own environment; it does not prove that the existing MCP
process has loaded the new configuration.

After reconnection, first verify the MCP provider without importing the target:

```json
{"detail":"summary","refresh_candidates":true}
```

Tool: `mcp__rea__binary_session`. Check the Ghidra candidate's availability.

## Next phase, after confirmation

The first target-opening call will be `mcp__rea__open_binary`:

```json
{
  "path": "D:\\telechargement\\9raya\\TP_RE\\miniprojet\\AssaultCube 1.3.0.2\\bin_win32\\ac_client.exe",
  "provider_id": "ghidra"
}
```

Then collect binary identity/triage, references and decompiled functions for
Player/Weapon layout, combat logic, and demo I/O. Record addresses, offsets,
Evidence IDs, uncertainty, and any server-only code absent from the client.
Do not substitute remembered offsets or source from a different build for
observations of the supplied executable.
