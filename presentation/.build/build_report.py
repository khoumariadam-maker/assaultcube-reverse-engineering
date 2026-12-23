"""Render RAPPORT.md to output/Rapport_REA_AssaultCube.pdf.

Needs the deck PDF (run build_deck.py first): report figures are cropped from its diagrams.
"""

from __future__ import annotations

import html
import os
import re
import sys
from pathlib import Path

import pymupdf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BUILD = Path(__file__).resolve().parent
OUT = ROOT / "output"
SOURCE = ROOT / "RAPPORT.md"
FIGS = ROOT / "evidence" / "showcase" / "figures" / "rapport"
DECK = OUT / "Presentation_REA_AssaultCube.pdf"
PDF = OUT / "Rapport_REA_AssaultCube.pdf"
TITLE = "Rétro-ingénierie assistée par l’IA"
SUBTITLE = "Analyse d’AssaultCube avec un agent LLM, la compétence REA et un serveur Ghidra"
AUTHORS = ["KHOUMARI Adam", "SELLAMI Houssem", "HAMZA Sofiane", "BELARIBI Mohamed"]
sys.path.insert(0, str(BUILD / "v2-packages"))
sys.path.insert(0, str(BUILD))
import markdown  # noqa: E402
from deck_engine import font_css  # noqa: E402

# slide number -> (name, crop box in slide pixels x0, y0, x1, y1)
CROPS = {
    "fig-compilation": (6, (60, 158, 1220, 350)),
    "fig-decompilation": (10, (60, 158, 1220, 556)),
    "fig-tokens": (12, (628, 160, 1220, 500)),
    "fig-agent": (14, (60, 148, 1220, 562)),
    "fig-mcp": (15, (60, 158, 1220, 292)),
    "fig-rea-hub": (17, (640, 160, 1220, 560)),
    "fig-evidence": (20, (60, 158, 1220, 594)),
    "fig-harvey": (21, (60, 158, 1220, 668)),
    "fig-architecture": (22, (60, 158, 1220, 532)),
    "fig-pe": (28, (60, 158, 1220, 282)),
    "fig-memory": (30, (60, 152, 1220, 546)),
    "fig-weapons": (31, (60, 158, 1220, 612)),
    "fig-spread": (32, (60, 428, 700, 656)),
    "fig-damage": (33, (656, 158, 1220, 448)),
    "fig-replay": (34, (60, 158, 1220, 432)),
    "fig-rle": (36, (60, 412, 1220, 650)),
    "fig-plans": (38, (60, 158, 780, 530)),
}


def figures():
    FIGS.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(DECK) as deck:
        for name, (slide, (x0, y0, x1, y1)) in CROPS.items():
            page = deck[slide - 1]
            sx = page.rect.width / 1280
            clip = pymupdf.Rect(x0 * sx, y0 * sx, x1 * sx, y1 * sx)
            page.get_pixmap(matrix=pymupdf.Matrix(2.4, 2.4), clip=clip).save(FIGS / f"{name}.png")


def slug(text):
    import unicodedata
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def body_html(md_text, toc_pages=None):
    md_text = re.sub(r" ([?!:;»])", " \\1", md_text)
    md_text = md_text.replace("« ", "« ")
    conv = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    out = conv.convert(md_text)
    # restore ASCII spaces inside code
    out = re.sub(r"(<code[^>]*>)(.*?)(</code>)", lambda m: m[1] + m[2].replace(" ", " ") + m[3], out,
                 flags=re.S)
    heads = []

    def anchor(m):
        level, text = m[1], m[2]
        plain = re.sub(r"<[^>]+>", "", text)
        ident = slug(plain)
        heads.append((int(level), html.unescape(plain), ident))
        return f'<h{level} id="{ident}">{text}</h{level}>'

    out = re.sub(r"<h([12])>(.*?)</h\1>", anchor, out)
    toc = ['<nav class="toc"><h1 class="toch">Table des matières</h1>']
    for level, text, ident in heads:
        if text == "Résumé":
            continue
        page = (toc_pages or {}).get(ident, "")
        toc.append(f'<a class="l{level}" href="#{ident}"><span>{html.escape(text)}</span>'
                   f'<i></i><b>{page}</b></a>')
    toc.append('<span style="font-size:1px;color:#fff">ENDTOC</span></nav>')
    out = out.replace("<p>&lt;!-- toc --&gt;</p>", "".join(toc)).replace("<!-- toc -->", "".join(toc))
    return out, heads


CSS = """
:root{--ink:#0A0A0A;--muted:#5E5E5E;--line:#D9D9D9;--soft:#F2F2F2;--red:#E10600;--pink:#FFF1F0}
*{box-sizing:border-box}
body{margin:0;font:10.6pt/1.5 Inter,Arial,sans-serif;color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:-.005em}
.cover{height:240mm;position:relative;break-after:page;break-inside:avoid}
.cover .kick{display:flex;justify-content:space-between;border-top:1pt solid var(--ink);padding-top:2.6mm;
  font-size:8pt;font-weight:750;letter-spacing:.9pt;color:var(--muted)}
.cover h1{break-before:avoid;font:900 50pt/1.0 'Inter Black',Inter,sans-serif;letter-spacing:-2.4pt;margin:14mm 0 6mm;
  border:0;padding:0}
.cover .sub{font-size:16pt;line-height:1.35;letter-spacing:-.4pt;max-width:150mm}
.cover img{width:100%;margin:12mm 0 2.5mm;display:block}
.cover .cap{font-size:9pt;color:var(--muted)}
.cover .who{position:absolute;bottom:0;left:0;right:0;border-top:1pt solid var(--ink);padding-top:5mm;
  display:flex;justify-content:space-between;align-items:flex-end}
.cover .who b{display:block;font-size:12.5pt;line-height:1.5;font-weight:800}
.cover .who small{display:block;font-size:8pt;font-weight:750;color:var(--red);letter-spacing:.9pt;margin-bottom:2mm}
.cover .meta{text-align:right;font-size:10.5pt;color:var(--muted);line-height:1.6}
h1{font:800 27pt/1.08 Inter,sans-serif;letter-spacing:-1.2pt;margin:0 0 7mm;padding-top:3mm;
  border-top:1pt solid var(--ink);break-before:page}
h2{font:790 15pt/1.25 Inter,sans-serif;letter-spacing:-.3pt;margin:7mm 0 2.5mm;break-after:avoid}
h2#resume{font-size:27pt;letter-spacing:-1.2pt;border-top:1pt solid var(--ink);padding-top:3mm;margin-top:0}
p{margin:2.6mm 0;orphans:2;widows:2}
li{margin:1.2mm 0}ul,ol{padding-left:6mm}
blockquote{margin:4mm 0;padding:2.5mm 3.5mm;border-left:2pt solid var(--red);background:var(--soft);font-size:11pt}
blockquote p{margin:0}
table{border-collapse:collapse;width:100%;margin:4.5mm 0;font-size:9.6pt;line-height:1.35;border-top:1pt solid var(--ink)}
th{background:var(--soft);color:var(--muted);text-align:left;font-weight:790;font-size:8pt;letter-spacing:.5pt;
  text-transform:uppercase;border-bottom:1pt solid var(--ink)}
th,td{padding:2.2mm 2mm;border-bottom:.25mm solid var(--line);vertical-align:top;overflow-wrap:anywhere}
tr{break-inside:avoid}
code{font:9pt Consolas,monospace}
pre{background:var(--soft);padding:3.5mm 4mm;white-space:pre-wrap;break-inside:avoid;margin:3.5mm 0}
pre code{font-size:8.8pt;line-height:1.45}
a{color:var(--ink);text-decoration:underline;text-decoration-color:#9a9a9a;text-underline-offset:.17em}
figure{margin:5mm 0 4mm;break-inside:avoid}
figure img{display:block;width:100%;max-height:110mm;object-fit:contain;margin:0 auto}
figure img[src*="fig-tokens"],figure img[src*="fig-rea-hub"],figure img[src*="fig-damage"],figure img[src*="fig-spread"],figure img[src*="fig-plans"]{width:68%}
figcaption{font-size:9pt;color:var(--muted);margin-top:2.5mm;line-height:1.4}
.gallery{display:grid;grid-template-columns:1fr 1fr;gap:3.5mm;break-inside:avoid}
.gallery figure{margin:0}.gallery img{max-height:60mm}
nav.toc{break-before:page;break-after:page}
h1.toch{break-before:avoid}
nav.toc a{display:flex;align-items:baseline;color:var(--ink);gap:2mm;padding:1.05mm 0;text-decoration:none}
nav.toc a.l1{font-weight:790;font-size:11pt;margin-top:2.6mm}
nav.toc a.l2{font-size:10pt;padding-left:7mm;color:#333}
nav.toc i{flex:1;border-bottom:.3mm dotted #999;transform:translateY(-1mm)}
nav.toc b{font-weight:600;min-width:7mm;text-align:right}
h1#references + ol li{font-size:9.8pt;margin:1.6mm 0}
"""


def page_html(body):
    cover = f"""
    <section class="cover">
      <div class="kick"><span>M2 ESE · RÉTRO-INGÉNIERIE</span><span>ASSAULTCUBE · LLM ET REA</span></div>
      <h1>{html.escape(TITLE)}</h1>
      <div class="sub">{html.escape(SUBTITLE)}</div>
      <img src="evidence/showcase/figures/runtime-pair.jpg" alt="Les deux cartes F7 dans AssaultCube">
      <div class="cap">Deux cartes produites par notre éditeur Python et affichées par le jeu d’origine depuis le même
      point de départ : une seule case du dessin les distingue.</div>
      <div class="who"><div><small>RÉALISÉ PAR</small>{''.join(f'<b>{html.escape(a)}</b>' for a in AUTHORS)}</div>
      <div class="meta">Rapport de mini-projet<br>Master 2 ESE<br>Décembre 2026</div></div>
    </section>"""
    return (f'<!doctype html><html lang="fr"><meta charset="utf-8"><base href="{ROOT.as_uri()}/">'
            f"<title>{html.escape(TITLE)}</title><style>{font_css()}{CSS}</style><body>{cover}{body}</body></html>")


def render(page, htmlfile, pdffile):
    page.goto(htmlfile.as_uri(), wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    missing = page.locator("img").evaluate_all("(i) => i.filter(x => !x.naturalWidth).map(x => x.src)")
    if missing:
        raise ValueError(f"Unresolved images: {missing}")
    names = html.escape(" · ".join(a.upper() for a in AUTHORS))
    header = ('<div style="font:700 7px Arial;letter-spacing:.7px;color:#5E5E5E;width:100%;margin:0 18mm;'
              'border-top:.8px solid #0A0A0A;padding-top:5px;display:flex;justify-content:space-between">'
              '<span>M2 ESE · RÉTRO-INGÉNIERIE</span><span>RÉTRO-INGÉNIERIE ASSISTÉE PAR L’IA</span></div>')
    footer = ('<div style="font:700 7px Arial;letter-spacing:.5px;color:#5E5E5E;width:100%;padding:0 18mm;display:flex;'
              'justify-content:space-between"><span>' + names + ', M2 ESE</span>'
              '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    page.pdf(path=str(pdffile), format="A4", print_background=True, display_header_footer=True,
             header_template=header, footer_template=footer,
             margin={"top": "20mm", "bottom": "18mm", "left": "19mm", "right": "19mm"})


def heading_pages(pdffile, heads):
    found = {}
    with pymupdf.open(pdffile) as doc:
        texts = [" ".join(p.get_text().split()) for p in doc]
    start = max(i for i, tx in enumerate(texts) if "ENDTOC" in tx) + 1  # after the table of contents
    for level, text, ident in heads:
        needle = " ".join(text.split())
        for i in range(start, len(texts)):
            if needle in texts[i]:
                found[ident] = i + 1
                start = i
                break
    return found, len(texts)


def main():
    figures()
    md_text = SOURCE.read_text(encoding="utf-8")
    htmlfile = BUILD / "rapport.html"
    draft = BUILD / "rapport-draft.pdf"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        body, heads = body_html(md_text)
        htmlfile.write_text(page_html(body), encoding="utf-8")
        render(page, htmlfile, draft)
        pages, n1 = heading_pages(draft, heads)
        body, heads = body_html(md_text, pages)
        htmlfile.write_text(page_html(body), encoding="utf-8")
        render(page, htmlfile, draft)
        pages2, n2 = heading_pages(draft, heads)
        browser.close()
    assert pages == pages2 and n1 == n2, "table of contents changed the pagination"
    missing = [t for _, t, i in heads if i not in pages and t != "Résumé"]
    assert not missing, missing
    with pymupdf.open(draft) as doc:
        toc = [[1, "Couverture", 1]] + [[lvl, t, pages[i]] for lvl, t, i in heads if i in pages]
        doc.set_toc(toc)
        for pdf_page in doc:
            for link in pdf_page.get_links():
                if link["kind"] != pymupdf.LINK_LAUNCH:
                    continue
                local = Path(re.sub(r"^/(?=[A-Za-z]:/)", "", link["file"]))
                if not local.exists() or not local.is_relative_to(ROOT):
                    raise ValueError(f"Missing or external local link: {local}")
                rel = Path(os.path.relpath(local, OUT)).as_posix()
                doc.xref_set_key(link["xref"], "A", "<< /S /Launch /F " + pymupdf.get_pdf_str(rel) + " >>")
        doc.set_metadata(dict(doc.metadata, title=TITLE, author=", ".join(AUTHORS), subject=SUBTITLE))
        doc.save(PDF, garbage=4, deflate=True)
        if "--png" in sys.argv:
            png = BUILD / "rapport-png"
            png.mkdir(exist_ok=True)
            for old in png.glob("*.png"):
                old.unlink()
            for i, pg in enumerate(doc):
                pg.get_pixmap(matrix=pymupdf.Matrix(0.9, 0.9)).save(png / f"p{i + 1:02d}.png")
    print(f"{n2} pages, {len(heads)} headings -> {PDF.name}")


if __name__ == "__main__":
    main()
