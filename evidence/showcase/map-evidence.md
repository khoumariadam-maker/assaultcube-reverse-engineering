# From the doorway to the executable

Target: AssaultCube 1.3.0.2 Windows x86. SHA-256 `5b588e6ff7710fa0170553506a50bfa14750ccb438a154e4ea0e0b1ba621cefb`.

1. REA's Ghidra string search found the map loader's success message at `0x005541c0`. The cross-reference points to `0x004b7cf6`, inside the loader. Its decompilation checks the `ACMP` marker and calls `FUN_004b6540`. [Strings](map-strings.json) · [Reference](loader-xrefs.json) · [Loader](loader-ghidra.json)
2. At `0x004b6540`, Ghidra's decompilation shows a branch beginning `else if (bVar10 == 0xff)`. The loop reads the next byte as a count and copies the previous 16-byte cell that many times. An independent instruction read finds the count load at `0x004b6899` and the cell copy at `0x004b68a0`–`0x004b68af`. [Decoder](decoder-ghidra.json)
3. The drawing square F7 covers cells x=28–31 and y=32–35. At (30,34), the open sample is covered by `FF 27` at decompressed offset 1954, following an open-cell record beginning `04` at 1945. The closed sample is covered by `FF 03` at 1991, following a solid-cell record beginning `00` at 1988. The count and file offset can change with the neighboring cells. [Independent reader](../../showcase/maze_reader.py)

Ghidra output abbreviations are inferred names. Evidence IDs and the original records are in the [REA export](rea-map-bundle.json).
