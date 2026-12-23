"""Render and verify the classroom showcase report from its Markdown source."""

import html
import os
import re
import sys
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BUILD = Path(__file__).resolve().parent
OUT = ROOT / "output"
SUPPORT = ROOT / "evidence" / "showcase" / "figures"
FONTS = ROOT / "presentation" / "assets"
SOURCE = ROOT / "SHOWCASE_REPORT.md"
TITLE = "Une case, un mur"
sys.path.insert(0, str(BUILD / "v2-packages"))
import markdown

INK = "#101010"
RED = "#E10600"
PALE = "#f1f1f1"


def font(size, bold=False):
    return ImageFont.truetype(FONTS / ("Inter-Bold.ttf" if bold else "Inter-Regular.ttf"), size)


def floor_plans():
    image = Image.new("RGB", (1400, 716), "white")
    draw = ImageDraw.Draw(image)
    cell = 42
    highlights = {(1, 6): ("D", "#eeeeee"), (10, 6): ("A", "#eeeeee")}
    for x0, closed in [(70, False), (780, True)]:
        name = "FERMÉ" if closed else "OUVERT"
        draw.text((x0, 16), name, fill=INK, font=font(35, True))
        draw.text((x0, 63), "F7 est un mur" if closed else "F7 est un passage", fill="#484848", font=font(25))
        top = 132
        for row in range(12):
            draw.text((x0 - 30, top + row * cell + 10), str(row + 1), fill=INK, font=font(17))
            for col in range(12):
                x = x0 + col * cell
                y = top + row * cell
                if row == 0:
                    draw.text((x + 14, top - 28), chr(65 + col), fill=INK, font=font(17))
                wall = col == 5 and row not in {3, 6}
                wall = wall or (col == 5 and row == 6 and closed)
                label, special = highlights.get((col, row), (None, None))
                fill = INK if wall else (special or "#fafafa")
                draw.rectangle((x, y, x + cell, y + cell), fill=fill, outline="#d7d7d7", width=1)
                if label:
                    draw.text((x + 12, y + 8), label, fill=INK, font=font(20, True))
                if col == 5 and row == 6:
                    draw.rectangle((x - 2, y - 2, x + cell + 2, y + cell + 2), outline=RED, width=4)
        route = [(x, 6) for x in range(1, 11)] if not closed else (
            [(x, 6) for x in range(1, 5)] + [(4, y) for y in (5, 4, 3)]
            + [(x, 3) for x in (5, 6)] + [(6, y) for y in (4, 5, 6)]
            + [(x, 6) for x in range(7, 11)]
        )
        centres = [(x0 + x * cell + cell // 2, top + y * cell + cell // 2) for x, y in route]
        draw.line(centres[1:-1], fill="#8c8c8c", width=3, joint="curve")
        draw.text((x0, 655), "D  Départ en B7     A  Arrivée en K7", fill="#484848", font=font(21))
    image.save(SUPPORT / "doorway-plan.png")


def corridor_figures():
    # Identical crop on both images keeps the camera position comparable.
    original = SUPPORT.parent
    for detail in (False, True):
        panel_width = 720
        panel_height = 390 if detail else 405
        sheet = Image.new("RGB", (panel_width * 2 + 14, panel_height + 66), "white")
        draw = ImageDraw.Draw(sheet)
        for index, (filename, label) in enumerate((("open.jpg", "F7 ouverte"), ("closed.jpg", "F7 fermée"))):
            left = index * (panel_width + 14)
            with Image.open(original / filename) as src:
                crop = src.crop((266, 129, 694, 361)) if detail else src.copy()
                panel = crop.resize((panel_width, panel_height), Image.Resampling.LANCZOS)
            sheet.paste(panel, (left, 62))
            draw.text((left + 2, 4), label, fill=INK, font=font(35, True))
            if not detail:
                # Corner marks just outside the opening, aligned on the corresponding wall.
                x1, x2, y1, y2 = left + 305, left + 421, 120, 365
                for x, dx in ((x1, 1), (x2, -1)):
                    for y, dy in ((y1, 1), (y2, -1)):
                        draw.line([(x + dx * 18, y), (x, y), (x, y + dy * 18)], fill="white", width=7)
                        draw.line([(x + dx * 18, y), (x, y), (x, y + dy * 18)], fill=RED, width=4)
        sheet.save(SUPPORT / ("couloir-detail.jpg" if detail else "couloir-f7.jpg"), quality=94)


def render_markdown(text):
    converter = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    return converter.convert(text)


def main():
    SUPPORT.mkdir(parents=True, exist_ok=True)
    floor_plans()
    corridor_figures()
    text = SOURCE.read_text(encoding="utf-8-sig")
    parts = text.split("<!-- page -->")
    sections = []
    for i, part in enumerate(parts, 1):
        group = ("ASSAULTCUBE · LLM ET REA" if i == 1 else "MÉTHODE" if i <= 6 else "PROJETS PUBLICS"
                 if i <= 8 else "ASSAULTCUBE" if i <= 16 else "BILAN" if i <= 18 else "ANNEXES")
        body = render_markdown(part)
        sections.append(f'<article class="sheet"><div class="kicker"><span>M2 ESE · RÉTRO-INGÉNIERIE</span>'
                        f'<span>{group}</span></div>{body}</article>')
    font_uri = (FONTS / "Inter-Variable.ttf").as_uri()
    css = """
    @font-face{font-family:Inter;src:url(FONT);font-weight:100 900}
    :root{--ink:#101010;--muted:#525252;--line:#dadada;--soft:#f5f5f5;--red:#E10600}
    *{box-sizing:border-box}
    body{margin:0;font:11pt/1.48 Inter,Arial,sans-serif;color:var(--ink)}
    .sheet{break-after:page}.sheet:last-child{break-after:auto}
    .kicker{color:var(--muted);font-size:8pt;font-weight:750;letter-spacing:.9pt;
      border-top:2pt solid var(--ink);padding-top:2.6mm;margin:0 0 5mm}
    .sheet:first-child .kicker{border-top-color:var(--red)}
    h1{font-size:39pt;line-height:1.01;letter-spacing:-2.5pt;max-width:150mm;margin:8mm 0 6mm;font-weight:830}
    h2{font-size:28pt;line-height:1.07;letter-spacing:-1.20pt;margin:0 0 8mm;max-width:158mm;font-weight:800}
    h3{font-size:15pt;letter-spacing:-.28pt;margin:5mm 0 2mm;font-weight:790}
    p,li{orphans:2;widows:2}p{margin:2.8mm 0}
    ul,ol{padding-left:6mm;margin:3mm 0}li{margin:1.2mm 0;padding-left:1mm}
    table{border-collapse:collapse;width:100%;margin:4.8mm 0;table-layout:fixed;font-size:10pt;line-height:1.35}
    th,td{border-bottom:.25mm solid var(--line);padding:2.5mm 2mm;text-align:left;vertical-align:top;
      overflow-wrap:anywhere}
    th{background:var(--soft);font-weight:790}
    tr{break-inside:avoid}
    h3{break-after:avoid}
    code,pre{font:9.4pt/1.4 Consolas,monospace;overflow-wrap:anywhere}
    pre{white-space:pre-wrap;background:var(--soft);padding:3mm;break-inside:avoid}
    a{color:var(--ink);text-underline-offset:.17em;text-decoration-color:#777}
    img{max-width:100%;max-height:85mm;display:block;margin:4mm auto;object-fit:contain}
    p:has(>em:only-child),figcaption{font:9pt/1.4 Inter,Arial,sans-serif;color:var(--muted);margin:2mm 0 4mm}
    .gallery{display:grid;grid-template-columns:1fr 1fr;gap:3.5mm;align-items:start;margin:3mm 0;break-inside:avoid}
    .gallery figure{margin:0}.gallery img{width:100%;max-height:52mm;margin:0}
    .selected{border-left:2pt solid var(--red);background:var(--soft);padding:2.5mm 3.5mm;margin:4mm 0}
    .sheet:first-child img{max-height:85mm;margin:8mm auto 2mm}
    .kicker{display:flex;justify-content:space-between;border-top:1pt solid #101010}
    .sheet:first-child .kicker{border-top-color:#101010}
    h1{font-size:54pt;font-weight:900;letter-spacing:-3.2pt;max-width:none}
    .sheet:first-child h1+p{font-size:12pt;letter-spacing:.25pt}
    .sheet:first-child h1+p+p{font-size:17pt;line-height:1.35;margin:7mm 0 5mm;letter-spacing:-.4pt}
    h2{font-size:29pt;max-width:162mm;letter-spacing:-1.3pt}
    figure{margin:5mm 0 3mm;break-inside:avoid}
    figure img,.sheet:first-child figure img{width:100%;max-height:87mm;margin:0;object-fit:contain}
    figcaption,.gallery figcaption{font-size:9pt;line-height:1.4;margin-top:2.5mm}
    .diagram{margin:5mm 0}
    .step{display:grid;grid-template-columns:43mm 1fr;gap:4mm;align-items:baseline;padding:4mm 2mm;border-top:1px solid #d8d8d8}
    .step:first-child{border-top:1.3pt solid #111}
    .step b{font-size:10.2pt}
    .step span{font-size:10.8pt}
    .step strong{font:800 19pt Inter;letter-spacing:-.6pt}
    .step code{font-size:9pt;white-space:normal;background:#f5f5f5}
    .gallery{margin:6mm 0;align-items:start}
    .gallery figure img{max-height:55mm}
    .sheet:first-child figure img{max-height:74mm}
    .sheet:first-child .kicker span:first-child{font-weight:800}
    .phrase{border-block:1pt solid #101010;margin:6mm 0;padding:3mm 0}
    .phrase .line{font-size:15.5pt;letter-spacing:-.4pt;padding:2.5mm 1mm}
    .phrase small{font-size:9pt;font-weight:750;vertical-align:middle;color:#737373;margin-right:6mm}
    .phrase b{background:#101010;color:white;border-radius:1.5mm;padding:0 1.5mm}
    .phrase figcaption{padding:1.5mm 1mm 0}
    .sheet:nth-child(5) .step b{border-left:2pt solid #111;padding-left:2.5mm}
    .sheet:nth-child(6) .step span code{display:inline-block;background:#f3f3f3;padding:1.3mm}
    .sheet:nth-child(12) .step strong{display:inline-block;padding:1mm 2mm;background:#f5f5f5}
    body{font-variant-numeric:tabular-nums}
    """.replace("FONT", font_uri)
    pagefile = BUILD / "showcase-report.html"
    pagefile.write_text(
        '<!doctype html><html lang="fr"><meta charset="utf-8"><base href="'
        + ROOT.as_uri() + '/"><title>' + html.escape(TITLE) + "</title><style>" + css
        + "</style>" + "".join(sections) + "</html>", encoding="utf-8"
    )
    draft = BUILD / "showcase-report-draft.pdf"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(pagefile.as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        missing = page.locator("img").evaluate_all(
            "(images) => images.filter(i => !i.naturalWidth).map(i => i.src)"
        )
        if missing:
            raise ValueError(f"Unresolved images: {missing}")
        page.pdf(
            path=draft, format="A4",
            margin={"top": "16mm", "bottom": "18mm", "left": "19mm", "right": "19mm"},
            print_background=True, display_header_footer=True, header_template="<div></div>",
            footer_template=('<div style="font:9px Arial;color:#484848;width:100%;padding:0 19mm;'
                             'display:flex;justify-content:space-between">'
                             '<span>KHOUMARI ADAM / M2 ESE</span>'
                             '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
        )
        browser.close()
    with pymupdf.open(draft) as document:
        assert len(document) == len(parts), f"{len(document)} PDF pages for {len(parts)} sections"
        contents = [[1, TITLE, 1]]
        for i, part in enumerate(parts[1:], 2):
            heading = re.search(r"^## (.+)$", part, flags=re.MULTILINE)[1]
            page_text = " ".join(document[i - 1].get_text().split())
            assert " ".join(heading.split()) in page_text, (i, heading)
            contents.append([1, heading, i])
        for pdf_page in document:
            for link in pdf_page.get_links():
                if link["kind"] != pymupdf.LINK_LAUNCH:
                    continue
                local = Path(re.sub(r"^/(?=[A-Za-z]:/)", "", link["file"]))
                if not local.is_file() or not local.is_relative_to(ROOT):
                    raise ValueError(f"Missing or external local link: {local}")
                link["file"] = Path(os.path.relpath(local, OUT)).as_posix()
                document.xref_set_key(link["xref"], "A", "<< /S /Launch /F " +
                                      pymupdf.get_pdf_str(link["file"]) + " >>")
        document.set_toc(contents)
        document.set_metadata(dict(document.metadata, author="Khoumari Adam", title=TITLE))
        document.save(OUT / "SHOWCASE_REPORT.pdf", garbage=4, deflate=True)
        thumbnail = Image.new("RGB", (240 * 4, 337 * ((len(document) + 3) // 4)), "#dedede")
        for i, page in enumerate(document):
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(.38, .38))
            thumbnail.paste(Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples),
                            (240 * (i % 4) + 4, 337 * (i // 4) + 4))
        thumbnail.save(BUILD / "showcase-report-contact.png")
        print(f"{len(document)} pages, {len(contents)} bookmarks, no missing images")


if __name__ == "__main__":
    main()
