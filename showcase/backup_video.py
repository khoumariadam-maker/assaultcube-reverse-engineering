"""Build a silent classroom backup from saved drawings and in-game screenshots."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from . import maze

WIDTH, HEIGHT = 1280, 720
INK = "#0A0A0A"
MUTED = "#575757"
LINE = "#DBDBDB"
RED = "#E10600"
WHITE = "#FFFFFF"
PALE = "#FFF1F0"
FONT_DIR = maze.PROJECT / "presentation" / "assets"
EVIDENCE = maze.PROJECT / "evidence" / "showcase"
OUTPUT = maze.PROJECT / "output" / "showcase_backup.mp4"


def text(draw, xy, message, size=24, kind="Regular", fill=INK):
    draw.multiline_text(xy, message, font=ImageFont.truetype(FONT_DIR / f"Inter-{kind}.ttf", size),
                        fill=fill, spacing=6)


def slide(name, title, subtitle):
    image = Image.new("RGB", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(image)
    text(draw, (54, 33), name.upper(), 16, "Bold", MUTED)
    text(draw, (52, 59), title, 50, "Black")
    text(draw, (55, 123), subtitle, 22, fill=MUTED)
    draw.line((54, 676, 1226, 676), fill=LINE)
    text(draw, (54, 687), "KHOUMARI ADAM  /  M2 ESE", 14, "Bold", MUTED)
    return image, draw


def grid(draw, left, top, unit, walls, path=False):
    route = set(maze.find_route(walls)) if path else set()
    for x in range(maze.SIZE):
        text(draw, (left + x * unit + unit / 3, top - 22), chr(65 + x), 13, "Bold", MUTED)
    for y in range(maze.SIZE):
        text(draw, (left - 25, top + y * unit + unit / 4), f"{y + 1:>2}", 13, "Bold", MUTED)
        for x in range(maze.SIZE):
            sq = x, y
            xx, yy = left + x * unit, top + y * unit
            is_wall = sq in walls
            draw.rectangle((xx, yy, xx + unit, yy + unit), fill=INK if is_wall else WHITE, outline=LINE)
            if sq in (maze.START, maze.GOAL):
                text(draw, (xx + unit / 3, yy + unit / 5), "D" if sq == maze.START else "A", 15, "Bold")
            elif sq in route:
                mid_x, mid_y = xx + unit / 2, yy + unit / 2
                draw.ellipse((mid_x - 3, mid_y - 3, mid_x + 3, mid_y + 3), fill=MUTED)
            if sq == maze.DOOR:
                draw.rectangle((xx + 1, yy + 1, xx + unit - 1, yy + unit - 1), outline=RED, width=3)


def build_slide():
    image, draw = slide("2 / Prédiction sur le plan", "Dessinez un labyrinthe. Explorez-le.",
                        "On ferme le passage direct et on garde un autre chemin.")
    for left, closed in ((74, False), (662, True)):
        label = "F7 FERMÉ" if closed else "F7 OUVERT"
        text(draw, (left, 175), label, 25, "Bold")
        grid(draw, left, 245, 30, maze.sample(closed), path=True)
        text(draw, (left, 625), "15 déplacements sur la grille, via F4" if closed else "9 déplacements sur la grille, via F7",
             21)
    return image


def place_image(canvas, source, left, top, w, h):
    photo = Image.open(source).convert("RGB")
    photo.thumbnail((w, h), Image.Resampling.LANCZOS)
    canvas.paste(photo, (left + (w - photo.width) // 2, top + (h - photo.height) // 2))


def game_slide(open_image, closed_image):
    both = open_image.is_file() and closed_image.is_file()
    image, draw = slide("4 / Vérification dans AssaultCube", "Une case change le chemin",
                        "Le jeu d’origine a chargé les deux cartes. Voici les vues depuis le départ.")
    for left, path, title, explanation in (
        (54, open_image, "F7 OUVERT", "On voit le passage direct."),
        (650, closed_image, "F7 FERMÉ", "Un mur ferme le passage."),
    ):
        if path.is_file():
            if not both:
                left = 288
            text(draw, (left, 181), title, 27, "Bold")
            place_image(image, path, left, 229, 704 if not both else 576, 396 if not both else 324)
            text(draw, (left, 632 if not both else 579), explanation, 21)
    return image


def editor_slide():
    image, draw = slide("1 / Le point de départ", "Que devient F7 dans le jeu ?",
                        "Je sélectionne une case du dessin, puis je compare deux cartes.")
    place_image(image, EVIDENCE / "figures" / "editeur-f7.png", 54, 166, 760, 490)
    text(draw, (837, 231), "F7", 62, "Black")
    text(draw, (841, 315), "Sur la ligne 7,\nle cadre rouge indique\nla case sélectionnée.", 23)
    text(draw, (841, 461), "Une carte la laisse ouverte.\nL’autre la ferme.", 23, "Bold")
    return image


def file_slide():
    image, draw = slide("3 / Vérification dans le fichier", "Retrouver F7 dans les octets",
                        "La case du plan couvre les cases x=28–31 et y=32–35 dans le jeu.")
    draw.rectangle((54, 193, 1226, 303), fill="#F5F5F5")
    text(draw, (76, 206), "OUVERT", 18, "Bold", MUTED)
    text(draw, (74, 237), "FF 27", 39, "Black")
    text(draw, (310, 216), "Position 1 954 · Copier la case ouverte 39 fois.", 23)
    text(draw, (310, 255), "L’octet 04 indique que la case copiée est ouverte.", 23, "Bold")
    draw.rectangle((54, 319, 1226, 429), fill=PALE)
    text(draw, (76, 332), "FERMÉ", 18, "Bold", RED)
    text(draw, (74, 362), "FF 03", 39, "Black")
    text(draw, (310, 341), "Position 1 991 · Copier la case pleine trois fois.", 23)
    text(draw, (310, 380), "L’octet 00 indique que la case copiée est pleine.", 23, "Bold")
    evidence_path = maze.PROJECT / "showcase" / "map_evidence.json"
    if evidence_path.is_file():
        evidence = json.loads(evidence_path.read_text(encoding="utf-8-sig"))
    else:
        raw = EVIDENCE / "decoder-ghidra.json"
        result = json.loads(raw.read_text(encoding="utf-8-sig")) if raw.is_file() else {}
        evidence = {"address": result["parameters"]["procedure"]} if result else None
    if evidence:
        text(draw, (55, 472), f"REA / GHIDRA  ·  {evidence['address']}", 19, "Bold", MUTED)
        text(draw, (55, 506), "else if (bVar10 == 0xff)", 25, "Bold")
        text(draw, (55, 543), "Le décodeur lit le nombre de copies de la case précédente.", 23)
    else:
        text(draw, (55, 486), "CONTRÔLE INDÉPENDANT", 19, "Bold", MUTED)
        text(draw, (55, 523), "Le lecteur a reconstruit les 4 096 cases du fichier.", 25)
    text(draw, (55, 610), "Les positions se comptent depuis le début du fichier décompressé.", 19, fill=MUTED)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open", type=Path, default=EVIDENCE / "open.jpg")
    parser.add_argument("--closed", type=Path, default=EVIDENCE / "closed.jpg")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    slides = [(editor_slide(), 6), (build_slide(), 6), (file_slide(), 8)]
    if args.open.is_file() or args.closed.is_file():
        slides.append((game_slide(args.open, args.closed), 7))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        manifest = []
        for i, (slide_image, duration) in enumerate(slides):
            name = f"{i}.png"
            slide_image.save(work / name)
            manifest.extend((f"file '{name}'", f"duration {duration}"))
        manifest.append(f"file '{name}'")
        (work / "slides.txt").write_text("\n".join(manifest), encoding="ascii")
        subprocess.run([
            imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(work / "slides.txt"),
            "-r", "24", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(args.output.resolve()),
        ], check=True)
    print(f"Built {len(slides)} slides · {sum(duration for _, duration in slides)} s · {args.output}")


if __name__ == "__main__":
    main()
