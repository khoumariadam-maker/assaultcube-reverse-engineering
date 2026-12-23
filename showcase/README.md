# Draw a maze. Walk inside it.

**Khoumari Adam · M2 ESE**

From the project directory, run `python -m showcase.maze`. Use the installed Windows copy of AssaultCube 1.3.0.2 next to this folder.

1. Start with the sample or press **Reset** for a blank drawing. Click to toggle walls. You can also move with the arrow keys and press Space to toggle the selected square.
2. Press **Build level**, then **Launch level**. Walk east from B7 through F7 to the blue-lit finish at K7. Leave F4 open as an alternate route.
3. Back in the editor, close F7 and build again. **Launch level** copies the map command when the game is already running. Switch back to AssaultCube and enter that command in its console. Try the direct route again, then take the alternate route through F4.
4. Press **Show evidence** for any selected square. The editor reports a cell from that square, the file bytes describing it, and the earlier record when a repeat refers back to it.

The build saves a map and matching drawing under a fresh `ese_class_###` name. The map appears under `AssaultCube 1.3.0.2/packages/maps`. To build a sample without the interface, run `python -m showcase.maze --sample open --name ese_rehearsal`. Add `--launch` to open it in a separate local profile.

The open and closed reference drawings use one divider along column F and leave F4 open. With F7 open, the shortest route from B7 to K7 takes nine grid steps. With F7 closed, reaching K7 via F4 takes fifteen.

For a quick rehearsal, open the game locally and enter `/loadmap ese_maze_open`, then `/loadmap ese_maze_closed` to return to the same starting position in the second map. The [backup clip](../output/showcase_backup.mp4) shows the drawing, the two views the stock game rendered, and the bytes for F7. See the [validation record](../evidence/showcase/validation.json) for the checks completed on the laptop.
