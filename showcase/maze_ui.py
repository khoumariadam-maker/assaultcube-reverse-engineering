"""Classroom interface for drawing, building, and inspecting a maze."""

import json
import tkinter as tk
from tkinter import font, ttk

from . import maze


PAPER = "#FFFFFF"
INK = "#0A0A0A"
SOFT = "#F5F5F5"
LINE = "#E4E4E4"
MUTED = "#575757"
RED = "#E10600"
PALE_RED = "#FFF1F0"
MONO = "Consolas"
SANS = "Segoe UI"


class MazeWindow:
    def __init__(self, window: tk.Tk):
        global SANS
        SANS = "Inter" if "Inter" in font.families(window) else "Segoe UI"
        self.window = window
        self.walls = maze.sample()
        self.selected = maze.DOOR
        self.build = None
        self.game = None
        self.drag_value = True
        self.status = tk.StringVar(value="Click a square to draw or erase a wall.")
        self.route_status = tk.StringVar()
        self.selection_status = tk.StringVar()
        self.map_name = tk.StringVar(value="Build the drawing to give it a map name.")
        self.show_route = tk.BooleanVar(value=False)
        window.title("Draw a maze | Khoumari Adam")
        window.configure(background=PAPER)
        window.geometry("964x662")
        window.minsize(785, 584)
        window.columnconfigure(0, weight=1)
        window.rowconfigure(1, weight=1)
        self.configure_styles()
        self.header()
        self.workbench()
        self.footer()
        self.refresh()
        self.canvas.focus_set()

    def configure_styles(self):
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("TButton", background=PAPER, foreground=INK, bordercolor=LINE,
                        font=(SANS, 11, "bold"), padding=(12, 8))
        style.map("TButton", background=[("active", SOFT)], bordercolor=[("focus", INK)])
        style.configure("Primary.TButton", background=INK, foreground=PAPER, bordercolor=INK)
        style.map("Primary.TButton", background=[("active", "#313131")], bordercolor=[("focus", RED)])
        style.configure("TCheckbutton", background=PAPER, foreground=INK, font=(SANS, 11))
        style.map("TCheckbutton", background=[("active", PAPER)])

    def header(self):
        top = tk.Frame(self.window, background=PAPER)
        top.grid(row=0, column=0, sticky="ew", padx=26, pady=(18, 12))
        tk.Label(top, text="ASSAULTCUBE  /  LEVEL BUILDER", background=PAPER, foreground=MUTED,
                 font=(SANS, 9, "bold")).pack(anchor="w")
        tk.Label(top, text="Draw a maze. Walk inside it.", background=PAPER, foreground=INK,
                 font=(SANS, 24, "bold")).pack(anchor="w")
        tk.Label(top, text="Click to toggle a wall. Drag to paint or erase. Use arrows and Space for keyboard editing.",
                 background=PAPER, foreground=MUTED, font=(SANS, 10)).pack(anchor="w")

    def workbench(self):
        area = tk.Frame(self.window, background=PAPER)
        area.grid(row=1, column=0, sticky="nsew", padx=26)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(area, background=SOFT, highlightthickness=1,
                                highlightbackground=LINE, highlightcolor=INK, takefocus=True)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<Button-1>", self.press_square)
        self.canvas.bind("<B1-Motion>", self.paint_square)
        for key, direction in {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}.items():
            self.canvas.bind(f"<{key}>", lambda event, step=direction: self.move_selection(*step))
        self.canvas.bind("<space>", lambda event: self.set_wall(self.selected, self.selected not in self.walls))
        side = tk.Frame(area, width=283, background=PAPER)
        side.grid(row=0, column=1, sticky="ns", padx=(20, 0))
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1)
        for row, (name, action) in enumerate((("Build level", self.build_level), ("Launch level", self.launch),
                                             ("Show evidence", self.evidence))):
            ttk.Button(side, text=name, command=action,
                       style="Primary.TButton" if row == 0 else "TButton").grid(
                row=row, column=0, columnspan=2, sticky="ew", pady=(0, 7))
        ttk.Button(side, text="Open sample", command=self.load_sample).grid(row=3, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(side, text="Reset", command=self.reset).grid(row=3, column=1, sticky="ew")
        ttk.Checkbutton(side, text="Show shortest path", variable=self.show_route,
                        command=self.draw).grid(row=4, column=0, columnspan=2, sticky="w", pady=(14, 4))
        self.side_label(side, textvariable=self.route_status, row=5, color=MUTED)
        self.side_label(side, text="CURRENT SQUARE", row=6, small=True)
        self.side_label(side, textvariable=self.selection_status, row=7)
        self.side_label(side, text="LATEST MAP", row=8, small=True)
        self.side_label(side, textvariable=self.map_name, row=9, color=MUTED)

    def side_label(self, parent, *, row, text=None, textvariable=None, color=INK, small=False):
        tk.Label(parent, text=text, textvariable=textvariable, background=PAPER, foreground=color,
                 font=(SANS, 9 if small else 11, "bold" if small else "normal"),
                 wraplength=274, justify="left", anchor="w").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=(13 if small else 1, 1))

    def footer(self):
        footer = tk.Frame(self.window, background=PAPER)
        footer.grid(row=2, column=0, sticky="ew", padx=26, pady=(8, 12))
        tk.Label(footer, textvariable=self.status, background=PAPER, foreground=INK,
                 font=(SANS, 10), anchor="w").pack(fill="x")
        tk.Label(footer, text="KHOUMARI ADAM   ·   M2 ESE", background=PAPER, foreground=MUTED,
                 font=(SANS, 8, "bold"), anchor="w").pack(fill="x", pady=(3, 0))

    def layout(self):
        unit = max(14, (min(self.canvas.winfo_width(), self.canvas.winfo_height()) - 18) // 13)
        return max(4, (self.canvas.winfo_width() - unit * 13) // 2) + unit, 7 + unit, unit

    def draw(self):
        canvas = self.canvas
        canvas.delete("all")
        left, top, unit = self.layout()
        path = maze.find_route(self.walls)
        route = set(path) if self.show_route.get() else set()
        reachable = maze.explore_grid(self.walls) if not path else None
        for i in range(maze.SIZE):
            canvas.create_text(left + (i + .5) * unit, top - unit / 2, text=chr(65 + i), fill=MUTED,
                               font=(SANS, 9, "bold"))
            canvas.create_text(left - unit / 2, top + (i + .5) * unit, text=str(i + 1), fill=MUTED,
                               font=(SANS, 9, "bold"))
        for y in range(maze.SIZE):
            for x in range(maze.SIZE):
                square = (x, y)
                x0, y0 = left + x * unit, top + y * unit
                is_wall = square in self.walls
                unreachable = reachable is not None and square not in reachable
                fill = INK if is_wall else PALE_RED if unreachable else PAPER
                canvas.create_rectangle(x0, y0, x0 + unit, y0 + unit, fill=fill, outline=LINE)
                marker = "S" if square == maze.START else "F" if square == maze.GOAL else "·" if square in route else ""
                if marker:
                    canvas.create_text(x0 + unit / 2, y0 + unit / 2, text=marker, fill=INK,
                                       font=(SANS, 12, "bold"))
        x, y = self.selected
        x0, y0 = left + x * unit, top + y * unit
        canvas.create_rectangle(x0 + 1, y0 + 1, x0 + unit - 1, y0 + unit - 1, outline=RED, width=3)

    def clicked_cell(self, event):
        left, top, unit = self.layout()
        x, y = (event.x - left) // unit, (event.y - top) // unit
        return (x, y) if 0 <= x < maze.SIZE and 0 <= y < maze.SIZE else None

    def press_square(self, event):
        self.canvas.focus_set()
        cell = self.clicked_cell(event)
        if cell is not None:
            self.drag_value = cell not in self.walls
            self.set_wall(cell, self.drag_value)

    def paint_square(self, event):
        cell = self.clicked_cell(event)
        if cell is not None and cell != self.selected:
            self.set_wall(cell, self.drag_value)

    def move_selection(self, dx, dy):
        x, y = self.selected
        self.selected = min(maze.SIZE - 1, max(0, x + dx)), min(maze.SIZE - 1, max(0, y + dy))
        self.refresh()
        return "break"

    def set_wall(self, cell, wall):
        self.selected = cell
        if cell in maze.PROTECTED:
            self.status.set("The start and finish stay open.")
        elif (cell in self.walls) != wall:
            if wall:
                self.walls.add(cell)
            else:
                self.walls.discard(cell)
            self.clear_build()
        self.refresh()
        return "break"

    def clear_build(self):
        self.build = None
        self.status.set("Build the drawing to play this version.")
        self.map_name.set("Build the drawing to give it a map name.")

    def load_sample(self):
        self.walls = maze.sample()
        self.selected = maze.DOOR
        self.clear_build()
        self.refresh()

    def reset(self):
        self.walls.clear()
        self.clear_build()
        self.refresh()

    def refresh(self):
        route = maze.find_route(self.walls)
        self.route_status.set(f"Start to finish · {len(route) - 1} steps" if route else
                              "No route. Open a wall to connect the red area.")
        self.selection_status.set(f"{maze.label(self.selected)} · {'Wall' if self.selected in self.walls else 'Open floor'}")
        self.draw()

    def build_level(self):
        try:
            next_number = next(i for i in range(1, 10000)
                               if not (maze.GAME_MAPS / f"ese_class_{i:03d}.cgz").exists()
                               and not (maze.GAME_MAPS / f"ese_class_{i:03d}.json").exists())
            self.build = maze.build_map(f"ese_class_{next_number:03d}", self.walls, maze.GAME_MAPS)
        except (OSError, ValueError, StopIteration) as error:
            self.status.set(str(error) or "The classroom map names are full.")
            return
        self.map_name.set(f"/loadmap {self.build.name}")
        self.status.set(f"Built {self.build.name} in {self.build.milliseconds:.0f} ms. All 4,096 cells checked.")

    def launch(self):
        if self.build is None:
            self.status.set("Build this version before launching.")
            return
        if self.game is not None and self.game.poll() is None:
            command = f"/loadmap {self.build.name}"
            self.window.clipboard_clear()
            self.window.clipboard_append(command)
            self.status.set(f"Copied {command}. Switch to the game and paste it into its console.")
            return
        try:
            self.game = maze.launch_level(self.build.name)
        except OSError as error:
            self.status.set(str(error))
        else:
            self.status.set(f"Launched {self.build.name} in AssaultCube.")

    def evidence(self):
        if self.build is None:
            self.status.set("Build this version before inspecting its map bytes.")
            return
        try:
            description = maze.describe_square(self.build.map_path, self.selected)
        except (OSError, ValueError) as error:
            self.status.set(str(error))
            return
        view = tk.Toplevel(self.window)
        view.title(f"Map evidence · {maze.label(self.selected)}")
        view.configure(background=PAPER, padx=20, pady=16)
        view.minsize(635, 381)
        view.columnconfigure(0, weight=1)
        view.rowconfigure(1, weight=1)
        tk.Label(view, text="Follow this square into the file", font=(SANS, 17, "bold"),
                 background=PAPER, foreground=INK).grid(row=0, column=0, sticky="w", pady=(0, 10))
        display = tk.Text(view, font=(MONO, 11), wrap="word", width=78, height=14, padx=12, pady=10,
                          background=SOFT, foreground=INK, relief="flat")
        display.grid(row=1, column=0, sticky="nsew")
        display.insert("end", description)
        evidence_file = maze.PROJECT / "showcase" / "map_evidence.json"
        if evidence_file.exists():
            try:
                support = json.loads(evidence_file.read_text(encoding="utf-8-sig"))
                display.insert("end", "\n\nREA / GHIDRA · " + support["address"] + "\n" + support["excerpt"])
                display.insert("end", "\n\n" + support["summary"] + "\n\nSource: " + support["artifact"])
            except (OSError, ValueError, KeyError):
                display.insert("end", "\n\nThe saved REA excerpt could not be read.")
        else:
            display.insert("end", "\n\nNo local REA excerpt is available. The values above were read directly from the map.")
        display.configure(state="disabled")
        ttk.Button(view, text="Close", command=view.destroy).grid(row=2, column=0, sticky="e", pady=(10, 0))
        view.bind("<Escape>", lambda event: view.destroy())


def run():
    window = tk.Tk()
    MazeWindow(window)
    window.mainloop()
