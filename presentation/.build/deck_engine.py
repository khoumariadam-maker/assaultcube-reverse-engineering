"""Layout engine: one slide description rendered to an editable PPTX and to HTML/PDF.

Design system of the original deck ("Draw a Maze"): Inter / Inter Black, 72 px margins,
thin grey rules, flat light-grey panels, red #E10600 used sparingly.

Coordinates are CSS pixels on a 1280 x 720 slide (1 px = 9525 EMU = 0.75 pt).
Inline markup in text: **bold**, `code`, {{accent}}. "- " starts a bullet, "  - " a sub-bullet.
"""

from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FONT = "Inter"
FONT_BLACK = "Inter Black"
MONO = "Consolas"
LINE_HEIGHT = 1.2
TRACK = -0.012  # letter spacing in em, as in the original deck

C = dict(ink="#0A0A0A", gray="#5E5E5E", light="#8C8C8C", line="#D9D9D9", soft="#F2F2F2",
         red="#E10600", pink="#FFF1F0", white="#FFFFFF", mid="#BDBDBD", dark="#3A3A3A")

PX = 9525


def emu(v: float) -> Emu:
    return Emu(int(round(v * PX)))


def rgb(hexcolor: str) -> RGBColor:
    return RGBColor.from_string(hexcolor.lstrip("#"))


def french(text: str) -> str:
    text = re.sub(r" ([?!:;»])", " \\1", text)
    return text.replace("« ", "« ")


TOKEN = re.compile(r"(\*\*.+?\*\*|`.+?`|\{\{.+?\}\})")


def runs(text: str):
    out = []
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            out.append((part[2:-2], "bold"))
        elif part.startswith("`"):
            out.append((part[1:-1], "code"))
        elif part.startswith("{{"):
            out.append((part[2:-2], "accent"))
        else:
            out.append((part, "plain"))
    return out


@dataclass
class Slide:
    title: str
    notes: str = ""
    items: list = field(default_factory=list)

    # ---- primitives -------------------------------------------------------
    def text(self, x, y, w, h, value, size=22, *, bold=False, color=C["ink"], font=FONT,
             align="left", valign="top", gap=0.4, accent=C["red"], mono=False, bullet_color=None,
             lh=LINE_HEIGHT):
        if isinstance(value, str):
            value = value.split("\n")
        if not mono:
            value = [french(p) for p in value]
        self.items.append(dict(kind="text", x=x, y=y, w=w, h=h, paras=value, size=size, bold=bold,
                               color=color, font=MONO if mono else font, align=align, valign=valign,
                               gap=gap, accent=accent, mono=mono, bullet_color=bullet_color or accent, lh=lh))

    def rect(self, x, y, w, h, fill=C["soft"], *, stroke=None, stroke_w=1.5):
        self.items.append(dict(kind="rect", x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, stroke_w=stroke_w))

    def oval(self, x, y, w, h, fill=C["ink"], *, stroke=None, stroke_w=2):
        self.items.append(dict(kind="oval", x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, stroke_w=stroke_w))

    def poly(self, points, fill):
        self.items.append(dict(kind="poly", points=points, fill=fill))

    def image(self, path, x, y, w, h, alt="", border=False):
        from PIL import Image
        with Image.open(path) as im:
            iw, ih = im.size
        scale = min(w / iw, h / ih)
        dw, dh = iw * scale, ih * scale
        self.items.append(dict(kind="image", path=str(path), x=x + (w - dw) / 2, y=y + (h - dh) / 2,
                               w=dw, h=dh, alt=alt, border=border))
        return x + (w - dw) / 2, y + (h - dh) / 2, dw, dh

    def table(self, x, y, w, cols, rows, *, size=18, h=None, header=True, first_bold=True, pad=(10, 6),
              aligns=None):
        rows = [[french(c) for c in r] for r in rows]
        total = sum(cols)
        widths = [w * c / total for c in cols]
        self.items.append(dict(kind="table", x=x, y=y, w=w, h=h, widths=widths, rows=rows, size=size,
                               header=header, first_bold=first_bold, pad=pad,
                               aligns=aligns or ["left"] * len(cols)))

    # ---- shapes built from primitives ---------------------------------------
    def rule(self, x, y, w, color=C["line"], thick=1):
        self.rect(x, y, w, thick, color)

    def vrule(self, x, y, h, color=C["line"], thick=1):
        self.rect(x, y, thick, h, color)

    def caption(self, x, y, w, value, color=C["gray"], size=15):
        self.text(x, y, w, 22, value.upper(), size, bold=True, color=color)

    def arrow(self, x, y, w, h, direction="right", fill=C["light"]):
        if direction in ("right", "left"):
            t = h * 0.24
            head = min(w * 0.6, h * 0.8)
            if direction == "right":
                pts = [(x, y + h / 2 - t / 2), (x + w - head, y + h / 2 - t / 2), (x + w - head, y),
                       (x + w, y + h / 2), (x + w - head, y + h), (x + w - head, y + h / 2 + t / 2),
                       (x, y + h / 2 + t / 2)]
            else:
                pts = [(x + w, y + h / 2 - t / 2), (x + head, y + h / 2 - t / 2), (x + head, y),
                       (x, y + h / 2), (x + head, y + h), (x + head, y + h / 2 + t / 2),
                       (x + w, y + h / 2 + t / 2)]
        else:
            t = w * 0.24
            head = min(h * 0.6, w * 0.8)
            if direction == "down":
                pts = [(x + w / 2 - t / 2, y), (x + w / 2 + t / 2, y), (x + w / 2 + t / 2, y + h - head),
                       (x + w, y + h - head), (x + w / 2, y + h), (x, y + h - head),
                       (x + w / 2 - t / 2, y + h - head)]
            else:
                pts = [(x + w / 2 - t / 2, y + h), (x + w / 2 + t / 2, y + h), (x + w / 2 + t / 2, y + head),
                       (x + w, y + head), (x + w / 2, y), (x, y + head), (x + w / 2 - t / 2, y + head)]
        self.poly(pts, fill)

    def half_disc(self, cx, cy, r, fill):
        pts = [(cx, cy - r)] + [(cx + r * math.sin(a), cy - r * math.cos(a))
                                for a in [i * math.pi / 24 for i in range(25)]]
        self.poly(pts, fill)

    def ball(self, cx, cy, r, level):
        """Harvey ball: 0 empty, 0.5 half, 1 full."""
        if level >= 1:
            self.oval(cx - r, cy - r, 2 * r, 2 * r, C["red"])
            return
        self.oval(cx - r, cy - r, 2 * r, 2 * r, C["white"], stroke=C["ink"], stroke_w=2)
        if level > 0:
            self.half_disc(cx, cy, r - 1, C["ink"])

    def code(self, x, y, w, h, value, size=16, *, label=None):
        self.rect(x, y, w, h, C["soft"])
        top = y + 16
        if label:
            self.caption(x + 20, y + 12, w - 40, label, size=12.5)
            top = y + 40
        self.text(x + 20, top, w - 40, h - (top - y) - 10, value, size, color=C["ink"], mono=True, gap=0,
                  accent=C["red"], lh=1.32)

    def flow(self, x, y, w, h, boxes, *, gap=40, title_size=20, body_size=16, highlight=(), fill=C["soft"]):
        n = len(boxes)
        bw = (w - gap * (n - 1)) / n
        hl = highlight if isinstance(highlight, (list, tuple, set)) else [highlight]
        for i, box in enumerate(boxes):
            bx = x + i * (bw + gap)
            on = i in hl
            self.rect(bx, y, bw, h, C["pink"] if on else fill)
            if on:
                self.rect(bx, y, bw, 4, C["red"])
            th = title_size * 1.25 * (box[0].count("\n") + 1)
            self.text(bx + 14, y + 14, bw - 28, th + 4, box[0], title_size, bold=True,
                      color=C["red"] if on else C["ink"])
            if len(box) > 1 and box[1]:
                by = y + 20 + th
                self.text(bx + 14, by, bw - 28, y + h - by - 8, box[1], body_size, color=C["gray"], gap=0.2)
            if i < n - 1:
                aw = min(22, gap - 12)
                self.arrow(bx + bw + (gap - aw) / 2, y + h / 2 - 9, aw, 18, fill=C["light"])

    def bullets(self, x, y, w, h, items, size=21, **kw):
        self.text(x, y, w, h, [i if i.startswith(("- ", "  - ")) else "- " + i for i in items], size, **kw)

    def row(self, x, y, w, label, body, label_w=330, label_size=25, body_size=21, h=78):
        """Explanation row of the original deck: rule, bold label, plain description."""
        self.rule(x, y, w)
        self.text(x, y + 14, label_w - 20, h - 16, label, label_size, bold=True)
        self.text(x + label_w, y + 16, w - label_w, h - 16, body, body_size)

    def big_step(self, n, name, desc, x, y, w, *, n_size=52, name_size=27, desc_size=20, color=C["ink"],
                 h=300):
        self.text(x, y, w, n_size * 1.25, n, n_size, font=FONT_BLACK, color=color)
        lines = name.count("\n") + 1
        self.text(x, y + n_size * 1.3, w, name_size * 1.25 * lines + 4, name, name_size, bold=True)
        top = y + n_size * 1.3 + name_size * 1.25 * lines + 12
        self.text(x, top, w, y + h - top, desc, desc_size, color=C["gray"])


# ---------------------------------------------------------------------------
# PPTX rendering
# ---------------------------------------------------------------------------

def _set_bullet(paragraph, level, size_px, color):
    pPr = paragraph._p.get_or_add_pPr()
    indent = size_px * (1.1 if level == 0 else 1.0)
    left = indent + (0 if level == 0 else size_px * 1.3)
    pPr.set("marL", str(int(left * PX)))
    pPr.set("indent", str(int(-indent * PX)))
    buClr = etree.SubElement(pPr, qn("a:buClr"))
    etree.SubElement(buClr, qn("a:srgbClr")).set("val", color.lstrip("#"))
    etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
    etree.SubElement(pPr, qn("a:buChar")).set("char", "•" if level == 0 else "–")


def _no_bullet(paragraph):
    etree.SubElement(paragraph._p.get_or_add_pPr(), qn("a:buNone"))


def _fill_paragraph(p, text, font, accent, size_px, color, base_bold=False):
    for chunk, style in runs(text):
        r = p.add_run()
        r.text = chunk
        f = r.font
        f.size = Pt(size_px * 0.75)
        f.name = font
        f.bold = (base_bold or style in ("bold", "accent")) and font != FONT_BLACK
        f.color.rgb = rgb(accent if style == "accent" else color)
        if style == "code":
            f.name = MONO
            f.size = Pt(size_px * 0.75 * 0.9)
        elif font != MONO:
            r._r.get_or_add_rPr().set("spc", str(int(round(TRACK * size_px * 0.75 * 100))))


def _shape_fill(shape, fill, stroke, stroke_w):
    if fill == "none":
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    if stroke:
        shape.line.color.rgb = rgb(stroke)
        shape.line.width = Pt(stroke_w * 0.75)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False


def render_pptx(slides: list[Slide], out: Path, *, author: str, title: str):
    prs = Presentation()
    prs.slide_width = emu(1280)
    prs.slide_height = emu(720)
    blank = prs.slide_layouts[6]
    for sd in slides:
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(C["white"])
        for it in sd.items:
            k = it["kind"]
            if k in ("rect", "oval"):
                shape = s.shapes.add_shape(MSO_SHAPE.RECTANGLE if k == "rect" else MSO_SHAPE.OVAL,
                                           emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
                _shape_fill(shape, it["fill"], it["stroke"], it["stroke_w"])
            elif k == "poly":
                pts = it["points"]
                fb = s.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
                fb.add_line_segments([(emu(px), emu(py)) for px, py in pts[1:]], close=True)
                shape = fb.convert_to_shape()
                _shape_fill(shape, it["fill"], None, 0)
            elif k == "image":
                pic = s.shapes.add_picture(it["path"], emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
                if it["alt"]:
                    pic._element.nvPicPr.cNvPr.set("descr", it["alt"])
                if it["border"]:
                    pic.line.color.rgb = rgb(C["line"])
                    pic.line.width = Pt(0.75)
            elif k == "text":
                tb = s.shapes.add_textbox(emu(it["x"]), emu(it["y"]), emu(it["w"]), emu(it["h"]))
                tf = tb.text_frame
                tf.word_wrap = True
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                                      "bottom": MSO_ANCHOR.BOTTOM}[it["valign"]]
                for i, para in enumerate(it["paras"]):
                    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                    level = None
                    if not it["mono"]:
                        if para.startswith("  - "):
                            level, para = 1, para[4:]
                        elif para.startswith("- "):
                            level, para = 0, para[2:]
                    size = it["size"] * (0.92 if level == 1 else 1)
                    p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                                   "right": PP_ALIGN.RIGHT}[it["align"]]
                    p.line_spacing = Pt(size * 0.75 * it["lh"])
                    if i < len(it["paras"]) - 1:
                        p.space_after = Pt(size * 0.75 * it["gap"])
                    if level is None:
                        _no_bullet(p)
                    else:
                        _set_bullet(p, level, size, it["bullet_color"])
                    _fill_paragraph(p, para or " ", it["font"], it["accent"], size, it["color"], it["bold"])
            elif k == "table":
                rows, widths = it["rows"], it["widths"]
                gt = s.shapes.add_table(len(rows), len(widths), emu(it["x"]), emu(it["y"]), emu(it["w"]),
                                        emu(30 * len(rows)))
                tbl = gt.table
                tblPr = tbl._tbl.tblPr
                style = tblPr.find(qn("a:tableStyleId"))
                if style is None:
                    style = etree.SubElement(tblPr, qn("a:tableStyleId"))
                style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
                tblPr.set("firstRow", "0")
                tblPr.set("bandRow", "0")
                for ci, wpx in enumerate(widths):
                    tbl.columns[ci].width = emu(wpx)
                head_h = it["size"] * LINE_HEIGHT + 2 * it["pad"][1]
                body_h = head_h
                if it["h"]:
                    n_body = max(1, len(rows) - (1 if it["header"] else 0))
                    body_h = max(head_h, (it["h"] - (head_h if it["header"] else 0)) / n_body)
                for ri, row in enumerate(rows):
                    head = it["header"] and ri == 0
                    tbl.rows[ri].height = emu(head_h if head else body_h)
                    for ci, value in enumerate(row):
                        cell = tbl.cell(ri, ci)
                        cell.margin_left = cell.margin_right = emu(it["pad"][0])
                        cell.margin_top = cell.margin_bottom = emu(it["pad"][1])
                        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = rgb(C["soft"] if head else C["white"])
                        tf = cell.text_frame
                        tf.word_wrap = True
                        for li, line in enumerate(value.split("\n")):
                            p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
                            p.line_spacing = Pt(it["size"] * 0.75 * LINE_HEIGHT)
                            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                                           "right": PP_ALIGN.RIGHT}[it["aligns"][ci]]
                            size = it["size"] * (0.8 if head else 1)
                            color = C["gray"] if head else C["ink"]
                            text = line.upper() if head else line
                            bold = head or (it["first_bold"] and ci == 0)
                            _fill_paragraph(p, text, FONT, C["red"], size, color, bold)
                        tcPr = cell._tc.get_or_add_tcPr()
                        for edge in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                            ln = etree.SubElement(tcPr, qn(edge))
                            if edge == "a:lnB" or (edge == "a:lnT" and ri == 0):
                                ln.set("w", "12700")
                                sf = etree.SubElement(ln, qn("a:solidFill"))
                                color = C["ink"] if (edge == "a:lnT" or head) else C["line"]
                                etree.SubElement(sf, qn("a:srgbClr")).set("val", color.lstrip("#"))
                            else:
                                ln.set("w", "0")
                                etree.SubElement(ln, qn("a:noFill"))
                        for f in tcPr.findall(qn("a:solidFill")):
                            tcPr.remove(f)
                            tcPr.append(f)
        if sd.notes:
            s.notes_slide.notes_text_frame.text = sd.notes
    prs.core_properties.author = author
    prs.core_properties.title = title
    prs.save(out)


# ---------------------------------------------------------------------------
# HTML rendering (PDF and previews)
# ---------------------------------------------------------------------------

def _html_runs(text, accent, size):
    out = []
    for chunk, style in runs(text):
        e = html.escape(chunk)
        if style == "bold":
            out.append(f"<b>{e}</b>")
        elif style == "accent":
            out.append(f'<b style="color:{accent}">{e}</b>')
        elif style == "code":
            out.append(f'<code style="font-size:{size * 0.9:.2f}px">{e}</code>')
        else:
            out.append(e)
    return "".join(out)


def font_css():
    var = (ASSETS / "Inter-Variable.ttf").as_uri()
    black = (ASSETS / "Inter-Black.ttf").as_uri()
    return (f"@font-face{{font-family:Inter;src:url({var});font-weight:100 900}}"
            f"@font-face{{font-family:'Inter Black';src:url({black});font-weight:400 900}}")


def render_html(slides: list[Slide], out: Path, title: str):
    sections = []
    for idx, sd in enumerate(slides):
        parts = []
        for it in sd.items:
            k = it["kind"]
            place = f'left:{it.get("x", 0):.2f}px;top:{it.get("y", 0):.2f}px;width:{it.get("w", 0):.2f}px;'
            if k in ("rect", "oval"):
                border = f'box-shadow:inset 0 0 0 {it["stroke_w"]}px {it["stroke"]};' if it["stroke"] else ""
                fill = "transparent" if it["fill"] == "none" else it["fill"]
                rad = "border-radius:50%;" if k == "oval" else ""
                parts.append(f'<div class="r" style="{place}height:{it["h"]:.2f}px;background:{fill};{rad}{border}">'
                             "</div>")
            elif k == "poly":
                xs = [p[0] for p in it["points"]]
                ys = [p[1] for p in it["points"]]
                x0, y0 = min(xs), min(ys)
                w, h = max(xs) - x0, max(ys) - y0
                pts = " ".join(f"{px - x0:.2f},{py - y0:.2f}" for px, py in it["points"])
                parts.append(f'<svg class="r" style="left:{x0:.2f}px;top:{y0:.2f}px;overflow:visible" '
                             f'width="{max(w, 1):.2f}" height="{max(h, 1):.2f}"><polygon points="{pts}" '
                             f'fill="{it["fill"]}"/></svg>')
            elif k == "image":
                src = Path(it["path"]).resolve().as_uri()
                border = "outline:1px solid #D9D9D9;" if it["border"] else ""
                parts.append(f'<img class="r" style="{place}height:{it["h"]:.2f}px;{border}" src="{src}" '
                             f'alt="{html.escape(it["alt"])}">')
            elif k == "text":
                paras = []
                for i, para in enumerate(it["paras"]):
                    level = None
                    if not it["mono"]:
                        if para.startswith("  - "):
                            level, para = 1, para[4:]
                        elif para.startswith("- "):
                            level, para = 0, para[2:]
                    size = it["size"] * (0.92 if level == 1 else 1)
                    mb = size * it["gap"] if i < len(it["paras"]) - 1 else 0
                    style = f"font-size:{size:.2f}px;margin-bottom:{mb:.2f}px;line-height:{it['lh']};"
                    bullet = ""
                    if level is not None:
                        indent = size * (1.1 if level == 0 else 1.0)
                        left = indent + (0 if level == 0 else size * 1.3)
                        style += f"padding-left:{left:.2f}px;text-indent:{-indent:.2f}px;"
                        bullet = (f'<span class="bu" style="width:{indent:.2f}px;color:{it["bullet_color"]}">'
                                  f'{"•" if level == 0 else "–"}</span>')
                    body = _html_runs(para, it["accent"], size) if para else "&nbsp;"
                    paras.append(f'<p style="{style}">{bullet}{body}</p>')
                if it["font"] == FONT_BLACK:
                    fam, weight = "'Inter Black'", 900
                elif it["mono"]:
                    fam, weight = "Consolas,monospace", 400
                else:
                    fam, weight = "Inter", 700 if it["bold"] else 400
                track = "" if it["mono"] else f"letter-spacing:{TRACK}em;"
                just = {"top": "flex-start", "middle": "center", "bottom": "flex-end"}[it["valign"]]
                ws = "white-space:pre-wrap;" if it["mono"] else ""
                parts.append(f'<div class="t" data-slide="{idx + 1}" style="{place}height:{it["h"]:.2f}px;'
                             f'color:{it["color"]};font-family:{fam};font-weight:{weight};text-align:{it["align"]};'
                             f'justify-content:{just};{ws}{track}"><div class="in">{"".join(paras)}</div></div>')
            elif k == "table":
                cols = "".join(f'<col style="width:{w:.2f}px">' for w in it["widths"])
                trs = []
                for ri, row in enumerate(it["rows"]):
                    head = it["header"] and ri == 0
                    tds = []
                    for ci, value in enumerate(row):
                        bold = head or (it["first_bold"] and ci == 0)
                        size = it["size"] * (0.8 if head else 1)
                        content = "<br>".join(_html_runs(line.upper() if head else line, C["red"], size)
                                              for line in value.split("\n"))
                        tds.append(f'<td class="{"th" if head else ""}" style="background:{C["soft"] if head else C["white"]};'
                                   f'color:{C["gray"] if head else C["ink"]};font-weight:{700 if bold else 400};'
                                   f'font-size:{size}px;text-align:{it["aligns"][ci]};'
                                   f'padding:{it["pad"][1]}px {it["pad"][0]}px">{content}</td>')
                    hh = it["size"] * LINE_HEIGHT + 2 * it["pad"][1]
                    trs.append((f'<tr style="height:{hh:.2f}px">' if head else "<tr>") + "".join(tds) + "</tr>")
                hlimit = f'data-h="{it["h"]}"' if it["h"] else ""
                fillh = f'height:{it["h"]}px;' if it["h"] else ""
                parts.append(f'<table class="r tb" data-slide="{idx + 1}" {hlimit} style="{place}{fillh}">'
                             f'<colgroup>{cols}</colgroup>{"".join(trs)}</table>')
        sections.append(f'<section aria-label="{html.escape(sd.title)}">' + "".join(parts) + "</section>")
    css = f"""
    {font_css()}
    @page{{size:1280px 720px;margin:0}}
    *{{box-sizing:border-box}}
    body{{margin:0;font-family:Inter,sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
    section{{position:relative;width:1280px;height:720px;overflow:hidden;break-after:page;background:#fff}}
    section:last-child{{break-after:auto}}
    .r,.t{{position:absolute}}
    .t{{display:flex;flex-direction:column}}
    .t p{{margin:0}}
    .bu{{display:inline-block;text-indent:0;font-family:Arial;letter-spacing:0}}
    code{{font-family:Consolas,monospace;letter-spacing:0}}
    img{{object-fit:contain}}
    table.tb{{border-collapse:collapse;table-layout:fixed;line-height:{LINE_HEIGHT};font-family:Inter;
      letter-spacing:{TRACK}em;border-top:1px solid {C["ink"]}}}
    table.tb td{{border-bottom:1px solid {C["line"]};vertical-align:middle;overflow-wrap:anywhere}}
    table.tb td.th{{border-bottom:1px solid {C["ink"]};letter-spacing:.02em}}
    """
    out.write_text(f'<!doctype html><html lang="fr"><meta charset="utf-8"><title>{html.escape(title)}</title>'
                   f"<style>{css}</style><body>{''.join(sections)}</body></html>", encoding="utf-8")


def overflow_check(page):
    return page.evaluate("""() => {
      const bad = [];
      for (const t of document.querySelectorAll('.t')) {
        const inner = t.firstElementChild;
        if (inner.scrollHeight > t.clientHeight + 2 || inner.scrollWidth > t.clientWidth + 2)
          bad.push(['slide ' + t.dataset.slide, Math.round(inner.scrollHeight) + '>' + t.clientHeight,
                    Math.round(inner.scrollWidth) + '>' + t.clientWidth, t.textContent.slice(0, 60)]);
      }
      for (const tb of document.querySelectorAll('table.tb')) {
        const h = parseFloat(tb.dataset.h || '0');
        if (h && tb.offsetHeight > h + 2)
          bad.push(['slide ' + tb.dataset.slide, 'table', tb.offsetHeight + '>' + h, tb.textContent.slice(0, 50)]);
      }
      return bad;
    }""")
